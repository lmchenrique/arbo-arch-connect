import unittest
from arbo_arch import Catalog
from arbo_arch.languages import LEX
from arbo_arch.quote import preview
from test_sdk import ITEM, FEED

BASE = "https://www.arboreal.com.br"


def item(sku, **kwargs):
    links = {k: BASE + ("/loja/" + sku if k == "pt-BR" else "/internacional/" + k.lower() + "/p/" + sku + "/") for k in LEX}
    return dict(dict(ITEM, sku=sku, foto_peca=BASE+"/x.webp", fichas_por_idioma=links), **kwargs)


class Quote(unittest.TestCase):
    def setUp(self):
        self.feed = Catalog(dict(FEED, itens=[item("DEMO1", preco_brl=23.65),
            item("DEMO2", preco_brl=261.13, inclui_base=False, espessura_cm=5)]))

    def test_locales(self):
        for lang in LEX:
            result = preview(self.feed, ["demo1", "DEMO2"], lang)
            self.assertEqual(result["subtotal_brl"], 284.78)
            self.assertFalse(result["itens"][1]["inclui_base"])
            self.assertEqual(result["url_previa"], BASE + "/internacional/" +
                             ("" if lang=="pt-BR" else lang.lower()+"/") + "#quote=DEMO1,DEMO2")

    def test_no_partial_preview(self):
        for opts in [dict(disponibilidade="vendida"),dict(preco_brl=0),dict(preco_brl=True),
                     dict(preco_brl=1.001),dict(preco_brl=float("nan")),dict(foto_peca=None),
                     dict(fichas_por_idioma={"en":"https://example.org"})]:
            feed=Catalog(dict(FEED, itens=[item("A"),item("B",**opts)]))
            self.assertRaises(ValueError, preview,feed,["A","B"],"en")

    def test_limits(self):
        for bad in ([],["DEMO1","demo1"],["A","B"],[1],["a?b"],["../DEMO1"],["x"]*11):
            self.assertRaises(ValueError, preview,self.feed,bad,"pt")
        self.assertRaises(ValueError, preview,self.feed,["DEMO1"],"xx")
