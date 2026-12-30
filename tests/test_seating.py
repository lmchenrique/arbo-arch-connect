import importlib.util
import unittest
from unittest.mock import patch
from arbo_arch.catalog import Catalog

def items():
    base=dict(categoria="Mesa de Jantar",disponibilidade="em_estoque",medidas_cm={"comprimento":220,"largura":100},
              lugares_estimados={"sem_bracos":8,"com_bracos":6,"estimativa":True})
    more=[{},dict(categoria="Tampo de Madeira"),dict(inclui_base=False),dict(revisao_dimensional=True),
          dict(pendencia_medidas=True),dict(lugares_estimados=None),dict(disponibilidade="indisponivel"),
          dict(lugares_estimados=dict(estimativa=True,sem_bracos="8")),dict(disponibilidade="sob_consulta")]
    return dict(versao=1,moeda="BRL",itens=[dict({**base,**v},sku=f"E{n}") for n,v in enumerate(more)])

class TestSeating(unittest.TestCase):
    def test_criteria(self):
        c=Catalog(items())
        self.assertEqual(c.search(lugares_min=8)["total"],1)
        self.assertEqual(c.search(lugares_min=8,com_bracos=True)["total"],0)
        self.assertEqual(c.search(lugares_min=6,com_bracos=True,max_length_cm=220,max_width_cm=100)["total"],1)
        self.assertEqual(c.search(lugares_min=6,max_width_cm=99)["total"],0)
        for v in (True,0,-1,"6",1.5,101):
            with self.assertRaises(ValueError): c.search(lugares_min=v)
        with self.assertRaises(ValueError): c.search(com_bracos=True)

    @unittest.skipUnless(importlib.util.find_spec("mcp"), "Install the mcp extra")
    def test_transports(self):
        from arbo_arch import server,remote
        with patch('arbo_arch.remote.snapshot',return_value=Catalog(items())),patch('arbo_arch.catalog._read',return_value=items()):
            for transport in (server,remote):
                result=transport.buscar_pecas(lugares_min=8)
                self.assertEqual(result["total"],1)
                self.assertEqual(result["itens"][0]["lugares_estimados"]["sem_bracos"],8)
                self.assertEqual(transport.buscar_pecas(lugares_min=8,com_bracos=True)["total"],0)
