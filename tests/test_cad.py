import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile
from examples.cad import ROOT, BASE, bundle


class Drawing(TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / "par.zip"
        self.model = dict(id="m1", arquivos={}, medidas_cm={"largura":100},
                          url=BASE+"/modelos/m1/", direitos="direitos")
        self.index = dict(versao="AC1015", unidade="mm", arquivos=[])
        self.piece = dict(sku="P1", modelo_id="m1", tipo_vinculo="referencia", medidas_cm={"largura":96})
        for key, view in (("dwg", "2D"), ("dwg_3d", "3D")):
            url = ROOT + view + "/m1-" + view.lower() + ".dwg"
            self.model["arquivos"][key] = url
            data = self.read(url, 8)
            self.index["arquivos"].append(dict(id="m1", tipo=view, arquivo=url, origem=self.model["url"],
                                               bytes=8, sha256=sha256(data).hexdigest()))

    def read(self, url, n):
        return b"AC1015" + (b"2D" if "/2D/" in url else b"3D")

    def save(self):
        return bundle(self.model, self.index, self.path, self.piece, self.read)

    def test_measurements_and_no_overwrite(self):
        self.save()
        with ZipFile(self.path) as z:
            self.assertEqual(len(z.namelist()), 3)
            data = json.loads(z.read("ArboREAL.json"))
            self.assertEqual(data["dimensoes_modelo_cm"]["largura"],100)
            self.assertEqual(data["peca"]["medidas_cm"]["largura"],96)
        with self.assertRaises(FileExistsError):
            self.save()

    def test_mismatch(self):
        self.piece["modelo_id"] = "m2"
        with self.assertRaises(ValueError):
            self.save()

    def test_bad_hash_on_second_leaves_no_file(self):
        self.index["arquivos"][1]["sha256"] = "0"*64
        with self.assertRaises(ValueError):
            self.save()
        self.assertFalse(self.path.exists())

    def test_bad_origin_and_duplicate(self):
        row = self.index["arquivos"][0]
        self.index["arquivos"].append(row)
        with self.assertRaises(ValueError):
            self.save()
        self.index["arquivos"].pop()
        self.model["arquivos"]["dwg"] = row["arquivo"] = "https://example.org/m1.dwg"
        with self.assertRaises(ValueError):
            self.save()
