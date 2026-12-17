"""Marcos históricos do ECA Digital (config/historico.yaml) incluídos na base do monitor.

Uso: python -m monitor.historico   (idempotente: atualiza os itens históricos e regrava o site)

Cada marco vira um item de curadoria (`manual`) marcado com `historico`, com resumo e versão em inglês
escritos à mão. A data de coleta é a própria data do fato, para que o item entre na ordem cronológica
e não apareça como novidade nos filtros recentes nem no relatório semanal.
"""
from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

import yaml

from . import outputs
from .translate import _hash, _origem

ROOT = Path(__file__).resolve().parent.parent
HISTORICO_PATH = ROOT / "config" / "historico.yaml"
log = logging.getLogger(__name__)


def _id(entrada: dict) -> str:
    return "h" + hashlib.sha1(f"{entrada['url']}|{entrada['data']}".encode("utf-8")).hexdigest()[:15]


def itens_historicos(path: Path = HISTORICO_PATH) -> list[dict]:
    entradas = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    itens = []
    for e in entradas:
        quando = f"{e['data']}T12:00:00-03:00"
        item = {
            "id": _id(e),
            "titulo": e["titulo"],
            "url": e["url"],
            "veiculo": e["veiculo"],
            "fonte": "Histórico (curadoria)",
            "grupo": "curadoria",
            "idioma": "pt",
            "trecho": "",
            "publicado_em": quando,
            "coletado_em": quando,
            "manual": True,
            "historico": True,
            "ia": {
                "relevancia": int(e.get("relevancia", 4)),
                "categoria": e["categoria"],
                "jurisdicao": e.get("jurisdicao", "brasil"),
                "temas": e.get("temas") or ["outro"],
                "resumo": e.get("resumo", ""),
                "por_que_importa": e.get("por_que_importa", ""),
                "entidades": [],
                "modelo": "curadoria",
            },
            "en": {k: v for k, v in (e.get("en") or {}).items() if v},
        }
        if item["en"]:  # tradução revisada à mão: a rotina não traduz de novo
            item["trad_hash"] = _hash(_origem(item))
        itens.append(item)
    return itens


def mesclar(items: list[dict], historicos: list[dict]) -> list[dict]:
    """Substitui os itens históricos da base pelos do arquivo (inclusive removendo os que saíram dele)."""
    ids = {h["id"] for h in historicos}
    resto = [i for i in items if not i.get("historico") and i["id"] not in ids]
    return resto + historicos


def main() -> None:
    from .__main__ import DOCS, ITEMS_PATH, publicar
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    items = mesclar(outputs.load_items(ITEMS_PATH), itens_historicos())
    status_path = DOCS / "data" / "status.json"
    status = json.loads(status_path.read_text(encoding="utf-8")) if status_path.exists() else {}
    publicar(items, DOCS, {k: v for k, v in status.items() if k != "total"})
    log.info("Base com %d itens, %d históricos.", len(items), sum(1 for i in items if i.get("historico")))


if __name__ == "__main__":
    main()
