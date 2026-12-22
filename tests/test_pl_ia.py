import unittest
from pathlib import Path

import yaml

from monitor import classify
from monitor.fetch import _matches_keywords

CONFIG = yaml.safe_load((Path(__file__).resolve().parent.parent / "config" / "sources.yaml").read_text(encoding="utf-8"))
FONTE = next(f for f in CONFIG["fontes"] if f["nome"] == "Normas relacionadas · PL da IA, tramitação")


def passa(titulo):
    return all(_matches_keywords(titulo, grupo) for grupo in FONTE["exigir_todos"])


class TramitacaoPLIATest(unittest.TestCase):
    def test_pega_passos_sem_citar_criancas(self):
        for t in ["Câmara adia votação do marco legal da IA para 2027 por falta de acordo",
                  "IA: Câmara adia votação do marco legal da inteligência artificial",
                  "Regulamentação da Inteligência Artificial fica para fevereiro",
                  "Aguinaldo Ribeiro apresenta parecer ao Marco Legal da IA; veja íntegra",
                  "Câmara aprova PL 2.338/2023, que volta ao Senado", "Lula sanciona marco da IA com vetos"]:
            self.assertTrue(passa(t), t)

    def test_ignora_o_que_nao_e_passo_ou_nao_e_o_projeto(self):
        for t in ["Marco legal da IA: o que muda para as empresas", "Câmara aprova projeto sobre saneamento"]:
            self.assertFalse(passa(t), t)

    def test_instrucoes_e_contexto(self):
        self.assertIn("ÚNICA EXCEÇÃO", classify.SYSTEM_PROMPT)
        self.assertIn("SEMPRE deixe clara a relação", classify.SYSTEM_PROMPT)
        ia = lambda **k: {"ia": {"relevancia": 4, "contexto_v": 2, **k}}
        self.assertTrue(classify.contexto_pendente(ia(norma="lgpd")))
        self.assertFalse(classify.contexto_pendente(ia(norma="eca_digital")))
        self.assertFalse(classify.contexto_pendente(ia()))
        self.assertTrue(classify.contexto_pendente({"ia": {"relevancia": 4}}))
        self.assertFalse(classify.contexto_pendente({**ia(norma="pl_ia"), "manual": True}))


if __name__ == "__main__":
    unittest.main()
