"""Run a sample room query through the published read-only MCP endpoint."""

import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

URL = "https://www.arboreal.com.br/catalogo-ia/mcp"


async def main():
    async with (
        streamable_http_client(URL) as (read, write, _),
        ClientSession(read, write) as client,
    ):
        await client.initialize()
        result = await client.call_tool(
            "montar_projeto",
            {
                "tipo": "mesa de jantar",
                "comprimento_livre_cm": 440,
                "largura_livre_cm": 330,
                "folga_por_lado_cm": 95,
                "orcamento_brl": 14000,
            },
        )
        if result.isError or not result.structuredContent:
            raise RuntimeError(
                "Consulta indisponível. Confira o catálogo atualizado."
            )
        data = result.structuredContent
        print(data["gerado_em"], data["aviso"])
        for item in data["itens"]:
            print(
                item["sku"],
                item["medidas_cm"],
                "BRL",
                item["preco_brl"],
                item["url"],
            )
            print("Bloco de referência:", item.get("modelo_url") or "consultar")


if __name__ == "__main__":
    asyncio.run(main())
