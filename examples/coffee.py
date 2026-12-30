"""Check individual coffee tables against a sofa, opposite aisle and export budget."""
from argparse import ArgumentParser
import json
import math

from arbo_arch import Catalog
from arbo_arch.catalog import BASE, _positive, _read
from arbo_arch.export_search import get_export, with_sofa
from arbo_arch.coffee import footprint, place
from arbo_arch.export_prices import ExportPrices
from examples.cad import fetch
from examples.export import LANGUAGES

GUIDE = BASE + "/catalogo-ia/colecoes/coffee-tables.json"


def choose(products, prices, guide, *, span, depth, sofa_gap, aisle, currency, budget=None, lang="en"):
    """The clear span excludes side aisles. Compare one table at a time, in centimetres."""
    if (lang not in LANGUAGES[1:] or not all(_positive(x) for x in (span, depth))
            or not all(type(x) in (float, int) and math.isfinite(x) and 0 <= x <= 10000
                       for x in (span, depth, sofa_gap, aisle)) or depth <= sofa_gap + aisle):
        raise ValueError("Check the clear span, total depth, both gaps and language.")
    if guide.get("colecao") != "coffee-tables" or "criterios_encaixe" not in guide:
        raise ValueError("Expected the current coffee-table collection.")
    rates = ExportPrices(prices, currency, products.timestamp)
    cap = rates.budget(budget) if budget is not None else None
    result, seen = [], set()
    for ref in guide["itens"]:
        sku = ref["sku"]
        if sku in seen or ref.get("confirmar_medidas"):
            continue
        seen.add(sku)
        item = products.get(sku)
        size = footprint(item)
        layout = place(size, span, depth, sofa_gap, aisle)
        if not layout or size != ref.get("retangulo_maximo_cm") or not _positive(item.get("preco_brl")):
            continue
        if cap is not None and rates.amount(item) > cap:
            continue
        row = get_export(products, prices, currency, sku, lang)["item"]
        if row:
            result.append(dict(sku=sku, rotation_deg=layout["rotacao_graus"],
                               footprint_cm=[layout["paralelo_sofa_cm"], layout["perpendicular_sofa_cm"]],
                               opposite_clear_cm=layout["passagem_oposta_real_cm"],
                               price=row["preco"], currency=row["moeda"], listing=row["url"],
                               preview=row["url_previa"], photo=row.get("foto_peca"),
                               scene=with_sofa(row, span, depth, sofa_gap, aisle),
                               reference_model=row.get("modelo_url_localizada"),
                               link_type=row.get("tipo_vinculo")))
    result.sort(key=lambda row: (-products.get(row["sku"])["medidas_cm"]["comprimento"], row["sku"]))
    return dict(as_of=products.timestamp, guide=GUIDE, count=len(result), options=result,
                terms="Individual estimates. Check reach, doors and corners. Packing, freight and taxes excluded.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("span", "depth", "sofa-gap", "aisle"):
        parser.add_argument("--" + name, type=float, required=True, metavar="CM")
    parser.add_argument("--currency", required=True)
    parser.add_argument("--lang", choices=LANGUAGES[1:], default="en")
    parser.add_argument("--budget", type=float)
    args = parser.parse_args()
    result = choose(Catalog.load(), _read("export"), json.loads(fetch(GUIDE, 2000000)), **vars(args))
    print(json.dumps(result, indent=2, ensure_ascii=False))
