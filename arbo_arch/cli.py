import argparse
import json
from . import Catalog, fit, scene_link, affiliate_link


def main():
    parser = argparse.ArgumentParser(description="Arbo Arch | Read-only, cm and BRL")
    modes = parser.add_subparsers(dest="mode", required=True)
    for name in ["search", "models"]:
        search = modes.add_parser(name)
        search.add_argument("text", nargs="?", default="")
        search.add_argument("--idioma", help="pt-BR, en, es, de, de-CH, de-AT, fr, ru, nl, da, ja")
        search.add_argument("--max-length-cm", type=float)
        search.add_argument("--max-width-cm", type=float)
        search.add_argument("--limit", type=int, default=10)
        search.add_argument("--offset", type=int, default=0)
        if name == "search":
            search.add_argument("--max-brl", type=float)
            search.add_argument("--stock-only", action="store_true")
    detail = modes.add_parser("get")
    detail.add_argument("sku")
    detail.add_argument("--idioma", help="Language of the care guide")
    detail.add_argument("--room", nargs=3, type=float, metavar=("L_CM", "W_CM", "GAP_CM"))
    partner = modes.add_parser("partner")
    partner.add_argument("sku")
    partner.add_argument("code")
    partner.add_argument("--channel", default="projeto")
    args = vars(parser.parse_args())
    mode = args.pop("mode")
    try:
        catalog = Catalog.load("models" if mode == "models" else "products")
        if mode in ("search", "models"):
            result = catalog.search(**args)
        else:
            item = catalog.get(args["sku"])
            if not item:
                raise ValueError("SKU ausente no catálogo atual.")
            if mode == "partner":
                result = {"url": affiliate_link(item, args["code"], args["channel"])}
            else:
                result = {"item": item, "gerado_em": catalog.timestamp, "arbo_arch": scene_link(item["sku"])}
                result["cuidados"] = catalog.care(item["sku"], args["idioma"])
                if args["room"]:
                    result["encaixe"] = fit(item, *args["room"])
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
