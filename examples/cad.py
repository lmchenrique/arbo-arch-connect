"""Download a verified reference pair for one catalogue ID or a linked SKU."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.request import build_opener, HTTPRedirectHandler
from zipfile import ZipFile, ZIP_DEFLATED

from arbo_arch import Catalog
from arbo_arch.catalog import BASE

ROOT = BASE + "/modelos/arquivos/dwg/"
INDEX = ROOT + "catalogo.json"


class Direct(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url, limit):
    with build_opener(Direct).open(url, timeout=20) as response:
        if response.status != 200 or response.url != url:
            raise ValueError("Resposta inesperada.")
        data = response.read(limit + 1)
        if not 0 < len(data) <= limit:
            raise ValueError("Tamanho inesperado.")
        return data


def pair(model, index, read=fetch):
    code = model.get("id")
    if not isinstance(code, str) or not re.fullmatch("[a-z0-9-]{1,100}", code):
        raise ValueError("Identificador ausente ou inválido.")
    url = BASE + "/modelos/" + code + "/"
    if model.get("url") != url or index.get("unidade") != "mm" or index.get("versao") != "AC1015":
        raise ValueError("Modelo ou unidade divergente.")
    files = {}
    for field, view in (("dwg", "2D"), ("dwg_3d", "3D")):
        entries = [r for r in index["arquivos"] if r["id"] == code and r["tipo"] == view]
        if len(entries) != 1:
            raise ValueError("Arquivo ausente ou duplicado no índice.")
        item = entries[0]
        name = code + "-" + view.lower() + ".dwg"
        link = model["arquivos"].get(field)
        n = item.get("bytes")
        if (item["origem"] != url or link != item["arquivo"] or link != ROOT + view + "/" + name
                or type(n) is not int or not 0 < n <= 16 * 1024**2):
            raise ValueError("Confira o vínculo e o tamanho do arquivo.")
        raw = read(link, n)
        if len(raw) != n or not raw.startswith(b"AC1015") or sha256(raw).hexdigest() != item["sha256"]:
            raise ValueError("O conteúdo não corresponde ao índice de CAD.")
        files[name] = raw
    return files


def bundle(model, index, destination, product=None, read=fetch):
    if product is not None and (product.get("tipo_vinculo") != "referencia"
                                or product.get("modelo_id") != model["id"]):
        raise ValueError("A peça não tem esse modelo de referência.")
    files = pair(model, index, read)
    reference = dict(marca="ArboREAL", id=model["id"], origem=model["url"], unidade_dwg="mm",
                     dimensoes_modelo_cm=model["medidas_cm"], direitos=model["direitos"],
                     uso="Referência de projeto. Fabricação e revenda do arquivo não autorizadas.",
                     sha256={k: sha256(v).hexdigest() for k, v in files.items()})
    if product:
        reference["peca"] = {k: product.get(k) for k in ("sku", "url", "medidas_cm", "inclui_base")}
    out = BytesIO()
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
        z.writestr("ArboREAL.json", json.dumps(reference, ensure_ascii=False, indent=2))
    with Path(destination).open("xb") as target:
        target.write(out.getvalue())
    return reference


def main():
    parser = ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--model")
    source.add_argument("--sku")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    if args.destination.suffix.lower() != ".zip":
        parser.error("Use um destino novo com extensão .zip.")
    product = None
    code = args.model
    if args.sku:
        product = Catalog.load().get(args.sku)
        if not product or not product.get("modelo_id"):
            parser.error("SKU sem referência confirmada.")
        code = product["modelo_id"]
    model = Catalog.load("models").get(code or "")
    if not model:
        parser.error("Modelo ausente.")
    result = bundle(model, json.loads(fetch(INDEX, 4 * 1024**2)), args.destination, product)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
