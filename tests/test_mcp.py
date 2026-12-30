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
                                 {"buscar_pecas", "consultar_peca", "buscar_modelos", "testar_espaco", "montar_projeto"})
                self.assertTrue(all(t.annotations.readOnlyHint for t in tools))

    async def test_query(self):
        from arbo_arch.server import server
        from test_sdk import FEED
        with patch("arbo_arch.catalog._read", return_value=FEED):
            _, data = await server.call_tool("consultar_peca", {"sku": "DEMO1"})
            self.assertEqual(data["item"]["sku"], "DEMO1")
