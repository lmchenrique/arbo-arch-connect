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
                                 {"buscar_pecas", "consultar_peca", "buscar_modelos", "testar_espaco", "montar_projeto", "preparar_cotacao"})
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
            for name in ["montar_projeto", "buscar_modelos", "buscar_pecas"]:
                field = schema[name]["limite"]
                self.assertEqual(field["minimum"], 1)
                self.assertEqual(field["maximum"], 5 if name == "montar_projeto" else page_max)
                self.assertLessEqual(field["default"], field["maximum"])
                if name != "montar_projeto":
                    self.assertEqual(schema[name]["inicio"]["minimum"], 0)
