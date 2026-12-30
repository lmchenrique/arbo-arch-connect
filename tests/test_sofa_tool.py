"""MCP sales assistant at home and abroad, with invented products and prices."""
from datetime import datetime, UTC
from importlib.util import find_spec
import unittest
from unittest.mock import patch
from arbo_arch import Catalog
from test_sdk import FEED
from test_quote import item


@unittest.skipUnless(find_spec("mcp"), "Install MCP")
class SofaTool(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        from arbo_arch import remote, server
        self.remote, self.local = remote, server
        now = datetime.now(UTC)
        rows = [item("TEST"+str(i), categoria="Mesa de Centro",
                     medidas_cm={"comprimento": 100+i, "largura": 40, "altura": 33},
                     perfil_largura_cm={"maior": 63}, especie="Pequiá") for i in range(1,16)]
        rows[0]["pendencia_medidas"] = True
        rows[1]["perfil_largura_cm"]["maior"] = 64
        rows[2]["inclui_base"] = False
        rows[3]["disponibilidade"] = "indisponivel"
        rows[4]["categoria"] = "Mesa de Jantar"
        self.feed = Catalog(dict(FEED, gerado_em=now.isoformat(), itens=rows))
        self.space = dict(trecho_livre_cm=63, profundidade_total_cm=230, vao_sofa_cm=35, passagem_oposta_cm=80)
        self.book = dict(versao=1, gerado_em=now.isoformat(),
                         referencia_brasil_centavos={x["sku"]:100000 for x in rows},
                         moedas={"CHF":dict(data=now.date().isoformat(), casas=2,
                                            precos={x["sku"]:25000 for x in rows})})

    async def test_transports_filter_before_paging(self):
        with patch.object(self.remote,"snapshot",return_value=self.feed), patch.object(Catalog,"load",return_value=self.feed):
            for module in (self.local,self.remote):
                args=dict(texto="mesa de centro", espaco_sofa=self.space, limite=2)
                _, a=await module.server.call_tool("buscar_pecas",args)
                self.assertEqual(a["total"],10)
                self.assertEqual([x["sku"] for x in a["itens"]],["TEST15","TEST14"])
                _, b=await module.server.call_tool("buscar_pecas",dict(args,inicio=2))
                self.assertEqual(b["itens"][0]["sku"],"TEST13")
                self.assertEqual(a["itens"][0]["encaixe_sofa"]["rotacao_graus"],90)
                self.assertEqual(a["itens"][0]["encaixe_sofa"]["passagem_oposta_real_cm"],80)
                self.assertTrue(a["itens"][0]["arbo_arch"].endswith("/3D?peca=TEST15"))
                self.assertFalse(module.buscar_pecas(espaco_sofa=self.space,preco_max_brl=999)["total"])
                self.assertFalse(module.buscar_pecas(espaco_sofa=self.space,texto="nogueira")["total"])

    async def test_export(self):
        with patch.object(self.remote,"snapshot",return_value=self.feed), patch.object(self.remote,"read_prices",return_value=self.book):
            opts=dict(espaco_sofa=self.space,idioma="de-CH",moeda_exportacao="CHF",texto="Couchtisch")
            r=self.remote.buscar_pecas(**opts,preco_max_exportacao=250)
            self.assertEqual(r["total"],10)
            self.assertNotIn("preco_brl",str(r))
            self.assertTrue(r["itens"][0]["url"].endswith("/de-ch/p/TEST15/?moeda=CHF"))
            self.assertFalse(self.remote.buscar_pecas(**opts,preco_max_exportacao=249.99)["total"])
            with self.assertRaises(ValueError):
                self.remote.buscar_pecas(**opts,preco_max_brl=2000)

    def test_arch_uses_export_page_and_four_distances(self):
        row=self.feed.get("TEST15")
        row.update(tipo_vinculo="referencia", modelo_id="mc-120",
                   arquivos={"glb":"https://www.arboreal.com.br/modelos/arquivos/models/mc-120.glb"},
                   medidas_referencia_cm=dict(comprimento=120, largura=65, altura=35))
        with patch.object(self.remote,"snapshot",return_value=self.feed), patch.object(self.remote,"read_prices",return_value=self.book):
            for lang, slug in [("de-CH","de-ch/"),("pt-BR","")]:
                opts=dict(idioma=lang, moeda_exportacao="CHF")
                link="https://www.arboreal.com.br/internacional/"+slug+"p/TEST15/?moeda=CHF#arch"
                r=self.remote.buscar_pecas(espaco_sofa=self.space, **opts)
                self.assertEqual(r["itens"][0]["arbo_arch"],link+"=63,230,35,80")
                self.assertIsNone(r["itens"][1]["arbo_arch"])
                self.assertEqual(self.remote.consultar_peca("TEST15",**opts)["item"]["arbo_arch"],link)
            row["arquivos"]["glb"]="https://other.invalid/mc-120.glb"
            self.assertIsNone(self.remote.consultar_peca("TEST15",**opts)["item"]["arbo_arch"])

    def test_constraints(self):
        with patch.object(self.remote,"snapshot",return_value=self.feed):
            for v in ({},dict(self.space,extra=True),dict(self.space,vao_sofa_cm=-1),
                      dict(self.space,trecho_livre_cm=True),dict(self.space,passagem_oposta_cm=200),
                      dict(self.space,vao_sofa_cm=float("nan"))):
                with self.assertRaises(ValueError):
                    self.remote.buscar_pecas(espaco_sofa=v)
            s=dict(self.space,vao_sofa_cm=0,passagem_oposta_cm=0,profundidade_total_cm=115)
            self.assertEqual(self.remote.buscar_pecas(espaco_sofa=s)["total"],10)
            self.assertFalse(self.remote.buscar_pecas(espaco_sofa=dict(s,trecho_livre_cm=62.99))["total"])
