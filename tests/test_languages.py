"""Synthetic fixtures. No live requests or identifiers."""

import unittest

from test_sdk import FEED, ITEM

from arbo_arch import Catalog
from arbo_arch.languages import LEX, localize, parse
from arbo_arch.project import select

DINING = dict(
    ITEM,
    categoria="Mesa de Jantar",
    acabamento="Óleo natural",
    fichas_por_idioma={
        "fr": "https://www.arboreal.com.br/internacional/fr/p/DEMO1/",
        "en": "https://example.org/internacional/en/p/DEMO1/",
        "ja": "https://www.arboreal.com.br/internacional/ja/p/DEMO2/",
    },
)
C = Catalog(
    dict(
        FEED,
        itens=[
            DINING,
            dict(
                ITEM, categoria="Mesa de Centro", sku="ABC12345", acabamento="Ebanizado"
            ),
        ],
    )
)


class Languages(unittest.TestCase):
    def test_all_categories_and_finishes(self):
        for lang, d in LEX.items():
            for text, code in d["tipo"].items():
                with self.subTest(lang=lang, text=text):
                    q = parse(text, lang)
                    self.assertEqual(q.categories, {code})
                    self.assertFalse(q.terms)
            for code, text in d["acabamentos"].items():
                q = parse(text, lang)
                self.assertEqual(q.finishes, {code})
                self.assertFalse(q.terms)

    def test_short_phrases(self):
        for lang, t in zip(
            LEX,
            [
                "mesa de jantar",
                "solid wood dining table",
                "mesa de comedor de madera maciza",
                "Esstisch aus Massivholz",
                "Esstisch",
                "Esstisch aus Holz",
                "table à manger en bois massif",
                "обеденный стол из массива дерева",
                "massief houten eettafel",
                "spisebord i massivt træ",
                "無垢材のダイニングテーブル",
            ],
            strict=True,
        ):
            for option in [None, lang]:
                with self.subTest(q=t, locale=option):
                    self.assertEqual(C.search(t, idioma=option)["total"], 1)
                    p = select(C, t, 440, 330, 95, 1000, idioma=option)
                    self.assertEqual(p["itens"][0]["sku"], "DEMO1")
                    self.assertEqual(
                        select(C, t, 440, 330, 95, 999, idioma=option)["total"], 0
                    )
                    self.assertEqual(
                        select(C, t, 400, 330, 95, 1000, idioma=option)["total"], 0
                    )

    def test_region(self):
        for lang, t, k in [
            ("de", "Bank", "BA"),
            ("nl", "Bank", "SO"),
            ("de_at", "Sessel", "CD"),
            ("de", "Sessel", "PO"),
        ]:
            self.assertEqual(parse(t, lang).categories, {k})
        with self.assertRaises(ValueError):
            C.search("bench", idioma="xx")

    def test_material(self):
        self.assertEqual(
            C.search("mesas de jantar de Pequia com óleo natural")["total"], 1
        )
        self.assertEqual(
            C.search("mesas de jantar com acabamento desconhecido")["total"], 0
        )
        self.assertEqual(C.search("coffee table Pequiá")["total"], 1)
        self.assertEqual(C.search("mesa de jantar ebanizado")["total"], 0)

    def test_unknown(self):
        for query in (
            "Бананы",
            "バナナ",
            "木製",
            "???",
            "abc1234",
            "demo-24",
            "無垢材の家具zz",
        ):
            self.assertEqual(C.search(query)["total"], 0, query)
        self.assertEqual(C.search("abc12345")["total"], 1)
        self.assertEqual(C.search("demo-240")["total"], 2)
        self.assertEqual(C.search("")["total"], 2)
        with self.assertRaises(ValueError):
            select(C, "", 440, 330, 95, 1000)

    def test_published_url_only(self):
        self.assertEqual(
            C.search("Table à manger", idioma="fr-FR")["itens"][0]["url_localizada"],
            DINING["fichas_por_idioma"]["fr"],
        )
        for lang in ["en", "ja", "de-CH"]:
            self.assertEqual(localize(DINING, lang)["url_localizada"], DINING["url"])
        self.assertIsNone(localize(dict(DINING, url=None), "en")["url_localizada"])
        self.assertNotIn("url_localizada", DINING)

    def test_models(self):
        m = Catalog(
            {
                "versao": 1,
                "itens": [
                    {"id": "mj-240", "tipo": "MJ", "nome": "Mesa de Jantar"},
                    {"id": "mj-2400", "tipo": "MJ", "nome": "Mesa de Jantar"},
                ],
            },
            "models",
        )
        self.assertEqual(m.search("mj-240")["total"], 1)
        self.assertEqual(m.search("Обеденный стол")["total"], 2)


class BlockLinks(unittest.TestCase):
    def test_stock_and_reference(self):
        base = 'https://www.arboreal.com.br/modelos/'
        pt = base + 'mj-240/'
        ch = base + 'de-ch/mj-240/'
        pages = {'de-CH': ch}
        sample = dict(id='mj-240', url=pt, paginas_por_idioma=pages)
        stock = dict(DINING, modelo_url=pt, modelo_id='mj-240',
                     modelos_por_idioma=pages, tipo_vinculo='referencia')
        for obj in (sample, stock):
            self.assertEqual(localize(obj, 'de-CH')['modelo_url_localizada'], ch)
            self.assertEqual(localize(obj, 'fr')['idioma_modelo'], 'pt-BR')
            self.assertNotIn('idioma_modelo', obj)
        for invalid in ('https://example.org', ch + '?id=1', ch.replace('240', '250')):
            pages['de-CH'] = invalid
            self.assertEqual(localize(stock, 'de-CH')['modelo_url_localizada'], pt)
        self.assertNotIn('idioma_modelo', localize(dict(stock, tipo_vinculo=None), 'en'))
        self.assertNotIn('idioma_modelo', localize(dict(sample, id='../foo'), 'en'))
