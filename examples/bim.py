"""Match a verified BIM reference to separate Pix previews in Brazil. Read only."""
from argparse import ArgumentParser
import json
from math import isfinite
import re

from arbo_arch import Catalog
from arbo_arch.catalog import BASE
from arbo_arch.comparison import COMPARE
from arbo_arch.purchase import domestic
from urllib.request import Request, build_opener
from examples.cad import Direct

INDEX = 'https://img.arboreal.com.br/arbo-arch/bim-97-v1/catalogo-bim.json'


def read_index():
    request = Request(INDEX, headers={'Accept': 'application/json',
                      'User-Agent': 'ArboArchConnect/0.14 (+https://github.com/lmchenrique/arbo-arch-connect)'})
    with build_opener(Direct).open(request, timeout=20) as response:
        if response.status != 200 or response.url != INDEX:
            raise ValueError('Resposta inesperada ao consultar o índice BIM.')
        data = response.read(2_000_001)
        if not 0 < len(data) <= 2_000_000:
            raise ValueError('Tamanho inesperado do índice BIM.')
        return json.loads(data)


def valid(value):
    return type(value) in (int, float) and isfinite(value) and value > 0


def reference(code, models, index):
    model = models.get(code)
    if not model or not re.fullmatch('[a-z0-9-]{1,100}', code):
        raise ValueError('Confira o código do bloco.')
    matches = [m for m in index['modelos'] if m['id'] == code]
    if len(matches) != 1 or index.get('unidade') != 'mm' or index.get('formato') != 'IFC4':
        raise ValueError('Referência BIM ausente ou ambígua.')
    ref = matches[0]
    url = BASE + '/modelos/' + code + '/'
    if (ref.get('url') != url or model.get('url') != url or
            not (ref.get('ifc') or '').startswith(BASE + '/modelos/arquivos/') or
            model['arquivos'].get('ifc') != ref['ifc'] or
            not re.fullmatch('[0-9a-f]{64}', ref.get('sha256_ifc', '')) or
            len(ref['mm']) != 3 or not all(map(valid, ref['mm']))):
        raise ValueError('Confira o índice e a ficha da referência.')
    return model, ref


def options(code, models, index, products, *, length=None, width=None, budget=None, similar=False, alternatives=False):
    for number in (length, width, budget):
        if number is not None and not valid(number):
            raise ValueError('Use limites positivos e finitos.')
    code = code.lower()
    model, ref = reference(code, models, index)
    eligible = {code}
    if (similar or alternatives) and model.get('padrao') and model.get('tipo') and model.get('colecao') == 'fabrica':
        eligible.update(m['id'] for m in models.items.values() if all(
            m.get(k) == model[k] for k in ('tipo', 'padrao', 'colecao')))
    same_pattern = eligible.copy()
    if alternatives and model.get('tipo') == 'MJ' and model.get('colecao') == 'fabrica':
        eligible.update(m['id'] for m in models.items.values()
                        if m.get('tipo') == 'MJ' and m.get('colecao') == 'fabrica')
    choices = []
    for item in products.items.values():
        link = item.get('modelo_id')
        if (link not in eligible or item.get('tipo_vinculo') != 'referencia'
                or item.get('modelo_url') != BASE + '/modelos/' + link + '/'
                or item.get('disponibilidade') != 'em_estoque' or item.get('canal_compra') != 'site'
                or item.get('compra_online') is not True or item.get('revisao_dimensional')
                or item.get('pendencia_medidas') or item.get('inclui_base') is False):
            continue
        quote = domestic(products, [item['sku']])
        row = quote['itens'][0]
        dims = row['medidas_peca_cm']
        a, b = dims['comprimento'], dims['largura']
        if not valid(a) or not valid(b) or any(limit is not None and value > limit for value, limit
                in ((a, length), (b, width), (row['preco_brl'], budget))):
            continue
        delta = [round(a*10 - ref['mm'][0], 2), round(b*10 - ref['mm'][1], 2)]
        choices.append(dict(row, modelo_id=link, outra_referencia=link != code,
                            mesmo_padrao=link in same_pattern, nome=item['nome'],
                            confirmar_altura=dims['altura'] is None, confirmar_base=item.get('inclui_base') is not True,
                            referencia_da_peca=item['modelo_url'],
                            foto=item['foto_peca'], diferenca_comprimento_largura_mm=delta,
                            previa_individual=quote['url_previa']))
    choices.sort(key=lambda r: (r['outra_referencia'], not r['mesmo_padrao'], sum(map(abs, r['diferenca_comprimento_largura_mm'])),
                                r['preco_brl'], r['sku']))
    best = choices[:3]
    return dict(referencia={k:ref[k] for k in ('id','url','mm','ifc','sha256_ifc')},
                estoque_em=products.timestamp, alternativas=best, encontradas=len(choices),
                comparar=COMPARE + ','.join(r['sku'] for r in best) if len(best)>1 else None,
                aviso='Pix no Brasil por peça, sem frete ou montagem. Confirme altura, largura máxima, pés e circulação. '
                      'O IFC representa o modelo. Confira as fotos e medidas de cada peça antes de comprar.',
                proximo_passo=('Confira cada prévia separadamente.' if best else
                               'Consulte a equipe sobre produção sob medida e preço.'),
                sob_medida=BASE+'/sob-medida')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('id')
    parser.add_argument('--comprimento-cm', type=float)
    parser.add_argument('--largura-cm', type=float)
    parser.add_argument('--teto-brl', type=float)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--mesmo-padrao', action='store_true')
    scope.add_argument('--outras-mesas', action='store_true')
    args = parser.parse_args()
    result = options(args.id, Catalog.load('models'), read_index(),
                     Catalog.load(), length=args.comprimento_cm, width=args.largura_cm,
                     budget=args.teto_brl, similar=args.mesmo_padrao, alternatives=args.outras_mesas)
    print(json.dumps(result, ensure_ascii=False, indent=2))
