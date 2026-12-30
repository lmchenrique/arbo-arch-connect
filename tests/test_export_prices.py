from datetime import datetime, UTC, timedelta
from unittest import TestCase

from arbo_arch.catalog import Catalog, FeedError
from arbo_arch.composition import compose
from arbo_arch.export_prices import ExportPrices
from arbo_arch.quote import preview
from test_composition import sample
from test_quote import item
from test_sdk import FEED


class PriceBook(TestCase):
    def setUp(self):
        self.now = datetime.now(UTC)
        self.stamp = self.now.isoformat()
        self.sku = item("DEMO1", preco_brl=23.65)
        self.doc = dict(versao=1, gerado_em=self.stamp,
                        referencia_brasil_centavos=dict(DEMO1=2365, DEMO2=26113, D01=200010, A01=90005, A02=70000),
                        moedas={k: dict(data=self.now.date().isoformat(), casas=c,
                                        precos=dict(DEMO1=123, DEMO2=234, D01=28700, A01=12007, A02=9101))
                                for k, c in [('JPY', 0), ('USD', 2), ('KWD', 3), ('BRL', 2)]})

    def prices(self, code='USD'):
        return ExportPrices(self.doc, code, self.stamp)

    def test_minor_units_and_fragment(self):
        products = Catalog(dict(FEED, gerado_em=self.stamp, itens=[self.sku, item('DEMO2', preco_brl=261.13)]))
        for c, amount in [('jpy', 357), ('USD', 3.57), ('BRL', 3.57), ('KWD', 0.357)]:
            res = self.prices(c).quote(preview(products, ['DEMO1', 'DEMO2'], 'ja', mcp=True))
            self.assertEqual(res['subtotal'], amount)
            self.assertNotIn('subtotal_brl', res)
            self.assertNotIn('preco_brl', res['itens'][0])
            self.assertTrue(res['url_previa'].endswith('?moeda='+c.upper()+'#quote=DEMO1,DEMO2&via=mcp'))
            self.assertFalse(res['exportacao']['frete_incluido'])
            self.assertFalse(res['exportacao']['prazo_confirmado'])

    def test_limits_and_bad_prices(self):
        for code in ('', 'US', 'EUR', 'CAD&x', None):
            with self.assertRaises(ValueError):
                self.prices(code)
        for amount in (0, -1, True, 0.4, 10**16, None):
            self.doc['moedas']['USD']['precos']['DEMO1'] = amount
            with self.assertRaises(FeedError):
                self.prices().amount(self.sku)
        for amount in (0, None, -1, 1.1, float('inf')):
            with self.assertRaises(ValueError):
                self.prices('JPY').budget(amount)

    def test_time_and_mismatch(self):
        with self.assertRaises(FeedError):
            self.prices().amount(dict(self.sku, preco_brl=999))
        with self.assertRaises(FeedError):
            ExportPrices(self.doc, 'USD', 'other')
        self.doc['moedas']['USD']['data'] = (self.now-timedelta(days=8)).date().isoformat()
        with self.assertRaises(FeedError):
            self.prices()
        for minutes in (-65, 10):
            stamp = (self.now+timedelta(minutes=minutes)).isoformat()
            with self.assertRaises(FeedError):
                ExportPrices(dict(self.doc, gerado_em=stamp), 'KWD', stamp)

    def test_budget_includes_export_prices_before_ranking(self):
        p, m = sample()
        p.timestamp = m.timestamp = self.stamp
        def room(budget, brl=None):
            return compose(p, m, "jantar", 380, 395, 75, brl, 15, prices=self.prices(), export_budget=budget)
        self.assertEqual(room(378)['total'], 0)
        one = room(378.01)['opcoes'][0]
        self.assertEqual(one['subtotal'], 378.01)
        self.assertEqual(one['saldo'], 0)
        self.assertNotIn('subtotal_brl',one)
        self.assertNotIn('preco_brl',one['pecas'][0])
        self.assertIn('/composicao/?moeda=USD#v1=',one['previa'])
        self.assertTrue(one['orcamento_projeto'].endswith(
            '/internacional/?moeda=USD#quote=D01,A02&via=mcp&scene='+one['previa'].split('#v1=')[1]))
        self.assertNotIn('378',one['orcamento_projeto'])
        self.assertEqual(room(407.07)['total'], 2)
        with self.assertRaises(ValueError):
            room(1000,1000)
        self.assertEqual(compose(p,m,"jantar",380,395,75,2900.15,15)['opcoes'][0]['subtotal_brl'],2900.15)
