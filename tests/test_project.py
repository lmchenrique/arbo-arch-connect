import unittest

from test_sdk import FEED, ITEM

from arbo_arch import Catalog
from arbo_arch.project import select


class Project(unittest.TestCase):
    def test_cad_units_and_different_thickness(self):
        units = {"dwg": "mm", "dwg_3d": "mm", "glb": "m"}
        piece = dict(ITEM, espessura_cm=6, espessura_referencia_cm=8, unidades_arquivos=units)
        for lang in ("pt-BR", "en", "de-CH"):
            result = select(Catalog(dict(FEED, itens=[piece])), "DEMO1",
                            440, 300, 100, 1000, idioma=lang)
            row = result["itens"][0]
            self.assertEqual(row["unidades_arquivos"], units)
            self.assertEqual((row["espessura_cm"], row["espessura_referencia_cm"]), (6, 8))
        old = select(Catalog(FEED), "mesa", 440, 300, 100, 1000)["itens"][0]
        self.assertNotIn("unidades_arquivos", old)

    def test_bounds(self):
        for text in ("mesa", "Mesas de madeira maciça", "table", "DEMO1"):
            r = select(Catalog(FEED), text, 440, 300, 100, 1000)
            self.assertEqual([x["sku"] for x in r["itens"]], ["DEMO1"])
            self.assertEqual(r["itens"][0]["tipo_vinculo"], "referencia")
        for dims in [
            (439, 300, 100, 1000),
            (440, 299, 100, 1000),
            (440, 300, 100, 999),
        ]:
            self.assertFalse(select(Catalog(FEED), "mesa", *dims)["total"])
        self.assertFalse(
            select(Catalog(FEED), "mesa de centro", 440, 300, 100, 1000)["total"]
        )

    def test_separate_tabletop(self):
        top=dict(ITEM, nome="Tampo de Madeira", categoria="Tampo de Madeira", inclui_base=False,
                 espessura_cm=4.5, medidas_cm=dict(comprimento=230, largura=40, altura=None))
        c=Catalog(dict(FEED,itens=[top]))
        for text in ["mesa","mesa de jantar","dining table","table à manger","Esstisch"]:
            self.assertEqual(select(c, text, 440, 300, 100, 1000)["total"],0)
        for text in ["Tampo de Madeira","Tabletop","Tablero de mesa","Tischplatte","Plateau de table",
                     "Столешница","Tafelblad","Bordplade","テーブル天板"]:
            result=select(c, text, 440, 300, 100, 1000)
            self.assertIn("sem base",result["aviso"])
            item=result["itens"][0]
            self.assertIs(item["inclui_base"],False)
            self.assertEqual(item["espessura_cm"],4.5)
            self.assertIsNone(item["medidas_cm"]["altura"])

    def test_rotation(self):
        r = select(Catalog(FEED), "mesa", 300, 440, 100, 1000)
        self.assertEqual(
            [x["cabe"] for x in r["itens"][0]["encaixe"]["opcoes"]], [False, True]
        )

    def test_validation(self):
        for v in (0, -1, float("nan"), float("inf"), None, True):
            self.assertRaises(
                ValueError, select, Catalog(FEED), "mesa", 300, 440, v, 1000
            )
        for v in ("", "madeira", "x" * 151):
            self.assertRaises(ValueError, select, Catalog(FEED), v, 440, 300, 100, 1000)

    def test_rank_all_pages(self):
        items = [dict(ITEM, sku=str(n), preco_brl=1000 - n) for n in range(90)]
        items.extend(
            [dict(ITEM, sku="NO", preco_brl=None), dict(ITEM, sku="NO2", medidas_cm={})]
        )
        r = select(Catalog(dict(FEED, itens=items)), "mesa", 440, 300, 100, 1000, 1)
        self.assertEqual(r["total"], 90)
        self.assertEqual(r["itens"][0]["sku"], "89")
