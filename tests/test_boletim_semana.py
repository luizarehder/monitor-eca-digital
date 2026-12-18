import unittest
from datetime import datetime

from monitor import relatorio as r

INI, FIM = datetime.fromisoformat("2026-12-11T12:00:00+00:00"), datetime.fromisoformat("2026-12-18T12:00:00+00:00")


def item(id_, pub, col, manual=None):
    return {"id": id_, "publicado_em": pub, "coletado_em": col, "manual": manual, "grupo": "imprensa",
            "veiculo": "V", "ia": {"relevancia": 5, "jurisdicao": "brasil", "categoria": "legislacao", "norma": "lgpd"},
            "assinatura": True}


class SemanaTest(unittest.TestCase):
    def test_so_o_que_aconteceu_na_semana(self):
        items = [item("novo", "2026-12-15T10:00:00+00:00", "2026-12-15T12:00:00+00:00"),
                 item("historico", "2026-08-12T15:00:00+00:00", "2026-12-17T17:00:00+00:00", manual=True),
                 item("vespera", "2026-12-10T20:00:00+00:00", "2026-12-11T15:00:00+00:00")]
        ids = [i["id"] for i in r.selecionar(items, INI, FIM)["destaques"]]
        self.assertEqual(sorted(ids), ["novo", "vespera"])

    def test_etiquetas(self):
        i = item("x", "", "", manual=True)
        self.assertEqual([k for k, _ in r._etiquetas(i, "pt")], ["curadoria", "norma", "assinatura"])
        self.assertIn("🔒 Requer assinatura", r._etiquetas_md(i, "pt"))
        self.assertIn("Normas relacionadas · LGPD", r._etiquetas_html(i, "pt"))


if __name__ == "__main__":
    unittest.main()


class DatasTest(unittest.TestCase):
    def test_formatos(self):
        d = datetime.fromisoformat("2026-12-08T12:00:00-03:00")
        self.assertEqual(r.data_fmt(d, "pt"), "08/12/2026")
        self.assertEqual(r.data_fmt(d, "en"), "December 8, 2026")
        self.assertEqual(r.periodo_curto("2026-12-11T12:11:00+00:00", "2026-12-18T12:11:00+00:00", "pt"),
                         "11/12/2026 a 18/12/2026")
        self.assertEqual(r.periodo_curto("2026-12-11T12:11:00+00:00", "2026-12-18T12:11:00+00:00", "en"),
                         "December 11 – December 18, 2026")
