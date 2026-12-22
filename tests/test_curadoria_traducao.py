"""Testes da tradução (DeepL simulado) e da curadoria por issues (GitHub simulado)."""

import json
import re
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from monitor import __main__ as main_mod
from monitor import curadoria, translate

AGORA = datetime(2026, 12, 18, 10, 17, tzinfo=timezone.utc)


# ───────────────────────── DeepL simulado ─────────────────────────

class FakeDeepL:
    """Devolve "[EN] texto" ou "[PT] texto"; confere o formato da requisição."""

    def __init__(self, status=200):
        self.calls, self.status = [], status

    def post(self, url, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "headers": headers})
        if self.status != 200:
            return SimpleNamespace(status_code=self.status, raise_for_status=lambda: None)
        prefixo = "[EN] " if json["target_lang"] == "EN-US" else "[PT] "
        out = {"translations": [{"text": prefixo + t} for t in json["text"]]}
        return SimpleNamespace(status_code=200, json=lambda: out, raise_for_status=lambda: None)


def item(id_, titulo, idioma="pt", resumo=None, data="2026-12-10T10:00:00+00:00"):
    it = {"id": id_, "titulo": titulo, "url": f"https://ex.com/{id_}", "veiculo": "Veículo", "fonte": "GN",
          "grupo": "nacional", "idioma": idioma, "trecho": "", "publicado_em": data}
    if resumo:
        it["ia"] = {"relevancia": 4, "categoria": "regulamentacao", "jurisdicao": "brasil", "temas": [],
                    "resumo": resumo, "por_que_importa": "", "entidades": []}
    return it


class TraducaoTest(unittest.TestCase):
    def test_traduz_protege_termos_e_nao_repete(self):
        fake = FakeDeepL()
        tr = translate.Tradutor("chave:fx", sessao=fake)
        itens = [
            item("a", "ANPD publica guia do ECA Digital & regras <novas>", resumo="Resumo em português."),
            item("b", "Ofcom fines platform under Online Safety Act", idioma="en"),
            item("c", "Ley de protección de menores avanza", idioma="es"),
        ]
        self.assertEqual(translate.traduzir_itens(itens, tr), 3)

        call = fake.calls[0]
        self.assertTrue(call["url"].startswith("https://api-free.deepl.com"))
        self.assertEqual(call["headers"]["Authorization"], "DeepL-Auth-Key chave:fx")
        self.assertEqual(call["json"]["tag_handling"], "xml")
        self.assertIn("<k>ECA Digital</k>", call["json"]["text"][0])
        self.assertIn("<k>ANPD</k>", call["json"]["text"][0])
        self.assertIn("&amp;", call["json"]["text"][0])  # texto escapado como XML

        a, b, c = itens
        self.assertEqual(a["en"]["titulo"], "[EN] ANPD publica guia do ECA Digital & regras <novas>")
        self.assertEqual(a["en"]["resumo"], "[EN] Resumo em português.")
        self.assertNotIn("pt", a)
        self.assertEqual(b["en"]["titulo"], b["titulo"])  # já está em inglês
        self.assertEqual(b["pt"]["titulo"], "[PT] Ofcom fines platform under Online Safety Act")
        self.assertTrue(c["en"]["titulo"].startswith("[EN]") and c["pt"]["titulo"].startswith("[PT]"))

        # Segunda passada: nada a traduzir
        n = len(fake.calls)
        self.assertEqual(translate.traduzir_itens(itens, tr), 0)
        self.assertEqual(len(fake.calls), n)

        # Resumo mudou (ex.: a IA classificou depois): só esse item volta para a fila
        a["ia"]["resumo"] = "Novo resumo."
        self.assertEqual(translate.pendentes(itens), [a])
        translate.traduzir_itens(itens, tr)
        self.assertEqual(a["en"]["resumo"], "[EN] Novo resumo.")

    def test_cota_esgotada_interrompe_sem_quebrar(self):
        with tempfile.TemporaryDirectory() as tmp:
            itens = [item("a", "Título")]
            fake = FakeDeepL(status=456)
            with mock.patch.dict("os.environ", {"DEEPL_API_KEY": "k:fx", "TRADUTOR": "deepl"}), \
                 mock.patch.object(translate.requests, "Session", return_value=fake):
                status = main_mod.traduzir(itens, Path(tmp))
            self.assertIn("cota", status)
            self.assertNotIn("en", itens[0])

    def test_sem_chave(self):
        with mock.patch.dict("os.environ", {"DEEPL_API_KEY": ""}):
            self.assertIn("indisponível", main_mod.traduzir([item("a", "x")], Path("/tmp")))

    def test_panorama_dos_boletins(self):
        tr = translate.Tradutor("k", sessao=FakeDeepL())
        boletins = [{"data": "2026-12-18", "panorama": "Semana movimentada.", "ids": []}]
        self.assertEqual(translate.traduzir_boletins(boletins, tr), 1)
        self.assertEqual(boletins[0]["panorama_en"], "[EN] Semana movimentada.")


# ───────────────────────── GitHub simulado ─────────────────────────

FORM_NOVO = """### Título

STF decide sobre verificação de idade em plataformas

### Link

https://portal.stf.jus.br/noticias/123

### Data de publicação

12/12/2026

### Fonte ou veículo

STF

### Tipo

Tribunais / decisão judicial

### Jurisdição

Brasil

### Temas

Verificação de idade, Lojas de aplicativos

### Idioma do título

Português

### Resumo

O STF julgou ação sobre o tema.

### Por que importa (opcional)

_No response_"""


class FakeGitHub(curadoria.GitHub):
    def __init__(self, issues):
        self.repo = "luiza/monitor"
        self._issues = issues
        self.comentarios, self.fechadas, self.rotulos, self.criadas = [], [], [], []

    def garantir_rotulos(self):
        pass

    def issues(self, estado):
        return [i for i in self._issues if i["state"] == estado]

    def comentar(self, numero, texto):
        self.comentarios.append((numero, texto))

    def fechar(self, numero):
        self.fechadas.append(numero)

    def rotular(self, numero, rotulos):
        self.rotulos.append((numero, rotulos))

    def criar_issue(self, titulo, corpo, rotulos):
        self.criadas.append((titulo, corpo, rotulos))
        return {"number": 99}

    def renomear(self, numero, titulo):
        self.renomeadas = getattr(self, "renomeadas", []) + [(numero, titulo)]


def issue(numero, titulo, corpo, rotulos=(), estado="open", assoc="OWNER", autor="luiza"):
    return {"number": numero, "title": titulo, "body": corpo, "state": estado, "author_association": assoc,
            "labels": [{"name": r} for r in rotulos], "user": {"login": autor}}


class CuradoriaTest(unittest.TestCase):
    def test_formulario(self):
        campos = curadoria.ler_formulario(FORM_NOVO)
        it, problemas = curadoria.item_manual(campos, AGORA)
        self.assertEqual(problemas, [])
        self.assertEqual(it["ia"]["categoria"], "jurisprudencia")
        self.assertEqual(it["ia"]["temas"], ["verificacao_idade", "lojas_aplicativos"])
        self.assertEqual(it["ia"]["por_que_importa"], "")
        self.assertEqual(it["publicado_em"][:10], "2026-12-12")
        self.assertTrue(it["manual"])
        self.assertEqual(it["grupo"], "curadoria")
        self.assertEqual(it["veiculo"], "STF")

    def test_formulario_invalido(self):
        campos = curadoria.ler_formulario(FORM_NOVO.replace("https://portal.stf.jus.br/noticias/123", "portal stf")
                                          .replace("12/12/2026", "dia 12"))
        it, problemas = curadoria.item_manual(campos, AGORA)
        self.assertIsNone(it)
        self.assertEqual(len(problemas), 2)

    def test_processar_adicionar_remover_e_revisao(self):
        itens = [item("a1b2", "Comenda de alfabetização infantil"), item("c3d4", "ANPD abre consulta"),
                 item("e5f6", "Notícia irrelevante")]
        itens[0]["url"] = "https://news.google.com/rss/articles/XYZ?oc=5"
        corpo_rev = curadoria.corpo_varredura(itens[1:], "2026-12-18", "luiza")
        corpo_rev = corpo_rev.replace("- [x] [Notícia irrelevante]", "- [ ] [Notícia irrelevante]")
        gh = FakeGitHub([
            issue(1, "[Novo item] STF", FORM_NOVO, ["novo-item"]),
            issue(2, "[Remover] lixo", "### Links ou ids dos itens\n\nhttps://news.google.com/rss/articles/XYZ?oc=5\n"
                                       "id:naoexiste\n\n### Motivo (opcional)\n\nfora do tema", ["remover"]),
            issue(3, "[Novo item] spam", FORM_NOVO.replace("STF decide", "Spam"), ["novo-item"], assoc="NONE",
                  autor="estranho"),
            issue(4, "Revisão", corpo_rev, ["varredura"], estado="closed", autor="github-actions[bot]"),
            issue(5, "Revisão antiga", corpo_rev, ["varredura", "aplicada"], estado="closed",
                  autor="github-actions[bot]"),
        ])
        ocultos = []
        self.assertTrue(curadoria.processar(gh, itens, ocultos, AGORA, issue_evento=1))

        titulos = {i["titulo"] for i in itens}
        self.assertIn("STF decide sobre verificação de idade em plataformas", titulos)
        self.assertNotIn("Spam decide sobre verificação de idade em plataformas", titulos)  # fora da equipe
        self.assertNotIn("Comenda de alfabetização infantil", titulos)  # removido pelo formulário
        self.assertNotIn("Notícia irrelevante", titulos)  # desmarcado na revisão
        self.assertIn("ANPD abre consulta", titulos)  # continuou marcado
        self.assertEqual({o["id"] for o in ocultos}, {"a1b2", "e5f6"})
        self.assertEqual(sorted(gh.fechadas), [1, 2])
        self.assertEqual(gh.rotulos, [(4, ["aplicada"])])
        self.assertTrue(any("naoexiste" in t for n, t in gh.comentarios if n == 2))

    def test_mesmo_link_substitui_item_automatico(self):
        itens = [item("auto1", "Título automático ruim")]
        itens[0]["url"] = "https://www.portal.stf.jus.br/noticias/123/"
        gh = FakeGitHub([issue(1, "[Novo item] x", FORM_NOVO, ["novo-item"])])
        curadoria.processar(gh, itens, [], AGORA)
        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]["id"], "auto1")
        self.assertTrue(itens[0]["manual"])

    def test_erro_so_comenta_na_issue_do_evento(self):
        ruim = FORM_NOVO.replace("https://portal.stf.jus.br/noticias/123", "sem link")
        gh = FakeGitHub([issue(1, "[Novo item] a", ruim), issue(2, "[Novo item] b", ruim)])
        self.assertFalse(curadoria.processar(gh, [], [], AGORA, issue_evento=2))
        self.assertEqual([n for n, _ in gh.comentarios], [2])
        self.assertEqual(gh.fechadas, [])

    def test_issue_semanal(self):
        itens = [item(f"{i:04x}", f"Item [{i}]") for i in range(3)]
        itens[0]["grupo"] = "oficial"
        gh = FakeGitHub([])
        with mock.patch.dict("os.environ", {"SITE_URL": "https://luiza.github.io/monitor"}):
            curadoria.abrir_issue_varredura(gh, itens, "2026-12-18")
        titulo, corpo, rotulos = gh.criadas[0]
        self.assertEqual(titulo, "Revisão da varredura de 18/12/2026 (3 itens)")
        self.assertEqual(rotulos, ["varredura"])
        self.assertTrue(corpo.startswith("@luiza,"))
        self.assertEqual(len(re.findall(r"^- \[x\] .*<!-- id:[0-9a-f]+ -->$", corpo, flags=re.M)), 3)
        self.assertLess(corpo.index("### Fontes oficiais"), corpo.index("### Imprensa nacional"))
        self.assertIn("(1)", corpo)  # colchetes do título não quebram o link
        self.assertIn("?lang=en", corpo)

    def test_varredura_ignora_ocultos(self):
        """Um item removido pela equipe não volta na varredura seguinte."""
        from tests.test_pipeline import CONFIG, fake_get
        from monitor import fetch
        with tempfile.TemporaryDirectory() as tmp:
            docs, cfg, oc = Path(tmp) / "docs", Path(tmp) / "s.yaml", Path(tmp) / "ocultos.json"
            cfg.write_text(json.dumps(CONFIG))
            patches = [
                mock.patch.object(main_mod, "DOCS", docs), mock.patch.object(main_mod, "DATA", docs / "data"),
                mock.patch.object(main_mod, "ITEMS_PATH", docs / "data" / "itens.json"),
                mock.patch.object(main_mod, "OCULTOS_PATH", oc),
                mock.patch.object(main_mod, "RELATORIOS_META", Path(tmp) / "relatorios.json"),
                mock.patch.object(fetch.requests, "get", side_effect=fake_get),
                mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "", "DEEPL_API_KEY": ""}),
            ]
            for p in patches:
                p.start()
            try:
                main_mod.main(["--config", str(cfg), "--sem-email"])
                itens = json.loads((docs / "data" / "itens.json").read_text())
                alvo = itens[0]
                itens.remove(alvo)
                (docs / "data" / "itens.json").write_text(json.dumps(itens))
                main_mod.save_ocultos([{"id": alvo["id"], "url": alvo["url"], "titulo": alvo["titulo"]}], oc)
                main_mod.main(["--config", str(cfg), "--sem-email"])
                depois = json.loads((docs / "data" / "itens.json").read_text())
                self.assertNotIn(alvo["id"], {i["id"] for i in depois})
                self.assertEqual(len(depois), len(itens))
                self.assertTrue((docs / "feed-en.xml").exists())
            finally:
                for p in patches:
                    p.stop()


if __name__ == "__main__":
    unittest.main()


class AgenteTest(unittest.TestCase):
    FICHA = {"titulo": "Nota Técnica nº 1/2026/CGF/SFI/ANPD: medida preventiva contra o Discord", "data": "2026-08-12",
             "fonte": "ANPD", "categoria": "fiscalizacao", "jurisdicao": "brasil",
             "temas": ["conteudo_nocivo_moderacao", "inexistente"], "idioma": "pt",
             "resumo": "A ANPD propôs suspender o Go Live no Brasil em 3 dias úteis.",
             "por_que_importa": "Primeira medida preventiva da ANPD com base no ECA Digital.",
             "avisos": "As medidas ainda são propostas."}

    def _client(self, chamadas):
        ficha = self.FICHA

        class Msgs:
            def create(self, **kw):
                chamadas.append(kw)
                return SimpleNamespace(stop_reason="end_turn", stop_details=None,
                                       content=[SimpleNamespace(type="text", text=json.dumps(ficha))])
        return SimpleNamespace(messages=Msgs())

    def _sessao(self, respostas):
        pedidos = []

        class Sessao:
            def get(self, url, headers=None, **kw):
                pedidos.append((url, headers or {}))
                status, corpo, tipo = respostas[url] if url in respostas else (404, b"", "text/html")
                return SimpleNamespace(status_code=status, content=corpo, text=corpo.decode("latin-1"),
                                       headers={"content-type": tipo})
        return Sessao(), pedidos

    def test_pdf_anexado_tem_prioridade_e_ficha_vira_item(self):
        from unittest import mock
        anexo = "https://github.com/user-attachments/files/123/nota.pdf"
        oficial = "https://www.gov.br/anpd/nota.pdf"
        corpo = (f"### Link\n\n{oficial}\n\n### PDF\n\n[nota.pdf]({anexo})\n\n"
                 "### Observações (opcional)\n\ncaso Discord")
        sessao, pedidos = self._sessao({anexo: (200, b"%PDF-1.7 conteudo", "application/pdf")})
        chamadas = []
        gh = FakeGitHub([issue(7, "[Link] ", corpo, ["novo-link"])])
        itens = []
        with mock.patch("monitor.agente.requests.Session", return_value=sessao):
            self.assertTrue(curadoria.processar(gh, itens, [], AGORA, issue_evento=7, client=self._client(chamadas)))
        self.assertEqual(pedidos[0][0], anexo)                       # leu o anexo, não o site oficial
        self.assertNotIn("Authorization", pedidos[0][1])
        enviado = chamadas[0]["messages"][0]["content"]
        self.assertEqual(enviado[0]["type"], "document")              # PDF enviado direto ao modelo
        self.assertIn("caso Discord", enviado[1]["text"])
        it = itens[0]
        self.assertEqual(it["url"], oficial)                          # o site mostra o link oficial
        self.assertEqual(it["anexo"], anexo)
        self.assertEqual(it["ia"]["categoria"], "fiscalizacao")
        self.assertEqual(it["ia"]["temas"], ["conteudo_nocivo_moderacao"])
        self.assertEqual(it["publicado_em"][:10], "2026-08-12")
        self.assertTrue(it["manual"] and it["issue"] == 7)
        self.assertEqual(gh.fechadas, [7])
        self.assertIn("Fiscalização e sanções", gh.comentarios[0][1])
        self.assertIn("Para conferir", gh.comentarios[0][1])
        self.assertTrue(gh.renomeadas[0][1].startswith("[Link] Nota Técnica"))

    def test_site_bloqueado_pede_pdf_e_correcao_substitui(self):
        from unittest import mock
        oficial = "https://www.gov.br/anpd/nota.pdf"
        corpo = f"### Link\n\n{oficial}\n\n### PDF\n\n_No response_\n\n### Observações (opcional)\n\n_No response_"
        sessao, _ = self._sessao({oficial: (403, b"", "text/html")})
        gh = FakeGitHub([issue(8, "[Link] ", corpo, ["novo-link"])])
        with mock.patch("monitor.agente.requests.Session", return_value=sessao):
            self.assertFalse(curadoria.processar(gh, [], [], AGORA, issue_evento=8, client=self._client([])))
        self.assertIn("arraste-o", gh.comentarios[0][1])
        self.assertEqual(gh.fechadas, [])

        # issue já fechada e editada: processada de novo e substitui o item da mesma issue
        sessao, _ = self._sessao({oficial: (200, b"%PDF-1.7 x", "application/pdf")})
        antigo = {"id": "velho", "url": "https://github.com/user-attachments/files/1/a.pdf", "titulo": "x",
                  "issue": 8, "manual": True}
        itens = [antigo]
        fechada = issue(8, "[Link] x", corpo, ["novo-link"], estado="closed")
        gh = FakeGitHub([fechada])
        with mock.patch("monitor.agente.requests.Session", return_value=sessao):
            curadoria.processar(gh, itens, [], AGORA, issue_evento=8, extras=[fechada], client=self._client([]))
        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]["url"], oficial)
        self.assertEqual(gh.fechadas, [])                             # já estava fechada


class RelatorioTest(unittest.TestCase):
    def test_selecao_por_impacto_e_curadoria(self):
        from monitor import relatorio
        ini, fim = datetime(2026, 12, 11, 10, tzinfo=timezone.utc), datetime(2026, 12, 18, 10, tzinfo=timezone.utc)
        dentro, fora = "2026-12-15T12:00:00+00:00", "2026-12-01T12:00:00+00:00"

        def it(id_, rel, cat="regulamentacao", jur="brasil", quando=dentro, manual=False):
            x = item(id_, f"Item {id_}")
            x["coletado_em"] = quando
            if manual:
                x["manual"] = True
            x["ia"] = {"relevancia": rel, "categoria": cat, "jurisdicao": jur, "temas": [], "resumo": "r",
                       "por_que_importa": "p", "entidades": []}
            return x

        itens = [it("a", 5, "jurisprudencia"), it("b", 4), it("c", 3), it("d", 2), it("e", 4, quando=fora),
                 it("f", 3, jur="reino_unido"), it("g", 1, "debate_publico", manual=True)]
        sel = relatorio.selecionar(itens, ini, fim)
        self.assertEqual([i["id"] for i in sel["destaques"]], ["a", "b", "g"])  # decisões primeiro
        self.assertEqual([i["id"] for i in sel["internacional"]], ["f"])
        self.assertEqual([i["id"] for i in sel["outros"]], ["c"])

    def test_periodo_e_pdf_com_caracteres_estranhos(self):
        from monitor import relatorio
        self.assertEqual(relatorio.periodo_texto("2026-12-11T10:17:00+00:00", "2026-12-18T10:17:00+00:00", "pt"),
                         "11 a 18 de dezembro de 2026")
        self.assertEqual(relatorio.periodo_texto("2026-11-27T10:17:00+00:00", "2026-12-04T10:17:00+00:00", "en"),
                         "November 27 – December 4, 2026")
        x = item("k", "𝐒𝐨𝐧𝐢𝐚 fala sobre crianças & <regras> 🚸", resumo="Resumo com “aspas” e €.")
        x["ia"]["categoria"] = "fiscalizacao"
        rel = {"data": "2026-12-18", "inicio": "2026-12-11T10:00:00+00:00", "fim": "2026-12-18T10:00:00+00:00",
               "panorama": "Parágrafo um.\nParágrafo dois.", "destaques": ["k"], "internacional": [], "outros": []}
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "r.pdf"
            relatorio.pdf(rel, {"k": x}, "pt", destino)
            primeiro = destino.read_bytes()
            self.assertTrue(primeiro.startswith(b"%PDF"))
            relatorio.pdf(rel, {"k": x}, "pt", destino)
            self.assertEqual(primeiro, destino.read_bytes())  # determinístico: não gera commits à toa


class RelatorioPrivadoTest(unittest.TestCase):
    def _rodar(self, tmp, extra, env):
        from tests.test_pipeline import CONFIG, fake_get
        from monitor import fetch
        docs, cfg = Path(tmp) / "docs", Path(tmp) / "s.yaml"
        cfg.write_text(json.dumps(CONFIG))
        with mock.patch.object(main_mod, "DOCS", docs), mock.patch.object(main_mod, "DATA", docs / "data"), \
             mock.patch.object(main_mod, "ITEMS_PATH", docs / "data" / "itens.json"), \
             mock.patch.object(main_mod, "OCULTOS_PATH", Path(tmp) / "oc.json"), \
             mock.patch.object(main_mod, "RELATORIOS_META", Path(tmp) / "rel.json"), \
             mock.patch.object(main_mod, "SAIDA", Path(tmp) / "saida" / "relatorios"), \
             mock.patch.object(fetch.requests, "get", side_effect=fake_get), \
             mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "", "DEEPL_API_KEY": "", **env}, clear=False):
            main_mod.main(["--config", str(cfg), *extra])
        return Path(tmp)

    def test_sem_email_configurado_nao_gera_e_alerta(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = self._rodar(tmp, ["--relatorio"], {"SMTP_HOST": "", "RELATORIO_PARA": "", "BOLETIM_PARA": ""})
            self.assertIn("e-mail não configurado", (base / "saida" / "ALERTA.txt").read_text())
            self.assertFalse((base / "rel.json").exists())
            self.assertTrue((base / "docs" / "data" / "itens.json").exists())  # a coleta foi salva

    def test_envia_com_anexos(self):
        enviados = []

        class FakeSMTP:
            def __init__(self, host, port, timeout=None): self.host = host
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def starttls(self): pass
            def login(self, u, p): self.user = u
            def send_message(self, msg): enviados.append(msg)

        with tempfile.TemporaryDirectory() as tmp, mock.patch("smtplib.SMTP", FakeSMTP):
            env = {"SMTP_HOST": "smtp.exemplo.com", "SMTP_USER": "monitor@exemplo.com", "SMTP_PASSWORD": "x",
                   "RELATORIO_PARA": "luiza@exemplo.com; parceiro@exemplo.org", "RELATORIO_PARA_EN": "reader@exemplo.com"}
            # sem IA, entram só itens da curadoria: cria um item manual na base antes de rodar
            docs = Path(tmp) / "docs" / "data"
            docs.mkdir(parents=True)
            m, _ = curadoria.item_manual(curadoria.ler_formulario(FORM_NOVO), datetime.now(timezone.utc))
            m["publicado_em"] = m["coletado_em"]  # publicado nesta semana, senão não entra no boletim
            (docs / "itens.json").write_text(json.dumps([m]))
            base = self._rodar(tmp, ["--relatorio"], env)
            self.assertFalse((base / "saida" / "ALERTA.txt").exists())
            registro = json.loads((base / "rel.json").read_text())
            self.assertEqual([(r["numero"], "pendente" in r) for r in registro], [(1, False)])
        # um e-mail por língua, cada um com o corpo e o PDF daquela língua
        self.assertEqual(len(enviados), 2)
        pt, en = enviados
        self.assertEqual(pt["Bcc"], "luiza@exemplo.com, parceiro@exemplo.org")
        self.assertEqual(en["Bcc"], "reader@exemplo.com")
        self.assertTrue(pt["Subject"].startswith("Boletim ECA Digital · nº 1"))
        self.assertTrue(en["Subject"].startswith("ECA Digital Bulletin · No. 1"))
        self.assertEqual([p.get_filename() for p in pt.iter_attachments()], [f"Boletim ECA Digital - {data_anexo(pt)}.pdf"])
        self.assertEqual([p.get_filename() for p in en.iter_attachments()], [f"ECA Digital Bulletin - {data_anexo(en)}.pdf"])
        self.assertIn('lang="en"', en.get_body(("html",)).get_content())


    def test_falha_no_envio_permite_nova_tentativa(self):
        """Só conta como edição o que saiu; a nova tentativa do dia manda apenas a língua que faltou."""
        enviados, falhar = [], {"luiza@exemplo.com", "reader@exemplo.com"}

        class FakeSMTP:
            def __init__(self, *a, **k): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def starttls(self): pass
            def login(self, u, p): pass
            def send_message(self, msg):
                if msg["Bcc"] in falhar:
                    raise OSError(f"recusado: {msg['Bcc']}")
                enviados.append(msg["Bcc"])

        with tempfile.TemporaryDirectory() as tmp, mock.patch("smtplib.SMTP", FakeSMTP):
            env = {"SMTP_HOST": "smtp.exemplo.com", "SMTP_USER": "monitor@exemplo.com", "SMTP_PASSWORD": "x",
                   "RELATORIO_PARA": "luiza@exemplo.com", "RELATORIO_PARA_EN": "reader@exemplo.com"}
            docs = Path(tmp) / "docs" / "data"
            docs.mkdir(parents=True)
            m, _ = curadoria.item_manual(curadoria.ler_formulario(FORM_NOVO), datetime.now(timezone.utc))
            m["publicado_em"] = m["coletado_em"]
            (docs / "itens.json").write_text(json.dumps([m]))
            meta, alerta = Path(tmp) / "rel.json", Path(tmp) / "saida" / "ALERTA.txt"

            self._rodar(tmp, ["--relatorio"], env)  # nada sai: a edição não é registrada
            self.assertFalse(meta.exists())
            self.assertNotIn("@", alerta.read_text())  # o alerta aparece em página pública

            falhar.remove("luiza@exemplo.com")
            self._rodar(tmp, ["--relatorio"], env)  # só o português sai
            self.assertEqual(json.loads(meta.read_text())[0]["pendente"], ["en"])

            falhar.clear()
            self._rodar(tmp, ["--relatorio"], env)  # agora só o inglês, sem repetir o português
            registro = json.loads(meta.read_text())
            self.assertEqual([(r["numero"], "pendente" in r) for r in registro], [(1, False)])
        self.assertEqual(enviados, ["luiza@exemplo.com", "reader@exemplo.com"])


def data_anexo(msg):
    """Data (AAAA-MM-DD) do nome do PDF anexado."""
    return next(msg.iter_attachments()).get_filename().rsplit(" - ", 1)[1][:-4]


class DestinatariosTest(unittest.TestCase):
    def test_arquivo_privado_soma_aos_secrets(self):
        from monitor import relatorio
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "destinatarios.txt"
            arq.write_text("# Lista do boletim\n[pt]\nAna Silva <ana@exemplo.com>\nbeto@exemplo.org  # parceiro\n\n"
                           "[en]\nreader@exemplo.com\n", encoding="utf-8")
            env = {"DESTINATARIOS_ARQUIVO": str(arq), "RELATORIO_PARA": "Ana@exemplo.com, luiza@exemplo.com",
                   "RELATORIO_PARA_EN": "", "BOLETIM_PARA": ""}
            with mock.patch.dict("os.environ", env):
                listas = relatorio.destinatarios()
        self.assertEqual(listas["pt"], ["ana@exemplo.com", "luiza@exemplo.com", "beto@exemplo.org"])
        self.assertEqual(listas["en"], ["reader@exemplo.com"])


class RepetidosTest(unittest.TestCase):
    def test_junta_mesmo_fato_e_prefere_fonte_oficial(self):
        from monitor import relatorio
        a = item("a", "ANPD dá prazo até março de 2027"); a["veiculo"] = "Espaço do Povo"
        b = item("b", "ANPD publica guia de aferição de idade"); b["veiculo"] = "Governo Federal"; b["grupo"] = "oficial"
        c = item("c", "Plataformas terão até março de 2027"); c["veiculo"] = "THMais"
        d = item("d", "Outro fato")
        for x in (a, b, c, d):
            x["ia"] = {"relevancia": 5, "categoria": "regulamentacao", "jurisdicao": "brasil"}
        sel = {"destaques": [a, b, c, d], "internacional": [], "outros": []}
        novo, tambem = relatorio.juntar_repetidos(sel, [["a", "b", "c"]])
        self.assertEqual([i["id"] for i in novo["destaques"]], ["b", "d"])
        self.assertEqual(tambem, {"b": ["Espaço do Povo", "THMais"]})
        md = relatorio.markdown({"data": "2026-12-18", "inicio": "2026-12-11T10:00:00+00:00",
                                 "fim": "2026-12-18T10:00:00+00:00", "destaques": ["b", "d"], "tambem": tambem},
                                {"b": b, "d": d}, "pt")
        self.assertIn("também noticiado por Espaço do Povo, THMais", md)
        self.assertIn("Lei nº", relatorio._limpo("Lei nº 15.211, 1º semestre"))


class LeituraTest(unittest.TestCase):
    PARAGRAFO = ("A Agência Nacional de Proteção de Dados publicou nesta terça-feira um guia com orientações "
                 "sobre mecanismos de aferição de idade para plataformas digitais, com prazo de adaptação. ")

    def _pagina(self, corpo):
        html = f"<html><head><title>t</title></head><body><article><h1>Título</h1>{corpo}</article></body></html>"
        return SimpleNamespace(status_code=200, text=html)

    def test_decodifica_le_e_detecta_assinatura(self):
        from monitor import leitura
        itens = [item("a", "Guia da ANPD"), item("b", "Matéria da Folha"), item("c", "Aviso de assinante"),
                 item("d", "Sem decodificar")]
        for x in itens:
            x["url"] = f"https://news.google.com/rss/articles/{x['id']}"
        reais = {"https://news.google.com/rss/articles/a": "https://www.gov.br/anpd/noticia",
                 "https://news.google.com/rss/articles/b": "https://www1.folha.uol.com.br/cotidiano/x.shtml",
                 "https://news.google.com/rss/articles/c": "https://jornal.exemplo.com/materia"}
        longo = "".join(f"<p>Parágrafo {n}: {self.PARAGRAFO}Detalhe específico número {n * 7}.</p>" for n in range(8))
        paginas = {
            "https://www.gov.br/anpd/noticia": self._pagina(longo),
            "https://www1.folha.uol.com.br/cotidiano/x.shtml": self._pagina(longo),
            "https://jornal.exemplo.com/materia": self._pagina(
                "<p>Primeiro parágrafo curto da matéria.</p><p>Conteúdo exclusivo para assinantes. "
                "Já é assinante? Faça login.</p>"),
        }
        sessao = SimpleNamespace(get=lambda url, **kw: paginas[url])
        with mock.patch.object(leitura, "decodificar", return_value=reais), \
             mock.patch.object(leitura, "PAUSA", 0):
            contagem = leitura.ler_itens(itens, sessao)
        a, b, c, d = itens
        self.assertEqual(a["url"], "https://www.gov.br/anpd/noticia")
        self.assertEqual(a["url_google"], "https://news.google.com/rss/articles/a")
        self.assertEqual(a["leitura"]["status"], "ok")
        self.assertIn("aferição de idade", a["_texto"])
        self.assertNotIn("assinatura", a)
        self.assertTrue(b["assinatura"])  # domínio com paywall
        self.assertTrue(c["assinatura"])  # aviso de assinante na página
        self.assertEqual(d["leitura"]["status"], "falha")
        self.assertTrue(d["url"].startswith("https://news.google.com"))
        self.assertEqual(contagem, {"ok": 1, "assinatura": 2, "sem_texto": 0, "falha": 1})

    def test_pipeline_rele_com_texto_completo(self):
        """Itens de impacto 3+ são lidos e reclassificados com o texto completo; o texto não é salvo."""
        from tests.test_pipeline import CONFIG, FakeMessages, fake_get
        from monitor import classify, fetch, leitura

        def falso_ler(itens, sessao=None):
            for i in itens:
                i["_texto"] = "TEXTO COMPLETO DA NOTÍCIA " * 20
                i["leitura"] = {"status": "ok", "em": "agora"}
            return {"ok": len(itens), "assinatura": 0, "sem_texto": 0, "falha": 0}

        with tempfile.TemporaryDirectory() as tmp:
            docs, cfg = Path(tmp) / "docs", Path(tmp) / "s.yaml"
            cfg.write_text(json.dumps(CONFIG))
            fake = FakeMessages()
            client = SimpleNamespace(messages=fake, beta=SimpleNamespace(messages=fake))
            with mock.patch.object(main_mod, "DOCS", docs), mock.patch.object(main_mod, "DATA", docs / "data"), \
                 mock.patch.object(main_mod, "ITEMS_PATH", docs / "data" / "itens.json"), \
                 mock.patch.object(main_mod, "OCULTOS_PATH", Path(tmp) / "oc.json"), \
                 mock.patch.object(fetch.requests, "get", side_effect=fake_get), \
                 mock.patch.object(classify, "make_client", return_value=client), \
                 mock.patch.object(leitura, "ler_itens", side_effect=falso_ler), \
                 mock.patch.dict("os.environ", {"DEEPL_API_KEY": ""}):
                main_mod.main(["--config", str(cfg), "--sem-email"])
            salvos = json.loads((docs / "data" / "itens.json").read_text())
            self.assertTrue(all(i["leitura"]["status"] == "ok" for i in salvos))
            self.assertFalse(any("_texto" in i for i in salvos))
            textos = [c["messages"][0]["content"] for c in fake.calls if "texto_da_noticia" in c["messages"][0]["content"]]
            self.assertTrue(textos and "TEXTO COMPLETO" in textos[0])
            self.assertNotIn("TEXTO COMPLETO", (docs / "data" / "itens.json").read_text())
            status = json.loads((docs / "data" / "status.json").read_text())
            self.assertIn("lidas", status["leitura"])


class VeiculosTest(unittest.TestCase):
    def test_filtro_por_dominio_nome_e_orgao_oficial(self):
        import yaml
        from monitor.fetch import veiculo_aprovado
        regras = yaml.safe_load((main_mod.ROOT / "config" / "sources.yaml").read_text(encoding="utf-8"))["veiculos"]
        def it(veiculo, url="https://news.google.com/rss/articles/x", dominio=""):
            return {"veiculo": veiculo, "url": url, "dominio": dominio}
        self.assertTrue(veiculo_aprovado(it("g1", dominio="g1.globo.com"), regras))
        self.assertTrue(veiculo_aprovado(it("Folha de S.Paulo"), regras))                 # pelo nome
        self.assertTrue(veiculo_aprovado(it("Qualquer", "https://www.iapp.org/news/a"), regras))  # pelo link real
        self.assertTrue(veiculo_aprovado(it("Senado Federal"), regras))                   # órgão oficial
        self.assertTrue(veiculo_aprovado(it("Ministério Público do Estado de São Paulo"), regras))
        self.assertTrue(veiculo_aprovado(it("x", dominio="tjsp.jus.br"), regras))
        self.assertTrue(veiculo_aprovado(it("x", dominio="esafety.gov.au"), regras))
        self.assertFalse(veiculo_aprovado(it("Clarim Araxá"), regras))
        self.assertFalse(veiculo_aprovado(it("Crypto Briefing", dominio="cryptobriefing.com"), regras))
        self.assertFalse(veiculo_aprovado(it("Folha BV", dominio="folhabv.com.br"), regras))   # não confunde com a Folha
        self.assertTrue(veiculo_aprovado({"veiculo": "Blog", "manual": True, "url": "https://blog.x"}, regras))
        from monitor.fetch import eh_oficial
        self.assertTrue(eh_oficial(it("x", "https://noticias.stf.jus.br/postsnoticias/a"), regras))
        self.assertTrue(eh_oficial(it("Superior Tribunal de Justiça"), regras))
        self.assertTrue(eh_oficial(it("x", dominio="www.gov.br"), regras))                # ANPD em gov.br
        self.assertFalse(eh_oficial(it("Migalhas", dominio="migalhas.com.br"), regras))
        self.assertFalse(eh_oficial(it("Folha de S.Paulo"), regras))


class TribunaisTest(unittest.TestCase):
    def test_feed_de_tribunal_exige_crianca_e_digital(self):
        import yaml
        from unittest import mock
        from datetime import datetime, timezone
        from monitor import fetch
        config = yaml.safe_load((main_mod.ROOT / "config" / "sources.yaml").read_text(encoding="utf-8"))
        stj = dict(next(f for f in config["fontes"] if f["nome"].startswith("STJ · Notícias (feed")), ativo=True)
        agora = datetime.now(timezone.utc).isoformat()
        def item(titulo):
            return {"id": titulo, "titulo": titulo, "trecho": "", "url": "https://www.stj.jus.br/x/" + str(len(titulo)),
                    "veiculo": "STJ", "dominio": "stj.jus.br", "publicado_em": agora}
        feed = [item("STJ decide sobre pensão alimentícia de crianças"),               # só crianças
                item("STJ julga responsabilidade de provedores de internet"),          # só digital
                item("STJ condena plataforma por expor dados de crianças em redes sociais"),
                item("Corte aplica o ECA Digital a jogo online")]
        cfg = {"config": config["config"], "veiculos": config["veiculos"], "fontes": [stj]}
        with mock.patch.object(fetch, "fetch_rss", return_value=feed):
            itens, rel = fetch.collect(cfg)
        self.assertEqual([i["titulo"] for i in itens], [feed[2]["titulo"], feed[3]["titulo"]])
        self.assertEqual(rel[0]["coletados"], 4)


class TradutorClaudeTest(unittest.TestCase):
    def test_sem_deepl_usa_claude(self):
        from monitor import translate
        respostas = []

        class Msg:
            def create(self, **kw):
                textos = json.loads(kw["messages"][0]["content"])["textos"]
                respostas.append(kw)
                out = {"traducoes": [f"[EN-claude] {t}" for t in textos]}
                return SimpleNamespace(stop_reason="end_turn", stop_details=None,
                                       content=[SimpleNamespace(type="text", text=json.dumps(out))])

        client = SimpleNamespace(messages=Msg())
        with mock.patch.dict("os.environ", {"DEEPL_API_KEY": "", "ANTHROPIC_API_KEY": "k"}), \
             mock.patch("monitor.classify.make_client", return_value=client):
            tr = translate.criar_tradutor()
            self.assertIsInstance(tr, translate.TradutorClaude)
            itens = [item("a", "ANPD publica guia", resumo="Resumo.")]
            translate.traduzir_itens(itens, tr)
        self.assertEqual(itens[0]["en"]["titulo"], "[EN-claude] ANPD publica guia")
        self.assertIn("ECA Digital", respostas[0]["system"])

    def test_deepl_esgotado_troca_para_claude(self):
        from monitor import translate
        deepl = SimpleNamespace(uso=lambda: (1_000_000, 1_000_000))
        with mock.patch.object(translate, "Tradutor", return_value=deepl), \
             mock.patch.object(translate, "TradutorClaude", return_value="claude"), \
             mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "k", "TRADUTOR": "deepl"}):
            self.assertEqual(translate.criar_tradutor(), "claude")

    def test_padrao_e_claude(self):
        from monitor import translate
        with mock.patch.object(translate, "TradutorClaude", return_value="claude"), \
             mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "k", "DEEPL_API_KEY": "x:fx", "TRADUTOR": ""}):
            self.assertEqual(translate.criar_tradutor(), "claude")
