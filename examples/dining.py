"""Compare in-stock dining tables against a local room, chair type and export budget."""
from argparse import ArgumentParser
import json

from arbo_arch import Catalog, fit, scene_link
from arbo_arch.catalog import BASE, _positive, _read, max_width
from arbo_arch.export_search import search_export
from examples.cad import fetch
from examples.export import LANGUAGES

GUIDE = BASE + "/catalogo-ia/colecoes/dining-tables.json"


def choose(products, prices, guide, *, room, seats, budget, currency, gap=90, lang="en", arms=False):
    """The guide highlights an example. Recheck every candidate against the product snapshot."""
    if len(room) != 2 or not all(_positive(x) for x in (*room, gap)) or lang not in LANGUAGES[1:]:
        raise ValueError("Check room dimensions, clearance and international language.")
    if guide.get("colecao") != "dining-tables":
        raise ValueError("Expected the dining table collection.")
    examples = {x["sku"]: x for x in guide["exemplos_por_lugares"]}
    offset, matches = 0, []
    kind = "com_bracos" if arms else "sem_bracos"
    while True:
        page = search_export(products, prices, currency, max_export=budget, idioma=lang,
                             lugares_min=seats, com_bracos=arms, limit=40, offset=offset)
        for row in page["itens"]:
            stats = row.get("lugares_estimados") or {}
            layout = stats.get("distribuicao", {}).get(kind)
            if (not layout or row.get("imagem_representativa") or not row.get("foto_peca")
                    or row.get("inclui_base") is False or row.get("mesa_redonda")
                    or row["categoria"] != "Mesa de Jantar" or row["disponibilidade"] != "em_estoque"):
                continue
            count = stats[kind]
            if (count < seats or count != 2 * (layout["por_lateral"] + layout["por_cabeceira"])
                    or layout["cm_por_cadeira"] != (70 if arms else 60)):
                continue
            test = fit(row, *room, gap)
            if not test["cabe"]:
                continue
            best = max(test["opcoes"], key=lambda opt: min(opt["folga_por_lado_cm"]))
            sku = row["sku"]
            size = [row["medidas_cm"]["comprimento"], max_width(row)]
            ref = examples.get(sku, {})
            featured = (not arms and ref.get("lugares") == count and ref.get("mesa_cm") == size
                        and all(ref.get(k) == value for k, value in layout.items())
                        and ref.get("fichas", {}).get(lang) == row["url"].split("?")[0])
            matches.append(dict(sku=sku, guide_example=featured, estimated_seats=count,
                                per_side=layout["por_lateral"], per_end=layout["por_cabeceira"],
                                cm_per_chair=layout["cm_por_cadeira"], footprint_cm=size,
                                rotation_deg=best["rotacao_graus"], gaps_cm=best["folga_por_lado_cm"],
                                price=row["preco"], currency=row["moeda"], listing=row["url"],
                                photo=row["foto_peca"], preview=row["url_previa"], scene=scene_link(sku),
                                reference_model=row.get("modelo_url_localizada"), link_type=row.get("tipo_vinculo")))
        offset += len(page["itens"])
        if offset >= page["total"] or not page["itens"]:
            break
    matches.sort(key=lambda m: (m["estimated_seats"], -min(m["gaps_cm"]), m["price"], m["sku"]))
    return dict(as_of=products.timestamp, guide=GUIDE, count=len(matches), options=matches[:3],
                terms="Separate product estimates. Check base, chairs, door swings, circulation, packing, freight and taxes.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--room", type=float, nargs=2, required=True, metavar=("LENGTH_CM","WIDTH_CM"))
    parser.add_argument("--seats", type=int, required=True)
    parser.add_argument("--budget", type=float, required=True)
    parser.add_argument("--currency", required=True)
    parser.add_argument("--lang", choices=LANGUAGES[1:], default="en")
    parser.add_argument("--gap", type=float, default=90)
    parser.add_argument("--arms", action="store_true")
    args = parser.parse_args()
    result = choose(Catalog.load(), _read("export"), json.loads(fetch(GUIDE, 2000000)), **vars(args))
    print(json.dumps(result, indent=2, ensure_ascii=False))
