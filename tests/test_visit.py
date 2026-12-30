from datetime import UTC, datetime, timedelta
import importlib.util
import unittest
from unittest.mock import patch
from arbo_arch.visit import PAGE, visit
from arbo_arch import Catalog
from test_sdk import FEED, ITEM


def feed(delta=0, extra=None):
    t = datetime.now(UTC) + timedelta(minutes=delta)
    return Catalog(dict(FEED, gerado_em=t.isoformat(), itens=FEED['itens'] + (extra or [])))


class Visit(unittest.TestCase):
    def test_address(self):
        for target, place in (("loja", "Vila Leopoldina"), ("fabrica", "Indaiatuba")):
            data = visit(None, target)
            self.assertIn(place, data['localizacao'])
            self.assertEqual(data['url_visita'], PAGE+'#'+target)
            self.assertFalse(data['agendada'])
        self.assertIn('agendamento', data['orientacao'])

    def test_ten(self):
        codes = ['X'+str(i) for i in range(10)]
        catalog = feed(extra=[dict(ITEM, sku=k, url=ITEM['url'].replace('DEMO1', k)) for k in codes])
        data = visit(lambda: catalog, 'loja', codes)
        self.assertEqual(data['url_visita'], PAGE+'#loja?pecas='+','.join(codes))
        self.assertEqual(codes, [item['sku'] for item in data['itens']])
        self.assertNotIn('preco_brl', str(data))

    def test_locales(self):
        base = PAGE.removesuffix("/loja-conceito") + "/internacional/"
        for lang in ("en", "es", "de", "de-AT", "de-CH", "fr", "ru", "nl", "da", "ja"):
            with self.subTest(lang=lang):
                prefix = base + lang.lower() + "/"
                card = prefix + "p/X/"
                item = dict(ITEM, sku="X", url=ITEM["url"].replace("DEMO1", "X"),
                            fichas_por_idioma={lang:card})
                data = visit(lambda: feed(extra=[item]), "fabrica", ["X"], lang.lower())
                self.assertEqual(data["itens"][0]["url_localizada"], card)
                self.assertEqual(data["url_visita"], prefix + "visit/#fabrica?pecas=X")
                self.assertFalse(data["agendada"])
                item["fichas_por_idioma"][lang] = "https://example.org/"
                with self.assertRaises(ValueError):
                    visit(lambda: feed(extra=[item]), "loja", ["X"], lang)
        with self.assertRaises(ValueError):
            visit(None, "loja", None, "../../")
        self.assertEqual(visit(None, "loja", idioma="pt")["url_visita"], PAGE+"#loja")

    def test_invalid(self):
        for skus in (['DEMO1', 'DEMO2'], ['DEMO3'], ['demo1'], ['OOPS'], ['DEMO1', 'DEMO1'],
                     ['#loja'], ['DEMO1?'], ['A/B'], 'DEMO1', [4], ['X'+str(i) for i in range(11)]):
            with self.subTest(skus=skus), self.assertRaises(ValueError):
                visit(feed, 'loja', skus)
        with self.assertRaises(ValueError):
            visit(None, 'outro')
        for minutes in [-61, 3]:
            with self.assertRaises(ValueError):
                visit(lambda: feed(minutes), 'fabrica', ['DEMO1'])
        with self.assertRaises(ValueError):
            visit(lambda: feed(extra=[dict(ITEM, sku='ZZ', url='https://example.org')]), 'loja', ['ZZ'])


@unittest.skipUnless(importlib.util.find_spec('mcp'), 'Install MCP')
class Transports(unittest.IsolatedAsyncioTestCase):
    async def test_local_and_http(self):
        from arbo_arch import remote, server
        for mod, obj in ((remote, 'arbo_arch.remote.snapshot'), (server, 'arbo_arch.server.Catalog.load')):
            with patch(obj, return_value=feed()) as load:
                _, general = await mod.server.call_tool('preparar_visita', {'destino': 'fabrica'})
                self.assertFalse(general['agendada'])
                _, localized = await mod.server.call_tool('preparar_visita', {'destino':'loja','idioma':'ja'})
                self.assertTrue(localized['url_visita'].endswith('/ja/visit/#loja'))
                load.assert_not_called()
                _, data = await mod.server.call_tool('preparar_visita', {'destino':'loja', 'skus':['DEMO1']})
                self.assertEqual(data['url_visita'], PAGE+'#loja?pecas=DEMO1')
                load.assert_called_once()
