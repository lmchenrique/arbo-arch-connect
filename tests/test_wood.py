"""Stock traits must come from the SKU, even when a linked 3D reference looks similar."""
import unittest
import importlib.util
from unittest.mock import patch

from arbo_arch import Catalog
from arbo_arch.languages import parse
from arbo_arch.project import select
from test_sdk import FEED, ITEM

CLEAN = dict(ITEM, categoria="Mesa de Jantar", especie="Pequiá s/ Brancal",
             nome="Mesa de Jantar · Borda Clean · Tampo Orgânico Escuro",
             caracteristica="Orgânico Escuro", modelo_id="curva-270", acabamento="Óleo natural")
MIXED = dict(CLEAN, sku="DEMO2", nome="Mesa de Jantar · Borda Reta + Casca p/ Baixo · Tampo Fenda",
             caracteristica="Fenda", perfil_largura_cm={"maior": 115})
STRAIGHT = dict(CLEAN, sku="DEMO3", nome="Mesa de Jantar · Borda Reta", caracteristica="Inteiriço",
                especie="Pequiá")
ORGANIC = dict(STRAIGHT, sku="DEMO4", nome="Mesa de Jantar · Borda Reta-Orgânico")
STOCK = Catalog(dict(FEED, itens=[CLEAN, MIXED, STRAIGHT, ORGANIC]))


class Wood(unittest.TestCase):
    def test_edges(self):
        for term, expected in [
            ("mesa de jantar com borda natural", [2, 4]),
            ("mesa de jantar com borda orgânica", [2, 4]),
            ("live edge dining table", [2, 4]),
            ("mesa de comedor con borde natural", [2, 4]),
            ("com casca", [2]),
            ("com casca para baixo", [2]),
            ("com casca para cima", []),
            ("borda reta", [3]),
            ("borda clean", [1]),
            ("mesa de jantar sem brancal", [1, 2]),
            ("mesa de jantar com brancal", []),
            ("mesa de jantar inteiriça", [3, 4]),
            ("mesa de jantar com fenda", [2]),
            ("mesa de jantar com ou sem fenda", [1, 2, 3, 4]),
            ("mesa de jantar sem emenda", [3, 4]),
            ("mesa de jantar com borda natural e com fenda", [2]),
            ("mesa curva", []),
            ("mesa cascata", []),
            ("mesa de jantar com borda natural e acabamento ebanizado", []),
            ("mesa de jantar com borda natural em mogno", []),
            ("mesa de jantar com borda natural e acabamento óleo natural", [2, 4]),
            ("mesa de jantar orgânico escuro", [1]),
            ("mesa de jantar com borda natural e sem brancal", [2]),
            ("DEMO1", [1]),
        ]:
            with self.subTest(term=term):
                found = STOCK.search(term)
                self.assertEqual([item["sku"] for item in found["itens"]], [f"DEMO{k}" for k in expected])

    def test_guards(self):
        for text in ("com fenda sem fenda", "com emenda", "borda reta e borda clean"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse(text)
        self.assertFalse(STOCK.search("???")["itens"])
        self.assertEqual(STOCK.search("curva-270")["total"], 4)
        self.assertEqual(STOCK.search("borda natural", max_width_cm=105)["total"], 1)
        self.assertEqual(STOCK.search("borda natural", max_brl=900)["total"], 0)
        self.assertEqual(STOCK.search("borda natural", limit=1, offset=1)["itens"][0]["sku"], "DEMO4")
        self.assertFalse(parse("sem brancal").matches(ITEM))
        self.assertFalse(parse("sem casca").matches(ITEM))

    def test_seats_and_finish(self):
        from test_seating import items
        c = Catalog(items())
        self.assertEqual(c.search("mesa de jantar para oito pessoas")["total"], 1)
        self.assertEqual(c.search("mesa para oito cadeiras com braços")["total"], 0)
        with self.assertRaises(ValueError):
            c.search("mesa de jantar para oito lugares", lugares_min=4)
        self.assertTrue(parse("mesa de jantar ebanizada").matches(dict(CLEAN, acabamento="Ebanizado")))
        r = dict(MIXED, lugares_estimados=dict(sem_bracos=8, com_bracos=6, estimativa=True))
        self.assertTrue(parse("mesa de jantar com borda natural para 8 lugares").matches(r))
        self.assertFalse(parse("mesa de jantar com borda natural para 8 cadeiras com braços").matches(r))

    @unittest.skipUnless(importlib.util.find_spec("mcp"), "Install the mcp extra")
    def test_caveats(self):
        from arbo_arch import remote
        q = "mesa de jantar sem emenda"
        with patch.object(remote, "snapshot", return_value=STOCK):
            found = remote.buscar_pecas(q)
        proposal = select(STOCK, q, 520, 460, 90, 1200)
        for r in (found, proposal):
            self.assertIn("fendas", r["avisos_ficha"][0])
            self.assertEqual(r["itens"][0]["caracteristica"], "Inteiriço")
