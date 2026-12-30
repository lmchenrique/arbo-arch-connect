import unittest
from datetime import UTC, datetime, timedelta
from arbo_arch.catalog import Catalog, scene_link
from arbo_arch.purchase import domestic, custom
from test_quote import item, FEED, BASE


def feed(*rows, age=0):
    dt = datetime.now(UTC) - timedelta(minutes=age)
    return Catalog(dict(FEED, gerado_em=dt.isoformat(), itens=list(rows)))


class Purchase(unittest.TestCase):
    def test_brazil(self):
        data = feed(item("X1", preco_brl=12.31, compra_online=True, arbo_arch=scene_link("X1")),
                    item("X2", preco_brl=14.54, inclui_base=False, revisao_dimensional=True,
                         arbo_arch="https://example.org"))
        quote = domestic(data, ["x1","X2"])
        self.assertEqual(quote["subtotal_pix_brl"], 26.85)
        self.assertEqual(quote["url_previa"], BASE+"/catalogo-ia/orcamento/#pecas=X1,X2")
        a,b = quote["itens"]
        self.assertEqual(a["arbo_arch"], BASE+"/3D?peca=X1")
        self.assertTrue(a["compra_online"])
        self.assertFalse(b["compra_online"])
        self.assertFalse(b["inclui_base"])
        self.assertNotIn("arbo_arch", b)
        self.assertTrue(b["medidas_em_revisao"])
        self.assertIsNone(b["medidas_peca_cm"]["largura"])

    def test_no_partial(self):
        a = item("X1")
        for b in [item("X2", disponibilidade="indisponivel"), item("X2", preco_brl=0)]:
            for codes in (["X1","X2"], ["X1","x1"], ["X1","?"], [], ["X2"]):
                self.assertRaises(ValueError, domestic, feed(a,b), codes)
        for age in (61,-4):
            self.assertRaises(ValueError, domestic, feed(a,age=age), ["X1"])

    def test_custom(self):
        data = {"itens":[{"id":str(n),"url":BASE+"/sob-medida#"+str(n),"nome":"Mesa Ipê",
                          "preco_brl":15} for n in range(11)]}
        res = custom(data,"IPE")
        self.assertEqual(res["total"],11)
        self.assertEqual(res["proximo_inicio"],10)
        self.assertIsNone(res["preco_brl"])
        self.assertNotIn("preco_brl",res["referencias"][0])
        self.assertEqual(len(custom(data,"Mesa",10)["referencias"]),1)
        self.assertEqual(custom(data,"cama")["total"],0)
