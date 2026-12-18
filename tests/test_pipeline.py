"""Teste de ponta a ponta com rede e API simuladas: python -m unittest -v"""

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import monitor.__main__ as main_mod
import monitor.fetch
monitor.fetch.PAUSA_ENTRE_REQUISICOES = 0
from monitor import classify, fetch

NOW = datetime.now(timezone.utc)


def rss(entries):
    items = "".join(
        f"""<item><title>{t} - {pub}</title><link>{link}</link>
        <pubDate>{format_datetime(date)}</pubDate>
        <description>&lt;a href="{link}"&gt;{t}&lt;/a&gt; {pub}</description>
        <source url="https://x">{pub}</source></item>"""
        for t, pub, link, date in entries
    )
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>Feed</title>{items}</channel></rss>'.encode()


GN = rss([
    ("ANPD abre consulta pública sobre regulamentação do ECA Digital", "Folha", "https://a/1", NOW - timedelta(hours=3)),
    ("ANPD abre consulta pública sobre regulamentação do ECA Digital", "Estadão", "https://b/1", NOW - timedelta(hours=2)),
    ("Notícia antiga sobre crianças", "G1", "https://a/old", NOW - timedelta(days=40)),
    ("Ofcom fines platform under Online Safety Act", "BBC", "https://c/1", NOW - timedelta(hours=5)),
])
GOVBR = rss([
    ("ANPD publica guia de verificação de idade", "gov.br", "https://gov/1", NOW - timedelta(hours=1)),
    ("ANPD participa de evento sobre inteligência artificial", "gov.br", "https://gov/2", NOW - timedelta(hours=1)),
])
CAMARA = {"dados": [{"id": 999, "siglaTipo": "PL", "numero": 123, "ano": 2026,
                     "ementa": "Altera a Lei nº 15.211, de 2025, para dispor sobre jogos eletrônicos."}]}


def fake_get(url, **kwargs):
    resp = mock.Mock()
    resp.raise_for_status = lambda: None
    if "news.google.com" in url:
        resp.content = GN
    elif "gov.br" in url:
        resp.content = GOVBR
    elif "camara" in url:
        resp.json = lambda: CAMARA
    else:
        raise ConnectionError("fonte fora do ar")
    return resp


class FakeMessages:
    def __init__(self):
        self.calls = []

    def create(self, **kw):
        self.calls.append(kw)
        if "format" in kw["output_config"]:
            ids = [json.loads(line)["id"] for line in kw["messages"][0]["content"].splitlines()
                   if line.startswith("{")]
            out = {"itens": [{
                "id": i, "relevancia": 4, "categoria": "regulamentacao", "jurisdicao": "brasil",
                "temas": ["verificacao_idade"], "resumo": "Resumo de teste.", "por_que_importa": "Teste.",
                "entidades": ["ANPD"], "norma": "lgpd",
            } for i in ids]}
            text = json.dumps(out)
        else:
            text = "Panorama de teste."
        return SimpleNamespace(stop_reason="end_turn", stop_details=None,
                               content=[SimpleNamespace(type="text", text=text)])


CONFIG = {
    "config": {"max_idade_dias": 10, "palavras_chave": ["verificação de idade", "crianças"]},
    "fontes": [
        {"nome": "GN", "tipo": "google_news", "grupo": "nacional", "idioma": "pt", "consulta": "x"},
        {"nome": "ANPD RSS", "tipo": "rss", "grupo": "oficial", "idioma": "pt", "filtrar": True, "url": "https://gov.br/rss"},
        {"nome": "Câmara", "tipo": "camara", "grupo": "oficial", "termos": ["a", "b"]},
        {"nome": "Quebrada", "tipo": "rss", "url": "https://offline/rss"},
        {"nome": "Desligada", "tipo": "rss", "url": "https://offline/rss", "ativo": False},
    ],
}


class PipelineTest(unittest.TestCase):
    def run_pipeline(self, docs: Path, client, extra=("--relatorio",)):
        cfg = docs.parent / "sources.yaml"
        cfg.write_text(json.dumps(CONFIG))  # JSON é YAML válido
        with mock.patch.object(main_mod, "DOCS", docs), \
             mock.patch.object(main_mod, "DATA", docs / "data"), \
             mock.patch.object(main_mod, "ITEMS_PATH", docs / "data" / "itens.json"), \
             mock.patch.object(main_mod, "OCULTOS_PATH", docs.parent / "config" / "ocultos.json"), \
             mock.patch.object(main_mod, "RELATORIOS_META", docs.parent / "config" / "relatorios.json"), \
             mock.patch.object(main_mod, "SAIDA", docs.parent / "saida" / "relatorios"), \
             mock.patch.object(fetch.requests, "get", side_effect=fake_get), \
             mock.patch.object(classify, "make_client", return_value=client), \
             mock.patch.dict("os.environ", {"SITE_URL": "https://exemplo.github.io/monitor"}):
            main_mod.main(["--config", str(cfg), "--sem-email", "--sem-leitura", *extra])
        return json.loads((docs / "data" / "itens.json").read_text())

    def test_full_run_and_rerun(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            fake = FakeMessages()
            client = SimpleNamespace(messages=fake, beta=SimpleNamespace(messages=fake))
            items = self.run_pipeline(docs, client)

            titles = [i["titulo"] for i in items]
            # duplicata (mesma manchete em 2 veículos) removida; item antigo descartado;
            # RSS gov.br filtrado por palavra-chave; proposição da Câmara incluída 1x (2 termos)
            self.assertEqual(titles.count("ANPD abre consulta pública sobre regulamentação do ECA Digital"), 1)
            self.assertNotIn("Notícia antiga sobre crianças", titles)
            self.assertIn("ANPD publica guia de verificação de idade", titles)
            self.assertNotIn("ANPD participa de evento sobre inteligência artificial", titles)
            self.assertEqual(sum(t.startswith("PL 123/2026") for t in titles), 1)
            self.assertEqual(len(items), 4)
            self.assertTrue(all(i["ia"]["relevancia"] == 4 for i in items))

            calls = fake.calls
            self.assertEqual(calls[0]["model"], "claude-haiku-5-5")
            self.assertIn("norma", calls[0]["output_config"]["format"]["schema"]["properties"]["itens"]["items"]["required"])
            self.assertNotIn("fallbacks", calls[0])  # Haiku não aceita fallback do servidor

            status = json.loads((docs / "data" / "status.json").read_text())
            self.assertEqual({s["fonte"]: s["status"] for s in status["fontes"]},
                             {"GN": "ok", "ANPD RSS": "ok", "Câmara": "ok", "Quebrada": "erro"})

            # Relatório: gerado fora de docs/ (privado); no repositório ficam só as datas
            meta = json.loads((docs.parent / "config" / "relatorios.json").read_text())
            self.assertEqual(set(meta[0]), {"data", "inicio", "fim", "itens", "numero"})
            self.assertEqual(calls[-1]["model"], "claude-sonnet-5-5")  # panorama usa o modelo do relatório
            base = docs.parent / "saida" / "relatorios" / meta[0]["data"]
            md = Path(f"{base}-pt.md").read_text()
            self.assertIn("Panorama de teste.", md)
            self.assertIn("_ANPD e regulamentação_", md)
            self.assertIn("# Boletim ECA Digital", md)
            self.assertIn("Contexto:", md)
            self.assertIn("_ANPD and regulation_", Path(f"{base}-en.md").read_text())
            for lang in ("pt", "en"):
                self.assertTrue(Path(f"{base}-{lang}.pdf").read_bytes().startswith(b"%PDF"))
                self.assertIn("border-left", Path(f"{base}-{lang}.html").read_text())
            publicos = [f for f in docs.rglob("*") if f.is_file()] + [docs.parent / "config" / "relatorios.json"]
            for f in publicos:
                self.assertNotIn("Panorama de teste", f.read_text(errors="ignore"), f)

            csv_text = (docs / "data" / "eca_digital.csv").read_text(encoding="utf-8-sig")
            self.assertIn("verificacao_idade", csv_text)
            self.assertIn(",lgpd,", csv_text)  # norma relacionada vai para a planilha
            self.assertIn("<item>", (docs / "feed.xml").read_text())

            # Segunda execução: nada novo, nenhuma chamada extra à IA
            n_calls = len(calls)
            items2 = self.run_pipeline(docs, client, extra=())
            self.assertEqual(len(items2), 4)
            self.assertEqual(len(calls), n_calls)

    def test_without_api_key_still_collects(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            cfg = Path(tmp) / "sources.yaml"
            cfg.write_text(json.dumps(CONFIG))
            with mock.patch.object(main_mod, "DOCS", docs), \
                 mock.patch.object(main_mod, "DATA", docs / "data"), \
                 mock.patch.object(main_mod, "ITEMS_PATH", docs / "data" / "itens.json"), \
                 mock.patch.object(fetch.requests, "get", side_effect=fake_get), \
                 mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "", "ANTHROPIC_AUTH_TOKEN": ""}):
                main_mod.main(["--config", str(cfg), "--sem-email"])
            items = json.loads((docs / "data" / "itens.json").read_text())
            self.assertEqual(len(items), 4)
            self.assertTrue(all("ia" not in i for i in items))
            status = json.loads((docs / "data" / "status.json").read_text())
            self.assertIn("indisponível", status["ia"])



class ConfigTest(unittest.TestCase):
    def test_real_sources_file_is_valid(self):
        import yaml
        cfg = yaml.safe_load((main_mod.ROOT / "config" / "sources.yaml").read_text(encoding="utf-8"))
        tipos = {"google_news", "rss", "camara", "pagina_documentos"}
        self.assertGreater(len(cfg["fontes"]), 10)
        for f in cfg["fontes"]:
            self.assertIn(f["tipo"], tipos, f)
            self.assertTrue(f.get("consulta") or f.get("url") or f.get("termos"), f)


if __name__ == "__main__":
    unittest.main()
