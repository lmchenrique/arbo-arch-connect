import importlib.util
import json
import unittest
from datetime import UTC, datetime
from unittest.mock import patch

from arbo_arch.catalog import fit, scene_link
from arbo_arch.comparison import compare
from arbo_arch.export_prices import ExportPrices
from arbo_arch.languages import LEX
from test_purchase import feed
from test_quote import BASE, item


SPACE = dict(comprimento_cm=540, largura_cm=300, folga_cm=90)


def sample():
    seats = dict(estimativa=True, com_bracos=12, sem_bracos=14, distribuicao={
        "com_bracos": dict(por_lateral=5, por_cabeceira=1, cm_por_cadeira=70)})
    def table(sku, widest, height=75):
        return item(sku, categoria="Mesa de Jantar", medidas_cm=dict(comprimento=350, largura=113, altura=height),
                    perfil_largura_cm={"maior": widest}, lugares_estimados=seats,
                    compra_online=True, arbo_arch=scene_link(sku))
    return feed(table("A1", 136), table("B2", 120), table("C3", 116, None))


def book(products):
    day = datetime.now(UTC).date().isoformat()
    return dict(versao=1, gerado_em=products.timestamp, referencia_brasil_centavos={"A1":100000,"B2":100000},
                moedas={cur:dict(data=day,casas=d,precos={"A1":115000,"B2":92100})
                        for cur,d in [("JPY",0), ("BRL",2), ("USD",2), ("KWD",3)]})


class Comparison(unittest.TestCase):
    def test_room_and_seats(self):
        products = sample()
        data = compare(products, ["a1","b2","C3"], "brasil", espaco=SPACE, lugares_min=12, com_bracos=True)
        self.assertNotIn("subtotal", json.dumps(data))
        self.assertEqual(data["url_comparacao"], BASE + "/catalogo-ia/orcamento/#comparar=A1,B2,C3")
        a,b,c = data["itens"]
        self.assertFalse(a["encaixe"]["cabe"])
        self.assertTrue(b["encaixe"]["cabe"])
        self.assertEqual(a["encaixe"]["opcoes"][0]["folga_por_lado_cm"], [95,82])
        self.assertEqual(b["lugares_estimados"], 12)
        self.assertIn("350", str(b["medidas_peca_cm"]))
        self.assertEqual(a["arbo_arch"], scene_link("A1"))
        self.assertEqual(c["url_previa"], BASE + "/catalogo-ia/orcamento/#pecas=C3")
        self.assertIn("altura", str(c["avisos"]).lower())
        self.assertEqual(products.search(max_width_cm=120)["total"],2)
        self.assertFalse(fit(products.get('A1'), 300, 540, 90)["cabe"])
        self.assertTrue(fit(products.get('B2'), 300, 540, 90)["cabe"])

    def test_unverified(self):
        products = sample()
        products.get("B2")["revisao_dimensional"] = True
        products.get("A1")["inclui_base"] = False
        a,b = compare(products, ["A1","B2"], "brasil",espaco=SPACE,lugares_min=12,com_bracos=True)["itens"]
        self.assertIsNone(b["encaixe"]["cabe"])
        self.assertIsNone(b["lugares_estimados"])
        self.assertIsNone(a["medidas_peca_cm"]["altura"])
        self.assertIsNone(a["lugares_estimados"])

    def test_export(self):
        p = sample()
        for lang in LEX:
            for cur,price in [("JPY",115000),("BRL",1150),("USD",1150),("KWD",115)]:
                pricebook = ExportPrices(book(p), cur, p.timestamp)
                data = compare(p, ["A1","B2"], "exportacao",prices=pricebook,idioma=lang)
                text = json.dumps(data)
                for bad in ("subtotal", "#comparar=", "preco_brl", "/loja/", "url_comparacao", "#quote=A1,"):
                    self.assertNotIn(bad,text)
                self.assertEqual(data["itens"][0]["preco"],price)
                self.assertEqual(data["moeda"],cur)
                for row in data["itens"]:
                    self.assertIn("?moeda="+cur+"#quote="+row["sku"],row["url_previa"])
                    self.assertIn("moeda="+cur,row["url"])

    def test_all_or_nothing(self):
        p = sample()
        codes = ["A1","B2"]
        for bad in [[],["A1"],["a1","A1"],["a1","B2&via=mcp"],["A1","UNKNOWN"]]:
            self.assertRaises(ValueError,compare,p,bad,"brasil")
        full = feed(*(item("T"+str(i)) for i in range(11)))
        self.assertEqual(len(compare(full,list(full.items)[:10],"brasil")["itens"]),10)
        self.assertRaises(ValueError,compare,full,list(full.items),"brasil")
        for kwargs in [dict(espaco={}),dict(espaco={**SPACE,"nome":"exemplo"}),dict(lugares_min=12),
                       dict(com_bracos=False),dict(lugares_min=True,com_bracos=False),dict(espaco={**SPACE,"folga_cm":0})]:
            self.assertRaises(ValueError,compare,p,codes,"brasil",**kwargs)
        self.assertRaises(ValueError,compare,p,codes,"exportacao")
        self.assertRaises(ValueError,compare,p,codes,"brasil", prices=ExportPrices(book(p),"BRL",p.timestamp))
        self.assertRaises(ValueError,compare,feed(item("A1"),item("B2"),age=61),codes,"brasil")
        p.get("B2")["disponibilidade"]="indisponivel"
        self.assertRaises(ValueError,compare,p,codes,"brasil")


@unittest.skipUnless(importlib.util.find_spec("mcp"),"Install MCP")
class Transports(unittest.IsolatedAsyncioTestCase):
    async def test_consistency(self):
        from arbo_arch import remote,server
        p = sample()
        args = dict(skus=["a1","B2"], mercado="brasil", espaco=SPACE, com_bracos=True, lugares_min=12)
        seen = []
        for t,source,export in [(server,"arbo_arch.catalog.Catalog.load","arbo_arch.server._read"),
                                (remote,"arbo_arch.remote.snapshot","arbo_arch.remote.read_prices")]:
            with patch(source,return_value=p),patch(export,side_effect=[dict(book(p),gerado_em="old"),book(p)]) as load:
                _, br = await t.server.call_tool("comparar_pecas",args)
                load.assert_not_called()
                _, foreign = await t.server.call_tool("comparar_pecas",dict(args,mercado="exportacao",moeda_exportacao="JPY",idioma="ja"))
                self.assertEqual(load.call_count,2)
                seen.append((br,foreign))
        self.assertEqual(*seen)

    async def test_no_implicit_market_or_room_fields(self):
        from arbo_arch import remote
        from mcp.server.fastmcp.exceptions import ToolError
        args = dict(skus=["A1","B2"], mercado="brasil")
        with patch("arbo_arch.remote.snapshot",return_value=sample()):
            for data in [dict(skus=["A1","B2"]), dict(args,mercado="exportacao"),
                         dict(args,moeda_exportacao="BRL"),dict(args,espaco=dict(SPACE,nome="demo")),
                         dict(args,espaco=dict(SPACE,folga_cm=False)),dict(args,skus=["A1","B2#x"])]:
                with self.assertRaises(ToolError):
                    await remote.server.call_tool("comparar_pecas",data)
