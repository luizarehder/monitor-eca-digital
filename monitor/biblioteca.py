"""Converte o levantamento bibliográfico (planilha .xlsx) na Biblioteca do site (docs/data/biblioteca.json).

Uso: python -m monitor.biblioteca caminho/da/planilha.xlsx

A planilha segue o modelo do levantamento: colunas ID, Title (ou Título), Categoria, Subcategoria, Autoria, Ano,
Link e Resumo, com o cabeçalho na linha 4. Células marcadas com [TBD] (pendentes de conferência) entram no site
sem a marca; um resumo só com [TBD] fica vazio. Categorias e subcategorias vêm numeradas ("2.1. Artigo
científico"); a numeração é usada só para ordenar.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SAIDA = ROOT / "docs" / "data" / "biblioteca.json"
COLUNAS = {"id": "id", "title": "titulo", "titulo": "titulo", "título": "titulo", "categoria": "categoria",
           "subcategoria": "subcategoria", "autoria": "autoria", "ano": "ano", "link": "link", "resumo": "resumo"}


def _limpo(v) -> str:
    """Texto sem espaços extras e sem as marcas [TBD] de pendência da planilha."""
    if v is None:
        return ""
    return re.sub(r"\s+", " ", str(v).replace("[TBD]", "")).strip()


def _rotulo(v: str) -> tuple[str, str]:
    """'2.1. Artigo científico' -> ('2.1', 'Artigo científico')."""
    m = re.match(r"^\s*([\d.]+?)\.?\s+(.*)$", v or "")
    return (m.group(1), m.group(2).strip()) if m else ("9", (v or "").strip())


def ler(path: Path) -> list[dict]:
    import openpyxl
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
    linhas = list(ws.iter_rows(values_only=True))
    cab_i = next(i for i, r in enumerate(linhas) if r and any(_limpo(c).lower() in ("title", "título", "titulo") for c in r))
    cab = {j: COLUNAS[_limpo(c).lower()] for j, c in enumerate(linhas[cab_i]) if _limpo(c).lower() in COLUNAS}
    obras = []
    for r in linhas[cab_i + 1:]:
        d = {campo: r[j] if j < len(r) else None for j, campo in cab.items()}
        titulo = _limpo(d.get("titulo"))
        if not titulo:
            continue
        cat_n, cat = _rotulo(_limpo(d.get("categoria")))
        sub_n, sub = _rotulo(_limpo(d.get("subcategoria")))
        ano = d.get("ano")
        ano = int(ano) if isinstance(ano, (int, float)) and ano > 1900 else None
        link = _limpo(d.get("link"))
        if not link.startswith("http"):
            # sem link válido a obra fica só na planilha, fora do site
            print(f"Fora do site (sem link): obra {_limpo(d.get('id'))}")
            continue
        obras.append({
            "id": _limpo(d.get("id")),
            "titulo": titulo,
            "autoria": _limpo(d.get("autoria")).rstrip(";"),
            "ano": ano,
            "categoria": cat or "Outros", "cat_ordem": cat_n,
            "subcategoria": sub or "", "sub_ordem": sub_n,
            "link": quote(link, safe=":/?#[]@!$&'()*+,;=%~"),
            "resumo": _limpo(d.get("resumo")),
        })
    # mais recentes primeiro; sem ano no fim
    obras.sort(key=lambda o: (-(o["ano"] or 0), o["titulo"].lower()))
    return obras


def links_divergentes(path: Path) -> list[tuple[str, str, str]]:
    """Obras cujo hyperlink na planilha aponta para endereço diferente do texto do link: (id, texto, destino)."""
    from urllib.parse import unquote
    import openpyxl
    ws = openpyxl.load_workbook(path).active
    linhas = list(ws.iter_rows())
    cab_i = next(i for i, r in enumerate(linhas) if any(_limpo(c.value).lower() in ("title", "título", "titulo") for c in r))
    cab = {COLUNAS.get(_limpo(c.value).lower()): j for j, c in enumerate(linhas[cab_i])}
    erros = []
    for r in linhas[cab_i + 1:]:
        c = r[cab["link"]]
        texto, destino = _limpo(c.value), (c.hyperlink.target if c.hyperlink else "") or ""
        if texto.startswith("http") and destino and unquote(destino).strip().split("#")[0] != unquote(texto).split("#")[0]:
            erros.append((_limpo(r[cab["id"]].value), texto, destino))
    return erros


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 1
    for id_, texto, destino in links_divergentes(Path(argv[0])):
        print(f"Aviso: obra {id_}: o texto do link é {texto}, mas o hyperlink leva a {destino}")
    obras = ler(Path(argv[0]))
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps({"atualizado_em": datetime.now(timezone.utc).date().isoformat(), "obras": obras},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(obras)} obras gravadas em {SAIDA.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
