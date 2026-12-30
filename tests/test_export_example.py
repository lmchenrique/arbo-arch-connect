"""No MCP extra or network needed for the example's business rules."""
import unittest
from unittest.mock import AsyncMock

from examples.export import filters, shortlist


class ExportExample(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.opts = filters("eur", "600.50", 8, shape="round", lang="de")
        self.hit = dict(sku="DEMO1", preco=600.50, moeda="EUR", disponibilidade="em_estoque",
                        mesa_redonda={"sem_bracos":8,"com_bracos":7}, medidas_peca_cm={"largura":180},
                        conferencias_logistica=[], foto_peca="photo", url_previa="preview")
        self.page = dict(mercado="exportacao", moeda="EUR", gerado_em="cycle", total=1, itens=[self.hit])

    async def test_recheck(self):
        mock = AsyncMock(side_effect=[self.page, dict(gerado_em="cycle",item=self.hit)])
        result = await shortlist(mock, self.opts)
        self.assertEqual(result["alternatives"][0]["estimated_seats"],8)
        self.assertFalse(result["delivery_confirmed"])
        mock.assert_awaited_with("consultar_peca",dict(sku="DEMO1",idioma="de",moeda_exportacao="EUR"))

    async def test_avoid_partial_or_stale_recommendations(self):
        for state in [dict(item=None,gerado_em="cycle"), dict(item=self.hit,gerado_em="other"),
                      dict(item=dict(self.hit,preco=602),gerado_em="cycle")]:
            with self.assertRaises(ValueError):
                await shortlist(AsyncMock(side_effect=[self.page,state]), self.opts)
        for change in [dict(com_bracos=True),dict(preco_max_exportacao=600.49)]:
            with self.assertRaises(ValueError):
                await shortlist(AsyncMock(side_effect=[self.page,dict(gerado_em="cycle",item=self.hit)]),
                                dict(self.opts,**change))

    async def test_reference_is_not_an_offer(self):
        empty = dict(self.page, total=0, itens=[], diametro_teorico={"excede_limites":True})
        result = await shortlist(AsyncMock(return_value=empty),self.opts)
        self.assertEqual(result["alternatives"], [])
        self.assertNotIn("design_reference_only",result)
        for currency, budget in [("EU","300"),("USD","NaN"),("BRL","0"),("JPY","-1")]:
            with self.assertRaises(ValueError):
                filters(currency,budget,8)
