import unittest

from examples.custom import BASE, index_url, reconcile, search


def sample():
    base = BASE + "/internacional/ja/made-to-order/"
    item = dict(id="S005", url=base+"#S005", nome="ダイニングテーブル Curva", nome_pt="Mesa Curva",
                familia="テーブル", origem=BASE+"/sob-medida#S005", disponibilidade="sob_consulta",
                simulacao=True, imagem=BASE+"/inst/sob-medida/s005.webp", foto_referencia=None,
                modelos_3d_aproximados=[BASE+"/modelos/ja/curva-270/"], medida_referencia="")
    doc = dict(idioma="ja", url=base, quantidade=1, tipo="sob_encomenda", preco_sob_consulta=True,
               itens=[item], orientacao="Ask the workshop")
    reply = dict(preco_brl=None, referencias=[dict(id="S005", url=item["origem"], nome="Mesa Curva")])
    return doc, reply


class CustomExample(unittest.TestCase):
    def test_search(self):
        doc, _ = sample()
        for term in ["Ｓ００５", "テーブル", "mesa CURVA", "ダイニング"]:
            self.assertEqual(search(doc, "ja", term)["matches"][0]["id"], "S005")
        self.assertEqual(search(doc, "ja", "食器棚")["count"], 0)
        self.assertEqual(search(doc, "ja", "стол")["count"], 0)
        self.assertRaises(ValueError, index_url, "../en")
        self.assertRaises(ValueError, search, doc, "fr", "mesa")
        self.assertRaises(ValueError, search, doc, "ja", " ")
        doc.update(quantidade=2, itens=doc["itens"]*2)
        self.assertRaises(ValueError, search, doc, "ja", "mesa")

    def test_join(self):
        doc, reply = sample()
        r = reconcile(doc, "ja", "S005", reply)
        self.assertTrue(r["cover_is_illustration"])
        self.assertIsNone(r["reference_photo"])
        self.assertIsNone(r["reference_dimensions"])
        self.assertIsNone(r["price"])
        self.assertEqual(len(r["approximate_models"]), 1)
        reply["referencias"][0]["nome"] = "Outra peça"
        self.assertRaises(ValueError, reconcile, doc, "ja", "S005", reply)

    def test_invalid_sources(self):
        for key, val in (("url", "https://example.org"), ("imagem", "https://example.org"),
                         ("modelos_3d_aproximados", [BASE+"/modelos/en/test/"]),
                         ("disponibilidade", "em_estoque")):
            doc, reply = sample()
            doc["itens"][0][key] = val
            self.assertRaises(ValueError, reconcile, doc, "ja", "S005", reply)
        doc, reply = sample()
        reply["preco_brl"] = 42
        self.assertRaises(ValueError, reconcile, doc, "ja", "S005", reply)
