import base64
import importlib.util
import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from arbo_arch import Catalog
from test_sdk import FEED, ITEM, MODELS

FAKE = b"\xff\xd8\xffexample\xff\xd9"
HOST = "https://www.arboreal.com.br"
A = HOST + "/catalogo/fotos/DEMO1.webp"
S = "https://img.arboreal.com.br/arbo-arch/vitrine-20261230/miniaturas/DEMO1-12345678.webp"
R = "https://img.arboreal.com.br/pecas/01234567-0123-0123-0123-0123456789ab/real.jpg"
M = HOST + "/modelos/arquivos/images/demo-240-studio.jpg"
PEQUIA = "https://img.arboreal.com.br/arbo-arch/pequia-"


@unittest.skipUnless(importlib.util.find_spec("mcp"), "Install MCP")
class Visual(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        from arbo_arch import visual
        from mcp.server.fastmcp import FastMCP
        from arbo_arch.remote import READ

        self.v = visual
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.item = dict(ITEM, foto_peca=R, apresentacao=dict(ambiente=A, estudio=S),
                         galeria=[dict(tipo="foto_da_peca", url=R)])
        self.model = dict(MODELS["itens"][0], url=HOST+"/modelos/demo-240/", arquivos={"studio": M})
        self.server = FastMCP("Teste")
        def load(mode):
            if mode == "models":
                return Catalog(dict(MODELS, itens=[self.model]), mode)
            return Catalog(dict(FEED, itens=[self.item]))
        visual.register(self.server, READ, load, self.root)
        for src in [A, S, R, M]:
            self.path(src).write_bytes(FAKE)

    def path(self, url):
        return self.root / (sha256(url.encode()).hexdigest()+".jpg")

    async def call(self, **kwargs):
        return await self.server.call_tool("ver_imagem", kwargs)

    async def test_image_and_model(self):
        for args, kind, src in [
            (dict(sku="demo1"), "ilustrativa", A),
            (dict(sku="DEMO1", vista="estudio"), "ilustrativa", S),
            (dict(sku="DEMO1", vista="fabrica"), "foto_da_peca", R),
            (dict(modelo_id="demo-240", vista="estudio"), "referencia_modelo", M)
        ]:
            data=await self.call(**args)
            meta=json.loads(data.content[0].text)
            self.assertEqual(meta["natureza"], kind)
            self.assertEqual(meta["fonte"], src)
            self.assertNotIn("preco",meta)
            self.assertEqual("arbo_arch" in meta, "sku" in args)
            self.assertEqual(data.content[1].mimeType,"image/jpeg")
            self.assertEqual(base64.b64decode(data.content[1].data),FAKE)

    async def test_pequia_study(self):
        study = PEQUIA + "v3/demo-240-studio.jpg"
        self.model["estudo_pequia"] = dict(estudio=study, unidade="m", nota="Estudo")
        # Without a cached preview, the study is reported but the original image never replaces it.
        result = await self.call(modelo_id="demo-240", vista="estudio")
        meta = json.loads(result.content[0].text)
        self.assertEqual(meta["fonte"], study)
        self.assertFalse(meta["imagem_anexada"])
        self.assertEqual(len(result.content), 1)
        jpeg = b"\xff\xd8\xffpequia\xff\xd9"
        self.path(study).write_bytes(jpeg)
        result = await self.call(modelo_id="demo-240", vista="estudio")
        meta = json.loads(result.content[0].text)
        self.assertEqual(meta["natureza"], "referencia_modelo")
        self.assertEqual(meta["fonte"], study)
        self.assertIn("pequiá", meta["legenda"])
        self.assertIn("fotos de fábrica", meta["legenda"])
        self.assertNotIn("sku", meta)
        self.assertEqual(base64.b64decode(result.content[1].data), jpeg)
        # An invalid study keeps the original reference image and caption.
        self.model["estudo_pequia"] = dict(estudio=study + "?v=1")
        meta = json.loads((await self.call(modelo_id="demo-240", vista="estudio")).content[0].text)
        self.assertEqual(meta["fonte"], M)
        self.assertNotIn("pequiá", meta["legenda"])

    def test_pequia_versions(self):
        for code, version, other in [("mj-220", "v2", "v3"), ("mj-240", "v2", "v3"),
                                     ("curva-270", "v2", "v3"), ("disco-180", "v3", "v2")]:
            name = f"/{code}-studio.jpg"
            original = HOST + "/modelos/arquivos/images" + name
            ambient = original.replace("-studio", "-ambient")
            item = dict(id=code, arquivos=dict(studio=original, ambient=ambient))
            self.assertEqual(self.v.model_views(item), dict(ambiente=ambient, estudio=original))
            good = PEQUIA + version + name
            item["estudo_pequia"] = dict(estudio=good)
            self.assertEqual(self.v.model_views(item), dict(ambiente=ambient, estudio=good))
            for bad in [PEQUIA + other + name, good + "?v=1", good + "#x", good + "\n",
                        good.replace("https:", "http:"),
                        good.replace("img.arboreal.com.br", "example.invalid"),
                        PEQUIA + version + "/outro-180-studio.jpg",
                        PEQUIA + version + "/../" + version + name, None, 1]:
                item["estudo_pequia"] = dict(estudio=bad)
                self.assertEqual(self.v.model_views(item)["estudio"], original, bad)
            for bad in (None, good, [good]):
                item["estudo_pequia"] = bad
                self.assertEqual(self.v.model_views(item)["estudio"], original)
        unsafe = dict(id="../x", arquivos={}, estudo_pequia=dict(estudio=PEQUIA + "v3/../x-studio.jpg"))
        self.assertEqual(self.v.model_views(unsafe), {})

    async def test_withheld(self):
        from mcp.server.fastmcp.exceptions import ToolError
        # Even if the previous JPEG remains cached, it must never be served for review.
        self.item["apresentacao"]["estudio_em_revisao"] = True
        for view in ("ambiente", "fabrica"):
            response = await self.call(sku="DEMO1", vista=view)
            meta = json.loads(response.content[0].text)
            self.assertTrue(meta["imagem_anexada"])
            self.assertEqual(meta["vistas_disponiveis"], ["ambiente", "fabrica"])
        with self.assertRaises(ToolError):
            await self.call(sku="DEMO1", vista="estudio")

    async def test_no_inference(self):
        for flag, gallery in [(True,self.item["galeria"]), (False,[])]:
            self.item.update(imagem_representativa=flag, galeria=gallery)
            result = await self.call(sku="DEMO1", vista="fabrica")
            self.assertEqual(json.loads(result.content[0].text)["natureza"], "foto_representativa")
        self.path(S).unlink()
        result = await self.call(sku="DEMO1", vista="estudio")
        self.assertFalse(json.loads(result.content[0].text)["imagem_anexada"])
        self.assertEqual(len(result.content),1)

    async def test_invalid_requests(self):
        from mcp.server.fastmcp.exceptions import ToolError
        for args in [{},dict(sku="DEMO1", modelo_id="demo-240"),dict(sku="../abc"),
                     dict(sku="https://example.invalid"),dict(modelo_id="demo-240",vista="fabrica"),
                     dict(sku="DEMO1",vista="catalogo"),dict(sku="inexistente")]:
            with self.assertRaises(ToolError):
                await self.call(**args)
        self.item["disponibilidade"]="indisponivel"
        with self.assertRaises(ToolError):
            await self.call(sku="DEMO1")

    def test_wrong_scope(self):
        self.item["apresentacao"]["ambiente"]=A.replace("DEMO1","DEMO2")
        self.item["apresentacao"]["estudio"]=R.replace("01234567","98765432")
        self.assertEqual(self.v.product_views(self.item),{"fabrica":R})
        for data in (b"not a jpeg",b"\xff\xd8\xff"+b"a"*260000+b"\xff\xd9"):
            self.path(A).write_bytes(data)
            self.assertIsNone(self.v.preview(A,self.root))
        self.path(A).unlink()
        self.path(A).symlink_to(self.path(S))
        self.assertIsNone(self.v.preview(A,self.root))

    def test_no_redirect(self):
        with patch("arbo_arch.visual.http.client.HTTPSConnection") as client:
            client.return_value.getresponse.return_value.status=302
            self.assertIsNone(self.v.preview(A,None))
            client.assert_called_once_with("img.arboreal.com.br",timeout=10)
