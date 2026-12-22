"""Execução completa: coleta → deduplicação → classificação com IA → tradução → saídas.

Uso:
    python -m monitor                 # execução normal
    python -m monitor --sem-ia        # só coleta, sem chamar a API do Claude
    python -m monitor --sem-email     # não envia e-mail
    python -m monitor --abrir-issue   # abre a issue de revisão da varredura (usado pelo GitHub Actions)
    python -m monitor --relatorio     # gera o relatório semanal (usado na varredura de sexta)
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from . import outputs, relatorio
from .fetch import collect, eh_oficial, plain_letters, title_key, veiculo_aprovado

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DATA = DOCS / "data"
ITEMS_PATH = DATA / "itens.json"
OCULTOS_PATH = ROOT / "config" / "ocultos.json"
VISTOS_PATH = ROOT / "config" / "documentos_vistos.json"  # links já vistos nas páginas de documentos
MAX_DOCUMENTOS = 8  # documentos novos lidos pelo agente por execução (o resto fica para a próxima)
RELATORIOS_META = ROOT / "config" / "relatorios.json"   # só as datas dos relatórios (o conteúdo é privado)
SAIDA = ROOT / "saida" / "relatorios"                    # pasta temporária, ignorada pelo Git

# Limite de itens enviados à IA por execução (controle de custo).
MAX_CLASSIFICAR = int(os.environ.get("MAX_CLASSIFICAR") or "500")
# Notícias completas lidas por execução (itens de impacto 3+ ainda não lidos).
MAX_LEITURAS = int(os.environ.get("MAX_LEITURAS") or "150")
# Relevância mínima (0–5) para entrar no feed RSS (o feed usa MIN_RELEVANCIA + 1).
MIN_RELEVANCIA = int(os.environ.get("MIN_RELEVANCIA") or "2")

log = logging.getLogger("monitor")


# ───────────────────────── itens removidos pela equipe ─────────────────────────

def load_ocultos(path: Path | None = None) -> list[dict]:
    path = path or OCULTOS_PATH
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def save_ocultos(ocultos: list[dict], path: Path | None = None) -> None:
    path = path or OCULTOS_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ocultos, ensure_ascii=False, indent=1), encoding="utf-8")


# ───────────────────────── tradução ─────────────────────────

def traduzir(items: list[dict], data_dir: Path) -> str:
    """Traduz itens e panoramas pendentes. Retorna uma frase de situação para o status.json."""
    from .translate import TradutorClaude, TraducaoIndisponivel, criar_tradutor, pendentes, traduzir_itens

    try:
        tradutor = criar_tradutor()
    except TraducaoIndisponivel as exc:
        log.warning("Tradução indisponível: %s", exc)
        return f"indisponível: {exc}"
    uso = tradutor.uso()
    if uso and uso[1] and uso[0] > 0.85 * uso[1]:
        log.warning("Cota do DeepL acima de 85%%: só itens de impacto 3+ serão traduzidos nesta execução.")
        items = [i for i in items if i.get("manual") or (i.get("ia") or {}).get("relevancia", 0) >= 3]
    try:
        try:
            n = traduzir_itens(items, tradutor)
        except TraducaoIndisponivel as exc:  # crédito do DeepL acabou no meio: segue com o Claude
            if isinstance(tradutor, TradutorClaude) or not os.environ.get("ANTHROPIC_API_KEY"):
                raise
            log.warning("%s; continuando com o Claude.", exc)
            tradutor = TradutorClaude()
            n = traduzir_itens(items, tradutor)
        except Exception as exc:  # noqa: BLE001 — Claude falhou: tenta o DeepL, se houver chave
            if not isinstance(tradutor, TradutorClaude) or not os.environ.get("DEEPL_API_KEY"):
                raise
            from .translate import Tradutor
            log.warning("Tradução com o Claude falhou (%s); usando o DeepL.", exc)
            tradutor = Tradutor()
            n = traduzir_itens(items, tradutor)
    except TraducaoIndisponivel as exc:
        log.warning("Tradução interrompida: %s", exc)
        return f"interrompida: {exc}"
    except Exception as exc:  # noqa: BLE001 — falha na tradução não deve perder a coleta
        log.error("Falha na tradução: %s", exc)
        return f"falhou: {str(exc)[:120]}"
    faltam = len(pendentes(items))
    log.info("Traduzidos %d itens (%d caracteres); faltam %d.", n, tradutor.caracteres, faltam)
    uso = tradutor.uso()
    cota = f"; DeepL: {uso[0]:,} de {uso[1]:,} caracteres usados no período do plano".replace(",", ".") if uso else ""
    motor = "Claude" if isinstance(tradutor, TradutorClaude) else "DeepL"
    return f"ok, {motor} ({n} traduzidos, {tradutor.caracteres:,} caracteres".replace(",", ".") + \
        (f", {faltam} na fila" if faltam else "") + f"){cota}"


def publicar(items: list[dict], docs: Path, status: dict) -> None:
    """Grava a base e todos os arquivos derivados do site."""
    data = docs / "data"
    data.mkdir(parents=True, exist_ok=True)
    # Marca itens de canais oficiais: a aba "Decisões" do site só mostra esses e os da curadoria.
    regras = (yaml.safe_load((ROOT / "config" / "sources.yaml").read_text(encoding="utf-8")) or {}).get("veiculos")
    for item in items:
        item["oficial"] = eh_oficial(item, regras)
    outputs.save_items(data / "itens.json", items)
    outputs.write_csv(data / "eca_digital.csv", items)
    outputs.write_rss(docs / "feed.xml", items, MIN_RELEVANCIA + 1, lang="pt")
    outputs.write_rss(docs / "feed-en.xml", items, MIN_RELEVANCIA + 1, lang="en")
    status_path = data / "status.json"
    atual = json.loads(status_path.read_text(encoding="utf-8")) if status_path.exists() else {}
    atual.update(status)
    atual["total"] = len(items)
    status_path.write_text(json.dumps(atual, ensure_ascii=False, indent=1), encoding="utf-8")


# ───────────────────────── execução ─────────────────────────

def _alerta(texto: str) -> None:
    """Registra um problema que deve deixar a execução vermelha no GitHub (depois de salvar a coleta)."""
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    with (SAIDA.parent / "ALERTA.txt").open("a", encoding="utf-8") as fh:
        fh.write(texto + "\n")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Monitor ECA Digital")
    parser.add_argument("--sem-ia", action="store_true", help="não chama a API do Claude")
    parser.add_argument("--sem-email", action="store_true", help="não envia o boletim por e-mail")
    parser.add_argument("--sem-traducao", action="store_true", help="não chama o DeepL")
    parser.add_argument("--sem-leitura", action="store_true", help="não lê as notícias completas")
    parser.add_argument("--abrir-issue", action="store_true", help="abre a issue de revisão no GitHub")
    parser.add_argument("--revisao-semanal", action="store_true",
                        help="com --abrir-issue: a issue lista os itens coletados nos últimos 7 dias, não só os desta execução")
    parser.add_argument("--relatorio", action="store_true", help="gera o relatório semanal")
    parser.add_argument("--config", default=str(ROOT / "config" / "sources.yaml"))
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    date_label = now.astimezone(ZoneInfo("America/Sao_Paulo")).date().isoformat()  # usado na issue

    DATA.mkdir(parents=True, exist_ok=True)

    # 1. Coleta
    items = outputs.load_items(ITEMS_PATH)
    from .historico import itens_historicos, mesclar
    historico_path = Path(args.config).parent / "historico.yaml"  # marcos históricos (fonte da verdade)
    if historico_path.exists():
        items = mesclar(items, itens_historicos(historico_path))
    for item in items:  # corrige itens antigos com letras estilizadas
        item["titulo"] = plain_letters(item["titulo"])
    antes = len(items)  # veículos fora da lista de confiança saem também da base já existente
    items = [i for i in items if veiculo_aprovado(i, config.get("veiculos"))]
    if len(items) < antes:
        log.info("Removidos %d itens de veículos fora da lista.", antes - len(items))
    ocultos = load_ocultos()
    known_ids = {i["id"] for i in items} | {o["id"] for o in ocultos if o.get("id")}
    known_titles = {title_key(i["titulo"]) for i in items} | {
        title_key(o["titulo"]) for o in ocultos if o.get("titulo")
    }
    known_urls = {o["url"] for o in ocultos if o.get("url")}
    fetched, report = collect(config)
    fetched = filtrar_documentos_vistos(fetched, VISTOS_PATH)

    new_items = []
    for item in fetched:
        key = title_key(item["titulo"])
        if item["id"] in known_ids or key in known_titles or item["url"] in known_urls:
            continue  # já registrada (inclusive por outra busca/veículo) ou removida pela equipe
        known_ids.add(item["id"])
        known_titles.add(key)
        item["coletado_em"] = now.isoformat()
        item["publicado_em"] = item.get("publicado_em") or item["coletado_em"]  # documentos sem data
        new_items.append(item)
    items.extend(new_items)
    log.info("Coletados %d itens; %d novos.", len(fetched), len(new_items))

    # 2. Classificação com IA (itens novos + pendentes de execuções anteriores)
    ia_status = "desativada"
    client = None
    if not args.sem_ia:
        from .classify import ClassificationUnavailable, classify_items, make_client
        pending = [i for i in items if not i.get("ia")][:MAX_CLASSIFICAR]
        try:
            client = make_client()
            ler_documentos(client, items)
            n = classify_items(client, pending, base=items)
            ia_status = f"ok ({n} classificados)"
            log.info("Classificados %d de %d pendentes.", n, len(pending))
        except ClassificationUnavailable as exc:
            ia_status = f"indisponível: {exc}"
            log.warning("IA indisponível: %s", exc)
            client = None

    # 2b. Leitura das notícias completas (impacto 3+) e novo resumo, mais objetivo, a partir do texto
    leitura_status = "desativada"
    if client is not None and not args.sem_leitura:
        from .classify import classify_items
        from .leitura import ler_itens
        alvo = [i for i in items if not i.get("manual") and not i.get("leitura")
                and (i.get("ia") or {}).get("relevancia", 0) >= 3][:MAX_LEITURAS]
        if alvo:
            contagem = ler_itens(alvo)
            com_texto = [i for i in alvo if i.get("_texto")]
            n = classify_items(client, com_texto, campo_texto="_texto", max_texto=7000, lote=3, base=items)
            for i in alvo:
                i.pop("_texto", None)
            leitura_status = (f"ok ({contagem['ok']} lidas, {contagem['assinatura']} com assinatura, "
                              f"{contagem['sem_texto'] + contagem['falha']} sem texto; {n} resumos refeitos)")
        else:
            leitura_status = "nada a ler"
        log.info("Leitura: %s", leitura_status)

    # 2b'. Campo "Contexto" (antes "Por que importa"): os itens antigos são reescritos aos poucos com as
    #      instruções novas (factual, com artigo da lei ou decreto e ligação com notícias anteriores).
    if client:
        from .classify import refazer_contexto
        refeitos = refazer_contexto(client, items, items)
        if refeitos:
            log.info("Contexto reescrito em %d itens.", refeitos)

    # 2c. Fora do tema (relevância 0 dada pela IA): sai da base e não volta nas próximas varreduras.
    #     O escopo do monitor é o ambiente digital, que é o escopo do ECA Digital.
    fora = [i for i in items if not i.get("manual") and (i.get("ia") or {}).get("relevancia") == 0]
    if fora:
        from .curadoria import _ocultar
        for item in fora:
            _ocultar(items, ocultos, item, "fora do tema (relevância 0 pela IA)", now)
        save_ocultos(ocultos)
        log.info("Removidos %d itens fora do tema.", len(fora))

    # 2d. Repetidos: o mesmo fato noticiado duas vezes (ex.: matéria e áudio do Senado sobre o mesmo projeto).
    #     Fica um item por fato (prioridade: curadoria, canal oficial, maior relevância, publicação mais antiga);
    #     os outros saem da base e não voltam. Só roda quando a varredura trouxe novidades.
    if client and new_items:
        removidos = remover_repetidos(client, items, ocultos, now)
        if removidos:
            save_ocultos(ocultos)
            log.info("Removidos %d itens repetidos.", removidos)

    # 3. Relatório semanal (destaques por impacto prático + panorama escrito pela IA). Privado: vai por e-mail.
    registro, relatorio_status = None, "não solicitado"
    if args.relatorio and not args.sem_email and not relatorio.email_configurado():
        relatorio_status = "não gerado: e-mail não configurado (SMTP_HOST e RELATORIO_PARA ou RELATORIO_PARA_EN)"
        log.warning("Relatório %s", relatorio_status)
        _alerta(relatorio_status)
    elif args.relatorio:
        registro = relatorio.gerar(items, client, now, RELATORIOS_META)
        relatorio_status = "sem itens no período" if registro is None else "gerado"

    # 4. Tradução (depois da IA, para traduzir também os resumos)
    traducao_status = "desativada" if args.sem_traducao else traduzir(items, DATA)

    # 5. Saídas
    publicar(items, DOCS, {
        "atualizado_em": now.isoformat(),
        "novos": len(new_items),
        "relatorio": relatorio_status,
        "ia": ia_status,
        "leitura": leitura_status,
        "traducao": traducao_status,
        "fontes": report,
    })

    if registro:
        relatorio.traduzir_panorama(registro)
        arquivos = relatorio.gerar_arquivos(registro, items, SAIDA)
        if not args.sem_email:
            try:
                relatorio.enviar_email(registro, items, arquivos)
            except Exception as exc:  # noqa: BLE001 — a coleta segue; o alerta deixa a execução vermelha no fim
                log.error("Falha ao enviar o relatório por e-mail: %s", exc)
                _alerta(f"falha ao enviar o relatório por e-mail: {exc}")
        # só conta como edição o que saiu (com --sem-email, basta ter sido gerado)
        relatorio.registrar_envio(registro, RELATORIOS_META, exigir_envio=not args.sem_email)

    # 6. Issue de revisão da varredura
    if args.abrir_issue and args.revisao_semanal:  # varredura diária, revisão uma vez por semana
        desde = now - timedelta(days=7)
        new_items = [i for i in items if not i.get("manual") and i.get("coletado_em")
                     and datetime.fromisoformat(i["coletado_em"]) > desde]
    if args.abrir_issue and new_items:
        from .curadoria import GitHub, abrir_issue_varredura
        try:
            abrir_issue_varredura(GitHub.from_env(), new_items, date_label)
        except Exception as exc:  # noqa: BLE001 — a coleta já foi salva; só avisa
            log.error("Não foi possível abrir a issue de revisão: %s", exc)



def filtrar_documentos_vistos(fetched: list[dict], caminho: Path) -> list[dict]:
    """Páginas de documentos (sem datas): só passam os links que a rotina ainda não tinha visto.

    Na primeira vez que uma página é lida, tudo o que já estava nela é só registrado, para não encher o
    monitor de documentos antigos."""
    vistos = json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else {}
    saida, mudou = [], False
    novas_fontes = {i["fonte"] for i in fetched if i.get("documento")} - set(vistos)
    for item in fetched:
        if not item.get("documento"):
            saida.append(item)
            continue
        fonte = item["fonte"]
        primeira_vez = fonte in novas_fontes
        lista = vistos.setdefault(fonte, [])
        if item["url"] in lista:
            continue
        lista.append(item["url"])
        mudou = True
        padrao = item.pop("primeira_vez", "")
        # seções por ano ("Ano - 2026") contam; as demais seções da página não (os títulos delas se misturam)
        secao = item["trecho"] if item["trecho"].lower().startswith("ano") else ""
        if not primeira_vez or (padrao and re.search(padrao, f"{secao} {item['titulo']}", re.I)):
            saida.append(item)
    if mudou:
        caminho.write_text(json.dumps(vistos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return saida


def juntar_titulo(nome: str, titulo: str) -> str:
    """Título do documento: o do agente; o nome do link ("Nota Técnica nº 4/2026...") só entra na frente
    quando o número do documento não aparece no título do agente."""
    titulo = (titulo or "").strip()
    if not titulo:
        return nome
    numero = re.search(r"\d+/\d{4}", nome)
    if numero and numero.group() not in titulo:
        return f"{nome}: {titulo}"
    return titulo


def ler_documentos(client, items: list[dict]) -> None:
    """Documentos novos (PDFs de páginas como a da ANPD): o agente da curadoria lê o PDF e devolve título,
    data e resumo. Depois disso, o item é classificado como os demais (e sai se não for do tema)."""
    from . import agente
    from .curadoria import _data

    fila = [i for i in items if i.get("documento") and not i.get("ia") and not i.get("documento_lido")]
    for item in fila[:MAX_DOCUMENTOS]:
        item["documento_lido"] = True
        try:
            ficha = agente.preencher(client, agente.baixar(item["url"]), item["url"])
        except Exception as exc:  # noqa: BLE001 — um PDF ilegível não para a rotina
            log.warning("Documento %s não lido: %s", item["url"], exc)
            continue
        item["titulo"] = juntar_titulo(item["titulo"], ficha.get("titulo", ""))
        # Data: a mais antiga entre a que o site do órgão mostra ("Publicado em"/"Criado em") e a que o agente
        # achou no documento (assinatura); a mais nova costuma ser de atualização. A data da coleta nunca vira
        # data de publicação: sem data, o item fica marcado como "data não informada".
        datas = [d for d in (_data(agente.data_no_site(item["url"])), _data(ficha.get("data") or "")) if d]
        data = min(datas) if datas else None
        if data:
            item["publicado_em"] = data
            item.pop("data_incerta", None)
        else:
            item["data_incerta"] = True
        item["trecho"] = " ".join(x for x in (ficha.get("resumo", ""), ficha.get("por_que_importa", "")) if x)


def remover_repetidos(client, items: list[dict], ocultos: list[dict], now, dias: int = 14) -> int:
    """Agrupa (com IA) os itens recentes que tratam do mesmo fato e deixa só um de cada grupo."""
    from .classify import agrupar_repetidos
    from .curadoria import _ocultar
    from .relatorio import _rel

    limite = (now - timedelta(days=dias)).isoformat()
    recentes = [i for i in items if (i.get("publicado_em") or i.get("coletado_em") or "") >= limite
                and (i.get("ia") or {}).get("resumo")]
    por_id = {i["id"]: i for i in recentes}
    prioridade = lambda i: (0 if i.get("manual") else 1, 0 if i.get("grupo") == "oficial" else 1, -_rel(i),
                            i.get("publicado_em") or "")
    removidos = 0
    for grupo in agrupar_repetidos(client, recentes):
        membros = sorted((por_id[x] for x in grupo if x in por_id and por_id[x] in items), key=prioridade)
        principal = membros[0] if membros else None
        for item in membros[1:]:
            if item.get("manual"):
                continue  # curadoria nunca sai sozinha
            _ocultar(items, ocultos, item, f"repetido do item {principal['id']}", now)
            removidos += 1
    return removidos


if __name__ == "__main__":
    main()
