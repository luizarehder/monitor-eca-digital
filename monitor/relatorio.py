"""Boletim semanal (Boletim ECA Digital): os itens de maior impacto prático na aplicação do ECA Digital.

Formato: a semana em poucas linhas, destaques com "Contexto", "Também na semana" e "No mundo".
Vai no corpo do e-mail e, no mesmo visual, em PDF anexado. Cada língua tem sua lista de destinatários:
RELATORIO_PARA recebe em português e RELATORIO_PARA_EN em inglês.

O relatório é PRIVADO: como o repositório e o site são públicos, ele nunca é gravado em docs/ nem salvo
no Git. É gerado no servidor do GitHub Actions, numa pasta temporária (saida/, ignorada pelo Git), e
enviado por e-mail com os arquivos anexados:

    AAAA-MM-DD-pt.pdf  AAAA-MM-DD-en.pdf    PDF no mesmo visual do e-mail (anexado)
    AAAA-MM-DD-pt.md   AAAA-MM-DD-en.md     versão em texto (vai como alternativa ao HTML no e-mail)
    AAAA-MM-DD-pt.html AAAA-MM-DD-en.html   corpo do e-mail (HTML com estilos embutidos)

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
        "titulo": "Monitor ECA Digital", "relatorio": "Boletim ECA Digital", "edicao": "nº {n} · semana de {periodo}",
        "pan_t": "A semana em poucas linhas.", "mundo": "No mundo", "ver": "Ver tudo no Monitor",
        "assinatura_rodape": "Boletim ECA Digital, por Luiza Rehder.",
        "cat": {
            "jurisprudencia": "Decisões judiciais", "regulamentacao": "ANPD e regulamentação",
            "fiscalizacao": "Fiscalização e sanções", "legislacao": "Legislativo",
            "implementacao": "Plataformas", "sociedade_civil_academia": "Estudos e materiais",
            "debate_publico": "Notícias e debate",
        },
        "destaques": "Destaques", "internacional": "Panorama internacional",
        "outros": "Também na semana", "impacto": "Contexto:", "curadoria": "curadoria", "tambem": "também noticiado por", "assinatura": "requer assinatura",
        "vazio": "Nenhum item com impacto prático relevante nesta semana.",
        "aviso": ("Resumos gerados por IA a partir de títulos e trechos das fontes, com revisão humana. "
                  "Confira sempre a fonte original antes de citar."),
        "pagina": "Página",
        "meses": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
                  "outubro", "novembro", "dezembro"],
    },
    "en": {
        "titulo": "ECA Digital Monitor", "relatorio": "ECA Digital Bulletin", "edicao": "No. {n} · week of {periodo}",
        "pan_t": "The week in brief.", "mundo": "Around the world", "ver": "See everything on the Monitor",
        "assinatura_rodape": "ECA Digital Bulletin, by Luiza Rehder.",
        "cat": {
            "jurisprudencia": "Court decisions", "regulamentacao": "ANPD and regulation",
            "fiscalizacao": "Enforcement and sanctions", "legislacao": "Legislation",
            "implementacao": "Platforms", "sociedade_civil_academia": "Studies and resources",
            "debate_publico": "News and debate",
        },
        "destaques": "Highlights", "internacional": "International outlook",
        "outros": "Also this week", "impacto": "Context:", "curadoria": "curated", "tambem": "also reported by", "assinatura": "subscription required",
        "vazio": "No items with significant practical impact this week.",
        "aviso": ("AI-generated summaries based on source titles and excerpts, reviewed by a human editor, and "
                  "machine-translated from Portuguese. Always check the original source before citing."),
        "pagina": "Page",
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
    """Escolhe os itens publicados (e coletados) no período."""
    def no_periodo(i):
        if i.get("historico"):  # marcos históricos não são novidade da semana
            return False
        # Só o que aconteceu na semana: a data de publicação manda. Itens antigos adicionados agora (registro
        # histórico pela curadoria, por exemplo) ficam no site, mas não no boletim. Tolerância de 2 dias para
        # o que foi publicado logo antes do boletim anterior e só coletado depois dele.
        coletado = i.get("coletado_em") or i.get("publicado_em")
        publicado = i.get("publicado_em") or coletado
        if not coletado:
            return False
        return (inicio < datetime.fromisoformat(coletado) <= fim
                and inicio - timedelta(days=2) < datetime.fromisoformat(publicado) <= fim)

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


def data_fmt(d: datetime, lang: str) -> str:
    """Padrão do Monitor: DD/MM/AAAA em português e "December 18, 2026" em inglês."""
    return f"{TXT['en']['meses'][d.month - 1]} {d.day}, {d.year}" if lang == "en" else f"{d.day:02d}/{d.month:02d}/{d.year}"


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
    publicos = [{k: r[k] for k in ("data", "inicio", "fim", "itens", "numero", "pendente") if k in r} for r in registros]
    publicos.sort(key=lambda r: r["data"], reverse=True)
    meta.parent.mkdir(parents=True, exist_ok=True)
    meta.write_text(json.dumps(publicos, ensure_ascii=False, indent=1), encoding="utf-8")


def gerar(items: list[dict], client, agora: datetime, meta: Path) -> dict | None:
    """Monta o relatório da semana, só em memória. As datas são gravadas depois do envio (registrar_envio)."""
    from .classify import write_overview

    data_label = agora.astimezone(TZ).date().isoformat()
    todos = carregar(meta)
    registros = [r for r in todos if r["data"] != data_label]  # refazer no mesmo dia substitui
    anteriores = sorted(registros, key=lambda r: r["fim"], reverse=True)
    inicio = datetime.fromisoformat(anteriores[0]["fim"]) if anteriores else agora - timedelta(days=7)
    sel = selecionar(items, inicio, agora)
    if not any(sel.values()):
        log.info("Relatório: nenhum item relevante no período; não gerado.")
        return None
    periodo = periodo_curto(inicio.isoformat(), agora.isoformat(), "pt")
    panorama, tambem = "", {}
    if client is not None:
        from .classify import agrupar_repetidos
        sel, tambem = juntar_repetidos(sel, agrupar_repetidos(client, [i for v in sel.values() for i in v]))
        panorama = write_overview(client, [i for i in sel["destaques"] + sel["internacional"] if i.get("ia")], periodo)
    rel = {
        "data": data_label, "inicio": inicio.isoformat(), "fim": agora.isoformat(), "panorama": panorama,
        "numero": len(registros) + 1,
        "itens": sum(len(v) for v in sel.values()), "tambem": tambem,
        **{k: [i["id"] for i in v] for k, v in sel.items()},
    }
    if os.environ.get("RELATORIO_TESTE") == "true":
        rel["teste"] = True  # envio de teste (execução manual): não conta como edição nem muda o período da próxima
    else:
        # nova tentativa no mesmo dia: só para as línguas que ficaram sem o e-mail
        pendente = next((r["pendente"] for r in todos if r["data"] == data_label and r.get("pendente")), None)
        if pendente:
            rel["linguas"] = pendente
    log.info("Relatório %s: %d destaques, %d internacionais.", data_label, len(sel["destaques"]),
             len(sel["internacional"]))
    return rel


def registrar_envio(rel: dict, meta: Path, exigir_envio: bool = True) -> None:
    """Grava a edição depois do envio. Se nenhum e-mail saiu, não grava nada, e a próxima varredura do dia tenta
    de novo. Se só uma língua saiu, a outra fica em "pendente", para a nova tentativa não repetir a que já foi."""
    if rel.get("teste") or (exigir_envio and not rel.get("enviadas")):
        return
    registro = {**rel, "pendente": rel["faltam"]} if rel.get("faltam") else rel
    salvar(meta, [r for r in carregar(meta) if r["data"] != rel["data"]] + [registro])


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
    return data_fmt(d, lang)


NORMAS_ROT = {
    "pt": {"lgpd": "LGPD", "pl_ia": "PL da IA", "classificacao_indicativa": "Classificação indicativa",
           "regulacao_plataformas": "Regulação de plataformas", "celulares_escolas": "Celulares nas escolas",
           "apostas_jogos": "Apostas e loot boxes", "publicidade_infantil": "Publicidade infantil"},
    "en": {"lgpd": "LGPD (data protection)", "pl_ia": "AI bill", "classificacao_indicativa": "Age ratings",
           "regulacao_plataformas": "Platform regulation", "celulares_escolas": "Phones in schools",
           "apostas_jogos": "Betting and loot boxes", "publicidade_infantil": "Advertising to children"},
}
ETIQUETAS_ROT = {
    "pt": {"curadoria": "Curadoria", "norma": "Normas relacionadas", "assinatura": "Requer assinatura"},
    "en": {"curadoria": "Curated", "norma": "Related laws", "assinatura": "Subscription required"},
}
# mesmas cores e emojis das etiquetas do site: (emoji, cor do texto, cor do fundo)
ETIQUETAS_ESTILO = {"curadoria": ("📌", "#2C6E4F", "#D4F1E2"), "norma": ("⚖️", "#0F6B74", "#D0F0F2"),
                    "assinatura": ("🔒", "#7D5200", "#FDEEC2")}


def _etiquetas(item: dict, lang: str) -> list[tuple[str, str]]:
    """Etiquetas do item, como no site: [(tipo, texto)]."""
    rot, saida = ETIQUETAS_ROT[lang], []
    if item.get("manual"):
        saida.append(("curadoria", rot["curadoria"]))
    norma = (item.get("ia") or {}).get("norma")
    if norma and norma != "eca_digital":
        saida.append(("norma", f'{rot["norma"]} · {NORMAS_ROT[lang].get(norma, norma)}'))
    if item.get("assinatura"):
        saida.append(("assinatura", rot["assinatura"]))
    return saida


def _etiquetas_html(item: dict, lang: str) -> str:
    return "".join(f'<span style="display:inline-block;font-size:12px;font-weight:600;color:{ETIQUETAS_ESTILO[k][1]};'
                   f'background:{ETIQUETAS_ESTILO[k][2]};border-radius:999px;padding:1px 9px;margin:0 6px 4px 0;'
                   f'white-space:nowrap">{ETIQUETAS_ESTILO[k][0]} {escape(txt)}</span>'
                   for k, txt in _etiquetas(item, lang))


def _etiquetas_md(item: dict, lang: str) -> str:
    return " ".join(f"{ETIQUETAS_ESTILO[k][0]} {txt}" for k, txt in _etiquetas(item, lang))


def _meta(rel: dict, item: dict, lang: str) -> str:
    """Linha de fonte: veículo, data e outros veículos que noticiaram o mesmo fato (etiquetas vêm à parte)."""
    t = TXT[lang]
    partes = [f"{item['veiculo']}, {_data_curta(item, lang)}"]
    outros = (rel.get("tambem") or {}).get(item["id"]) or []
    if outros:
        partes.append(f"{t['tambem']} {', '.join(outros)}")
    return " · ".join(partes)


def _outros(rel: dict, por_id: dict) -> list[dict]:
    return [por_id[i] for i in rel.get("outros", []) if i in por_id]


def _panorama(rel: dict, lang: str) -> str:
    return (rel.get("panorama_en") if lang == "en" else rel.get("panorama")) or ""


def _site(lang: str) -> str:
    site = os.environ.get("SITE_URL", "").rstrip("/")
    return f"{site}/?lang=en" if site and lang == "en" else site


# ───────────────────────── partes comuns do boletim ─────────────────────────

ROXO, TINTA, CINZA, FUNDO_PAN, LINHA, ESCURO, LILAS = ("#5b3fa8", "#221e2c", "#6b6478", "#f4f0fd", "#e2dfea",
                                                       "#221e2c", "#c4b5fd")


def periodo_curto(inicio: str, fim: str, lang: str) -> str:
    """"11/12/2026 a 18/12/2026" (PT) ou "December 11 – December 18, 2026" (EN)."""
    a = datetime.fromisoformat(inicio).astimezone(TZ) + timedelta(seconds=1)
    b = datetime.fromisoformat(fim).astimezone(TZ)
    if lang == "en":
        m = TXT["en"]["meses"]
        inicio_txt = f"{m[a.month - 1]} {a.day}" + ("" if a.year == b.year else f", {a.year}")
        return f"{inicio_txt} – {data_fmt(b, 'en')}"
    return f"{data_fmt(a, 'pt')} a {data_fmt(b, 'pt')}"


def _edicao(rel: dict, lang: str) -> str:
    return TXT[lang]["edicao"].format(n=rel.get("numero") or 1, periodo=periodo_curto(rel["inicio"], rel["fim"], lang))


def assunto(rel: dict, lang: str) -> str:
    teste = ("[Teste] " if lang == "pt" else "[Test] ") if rel.get("teste") else ""
    return f"{teste}{TXT[lang]['relatorio']} · {_edicao(rel, lang)}"


def _destaques(rel: dict, por_id: dict) -> list[dict]:
    itens = [por_id[i] for i in rel.get("destaques", []) if i in por_id]
    return sorted(itens, key=lambda i: ORDEM.index(_cat(i)) if _cat(i) in ORDEM else 99)


def _mundo(rel: dict, por_id: dict) -> list[dict]:
    return [por_id[i] for i in rel.get("internacional", []) if i in por_id]


def _rotulo(item: dict, lang: str) -> str:
    return TXT[lang]["cat"].get(_cat(item), "")


def _cor(item: dict) -> str:
    return CORES.get(_cat(item), CORES["internacional"])


# ───────────────────────── Markdown (texto puro) ─────────────────────────

def markdown(rel: dict, por_id: dict, lang: str) -> str:
    t = TXT[lang]
    linhas = [f"# {t['relatorio']}", "", f"**{_edicao(rel, lang)}**", ""]
    if _panorama(rel, lang):
        linhas += [f"**{t['pan_t']}** " + " ".join(p.strip() for p in _panorama(rel, lang).split("\n") if p.strip()), ""]
    destaques = _destaques(rel, por_id)
    linhas += [f"## {t['destaques']}", ""]
    if not destaques:
        linhas += [f"_{t['vazio']}_", ""]
    for i in destaques:
        tx = _txt(i, lang)
        linhas += [f"_{_rotulo(i, lang)}_  ", f"**[{tx['titulo']}]({i['url']})**  ", _meta(rel, i, lang)
                   + (f"  \n{_etiquetas_md(i, lang)}" if _etiquetas(i, lang) else ""), ""]
        if tx["resumo"]:
            linhas += [tx["resumo"], ""]
        if tx["impacto"]:
            linhas += [f"> **{t['impacto']}** {tx['impacto']}", ""]
    for titulo, itens in ((t["outros"], _outros(rel, por_id)), (t["mundo"], _mundo(rel, por_id))):
        if itens:
            linhas += [f"## {titulo}", ""] + [f"- [{_txt(i, lang)['titulo']}]({i['url']}) ({i['veiculo']})"
                                                     + (f" {_etiquetas_md(i, lang)}" if _etiquetas(i, lang) else "") for i in itens] + [""]
    if _site(lang):
        linhas += [f"[{t['ver']}]({_site(lang)})", ""]
    linhas += ["---", "", t["assinatura_rodape"], "", f"_{t['aviso']}_"]
    return "\n".join(linhas) + "\n"


# ───────────────────────── HTML (corpo do e-mail) ─────────────────────────

def html(rel: dict, por_id: dict, lang: str) -> str:
    """Corpo do e-mail. Feito com tabelas e estilos embutidos, que é o que os leitores de e-mail aceitam."""
    t = TXT[lang]
    serif, sans = "Fraunces,Georgia,'Times New Roman',serif", "'Instrument Sans',Arial,Helvetica,sans-serif"
    site = _site(lang)
    raiz = os.environ.get("SITE_URL", "").rstrip("/")
    icone = (f'<td width="56" valign="middle"><img src="{escape(raiz)}/apple-touch-icon.png" width="44" height="44" '
             f'alt="" style="display:block;border-radius:10px"></td>') if raiz else ""
    p = [f'<!doctype html><html lang="{"pt-BR" if lang == "pt" else "en"}"><head><meta charset="utf-8">'
         f'<meta name="viewport" content="width=device-width">'
         '<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&amp;family=Instrument+Sans:wght@400;600&amp;display=swap" rel="stylesheet">'
         f'<title>{escape(assunto(rel, lang))}</title></head>',
         f'<body style="margin:0;padding:0;background:#f8f6fb">',
         f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f8f6fb"><tr><td align="center" style="padding:24px 10px">',
         f'<table role="presentation" width="620" cellpadding="0" cellspacing="0" style="width:100%;max-width:620px;background:#ffffff;'
         f'border:1px solid {LINHA};border-radius:14px;border-collapse:separate;overflow:hidden;font-family:{sans};color:{TINTA}">',
         f'<tr><td style="background:{ESCURO};padding:22px 28px;border-radius:14px 14px 0 0">'
         f'<table role="presentation" cellpadding="0" cellspacing="0"><tr>{icone}<td valign="middle">'
         f'<div style="font-family:{serif};font-weight:600;font-size:24px;line-height:1.2;color:#ece8f4">{escape(t["relatorio"])}</div>'
         f'<div style="font-size:13px;font-weight:600;color:{LILAS};margin-top:3px">{escape(_edicao(rel, lang))}</div>'
         f'</td></tr></table></td></tr>',
         '<tr><td style="padding:22px 28px">']
    if _panorama(rel, lang):
        texto = " ".join(x.strip() for x in _panorama(rel, lang).split("\n") if x.strip())
        p.append(f'<div style="background:{FUNDO_PAN};border-radius:10px;padding:14px 16px;font-size:15px;line-height:1.55">'
                 f'<strong style="color:{ROXO}">{escape(t["pan_t"])}</strong> {escape(texto)}</div>')
    h2 = f'font-family:{serif};font-weight:600;font-size:18px;margin:24px 0 10px;color:{TINTA}'
    p.append(f'<h2 style="{h2}">{escape(t["destaques"])}</h2>')
    destaques = _destaques(rel, por_id)
    if not destaques:
        p.append(f'<p style="color:{CINZA}"><em>{escape(t["vazio"])}</em></p>')
    for i in destaques:
        tx, cor = _txt(i, lang), _cor(i)
        p.append(f'<div style="border-left:4px solid {cor};padding:2px 0 2px 14px;margin:0 0 18px">'
                 f'<div style="font-size:12px;font-weight:600;color:{cor}">{escape(_rotulo(i, lang))}</div>'
                 f'<a href="{escape(i["url"])}" style="display:block;font-family:{serif};font-weight:600;font-size:16.5px;'
                 f'line-height:1.3;color:{TINTA};text-decoration:none;margin:3px 0 4px">{escape(tx["titulo"])}</a>'
                 f'<div style="font-size:12.5px;color:{CINZA};margin:0 0 6px">{escape(_meta(rel, i, lang))}</div>')
        if _etiquetas(i, lang):
            p.append(f'<div style="margin:0 0 4px">{_etiquetas_html(i, lang)}</div>')
        if tx["resumo"]:
            p.append(f'<div style="font-size:14px;line-height:1.5;margin:0 0 6px">{escape(tx["resumo"])}</div>')
        if tx["impacto"]:
            p.append(f'<div style="background:{_clara(cor)};border-radius:6px;padding:7px 10px;font-size:13.5px;line-height:1.45">'
                     f'<strong>{escape(t["impacto"])}</strong> {escape(tx["impacto"])}</div>')
        p.append("</div>")
    for titulo, itens in ((t["outros"], _outros(rel, por_id)), (t["mundo"], _mundo(rel, por_id))):
        if itens:
            p.append(f'<h2 style="{h2}">{escape(titulo)}</h2><ul style="padding-left:18px;margin:0;font-size:14px;line-height:1.5">')
            p += [f'<li style="margin-bottom:6px"><a href="{escape(i["url"])}" style="color:{ROXO}">{escape(_txt(i, lang)["titulo"])}</a> '
                  f'<span style="color:{CINZA}">({escape(i["veiculo"])})</span> {_etiquetas_html(i, lang)}</li>' for i in itens]
            p.append("</ul>")
    if site:
        p.append(f'<div style="margin:22px 0 4px"><a href="{escape(site)}" style="display:inline-block;background:{ROXO};color:#ffffff;'
                 f'text-decoration:none;font-weight:600;padding:11px 20px;border-radius:999px">{escape(t["ver"])}</a></div>')
    p.append(f'</td></tr><tr><td style="border-top:1px solid {LINHA};padding:16px 28px;font-size:12px;line-height:1.5;color:{CINZA}">'
             f'{escape(t["assinatura_rodape"])} {escape(t["aviso"])}</td></tr></table></td></tr></table></body></html>')
    return "\n".join(p)


# ───────────────────────── PDF (mesmo visual do e-mail) ─────────────────────────

def _clara(hex_cor: str, forca: float = 0.13) -> str:
    """Versão clarinha (pastel) de uma cor, misturada com branco: fundo da caixa "Contexto"."""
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
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    # Fraunces nos títulos e Instrument Sans no texto, como no site (licença OFL, em monitor/fonts).
    fontes = Path(__file__).parent / "fonts"
    for nome, arq in [("Fraunces", "Fraunces-SemiBold.ttf"), ("Sans", "InstrumentSans-Regular.ttf"),
                      ("Sans-Bold", "InstrumentSans-SemiBold.ttf")]:
        if nome not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(nome, str(fontes / arq)))
    pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans", boldItalic="Sans-Bold")

    t = TXT[lang]
    W, H = A4
    MARGEM = 18 * mm
    LARG = W - 2 * MARGEM
    tinta, cinza, roxo = colors.HexColor(TINTA), colors.HexColor(CINZA), colors.HexColor(ROXO)
    est = {
        "pan": ParagraphStyle("pan", fontName="Sans", fontSize=11, leading=17, textColor=tinta),
        "h2": ParagraphStyle("h2", fontName="Fraunces", fontSize=14.5, leading=18, textColor=tinta, spaceBefore=14, spaceAfter=8),
        "rot": ParagraphStyle("rot", fontName="Sans-Bold", fontSize=8.8, leading=11),
        "item": ParagraphStyle("item", fontName="Fraunces", fontSize=12.5, leading=16, textColor=tinta, spaceBefore=2, spaceAfter=2),
        "meta": ParagraphStyle("meta", fontName="Sans", fontSize=9, leading=12, textColor=cinza, spaceAfter=4),
        "resumo": ParagraphStyle("resumo", fontName="Sans", fontSize=10.5, leading=15.5, textColor=tinta, spaceAfter=5),
        "why": ParagraphStyle("why", fontName="Sans", fontSize=10, leading=14.5, textColor=tinta),
        "lista": ParagraphStyle("lista", fontName="Sans", fontSize=10.5, leading=15, textColor=tinta, leftIndent=12,
                                bulletIndent=2, spaceAfter=4),
        "botao": ParagraphStyle("botao", fontName="Sans-Bold", fontSize=10.5, leading=13, textColor=colors.white),
        "rodape": ParagraphStyle("rodape", fontName="Sans", fontSize=8.5, leading=12, textColor=cinza),
    }
    E = lambda x: escape(_limpo(x))

    def caixa(conteudo, fundo, pad=(10, 12), raio=6, largura=LARG):
        tab = Table([[conteudo]], colWidths=[largura])
        tab.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(fundo)),
                                 ("LEFTPADDING", (0, 0), (-1, -1), pad[1]), ("RIGHTPADDING", (0, 0), (-1, -1), pad[1]),
                                 ("TOPPADDING", (0, 0), (-1, -1), pad[0]), ("BOTTOMPADDING", (0, 0), (-1, -1), pad[0] + 2),
                                 ("ROUNDEDCORNERS", [raio, raio, raio, raio])]))
        return tab

    pasta_emoji = Path(__file__).resolve().parent / "emoji"

    def etiquetas_pdf(item):
        """Etiquetas com emoji (imagem, pois a fonte não tem emojis) e as cores do site."""
        partes = []
        for k, txt in _etiquetas(item, lang):
            _, cor, fundo = ETIQUETAS_ESTILO[k]
            img = pasta_emoji / f"{k}.png"
            ico = f'<img src="{img}" width="8.5" height="8.5" valign="-1"/> ' if img.exists() else ""
            partes.append(f'{ico}<font name="Sans-Bold" color="{cor}" backColor="{fundo}">&nbsp;{E(txt)}&nbsp;</font>')
        return "&nbsp;&nbsp;".join(partes)

    ALTURA_TOPO = 34 * mm
    corpo = [Spacer(1, ALTURA_TOPO - 14 * mm + 8 * mm)]
    if _panorama(rel, lang):
        texto = " ".join(x.strip() for x in _panorama(rel, lang).split("\n") if x.strip())
        corpo.append(caixa(Paragraph(f'<font name="Sans-Bold" color="{ROXO}">{E(t["pan_t"])}</font> {E(texto)}', est["pan"]),
                           FUNDO_PAN, pad=(11, 14), raio=10))
    corpo.append(Paragraph(E(t["destaques"]), est["h2"]))
    destaques = _destaques(rel, por_id)
    if not destaques:
        corpo.append(Paragraph(E(t["vazio"]), est["resumo"]))
    for i in destaques:
        tx, cor = _txt(i, lang), _cor(i)
        bloco = [Paragraph(f'<font color="{cor}">{E(_rotulo(i, lang))}</font>', est["rot"]),
                 Paragraph(f'<link href="{escape(i["url"])}">{E(tx["titulo"])}</link>', est["item"]),
                 Paragraph(E(_meta(rel, i, lang)), est["meta"])]
        if _etiquetas(i, lang):
            bloco.append(Paragraph(etiquetas_pdf(i), est["meta"]))
        if tx["resumo"]:
            bloco.append(Paragraph(E(tx["resumo"]), est["resumo"]))
        if tx["impacto"]:
            bloco.append(caixa(Paragraph(f'<b>{E(t["impacto"])}</b> {E(tx["impacto"])}', est["why"]),
                               _clara(cor), pad=(5, 9), largura=LARG - 15))
        tab = Table([[bloco]], colWidths=[LARG])
        tab.setStyle(TableStyle([("LINEBEFORE", (0, 0), (0, 0), 3, colors.HexColor(cor)),
                                 ("LEFTPADDING", (0, 0), (-1, -1), 12), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                 ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
        corpo += [KeepTogether([tab]), Spacer(1, 11)]
    for titulo, itens in ((t["outros"], _outros(rel, por_id)), (t["mundo"], _mundo(rel, por_id))):
        if itens:
            linhas = [Paragraph(f'<link href="{escape(i["url"])}"><font color="{ROXO}"><u>{E(_txt(i, lang)["titulo"])}</u></font></link> '
                                f'<font color="{CINZA}">({E(i["veiculo"])})</font> {etiquetas_pdf(i)}', est["lista"], bulletText="•") for i in itens]
            corpo += [KeepTogether([Paragraph(E(titulo), est["h2"]), linhas[0]])] + linhas[1:]
    fecho = []
    site = _site(lang)
    if site:
        largura_botao = pdfmetrics.stringWidth(_limpo(t["ver"]), "Sans-Bold", 10.5) + 34
        botao = Table([[Paragraph(f'<link href="{escape(site)}">{E(t["ver"])}</link>', est["botao"])]], colWidths=[largura_botao])
        botao.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), roxo), ("ROUNDEDCORNERS", [14, 14, 14, 14]),
                                   ("LEFTPADDING", (0, 0), (-1, -1), 16), ("RIGHTPADDING", (0, 0), (-1, -1), 16),
                                   ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]))
        botao.hAlign = "LEFT"
        fecho += [Spacer(1, 14), botao]
    fecho += [Spacer(1, 14), Table([[""]], colWidths=[LARG], rowHeights=[1],
                                   style=[("LINEABOVE", (0, 0), (-1, -1), 0.6, colors.HexColor(LINHA))]),
              Spacer(1, 6), Paragraph(f'{E(t["assinatura_rodape"])} {E(t["aviso"])}', est["rodape"])]
    corpo.append(KeepTogether(fecho))

    raiz_docs = Path(__file__).resolve().parent.parent / "docs" / "icon-512.png"

    def topo(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor(ESCURO))
        canvas.rect(0, H - ALTURA_TOPO, W, ALTURA_TOPO, stroke=0, fill=1)
        x = MARGEM
        if raiz_docs.exists():
            canvas.drawImage(str(raiz_docs), x, H - ALTURA_TOPO + 8.5 * mm, 15 * mm, 15 * mm, mask="auto")
            x += 19 * mm
        canvas.setFillColor(colors.HexColor("#ece8f4"))
        canvas.setFont("Fraunces", 24)
        canvas.drawString(x, H - ALTURA_TOPO + 17 * mm, _limpo(t["relatorio"]))
        canvas.setFillColor(colors.HexColor(LILAS))
        canvas.setFont("Sans-Bold", 10.5)
        canvas.drawString(x, H - ALTURA_TOPO + 10.5 * mm, _limpo(_edicao(rel, lang)))
        canvas.restoreState()
        numero(canvas, doc)

    def numero(canvas, doc):
        canvas.saveState()
        canvas.setFont("Sans", 8)
        canvas.setFillColor(cinza)
        canvas.drawString(MARGEM, 10 * mm, _limpo(t["relatorio"] + " · " + _edicao(rel, lang)))
        canvas.drawRightString(W - MARGEM, 10 * mm, f"{t['pagina']} {doc.page}")
        canvas.restoreState()

    destino.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(destino), pagesize=A4, leftMargin=MARGEM, rightMargin=MARGEM,
                            topMargin=14 * mm, bottomMargin=18 * mm,
                            title=assunto(rel, lang), author="Luiza Rehder",
                            lang="pt-BR" if lang == "pt" else "en")
    doc.build(corpo, onFirstPage=topo, onLaterPages=numero)


# ───────────────────────── arquivos e envio ─────────────────────────

def gerar_arquivos(rel: dict, items: list[dict], pasta: Path) -> list[Path]:
    """Escreve os arquivos do boletim em `pasta` (fora do repositório). Retorna os caminhos."""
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


def _lista(nome: str) -> list[str]:
    bruto = os.environ.get(nome) or ""
    return [a.strip() for a in bruto.replace(";", ",").split(",") if a.strip()]


ARQUIVO_DESTINATARIOS = "saida/destinatarios/destinatarios.txt"


def ler_arquivo_destinatarios(caminho: Path) -> dict[str, list[str]]:
    """Lê a lista do repositório privado. Formato: seções [pt] e [en], um e-mail por linha; # é comentário.

    Aceita "Nome <email>" ou "email  # observação". Nada daqui vai para o log, só as contagens."""
    import re
    listas, secao = {"pt": [], "en": []}, "pt"
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.split("#", 1)[0].strip()
        marca = re.fullmatch(r"\[\s*(pt|en)\s*\]", linha, re.I)
        if marca:
            secao = marca.group(1).lower()
            continue
        listas[secao] += re.findall(r"[\w.+'-]+@[\w-]+(?:\.[\w-]+)+", linha)
    return listas


def destinatarios(lang: str | None = None) -> list[str] | dict[str, list[str]]:
    """Listas por língua. Vêm do arquivo do repositório privado (se a rotina o baixou) e dos secrets
    RELATORIO_PARA (português) e RELATORIO_PARA_EN (inglês); as duas fontes se somam, sem repetir."""
    listas = {"pt": _lista("RELATORIO_PARA") or _lista("BOLETIM_PARA"), "en": _lista("RELATORIO_PARA_EN")}
    arquivo = Path(os.environ.get("DESTINATARIOS_ARQUIVO") or ARQUIVO_DESTINATARIOS)
    if arquivo.exists():
        for k, v in ler_arquivo_destinatarios(arquivo).items():
            listas[k] = list(dict.fromkeys([e.lower() for e in listas[k] + v]))
    return listas[lang] if lang else listas


def email_configurado() -> bool:
    return bool(os.environ.get("SMTP_HOST") and any(destinatarios().values()))


def montar_email(rel: dict, items: list[dict], arquivos: list[Path], lang: str, para: list[str]):
    from email.message import EmailMessage
    from email.utils import format_datetime

    por_id = {i["id"]: i for i in items}
    msg = EmailMessage()
    msg["Subject"] = assunto(rel, lang)
    msg["From"] = os.environ.get("RELATORIO_DE") or os.environ.get("BOLETIM_DE") or os.environ.get("SMTP_USER", "")
    msg["To"] = msg["From"]
    msg["Bcc"] = ", ".join(para)  # cada destinatário vê só o próprio endereço
    msg["Date"] = format_datetime(datetime.now(TZ))
    msg.set_content(markdown(rel, por_id, lang))
    msg.add_alternative(html(rel, por_id, lang), subtype="html")
    nome_pdf = {"pt": "Boletim ECA Digital", "en": "ECA Digital Bulletin"}[lang]
    for arq in arquivos:
        if arq.suffix == ".pdf" and arq.stem.endswith(f"-{lang}"):
            msg.add_attachment(arq.read_bytes(), maintype="application", subtype="pdf",
                               filename=f"{nome_pdf} - {rel['data']}.pdf")
    return msg


def enviar_email(rel: dict, items: list[dict], arquivos: list[Path]) -> int:
    """Envia um e-mail por língua, cada um com o corpo e o PDF daquela língua. Retorna nº de destinatários.

    Anota em rel["enviadas"] e rel["faltam"] as línguas que saíram e as que não saíram (ver registrar_envio)."""
    import smtplib

    alvo = {k: v for k, v in destinatarios().items() if v and k in rel.get("linguas", ("pt", "en"))}
    rel["enviadas"], rel["faltam"] = [], list(alvo)
    total, erro = 0, None
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT") or "587"), timeout=60) as smtp:
        smtp.starttls()
        if os.environ.get("SMTP_USER"):
            smtp.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
        for lang, para in alvo.items():
            try:
                smtp.send_message(montar_email(rel, items, arquivos, lang, para))
            except Exception as exc:  # noqa: BLE001 — uma língua com problema não impede a outra
                log.error("Boletim (%s) não enviado: %s", lang, type(exc).__name__)  # sem endereços no log público
                erro = exc
                continue
            log.info("Boletim (%s) enviado para %d destinatário(s).", lang, len(para))
            rel["enviadas"].append(lang)
            rel["faltam"].remove(lang)
            total += len(para)
    if erro:
        raise RuntimeError(f"boletim não enviado em: {', '.join(rel['faltam'])} ({type(erro).__name__})")
    return total
