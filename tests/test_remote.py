import importlib.util
import json
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from test_sdk import FEED, MODELS

from arbo_arch import FeedError


@unittest.skipUnless(importlib.util.find_spec("mcp"), "Install MCP")
class Remote(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        from arbo_arch import remote

        self.r = remote
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        root = Path(td.name)
        store = patch.object(remote, "ROOT", root)
        store.start()
        self.addCleanup(store.stop)
        now = datetime.now(UTC).isoformat()
        self.item = root / "catalogo-ia/catalogo.json"
        model = root / "modelos/catalogo.json"
        self.item.parent.mkdir()
        model.parent.mkdir()
        self.item.write_text(json.dumps(dict(FEED, gerado_em=now)))
        mesh = dict(
            MODELS["itens"][0], url="https://www.arboreal.com.br/modelos/demo-240/"
        )
        model.write_text(json.dumps(dict(MODELS, itens=[mesh], gerado_em=now)))

    async def test_tools(self):
        ts = await self.r.server.list_tools()
        self.assertEqual(len(ts), 14)
        self.assertIn("comparar_pecas", {tool.name for tool in ts})
        self.assertIn("preparar_visita", {tool.name for tool in ts})
        self.assertIn("ver_imagem", {tool.name for tool in ts})
        self.assertTrue(
            all(
                t.annotations.readOnlyHint and not t.annotations.destructiveHint
                for t in ts
            )
        )
        _, p = await self.r.server.call_tool(
            "montar_projeto",
            {
                "tipo": "Mesa",
                "comprimento_livre_cm": 440,
                "largura_livre_cm": 330,
                "folga_por_lado_cm": 95,
                "orcamento_brl": 14000,
            },
        )
        self.assertEqual(p["total"], 1)
        self.assertEqual(p["itens"][0]["sku"], "DEMO1")

    def test_lookup(self):
        r = self.r
        self.assertEqual(r.buscar_pecas("mesa")["total"], 1)
        self.assertEqual(r.buscar_modelos("mesa")["total"], 1)
        self.assertEqual(
            r.consultar_peca("DEMO2")["item"]["disponibilidade"], "indisponivel"
        )
        self.assertTrue(r.testar_espaco("DEMO1", 440, 330, 95)["cabe"])
        for hit in r.search("mesa")["results"]:
            self.assertEqual(hit["url"], r.fetch(hit["id"])["url"])
        for name in ("https://example.org", "sku:../", "id:", "sku:ausente"):
            self.assertRaises(ValueError, r.fetch, name)
        self.assertRaises(ValueError, r.buscar_modelos, "mesa", 11)
        self.assertRaises(ValueError, r.buscar_pecas, "a" * 151)

    def test_expired_or_missing(self):
        for delta in [-61, 10]:
            t = datetime.now(UTC) + timedelta(minutes=delta)
            self.item.write_text(json.dumps(dict(FEED, gerado_em=t.isoformat())))
            self.assertRaises(FeedError, self.r.buscar_pecas)
        self.item.write_text("incompleto")
        self.assertRaises(FeedError, self.r.buscar_pecas)
        self.item.unlink()
        self.assertRaises(FeedError, self.r.buscar_pecas)

    async def test_network(self):
        from starlette.testclient import TestClient

        headers = {"Accept": "application/json, text/event-stream"}
        init = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": {"name": "QA", "version": "1"},
            },
        }
        with TestClient(self.r.app, base_url=self.r.BASE) as c:
            r = c.post("/catalogo-ia/mcp", headers=headers, json=init)
            self.assertEqual(r.status_code, 200)
            self.assertIn("result", r.json())
            self.assertEqual(
                c.post(
                    "/catalogo-ia/mcp",
                    headers={**headers, "Origin": "https://example.org"},
                    json=init,
                ).status_code,
                403,
            )
