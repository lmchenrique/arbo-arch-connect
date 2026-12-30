"""Design brief with a fictitious room. Query products and resolve models independently."""
from arbo_arch import Catalog, fit, scene_link, FeedError
import json


def shortlist(products, models, length, width, gap, budget):
    offers = products.search("mesa", max_brl=budget, stock_only=True, limit=40)
    qualifying = []
    offset = 0
    while True:
        for item in offers["itens"]:
            test = fit(item, length, width, gap)
            if test["cabe"] is not True:
                continue
            model = models.get(item["modelo_id"]) if models and item.get("modelo_id") else None
            qualifying.append({
                "sku": item["sku"], "nome": item["nome"], "medidas_cm": item["medidas_cm"],
                "preco_brl": item["preco_brl"], "ficha": item["url"],
                "abrir_projeto": scene_link(item["sku"]), "encaixe": test,
                "modelo": model, "tipo_vinculo": item.get("tipo_vinculo")
            })
        offset += len(offers["itens"])
        if offset >= offers["total"]:
            break
        offers = products.search("mesa", max_brl=budget, stock_only=True, limit=40, offset=offset)
    return {"gerado_em": products.timestamp, "fonte": offers["fonte"],
            "frete": "Consultar por destino e acesso.", "itens": qualifying}


if __name__ == "__main__":
    products = Catalog.load()
    try:
        models = Catalog.load("models")
    except FeedError:
        models = None
    print(json.dumps(shortlist(products, models, 440, 330, 95, 14000), indent=2, ensure_ascii=False))
