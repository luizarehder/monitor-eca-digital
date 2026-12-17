"""Saídas: base JSON, CSV, feed RSS, boletins (Markdown/JSON) e e-mail."""

from __future__ import annotations

import csv
import json
import logging
import os
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import format_datetime
from html import escape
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
CATEGORIA_ORDEM = list(CATEGORIA_LABEL)

CSV_FIELDS = [
    "id", "publicado_em", "coletado_em", "titulo", "veiculo", "url", "fonte", "grupo", "idioma",
    "relevancia", "categoria", "jurisdicao", "temas", "resumo", "por_que_importa", "entidades", "trecho",
    "curadoria_manual", "titulo_en", "resumo_en", "por_que_importa_en", "titulo_pt",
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
                "jurisdicao": ia.get("jurisdicao", ""),
                "temas": "; ".join(ia.get("temas", [])),
                "resumo": ia.get("resumo", ""),
                "por_que_importa": ia.get("por_que_importa", ""),
                "entidades": "; ".join(ia.get("entidades", [])),
                "curadoria_manual": "sim" if item.get("manual") else "",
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


# ───────────────────────── boletim ─────────────────────────

def _relevance(item: dict) -> int:
    ia = item.get("ia")
    return ia["relevancia"] if ia else 3  # sem IA: tudo entra


def digest_items(new_items: list[dict], min_relevance: int) -> list[dict]:
    selected = [i for i in new_items if _relevance(i) >= min_relevance]
    return sorted(
        selected,
        key=lambda i: (
            0 if (i.get("ia") or {}).get("jurisdicao", "brasil") == "brasil" else 1,
            CATEGORIA_ORDEM.index((i.get("ia") or {}).get("categoria", "debate_publico")),
            -_relevance(i),
        ),
    )


def _group(items: list[dict]) -> list[tuple[str, list[dict]]]:
    nacional = [i for i in items if (i.get("ia") or {}).get("jurisdicao", "brasil") == "brasil"]
    internacional = [i for i in items if i not in nacional]
    groups = []
    for cat in CATEGORIA_ORDEM:
        sub = [i for i in nacional if (i.get("ia") or {}).get("categoria", "debate_publico") == cat]
        if sub:
            groups.append((f"Brasil · {CATEGORIA_LABEL[cat]}", sub))
    if internacional:
        groups.append(("Panorama internacional", internacional))
    return groups


def digest_markdown(date_label: str, overview: str, items: list[dict]) -> str:
    lines = [f"# Boletim ECA Digital · {date_label}", ""]
    if overview:
        lines += [overview, ""]
    lines += [f"_{len(items)} itens novos._", ""]
    for title, group in _group(items):
        lines += [f"## {title}", ""]
        for i in group:
            ia = i.get("ia") or {}
            lines.append(f"- **[{i['titulo']}]({i['url']})** · {i['veiculo']}")
            if ia.get("resumo"):
                lines.append(f"  {ia['resumo']}")
            if ia.get("por_que_importa"):
                lines.append(f"  _Por que importa:_ {ia['por_que_importa']}")
        lines.append("")
    if _site_url():
        lines.append(f"Painel completo: {_site_url()}")
    return "\n".join(lines)


def digest_html(date_label: str, overview: str, items: list[dict]) -> str:
    parts = [
        '<div style="font-family:Arial,Helvetica,sans-serif;max-width:680px;color:#1f2933;line-height:1.5">',
        f'<h1 style="font-size:22px;margin:0 0 8px">Boletim ECA Digital · {escape(date_label)}</h1>',
    ]
    if overview:
        for para in overview.split("\n"):
            if para.strip():
                parts.append(f'<p style="margin:0 0 12px">{escape(para.strip())}</p>')
    parts.append(f'<p style="color:#52606d;font-size:13px">{len(items)} itens novos</p>')
    for title, group in _group(items):
        parts.append(f'<h2 style="font-size:16px;border-bottom:1px solid #d9e2ec;padding-bottom:4px;margin-top:24px">{escape(title)}</h2>')
        for i in group:
            ia = i.get("ia") or {}
            parts.append('<div style="margin:0 0 14px">')
            parts.append(f'<a href="{escape(i["url"])}" style="font-weight:bold;color:#0b4f8a;text-decoration:none">{escape(i["titulo"])}</a>')
            parts.append(f'<div style="font-size:12px;color:#52606d">{escape(i["veiculo"])}</div>')
            if ia.get("resumo"):
                parts.append(f'<div style="font-size:14px">{escape(ia["resumo"])}</div>')
            if ia.get("por_que_importa"):
                parts.append(f'<div style="font-size:13px;color:#52606d"><em>Por que importa:</em> {escape(ia["por_que_importa"])}</div>')
            parts.append("</div>")
    if _site_url():
        parts.append(f'<p style="margin-top:24px"><a href="{escape(_site_url())}">Abrir o painel completo</a></p>')
    parts.append("</div>")
    return "\n".join(parts)


def save_digest(docs: Path, date_label: str, overview: str, items: list[dict]) -> None:
    (docs / "boletins").mkdir(parents=True, exist_ok=True)
    (docs / "boletins" / f"{date_label}.md").write_text(digest_markdown(date_label, overview, items), encoding="utf-8")
    index_path = docs / "data" / "boletins.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else []
    index = [d for d in index if d["data"] != date_label]
    index.insert(0, {"data": date_label, "panorama": overview, "ids": [i["id"] for i in items]})
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")


def send_email(date_label: str, overview: str, items: list[dict]) -> bool:
    """Envia o boletim por SMTP se as variáveis estiverem configuradas. Retorna True se enviou."""
    host, to = os.environ.get("SMTP_HOST"), os.environ.get("BOLETIM_PARA")
    if not host or not to:
        log.info("E-mail não configurado (SMTP_HOST/BOLETIM_PARA); boletim não enviado.")
        return False
    msg = EmailMessage()
    msg["Subject"] = f"Boletim ECA Digital · {date_label} ({len(items)} itens)"
    msg["From"] = os.environ.get("BOLETIM_DE") or os.environ.get("SMTP_USER", "")
    recipients = [a.strip() for a in to.split(",") if a.strip()]
    msg["To"] = msg["From"]
    msg["Bcc"] = ", ".join(recipients)  # destinatários não veem os e-mails uns dos outros
    msg["Date"] = format_datetime(datetime.now(timezone.utc))
    msg.set_content(digest_markdown(date_label, overview, items))
    msg.add_alternative(digest_html(date_label, overview, items), subtype="html")
    port = int(os.environ.get("SMTP_PORT") or "587")
    with smtplib.SMTP(host, port, timeout=60) as smtp:
        smtp.starttls()
        if os.environ.get("SMTP_USER"):
            smtp.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
        smtp.send_message(msg)
    log.info("Boletim enviado para %d destinatário(s).", len(recipients))
    return True
