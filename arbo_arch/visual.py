"""Return one compact view from the public catalogue, never a client-supplied URL."""
import base64
from hashlib import sha256
import http.client
import json
from pathlib import Path
import re
from typing import Literal

from mcp.types import CallToolResult, ImageContent, TextContent

from .catalog import BASE
from .languages import locale, localize
from .project import presentation

View = Literal["ambiente", "estudio", "fabrica"]
MAX_JPEG = 260000
PREFIX = "/arbo-arch/vistas-mcp-v1/"
MEDIA = "img.arboreal.com.br"
PEQUIA_V2 = frozenset({"mj-220", "mj-240", "curva-270"})
KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
PHOTO = re.compile(r"https://img[.]arboreal[.]com[.]br/(?:pecas|peca_pronta|pecapronta)/([a-f0-9-]{36})/[A-Za-z0-9_.%+-]+[.](?:jpe?g|webp|png|avif)", re.I)


def product_views(item):
    real = item.get("foto_peca")
    match = PHOTO.fullmatch(real or "")
    if not match or ".." in real or "%" in real:
        return {}
    views = {}
    sku = item["sku"]
    pair = presentation(item).get("apresentacao", {})
    for key in ("ambiente", "estudio"):
        src = pair.get(key, "")
        photo = PHOTO.fullmatch(src)
        prefix = "amb-" if key == "ambiente" else ""
        if ((key == "ambiente" and src == f"{BASE}/catalogo/fotos/{sku}.webp")
                or (photo and "%" not in src and photo[1] == match[1])
                or re.fullmatch(r"https://img[.]arboreal[.]com[.]br/arbo-arch/vitrine-20261230/miniaturas/"
                                + prefix + re.escape(sku) + r"-[a-f0-9]{8,64}[.]webp", src)):
            views[key] = src
    views["fabrica"] = real
    return views


def model_views(item):
    views = {}
    for key, suffix in (("ambiente", "ambient"), ("estudio", "studio")):
        src = (item.get("arquivos") or {}).get(suffix)
        if src and re.fullmatch(re.escape(BASE) + r"/modelos/arquivos/(?:(?:formas|complementos|organicos)/)?images/"
                               + re.escape(item["id"]) + "-" + suffix + r"[.]jpg", src):
            views[key] = src
    study = pequia_study(item)
    if study:
        views["estudio"] = study
    return views


def pequia_study(item):
    """Return the pequia material study only when its URL is exactly the one expected for this id."""
    code, study = item["id"], item.get("estudo_pequia")
    if not isinstance(study, dict) or not isinstance(code, str) or not KEY.fullmatch(code):
        return None
    version = "v2" if code in PEQUIA_V2 else "v3"
    expected = f"https://{MEDIA}/arbo-arch/pequia-{version}/{code}-studio.jpg"
    return expected if study.get("estudio") == expected else None


def preview(source, cache):
    """HTTP transport reads a local, read-only cache. Stdio uses a fixed public R2 host."""
    filename = sha256(source.encode()).hexdigest() + ".jpg"
    try:
        if cache is not None:
            f = Path(cache) / filename
            if f.is_symlink() or not f.is_file():
                return None
            with f.open("rb") as stream:
                data = stream.read(MAX_JPEG + 1)
        else:
            conn = http.client.HTTPSConnection(MEDIA, timeout=10)
            try:
                conn.request("GET", PREFIX + filename, headers={"User-Agent": "ArboArchConnect/0.9"})
                r = conn.getresponse()
                if r.status != 200 or r.headers.get_content_type() != "image/jpeg":
                    return None
                data = r.read(MAX_JPEG + 1)
            finally:
                conn.close()
    except (OSError, http.client.HTTPException):
        return None
    if len(data) <= MAX_JPEG and data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"):
        return data
    return None


def describe(item, model, view, views):
    label = {"ambiente": "em ambiente", "estudio": "em estúdio", "fabrica": "na fábrica"}[view]
    if model:
        if view == "estudio" and views[view] == pequia_study(item):
            return "referencia_modelo", ("Estudo 3D em pequiá. Os veios variam de uma peça para outra. "
                                         "Confira as fotos de fábrica e as medidas na ficha da peça à venda.")
        return "referencia_modelo", f"Modelo 3D de referência {label}. Sem oferta ou medidas de uma unidade específica."
    if view != "fabrica":
        return "ilustrativa", f"Vista ilustrativa {label}. Confirme veios, bordas e acabamento na ficha da peça."
    if not item.get("imagem_representativa") and any(
        isinstance(g, dict) and g.get("url") == views["fabrica"] and g.get("tipo") == "foto_da_peca"
        for g in item.get("galeria") or []
    ):
        return "foto_da_peca", "Foto de fábrica da peça. Confira as outras fotos e as medidas na ficha."
    return "foto_representativa", "Imagem de catálogo. Confirme as fotos da unidade com a ArboREAL."


def register(server, annotations, load, cache=None):
    @server.tool(annotations=annotations, structured_output=False)
    def ver_imagem(sku: str | None = None, modelo_id: str | None = None,
                   vista: View = "ambiente", idioma: str | None = None) -> CallToolResult:
        """When the user asks to see furniture, return one image. Choose sku OR modelo_id, never URLs.
        ambiente = in a room, estudio = studio, fabrica = stock item photo (check natureza).
        For textured design files, use buscar_modelos and prefer estudo_pequia.glb and .blend.
        Label illustrations and reference models. Translate legenda for the user. Verify price,
        dimensions, base and stock separately. For international listings use idioma."""
        model = modelo_id is not None
        ref = modelo_id if model else sku
        if (sku is not None) == model or not KEY.fullmatch(ref or ""):
            raise ValueError("Use apenas um SKU ou um modelo_id do catálogo público.")
        lang = locale(idioma)
        c = load("models" if model else "products")
        item = localize(c.get(ref), lang)
        if not item or (not model and item.get("disponibilidade") != "em_estoque"):
            raise ValueError("Sem imagem de oferta ativa para este código. Consulte o catálogo atualizado.")
        code = item["id" if model else "sku"]
        url = BASE + (f"/modelos/{code}/" if model else f"/loja/{code}")
        if item.get("url") != url:
            raise ValueError("Ficha inconsistente. Volte ao catálogo.")
        views = model_views(item) if model else product_views(item)
        if vista not in views:
            raise ValueError("Vista ausente. Disponíveis: " + (", ".join(views) or "nenhuma"))
        kind, caption = describe(item, model, vista, views)
        source = views[vista]
        data = preview(source, cache)
        details = {"modelo_id" if model else "sku": code, "vista": vista, "natureza": kind,
                   "legenda": f"ArboREAL · {code} · {caption}", "gerado_em": c.timestamp,
                   "ficha": item.get("modelo_url_localizada" if model else "url_localizada") or url,
                   "fonte": source, "vistas_disponiveis": list(views), "imagem_anexada": data is not None}
        if not data:
            details["aviso"] = "Prévia indisponível. Mostre o link da ficha. Não substitua a vista solicitada."
        if not model:
            details["arbo_arch"] = BASE + "/3D?peca=" + code
        content = [TextContent(type="text", text=json.dumps(details, ensure_ascii=False))]
        if data:
            content.append(ImageContent(type="image", mimeType="image/jpeg", data=base64.b64encode(data).decode("ascii")))
        return CallToolResult(content=content)
