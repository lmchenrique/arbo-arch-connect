"""Local room filtering with fictional products and rates."""
from datetime import datetime, UTC
import unittest

from arbo_arch import Catalog, FeedError
from examples.dining import choose
from test_quote import item
from test_sdk import FEED


class Dining(unittest.TestCase):
    def setUp(self):
        now = datetime.now(UTC)
        self.stamp = now.isoformat()
        layout = dict(por_lateral=3, por_cabeceira=1, cm_por_cadeira=60)
        stats = dict(estimativa=True, sem_bracos=8, com_bracos=6, distribuicao=dict(
            sem_bracos=layout, com_bracos=dict(por_lateral=2, por_cabeceira=1, cm_por_cadeira=70)))
        self.table = item("DEMO1", categoria="Mesa de Jantar", lugares_estimados=stats,
                          perfil_largura_cm={"maior":120}, inclui_base=True)
        self.guide = dict(colecao="dining-tables", exemplos_por_lugares=[dict(
            sku="DEMO1", lugares=8, mesa_cm=[240,120], fichas=self.table["fichas_por_idioma"], **layout)])
        self.book = dict(versao=1, gerado_em=self.stamp, referencia_brasil_centavos={"DEMO1":100000},
                         moedas={"EUR":dict(data=now.date().isoformat(), casas=2, precos={"DEMO1":27505})})

    def options(self, **changes):
        params = dict(room=[300,420], seats=8, budget=275.05, currency="EUR", lang="fr")
        products = Catalog(dict(FEED, gerado_em=self.stamp, itens=[self.table]))
        return choose(products, self.book, self.guide, **dict(params,**changes))["options"]

    def test_limits_and_rotation(self):
        row, = self.options()
        self.assertEqual(row["rotation_deg"],90)
        self.assertEqual(row["gaps_cm"],[90,90])
        self.assertTrue(row["guide_example"])
        self.assertIn("/fr/p/DEMO1/?moeda=EUR",row["listing"])
        self.assertEqual(row["price"],275.05)
        self.assertFalse(self.options(room=[299,420]))
        self.assertFalse(self.options(budget=275.04))
        self.assertFalse(self.options(arms=True))
        chair, = self.options(arms=True,seats=6)
        self.assertFalse(chair["guide_example"])
        self.assertEqual(chair["per_side"],2)

    def test_guide_is_not_an_offer(self):
        self.guide["exemplos_por_lugares"][0]["mesa_cm"]=[240,100]
        self.assertFalse(self.options()[0]["guide_example"])
        self.table["disponibilidade"]="indisponivel"
        self.assertFalse(self.options())

    def test_rates_and_dimensions(self):
        with self.assertRaises(ValueError):
            self.options(room=[float("nan"),400])
        self.book["gerado_em"]="2020-01-01T00:00:00Z"
        with self.assertRaises(FeedError):
            self.options()

    def test_qualifying_table_after_first_page(self):
        rows = []
        for n in range(41):
            code = f"T{n:03}"
            self.book["referencia_brasil_centavos"][code] = 100000
            self.book["moedas"]["EUR"]["precos"][code] = 25000
            rows.append(item(code, categoria="Mesa de Jantar", lugares_estimados=self.table["lugares_estimados"],
                             medidas_cm={"comprimento":240,"largura":150 if n < 40 else 110}))
        result = choose(Catalog(dict(FEED, gerado_em=self.stamp, itens=rows)), self.book, self.guide,
                        room=[300,420], seats=8, budget=300, currency="EUR", lang="en")
        self.assertEqual([r["sku"] for r in result["options"]],["T040"])
