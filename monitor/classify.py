"""Classificação e resumo dos itens com a API do Claude (Anthropic)."""

from __future__ import annotations

import json
import logging
import os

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
e em que estágio está (proposta, aprovado, em consulta, decidido, em vigor), com datas e números quando houver. \
Sem adjetivos, sem opinião e sem frases genéricas. Mesmo se o item estiver em inglês ou espanhol, escreva em \
português. Use só o que está no material recebido; não invente. Se houver só o título, resuma o título em uma \
frase, sem comentar que falta informação.
6. por_que_importa: 1 frase curta (no máximo 25 palavras) e direta sobre o efeito prático: o que muda na \
aplicação do ECA Digital (obrigações, prazos, interpretação, fiscalização) ou, para itens estrangeiros, por que \
serve de referência ao Brasil. String vazia se relevancia <= 2.
7. entidades: órgãos, empresas, tribunais, normas e pessoas centrais citadas (no máximo 6).
8. norma: a norma principal de que o item trata, uma de {json.dumps(NORMAS, ensure_ascii=False)}. \
Use "eca_digital" para o ECA Digital e para a proteção de crianças online em geral. As demais são NORMAS \
RELACIONADAS e só estão no escopo quando o item trata de crianças ou adolescentes no ambiente digital: se uma \
notícia sobre LGPD, IA, apostas, regulação de plataformas etc. não falar de crianças ou adolescentes, dê \
relevancia 0. Para normas relacionadas, a relevância segue a mesma escala, pensando no efeito sobre a proteção \
de crianças e adolescentes no ambiente digital.

Devolva um objeto para cada id recebido, mantendo o id exatamente igual."""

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


def _format_batch(batch: list[dict], campo_texto: str = "trecho", max_texto: int = 600) -> str:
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
    return "Itens para classificar (um JSON por linha):\n" + "\n".join(lines)


def classify_items(client: anthropic.Anthropic, items: list[dict], campo_texto: str = "trecho",
                   max_texto: int = 600, lote: int = BATCH_SIZE) -> int:
    """Preenche o campo `ia` de cada item (in place). Retorna quantos foram classificados.

    Com `campo_texto="_texto"`, usa o texto completo da notícia (ver leitura.py), em lotes menores.

    Itens de um lote que falhar ficam sem classificação e são tentados de novo na próxima execução.
    """
    done = 0
    for start in range(0, len(items), lote):
        batch = items[start:start + lote]
        try:
            text = _call(client, system=SYSTEM_PROMPT, user=_format_batch(batch, campo_texto, max_texto),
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
            result["modelo"] = MODEL
            item["ia"] = result
            done += 1
    return done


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
            "Use só as informações acima, "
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
