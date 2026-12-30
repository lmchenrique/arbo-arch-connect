from unittest import TestCase
from arbo_arch.project import brief

BASE = 'https://img.arboreal.com.br/'


class Presentation(TestCase):
    def setUp(self):
        self.item = dict(sku='ABC', disponibilidade='em_estoque', foto_peca=BASE+'fabrica.jpg',
                         apresentacao=dict(ambiente=BASE+'sala.webp', estudio=BASE+'studio.webp',
                                           interno='privado'))

    def test_same_sku(self):
        b = brief(self.item)
        self.assertEqual(b['foto_peca'], BASE+'fabrica.jpg')
        self.assertEqual(b['apresentacao']['estudio'], BASE+'studio.webp')
        self.assertEqual(b['apresentacao']['ambiente'], BASE+'sala.webp')
        self.assertNotIn('interno', b['apresentacao'])

    def test_missing_or_archived(self):
        for v in [None, {}, dict(estudio=BASE+'studio.webp')]:
            self.assertNotIn('apresentacao', brief(dict(self.item, apresentacao=v)))
        self.assertNotIn('apresentacao', brief(dict(self.item, disponibilidade='indisponivel')))

    def test_unrelated_or_duplicate(self):
        for v in [None, [], 'https://example.org/mesa.webp', BASE+'a/../f.jpg',
                  BASE+'sala.webp', BASE+'fabrica.jpg']:
            self.item['apresentacao']['estudio'] = v
            self.assertNotIn('apresentacao', brief(self.item))
