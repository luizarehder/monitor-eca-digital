import unittest
from datetime import datetime, timezone
from unittest import mock

import monitor.__main__ as m


def item(id_, grupo="imprensa", rel=3, pub="2026-12-16T18:00:00+00:00", manual=None):
    return {"id": id_, "url": f"https://x/{id_}", "titulo": id_, "veiculo": "V", "grupo": grupo,
            "publicado_em": pub, "manual": manual, "ia": {"resumo": "r", "relevancia": rel}}


class RepetidosTest(unittest.TestCase):
    def test_fica_um_por_fato(self):
        items = [item("a", pub="2026-12-16T19:00:00+00:00"), item("b", grupo="oficial"), item("c")]
        ocultos = []
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        with mock.patch("monitor.classify.agrupar_repetidos", return_value=[["a", "b"]]):
            n = m.remover_repetidos(object(), items, ocultos, now)
        self.assertEqual(n, 1)
        self.assertEqual([i["id"] for i in items], ["b", "c"])
        self.assertEqual(ocultos[0]["motivo"], "repetido do item b")

    def test_curadoria_nao_sai(self):
        items = [item("a", rel=5), item("b", manual=True, rel=2)]
        with mock.patch("monitor.classify.agrupar_repetidos", return_value=[["a", "b"]]):
            n = m.remover_repetidos(object(), items, [], datetime(2026, 12, 18, tzinfo=timezone.utc))
        self.assertEqual(n, 1)
        self.assertEqual([i["id"] for i in items], ["b"])


if __name__ == "__main__":
    unittest.main()
