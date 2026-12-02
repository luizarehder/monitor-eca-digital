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
    "legislacao": "Projetos de lei, tramitação, audiências e votações no Legislativo",
    "regulamentacao": "Decretos, resoluções, guias, consultas públicas e normas infralegais (ANPD e outros órgãos)",
    "fiscalizacao": "Fiscalização e sanções: processos, notificações, TACs, ações de ANPD, Senacon, Procon, MP",
    "jurisprudencia": "Decisões e julgamentos de tribunais",
    "implementacao": "Adequação de empresas e plataformas (mudanças de produto, verificação de idade, políticas)",
    "sociedade_civil_academia": "Estudos, pesquisas, notas técnicas, posicionamentos e eventos de organizações e academia",
    "debate_publico": "Reportagens gerais, artigos de opinião e debate público",
}
JURISDICOES = [
    "brasil", "uniao_europeia", "reino_unido", "estados_unidos", "australia",
    "america_latina", "global_multilateral", "outra",
]
TEMAS = [
    "verificacao_idade", "supervisao_parental", "dados_pessoais_criancas", "publicidade_perfilamento",
    "jogos_loot_boxes", "conteudo_nocivo_moderacao", "exploracao_abuso_sexual", "design_viciante",
    "idade_minima_redes_sociais", "lojas_aplicativos", "inteligencia_artificial", "educacao_escolas",
    "governanca_autoridade", "outro",
]

SYSTEM_PROMPT = f"""Você apoia uma pesquisadora da FGV que acompanha o ECA Digital (Lei nº 15.211/2025, \
Estatuto Digital da Criança e do Adolescente, originado do PL 2.628/2022) e, de forma mais ampla, a \
regulação da proteção de crianças e adolescentes no ambiente digital, no Brasil e no exterior. A ANPD é a \
autoridade administrativa central para o ECA Digital.

Você receberá uma lista de itens coletados automaticamente (título, veículo, trecho). Para cada item:

1. relevancia (0 a 5): quão útil é para essa pesquisa.
   5 = desenvolvimento normativo, regulatório ou judicial direto sobre o ECA Digital ou proteção de crianças online;
   3 = notícia substantiva sobre o tema (ex.: adequação de plataformas, estudos relevantes, leis estrangeiras);
   1 = menção tangencial; 0 = fora do tema (ex.: "ECA" em outro sentido, crimes comuns sem dimensão digital, \
esportes, promoções). Seja rigorosa: falsos positivos de busca devem receber 0.
2. categoria: uma de {json.dumps(CATEGORIAS, ensure_ascii=False)}
3. jurisdicao: a jurisdição principal tratada.
4. temas: de 1 a 3 temas da lista permitida.
5. resumo: 2 ou 3 frases em português, factuais, dizendo o que aconteceu, quem são os atores e qual o estágio \
(ex.: proposta, aprovado, em consulta, decidido). Mesmo se o item estiver em inglês ou espanhol, escreva em português. \
Use apenas o que está no título e no trecho; não invente datas, números ou desdobramentos. Se a informação for \
insuficiente, diga isso brevemente.
6. por_que_importa: 1 frase sobre a relevância para quem estuda o ECA Digital (ou string vazia se relevancia <= 1).
7. entidades: órgãos, empresas, tribunais, normas e pessoas centrais citadas (no máximo 6).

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
    },
    "required": ["id", "relevancia", "categoria", "jurisdicao", "temas", "resumo", "por_que_importa", "entidades"],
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


def _call(client: anthropic.Anthropic, *, system: str, user: str, schema: dict | None, max_tokens: int):
    kwargs = {}
    if schema is not None:
        kwargs["output_config"] = {"effort": "low", "format": {"type": "json_schema", "schema": schema}}
    else:
        kwargs["output_config"] = {"effort": "low"}
    if MODEL in FALLBACK_MODELS:
        # Se o modelo principal recusar, a API tenta automaticamente um modelo alternativo.
        create = client.beta.messages.create
        kwargs.update(betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    else:
        create = client.messages.create
    response = create(
        model=MODEL,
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


def _format_batch(batch: list[dict]) -> str:
    lines = []
    for item in batch:
        lines.append(json.dumps({
            "id": item["id"],
            "titulo": item["titulo"],
            "veiculo": item["veiculo"],
            "fonte_monitorada": item["fonte"],
            "idioma": item["idioma"],
            "trecho": item.get("trecho", "")[:600],
        }, ensure_ascii=False))
    return "Itens para classificar (um JSON por linha):\n" + "\n".join(lines)


def classify_items(client: anthropic.Anthropic, items: list[dict]) -> int:
    """Preenche o campo `ia` de cada item (in place). Retorna quantos foram classificados.

    Itens de um lote que falhar ficam sem classificação e são tentados de novo na próxima execução.
    """
    done = 0
    for start in range(0, len(items), BATCH_SIZE):
        batch = items[start:start + BATCH_SIZE]
        try:
            text = _call(client, system=SYSTEM_PROMPT, user=_format_batch(batch),
                         schema=OUTPUT_SCHEMA, max_tokens=16000)
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as exc:
            raise ClassificationUnavailable(str(exc)) from exc
        except anthropic.NotFoundError as exc:
            raise ClassificationUnavailable(f"modelo não encontrado: {MODEL}") from exc
        except (anthropic.APIStatusError, anthropic.APIConnectionError, RuntimeError) as exc:
            log.warning("Lote %d não classificado: %s", start // BATCH_SIZE, exc)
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


def write_overview(client: anthropic.Anthropic, items: list[dict], date_label: str) -> str:
    """Parágrafos de panorama para o boletim, a partir dos resumos já gerados."""
    if not items:
        return ""
    listing = "\n".join(
        f"- [{i['ia']['categoria']} | {i['ia']['jurisdicao']} | relevância {i['ia']['relevancia']}] "
        f"{i['titulo']} ({i['veiculo']}): {i['ia']['resumo']}"
        for i in items
    )
    system = ("Você redige o boletim de monitoramento sobre o ECA Digital e a proteção de crianças e "
              "adolescentes no ambiente digital para uma equipe de pesquisa da FGV.")
    user = (f"Itens novos do boletim de {date_label}:\n{listing}\n\n"
            "Escreva um panorama em português com 1 a 3 parágrafos curtos (no máximo 180 palavras no total): "
            "comece pelos desenvolvimentos normativos, regulatórios e judiciais no Brasil, depois o cenário "
            "internacional, se houver. Use só as informações acima, sem inventar fatos. Texto corrido, sem "
            "títulos, listas ou markdown.")
    try:
        return _call(client, system=system, user=user, schema=None, max_tokens=4000).strip()
    except (anthropic.APIStatusError, anthropic.APIConnectionError, RuntimeError) as exc:
        log.warning("Panorama não gerado: %s", exc)
        return ""
