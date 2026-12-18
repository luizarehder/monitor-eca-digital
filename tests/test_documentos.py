import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import monitor.__main__ as m
from monitor import fetch

PAGINA = """<html><body><h2>Ano - 2026</h2>
<p><a href="/anpd/docs/nota-1-2026.pdf/@@display-file/file"><strong>Nota Técnica nº 1/2026</strong></a></p>
<p><a href="/anpd/docs/nota-1-2026-en.pdf">Nota Técnica nº 1/2026 - Versão em língua inglesa</a></p>
<h2>Ano - 2023</h2><p><a href="https://www.gov.br/anpd/docs/nt-3-2023.pdf">Nota Técnica nº 3/2023</a></p>
<p><a href="https://www.gov.br/anpd/noticia">uma notícia</a> <a href="https://outro.site/x.pdf">outro site</a></p>
</body></html>"""
FONTE = {"nome": "ANPD docs", "tipo": "pagina_documentos", "url": "https://www.gov.br/anpd/docs/pagina",
         "veiculo": "ANPD", "prefixo": "/anpd/", "ignorar": ["língua inglesa"], "primeira_vez": "2026"}


class DocumentosTest(unittest.TestCase):
    def setUp(self):
        fetch.PAUSA_ENTRE_REQUISICOES = 0

    def test_le_so_pdfs_da_pagina(self):
        with mock.patch.object(fetch.requests, "get", return_value=SimpleNamespace(
                status_code=200, text=PAGINA, raise_for_status=lambda: None)):
            itens = fetch.fetch_pagina_documentos(FONTE)
        self.assertEqual([i["titulo"] for i in itens], ["Nota Técnica nº 1/2026", "Nota Técnica nº 3/2023"])
        self.assertEqual(itens[0]["trecho"], "Ano - 2026")
        self.assertTrue(itens[0]["url"].startswith("https://www.gov.br/anpd/docs/nota-1-2026.pdf"))

    def test_primeira_vez_registra_e_depois_so_novos(self):
        def doc(url, titulo, secao):
            return {"url": url, "titulo": titulo, "trecho": secao, "fonte": "ANPD docs", "documento": True,
                    "primeira_vez": "2026"}
        with tempfile.TemporaryDirectory() as tmp:
            vistos = Path(tmp) / "v.json"
            lote = [doc("a", "NT 1/2026", "Ano - 2026"), doc("b", "NT 3/2023", "Ano - 2023"), {"url": "n", "titulo": "notícia"}]
            saida = m.filtrar_documentos_vistos(lote, vistos)
            self.assertEqual([i["url"] for i in saida], ["a", "n"])
            lote2 = [doc("a", "NT 1/2026", "Ano - 2026"), doc("c", "NT 9/2022", "Ano - 2022")]
            self.assertEqual([i["url"] for i in m.filtrar_documentos_vistos(lote2, vistos)], ["c"])


if __name__ == "__main__":
    unittest.main()


class TituloTest(unittest.TestCase):
    def test_sem_repetir_o_numero(self):
        self.assertEqual(m.juntar_titulo("Despacho Decisório no 3/2026/SFI", "Despacho Decisório nº 3/2026/SFI: Discord"),
                         "Despacho Decisório nº 3/2026/SFI: Discord")
        self.assertEqual(m.juntar_titulo("Nota Técnica nº 9/2026", "Uso de biometria"), "Nota Técnica nº 9/2026: Uso de biometria")
        self.assertEqual(m.juntar_titulo("Radar nº 5", ""), "Radar nº 5")


class DataSiteTest(unittest.TestCase):
    def test_le_publicado_ou_criado(self):
        from monitor import agente
        html = '<span>Criado em 20/01/2026 16:30</span><span>Publicado em 21/01/2026 10:00</span>'
        resp = SimpleNamespace(status_code=200, text=html, headers={"content-type": "text/html"})
        sessao = SimpleNamespace(get=lambda *a, **k: resp)
        self.assertEqual(agente.data_no_site("https://x/doc.pdf/@@display-file/file", sessao), "21/01/2026")
        resp.text = '<span>Criado em 20/01/2026 16:30</span>'
        self.assertEqual(agente.data_no_site("https://x/doc.pdf", sessao), "20/01/2026")
