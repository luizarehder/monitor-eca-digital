"""Execução completa: coleta → deduplicação → classificação com IA → tradução → saídas.

Uso:
    python -m monitor                 # execução normal
    python -m monitor --sem-ia        # só coleta, sem chamar a API do Claude
    python -m monitor --sem-email     # não envia e-mail
    python -m monitor --abrir-issue   # abre a issue de revisão da varredura (usado pelo GitHub Actions)
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from . import outputs
from .fetch import collect, title_key

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DATA = DOCS / "data"
ITEMS_PATH = DATA / "itens.json"
OCULTOS_PATH = ROOT / "config" / "ocultos.json"

# Limite de itens enviados à IA por execução (controle de custo).
MAX_CLASSIFICAR = int(os.environ.get("MAX_CLASSIFICAR") or "500")
# Relevância mínima (0–5) para entrar no boletim e no feed RSS.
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
    from .translate import TraducaoIndisponivel, Tradutor, pendentes, traduzir_boletins, traduzir_itens

    try:
        tradutor = Tradutor()
    except TraducaoIndisponivel as exc:
        log.warning("Tradução indisponível: %s", exc)
        return f"indisponível: {exc}"
    try:
        n = traduzir_itens(items, tradutor)
        boletins_path = data_dir / "boletins.json"
        if boletins_path.exists():
            boletins = json.loads(boletins_path.read_text(encoding="utf-8"))
            if traduzir_boletins(boletins, tradutor):
                boletins_path.write_text(json.dumps(boletins, ensure_ascii=False, indent=1), encoding="utf-8")
    except TraducaoIndisponivel as exc:
        log.warning("Tradução interrompida: %s", exc)
        return f"interrompida: {exc}"
    except Exception as exc:  # noqa: BLE001 — falha na tradução não deve perder a coleta
        log.error("Falha na tradução: %s", exc)
        return f"falhou: {str(exc)[:120]}"
    faltam = len(pendentes(items))
    log.info("Traduzidos %d itens (%d caracteres); faltam %d.", n, tradutor.caracteres, faltam)
    return f"ok ({n} traduzidos" + (f", {faltam} na fila)" if faltam else ")")


def publicar(items: list[dict], docs: Path, status: dict) -> None:
    """Grava a base e todos os arquivos derivados do site."""
    data = docs / "data"
    data.mkdir(parents=True, exist_ok=True)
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

def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Monitor ECA Digital")
    parser.add_argument("--sem-ia", action="store_true", help="não chama a API do Claude")
    parser.add_argument("--sem-email", action="store_true", help="não envia o boletim por e-mail")
    parser.add_argument("--sem-traducao", action="store_true", help="não chama o DeepL")
    parser.add_argument("--abrir-issue", action="store_true", help="abre a issue de revisão no GitHub")
    parser.add_argument("--config", default=str(ROOT / "config" / "sources.yaml"))
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    date_label = now.astimezone(ZoneInfo("America/Sao_Paulo")).date().isoformat()

    DATA.mkdir(parents=True, exist_ok=True)

    # 1. Coleta
    items = outputs.load_items(ITEMS_PATH)
    ocultos = load_ocultos()
    known_ids = {i["id"] for i in items} | {o["id"] for o in ocultos if o.get("id")}
    known_titles = {title_key(i["titulo"]) for i in items} | {
        title_key(o["titulo"]) for o in ocultos if o.get("titulo")
    }
    known_urls = {o["url"] for o in ocultos if o.get("url")}
    fetched, report = collect(config)

    new_items = []
    for item in fetched:
        key = title_key(item["titulo"])
        if item["id"] in known_ids or key in known_titles or item["url"] in known_urls:
            continue  # já registrada (inclusive por outra busca/veículo) ou removida pela equipe
        known_ids.add(item["id"])
        known_titles.add(key)
        item["coletado_em"] = now.isoformat()
        new_items.append(item)
    items.extend(new_items)
    log.info("Coletados %d itens; %d novos.", len(fetched), len(new_items))

    # 2. Classificação com IA (itens novos + pendentes de execuções anteriores)
    ia_status = "desativada"
    overview = ""
    client = None
    pending = []
    if not args.sem_ia:
        from .classify import ClassificationUnavailable, classify_items, make_client, write_overview
        pending = [i for i in items if not i.get("ia")][:MAX_CLASSIFICAR]
        try:
            client = make_client()
            n = classify_items(client, pending)
            ia_status = f"ok ({n} classificados)"
            log.info("Classificados %d de %d pendentes.", n, len(pending))
        except ClassificationUnavailable as exc:
            ia_status = f"indisponível: {exc}"
            log.warning("IA indisponível: %s", exc)
            client = None

    # 3. Boletim: só com IA (sem classificação não há filtro de relevância).
    digest = []
    if client is not None:
        digest = outputs.digest_items([i for i in pending if i.get("ia")], MIN_RELEVANCIA)
    if digest:
        overview = write_overview(client, digest, date_label)
        outputs.save_digest(DOCS, date_label, overview, digest)
        if not args.sem_email:
            try:
                outputs.send_email(date_label, overview, digest)
            except Exception as exc:  # noqa: BLE001 — falha de e-mail não deve perder a coleta
                log.error("Falha ao enviar e-mail: %s", exc)

    # 4. Tradução (depois da IA, para traduzir também os resumos)
    traducao_status = "desativada" if args.sem_traducao else traduzir(items, DATA)

    # 5. Saídas
    publicar(items, DOCS, {
        "atualizado_em": now.isoformat(),
        "novos": len(new_items),
        "no_boletim": len(digest),
        "ia": ia_status,
        "traducao": traducao_status,
        "fontes": report,
    })

    # 6. Issue de revisão da varredura
    if args.abrir_issue and new_items:
        from .curadoria import GitHub, abrir_issue_varredura
        try:
            abrir_issue_varredura(GitHub.from_env(), new_items, date_label)
        except Exception as exc:  # noqa: BLE001 — a coleta já foi salva; só avisa
            log.error("Não foi possível abrir a issue de revisão: %s", exc)


if __name__ == "__main__":
    main()
