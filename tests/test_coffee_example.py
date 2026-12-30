from datetime import datetime, UTC
import unittest

from arbo_arch import Catalog
from examples.coffee import choose
from test_quote import item
from test_sdk import FEED


class Coffee(unittest.TestCase):
    def setUp(self):
        now = datetime.now(UTC)
        self.table = item("DEMO1", categoria="Mesa de Centro", perfil_largura_cm={"maior":110})
        self.ref = dict(sku="DEMO1", retangulo_maximo_cm=[240,110])
        self.guide = dict(colecao="coffee-tables", criterios_encaixe={}, itens=[self.ref])
        self.book = dict(versao=1, gerado_em=now.isoformat(), referencia_brasil_centavos={"DEMO1":100000},
                         moedas={"EUR":dict(data=now.date().isoformat(), casas=2, precos={"DEMO1":27505})})

    def options(self, **changes):
        params = dict(span=240, depth=225, sofa_gap=35, aisle=80, currency="EUR", lang="fr")
        products = Catalog(dict(FEED, gerado_em=self.book["gerado_em"], itens=[self.table]))
        return choose(products, self.book, self.guide, **dict(params,**changes))["options"]

    def test_rectangle(self):
        row, = self.options(budget=275.05)
        self.assertEqual((row["rotation_deg"], row["opposite_clear_cm"]), (0,80))
        self.assertIn("/fr/p/DEMO1/?moeda=EUR",row["listing"])
        self.assertFalse(self.options(span=239.99))
        self.assertFalse(self.options(depth=224.99))
        self.assertFalse(self.options(budget=275.04))
        other, = self.options(span=110, depth=355)
        self.assertEqual(other["rotation_deg"],90)
        self.assertEqual(other["footprint_cm"],[110,240])
        self.assertTrue(self.options(sofa_gap=0,aisle=0,depth=110))

    def test_changed_stock_or_measurements(self):
        self.ref["retangulo_maximo_cm"]=[240,100]
        self.assertFalse(self.options())
        self.ref["retangulo_maximo_cm"]=[240,110]
        self.table["pendencia_medidas"]=True
        self.assertFalse(self.options())
        self.table["pendencia_medidas"]=False
        self.table["disponibilidade"]="indisponivel"
        self.assertFalse(self.options())

    def test_bad_space(self):
        for params in [dict(sofa_gap=-1),dict(aisle=float("nan")),dict(depth=115),dict(span=True)]:
            with self.assertRaises(ValueError):
                self.options(**params)
