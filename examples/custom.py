"""Search a localized design index locally. Ask the public MCP only about the selected ID."""
from argparse import ArgumentParser
import asyncio
import json
import re
from unicodedata import normalize

from arbo_arch.catalog import BASE
from examples.cad import fetch
from examples.export import ENDPOINT, LANGUAGES


def index_url(lang):
    if lang not in LANGUAGES[1:]:
        raise ValueError("Select an international catalogue language.")
    return BASE + "/catalogo-ia/colecoes/made-to-order-" + lang.lower() + ".json"


def fold(text):
    return normalize("NFC", normalize("NFKC", text).casefold()).strip()


def search(data, lang, query):
    """Keep the search local, including non-Latin scripts. Reject missing or duplicate IDs."""
    source = index_url(lang)
    base = BASE + "/internacional/" + lang.lower() + "/made-to-order/"
    terms = fold(query).split()
    items = data["itens"]
    if (not terms or len(query) > 100 or data["idioma"] != lang or data["url"] != base
            or data.get("tipo") != "sob_encomenda" or data.get("preco_sob_consulta") is not True
            or data.get("quantidade") != len(items) or not items):
        raise ValueError("Check the search terms and index.")
    seen, hits = set(), []
    for x in items:
        code = x["id"]
        if (not re.fullmatch(r"[A-Z0-9]{3,12}", code) or code in seen
                or x.get("url") != base + "#" + code or x.get("disponibilidade") != "sob_consulta"
                or x.get("origem") != BASE + "/sob-medida#" + code):
            raise ValueError("Invalid design reference.")
        seen.add(code)
        text = fold(" ".join(x[k] for k in ("id", "nome", "nome_pt", "familia")))
        if all(term in text for term in terms):
            hits.append(dict(id=code, title=x["nome"], family=x["familia"], listing=x["url"]))
    return dict(index=source, count=len(hits), matches=hits, price=None)


def reconcile(data, lang, code, result):
    """Require agreement between the local-language index and the workshop's reference."""
    if not re.fullmatch(r"[A-Z0-9]{3,12}", code):
        raise ValueError("Expected a design ID.")
    search(data, lang, code)
    row = next((x for x in data["itens"] if x["id"] == code), None)
    refs = [x for x in result["referencias"] if x["id"] == code]
    if (row is None or len(refs) != 1 or result.get("preco_brl") is not None
            or refs[0].get("url") != row["origem"] or refs[0].get("nome") != row["nome_pt"]
            or refs[0].get("preco_brl") is not None):
        raise ValueError("No confirmed match. Check the reference with the workshop.")
    images = [row["imagem"], row["foto_referencia"]]
    if (not isinstance(row["simulacao"], bool) or not images[0]
            or any(not re.fullmatch(re.escape(BASE)+r"/inst/sob-medida/[a-zA-Z0-9_-]+[.]webp", u)
                   for u in images if u is not None)
            or any(not re.fullmatch(re.escape(BASE + "/modelos/"+lang.lower())+r"/[a-z0-9-]+/", u)
                   for u in row["modelos_3d_aproximados"])):
        raise ValueError("Check image and model links.")
    return dict(id=code, title=row["nome"], listing=row["url"], workshop_reference=row["origem"],
                reference_dimensions=row["medida_referencia"] or None, price=None,
                reference_photo=row["foto_referencia"], cover=row["imagem"],
                cover_is_illustration=row["simulacao"], approximate_models=row["modelos_3d_aproximados"],
                options_pt=refs[0].get("opcoes"), request=data["orientacao"],
                check="Confirm dimensions, finish, access and assembly. Ask for a quote before committing.")


async def confirm(data, lang, code):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client
    if code not in {item["id"] for item in search(data, lang, code)["matches"]}:
        raise ValueError("Choose an exact ID from the list.")
    async with streamable_http_client(ENDPOINT) as (read, write, _), ClientSession(read, write) as client:
        await client.initialize()
        reply = await client.call_tool("consultar_sob_medida", {"termo": code})
        if reply.isError or not reply.structuredContent:
            raise RuntimeError("The workshop catalogue could not be verified.")
        return reconcile(data, lang, code, reply.structuredContent)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lang", choices=LANGUAGES[1:], default="en")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--search")
    mode.add_argument("--id")
    args = parser.parse_args()
    data = json.loads(fetch(index_url(args.lang), 2_000_000))
    result = (search(data, args.lang, args.search) if args.id is None
              else asyncio.run(confirm(data, args.lang, args.id.upper())))
    print(json.dumps(result, indent=2, ensure_ascii=False))
