"""Converte o levantamento bibliográfico na Biblioteca do site (docs/data/biblioteca.json).

Uso: python -m monitor.biblioteca ORIGEM

ORIGEM pode ser uma planilha .xlsx, um arquivo .csv ou o endereço CSV da planilha publicada no Google
Planilhas (Arquivo > Compartilhar > Publicar na web > CSV). A rotina "Atualizar biblioteca" usa o endereço
publicado, guardado em config/biblioteca.txt. Obras sem link (ou com link [TBD]) ficam fora do site.
Se a leitura falhar ou não trouxer nenhuma obra, o arquivo do site não é alterado.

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


def _linhas(origem: str) -> list[tuple]:
    """Linhas da planilha, venha ela de um .xlsx, de um .csv ou do endereço CSV publicado."""
    import csv
    import io
    if origem.startswith("http"):
        from urllib.request import Request, urlopen
        with urlopen(Request(origem, headers={"User-Agent": "monitor-eca-digital"}), timeout=60) as r:
            texto = r.read().decode("utf-8-sig")
        return [tuple(l) for l in csv.reader(io.StringIO(texto))]
    if origem.lower().endswith(".csv"):
        return [tuple(l) for l in csv.reader(io.StringIO(Path(origem).read_text(encoding="utf-8-sig")))]
    import openpyxl
    ws = openpyxl.load_workbook(origem, read_only=True, data_only=True).active
    return list(ws.iter_rows(values_only=True))


def _ano(v) -> int | None:
    try:
        n = int(float(str(v).strip()))
    except (TypeError, ValueError):
        return None
    return n if n > 1900 else None


def ler(path) -> list[dict]:
    linhas = _linhas(str(path))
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
        ano = _ano(d.get("ano"))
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
    origem = argv[0]
    if origem.lower().endswith((".xlsx", ".xlsm")):
        for id_, texto, destino in links_divergentes(Path(origem)):
            print(f"Aviso: obra {id_}: o texto do link é {texto}, mas o hyperlink leva a {destino}")
    try:
        obras = ler(origem)
    except Exception as e:  # planilha fora do ar ou fora do modelo: o site fica como está
        print(f"Biblioteca não atualizada: não foi possível ler a planilha ({e}).")
        return 1
    if not obras:
        print("Biblioteca não atualizada: a planilha não trouxe nenhuma obra.")
        return 1
    anterior = json.loads(SAIDA.read_text(encoding="utf-8")) if SAIDA.exists() else {}
    if anterior.get("obras") == obras:
        print(f"Biblioteca sem mudanças ({len(obras)} obras).")
        return 0
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps({"atualizado_em": datetime.now(timezone.utc).date().isoformat(), "obras": obras},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(obras)} obras gravadas em {SAIDA.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
