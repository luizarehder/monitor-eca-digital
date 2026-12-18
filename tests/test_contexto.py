import json
import unittest
from types import SimpleNamespace

from monitor import classify


def item(id_, rel=4, data="2026-12-10", **kw):
    return {"id": id_, "titulo": f"Título {id_}", "veiculo": "ANPD", "publicado_em": data + "T12:00:00+00:00",
            "ia": {"relevancia": rel, "resumo": "r", "por_que_importa": "antigo"}, **kw}


class ContextoTest(unittest.TestCase):
    def test_guia_vai_nas_instrucoes(self):
        self.assertIn("Art. 9", classify.SYSTEM_PROMPT)
        self.assertIn("Contexto", classify.SYSTEM_PROMPT)

    def test_antecedentes_so_relevantes_e_sem_o_proprio(self):
        base = [item("a", rel=5, data="2026-10-28"), item("b", rel=2), item("c", rel=4, data="2026-12-01")]
        txt = classify.antecedentes(base, {"c"})
        self.assertIn("2026-10-28 | ANPD | Título a", txt)
        self.assertNotIn("Título b", txt)
        self.assertNotIn("Título c", txt)

    def test_refaz_so_itens_antigos_automaticos(self):
        itens = [item("a"), item("b", rel=2), item("c", manual=True), item("d")]
        itens[3]["ia"]["contexto_v"] = classify.CONTEXTO_VERSAO
        chamadas = []

        def create(**kw):
            chamadas.append(kw)
            ids = [json.loads(l)["id"] for l in kw["messages"][0]["content"].splitlines() if l.startswith("{")]
            texto = json.dumps({"itens": [{"id": i, "por_que_importa": "Novo contexto (art. 9)."} for i in ids]})
            return SimpleNamespace(stop_reason="end_turn", stop_details=None,
                                   content=[SimpleNamespace(type="text", text=texto)])

        fake = SimpleNamespace(create=create)
        client = SimpleNamespace(messages=fake, beta=SimpleNamespace(messages=fake))
        self.assertEqual(classify.refazer_contexto(client, itens, itens), 1)
        self.assertEqual(itens[0]["ia"]["por_que_importa"], "Novo contexto (art. 9).")
        self.assertEqual(itens[1]["ia"]["por_que_importa"], "antigo")
        self.assertEqual(itens[2]["ia"]["por_que_importa"], "antigo")
        self.assertEqual(classify.refazer_contexto(client, itens, itens), 0)


if __name__ == "__main__":
    unittest.main()


class MetaTest(unittest.TestCase):
    def test_tira_comentarios_sobre_o_material(self):
        self.assertEqual(classify.limpar_metacomentarios("A ANPD abriu consulta. O trecho está vazio."), "A ANPD abriu consulta.")
        self.assertEqual(classify.limpar_metacomentarios("Debate sobre redes. O material não traz data no título."),
                         "Debate sobre redes.")
        self.assertEqual(classify.limpar_metacomentarios("O trecho está vazio."), "O trecho está vazio.")
        self.assertEqual(classify.limpar_metacomentarios("Audiência adiada. Não há nova data marcada."),
                         "Audiência adiada. Não há nova data marcada.")
