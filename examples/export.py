"""Read-only shortlist for an architecture practice. No API key, address or checkout."""
import argparse
import asyncio
import json
import re
from decimal import Decimal

ENDPOINT = "https://www.arboreal.com.br/catalogo-ia/mcp"
LANGUAGES = ("pt-BR", "en", "de", "de-AT", "de-CH", "es", "fr", "da", "nl", "ru", "ja")


def filters(currency, budget, seats, armrests=False, shape="any", lang="en", width=None, length=None):
    """The cap is per table. Never send a destination or a buyer's identity."""
    if not re.fullmatch("[A-Za-z]{3}", currency) or not re.fullmatch(r"[0-9]{1,10}([.][0-9]{1,3})?", budget):
        raise ValueError("Provide an ISO currency and a positive decimal budget, e.g. EUR 3200.")
    if Decimal(budget) <= 0 or lang not in LANGUAGES or not 1 <= seats <= 100:
        raise ValueError("Check budget, language and seat count.")
    params = {
        "texto": {"round": "mesa de jantar redonda", "any": "mesa de jantar"}[shape],
        "idioma": lang, "moeda_exportacao": currency.upper(),
        "preco_max_exportacao": float(budget), "lugares_min": seats,
        "com_bracos": armrests, "limite": 3,
    }
    for name, n in (("largura_max_cm", width), ("comprimento_max_cm", length)):
        if n is not None:
            if not 1 <= n <= 10000:
                raise ValueError("Pass positive centimetres for the furniture, excluding circulation.")
            params[name] = n
    return params


async def shortlist(call, params):
    """Recheck each alternative individually. A changed offer requires a new search."""
    page = await call("buscar_pecas", params)
    currency = params["moeda_exportacao"]
    if page.get("mercado") != "exportacao" or page.get("moeda") != currency or not page.get("gerado_em"):
        raise ValueError("No export price list in the chosen currency.")
    rows = []
    for hit in page["itens"]:
        check = await call("consultar_peca", {"sku": hit["sku"], "idioma": params["idioma"],
                                              "moeda_exportacao": currency})
        row = check.get("item")
        if (not row or check.get("gerado_em") != page["gerado_em"] or row != hit
                or row.get("disponibilidade") != "em_estoque" or row.get("moeda") != currency
                or not 0 < Decimal(str(row["preco"])) <= Decimal(str(params["preco_max_exportacao"]))):
            raise ValueError("Stock or price changed. Repeat the search.")
        seats = row.get("mesa_redonda") or row.get("lugares_estimados") or {}
        capacity = seats.get("com_bracos" if params["com_bracos"] else "sem_bracos")
        if not capacity or capacity < params["lugares_min"]:
            raise ValueError("Check seating and supports before recommending this item.")
        rows.append({
            "sku": row["sku"], "product_price": row["preco"], "currency": currency,
            "estimated_seats": capacity, "unpacked_cm": row["medidas_peca_cm"],
            "unpacked_kg": row.get("peso_peca_kg"), "logistics_checks": row["conferencias_logistica"],
            "actual_photo": row["foto_peca"], "illustrations": row.get("apresentacao"),
            "reference_model": row.get("modelo_url_localizada") or row.get("modelo_url"),
            "preview": row["url_previa"],
        })
    result = {"as_of": page["gerado_em"], "matching_count": page["total"], "alternatives": rows,
              "delivery_confirmed": False,
              "check": "Verify seats, base, access, packing, freight, taxes and dates separately."}
    if not rows and page.get("diametro_teorico") and not page["diametro_teorico"].get("excede_limites"):
        result["design_reference_only"] = page["diametro_teorico"]
    return result


async def main(params):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client
    async with streamable_http_client(ENDPOINT) as (read, write, _), ClientSession(read, write) as client:
        await client.initialize()

        async def call(name, args):
            response = await client.call_tool(name, args)
            if response.isError or not response.structuredContent:
                raise RuntimeError("No verified offer. Check currency precision and stock.")
            return response.structuredContent

        print(json.dumps(await shortlist(call, params), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--currency", required=True)
    parser.add_argument("--budget", required=True, help="Per table, before delivery.")
    parser.add_argument("--seats", required=True, type=int)
    parser.add_argument("--armrests", action="store_true", help="Default assumes chairs without arms.")
    parser.add_argument("--shape", choices=("any", "round"), default="any")
    parser.add_argument("--lang", choices=LANGUAGES, default="en")
    parser.add_argument("--width", type=int, help="Maximum table width in cm.")
    parser.add_argument("--length", type=int, help="Maximum table length in cm.")
    asyncio.run(main(filters(**vars(parser.parse_args()))))
