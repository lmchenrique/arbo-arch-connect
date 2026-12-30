"""Offline examples. All codes, prices and orders in this file are fictional."""
import sqlite3
import unittest
from unittest.mock import patch
from arbo_arch import Catalog, FeedError, affiliate_link, fit, scene_link
from arbo_arch.ledger import Ledger
from examples.room import shortlist

ITEM = {"nome": "Mesa Fictícia", "sku": "DEMO1", "url": "https://www.arboreal.com.br/loja/DEMO1",
        "categoria": "Mesa", "preco_brl": 1000, "especie": "Pequiá",
        "medidas_cm": {"comprimento": 240, "largura": 100, "altura": 76},
        "disponibilidade": "em_estoque", "modelo_id": "demo-240", "tipo_vinculo": "referencia"}
FEED = {"versao": 1, "moeda": "BRL", "gerado_em": "2026-01-01T00:00:00Z",
        "itens": [ITEM, dict(ITEM, sku="DEMO2", disponibilidade="indisponivel"),
                  dict(ITEM, sku="DEMO3", disponibilidade="sob_consulta", preco_brl=None, medidas_cm={})]}
MODELS = {"versao": 1, "itens": [{"id": "demo-240", "nome": "Mesa Fictícia"}]}


class TestCatalog(unittest.TestCase):
    def test_search(self):
        c = Catalog(FEED)
        self.assertEqual(c.search("mesa pequia")["total"], 2)
        self.assertEqual(c.search("pequiá mesa", limit=1, offset=1)["itens"][0]["sku"], "DEMO3")
        self.assertEqual(c.search(stock_only=True)["itens"], [ITEM])
        self.assertEqual(c.search(max_brl=1000)["itens"], [ITEM])
        self.assertEqual(c.search(max_length_cm=240)["itens"], [ITEM])
        self.assertFalse(c.search(max_width_cm=99)["itens"])
        self.assertEqual(c.get("demo2")["disponibilidade"], "indisponivel")
        self.assertIsNone(c.get("DEMO4"))
        self.assertRaises(ValueError, c.search, limit=50)
        self.assertRaises(ValueError, c.search, max_brl=float("nan"))

    def test_invalid_feeds(self):
        for data in [None, {}, dict(FEED, moeda="USD"), dict(FEED, itens=[ITEM, ITEM]),
                     dict(FEED, versao=2), dict(FEED, itens=[{}])]:
            self.assertRaises(FeedError, Catalog, data)
        self.assertRaises(ValueError, Catalog.load, "https://example.invalid")
        self.assertRaises(ValueError, Catalog(MODELS, "models").search, stock_only=True)

    def test_fit(self):
        result = fit(ITEM, 300, 440, 100)
        self.assertTrue(result["cabe"])
        self.assertFalse(result["opcoes"][0]["cabe"])
        self.assertTrue(result["opcoes"][1]["cabe"])
        self.assertFalse(fit(ITEM, 300, 439, 100)["cabe"])
        self.assertIsNone(fit({}, 300, 440, 100)["cabe"])
        self.assertRaises(ValueError, fit, ITEM, 300, 440, -1)

    def test_scene(self):
        result = shortlist(Catalog(FEED), Catalog(MODELS, "models"), 450, 350, 95, 1000)
        self.assertEqual(result["itens"][0]["modelo"]["id"], "demo-240")
        self.assertEqual(result["itens"][0]["tipo_vinculo"], "referencia")
        self.assertTrue(scene_link("DEMO1").endswith("/3D?peca=DEMO1"))
        self.assertRaises(ValueError, scene_link, "x&campaign=bad")


class TestPartners(unittest.TestCase):
    def setUp(self):
        self.book = Ledger(":memory:")
        self.addCleanup(self.book.db.close)
        self.book.register("DEMO", 300)
        self.url = affiliate_link(ITEM, "DEMO")
        self.book.track("click01", self.url)

    def test_links(self):
        self.assertIn("utm_campaign=DEMO", self.url)
        for item in [dict(ITEM, url="https://example.invalid/loja/DEMO1"),
                     dict(ITEM, sku="DEMO2"), dict(ITEM, disponibilidade="sob_consulta")]:
            self.assertRaises(ValueError, affiliate_link, item, "DEMO")
        self.assertRaises(ValueError, affiliate_link, ITEM, "DEMO&abc")
        self.assertRaises(ValueError, self.book.track, "click02", self.url + "&utm_campaign=DEMO")
        self.assertRaises(sqlite3.IntegrityError, self.book.track, "click02", affiliate_link(ITEM, "UNKNOWN"))

    def test_conversion_and_reversal(self):
        self.assertEqual(self.book.report()[0]["status"], "lead")
        self.assertRaises(ValueError, self.book.convert, "ord01", "click01", "WRONG", 150)
        self.book.convert("ord01", "click01", "DEMO1", 100050)
        self.assertEqual(self.book.report()[0]["estimate_cents"], 3002)
        self.assertRaises(sqlite3.IntegrityError, self.book.convert, "ord02", "click01", "DEMO1", 150)
        self.book.review("ord01", "validated")
        self.assertEqual(self.book.report()[0]["status"], "validated")
        self.book.review("ord01", "reversed")
        self.assertEqual(self.book.report()[0]["estimate_cents"], 0)
        self.assertRaises(ValueError, self.book.review, "ord01", "validated")
        self.assertTrue(self.book.report()[0]["validated_utc"])


if __name__ == "__main__":
    unittest.main()
