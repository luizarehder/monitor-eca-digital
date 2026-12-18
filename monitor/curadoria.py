"""Curadoria pela equipe, feita por issues do GitHub (funciona no navegador e no app do celular).

Quatro fluxos:
  0. "Adicionar por link": só o link (ou um PDF anexado); o agente (monitor/agente.py) lê e preenche o resto.
  1. "Adicionar item": formulário que inclui uma notícia, decisão ou material no monitor.
  2. "Remover item": formulário que tira um ou mais itens do site (por link ou id).
  3. Revisão da varredura: toda sexta, a rotina abre uma issue com os itens novos, todos marcados.
     Quem revisa desmarca o que não deve ficar e fecha a issue; os desmarcados saem do site.

Só são aceitas issues de quem tem acesso de escrita ao repositório (dona, membros, colaboradores).
Como o repositório é público, qualquer pessoa pode abrir uma issue, mas ela é ignorada pela rotina.

Uso (no GitHub Actions):  python -m monitor.curadoria
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import requests

from . import __main__ as base
from .fetch import make_id, normalize

log = logging.getLogger("monitor.curadoria")

AUTORIZADOS = {"OWNER", "MEMBER", "COLLABORATOR"}
BOT = "github-actions[bot]"
LIMITE_CORPO = 60000  # o GitHub aceita até 65.536 caracteres no corpo de uma issue

ROTULOS = {
    "novo-link": ("0e8a16", "Adicionar por link (o agente preenche)"),
    "novo-item": ("0e8a16", "Adicionar item ao monitor"),
    "remover": ("b60205", "Remover item do monitor"),
    "varredura": ("1d76db", "Revisão semanal da varredura"),
    "aplicada": ("c5def5", "Revisão já aplicada"),
}

# Rótulos dos formulários (.github/ISSUE_TEMPLATE) → chaves internas.
CATEGORIAS = {
    "Legislativo": "legislacao",
    "Regulamentação": "regulamentacao",
    "Fiscalização e sanções": "fiscalizacao",
    "Tribunais / decisão judicial": "jurisprudencia",
    "Implementação pelas plataformas": "implementacao",
    "Sociedade civil e academia": "sociedade_civil_academia",
    "Debate público": "debate_publico",
}
JURISDICOES = {
    "Brasil": "brasil", "União Europeia": "uniao_europeia", "Reino Unido": "reino_unido",
    "Estados Unidos": "estados_unidos", "Austrália": "australia", "América Latina": "america_latina",
    "Global / multilateral": "global_multilateral", "Outra": "outra",
}
TEMAS = {
    "Verificação de idade": "verificacao_idade", "Supervisão parental": "supervisao_parental",
    "Dados pessoais de crianças": "dados_pessoais_criancas",
    "Publicidade e perfilamento": "publicidade_perfilamento", "Jogos e loot boxes": "jogos_loot_boxes",
    "Conteúdo nocivo e moderação": "conteudo_nocivo_moderacao",
    "Exploração e abuso sexual": "exploracao_abuso_sexual", "Design viciante": "design_viciante",
    "Idade mínima em redes sociais": "idade_minima_redes_sociais", "Lojas de aplicativos": "lojas_aplicativos",
    "Inteligência artificial": "inteligencia_artificial", "Educação e escolas": "educacao_escolas",
    "Governança e autoridade reguladora": "governanca_autoridade",
}
IDIOMAS = {"Português": "pt", "Inglês": "en", "Espanhol": "es"}
GRUPO_LABEL = {
    "curadoria": "Curadoria", "oficial": "Fontes oficiais", "nacional": "Imprensa nacional",
    "sociedade_civil": "Sociedade civil e academia", "internacional": "Internacional",
}


# ───────────────────────── GitHub ─────────────────────────

class GitHub:
    def __init__(self, repo: str, token: str, sessao: requests.Session | None = None):
        self.repo, self.api = repo, f"https://api.github.com/repos/{repo}"
        self.sessao = sessao or requests.Session()
        self.sessao.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })

    @classmethod
    def from_env(cls) -> "GitHub":
        repo, token = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
        if not repo or not token:
            raise RuntimeError("GITHUB_REPOSITORY/GITHUB_TOKEN não definidos")
        return cls(repo, token)

    @property
    def dona(self) -> str:
        return self.repo.split("/")[0]

    def _req(self, metodo: str, caminho: str, **kw):
        resp = self.sessao.request(metodo, f"{self.api}{caminho}", timeout=30, **kw)
        if resp.status_code >= 400:
            raise RuntimeError(f"GitHub {metodo} {caminho}: {resp.status_code} {resp.text[:200]}")
        return resp.json() if resp.content else None

    def garantir_rotulos(self) -> None:
        existentes = {r["name"] for r in self._req("GET", "/labels", params={"per_page": 100})}
        for nome, (cor, descricao) in ROTULOS.items():
            if nome not in existentes:
                self._req("POST", "/labels", json={"name": nome, "color": cor, "description": descricao})

    def issues(self, estado: str) -> list[dict]:
        saida, pagina = [], 1
        while True:
            lote = self._req("GET", "/issues", params={"state": estado, "per_page": 100, "page": pagina})
            saida.extend(i for i in lote if "pull_request" not in i)
            if len(lote) < 100 or pagina >= 5:
                return saida
            pagina += 1

    def comentar(self, numero: int, texto: str) -> None:
        self._req("POST", f"/issues/{numero}/comments", json={"body": texto})

    def fechar(self, numero: int) -> None:
        self._req("PATCH", f"/issues/{numero}", json={"state": "closed", "state_reason": "completed"})

    def rotular(self, numero: int, rotulos: list[str]) -> None:
        self._req("POST", f"/issues/{numero}/labels", json={"labels": rotulos})

    def issue(self, numero: int) -> dict:
        return self._req("GET", f"/issues/{numero}")

    def renomear(self, numero: int, titulo: str) -> None:
        self._req("PATCH", f"/issues/{numero}", json={"title": titulo[:250]})

    def criar_issue(self, titulo: str, corpo: str, rotulos: list[str]) -> dict:
        return self._req("POST", "/issues", json={"title": titulo, "body": corpo, "labels": rotulos})


# ───────────────────────── formulários ─────────────────────────

def ler_formulario(corpo: str) -> dict[str, str]:
    """Converte o corpo de uma issue criada por formulário ("### Rótulo\\n\\nvalor") em dicionário."""
    campos: dict[str, str] = {}
    partes = re.split(r"^### +(.+?) *$", corpo or "", flags=re.M)
    for i in range(1, len(partes) - 1, 2):
        valor = partes[i + 1].strip()
        campos[partes[i].strip()] = "" if valor == "_No response_" else valor
    return campos


def _campo(campos: dict, *inicios: str) -> str:
    """Valor do primeiro campo cujo rótulo começa com algum dos textos (tolera rótulos editados)."""
    for rotulo, valor in campos.items():
        if any(normalize(rotulo).startswith(normalize(x)) for x in inicios):
            return valor
    return ""


def _data(texto: str) -> str | None:
    texto = texto.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y", "%d.%m.%Y", "%d-%m-%Y"):
        try:
            d = datetime.strptime(texto, fmt)
            return d.replace(hour=12, tzinfo=ZoneInfo("America/Sao_Paulo")).isoformat()
        except ValueError:
            continue
    return None


def item_manual(campos: dict[str, str], agora: datetime) -> tuple[dict | None, list[str]]:
    """Monta um item a partir do formulário "Adicionar item". Retorna (item, problemas)."""
    problemas = []
    titulo = _campo(campos, "Título")
    url = _campo(campos, "Link").strip().strip("<>")
    data = _campo(campos, "Data")
    if not titulo:
        problemas.append("o **título** está vazio")
    if not re.match(r"^https?://\S+$", url):
        problemas.append("o **link** precisa começar com `http://` ou `https://`")
    publicado = _data(data) if data else None
    if data and not publicado:
        problemas.append(f"não entendi a **data** `{data}` (use AAAA-MM-DD ou DD/MM/AAAA)")
    if problemas:
        return None, problemas

    temas = [TEMAS[t.strip()] for t in _campo(campos, "Temas").split(",") if t.strip() in TEMAS]
    item = {
        "id": make_id(url, titulo),
        "titulo": titulo.strip(),
        "url": url,
        "veiculo": _campo(campos, "Fonte", "Veículo").strip() or "Curadoria",
        "fonte": "Curadoria manual",
        "grupo": "curadoria",
        "idioma": IDIOMAS.get(_campo(campos, "Idioma"), "pt"),
        "trecho": "",
        "publicado_em": publicado or agora.isoformat(),
        "coletado_em": agora.isoformat(),
        "manual": True,
        "ia": {
            "relevancia": 5,
            "categoria": CATEGORIAS.get(_campo(campos, "Tipo", "Categoria"), "debate_publico"),
            "jurisdicao": JURISDICOES.get(_campo(campos, "Jurisdição"), "brasil"),
            "temas": temas,
            "resumo": _campo(campos, "Resumo").strip(),
            "por_que_importa": _campo(campos, "Contexto", "Por que importa").strip(),
            "entidades": [],
            "modelo": "curadoria",
        },
    }
    return item, []


def _norm_url(url: str) -> str:
    return re.sub(r"^https?://(www\.)?", "", url.strip()).rstrip("/").lower()


def _ocultar(items: list[dict], ocultos: list[dict], alvo: dict, motivo: str, agora: datetime) -> None:
    items.remove(alvo)
    ocultos.append({"id": alvo["id"], "url": alvo["url"], "titulo": alvo["titulo"],
                    "motivo": motivo, "em": agora.isoformat()})


# ───────────────────────── agente (adicionar por link) ─────────────────────────

CAT_ROTULO = {v: k for k, v in CATEGORIAS.items()}
JUR_ROTULO = {v: k for k, v in JURISDICOES.items()}
TEMA_ROTULO = {v: k for k, v in TEMAS.items()}


def item_por_agente(campos: dict[str, str], agora: datetime, client=None, sessao=None) -> tuple[dict | None, str]:
    """Lê o link/anexo do formulário e pede ao agente a ficha do item. Retorna (item, mensagem para a issue)."""
    from . import agente

    observacoes = _campo(campos, "Observações", "Observacoes")
    anexos = agente.anexos(" ".join(campos.values()))
    links = [u for u in agente.extrair_links(_campo(campos, "Link")) if u not in anexos]
    if not links:  # link colado em outro campo
        links = [u for u in agente.extrair_links(" ".join(campos.values())) if u not in anexos]
    if not links and not anexos:
        return None, ("Não encontrei nenhum link nem PDF anexado. Edite a issue (menu `···` → *Edit*) e cole o "
                      "link no campo **Link** ou arraste o PDF para o campo **PDF**.")
    url_publica = links[0] if links else anexos[0]
    documento, falhas = None, []
    for alvo in anexos + links:  # o anexo tem prioridade: é o que a pesquisadora conferiu
        try:
            documento = agente.baixar(alvo, sessao, os.environ.get("GITHUB_TOKEN", ""))
            break
        except agente.DocumentoIndisponivel as exc:
            falhas.append(f"{alvo}: {exc}")
    if documento is None:
        return None, ("Não consegui abrir o documento (" + "; ".join(falhas) + "). Muitos sites de órgãos "
                      "bloqueiam acessos automáticos. Baixe o PDF (ou salve a página como PDF) e arraste-o "
                      "para o campo **PDF** editando a issue (menu `···` → *Edit*).")
    try:
        from .classify import make_client
        client = client or make_client()
        ficha = agente.preencher(client, documento, url_publica, observacoes)
    except Exception as exc:  # noqa: BLE001
        log.warning("Agente falhou: %s", exc)
        return None, f"O agente não conseguiu ler o documento ({exc}). Tente de novo editando a issue."

    publicado = _data(ficha["data"]) if ficha.get("data") else None
    item = {
        "id": make_id(url_publica, ficha["titulo"]),
        "titulo": ficha["titulo"].strip(),
        "url": url_publica,
        "veiculo": ficha.get("fonte", "").strip() or "Curadoria",
        "fonte": "Curadoria manual",
        "grupo": "curadoria",
        "idioma": ficha.get("idioma", "pt"),
        "trecho": "",
        "publicado_em": publicado or agora.isoformat(),
        "coletado_em": agora.isoformat(),
        "manual": True,
        "ia": {
            "relevancia": 5,
            "categoria": ficha["categoria"],
            "jurisdicao": ficha["jurisdicao"],
            "temas": ficha.get("temas", []),
            "resumo": ficha.get("resumo", "").strip(),
            "por_que_importa": ficha.get("por_que_importa", "").strip(),
            "entidades": [],
            "modelo": "agente-curadoria",
        },
    }
    if anexos and links:
        item["anexo"] = anexos[0]
    linhas = [
        "| Campo | Preenchido |", "|---|---|",
        f"| Título | {item['titulo']} |",
        f"| Data | {datetime.fromisoformat(item['publicado_em']):%d/%m/%Y}"
        + ("" if publicado else " (não achei a data no documento; usei hoje)") + " |",
        f"| Órgão ou veículo | {item['veiculo']} |",
        f"| Tipo | {CAT_ROTULO.get(item['ia']['categoria'], item['ia']['categoria'])} |",
        f"| Jurisdição | {JUR_ROTULO.get(item['ia']['jurisdicao'], item['ia']['jurisdicao'])} |",
        f"| Temas | {', '.join(TEMA_ROTULO.get(t, t) for t in item['ia']['temas']) or '—'} |",
        f"| Resumo | {item['ia']['resumo']} |",
        f"| Contexto | {item['ia']['por_que_importa'] or '—'} |",
    ]
    texto = "Preenchi assim (confira):\n\n" + "\n".join(l.replace("\n", " ") for l in linhas)
    if ficha.get("avisos", "").strip():
        texto += f"\n\n**Para conferir:** {ficha['avisos'].strip()}"
    texto += ("\n\n**Para corrigir:** edite esta issue (menu `···` → *Edit*) e escreva no campo **Observações** o "
              "que mudar, por exemplo `tipo: decisão judicial` ou `data: 12/08/2026`. Ela é processada de novo, "
              "mesmo fechada, e o item no site é substituído.")
    return item, texto


# ───────────────────────── processamento ─────────────────────────

def _autorizada(issue: dict) -> bool:
    return issue.get("author_association") in AUTORIZADOS


def _rotulos(issue: dict) -> set[str]:
    return {r["name"] for r in issue.get("labels", [])}


def _tipo(issue: dict) -> str | None:
    rot, titulo = _rotulos(issue), issue.get("title", "")
    if "novo-link" in rot or titulo.startswith("[Link]"):
        return "link"
    if "novo-item" in rot or titulo.startswith("[Novo item]"):
        return "novo"
    if "remover" in rot or titulo.startswith("[Remover]"):
        return "remover"
    if "varredura" in rot and issue.get("user", {}).get("login") == BOT:
        return "varredura"
    return None


def _guardar(items: list[dict], por_url: dict, por_id: dict, item: dict, numero: int) -> bool:
    """Inclui o item. Substitui o de mesmo link ou o que veio da mesma issue. True se substituiu."""
    item["issue"] = numero
    existente = por_url.get(_norm_url(item["url"])) or next((i for i in items if i.get("issue") == numero), None)
    if existente:
        if existente.get("url") and _norm_url(existente["url"]) == _norm_url(item["url"]):
            item["id"] = existente["id"]
        items.remove(existente)
    items.append(item)
    por_url[_norm_url(item["url"])] = por_id[item["id"]] = item
    return bool(existente)


def processar(gh: GitHub, items: list[dict], ocultos: list[dict], agora: datetime,
              issue_evento: int | None = None, extras: list[dict] | None = None, client=None) -> bool:
    """Aplica todas as issues de curadoria pendentes. Retorna True se algo mudou na base."""
    mudou = False
    por_url = {_norm_url(i["url"]): i for i in items}
    por_id = {i["id"]: i for i in items}

    abertas = gh.issues("open")
    numeros = {i["number"] for i in abertas}
    for issue in abertas + [e for e in (extras or []) if e["number"] not in numeros]:
        tipo = _tipo(issue)
        if tipo not in ("novo", "remover", "link") or not _autorizada(issue):
            continue
        numero, campos = issue["number"], ler_formulario(issue.get("body", ""))

        if tipo == "link":
            item, mensagem = item_por_agente(campos, agora, client)
            if item is None:
                if numero == issue_evento:
                    gh.comentar(numero, mensagem)
                continue
            substituiu = _guardar(items, por_url, por_id, item, numero)
            mudou = True
            gh.comentar(numero, ("Item atualizado no site. " if substituiu else "Item adicionado ao site (aparece em "
                                 "cerca de 1 minuto). ") + mensagem + f"\n\n`id: {item['id']}`")
            gh.renomear(numero, f"[Link] {item['titulo']}")
            if issue.get("state") != "closed":
                gh.fechar(numero)
            continue

        if tipo == "novo":
            item, problemas = item_manual(campos, agora)
            if problemas:
                if numero == issue_evento:  # só comenta na issue que disparou a execução (evita repetição)
                    gh.comentar(numero, "Não consegui adicionar ainda: " + "; ".join(problemas)
                                + ".\n\nEdite a issue (menu `···` → *Edit*) para corrigir; ela é processada de novo.")
                continue
            # mesmo link ou mesma issue: a versão da equipe substitui a anterior
            existente = _guardar(items, por_url, por_id, item, numero)
            mudou = True
            acao = "atualizado (o link já estava no monitor)" if existente else "adicionado"
            gh.comentar(numero, f"Item {acao}. Ele aparece no site em cerca de 1 minuto, já com a versão em "
                                f"inglês se a tradução estiver ativa.\n\n`id: {item['id']}`")
            if issue.get("state") != "closed":
                gh.fechar(numero)

        else:  # remover
            alvos = [l.strip().strip("<>") for l in _campo(campos, "Links", "Link", "Itens").splitlines() if l.strip()]
            motivo = _campo(campos, "Motivo").strip() or "removido na curadoria"
            removidos, nao_achados = [], []
            for alvo in alvos:
                item = por_id.get(alvo.removeprefix("id:").strip()) or por_url.get(_norm_url(alvo))
                if item and item in items:
                    _ocultar(items, ocultos, item, motivo, agora)
                    removidos.append(item["titulo"])
                else:
                    nao_achados.append(alvo)
            mudou = mudou or bool(removidos)
            texto = []
            if removidos:
                texto.append(f"Removidos do site ({len(removidos)}). Eles não voltam nas próximas varreduras:\n"
                             + "\n".join(f"- {t}" for t in removidos))
            if nao_achados:
                texto.append("Não encontrei no monitor:\n" + "\n".join(f"- `{a}`" for a in nao_achados)
                             + "\n\nDica: copie o link do título no site (botão direito → copiar link).")
            gh.comentar(numero, "\n\n".join(texto) or "Nenhum link informado.")
            if removidos or not nao_achados:
                gh.fechar(numero)

    # Revisões de varredura fechadas e ainda não aplicadas
    for issue in gh.issues("closed"):
        if _tipo(issue) != "varredura" or "aplicada" in _rotulos(issue):
            continue
        desmarcados = re.findall(r"^\s*- \[ \].*?<!-- id:([0-9a-f]+) -->", issue.get("body", ""), flags=re.M)
        saiu = []
        for item_id in desmarcados:
            item = por_id.get(item_id)
            if item and item in items:
                _ocultar(items, ocultos, item, f"desmarcado na revisão #{issue['number']}", agora)
                saiu.append(item["titulo"])
        mudou = mudou or bool(saiu)
        gh.rotular(issue["number"], ["aplicada"])
        gh.comentar(issue["number"], (f"Revisão aplicada: {len(saiu)} item(ns) desmarcado(s) saíram do site."
                                      if saiu else "Revisão aplicada: nenhum item desmarcado, nada mudou."))
    return mudou


# ───────────────────────── issue semanal ─────────────────────────

def corpo_varredura(itens: list[dict], data_label: str, dona: str, site: str = "") -> str:
    d = datetime.fromisoformat(data_label)
    cabecalho = [
        f"@{dona}, a varredura de {d:%d/%m/%Y} encontrou **{len(itens)} itens novos**, que já estão no site.",
        "",
        "**Como revisar:** desmarque o que não deve ficar no monitor e depois **feche esta issue** "
        "(botão *Close issue*, no fim da página). Os itens desmarcados saem do site e não voltam nas "
        "próximas varreduras. Se estiver tudo certo, é só fechar (ou ignorar: nada sai sem revisão).",
    ]
    if site:
        cabecalho += ["", f"Site: {site} · versão em inglês: {site}/?lang=en"]
    linhas = []
    grupos: dict[str, list[dict]] = {}
    for item in itens:
        grupos.setdefault(item.get("grupo", "nacional"), []).append(item)
    tamanho = sum(len(l) for l in cabecalho)
    omitidos = 0
    for grupo in ["oficial", "nacional", "sociedade_civil", "internacional", "curadoria"] + sorted(grupos):
        lista = grupos.pop(grupo, [])
        if not lista:
            continue
        linhas += ["", f"### {GRUPO_LABEL.get(grupo, grupo)} ({len(lista)})", ""]
        for item in sorted(lista, key=lambda i: i.get("publicado_em") or "", reverse=True):
            quando = ""
            if item.get("publicado_em"):
                quando = f" · {datetime.fromisoformat(item['publicado_em']):%d/%m/%Y}"
            ia = item.get("ia") or {}
            rel = f" · relevância {ia['relevancia']}" if "relevancia" in ia else ""
            titulo = item["titulo"].replace("[", "(").replace("]", ")")
            linha = f"- [x] [{titulo}]({item['url']}) · {item['veiculo']}{quando}{rel} <!-- id:{item['id']} -->"
            if tamanho + len(linha) > LIMITE_CORPO:
                omitidos += 1
                continue
            linhas.append(linha)
            tamanho += len(linha) + 1
    if omitidos:
        linhas += ["", f"_{omitidos} itens não couberam nesta lista; para tirar algum deles, use o formulário "
                       f"**Remover item**._"]
    return "\n".join(cabecalho + linhas)


def abrir_issue_varredura(gh: GitHub, itens: list[dict], data_label: str) -> dict:
    gh.garantir_rotulos()
    site = os.environ.get("SITE_URL", "").rstrip("/")
    d = datetime.fromisoformat(data_label)
    issue = gh.criar_issue(f"Revisão da varredura de {d:%d/%m/%Y} ({len(itens)} itens)",
                           corpo_varredura(itens, data_label, gh.dona, site), ["varredura"])
    log.info("Issue de revisão aberta: #%s", issue.get("number"))
    return issue


# ───────────────────────── execução ─────────────────────────

def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    gh = GitHub.from_env()
    gh.garantir_rotulos()
    issue_evento, extras = None, []
    evento_path = os.environ.get("GITHUB_EVENT_PATH")
    if evento_path and os.path.exists(evento_path):
        evento = json.load(open(evento_path, encoding="utf-8"))
        issue_evento = (evento.get("issue") or {}).get("number")
        # Issue já fechada e editada (correção): processa de novo
        if evento.get("action") == "edited" and (evento.get("issue") or {}).get("state") == "closed":
            extras.append(evento["issue"])

    agora = datetime.now(timezone.utc)
    items = base.outputs.load_items(base.ITEMS_PATH)
    ocultos = base.load_ocultos()
    if not processar(gh, items, ocultos, agora, issue_evento, extras):
        log.info("Nenhuma curadoria pendente.")
        return 0
    base.save_ocultos(ocultos)
    traducao = base.traduzir(items, base.DATA)
    base.publicar(items, base.DOCS, {"curadoria_em": agora.isoformat(), "traducao": traducao})
    log.info("Base atualizada pela curadoria: %d itens.", len(items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
