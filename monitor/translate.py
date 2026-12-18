"""Tradução automática: Claude Haiku por padrão; DeepL como alternativa (variável TRADUTOR=deepl).

Cada item recebe:
    item["en"] = {"titulo": ..., "resumo": ..., "por_que_importa": ...}   versão em inglês
    item["pt"] = {"titulo": ...}                                           só para itens em inglês/espanhol
    item["trad_hash"]                                                      impressão digital dos textos de origem

Os itens só são traduzidos de novo se o texto de origem mudar (por exemplo, se a IA preencher o resumo
depois ou se a equipe corrigir um item manual). Assim o limite gratuito rende bastante.
"""

from __future__ import annotations

import hashlib
import html
import logging
import os
import re
import time

import requests

log = logging.getLogger(__name__)

# Teto de caracteres enviados ao DeepL por execução (proteção do limite mensal gratuito).
MAX_CARACTERES = int(os.environ.get("MAX_CARACTERES_TRADUCAO") or "100000")
LOTE = 40  # textos por requisição (o DeepL aceita até 50)

# Termos que o tradutor deve manter exatamente como estão.
TERMOS_PROTEGIDOS = [
    "ECA Digital", "Estatuto Digital da Criança e do Adolescente", "ANPD", "Senacon", "Procon",
    "Lei nº 15.211/2025", "Lei 15.211/2025", "Lei 15.211", "PL 2.628/2022", "PL 2628", "PL 2.628",
    "STF", "STJ", "MPF", "Alana", "SaferNet", "Cetic.br", "NIC.br", "CEPI", "FGV",
]


class TraducaoIndisponivel(Exception):
    """Sem chave, chave recusada ou cota esgotada: o monitor segue sem traduzir."""


def _endpoint(chave: str) -> str:
    # Chaves do plano gratuito terminam em ":fx" e usam outro servidor.
    base = "https://api-free.deepl.com" if chave.endswith(":fx") else "https://api.deepl.com"
    return f"{base}/v2/translate"


_PROTEGIDOS_RE = re.compile(
    "|".join(re.escape(t) for t in sorted(TERMOS_PROTEGIDOS, key=len, reverse=True))
)


def _proteger(texto: str) -> str:
    """Escapa o texto como XML e marca os termos protegidos com <k>…</k> (ignorados pelo DeepL)."""
    escapado = html.escape(texto, quote=False)
    return _PROTEGIDOS_RE.sub(lambda m: f"<k>{m.group(0)}</k>", escapado)


def _desproteger(texto: str) -> str:
    return html.unescape(re.sub(r"</?k>", "", texto))


class Tradutor:
    def __init__(self, chave: str | None = None, sessao: requests.Session | None = None):
        self.chave = chave if chave is not None else os.environ.get("DEEPL_API_KEY", "").strip()
        if not self.chave:
            raise TraducaoIndisponivel("DEEPL_API_KEY não definida")
        self.sessao = sessao or requests.Session()
        self.caracteres = 0

    def uso(self) -> tuple[int, int] | None:
        """(caracteres usados no mês, limite do plano), segundo o DeepL."""
        try:
            url = _endpoint(self.chave).replace("/translate", "/usage")
            resp = self.sessao.get(url, headers={"Authorization": f"DeepL-Auth-Key {self.chave}"}, timeout=20)
            dados = resp.json()
            return int(dados["character_count"]), int(dados["character_limit"])
        except Exception:  # noqa: BLE001 — a consulta é só informativa
            return None

    def traduzir(self, textos: list[str], destino: str) -> list[str]:
        """Traduz uma lista de textos para `destino` ("EN-US" ou "PT-BR"), detectando o idioma de origem."""
        saida: list[str] = []
        for inicio in range(0, len(textos), LOTE):
            lote = [_proteger(t) for t in textos[inicio:inicio + LOTE]]
            corpo = {
                "text": lote,
                "target_lang": destino,
                "tag_handling": "xml",
                "ignore_tags": ["k"],
                "preserve_formatting": True,
            }
            for tentativa in range(3):
                resp = self.sessao.post(
                    _endpoint(self.chave),
                    json=corpo,
                    headers={"Authorization": f"DeepL-Auth-Key {self.chave}"},
                    timeout=60,
                )
                if resp.status_code in (429, 503, 529) and tentativa < 2:
                    time.sleep(10 * (tentativa + 1))
                    continue
                break
            if resp.status_code == 456:
                raise TraducaoIndisponivel("cota mensal do DeepL esgotada")
            if resp.status_code in (401, 403):
                raise TraducaoIndisponivel("chave do DeepL recusada")
            resp.raise_for_status()
            saida.extend(_desproteger(t["text"]) for t in resp.json()["translations"])
            self.caracteres += sum(len(t) for t in lote)
        return saida


# Itens com impacto até este valor (fora do tema, escondidos por padrão no site) têm só o título traduzido.
SO_TITULO_ATE = int(os.environ.get("TRADUZIR_SO_TITULO_ATE") or "1")


class TradutorClaude:
    """Mesma interface do Tradutor (DeepL), usando o Claude Haiku. Usado quando o DeepL não está disponível
    (sem chave ou crédito esgotado). Custo: centavos de dólar por mês no volume do monitor."""

    def __init__(self, client=None):
        from .classify import make_client
        self.client = client or make_client()
        self.caracteres = 0

    def uso(self):
        return None

    def traduzir(self, textos: list[str], destino: str) -> list[str]:
        import json as _json
        from .classify import _call
        idioma = "inglês (EUA)" if destino.upper().startswith("EN") else "português do Brasil"
        schema = {"type": "object", "properties": {"traducoes": {"type": "array", "items": {"type": "string"}}},
                  "required": ["traducoes"], "additionalProperties": False}
        system = ("Você é tradutor jurídico. Traduza cada texto para o " + idioma + ", com fidelidade e no mesmo "
                  "registro. Mantenha sem traduzir nomes próprios, siglas e estes termos: "
                  + ", ".join(TERMOS_PROTEGIDOS) + ". Datas: em inglês, escreva por extenso no formato \"December 18, 2026\" "
                  "(mês, dia, ano); em português, no formato DD/MM/AAAA. Devolva as traduções na mesma ordem e na "
                  "mesma quantidade.")
        saida: list[str] = []
        for inicio in range(0, len(textos), LOTE):
            lote = textos[inicio:inicio + LOTE]
            texto = _call(self.client, system=system, user=_json.dumps({"textos": lote}, ensure_ascii=False),
                          schema=schema, max_tokens=16000)
            traducoes = _json.loads(texto)["traducoes"]
            if len(traducoes) != len(lote):
                raise RuntimeError("tradução com quantidade diferente de textos")
            saida.extend(traducoes)
            self.caracteres += sum(len(x) for x in lote)
        return saida


def criar_tradutor():
    """Claude Haiku por padrão; DeepL como reserva (ou como padrão, com a variável TRADUTOR=deepl)."""
    preferido = (os.environ.get("TRADUTOR") or "claude").strip().lower()
    tem_claude = bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))
    if preferido != "deepl" and tem_claude:
        return TradutorClaude()
    try:
        tradutor = Tradutor()
        uso = tradutor.uso()
        if uso and uso[1] and uso[0] >= uso[1] - 2000:
            raise TraducaoIndisponivel("crédito do DeepL esgotado")
        return tradutor
    except TraducaoIndisponivel as exc:
        if tem_claude:
            log.info("DeepL indisponível (%s); traduzindo com o Claude.", exc)
            return TradutorClaude()
        raise


def _origem(item: dict) -> dict:
    """Textos de origem de um item que precisam de versão em inglês."""
    ia = item.get("ia") or {}
    so_titulo = "relevancia" in ia and ia["relevancia"] <= SO_TITULO_ATE and not item.get("manual")
    return {
        "titulo": item.get("titulo", ""),
        "resumo": "" if so_titulo else ia.get("resumo", ""),
        "por_que_importa": "" if so_titulo else ia.get("por_que_importa", ""),
    }


def _hash(origem: dict) -> str:
    bruto = "\x1f".join(origem[k] for k in ("titulo", "resumo", "por_que_importa"))
    return hashlib.sha1(bruto.encode("utf-8")).hexdigest()[:12]


def pendentes(items: list[dict]) -> list[dict]:
    return [i for i in items if i.get("trad_hash") != _hash(_origem(i))]


def traduzir_itens(items: list[dict], tradutor: Tradutor) -> int:
    """Preenche as versões em inglês (e em português, para títulos estrangeiros). Retorna quantos itens."""
    feitos = 0
    fila = pendentes(items)
    # Itens mais recentes primeiro: se o teto for atingido, os antigos ficam para a próxima execução.
    fila.sort(key=lambda i: i.get("publicado_em") or i.get("coletado_em") or "", reverse=True)
    for inicio in range(0, len(fila), LOTE):
        if tradutor.caracteres >= MAX_CARACTERES:
            log.info("Teto de %d caracteres atingido; %d itens ficam para a próxima.", MAX_CARACTERES,
                     len(fila) - inicio)
            break
        lote = fila[inicio:inicio + LOTE]

        # 1. Para o inglês: títulos em pt/es + resumos (sempre em português).
        #    As versões só são gravadas no item depois que todas as traduções do lote dão certo.
        novos_en: dict[str, dict] = {}
        pedidos: list[tuple[dict, str, str]] = []  # (item, campo, texto)
        for item in lote:
            origem = _origem(item)
            en = novos_en[item["id"]] = {}
            if item.get("idioma") == "en":
                en["titulo"] = origem["titulo"]
            elif origem["titulo"]:
                pedidos.append((item, "titulo", origem["titulo"]))
            for campo in ("resumo", "por_que_importa"):
                if origem[campo]:
                    pedidos.append((item, campo, origem[campo]))
        if pedidos:
            traduzidos = tradutor.traduzir([p[2] for p in pedidos], "EN-US")
            for (item, campo, _), texto in zip(pedidos, traduzidos):
                novos_en[item["id"]][campo] = texto

        # 2. Para o português: títulos de itens em inglês ou espanhol.
        estrangeiros = [i for i in lote if i.get("idioma") in ("en", "es") and i.get("titulo")]
        titulos_pt = tradutor.traduzir([i["titulo"] for i in estrangeiros], "PT-BR") if estrangeiros else []

        for item in lote:
            item["en"] = novos_en[item["id"]]
        for item, texto in zip(estrangeiros, titulos_pt):
            item["pt"] = {"titulo": texto}

        for item in lote:
            item["trad_hash"] = _hash(_origem(item))
            feitos += 1
    return feitos


def traduzir_boletins(boletins: list[dict], tradutor: Tradutor) -> int:
    """Traduz o panorama dos boletins que ainda não têm versão em inglês."""
    faltando = [b for b in boletins if b.get("panorama") and not b.get("panorama_en")]
    if not faltando:
        return 0
    for b, texto in zip(faltando, tradutor.traduzir([b["panorama"] for b in faltando], "EN-US")):
        b["panorama_en"] = texto
    return len(faltando)
