"""Synthetic room cases. The catalogue and model must belong to the same refresh."""
import unittest
from arbo_arch.catalog import BASE, Catalog, FeedError
from arbo_arch.composition import compose


def sample():
    stock,models=[],[]
    for sku,cat,kind,l,w,ref,cost,wood in [
        ("D01","Mesa de Jantar","MJ",200,95,105,2000.10,"Ipê"),
        ("A01","Aparador","AP",140,35,32,900.05,"Ipê"),
        ("A02","Aparador","AP",130,35,32,700,"Pequiá"),
    ]:
        code=sku.lower()
        dims=dict(comprimento=l,largura=w,altura=78)
        block=dict(dims,largura=ref)
        files={"glb":BASE+"/modelos/arquivos/models/"+code+".glb"}
        models.append(dict(id=code,tipo=kind,medidas_cm=block,url=BASE+"/modelos/"+code+"/",
                           arquivos=files,padrao="demo"))
        stock.append(dict(sku=sku,categoria=cat,nome=cat,modelo_id=code,tipo_vinculo="referencia",
            medidas_cm=dims,medidas_referencia_cm=block,preco_brl=cost,especie=wood,acabamento="Óleo natural",
            url=BASE+"/loja/"+sku,foto_peca=BASE+"/demo.jpg",arquivos=files,disponibilidade="em_estoque"))
    def feed(rows):
        return dict(versao=1,gerado_em="2026-01-01T00:00:00Z",itens=rows,moeda="BRL")
    return Catalog(feed(stock)),Catalog(feed(models),"models")


class Composition(unittest.TestCase):
    def setUp(self):
        self.p,self.m=sample()

    def calc(self,*args,**kwargs):
        return compose(self.p,self.m,"jantar",*args,**kwargs)

    def test_equality_budget_rotation_shared_clearance(self):
        # max 105 + max 35 + 3 x 75 + 2 x 15 = 395, width 200 + 2 x (15 + 75) = 380
        d=self.calc(380,395,75,2900.15,15)
        self.assertEqual(d["total"],2)
        opt=d["opcoes"][0]
        self.assertEqual(opt["subtotal_brl"],2900.15)
        self.assertEqual(opt["intervalo_cm"],75)
        self.assertEqual(opt["saldo_brl"],0)
        self.assertEqual(opt["pecas"][0]["contorno_cm"],[200,105])
        self.assertTrue(opt["previa"].endswith("#v1=jantar,380,395,75,15,combinado,D01,d01,A01,a01"))
        self.assertEqual(opt['orcamento_projeto'], BASE + "/catalogo-ia/orcamento/#pecas=D01,A01&scene=" +
                         opt['previa'].split('#v1=')[1])
        self.assertNotIn('2900',opt['orcamento_projeto'])
        self.assertEqual(self.calc(395,380,75,2900.15,15)["opcoes"][0]["rotacao_conjunto"],90)
        self.assertEqual(self.calc(380,394,75,2900.15,15)["total"],0)
        self.assertEqual(self.calc(379,395,75,2900.15,15)["total"],0)
        self.assertEqual(self.calc(380,395,75,2900.14,15)["total"],1)
        self.assertEqual(self.calc(380,395,75,2900.15,15,"economia")["opcoes"][0]["saldo_brl"],200.05)

    def test_absent_not_offered(self):
        for field,v in (("disponibilidade","vendida"),("pendencia_medidas","lacuna"),("foto_peca",None),
                        ("inclui_base",False),("modelo_id","../d01"),("medidas_cm",{}),("preco_brl",0)):
            self.p,self.m=sample()
            self.p.get("D01")[field]=v
            self.assertEqual(self.calc(500,500,75,4000)["total"],0)
        self.p,self.m=sample()
        self.m.get("d01")["arquivos"]["glb"]="https://other.example/a.glb"
        self.assertEqual(self.calc(500,500,75,4000)["total"],0)

    def test_parameters_and_refresh(self):
        for invalid in [(True,450,50,15000),(500,450,-1,10000),(500,450,70,float('inf'))]:
            self.assertRaises(ValueError,self.calc,*invalid)
        self.assertRaises(ValueError,compose,self.p,self.m,"estar",500,450,80,15000,10)
        self.m.timestamp="another"
        self.assertRaises(FeedError,self.calc,500,450,70,10000)

    def test_planner_locales(self):
        other = self.calc(380, 395, 75, 2900.15, 15)["opcoes"][0]
        fragment = other["previa"].split("#")[1]
        for lang in ["pt-BR", "en", "es", "de", "de-AT", "de-CH", "fr", "ru", "nl", "da", "ja"]:
            with self.subTest(lang=lang):
                suffix = "" if lang == "pt-BR" else lang.lower() + "/"
                link = BASE + "/modelos/composicao/" + suffix
                data = self.calc(380, 395, 75, 2900.15, 15, idioma=lang)
                self.assertEqual(data["idioma"], lang)
                self.assertEqual(data["planejador"], link)
                self.assertEqual(data["opcoes"][0]["previa"], link + "#" + fragment)
                self.assertEqual(data["opcoes"][0]["subtotal_brl"], other["subtotal_brl"])
                self.assertEqual(self.calc(100, 100, 75, 1, idioma=lang)["planejador"], link)
        self.assertEqual(self.calc(380, 395, 75, 2900.15, 15, idioma="EN-us")["idioma"], "en")
        self.assertRaises(ValueError, self.calc, 380, 395, 75, 2900.15, 15, idioma="../en")
