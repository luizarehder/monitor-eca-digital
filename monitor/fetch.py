"""Coleta de itens a partir das fontes configuradas em config/sources.yaml."""

from __future__ import annotations

import hashlib
import html
import logging
import re
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from urllib.parse import quote_plus, urlparse

import feedparser
import requests

log = logging.getLogger(__name__)

USER_AGENT = "Mozilla/5.0 (compatible; MonitorECADigital/1.0; pesquisa academica)"
TIMEOUT = 30

GOOGLE_NEWS_LOCALE = {
    "pt": "hl=pt-BR&gl=BR&ceid=BR:pt-419",
    "en": "hl=en-US&gl=US&ceid=US:en",
    "es": "hl=es-419&gl=MX&ceid=MX:es-419",
}


# ───────────────────────── utilidades ─────────────────────────

def normalize(text: str) -> str:
    """Minúsculas, sem acentos, só letras/números — usado para comparar títulos e palavras-chave."""
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


_ESTILIZADAS = re.compile("[\U0001D400-\U0001D7FF]")  # "letras negrito/itálico" usadas em redes sociais


def plain_letters(text: str) -> str:
    """Troca letras estilizadas (𝐒𝐨𝐧𝐢𝐚) pelas comuns (Sonia), sem mexer em º, ª etc."""
    return _ESTILIZADAS.sub(lambda m: unicodedata.normalize("NFKC", m.group(0)), text or "")


def strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    return plain_letters(re.sub(r"\s+", " ", html.unescape(text)).strip())


def dominio_de(url: str) -> str:
    from urllib.parse import urlparse
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _dominio_item(item: dict) -> str:
    return item.get("dominio") or ("" if "news.google.com" in item.get("url", "") else dominio_de(item.get("url", "")))


def _casa_dominio(dominio: str, sufixo: str) -> bool:
    sufixo = (sufixo or "").lower().lstrip(".")
    return bool(dominio) and bool(sufixo) and (dominio == sufixo or dominio.endswith("." + sufixo))


def eh_oficial(item: dict, regras: dict | None) -> bool:
    """True se o item vem do canal de um órgão oficial (tribunal, ANPD, Congresso, governo...)."""
    if not regras:
        return False
    dominio, nome = _dominio_item(item), normalize(item.get("veiculo", ""))
    if any(_casa_dominio(dominio, d) for d in regras.get("oficiais_dominios", [])):
        return True
    return any(nome.startswith(normalize(n)) for n in regras.get("oficiais_nomes", []) if normalize(n))


def veiculo_aprovado(item: dict, regras: dict | None) -> bool:
    """True se o item vem de órgão oficial ou de veículo da lista `veiculos` de config/sources.yaml."""
    if not regras or not regras.get("restringir") or item.get("manual"):
        return True
    if eh_oficial(item, regras):
        return True
    dominio, nome = _dominio_item(item), normalize(item.get("veiculo", ""))

    def casa_dominio(sufixo: str) -> bool:
        return _casa_dominio(dominio, sufixo)

    for v in regras.get("confiaveis", []):
        if casa_dominio(v.get("dominio", "")) or (nome and nome == normalize(v.get("nome", ""))):
            return True
        if nome and nome == normalize(v.get("dominio", "")):  # alguns veículos aparecem com o domínio como nome
            return True
    return False


def make_id(url: str, title: str) -> str:
    return hashlib.sha1((url or title).encode("utf-8")).hexdigest()[:16]


def title_key(title: str, publisher: str = "") -> str:
    """Chave para deduplicação: título sem o sufixo ' - Veículo' que o Google News adiciona."""
    if publisher and title.endswith(f" - {publisher}"):
        title = title[: -len(publisher) - 3]
    return normalize(title)


PAUSA_ENTRE_REQUISICOES = 2.0  # segundos; evita bloqueio por excesso de acessos (HTTP 429)


# Sites que recusaram acesso (HTTP 429/503 mesmo após novas tentativas) nesta execução. As demais fontes do
# mesmo site são puladas na hora, em vez de esperar de novo: sem isso, um bloqueio temporário do Google News
# fazia cada uma das ~20 buscas esperar ~2 minutos e a rotina estourava o limite de 30 minutos.
BLOQUEADOS: set[str] = set()


class SiteBloqueado(RuntimeError):
    pass


def _http_get(url: str, **kwargs) -> requests.Response:
    """GET com pausa entre requisições e até 2 novas tentativas se o servidor pedir para esperar."""
    host = urlparse(url).hostname or ""
    if host in BLOQUEADOS:
        raise SiteBloqueado(f"{host} recusou acessos nesta execução; fonte pulada")
    for tentativa in range(3):
        time.sleep(PAUSA_ENTRE_REQUISICOES)
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, **kwargs)
        if resp.status_code in (429, 503):
            if tentativa < 2:
                time.sleep(15 * (tentativa + 1))
                continue
            BLOQUEADOS.add(host)
            log.warning("%s recusou acessos (HTTP %s); as demais fontes desse site serão puladas.", host, resp.status_code)
        resp.raise_for_status()
        return resp


def _entry_date(entry) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        value = entry.get(key)
        if value:
            return datetime(*value[:6], tzinfo=timezone.utc)
    return None


def _matches_keywords(text: str, keywords: list[str]) -> bool:
    text_n = f" {normalize(text)} "
    return any(f" {normalize(str(k))} " in text_n for k in keywords)


# ───────────────────────── coletores ─────────────────────────

def parse_feed(content: bytes, source: dict) -> list[dict]:
    """Converte um feed RSS/Atom em itens no formato interno."""
    feed = feedparser.parse(content)
    items = []
    for entry in feed.entries:
        title = strip_html(entry.get("title", ""))
        url = entry.get("link", "")
        if not title or not url:
            continue
        publisher, dominio = "", ""
        if entry.get("source"):
            publisher = entry.source.get("title") or ""
            dominio = dominio_de(entry.source.get("href") or "")
        if not dominio and "news.google.com" not in url:
            dominio = dominio_de(url)
        snippet = strip_html(entry.get("summary", ""))
        if publisher and title.endswith(f" - {publisher}"):
            title = title[: -len(publisher) - 3]
        # No Google News o resumo costuma repetir o título + veículo; descarta nesse caso.
        if snippet and normalize(snippet).startswith(normalize(title)[:60]):
            snippet = ""
        published = _entry_date(entry)
        items.append({
            "id": make_id(url, title),
            "titulo": title,
            "url": url,
            "veiculo": publisher or feed.feed.get("title", "") or source["nome"],
            "fonte": source["nome"],
            "grupo": source.get("grupo", "nacional"),
            "idioma": source.get("idioma", "pt"),
            "trecho": snippet[:800],
            "publicado_em": published.isoformat() if published else None,
            "dominio": dominio,
        })
    return items


def fetch_google_news(source: dict) -> list[dict]:
    locale = GOOGLE_NEWS_LOCALE.get(source.get("idioma", "pt"), GOOGLE_NEWS_LOCALE["pt"])
    url = f"https://news.google.com/rss/search?q={quote_plus(source['consulta'])}&{locale}"
    return parse_feed(_http_get(url).content, source)


def fetch_rss(source: dict) -> list[dict]:
    return parse_feed(_http_get(source["url"]).content, source)


def fetch_camara(source: dict, since: datetime) -> list[dict]:
    """Proposições apresentadas recentemente na Câmara cujas ementas contêm os termos."""
    items, seen = [], set()
    for termo in source.get("termos", []):
        resp = _http_get(
            "https://dadosabertos.camara.leg.br/api/v2/proposicoes",
            params={
                "keywords": termo,
                "dataApresentacaoInicio": since.date().isoformat(),
                "ordem": "DESC",
                "ordenarPor": "id",
                "itens": 50,
            },
        )
        for p in resp.json().get("dados", []):
            if p["id"] in seen:
                continue
            seen.add(p["id"])
            title = f"{p['siglaTipo']} {p['numero']}/{p['ano']}: {p.get('ementa', '').strip()}"
            url = f"https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao={p['id']}"
            items.append({
                "id": make_id(url, title),
                "titulo": title[:300],
                "url": url,
                "veiculo": "Câmara dos Deputados",
                "fonte": source["nome"],
                "grupo": source.get("grupo", "oficial"),
                "idioma": "pt",
                "trecho": p.get("ementa", ""),
                "publicado_em": datetime.now(timezone.utc).isoformat(),
            })
    return items


# ───────────────────────── orquestração ─────────────────────────

# ───────────── páginas de documentos (ex.: notas técnicas da ANPD) ─────────────
# A página não tem feed nem datas: a rotina guarda a lista de links já vistos (config/documentos_vistos.json)
# e só os links NOVOS viram itens. Na primeira vez, tudo o que já está na página é só registrado.

class _LinksDaPagina(HTMLParser):
    """Links de documentos da área de conteúdo, com o título da seção (h2/h3/h4) em que aparecem."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.secao, self._em_titulo, self._href, self._texto = [], "", False, None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("h2", "h3", "h4"):
            self._em_titulo, self._texto = True, []
        elif tag == "a" and a.get("href"):
            self._href, self._texto = a["href"], []

    def handle_endtag(self, tag):
        if tag in ("h2", "h3", "h4") and self._em_titulo:
            self.secao = re.sub(r"\s+", " ", " ".join(self._texto)).strip()
            self._em_titulo = False
        elif tag == "a" and self._href:
            texto = re.sub(r"\s+", " ", " ".join(self._texto)).strip()
            self.links.append((self._href, texto, self.secao))
            self._href = None

    def handle_data(self, data):
        if self._em_titulo or self._href:
            self._texto.append(data)


def _eh_documento(url: str) -> bool:
    caminho = urlparse(url).path.lower()
    return ".pdf" in caminho or caminho.endswith("@@display-file/file")


def fetch_pagina_documentos(source: dict) -> list[dict]:
    """Lista os documentos (PDFs) de uma página. Título = texto do link; trecho = seção da página."""
    from urllib.parse import urljoin

    resp = _http_get(source["url"])
    leitor = _LinksDaPagina()
    leitor.feed(resp.text)
    dominio = urlparse(source["url"]).hostname
    prefixo = source.get("prefixo", "")
    ignorar = [normalize(x) for x in source.get("ignorar", [])]  # ex.: versões em inglês do mesmo documento
    itens, vistos = [], set()
    for href, texto, secao in leitor.links:
        url = urljoin(source["url"], href)
        if urlparse(url).hostname != dominio or not _eh_documento(url) or (prefixo and prefixo not in url):
            continue
        if url in vistos or not texto or any(x in normalize(texto) for x in ignorar):
            continue
        vistos.add(url)
        itens.append({
            "id": make_id(url, texto), "titulo": texto, "url": url, "veiculo": source.get("veiculo", dominio),
            "fonte": source["nome"], "grupo": source.get("grupo", "oficial"), "idioma": source.get("idioma", "pt"),
            "trecho": secao, "publicado_em": "", "documento": True, "primeira_vez": source.get("primeira_vez", ""),
        })
    return itens


def collect(config: dict) -> tuple[list[dict], list[dict]]:
    """Coleta todas as fontes ativas. Retorna (itens, relatório por fonte).

    Uma fonte que falhar não interrompe as demais; o erro fica registrado no relatório.
    """
    settings = config.get("config", {})
    max_age = timedelta(days=settings.get("max_idade_dias", 10))
    since = datetime.now(timezone.utc) - max_age
    keywords = settings.get("palavras_chave", [])
    regras = config.get("veiculos")

    all_items, report = [], []
    for source in config.get("fontes", []):
        if source.get("ativo", True) is False:
            continue
        try:
            if source["tipo"] == "google_news":
                items = fetch_google_news(source)
            elif source["tipo"] == "rss":
                items = fetch_rss(source)
            elif source["tipo"] == "camara":
                items = fetch_camara(source, since)
            elif source["tipo"] == "pagina_documentos":
                items = fetch_pagina_documentos(source)
            else:
                raise ValueError(f"tipo de fonte desconhecido: {source['tipo']}")
        except Exception as exc:  # noqa: BLE001 — uma fonte fora do ar não deve parar a coleta
            log.warning("Falha na fonte %s: %s", source["nome"], exc)
            report.append({"fonte": source["nome"], "status": "erro", "detalhe": str(exc)[:200]})
            continue

        kept, fora = [], 0
        for item in items:
            if item["publicado_em"] and datetime.fromisoformat(item["publicado_em"]) < since:
                continue
            texto = f"{item['titulo']} {item['trecho']}"
            if source.get("filtrar") and not _matches_keywords(texto, keywords):
                continue
            # `exigir_todos`: o item precisa conter ao menos um termo de CADA grupo (ex.: crianças E digital).
            if any(not _matches_keywords(texto, grupo) for grupo in source.get("exigir_todos", [])):
                continue
            if source["tipo"] not in ("camara", "pagina_documentos") and not source.get("qualquer_veiculo") and not veiculo_aprovado(item, regras):
                fora += 1
                continue
            kept.append(item)
        report.append({"fonte": source["nome"], "status": "ok", "coletados": len(items), "mantidos": len(kept),
                       "fora_da_lista": fora})
        all_items.extend(kept)
    return all_items, report
