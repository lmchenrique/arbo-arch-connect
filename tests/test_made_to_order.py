import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from arbo_arch.catalog import BASE
from arbo_arch.made_to_order import language, match
from arbo_arch.purchase import custom


def sample(lang="ja"):
    url = BASE + "/internacional/" + lang.lower() + "/made-to-order/"
    source = BASE + "/sob-medida#S005"
    image = BASE + "/inst/sob-medida/s005.webp"
    br = dict(id="S005", nome="Mesa Curva", categoria="jantar", url=source,
              imagens=[dict(label="Simulação", url=image)],
              correspondencia={"model_ids":["curva-270"]})
    row = dict(id="S005", nome="ダイニングテーブル Curva", nome_pt=br["nome"], origem=source,
               familia="ダイニングテーブル", categoria="jantar", url=url+"#S005", imagem=image,
               disponibilidade="sob_consulta", simulacao=True, foto_referencia=None,
               medida_referencia="", modelos_3d_aproximados=[BASE+"/modelos/"+lang.lower()+"/curva-270/"])
    doc = dict(idioma=lang, url=url, tipo="sob_encomenda", preco_sob_consulta=True,
               orientacao="Workshop", quantidade=1, itens=[row])
    return dict(itens=[br]), doc


class DesignSearch(unittest.TestCase):
    def test_auto(self):
        for term, key in (("暖炉", "ja"), ("Стул", "ru"), ("Curva dining table", "en"),
                          ("Esstisch Curva", "de"), ("Mesa Curva", "pt-BR")):
            self.assertEqual(language(term, None), key)
        self.assertEqual(language("S005", "de_CH"), "de-CH")
        self.assertRaises(ValueError, language, "S005", "../fr")

    def test_scripts(self):
        br, ja = sample()
        for term in ("ダイニング", "ダイニングテーブル", "Mesa Curva", "Ｓ００５", "#s005"):
            item, = custom(br, term, 0, "ja", lambda lang:ja)["referencias"]
            self.assertEqual(item["url_localizada"], ja["url"]+"#S005")
            self.assertTrue(item["capa_simulacao"])
            self.assertIsNone(item["foto_referencia"])
            self.assertIsNone(item["medida_referencia_localizada"])
        for term in ("タイニング", "暖炉", "Стул", "🪑", "###", "s00"):
            self.assertEqual(custom(br, term, 0, "ja", lambda lang:ja)["total"], 0)
        for term in ("mesa de jantar", "mesas de jantar", "mesa de jantar curva"):
            self.assertEqual(custom(br, term)["total"], 1)
        self.assertEqual(custom(br, "mesa de centro")["total"], 0)
        self.assertEqual(custom(br)["total"], 1)
        self.assertRaises(ValueError, custom, br, "a"*101)

    def test_ru(self):
        row = sample()[0]["itens"][0]
        local = {"nome":"Обеденный стол", "familia":"Обеденные столы"}
        for word in ("стол", "столы", "обеденные столы"):
            self.assertTrue(match(word, row, local))
        self.assertFalse(match("Стул", row, local))
        self.assertFalse(match("стол", row, {"nome":"Столешница", "familia":"Столешницы"}))

    def test_mismatch(self):
        for key, wrong in (("nome_pt", "Outro"), ("url", BASE+"/other"),
                           ("modelos_3d_aproximados", ["https://example.org"]),
                           ("simulacao", False), ("disponibilidade", "em_estoque")):
            br, doc = sample()
            doc["itens"][0][key] = wrong
            self.assertRaises(ValueError, custom, br, "S005", 0, "ja", lambda lang:doc)

    @unittest.skipUnless(importlib.util.find_spec("mcp"), "Requires MCP")
    def test_transports(self):
        from arbo_arch import server, remote
        br, doc = sample()
        with tempfile.TemporaryDirectory() as tmp, patch.object(remote, "ROOT", Path(tmp)):
            dest = Path(tmp)/"catalogo-ia"
            (dest/"colecoes").mkdir(parents=True)
            (dest/"sob-medida.json").write_text(json.dumps(br))
            (dest/"colecoes/made-to-order-ja.json").write_text(json.dumps(doc))
            with patch.object(server, "_read", side_effect={"custom":br,"custom:ja":doc}.__getitem__):
                self.assertEqual(remote.consultar_sob_medida("ダイニング"), server.consultar_sob_medida("ダイニング"))
                self.assertEqual(remote.consultar_sob_medida("S005"), server.consultar_sob_medida("S005"))
