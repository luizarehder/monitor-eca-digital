"""Classificação e resumo dos itens com a API do Claude (Anthropic)."""

from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path

import anthropic

log = logging.getLogger(__name__)

# Haiku 5.5: modelo rápido e de baixo custo, adequado para classificação em volume.
MODEL = os.environ.get("CLAUDE_MODEL") or "claude-haiku-5-5"
# Modelos que aceitam o fallback automático do servidor em caso de recusa (o Haiku não aceita).
FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-fable-5-1", "claude-fable-5-2", "claude-sonnet-5-5"}
BATCH_SIZE = 12

CATEGORIAS = {
    "jurisprudencia": "Decisões judiciais: liminares, sentenças, acórdãos e julgamentos de tribunais (STF, STJ, TJs, TRFs)",
    "regulamentacao": "Atos da ANPD e de outros órgãos: guias, resoluções, notas técnicas, orientações, consultas públicas, decretos e portarias",
    "fiscalizacao": "Fiscalização e sanções: processos, notificações, monitoramentos, multas, TACs e ações de ANPD, Senacon, Procon e Ministério Público",
    "legislacao": "Projetos de lei, tramitação, audiências e votações no Legislativo",
    "implementacao": "Adequação de empresas e plataformas (mudanças de produto, verificação de idade, políticas)",
    "sociedade_civil_academia": "Estudos, pesquisas, notas técnicas, posicionamentos, materiais e eventos de organizações e academia",
    "debate_publico": "Reportagens gerais, artigos de opinião e debate público",
}
JURISDICOES = [
    "brasil", "uniao_europeia", "reino_unido", "estados_unidos", "australia",
    "america_latina", "global_multilateral", "outra",
]
# Norma principal de que o item trata. "eca_digital" é o núcleo (o ECA Digital e a proteção de crianças online
# em geral, inclusive leis estrangeiras); as demais são normas relacionadas, que só entram quando tocam
# crianças e adolescentes no ambiente digital. No site, aparecem com a etiqueta "Normas relacionadas".
NORMAS = {
    "eca_digital": "ECA Digital e proteção de crianças online em geral (inclusive leis e casos estrangeiros)",
    "lgpd": "LGPD e proteção de dados de crianças (art. 14, atos da ANPD sobre dados, consentimento dos pais)",
    "pl_ia": "PL 2.338/2023 e regulação de inteligência artificial (chatbots, deepfakes, nudez falsa de menores)",
    "classificacao_indicativa": "Classificação indicativa (streaming, jogos, aplicativos)",
    "regulacao_plataformas": "Regulação de plataformas e dever de cuidado (Marco Civil art. 19, PL 2.630 etc.)",
    "celulares_escolas": "Restrição de celulares nas escolas (Lei 15.100/2025)",
    "apostas_jogos": "Apostas online (bets) e jogos com caixas de recompensa (loot boxes)",
    "publicidade_infantil": "Publicidade infantil (Conanda, CDC, influenciadores mirins)",
}

TEMAS = [
    "verificacao_idade", "supervisao_parental", "dados_pessoais_criancas", "publicidade_perfilamento",
    "jogos_loot_boxes", "conteudo_nocivo_moderacao", "exploracao_abuso_sexual", "design_viciante",
    "idade_minima_redes_sociais", "lojas_aplicativos", "inteligencia_artificial", "educacao_escolas",
    "governanca_autoridade", "outro",
]

_GUIA_PATH = Path(__file__).resolve().parent.parent / "config" / "contexto_eca.md"
GUIA = _GUIA_PATH.read_text(encoding="utf-8") if _GUIA_PATH.exists() else ""

SYSTEM_PROMPT = f"""Você apoia uma pesquisadora que acompanha o ECA Digital (Lei nº 15.211/2025, \
Estatuto Digital da Criança e do Adolescente, originado do PL 2.628/2022) e, de forma mais ampla, a \
regulação da proteção de crianças e adolescentes no ambiente digital, no Brasil e no exterior. A ANPD é a \
autoridade administrativa central para o ECA Digital.

Você receberá uma lista de itens coletados automaticamente (título, veículo, trecho). Para cada item:

1. relevancia (0 a 5): IMPACTO PRÁTICO na aplicação do ECA Digital, isto é, o quanto o item muda ou esclarece \
o que empresas, autoridades, famílias e operadores do direito precisam fazer.
   5 = ato com efeito direto na aplicação no Brasil: decisão judicial que aplica ou interpreta o ECA Digital ou a \
proteção de crianças online; guia, resolução, nota técnica, orientação ou decreto da ANPD ou do governo; sanção, \
processo de fiscalização ou prazo de adequação imposto a plataformas;
   4 = passo concreto que vai afetar a aplicação: consulta pública aberta, PL aprovado em comissão ou plenário, \
abertura de fiscalização ou monitoramento, mudança relevante anunciada por grande plataforma para se adequar;
   3 = informação útil sem efeito imediato: estudos e pesquisas, posicionamentos de órgãos ou entidades, leis, \
decisões e regulações estrangeiras relevantes para comparação;
   2 = notícia geral ou opinião sobre o tema, sem fato novo; 1 = menção tangencial;
   0 = fora do tema (ex.: "ECA" em outro sentido, crimes comuns sem dimensão digital, políticas sociais para \
crianças sem relação com o ambiente digital, esportes, promoções). Seja rigorosa: falsos positivos de busca recebem 0.
   Itens estrangeiros recebem no máximo 3, salvo se tiverem efeito direto no Brasil.
2. categoria: uma de {json.dumps(CATEGORIAS, ensure_ascii=False)}
3. jurisdicao: a jurisdição principal tratada.
4. temas: de 1 a 3 temas da lista permitida.
5. resumo: em português, OBJETIVO: 1 ou 2 frases, no máximo 45 palavras, dizendo o que aconteceu, quem fez \
e em que estágio está (proposta, aprovado, em consulta, decidido, em vigor), com datas (sempre no formato \
DD/MM/AAAA) e números quando houver. \
Sem adjetivos, sem opinião e sem frases genéricas. Mesmo se o item estiver em inglês ou espanhol, escreva em \
português. Use só o que está no material recebido; não invente. Se houver só o título, resuma o título em uma \
frase. NUNCA comente o próprio material: nada de frases como "o trecho está vazio", "o título não traz data", \
"não há fato novo", "a notícia não detalha" ou "o conteúdo completo não foi disponibilizado". Escreva só o fato.
6. por_que_importa (aparece no site como "Contexto"): 1 ou 2 frases, no máximo 40 palavras, FACTUAIS, que situem o item para quem lê: por que o assunto está em discussão agora e onde ele se encaixa. Quando o item tratar de uma obrigação ou tema do ECA Digital, cite o artigo da lei ou o decreto correspondente, usando SÓ o guia de referência abaixo (nunca invente número de artigo ou de norma; na dúvida, não cite). SEMPRE deixe clara a relação do item com os temas do ECA Digital e com a proteção de crianças e adolescentes no ambiente digital, inclusive quando o item tratar de uma NORMA RELACIONADA (LGPD, PL da IA, apostas etc.): diga qual tema do ECA Digital ela toca e, se o guia trouxer, o artigo. Quando houver item anterior relacionado na lista de antecedentes enviada com os itens, ligue os dois com a data (ex.: "Dá sequência ao guia da ANPD de 28/10/2026."), para mostrar a evolução do tema. Para itens estrangeiros, diga qual dispositivo brasileiro trata do mesmo assunto, se houver. NÃO avalie importância nem impacto, não opine e não use palavras como "importante", "relevante", "fundamental", "marco", "crucial" ou "significativo"; não repita o resumo. String vazia se relevancia <= 2.
7. entidades: órgãos, empresas, tribunais, normas e pessoas centrais citadas (no máximo 6).
8. norma: a norma principal de que o item trata, uma de {json.dumps(NORMAS, ensure_ascii=False)}. \
Use "eca_digital" para o ECA Digital e para a proteção de crianças online em geral. As demais são NORMAS \
RELACIONADAS e só estão no escopo quando o item trata de crianças ou adolescentes no ambiente digital: se uma \
notícia sobre LGPD, IA, apostas, regulação de plataformas etc. não falar de crianças ou adolescentes, dê \
relevancia 0. ÚNICA EXCEÇÃO: os passos formais da tramitação do PL 2.338/2023, o marco legal da IA no Brasil \
(parecer, urgência, votação, aprovação, adiamento, volta ao Senado, sanção, veto), estão no escopo mesmo que a \
notícia não cite crianças, porque o projeto tem regras sobre crianças e adolescentes: use norma "pl_ia", \
relevancia 4 para aprovação, sanção ou veto e 3 para os demais passos. Opinião, análise de mercado, direitos \
autorais e outros aspectos do projeto sem ligação com crianças continuam com relevancia 0. \
Para normas relacionadas, a relevância segue a mesma escala, pensando no efeito sobre a proteção \
de crianças e adolescentes no ambiente digital.

Devolva um objeto para cada id recebido, mantendo o id exatamente igual.

GUIA DE REFERÊNCIA (única fonte permitida para citar artigos e normas no campo por_que_importa):
{GUIA}"""

ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "relevancia": {"type": "integer"},
        "categoria": {"type": "string", "enum": list(CATEGORIAS)},
        "jurisdicao": {"type": "string", "enum": JURISDICOES},
        "temas": {"type": "array", "items": {"type": "string", "enum": TEMAS}},
        "resumo": {"type": "string"},
        "por_que_importa": {"type": "string"},
        "entidades": {"type": "array", "items": {"type": "string"}},
        "norma": {"type": "string", "enum": list(NORMAS)},
    },
    "required": ["id", "relevancia", "categoria", "jurisdicao", "temas", "resumo", "por_que_importa", "entidades",
                 "norma"],
    "additionalProperties": False,
}
OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {"itens": {"type": "array", "items": ITEM_SCHEMA}},
    "required": ["itens"],
    "additionalProperties": False,
}


class ClassificationUnavailable(Exception):
    """A chave da API não existe ou foi recusada — a coleta continua sem IA."""


def make_client() -> anthropic.Anthropic:
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        raise ClassificationUnavailable("ANTHROPIC_API_KEY não definida")
    return anthropic.Anthropic(max_retries=4)


def _call(client: anthropic.Anthropic, *, system: str, user: str, schema: dict | None, max_tokens: int,
          model: str | None = None):
    model = model or MODEL
    kwargs = {}
    if schema is not None:
        kwargs["output_config"] = {"effort": "low", "format": {"type": "json_schema", "schema": schema}}
    else:
        kwargs["output_config"] = {"effort": "low"}
    if model in FALLBACK_MODELS:
        # Se o modelo principal recusar, a API tenta automaticamente um modelo alternativo.
        create = client.beta.messages.create
        kwargs.update(betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    else:
        create = client.messages.create
    response = create(
        model=model,
        max_tokens=max_tokens,
        cache_control={"type": "ephemeral"},
        system=system,
        messages=[{"role": "user", "content": user}],
        **kwargs,
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"recusa do modelo: {getattr(response.stop_details, 'category', None)}")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("resposta truncada (max_tokens)")
    return next(b.text for b in response.content if b.type == "text")


# Frases em que a IA comenta o próprio material ("o trecho está vazio", "o título não traz data"...): saem do texto.
_META = re.compile(r"\btrecho\b|\bt[ií]tulo\b|\bo material\b|\bconte[uú]do completo\b|\bfato (normativo |regulat[oó]rio )?novo"
                   r"|n[aã]o (detalha|especifica|traz detalhes)|\bsem trecho\b", re.I)


def limpar_metacomentarios(texto: str) -> str:
    """Tira do resumo as frases que falam do material, e não do fato. Se sobrar nada, mantém o original."""
    frases = re.split(r"(?<=[.!?])\s+", (texto or "").strip())
    if len(frases) < 2:
        return texto
    limpas = [f for f in frases if not _META.search(f)]
    return " ".join(limpas) if limpas else texto


MAX_ANTECEDENTES = 80


def antecedentes(items: list[dict], excluir: set[str] | None = None) -> str:
    """Lista curta dos itens já na base com relevância 4 ou 5 (mais recentes primeiro), para o campo Contexto
    poder ligar uma novidade ao que veio antes."""
    excluir = excluir or set()
    base = [i for i in items if i["id"] not in excluir and (i.get("ia") or {}).get("relevancia", 0) >= 4]
    base.sort(key=lambda i: i.get("publicado_em") or "", reverse=True)
    linhas = [f"{(i.get('publicado_em') or '')[:10]} | {i['veiculo']} | {i['titulo']}" for i in base[:MAX_ANTECEDENTES]]
    return "\n".join(linhas)


def _format_batch(batch: list[dict], campo_texto: str = "trecho", max_texto: int = 600,
                  contexto_base: str = "") -> str:
    lines = []
    for item in batch:
        lines.append(json.dumps({
            "id": item["id"],
            "titulo": item["titulo"],
            "veiculo": item["veiculo"],
            "fonte_monitorada": item["fonte"],
            "idioma": item["idioma"],
            ("texto_da_noticia" if campo_texto != "trecho" else "trecho"):
                (item.get(campo_texto) or item.get("trecho", ""))[:max_texto],
        }, ensure_ascii=False))
    texto = "Itens para classificar (um JSON por linha):\n" + "\n".join(lines)
    if contexto_base:
        texto += ("\n\nANTECEDENTES (itens já publicados no monitor, data | veículo | título), para o campo "
                  "por_que_importa:\n" + contexto_base)
    return texto


def classify_items(client: anthropic.Anthropic, items: list[dict], campo_texto: str = "trecho",
                   max_texto: int = 600, lote: int = BATCH_SIZE, base: list[dict] | None = None) -> int:
    """Preenche o campo `ia` de cada item (in place). Retorna quantos foram classificados.

    Com `campo_texto="_texto"`, usa o texto completo da notícia (ver leitura.py), em lotes menores.

    Itens de um lote que falhar ficam sem classificação e são tentados de novo na próxima execução.
    """
    done = 0
    for start in range(0, len(items), lote):
        batch = items[start:start + lote]
        contexto_base = antecedentes(base, {i["id"] for i in batch}) if base else ""
        try:
            text = _call(client, system=SYSTEM_PROMPT, user=_format_batch(batch, campo_texto, max_texto, contexto_base),
                         schema=OUTPUT_SCHEMA, max_tokens=16000)
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as exc:
            raise ClassificationUnavailable(str(exc)) from exc
        except anthropic.NotFoundError as exc:
            raise ClassificationUnavailable(f"modelo não encontrado: {MODEL}") from exc
        except (anthropic.APIStatusError, anthropic.APIConnectionError, RuntimeError) as exc:
            log.warning("Lote %d não classificado: %s", start // lote, exc)
            continue

        by_id = {r["id"]: r for r in json.loads(text)["itens"]}
        for item in batch:
            result = by_id.get(item["id"])
            if not result:
                continue
            result.pop("id")
            result["relevancia"] = max(0, min(5, int(result["relevancia"])))
            result["resumo"] = limpar_metacomentarios(result.get("resumo", ""))
            result["modelo"] = MODEL
            result["contexto_v"] = CONTEXTO_VERSAO
            item["ia"] = result
            done += 1
    return done


# ───────────── campo "Contexto" (antes "Por que importa") ─────────────
# Versão das instruções do campo. Itens com versão menor são refeitos aos poucos pela rotina diária.
CONTEXTO_VERSAO = 3
MAX_CONTEXTO_POR_EXECUCAO = 60
CONTEXTO_SCHEMA = {
    "type": "object",
    "properties": {"itens": {"type": "array", "items": {
        "type": "object", "properties": {"id": {"type": "string"}, "por_que_importa": {"type": "string"}},
        "required": ["id", "por_que_importa"], "additionalProperties": False}}},
    "required": ["itens"],
    "additionalProperties": False,
}


def contexto_pendente(item: dict) -> bool:
    ia = item.get("ia") or {}
    # A versão 3 passou a exigir a relação com o ECA Digital, o que só muda os itens de normas relacionadas.
    if ia.get("contexto_v", 1) == 2 and ia.get("norma", "eca_digital") == "eca_digital":
        return False
    return (bool(ia) and not item.get("manual") and not item.get("historico")
            and ia.get("relevancia", 0) >= 3 and ia.get("contexto_v", 1) < CONTEXTO_VERSAO)


def marcar_contexto(items: list[dict]) -> None:
    """Itens classificados agora já seguem as instruções novas."""
    for item in items:
        if item.get("ia"):
            item["ia"]["contexto_v"] = CONTEXTO_VERSAO


def refazer_contexto(client: anthropic.Anthropic, items: list[dict], base: list[dict],
                     limite: int = MAX_CONTEXTO_POR_EXECUCAO) -> int:
    """Reescreve só o campo Contexto dos itens antigos (mais recentes primeiro), com as instruções novas."""
    fila = sorted((i for i in items if contexto_pendente(i)), key=lambda i: i.get("publicado_em") or "",
                  reverse=True)[:limite]
    feitos = 0
    for inicio in range(0, len(fila), BATCH_SIZE):
        lote = fila[inicio:inicio + BATCH_SIZE]
        linhas = [json.dumps({"id": i["id"], "titulo": i["titulo"], "veiculo": i["veiculo"],
                              "data": (i.get("publicado_em") or "")[:10], "resumo": i["ia"].get("resumo", "")},
                             ensure_ascii=False) for i in lote]
        user = ("Reescreva SÓ o campo por_que_importa (item 6 das instruções) de cada item abaixo. Todos têm "
                "relevância 3 ou mais, então nenhum fica vazio.\n\n" + "\n".join(linhas)
                + "\n\nANTECEDENTES (itens já publicados no monitor, data | veículo | título). Use só os "
                  "ANTERIORES à data de cada item:\n" + antecedentes(base, {i["id"] for i in lote}))
        try:
            texto = _call(client, system=SYSTEM_PROMPT, user=user, schema=CONTEXTO_SCHEMA, max_tokens=8000)
            por_id = {r["id"]: r["por_que_importa"].strip() for r in json.loads(texto)["itens"]}
        except (anthropic.APIStatusError, anthropic.APIConnectionError, RuntimeError, ValueError, KeyError,
                TypeError, AttributeError) as exc:
            log.warning("Contexto não refeito neste lote: %s", exc)
            continue
        for item in lote:
            if por_id.get(item["id"]):
                item["ia"]["por_que_importa"] = por_id[item["id"]]
                item["ia"]["contexto_v"] = CONTEXTO_VERSAO
                feitos += 1
    return feitos


# Modelo do panorama do relatório semanal: uma chamada por semana, então vale um modelo mais forte.
MODELO_RELATORIO = os.environ.get("CLAUDE_MODEL_RELATORIO") or "claude-sonnet-5-5"


def write_overview(client: anthropic.Anthropic, items: list[dict], periodo: str) -> str:
    """Panorama do relatório semanal, a partir dos resumos já gerados."""
    if not items:
        return ""
    listing = "\n".join(
        f"- [{i['ia']['categoria']} | {i['ia']['jurisdicao']} | impacto {i['ia']['relevancia']}] "
        f"{i['titulo']} ({i['veiculo']}): {i['ia']['resumo']} {i['ia'].get('por_que_importa', '')}"
        for i in items
    )
    system = ("Você redige o relatório semanal de monitoramento do ECA Digital (Lei nº 15.211/2025), lido por "
              "juristas, pesquisadores e organizações da sociedade civil.")
    user = (f"Itens da semana ({periodo}):\n{listing}\n\n"
            "Escreva \"a semana em poucas linhas\" para a abertura de um boletim por e-mail: um parágrafo em "
            "português, de 2 a 4 frases e no máximo 90 palavras. Comece pelo que tem impacto prático na aplicação "
            "do ECA Digital no Brasil (decisões judiciais, atos da ANPD e de outros órgãos, fiscalização, prazos), "
            "depois o Legislativo e, se couber, uma frase sobre o cenário internacional. Diga o que mudou e para quem. "
            "Use só as informações acima, escreva datas no formato DD/MM/AAAA, "
            "sem inventar fatos, datas ou números. Texto corrido, sem títulos, listas ou markdown.")
    for modelo in dict.fromkeys([MODELO_RELATORIO, MODEL]):  # se o modelo do relatório falhar, tenta o padrão
        try:
            return _call(client, system=system, user=user, schema=None, max_tokens=4000, model=modelo).strip()
        except (anthropic.APIStatusError, anthropic.APIConnectionError, RuntimeError) as exc:
            log.warning("Panorama não gerado com %s: %s", modelo, exc)
    return ""


AGRUPAMENTO_SCHEMA = {
    "type": "object",
    "properties": {"grupos": {"type": "array", "items": {
        "type": "object", "properties": {"ids": {"type": "array", "items": {"type": "string"}}},
        "required": ["ids"], "additionalProperties": False}}},
    "required": ["grupos"],
    "additionalProperties": False,
}


def agrupar_repetidos(client: anthropic.Anthropic, items: list[dict]) -> list[list[str]]:
    """Grupos de itens que noticiam o MESMO fato (ex.: o mesmo guia da ANPD em cinco veículos)."""
    if len(items) < 2:
        return []
    listing = "\n".join(json.dumps({"id": i["id"], "titulo": i["titulo"], "veiculo": i["veiculo"],
                                    "resumo": (i.get("ia") or {}).get("resumo", "")}, ensure_ascii=False)
                         for i in items)
    system = "Você organiza um relatório de monitoramento e precisa evitar notícias repetidas."
    user = ("Agrupe os itens abaixo que tratam do MESMO fato ou ato (a mesma decisão, o mesmo guia, o mesmo "
            "projeto, a mesma multa), ainda que noticiados por veículos diferentes e com títulos diferentes. "
            "Fatos apenas parecidos ou do mesmo tema, mas distintos, ficam separados. Devolva só os grupos "
            "com 2 ou mais ids.\n\n" + listing)
    for modelo in dict.fromkeys([MODELO_RELATORIO, MODEL]):
        try:
            texto = _call(client, system=system, user=user, schema=AGRUPAMENTO_SCHEMA, max_tokens=4000, model=modelo)
            validos = {i["id"] for i in items}
            return [[x for x in g["ids"] if x in validos] for g in json.loads(texto)["grupos"]
                    if len([x for x in g["ids"] if x in validos]) > 1]
        except (anthropic.APIStatusError, anthropic.APIConnectionError, RuntimeError, ValueError, KeyError,
                TypeError) as exc:
            log.warning("Agrupamento não feito com %s: %s", modelo, exc)
    return []
