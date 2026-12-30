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

    def test_mcp_reference_is_static_and_stays_in_fragment(self):
        from urllib.parse import urlsplit
        for lang in LEX:
            direct = preview(self.feed, ["DEMO1", "demo2"], lang)
            tool = preview(self.feed, ["DEMO1", "demo2"], lang, mcp=True)
            link = urlsplit(tool["url_previa"])
            self.assertFalse(link.query)
            self.assertEqual(link.fragment, "quote=DEMO1,DEMO2&via=mcp")
            self.assertEqual(tool, dict(direct, url_previa=direct["url_previa"] + "&via=mcp"))

    def test_no_partial_preview(self):
        for opts in [dict(disponibilidade="vendida"),dict(preco_brl=0),dict(preco_brl=True),
                     dict(preco_brl=1.001),dict(preco_brl=float("nan")),dict(foto_peca=None),
                     dict(fichas_por_idioma={"en":"https://example.org"})]:
            feed=Catalog(dict(FEED, itens=[item("A"),item("B",**opts)]))
            self.assertRaises(ValueError, preview,feed,["A","B"],"en")

    def test_disputed_measurements_do_not_reach_export_sizing(self):
        feed = Catalog(dict(FEED, itens=[
            item("Q1", revisao_dimensional="internal", espessura_cm=5, peso_kg=70),
            item("Q2", pendencia_medidas="internal", peso_kg=40),
            item("Q3", peso_kg=40),
        ]))
        for lang in LEX:
            result = preview(feed, ["Q1", "Q2", "Q3"], lang, mcp=True)
            self.assertEqual(result["url_projeto"] + "&via=mcp", result["url_previa"])
            self.assertEqual(result["exportacao"]["conferir_medidas"], ["Q1", "Q2"])
            self.assertEqual(result["exportacao"]["verificar_carga_especial"], ["Q1"])
            for row in result["itens"][:2]:
                self.assertNotIn("espessura_cm", row)
                self.assertTrue(all(v is None for v in row["medidas_peca_cm"].values()))
                self.assertIn("medidas_em_revisao", row["conferencias_logistica"])
                self.assertNotIn("internal", str(row))

    def test_delivery_film_is_independent_of_order(self):
        for lang in LEX:
            quote = preview(self.feed, ["DEMO1"], lang, mcp=True)
            route = "/internacional/" + ("entrega/" if lang == "pt-BR" else lang.lower() + "/delivery/")
            shipping = quote["exportacao"]
            demo = shipping["demonstracao"]
            self.assertEqual(demo["url"], BASE+route)
            self.assertEqual(demo["recebimento"], BASE+route+"#cena-6")
            self.assertEqual(demo["embalagem"], BASE+route+"#cena-2")
            self.assertEqual(demo["montagem"], BASE+route+"#cena-7")
            self.assertFalse(demo["aplicavel_como_especificacao_do_sku"])
            self.assertNotIn("DEMO1", str(demo))
            self.assertIn("montagem", shipping["conferir_acesso"])
            self.assertFalse(shipping["prazo_confirmado"])

    def test_limits(self):
        for bad in ([],["DEMO1","demo1"],["A","B"],[1],["a?b"],["../DEMO1"],["x"]*11):
            self.assertRaises(ValueError, preview,self.feed,bad,"pt")
        self.assertRaises(ValueError, preview,self.feed,["DEMO1"],"xx")

    def test_shipping_intake(self):
        feed = Catalog(dict(FEED, itens=[
            item("A", peso_kg=68, peso_estimado=False),
            item("B", peso_kg=68.01, peso_estimado=True),
            item("C", medidas_cm={"comprimento": 243.1, "largura": 50}, peso_kg=True),
            item("D", perfil_largura_cm={"maior": 110}, inclui_base=False, espessura_cm=5),
        ]))
        r = preview(feed, ["A", "B", "C", "D"], "ja")
        a, b, c, d = r["itens"]
        self.assertEqual(r["exportacao"]["verificar_carga_especial"], ["B", "C"])
        self.assertEqual(a["conferencias_logistica"], [])
        self.assertIn("conferir_peso_da_peca", b["conferencias_logistica"])
        self.assertIsNone(c["peso_peca_kg"])
        self.assertIn("conferir_medidas_da_peca", c["conferencias_logistica"])
        self.assertIsNone(d["medidas_peca_cm"]["altura"])
        self.assertEqual(d["medidas_peca_cm"]["largura"], 110)
        self.assertNotIn("conferir_medidas_da_peca", d["conferencias_logistica"])
        self.assertFalse(r["exportacao"]["frete_incluido"])
        self.assertFalse(r["exportacao"]["prazo_confirmado"])
        self.assertEqual(r["subtotal_brl"], 4000)

    def test_quote_omits_private_and_untrusted_fields(self):
        row = item("A", destinatario="PRIVATE", preco_fedex=234,
                   peso_kg=float("inf"), modelo_url="https://example.org/",
                   medidas_cm={"comprimento": False, "largura": -2, "extra": "PRIVATE"})
        result = preview(Catalog(dict(FEED, itens=[row])), ["A"], "en")
        self.assertNotIn("PRIVATE", str(result))
        self.assertNotIn("preco_fedex", str(result))
        self.assertNotIn("modelo_url_localizada", result["itens"][0])
        self.assertIsNone(result["itens"][0]["peso_peca_kg"])
