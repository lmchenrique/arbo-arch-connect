"""Fictional products and care copy. No HTTP calls."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from importlib.util import find_spec
from datetime import datetime, UTC

from arbo_arch import Catalog
from arbo_arch.languages import LEX, BASE
from test_sdk import FEED
from test_quote import item


def guides():
    return {lang: dict(
        url=BASE + "/internacional/" + ("cuidados/" if lang == "pt-BR" else lang.lower() + "/wood-care/"),
        limpeza="wipe " + lang, evitar="avoid " + lang, ajuda="check " + lang,
        acabamentos={"Óleo natural": dict(secao="oil", orientacao="oil " + lang),
                     "Verniz acetinado": dict(secao="varnish", orientacao="varnish " + lang)}
    ) for lang in LEX}


class CareTest(unittest.TestCase):
    def setUp(self):
        self.feed = dict(FEED, gerado_em=datetime.now(UTC).isoformat(), cuidados=guides(),
                         itens=[item("DEMO1", acabamento="Óleo natural"),
                                item("DEMO2", acabamento="Verniz acetinado"),
                                item("DEMO3", acabamento="Óleo natural", disponibilidade="indisponivel")])

    def test_exact_only(self):
        for value in ("Óleo preto", "oleo natural", "Óleo natural ", "Verniz", None, {}, "Ebanizado"):
            self.feed["itens"][0]["acabamento"] = value
            r = Catalog(self.feed).care("demo1", "en-US")
            self.assertEqual(r, dict(status="confirmar", idioma="en", ajuda="check en",
                                     url=BASE + "/internacional/en/wood-care/#check"))

    def test_declared_finish(self):
        c = Catalog(self.feed)
        for lang in LEX:
            for sku, key in (("DEMO1", "oil"), ("DEMO2", "varnish")):
                r = c.care(sku, lang)
                self.assertEqual(r["status"], "orientacao")
                self.assertEqual(r["orientacao"], key + " " + lang)
                self.assertEqual(r["limpeza"], "wipe " + lang)
                self.assertEqual(r["evitar"], "avoid " + lang)
                self.assertEqual(r["url"], self.feed["cuidados"][lang]["url"] + "#" + key)
        self.assertEqual(c.care("DEMO1")["idioma"], "pt-BR")
        self.assertEqual(c.care("DEMO1", "de_CH")["idioma"], "de-CH")
        self.assertEqual(c.care("DEMO3")["status"], "confirmar")
        self.assertEqual(c.care("MISSING")["status"], "confirmar")
        self.assertNotIn("cuidados", c.get("DEMO1"))
        self.assertIsNone(Catalog(FEED).care("DEMO1"))

    def test_incomplete_and_wrong_section(self):
        for change in ({"secao": "varnish"}, {"orientacao": ""}, {"orientacao": "https://invalid.example/"}):
            feed = deepcopy(self.feed)
            feed["cuidados"]["en"]["acabamentos"]["Óleo natural"].update(change)
            self.assertEqual(Catalog(feed).care("DEMO1", "en")["status"], "confirmar")
        self.feed["cuidados"]["en"]["url"] += "?x=1"
        self.assertIsNone(Catalog(self.feed).care("DEMO1", "en"))

    @unittest.skipUnless(find_spec("mcp"), "Install MCP")
    def test_mcp_with_and_without_export(self):
        from arbo_arch import remote, server
        c = Catalog(self.feed)
        book = dict(versao=1, gerado_em=c.timestamp, referencia_brasil_centavos=dict(DEMO1=100000),
                    moedas=dict(EUR=dict(data=c.timestamp[:10], casas=2, precos=dict(DEMO1=30000))))
        with patch.object(remote, "snapshot", return_value=c), patch.object(Catalog, "load", return_value=c), \
                patch.object(remote, "read_prices", return_value=book), patch.object(server, "_read", return_value=book):
            for client in [remote, server]:
                for currency in (None, "EUR"):
                    out = client.consultar_peca("DEMO1", "en", currency)
                    self.assertEqual(out["cuidados"], c.care("DEMO1", "en"))
                    self.assertEqual(out["item"]["sku"], "DEMO1")
                    historic = client.consultar_peca("DEMO3", "en", currency)
                    self.assertEqual(historic["cuidados"]["status"], "confirmar")
                    if currency:
                        self.assertIsNone(historic["item"])
                        self.assertNotIn("preco_brl", out["item"])
