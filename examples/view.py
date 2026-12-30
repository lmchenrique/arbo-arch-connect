"""Show one requested view. Save the local preview only with --save."""
import argparse
import asyncio
import base64
import json
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def show(args):
    async with streamable_http_client("https://www.arboreal.com.br/catalogo-ia/mcp") as (r, w, _):
        async with ClientSession(r, w) as client:
            await client.initialize()
            query = dict(vista=args.view, idioma=args.lang)
            query["sku" if args.sku else "modelo_id"] = args.sku or args.model
            result = await client.call_tool("ver_imagem", query)
            if result.isError:
                raise SystemExit(result.content[0].text)
            info = json.loads(result.content[0].text)
            print(info["legenda"], info["ficha"], sep="\n")
            if not info["imagem_anexada"]:
                print(info["aviso"])
            elif args.save:
                image = result.content[1]
                if image.type != "image" or image.mimeType != "image/jpeg":
                    raise ValueError("Formato inesperado")
                data = base64.b64decode(image.data, validate=True)
                if len(data) > 260000 or not data.startswith(b"\xff\xd8\xff"):
                    raise ValueError("Prévia inválida")
                with args.save.open("xb") as f:
                    f.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    key = parser.add_mutually_exclusive_group(required=True)
    key.add_argument("--sku")
    key.add_argument("--model")
    parser.add_argument("--view", choices=["ambiente","estudio","fabrica"], default="ambiente")
    parser.add_argument("--lang", default="pt-BR")
    parser.add_argument("--save", type=Path, help="Save to a new JPEG file")
    asyncio.run(show(parser.parse_args()))
