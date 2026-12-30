import importlib.util
import sys
import unittest
from unittest.mock import patch


@unittest.skipUnless(importlib.util.find_spec("mcp"), "Install the mcp extra")
class TestMCP(unittest.IsolatedAsyncioTestCase):
    async def test_protocol(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        params = StdioServerParameters(command=sys.executable, args=["-B", "-m", "arbo_arch.server"])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                self.assertEqual({t.name for t in tools},
                                 {"comparar_pecas", "preparar_visita", "ver_imagem", "buscar_pecas", "consultar_peca", "buscar_modelos", "testar_espaco", "montar_projeto", "preparar_cotacao", "preparar_orcamento", "consultar_sob_medida", "compor_ambiente"})
                self.assertTrue(all(t.annotations.readOnlyHint for t in tools))

    async def test_query(self):
        from arbo_arch.server import server
        from test_sdk import FEED
        with patch("arbo_arch.catalog._read", return_value=FEED):
            _, data = await server.call_tool("consultar_peca", {"sku": "DEMO1"})
            self.assertEqual(data["item"]["sku"], "DEMO1")

    async def test_advertised_limits(self):
        from arbo_arch import remote, server
        for transport, page_max in [(remote, 10), (server, 40)]:
            schema = {t.name: t.inputSchema["properties"] for t in await transport.server.list_tools()}
            for name in ["montar_projeto", "compor_ambiente", "buscar_modelos", "buscar_pecas"]:
                field = schema[name]["limite"]
                self.assertEqual(field["minimum"], 1)
                self.assertEqual(field["maximum"], 5 if name in ("montar_projeto","compor_ambiente") else page_max)
                self.assertLessEqual(field["default"], field["maximum"])
                if name in ("buscar_modelos", "buscar_pecas"):
                    self.assertEqual(schema[name]["inicio"]["minimum"], 0)

    async def test_composition_transports(self):
        from arbo_arch import remote, server
        from test_composition import sample
        args = dict(ambiente="jantar", largura_cm=380, profundidade_cm=395,
                    folga_cm=75, orcamento_brl=2900.15, reserva_cadeiras_cm=15)
        for transport, func in [(remote, "arbo_arch.remote.snapshot"),
                                (server, "arbo_arch.catalog.Catalog.load")]:
            with patch(func, side_effect=sample()):
                _, data = await transport.server.call_tool("compor_ambiente", args)
                self.assertEqual(data["total"], 2)
                self.assertEqual(data["opcoes"][0]["subtotal_brl"], 2900.15)
