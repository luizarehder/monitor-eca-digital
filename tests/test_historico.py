import unittest
from datetime import datetime, timezone

from monitor import relatorio
from monitor.historico import itens_historicos, mesclar
from monitor.translate import pendentes


class HistoricoTest(unittest.TestCase):
    def test_itens_validos_e_ja_traduzidos(self):
        hs = itens_historicos()
        self.assertGreater(len(hs), 10)
        self.assertEqual(len({h["id"] for h in hs}), len(hs))
        for h in hs:
            self.assertTrue(h["manual"] and h["historico"])
            self.assertEqual(h["publicado_em"], h["coletado_em"])
            self.assertTrue(h["en"]["titulo"] and h["en"]["resumo"])
        self.assertEqual(pendentes(hs), [])  # a rotina não gasta tradução com eles

    def test_mesclar_idempotente(self):
        base = [{"id": "x", "titulo": "t"}]
        hs = itens_historicos()
        uma = mesclar(base, hs)
        self.assertEqual(len(mesclar(uma, hs)), len(uma))
        self.assertEqual(len(mesclar(uma, hs[:-1])), len(uma) - 1)

    def test_fora_do_relatorio(self):
        h = dict(itens_historicos()[-1])
        h["coletado_em"] = datetime.now(timezone.utc).isoformat()
        sel = relatorio.selecionar([h], datetime(2000, 1, 1, tzinfo=timezone.utc), datetime(2100, 1, 1, tzinfo=timezone.utc))
        self.assertFalse(any(sel.values()))


if __name__ == "__main__":
    unittest.main()
