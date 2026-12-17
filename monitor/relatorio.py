"""Relatório semanal: os itens de maior impacto prático na aplicação do ECA Digital, com panorama.

O relatório é PRIVADO: como o repositório e o site são públicos, ele nunca é gravado em docs/ nem salvo
no Git. É gerado no servidor do GitHub Actions, numa pasta temporária (saida/, ignorada pelo Git), e
enviado por e-mail com os arquivos anexados:

    AAAA-MM-DD-pt.pdf  AAAA-MM-DD-en.pdf    PDF para enviar e arquivar
    AAAA-MM-DD-pt.md   AAAA-MM-DD-en.md     texto pronto para newsletter (Markdown)
    AAAA-MM-DD-pt.html AAAA-MM-DD-en.html   HTML com estilos embutidos (o PT vai também no corpo do e-mail)

No repositório fica só o registro das datas de cada relatório (config/relatorios.json), para que o
seguinte comece onde o anterior terminou.
"""

from __future__ import annotations

import json
import logging
import os
import unicodedata
from datetime import datetime, timedelta
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

log = logging.getLogger(__name__)

TZ = ZoneInfo("America/Sao_Paulo")
MIN_DESTAQUE = int(os.environ.get("MIN_RELEVANCIA_RELATORIO") or "4")
MAX_INTERNACIONAL = 8
MAX_OUTROS = 12

ORDEM = ["jurisprudencia", "regulamentacao", "fiscalizacao", "legislacao", "implementacao",
         "sociedade_civil_academia", "debate_publico"]
CORES = {  # texto escuro da paleta "Algodão-doce" do site
    "jurisprudencia": "#9B2C5A", "regulamentacao": "#24578F", "fiscalizacao": "#7D5200",
    "legislacao": "#2C6E4F", "implementacao": "#5B44A8", "sociedade_civil_academia": "#0F6B74",
    "debate_publico": "#8A4B2A", "internacional": "#4A5568",
}
TXT = {
    "pt": {
        "titulo": "Monitor ECA Digital", "relatorio": "Relatório semanal",
        "cat": {
            "jurisprudencia": "Decisões judiciais", "regulamentacao": "ANPD e regulamentação",
            "fiscalizacao": "Fiscalização e sanções", "legislacao": "Legislativo",
            "implementacao": "Plataformas", "sociedade_civil_academia": "Estudos e materiais",
            "debate_publico": "Notícias e debate",
        },
        "destaques": "Destaques da semana", "internacional": "Panorama internacional",
        "outros": "Também nesta semana", "impacto": "Por que importa:", "curadoria": "curadoria", "tambem": "também noticiado por", "assinatura": "requer assinatura",
        "vazio": "Nenhum item com impacto prático relevante nesta semana.",
        "aviso": ("Resumos gerados por IA a partir de títulos e trechos das fontes, com revisão humana. "
                  "Confira sempre a fonte original antes de citar."),
        "ver_site": "Ver todos os itens no monitor", "pagina": "Página",
        "meses": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
                  "outubro", "novembro", "dezembro"],
    },
    "en": {
        "titulo": "ECA Digital Monitor", "relatorio": "Weekly report",
        "cat": {
            "jurisprudencia": "Court decisions", "regulamentacao": "ANPD and regulation",
            "fiscalizacao": "Enforcement and sanctions", "legislacao": "Legislation",
            "implementacao": "Platforms", "sociedade_civil_academia": "Studies and resources",
            "debate_publico": "News and debate",
        },
        "destaques": "This week's highlights", "internacional": "International outlook",
        "outros": "Also this week", "impacto": "Why it matters:", "curadoria": "curated", "tambem": "also reported by", "assinatura": "subscription required",
        "vazio": "No items with significant practical impact this week.",
        "aviso": ("AI-generated summaries based on source titles and excerpts, reviewed by a human editor, and "
                  "machine-translated from Portuguese. Always check the original source before citing."),
        "ver_site": "See every item in the monitor", "pagina": "Page",
        "meses": ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                  "October", "November", "December"],
    },
}


# ───────────────────────── seleção ─────────────────────────

def _rel(item: dict) -> int:
    return (item.get("ia") or {}).get("relevancia", 0)


def _cat(item: dict) -> str:
    return (item.get("ia") or {}).get("categoria", "debate_publico")


def _brasil(item: dict) -> bool:
    ia = item.get("ia") or {}
    if "jurisdicao" in ia:
        return ia["jurisdicao"] == "brasil"
    return item.get("grupo") != "internacional"


def selecionar(items: list[dict], inicio: datetime, fim: datetime) -> dict:
    """Escolhe os itens coletados (ou adicionados pela equipe) no período."""
    def no_periodo(i):
        if i.get("historico"):  # marcos históricos não são novidade da semana
            return False
        quando = i.get("coletado_em") or i.get("publicado_em")
        return bool(quando) and inicio < datetime.fromisoformat(quando) <= fim

    semana = [i for i in items if no_periodo(i)]
    chave = lambda i: (ORDEM.index(_cat(i)) if _cat(i) in ORDEM else 99, -_rel(i), i.get("publicado_em") or "")
    destaques = sorted([i for i in semana if _brasil(i) and (i.get("manual") or _rel(i) >= MIN_DESTAQUE)], key=chave)
    internacional = sorted([i for i in semana if not _brasil(i) and _rel(i) >= 3],
                           key=lambda i: -_rel(i))[:MAX_INTERNACIONAL]
    outros = sorted([i for i in semana if _brasil(i) and not i.get("manual") and _rel(i) == MIN_DESTAQUE - 1],
                    key=chave)[:MAX_OUTROS]
    return {"destaques": destaques, "internacional": internacional, "outros": outros}


def juntar_repetidos(sel: dict, grupos: list[list[str]]) -> tuple[dict, dict]:
    """Mantém um item por fato e anota os outros veículos em "também noticiado por"."""
    todos = {i["id"]: i for v in sel.values() for i in v}
    prioridade = lambda i: (0 if i.get("manual") else 1, 0 if i.get("grupo") == "oficial" else 1, -_rel(i),
                            i.get("publicado_em") or "")
    fora, tambem = set(), {}
    for grupo in grupos:
        itens = sorted((todos[x] for x in grupo if x in todos and x not in fora), key=prioridade)
        if len(itens) < 2:
            continue
        principal, resto = itens[0], itens[1:]
        veiculos = [v for v in dict.fromkeys(i["veiculo"] for i in resto) if v != principal["veiculo"]]
        if veiculos:
            tambem[principal["id"]] = veiculos
        fora |= {i["id"] for i in resto}
    return {k: [i for i in v if i["id"] not in fora] for k, v in sel.items()}, tambem


def periodo_texto(inicio: str, fim: str, lang: str) -> str:
    a, b = datetime.fromisoformat(inicio).astimezone(TZ), datetime.fromisoformat(fim).astimezone(TZ)
    a = a + timedelta(seconds=1)  # o início é exclusivo
    meses = TXT[lang]["meses"]
    if lang == "en":
        if a.month == b.month and a.year == b.year:
            return f"{meses[b.month - 1]} {a.day}–{b.day}, {b.year}"
        return f"{meses[a.month - 1]} {a.day} – {meses[b.month - 1]} {b.day}, {b.year}"
    if a.month == b.month and a.year == b.year:
        return f"{a.day} a {b.day} de {meses[b.month - 1]} de {b.year}"
    return f"{a.day} de {meses[a.month - 1]} a {b.day} de {meses[b.month - 1]} de {b.year}"


# ───────────────────────── geração ─────────────────────────

def carregar(meta: Path) -> list[dict]:
    return json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else []


def salvar(meta: Path, registros: list[dict]) -> None:
    """Grava só datas e contagens: nada do conteúdo do relatório vai para o repositório público."""
    publicos = [{k: r[k] for k in ("data", "inicio", "fim", "itens") if k in r} for r in registros]
    publicos.sort(key=lambda r: r["data"], reverse=True)
    meta.parent.mkdir(parents=True, exist_ok=True)
    meta.write_text(json.dumps(publicos, ensure_ascii=False, indent=1), encoding="utf-8")


def gerar(items: list[dict], client, agora: datetime, meta: Path) -> dict | None:
    """Monta o relatório da semana (em memória) e registra suas datas. Retorna o relatório completo."""
    from .classify import write_overview

    data_label = agora.astimezone(TZ).date().isoformat()
    registros = [r for r in carregar(meta) if r["data"] != data_label]  # refazer no mesmo dia substitui
    anteriores = sorted(registros, key=lambda r: r["fim"], reverse=True)
    inicio = datetime.fromisoformat(anteriores[0]["fim"]) if anteriores else agora - timedelta(days=7)
    sel = selecionar(items, inicio, agora)
    if not any(sel.values()):
        log.info("Relatório: nenhum item relevante no período; não gerado.")
        return None
    periodo = periodo_texto(inicio.isoformat(), agora.isoformat(), "pt")
    panorama, tambem = "", {}
    if client is not None:
        from .classify import agrupar_repetidos
        sel, tambem = juntar_repetidos(sel, agrupar_repetidos(client, [i for v in sel.values() for i in v]))
        panorama = write_overview(client, [i for i in sel["destaques"] + sel["internacional"] if i.get("ia")], periodo)
    rel = {
        "data": data_label, "inicio": inicio.isoformat(), "fim": agora.isoformat(), "panorama": panorama,
        "itens": sum(len(v) for v in sel.values()), "tambem": tambem,
        **{k: [i["id"] for i in v] for k, v in sel.items()},
    }
    salvar(meta, registros + [rel])
    log.info("Relatório %s: %d destaques, %d internacionais.", data_label, len(sel["destaques"]),
             len(sel["internacional"]))
    return rel


def traduzir_panorama(rel: dict) -> None:
    """Versão em inglês do panorama (DeepL). Sem tradução, o relatório em inglês sai sem panorama."""
    from .translate import TraducaoIndisponivel, criar_tradutor, traduzir_boletins
    try:
        traduzir_boletins([rel], criar_tradutor())
    except TraducaoIndisponivel as exc:
        log.warning("Panorama não traduzido: %s", exc)
    except Exception as exc:  # noqa: BLE001
        log.error("Falha ao traduzir o panorama: %s", exc)


# ───────────────────────── textos do item ─────────────────────────

def _txt(item: dict, lang: str) -> dict:
    ia = item.get("ia") or {}
    if lang == "en":
        en = item.get("en") or {}
        return {"titulo": en.get("titulo") or item["titulo"], "resumo": en.get("resumo", ""),
                "impacto": en.get("por_que_importa", "")}
    return {"titulo": (item.get("pt") or {}).get("titulo") or item["titulo"], "resumo": ia.get("resumo", ""),
            "impacto": ia.get("por_que_importa", "")}


def _data_curta(item: dict, lang: str) -> str:
    quando = item.get("publicado_em")
    if not quando:
        return ""
    d = datetime.fromisoformat(quando).astimezone(TZ)
    return f"{TXT['en']['meses'][d.month - 1][:3]} {d.day}" if lang == "en" else f"{d.day:02d}/{d.month:02d}"


def _meta(rel: dict, item: dict, lang: str) -> str:
    """Linha de fonte: veículo, data, curadoria e outros veículos que noticiaram o mesmo fato."""
    t = TXT[lang]
    partes = [f"{item['veiculo']}, {_data_curta(item, lang)}"]
    if item.get("manual"):
        partes.append(t["curadoria"])
    if item.get("assinatura"):
        partes.append(t["assinatura"])
    outros = (rel.get("tambem") or {}).get(item["id"]) or []
    if outros:
        partes.append(f"{t['tambem']} {', '.join(outros)}")
    return " · ".join(partes)


def _secoes(rel: dict, por_id: dict, lang: str) -> list[tuple[str, str, list[dict]]]:
    """[(chave_cor, título da seção, itens)] na ordem do relatório."""
    t = TXT[lang]
    destaques = [por_id[i] for i in rel.get("destaques", []) if i in por_id]
    secoes = []
    for cat in ORDEM:
        sub = [i for i in destaques if _cat(i) == cat]
        if sub:
            secoes.append((cat, t["cat"][cat], sub))
    inter = [por_id[i] for i in rel.get("internacional", []) if i in por_id]
    if inter:
        secoes.append(("internacional", t["internacional"], inter))
    return secoes


def _outros(rel: dict, por_id: dict) -> list[dict]:
    return [por_id[i] for i in rel.get("outros", []) if i in por_id]


def _panorama(rel: dict, lang: str) -> str:
    return (rel.get("panorama_en") if lang == "en" else rel.get("panorama")) or ""


def _site(lang: str) -> str:
    site = os.environ.get("SITE_URL", "").rstrip("/")
    return f"{site}/?lang=en" if site and lang == "en" else site


# ───────────────────────── Markdown ─────────────────────────

def markdown(rel: dict, por_id: dict, lang: str) -> str:
    t = TXT[lang]
    linhas = [f"# {t['relatorio']} · {t['titulo']}", "", f"**{periodo_texto(rel['inicio'], rel['fim'], lang)}**", ""]
    if _panorama(rel, lang):
        linhas += [p for par in _panorama(rel, lang).split("\n") if par.strip() for p in (par.strip(), "")]
    secoes = _secoes(rel, por_id, lang)
    if not secoes:
        linhas += [f"_{t['vazio']}_", ""]
    for _, titulo, itens in secoes:
        linhas += [f"## {titulo}", ""]
        for i in itens:
            tx = _txt(i, lang)
            linhas.append(f"**[{tx['titulo']}]({i['url']})**  ")
            linhas.append(_meta(rel, i, lang))
            linhas.append("")
            if tx["resumo"]:
                linhas += [tx["resumo"], ""]
            if tx["impacto"]:
                linhas += [f"> **{t['impacto']}** {tx['impacto']}", ""]
    outros = _outros(rel, por_id)
    if outros:
        linhas += [f"## {t['outros']}", ""]
        linhas += [f"- [{_txt(i, lang)['titulo']}]({i['url']}) ({i['veiculo']})" for i in outros]
        linhas.append("")
    linhas += ["---", "", f"_{t['aviso']}_"]
    if _site(lang):
        linhas += ["", f"[{t['ver_site']}]({_site(lang)})"]
    return "\n".join(linhas) + "\n"


# ───────────────────────── HTML (newsletter e e-mail) ─────────────────────────

def html(rel: dict, por_id: dict, lang: str) -> str:
    """HTML com estilos embutidos: funciona colado em Substack, beehiiv, Gmail etc."""
    t = TXT[lang]
    p = ['<div style="font-family:Georgia,\'Times New Roman\',serif;max-width:640px;color:#1b2430;line-height:1.55">',
         f'<p style="font-family:Arial,sans-serif;font-size:13px;color:#5a6472;margin:0">{escape(t["titulo"])}</p>',
         f'<h1 style="font-family:Fraunces,Georgia,serif;font-size:26px;margin:4px 0 2px">{escape(t["relatorio"])}</h1>',
         f'<p style="font-family:Arial,sans-serif;font-size:14px;color:#5a6472;margin:0 0 18px">'
         f'{escape(periodo_texto(rel["inicio"], rel["fim"], lang))}</p>']
    for par in _panorama(rel, lang).split("\n"):
        if par.strip():
            p.append(f'<p style="font-size:16px;margin:0 0 12px">{escape(par.strip())}</p>')
    secoes = _secoes(rel, por_id, lang)
    if not secoes:
        p.append(f'<p style="color:#5a6472"><em>{escape(t["vazio"])}</em></p>')
    for cor, titulo, itens in secoes:
        p.append(f'<h2 style="font-family:Fraunces,Georgia,serif;font-size:18px;color:{CORES[cor]};'
                 f'border-bottom:2px solid {CORES[cor]};padding-bottom:4px;margin:26px 0 12px">{escape(titulo)}</h2>')
        for i in itens:
            tx = _txt(i, lang)
            p.append(f'<div style="margin:0 0 16px;padding-left:12px;border-left:3px solid {CORES[cor]}">')
            p.append(f'<a href="{escape(i["url"])}" style="font-family:Fraunces,Georgia,serif;font-size:17px;'
                     f'font-weight:bold;color:#1b2430;text-decoration:none">{escape(tx["titulo"])}</a>')
            p.append(f'<div style="font-family:Arial,sans-serif;font-size:12px;color:#5a6472;margin:2px 0 6px">'
                     f'{escape(_meta(rel, i, lang))}</div>')
            if tx["resumo"]:
                p.append(f'<div style="font-size:15px">{escape(tx["resumo"])}</div>')
            if tx["impacto"]:
                p.append(f'<div style="font-size:14px;margin-top:8px;padding:8px 11px;border-radius:6px;'
                         f'background:{_clara(CORES[cor])}"><strong style="color:{CORES[cor]}">'
                         f'{escape(t["impacto"])}</strong> {escape(tx["impacto"])}</div>')
            p.append("</div>")
    outros = _outros(rel, por_id)
    if outros:
        p.append(f'<h2 style="font-family:Arial,sans-serif;font-size:15px;margin:26px 0 8px">{escape(t["outros"])}</h2><ul style="padding-left:18px;font-size:14px">')
        p += [f'<li><a href="{escape(i["url"])}" style="color:#1d4f91">{escape(_txt(i, lang)["titulo"])}</a> '
              f'({escape(i["veiculo"])})</li>' for i in outros]
        p.append("</ul>")
    p.append(f'<p style="font-family:Arial,sans-serif;font-size:12px;color:#5a6472;margin-top:28px;border-top:1px solid #d5dbe2;padding-top:10px">{escape(t["aviso"])}')
    if _site(lang):
        p.append(f'<br><a href="{escape(_site(lang))}" style="color:#1d4f91">{escape(t["ver_site"])}</a>')
    p.append("</p></div>")
    return "\n".join(p)


# ───────────────────────── PDF ─────────────────────────

def _clara(hex_cor: str, forca: float = 0.13) -> str:
    """Versão clarinha (pastel) de uma cor, misturada com branco: fundo da caixa "Por que importa"."""
    h = hex_cor.lstrip("#")
    return "#" + "".join(f"{round(255 - (255 - int(h[i:i + 2], 16)) * forca):02x}" for i in (0, 2, 4))


def _limpo(texto: str) -> str:
    """Troca letras estilizadas de redes sociais pelas comuns e tira símbolos que a fonte do PDF não tem.

    Não usa NFKC no texto todo, que transformaria "nº" em "no" e "1º" em "1o"."""
    from .fetch import plain_letters
    texto = plain_letters(texto or "")
    return "".join(c if ord(c) < 0x2500 or c in "€" else " " for c in texto)


def pdf(rel: dict, por_id: dict, lang: str, destino: Path) -> None:
    from reportlab import rl_config
    rl_config.invariant = 1  # PDF idêntico para o mesmo conteúdo (sem data de criação variável)
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    # Fraunces nos títulos e Public Sans no texto, as mesmas fontes do site (licença OFL, em monitor/fonts).
    fontes = Path(__file__).parent / "fonts"
    for nome, arq in [("Fraunces", "Fraunces-SemiBold.ttf"), ("PublicSans", "PublicSans-Regular.ttf"),
                      ("PublicSans-Bold", "PublicSans-SemiBold.ttf")]:
        if nome not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(nome, str(fontes / arq)))
    pdfmetrics.registerFontFamily("PublicSans", normal="PublicSans", bold="PublicSans-Bold",
                                  italic="PublicSans", boldItalic="PublicSans-Bold")

    t = TXT[lang]
    tinta, cinza = colors.HexColor("#1b2430"), colors.HexColor("#5a6472")
    est = {
        "marca": ParagraphStyle("marca", fontName="PublicSans", fontSize=9, textColor=cinza, leading=12),
        "h1": ParagraphStyle("h1", fontName="Fraunces", fontSize=24, leading=28, textColor=tinta, spaceAfter=2),
        "periodo": ParagraphStyle("periodo", fontName="PublicSans", fontSize=11, textColor=cinza, leading=14, spaceAfter=12),
        "corpo": ParagraphStyle("corpo", fontName="PublicSans", fontSize=10, leading=15.5, textColor=tinta, spaceAfter=7,
                                alignment=TA_LEFT),
        "item": ParagraphStyle("item", fontName="Fraunces", fontSize=11.5, leading=15, textColor=tinta),
        "meta": ParagraphStyle("meta", fontName="PublicSans", fontSize=8, leading=11, textColor=cinza, spaceAfter=3),
        "resumo": ParagraphStyle("resumo", fontName="PublicSans", fontSize=9.5, leading=13.5, textColor=tinta),
        "impacto": ParagraphStyle("impacto", fontName="PublicSans", fontSize=9, leading=13, textColor=tinta),
        "lista": ParagraphStyle("lista", fontName="PublicSans", fontSize=9, leading=13, textColor=tinta, leftIndent=8,
                                spaceAfter=2),
        "aviso": ParagraphStyle("aviso", fontName="PublicSans", fontSize=8, leading=11, textColor=cinza),
    }

    def P(texto, estilo):
        return Paragraph(escape(_limpo(texto)), est[estilo])

    corpo = [P(t["titulo"], "marca"), P(t["relatorio"], "h1"),
             P(periodo_texto(rel["inicio"], rel["fim"], lang), "periodo")]
    for par in _panorama(rel, lang).split("\n"):
        if par.strip():
            corpo.append(P(par.strip(), "corpo"))
    secoes = _secoes(rel, por_id, lang)
    if not secoes:
        corpo.append(P(t["vazio"], "corpo"))
    for cor, titulo, itens in secoes:
        c = colors.HexColor(CORES[cor])
        cabecalho = [Spacer(1, 8), Paragraph(escape(titulo), ParagraphStyle(
            "sec", fontName="Fraunces", fontSize=14, leading=18, textColor=c)),
            HRFlowable(width="100%", thickness=1.5, color=c, spaceBefore=2, spaceAfter=8)]
        for n, i in enumerate(itens):
            tx = _txt(i, lang)
            bloco = [Paragraph(f'<link href="{escape(i["url"])}">{escape(_limpo(tx["titulo"]))}</link>', est["item"]),
                     P(_meta(rel, i, lang), "meta")]
            if tx["resumo"]:
                bloco.append(P(tx["resumo"], "resumo"))
            if tx["impacto"]:
                # "Por que importa" numa caixinha na cor clara da seção, com o rótulo em negrito na cor da seção
                caixa = Table([[Paragraph(f'<font name="PublicSans-Bold" color="{CORES[cor]}">{escape(t["impacto"])}</font> '
                                          f'{escape(_limpo(tx["impacto"]))}', est["impacto"])]],
                              colWidths=[170 * mm - 15])  # mesma largura do texto do item
                caixa.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(_clara(CORES[cor]))),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]))
                bloco += [Spacer(1, 5), caixa]
            tabela = Table([[bloco]], colWidths=[170 * mm])
            tabela.setStyle(TableStyle([
                ("LINEBEFORE", (0, 0), (0, 0), 2.5, c), ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ]))
            # o título da seção nunca fica sozinho no pé da página: vai junto com o primeiro item
            corpo += [KeepTogether((cabecalho if n == 0 else []) + [tabela]), Spacer(1, 9)]
    outros = _outros(rel, por_id)
    if outros:
        corpo += [Spacer(1, 6), Paragraph(escape(t["outros"]), ParagraphStyle(
            "sec2", fontName="Fraunces", fontSize=12.5, leading=15, textColor=tinta, spaceAfter=4))]
        corpo += [Paragraph(f'• <link href="{escape(i["url"])}">{escape(_limpo(_txt(i, lang)["titulo"]))}</link> '
                            f'({escape(_limpo(i["veiculo"]))})', est["lista"]) for i in outros]
    fecho = [Spacer(1, 14), HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#d5dbe2"), spaceAfter=6),
             P(t["aviso"], "aviso")]
    # o aviso final não fica sozinho numa página: vai junto com a última linha antes dele
    corpo = corpo[:-1] + [KeepTogether([corpo[-1]] + fecho)] if corpo else fecho

    site = _site(lang)

    def rodape(canvas, doc):
        canvas.saveState()
        canvas.setFont("PublicSans", 7.5)
        canvas.setFillColor(cinza)
        canvas.drawString(20 * mm, 12 * mm, _limpo(f"{t['titulo']} · {site}" if site else t["titulo"]))
        canvas.drawRightString(190 * mm, 12 * mm, f"{t['pagina']} {doc.page}")
        canvas.restoreState()

    destino.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(destino), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=20 * mm,
                            title=f"{t['relatorio']} · {t['titulo']} · {rel['data']}", author=t["titulo"],
                            lang="pt-BR" if lang == "pt" else "en")
    doc.build(corpo, onFirstPage=rodape, onLaterPages=rodape)


# ───────────────────────── arquivos e envio ─────────────────────────

def gerar_arquivos(rel: dict, items: list[dict], pasta: Path) -> list[Path]:
    """Escreve os seis arquivos do relatório em `pasta` (fora do repositório). Retorna os caminhos."""
    por_id = {i["id"]: i for i in items}
    pasta.mkdir(parents=True, exist_ok=True)
    arquivos = []
    for lang in ("pt", "en"):
        base = pasta / f"{rel['data']}-{lang}"
        try:
            pdf(rel, por_id, lang, base.with_suffix(".pdf"))
            arquivos.append(base.with_suffix(".pdf"))
        except Exception as exc:  # noqa: BLE001 — um PDF com problema não deve impedir o resto
            log.error("PDF %s não gerado: %s", base.name, exc)
        base.with_suffix(".md").write_text(markdown(rel, por_id, lang), encoding="utf-8")
        base.with_suffix(".html").write_text(html(rel, por_id, lang), encoding="utf-8")
        arquivos += [base.with_suffix(".md"), base.with_suffix(".html")]
    return arquivos


def destinatarios() -> list[str]:
    bruto = os.environ.get("RELATORIO_PARA") or os.environ.get("BOLETIM_PARA") or ""
    return [a.strip() for a in bruto.replace(";", ",").split(",") if a.strip()]


def email_configurado() -> bool:
    return bool(os.environ.get("SMTP_HOST") and destinatarios())


def enviar_email(rel: dict, items: list[dict], arquivos: list[Path]) -> int:
    """Envia o relatório (HTML em português no corpo, PDFs e textos anexados). Retorna nº de destinatários."""
    import smtplib
    from email.message import EmailMessage
    from email.utils import format_datetime

    para = destinatarios()
    por_id = {i["id"]: i for i in items}
    msg = EmailMessage()
    msg["Subject"] = f"Relatório semanal ECA Digital · {periodo_texto(rel['inicio'], rel['fim'], 'pt')}"
    msg["From"] = os.environ.get("RELATORIO_DE") or os.environ.get("BOLETIM_DE") or os.environ.get("SMTP_USER", "")
    msg["To"] = msg["From"]
    msg["Bcc"] = ", ".join(para)  # cada destinatário vê só o próprio endereço
    msg["Date"] = format_datetime(datetime.now(TZ))
    msg.set_content(markdown(rel, por_id, "pt"))
    msg.add_alternative(html(rel, por_id, "pt"), subtype="html")
    tipos = {".pdf": ("application", "pdf"), ".md": ("text", "markdown"), ".html": ("text", "html")}
    for arq in arquivos:
        principal, sub = tipos[arq.suffix]
        msg.add_attachment(arq.read_bytes(), maintype=principal, subtype=sub, filename=arq.name)
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT") or "587"), timeout=60) as smtp:
        smtp.starttls()
        if os.environ.get("SMTP_USER"):
            smtp.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
        smtp.send_message(msg)
    log.info("Relatório enviado para %d destinatário(s).", len(para))
    return len(para)
