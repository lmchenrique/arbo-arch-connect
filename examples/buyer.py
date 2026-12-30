"""Read-only store preview for product codes chosen by a visitor. No login or purchase."""
import argparse
import asyncio
import json
import re

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

URL = "https://www.arboreal.com.br/catalogo-ia/mcp"


async def main(args):
    if args.comparar:
        if not 2 <= len(args.comparar) <= 10 or not all(
                re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{1,39}", code) for code in args.comparar):
            raise ValueError("Use de dois a dez códigos públicos de peças.")
        name = "comparar_pecas"
        data = dict(skus=args.comparar, mercado="brasil")
        if args.exportar:
            if not re.fullmatch(r"[a-zA-Z]{3}", args.exportar):
                raise ValueError("Use apenas o código da moeda.")
            data.update(mercado="exportacao", moeda_exportacao=args.exportar)
    elif args.modelo:
        if not re.fullmatch(r"[A-Za-zÀ-ÿ0-9 -]{1,60}", args.modelo):
            raise ValueError("Informe apenas o modelo ou seu código.")
        name, data = "consultar_sob_medida", {"termo": args.modelo}
    else:
        if len(args.pecas) > 10 or not all(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{1,39}", code)
                                           for code in args.pecas):
            raise ValueError("Use apenas códigos de peças públicas.")
        name, data = "preparar_orcamento", {"skus": args.pecas}
    async with (
        streamable_http_client(URL) as (read, write, _),
        ClientSession(read, write) as client,
    ):
        await client.initialize()
        result = await client.call_tool(name, data)
        if result.isError or not result.structuredContent:
            raise RuntimeError("Confira os códigos e o estoque na página de orçamento.")
        print(json.dumps(result.structuredContent, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--pecas", nargs="+", help="One to ten distinct public product codes.")
    choice.add_argument("--modelo", help="Public model name only. No contact details.")
    choice.add_argument("--comparar", nargs="+", help="Compare alternatives without a subtotal.")
    parser.add_argument("--exportar", metavar="CURRENCY", help="Export currency for --comparar, e.g. USD.")
    args = parser.parse_args()
    if args.exportar is not None and (not args.comparar or not args.exportar):
        parser.error("Use --exportar with --comparar and a currency code.")
    asyncio.run(main(args))
