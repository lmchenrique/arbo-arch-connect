"""Shape is explicit in inventory. Keep illustration and seating separate."""
import unittest
from datetime import datetime, UTC
from unittest.mock import patch
from arbo_arch.catalog import Catalog
from arbo_arch.project import select
from arbo_arch.comparison import compare
from test_quote import item

TERMS = {
    'pt-BR': 'mesa de jantar redonda', 'en': 'round dining table',
    'fr': 'table de salle à manger ronde', 'es': 'mesa redonda de comedor',
    'de': 'runder Esstisch', 'de-AT': 'runder Esstisch', 'de-CH': 'runder Esstisch',
    'ru': 'круглый обеденный стол', 'nl': 'ronde eettafel',
    'da': 'rundt spisebord', 'ja': '円形ダイニングテーブル',
}


def snapshot():
    def table(sku, **changes):
        base = dict(nome='Mesa de Jantar com borda arredondada', categoria='Mesa de Jantar',
                    modelo_id='disco-180', medidas_cm=dict(comprimento=180, largura=180, altura=75),
                    perfil_largura_cm=dict(maior=180), preco_brl=14000, compra_online=True)
        return item(sku, **{**base, **changes})
    info = dict(estimativa=True, sem_bracos=8, com_bracos=7, diametro_cm=180,
                fonte='cadastro e inspeção', apoio_cadastrado='Pé em X', confirmar=['base'])
    a = table('A1', mesa_redonda=info)
    b = table('B2')
    return dict(versao=1,gerado_em=datetime.now(UTC).isoformat(),moeda='BRL',itens=[a,b])


class RoundTables(unittest.TestCase):
    def test_languages(self):
        c = Catalog(snapshot())
        for locale, term in TERMS.items():
            with self.subTest(locale=locale):
                matches = c.search(term, idioma=locale, lugares_min=8)
                self.assertEqual([r['sku'] for r in matches['itens']], ['A1'])
                self.assertEqual(c.search(term, idioma=locale)['total'],1)
        for term in ('mesa redonda', 'mesa circular', 'redonda', 'mesa redonda de madeira maciça'):
            self.assertEqual(c.search(term)['total'],1,term)
        self.assertEqual(c.search('borda arredondada')['total'],2)
        self.assertEqual(c.search('mesa de jantar')['total'],2)
        self.assertEqual(c.search(lugares_min=8)['total'],1)
        self.assertEqual(c.search('mesa redonda de teca')['total'],0)

    def test_inline_request(self):
        c = Catalog(snapshot())
        for text in ('mesa redonda para 8 pessoas','mesa de jantar redonda para oito lugares',
                     'round dining table for 8 people','mesa redonda de 8 lugares'):
            self.assertEqual(c.search(text)['total'],1,text)
        request = 'mesa redonda para oito cadeiras com braços'
        r = c.search(request)
        self.assertEqual(r['total'],0)
        self.assertEqual(r['diametro_teorico']['diametro_cm'],205)
        self.assertTrue(c.search(request,max_width_cm=200)['diametro_teorico']['excede_limites'])
        self.assertEqual(select(c,request,420,410,90,16000)['total'],0)
        with self.assertRaises(ValueError):
            c.search(request,lugares_min=6)
        self.assertEqual(c.search('mesa redonda para 9 pessoas')['total'],0)

    def test_limits(self):
        c = Catalog(snapshot())
        for extra in (dict(max_brl=13999),dict(max_width_cm=179),dict(max_length_cm=179),
                      dict(lugares_min=8,com_bracos=True)):
            self.assertEqual(c.search('mesa redonda',**extra)['total'],0)
        self.assertEqual(c.search('mesa redonda',max_brl=14000,max_width_cm=180,
                                  max_length_cm=180,lugares_min=7,com_bracos=True)['total'],1)
        for extra in (dict(inclui_base=False),dict(pendencia_medidas=True),
                      dict(medidas_cm=dict(comprimento=180,largura=179)),dict(disponibilidade='indisponivel'),
                      dict(revisao_dimensional=True),dict(perfil_largura_cm={'maior':200})):
            feed=snapshot()
            feed['itens'][0].update(extra)
            self.assertEqual(Catalog(feed).search('mesa redonda',lugares_min=8)['total'],0,extra)
        page = c.search('mesa redonda',lugares_min=8,offset=1)
        self.assertEqual(page['total'],1)
        self.assertEqual(page['itens'],[])
        self.assertNotIn('205', str(page))

    def test_project_compare(self):
        c=Catalog(snapshot())
        options=select(c,'round dining table',420,410,90,16000)
        self.assertEqual(options['total'],1)
        self.assertEqual(options['itens'][0]['mesa_redonda']['diametro_cm'],180)
        a,b=compare(c,['A1','B2'],'brasil',lugares_min=8,com_bracos=True)['itens']
        self.assertEqual(a['lugares_estimados'],7)
        self.assertNotIn('lateral',str(a['avisos']))
        self.assertIsNone(b['lugares_estimados'])

    def test_mcp(self):
        from arbo_arch import remote,server
        with patch('arbo_arch.remote.snapshot',return_value=Catalog(snapshot())),patch('arbo_arch.catalog._read',return_value=snapshot()):
            for t in (remote,server):
                ok=t.buscar_pecas('mesa de jantar redonda',lugares_min=8)
                self.assertEqual(ok['itens'][0]['mesa_redonda']['apoio_cadastrado'],'Pé em X')
                none=t.buscar_pecas('mesa de jantar redonda',lugares_min=8,com_bracos=True)
                self.assertIn('205',str(none))
                self.assertEqual(none['total'],0)
                self.assertNotIn('205', str(t.buscar_pecas('mesa de centro redonda',lugares_min=8,com_bracos=True)))
