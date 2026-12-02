"""Execução completa: coleta → deduplicação → classificação com IA → saídas.

Uso:
    python -m monitor                 # execução normal (usada pelo GitHub Actions)
    python -m monitor --sem-ia        # só coleta, sem chamar a API do Claude
    python -m monitor --sem-email     # não envia e-mail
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

# Limite de itens enviados à IA por execução (controle de custo).
MAX_CLASSIFICAR = int(os.environ.get("MAX_CLASSIFICAR") or "500")
# Relevância mínima (0–5) para entrar no boletim e no feed RSS.
MIN_RELEVANCIA = int(os.environ.get("MIN_RELEVANCIA") or "2")

log = logging.getLogger("monitor")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Monitor ECA Digital")
    parser.add_argument("--sem-ia", action="store_true", help="não chama a API do Claude")
    parser.add_argument("--sem-email", action="store_true", help="não envia o boletim por e-mail")
    parser.add_argument("--config", default=str(ROOT / "config" / "sources.yaml"))
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    date_label = now.astimezone(ZoneInfo("America/Sao_Paulo")).date().isoformat()

    DATA.mkdir(parents=True, exist_ok=True)

    # 1. Coleta
    items = outputs.load_items(ITEMS_PATH)
    known_ids = {i["id"] for i in items}
    known_titles = {title_key(i["titulo"]) for i in items}
    fetched, report = collect(config)

    new_items = []
    for item in fetched:
        key = title_key(item["titulo"])
        if item["id"] in known_ids or key in known_titles:
            continue  # mesma notícia já registrada (inclusive vinda de outra busca/veículo)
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
    #    Inclui os itens classificados nesta execução, inclusive pendentes de execuções anteriores.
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

    # 4. Saídas
    outputs.save_items(ITEMS_PATH, items)
    outputs.write_csv(DATA / "eca_digital.csv", items)
    outputs.write_rss(DOCS / "feed.xml", items, MIN_RELEVANCIA + 1)
    (DATA / "status.json").write_text(json.dumps({
        "atualizado_em": now.isoformat(),
        "novos": len(new_items),
        "no_boletim": len(digest),
        "total": len(items),
        "ia": ia_status,
        "fontes": report,
    }, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
