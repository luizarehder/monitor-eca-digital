"""Saídas: base JSON, CSV e feeds RSS. (O relatório semanal fica em relatorio.py.)"""

from __future__ import annotations

import csv
import json
import logging
import os
from datetime import datetime
from email.utils import format_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

log = logging.getLogger(__name__)

CATEGORIA_LABEL = {
    "legislacao": "Legislativo",
    "regulamentacao": "Regulamentação",
    "fiscalizacao": "Fiscalização e sanções",
    "jurisprudencia": "Tribunais",
    "implementacao": "Implementação pelas plataformas",
    "sociedade_civil_academia": "Sociedade civil e academia",
    "debate_publico": "Debate público",
}

CSV_FIELDS = [
    "id", "publicado_em", "coletado_em", "titulo", "veiculo", "url", "fonte", "grupo", "idioma",
    "relevancia", "categoria", "norma", "jurisdicao", "temas", "resumo", "por_que_importa", "entidades", "trecho",
    "curadoria_manual", "requer_assinatura", "titulo_en", "resumo_en", "por_que_importa_en", "titulo_pt",
]


def _site_url() -> str:
    return os.environ.get("SITE_URL", "").rstrip("/")


# ───────────────────────── base de dados ─────────────────────────

def load_items(path: Path) -> list[dict]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return []


def sort_key(item: dict) -> str:
    return item.get("publicado_em") or item.get("coletado_em") or ""


def save_items(path: Path, items: list[dict]) -> None:
    items.sort(key=sort_key, reverse=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")


def write_csv(path: Path, items: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as fh:  # utf-8-sig: abre certo no Excel
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for item in items:
            ia = item.get("ia") or {}
            row = {k: item.get(k, "") for k in CSV_FIELDS}
            row.update({
                "relevancia": ia.get("relevancia", ""),
                "categoria": ia.get("categoria", ""),
                "norma": ia.get("norma", "eca_digital" if ia else ""),
                "jurisdicao": ia.get("jurisdicao", ""),
                "temas": "; ".join(ia.get("temas", [])),
                "resumo": ia.get("resumo", ""),
                "por_que_importa": ia.get("por_que_importa", ""),
                "entidades": "; ".join(ia.get("entidades", [])),
                "curadoria_manual": "sim" if item.get("manual") else "",
                "requer_assinatura": "sim" if item.get("assinatura") else "",
                "titulo_en": (item.get("en") or {}).get("titulo", ""),
                "resumo_en": (item.get("en") or {}).get("resumo", ""),
                "por_que_importa_en": (item.get("en") or {}).get("por_que_importa", ""),
                "titulo_pt": (item.get("pt") or {}).get("titulo", ""),
            })
            writer.writerow(row)


# ───────────────────────── feed RSS ─────────────────────────

RSS_TEXTOS = {
    "pt": ("Monitor ECA Digital",
           "Notícias, normas e decisões sobre o ECA Digital e a proteção de crianças e adolescentes no ambiente digital.",
           "pt-br"),
    "en": ("ECA Digital Monitor (Brazil)",
           "News, rules and decisions on Brazil's Digital Statute for Children and Adolescents (ECA Digital, "
           "Law 15.211/2025) and child online safety. Machine-translated from Portuguese.",
           "en"),
}


def write_rss(path: Path, items: list[dict], min_relevance: int, limit: int = 150, lang: str = "pt") -> None:
    titulo_canal, descricao, idioma = RSS_TEXTOS[lang]
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = titulo_canal
    site = _site_url() or "https://github.com"
    ET.SubElement(channel, "link").text = f"{site}/?lang=en" if lang == "en" and _site_url() else site
    ET.SubElement(channel, "description").text = descricao
    ET.SubElement(channel, "language").text = idioma
    selected = [i for i in items if _relevance(i) >= min_relevance][:limit]
    for item in selected:
        ia = item.get("ia") or {}
        versao = item.get(lang) or {}
        entry = ET.SubElement(channel, "item")
        ET.SubElement(entry, "title").text = versao.get("titulo") or item["titulo"]
        ET.SubElement(entry, "link").text = item["url"]
        ET.SubElement(entry, "guid", isPermaLink="false").text = item["id"]
        if lang == "en":
            desc = versao.get("resumo", "")
        else:
            desc = ia.get("resumo") or item.get("trecho", "")
        ET.SubElement(entry, "description").text = f"{item['veiculo']} — {desc}" if desc else item["veiculo"]
        if ia.get("categoria") and lang == "pt":
            ET.SubElement(entry, "category").text = CATEGORIA_LABEL.get(ia["categoria"], ia["categoria"])
        date = sort_key(item)
        if date:
            ET.SubElement(entry, "pubDate").text = format_datetime(datetime.fromisoformat(date))
    ET.indent(rss)
    path.write_bytes(b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(rss, encoding="utf-8"))


# ───────────────────────── utilidades ─────────────────────────

def _relevance(item: dict) -> int:
    ia = item.get("ia")
    return ia["relevancia"] if ia else 3  # sem IA: tudo entra
