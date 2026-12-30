"""Controlled prices. No ERP or live tariff calls."""
import importlib.util
import json
import unittest
from datetime import datetime, UTC, timedelta
from unittest.mock import patch

from arbo_arch import Catalog, FeedError
from test_quote import item
from test_sdk import FEED


@unittest.skipUnless(importlib.util.find_spec("mcp"), "Install MCP")
class ExportSearch(unittest.TestCase):
    def setUp(self):
        from arbo_arch import server, remote
        self.clients = (remote, server)
        time = datetime.now(UTC)
        stamp = time.isoformat()
        self.book = dict(versao=1, gerado_em=stamp,
                         referencia_brasil_centavos=dict(A01=100000, A02=200000, A03=300000),
                         moedas={k: dict(data=time.date().isoformat(), casas=c,
                                         precos=dict(A01=30001, A02=30000, A03=20000))
                                 for k,c in [('EUR',2), ('JPY',0), ('KWD',3), ('BRL',2)]})
        def stock(n, **extra):
            return item('A0'+str(n), preco_brl=1000*n, condicao='Pix', compra_online=True,
                        canal_compra='site', peso_kg=185, frete_brl=750, **extra)
        self.products = Catalog(dict(FEED, gerado_em=stamp, itens=[
            stock(1), stock(4, disponibilidade='sob_consulta'),
            stock(2), stock(5, disponibilidade='indisponivel'), stock(3)]))
        self.readers = []
        for obj, key, value in [(remote, 'snapshot', self.products), (Catalog,'load',self.products),
                                (remote,'read_prices',self.book), (server,'_read',self.book)]:
            p = patch.object(obj, key, return_value=value)
            mock = p.start()
            self.addCleanup(p.stop)
            if value is self.book:
                self.readers.append(mock)

    def test_price_limit_before_page(self):
        for client in self.clients:
            options = dict(moeda_exportacao='eur', idioma='de', preco_max_exportacao=300,
                           somente_estoque=False, limite=1)
            for offset, code in enumerate(['A02','A03',None]):
                result = client.buscar_pecas(inicio=offset, **options)
                self.assertEqual(result['total'], 2)
                self.assertEqual(result['moeda'], 'EUR')
                self.assertEqual(result['mercado'], 'exportacao')
                if not code:
                    self.assertFalse(result['itens'])
                    continue
                row, = result['itens']
                self.assertEqual(row['sku'],code)
                self.assertEqual(row['preco'], 300 if code=='A02' else 200)
                self.assertIn('/de/p/'+code+'/?moeda=EUR',row['url'])
                self.assertIn('/de/?moeda=EUR#quote='+code+'&via=mcp', row['url_previa'])
                self.assertIn('peso_do_produto_acima_de_68_kg', row['conferencias_logistica'])
                for bad in ('Pix','preco_brl','compra_online','frete_brl','/loja/', 'subtotal'):
                    self.assertNotIn(bad, json.dumps(result))
            self.assertEqual(client.buscar_pecas(**dict(options, largura_max_cm=99))['total'],0)
            self.assertEqual(client.buscar_pecas(**dict(options, preco_max_exportacao=300.01))['total'],3)

    def test_lookup_and_currency_precision(self):
        for client in self.clients:
            for code, price in [('BRL',300),('JPY',30000),('KWD',30)]:
                res = client.consultar_peca('A02', moeda_exportacao=code)
                row = res['item']
                self.assertEqual((row['preco'], row['moeda']), (price, code))
                self.assertEqual(row['url'], row['url_previa'])
                self.assertNotIn('Pix',str(res))
                self.assertNotIn('preco_brl',str(res))
                self.assertEqual(client.buscar_pecas(moeda_exportacao=code,
                                 preco_max_exportacao=price)['total'], 2)
            for sku in ('A04', 'A05', 'A06'):
                res = client.consultar_peca(sku, moeda_exportacao='EUR')
                self.assertIsNone(res['item'])
                self.assertIn('Sem oferta',res['aviso'])
                self.assertNotIn('preco_brl',str(res))

    def test_reject_mixed_budgets(self):
        for client in self.clients:
            for opts in [dict(preco_max_exportacao=123), dict(preco_max_brl=300,moeda_exportacao='BRL'),
                         dict(moeda_exportacao='JPY',preco_max_exportacao=300.01),
                         dict(moeda_exportacao='EUR',preco_max_exportacao=0),
                         dict(moeda_exportacao='EUR',preco_max_exportacao=float('nan')),
                         dict(moeda_exportacao='ZZZ')]:
                with self.assertRaises((ValueError, FeedError)):
                    client.buscar_pecas(**opts)

    def test_domestic_no_export_lookup(self):
        for client in self.clients:
            self.assertEqual(client.buscar_pecas(preco_max_brl=2000)['total'],2)
            self.assertEqual(client.consultar_peca('A02')['item']['preco_brl'],2000)
        for read in self.readers:
            read.assert_not_called()

    def test_never_replace_missing_export_price_with_domestic(self):
        for client in self.clients:
            key = self.book['moedas']['EUR']['precos']
            old = key.pop('A02')
            with self.assertRaises(FeedError):
                client.buscar_pecas(moeda_exportacao='EUR')
            key['A02']=old
            with patch.dict(self.book, gerado_em=(datetime.now(UTC)-timedelta(days=1)).isoformat()):
                with self.assertRaises(FeedError):
                    client.consultar_peca('A01',moeda_exportacao='EUR')
