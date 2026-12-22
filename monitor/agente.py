"""Agente de curadoria: recebe só um link (ou um PDF anexado ao formulário) e preenche o item sozinho.

Fluxo: formulário "Adicionar por link" (issue) → a rotina de curadoria baixa a página ou o PDF → o Claude
lê o documento e devolve título, data, órgão, tipo, jurisdição, temas, resumo e "Contexto" →
o item entra no site e o agente responde na issue com o que preencheu. Para corrigir, basta editar a issue
e escrever a correção no campo "Observações"; a issue é processada de novo, mesmo já fechada.
"""

from __future__ import annotations

import base64
import json
import logging
import re
from datetime import datetime

import requests

from .classify import CATEGORIAS, GUIA, JURISDICOES, MODEL, TEMAS

log = logging.getLogger("monitor.agente")

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/124.0 Safari/537.36")
MAX_PDF_BYTES = 20 * 1024 * 1024   # a API aceita até 32 MB; folga para o base64
MAX_TEXTO = 15000                  # caracteres de páginas HTML enviados ao modelo

URL_RE = re.compile(r"https?://[^\s<>()\[\]\"'`]+")
ANEXO_RE = re.compile(r"https://github\.com/user-attachments/(?:files|assets)/[^\s<>()\[\]\"'`]+")


class DocumentoIndisponivel(RuntimeError):
    """Não deu para baixar ou ler o documento."""


def extrair_links(texto: str) -> list[str]:
    vistos, saida = set(), []
    for url in URL_RE.findall(texto or ""):
        url = url.rstrip(".,;:")
        if url not in vistos:
            vistos.add(url)
            saida.append(url)
    return saida


def anexos(texto: str) -> list[str]:
    return [u.rstrip(".,;:") for u in ANEXO_RE.findall(texto or "")]


def baixar(url: str, sessao: requests.Session | None = None, token: str = "") -> dict:
    """Baixa o documento. Retorna {"tipo": "pdf", "bytes": ...} ou {"tipo": "html", "texto": ..., "titulo": ...}.

    `token` (do GitHub) só é enviado para anexos em github.com, e só se o acesso sem ele falhar.
    """
    sessao = sessao or requests.Session()
    cabecalho = {"User-Agent": USER_AGENT, "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"}
    try:
        resp = sessao.get(url, headers=cabecalho, timeout=40, allow_redirects=True)
        if resp.status_code in (401, 403, 404) and token and ANEXO_RE.match(url):
            resp = sessao.get(url, headers={**cabecalho, "Authorization": f"Bearer {token}"}, timeout=40,
                              allow_redirects=True)
    except requests.RequestException as exc:
        raise DocumentoIndisponivel(f"o site não respondeu ({exc.__class__.__name__})") from exc
    if resp.status_code >= 400:
        raise DocumentoIndisponivel(f"o site recusou o acesso (HTTP {resp.status_code})")
    conteudo = resp.content
    tipo = resp.headers.get("content-type", "").lower()
    if conteudo[:5] == b"%PDF-" or "application/pdf" in tipo:
        if len(conteudo) > MAX_PDF_BYTES:
            raise DocumentoIndisponivel("o PDF é grande demais (mais de 20 MB)")
        return {"tipo": "pdf", "bytes": conteudo}
    import trafilatura

    html = resp.text
    texto = trafilatura.extract(html, include_comments=False, include_tables=True, favor_recall=True) or ""
    m = re.search(r"<title[^>]*>(.*?)</title>", html, flags=re.S | re.I)
    titulo = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    if len(texto) < 200:
        raise DocumentoIndisponivel("a página não tem texto legível (pode exigir login ou JavaScript)")
    return {"tipo": "html", "texto": texto[:MAX_TEXTO], "titulo": titulo}


_DATA_GOVBR = re.compile(r"(Publicado|Criado) em (\d{2}/\d{2}/\d{4})")


def data_no_site(url: str, sessao: requests.Session | None = None) -> str:
    """Data de publicação que o gov.br mostra na página do arquivo ("Publicado em 18/12/2026 10:36" ou
    "Criado em ..."). Devolve "DD/MM/AAAA" ou "" se não houver."""
    sessao = sessao or requests.Session()
    pagina = re.sub(r"/@@display-file/file$", "", url)
    try:
        resp = sessao.get(pagina, headers={"User-Agent": USER_AGENT}, timeout=40)
    except requests.RequestException:
        return ""
    if resp.status_code >= 400 or "html" not in resp.headers.get("content-type", "").lower():
        return ""
    achados = dict((tipo, data) for tipo, data in reversed(_DATA_GOVBR.findall(resp.text)))
    return achados.get("Publicado") or achados.get("Criado") or ""


ESQUEMA = {
    "type": "object",
    "properties": {
        "titulo": {"type": "string"},
        "data": {"type": "string"},
        "fonte": {"type": "string"},
        "categoria": {"type": "string", "enum": list(CATEGORIAS)},
        "jurisdicao": {"type": "string", "enum": JURISDICOES},
        "temas": {"type": "array", "items": {"type": "string", "enum": TEMAS}},
        "idioma": {"type": "string", "enum": ["pt", "en", "es"]},
        "resumo": {"type": "string"},
        "por_que_importa": {"type": "string"},
        "avisos": {"type": "string"},
    },
    "required": ["titulo", "data", "fonte", "categoria", "jurisdicao", "temas", "idioma", "resumo",
                 "por_que_importa", "avisos"],
    "additionalProperties": False,
}

SISTEMA = f"""Você ajuda uma pesquisadora a incluir documentos no Monitor ECA Digital (Lei nº 15.211/2025, \
Estatuto Digital da Criança e do Adolescente), que acompanha a proteção de crianças e adolescentes no ambiente \
digital no Brasil e no exterior. Ela enviou um documento (decisão, nota técnica, norma, notícia, estudo...). \
Leia-o e preencha a ficha:

- titulo: em português se o documento for brasileiro; no idioma original se for estrangeiro. Identifique o \
documento e o assunto de forma objetiva, até ~120 caracteres. Para atos oficiais, comece pelo tipo e número \
(ex.: "Nota Técnica nº 1/2026/CGF/SFI/ANPD: medida preventiva contra o Discord"; "STJ, REsp 2.123.456/SP: ...").
- data: data do documento (publicação, julgamento ou assinatura) no formato AAAA-MM-DD; "" se não houver.
- fonte: órgão ou veículo que publicou, pela sigla usual quando houver (ANPD, STF, STJ, TJSP, CNJ, MPF, Senado...).
- categoria: uma de {json.dumps(CATEGORIAS, ensure_ascii=False)}
  Notas técnicas, despachos e medidas da ANPD contra uma empresa específica são "fiscalizacao"; orientações \
gerais da ANPD são "regulamentacao"; decisões de tribunais são "jurisprudencia".
- jurisdicao: a jurisdição principal.
- temas: até 3, só os que se aplicam claramente.
- idioma: idioma do título.
- resumo: em português, 1 ou 2 frases, no máximo 45 palavras, só com fatos do documento (quem, o quê, prazos, \
números). Sem comentários sobre o próprio texto ("o documento analisa...") e sem adjetivos.
- por_que_importa (aparece como "Contexto"): em português, 1 ou 2 frases, no máximo 40 palavras, factuais: por que o \
assunto está em discussão e qual artigo do ECA Digital ou decreto trata dele, citando só o guia de referência \
abaixo (na dúvida, não cite). Deixe sempre clara a relação com os temas do ECA Digital e com a proteção de \
crianças e adolescentes no ambiente digital, inclusive quando o documento tratar de outra norma. Sem avaliar importância nem opinar.
- avisos: em português, o que a pesquisadora deve conferir (ex.: data não encontrada, medidas ainda propostas e \
não decididas, documento incompleto); "" se nada.

Não invente: use apenas o que está no documento e nas observações da pesquisadora. As observações da \
pesquisadora têm prioridade sobre a sua leitura (ex.: "tipo: decisão judicial", "data: 12/08/2026").

GUIA DE REFERÊNCIA (única fonte permitida para citar artigos e normas no campo por_que_importa):
{GUIA}"""


def preencher(client, documento: dict, url: str, observacoes: str = "") -> dict:
    """Pede ao Claude a ficha do documento. Retorna o dicionário do ESQUEMA."""
    pedido = f"Link informado: {url}\n"
    if observacoes.strip():
        pedido += f"\nObservações da pesquisadora (têm prioridade):\n{observacoes.strip()}\n"
    if documento["tipo"] == "pdf":
        conteudo = [
            {"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                             "data": base64.standard_b64encode(documento["bytes"]).decode()}},
            {"type": "text", "text": pedido + "\nO documento está em anexo (PDF)."},
        ]
    else:
        conteudo = (pedido + f"\nTítulo da página: {documento.get('titulo', '')}\n\nTexto da página:\n"
                    + documento["texto"])
    resp = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        system=SISTEMA,
        messages=[{"role": "user", "content": conteudo}],
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": ESQUEMA}},
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("o modelo recusou o documento")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("resposta truncada")
    ficha = json.loads(next(b.text for b in resp.content if b.type == "text"))
    ficha["temas"] = [t for t in ficha.get("temas", []) if t in TEMAS][:3]
    if ficha.get("data"):
        try:
            datetime.strptime(ficha["data"], "%Y-%m-%d")
        except ValueError:
            ficha["avisos"] = (ficha.get("avisos", "") + f" Data lida em formato inesperado ({ficha['data']}).").strip()
            ficha["data"] = ""
    return ficha
