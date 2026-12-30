from datetime import UTC, datetime, timedelta
from unittest import TestCase

from examples.bim import BASE, Catalog, options


class BIM(TestCase):
    def setUp(self):
        self.now = datetime.now(UTC)
        self.index = dict(unidade='mm', formato='IFC4', modelos=[])
        models = []
        for k, pattern, kind in [('a','first','MJ'), ('b','first','MJ'),
                                 ('c','second','MJ'), ('d','first','AP')]:
            url = BASE + '/modelos/' + k + '/'
            file = BASE + '/modelos/arquivos/ifc/' + k + '.ifc'
            models.append(dict(id=k, padrao=pattern, tipo=kind, colecao='fabrica',
                               url=url, arquivos={'ifc':file}))
            self.index['modelos'].append(dict(id=k, mm=[2400,1000,760], url=url,
                                              ifc=file, sha256_ifc='a'*64))
        self.models = Catalog(dict(versao=1, itens=models), 'models')

    def item(self, sku, code, **kwargs):
        data = dict(sku=sku, nome='Mesa', modelo_id=code, canal_compra='site',
                    tipo_vinculo='referencia', modelo_url=BASE+'/modelos/'+code+'/',
                    disponibilidade='em_estoque', compra_online=True, preco_brl=8000,
                    medidas_cm={'comprimento':240,'largura':96,'altura':75},
                    perfil_largura_cm={'maior':104}, foto_peca=BASE+'/foto.jpg',
                    fichas_por_idioma={'pt-BR':BASE+'/loja/'+sku})
        return {**data, **kwargs}

    def run_query(self, *items, **kwargs):
        products = Catalog(dict(versao=1, moeda='BRL', gerado_em=self.now.isoformat(), itens=list(items)))
        return options('A', self.models, self.index, products, **kwargs)

    def test_scope(self):
        items = [self.item(k.upper(),k) for k in 'dcba']
        for params, codes in [({},'A'), ({'similar':True},'AB'), ({'alternatives':True},'ABC')]:
            result = self.run_query(*items, **params)
            self.assertEqual([r['sku'] for r in result['alternativas']], list(codes))
            self.assertEqual(result['alternativas'][0]['diferenca_comprimento_largura_mm'], [0,40])
            self.assertNotIn('subtotal', result)
            self.assertTrue(result['alternativas'][0]['previa_individual'].endswith('#pecas=A'))
        self.assertTrue(result['comparar'].endswith('#comparar=A,B,C'))
        self.assertTrue(result['alternativas'][1]['outra_referencia'])
        self.assertFalse(result['alternativas'][2]['mesmo_padrao'])

    def test_limits(self):
        a = self.item('E1','a')
        for p in [dict(budget=7999), dict(length=239), dict(width=100)]:
            self.assertEqual(self.run_query(a, **p)['encontradas'], 0)
        self.assertEqual(self.run_query(a,width=104,budget=8000,length=240)['encontradas'],1)
        with self.assertRaises(ValueError):
            self.run_query(a,width=float('nan'))

    def test_unavailable(self):
        for field, value in [('inclui_base',False), ('pendencia_medidas',True),
                             ('disponibilidade','vendido'), ('compra_online',False),
                             ('revisao_dimensional',True), ('modelo_url', 'outro')]:
            result = self.run_query(self.item('E1','a', **{field:value}))
            self.assertFalse(result['alternativas'])
            self.assertIsNone(result['comparar'])
            self.assertIn('sob medida',result['proximo_passo'])

    def test_index(self):
        self.index['unidade'] = 'cm'
        with self.assertRaises(ValueError):
            self.run_query()
        self.index['unidade'] = 'mm'
        self.index['modelos'] *= 2
        with self.assertRaises(ValueError):
            self.run_query()

    def test_stale(self):
        self.now -= timedelta(hours=2)
        with self.assertRaises(ValueError):
            self.run_query(self.item('E1','a'))
