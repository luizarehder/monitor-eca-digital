"""Leitura das notícias completas, para resumos melhores que os feitos só pelo título.

Para cada item relevante (impacto 3 ou mais) ainda não lido:
  1. troca o link do Google News pelo endereço real da notícia;
  2. baixa a página e extrai o texto principal (trafilatura);
  3. detecta paywall (domínios conhecidos ou avisos como "exclusivo para assinantes").

O texto fica só na memória, para a IA resumir; nunca é gravado na base nem publicado.
O item recebe:
    item["url"]          endereço real (o do Google News vai para "url_google")
    item["assinatura"]   True quando a notícia exige assinatura
    item["leitura"]      {"status": "ok" | "assinatura" | "sem_texto" | "falha", "em": data}
"""

from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests

log = logging.getLogger(__name__)

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0 Safari/537.36")
MAX_BYTES = 3_000_000
MAX_CARACTERES = 7000  # o que vai para a IA (início da matéria, onde fica o essencial)
PAUSA = 1.0

# Veículos com paywall (total ou na maior parte das matérias). Edite à vontade.
DOMINIOS_ASSINATURA = {
    "folha.uol.com.br", "estadao.com.br", "oglobo.globo.com", "valor.globo.com", "valor.com.br",
    "veja.abril.com.br", "gazetadopovo.com.br", "jota.info", "exame.com", "zerohora.com.br", "gauchazh.clicrbs.com.br",
    "nytimes.com", "wsj.com", "ft.com", "economist.com", "washingtonpost.com", "bloomberg.com",
    "news.bloomberglaw.com", "news.bloombergtax.com", "theinformation.com", "telegraph.co.uk", "thetimes.co.uk",
    "thetimes.com", "theaustralian.com.au", "afr.com", "lemonde.fr", "elpais.com", "politico.eu", "mlex.com",
}
AVISOS_ASSINATURA = re.compile(
    r"exclusiv[oa] para assinantes|conte[uú]do exclusivo|assine (para|e) (continuar|ler)|j[aá] [eé] assinante|"
    r"fa[cç]a (seu )?login para (continuar|ler)|subscribe to (continue|read)|subscribers? only|"
    r"to continue reading|already a subscriber|this article is for subscribers|register to read",
    re.I,
)


def _dominio(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def exige_assinatura(url: str, texto: str = "", status_http: int = 200) -> bool:
    dom = _dominio(url)
    if any(dom == d or dom.endswith("." + d) for d in DOMINIOS_ASSINATURA):
        return True
    curto = len(texto) < 1500
    return status_http in (401, 402) or (curto and bool(AVISOS_ASSINATURA.search(texto or "")))


def decodificar(urls: list[str]) -> dict[str, str]:
    """Links do Google News -> endereço real. Falhas ficam de fora do resultado."""
    alvo = [u for u in urls if "news.google.com" in u]
    from .fetch import BLOQUEADOS
    if not alvo or "news.google.com" in BLOQUEADOS:  # Google bloqueou a coleta: não insiste na decodificação
        return {}
    try:
        from googlenewsdecoder import gnewsdecoder
    except ImportError:  # pragma: no cover
        log.warning("googlenewsdecoder não instalado; links do Google News mantidos.")
        return {}
    saida = {}
    for inicio in range(0, len(alvo), 20):
        lote = alvo[inicio:inicio + 20]
        try:
            resultados = gnewsdecoder(lote, interval=1, timeout=20)
        except Exception as exc:  # noqa: BLE001
            log.warning("Falha ao decodificar links do Google News: %s", exc)
            continue
        for url, res in zip(lote, resultados if isinstance(resultados, list) else [resultados]):
            if res.get("success") and res.get("decoded_url"):
                saida[url] = res["decoded_url"]
    return saida


def baixar_texto(url: str, sessao: requests.Session) -> tuple[str, int]:
    """(texto principal da página, status HTTP). Texto vazio se não der para extrair."""
    import trafilatura

    resp = sessao.get(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"},
                      timeout=25)
    if resp.status_code >= 400:
        return "", resp.status_code
    html = resp.text[:MAX_BYTES]
    texto = trafilatura.extract(html, url=url, include_comments=False, include_tables=False,
                                favor_precision=True) or ""
    return texto.strip(), resp.status_code


def ler_itens(items: list[dict], sessao: requests.Session | None = None) -> dict:
    """Lê as notícias dos itens. Guarda o texto em item["_texto"] (temporário). Retorna contagens."""
    sessao = sessao or requests.Session()
    agora = datetime.now(timezone.utc).isoformat()
    reais = decodificar([i["url"] for i in items])
    contagem = {"ok": 0, "assinatura": 0, "sem_texto": 0, "falha": 0}
    for item in items:
        if item["url"] in reais:
            item.setdefault("url_google", item["url"])
            item["url"] = reais[item["url"]]
        status = "falha"
        try:
            if "news.google.com" in item["url"]:
                raise RuntimeError("link do Google News não decodificado")
            texto, http = baixar_texto(item["url"], sessao)
            paywall = exige_assinatura(item["url"], texto, http)
            if paywall:
                item["assinatura"] = True
                status = "assinatura"
            else:
                item.pop("assinatura", None)
                status = "ok" if len(texto) >= 400 else "sem_texto"
            if texto:
                item["_texto"] = texto[:MAX_CARACTERES]
        except Exception as exc:  # noqa: BLE001 — uma página com problema não interrompe as outras
            log.info("Não foi possível ler %s: %s", item["url"][:90], exc)
            if exige_assinatura(item["url"]):
                item["assinatura"] = True
                status = "assinatura"
        item["leitura"] = {"status": status, "em": agora}
        contagem[status] += 1
        time.sleep(PAUSA)
    return contagem
