"""Search and look up stock pieces at export prices. Pix prices never leave this module."""
import re

from .catalog import BASE, FEEDS, _positive
from .export_prices import ExportPrices
from .languages import locale, localize, parse
from .project import presentation
from .quote import preview
from .redondas import publish

NOTICE = ("Embalagem, frete e impostos ficam fora do preço. A equipe precisa conferir os volumes antes de "
          "cotar o frete. As medidas e o peso são da peça sem embalagem. Informe o destino na prévia da peça. "
          "Não envie endereço nem contato por aqui.")
UNAVAILABLE = "Peça ausente, fora de estoque ou sem ficha neste idioma. Sem oferta de exportação."
HIDDEN = "Há peças que atendem à busca sem ficha completa neste idioma. Elas não entram no total."

# Explicit allowlist. Anything carrying Pix prices, Brazilian freight or checkout stays out:
# preco_brl, condicao, condicao_localizada, compra_online, dados, url and url_localizada.
PUBLIC = (
    "sku", "nome", "categoria", "especie", "acabamento", "caracteristica",
    "tipo_localizado", "acabamento_localizado", "idioma_ficha",
    "mesa_redonda", "lugares_estimados", "inclui_base",
    "revisao_dimensional", "pendencia_medidas", "pendencia_altura",
    "foto_peca", "imagem_representativa",
    "modelo_id", "tipo_vinculo", "modelo_url", "modelo_url_localizada", "idioma_modelo",
    "medidas_referencia_cm", "espessura_referencia_cm", "colecao_modelo", "observacao_modelo",
)
# As in the quote, disputed figures are withheld. The review flags above remain visible.
MEASURED = ("medidas_cm", "perfil_largura_cm", "espessura_cm")


def check_filters(currency, max_export=None, max_brl=None):
    """Run before any feed is read. A cap only makes sense in its own market."""
    if currency is None and max_export is not None:
        raise ValueError("Informe moeda_exportacao para usar preco_max_exportacao.")
    if currency is not None and max_brl is not None:
        raise ValueError("preco_max_brl é o teto Pix no Brasil. Para exportação, inclusive em BRL, "
                         "use preco_max_exportacao.")


def _preview(products, item, lang):
    """Return the individual preview, or None when the piece has no complete public listing."""
    try:
        return preview(products, [item["sku"]], lang, mcp=True)
    except ValueError:
        return None


def visit(item, lang, prices):
    """Link to a localized, isolated Arbo Arch preview only when a reference and size exist."""
    model = item.get("modelo_id") or ""
    if (item.get("tipo_vinculo") != "referencia" or item.get("inclui_base") is False
            or not re.fullmatch("[a-z0-9-]{1,100}", model)
            or any(item.get(k) for k in ("revisao_dimensional", "pendencia_medidas",
                                         "confirmar_medidas", "pendencia_altura"))):
        return None
    glb = (item.get("arquivos") or {}).get("glb") or ""
    if not re.fullmatch(re.escape(BASE) + r"/modelos/arquivos/(?:[a-z]+/)?models/" + re.escape(model) + r"\.glb", glb):
        return None
    sizes = [(item.get(key) or {}).get(k) for key in ("medidas_cm", "medidas_referencia_cm")
             for k in ("comprimento", "largura", "altura")]
    sizes.extend(v for v in (item.get("perfil_largura_cm") or {}).values() if v is not None)
    if not all(_positive(v) and v <= 2500 for v in sizes):
        return None
    slug = "" if lang == "pt-BR" else lang.lower() + "/"
    return prices.link(BASE + "/internacional/" + slug + "p/" + item["sku"] + "/#arch")


def with_sofa(row, span, depth, gap, aisle):
    link = row.get("arbo_arch")
    if not link:
        return None
    return link + "=" + ",".join(format(v, ".8f").rstrip("0").rstrip(".") if v else "0"
                                 for v in (span, depth, gap, aisle))


def _row(item, result, prices, lang):
    """Merge public details with one priced preview."""
    quoted = prices.quote(result)
    row = quoted["itens"][0]
    local = localize(publish(item), lang)
    fields = PUBLIC
    if not (item.get("revisao_dimensional") or item.get("pendencia_medidas")):
        fields += MEASURED
    link = quoted["url_previa"]
    return {
        **{k: local[k] for k in fields if k in local},
        **presentation(item),
        **row,
        # The Portuguese shop page shows the Pix price and checkout.
        "url": link if lang == "pt-BR" else row["url"],
        "url_previa": link,
        "arbo_arch": visit(item, lang, prices),
    }


def _header(prices, lang):
    return {**prices.info(), "idioma": lang, "frete_incluido": False,
            "impostos_incluidos": False, "aviso": NOTICE}


def search_export(products, document, currency, text="", max_export=None, max_length_cm=None,
                  max_width_cm=None, limit=10, offset=0, idioma=None, lugares_min=None,
                  com_bracos=False):
    """Filter by the export price before pagination. An incomplete price table fails the search."""
    prices = ExportPrices(document, currency, products.timestamp)
    cap = None if max_export is None else prices.budget(max_export)
    lang = parse(text, idioma).lang or "pt-BR"
    hidden = 0

    def accept(item):
        nonlocal hidden
        if not _positive(item.get("preco_brl")):
            return False
        if _preview(products, item, lang) is None:
            hidden += 1
            return False
        # Never skip a missing price. The visitor would see a wrong total.
        value = prices.amount(item)
        return cap is None or value <= cap

    result = products.search(
        text, None, max_length_cm, max_width_cm, True, limit, offset, idioma,
        lugares_min, com_bracos, accept=accept,
    )
    rows = []
    for found in result["itens"]:
        item = products.get(found["sku"])
        rows.append(_row(item, _preview(products, item, lang), prices, lang))
    return {**result, **_header(prices, lang), "itens": rows,
            **({"aviso_fichas": HIDDEN} if hidden else {})}


def get_export(products, document, currency, sku, idioma=None):
    """Return one in-stock piece at its export price, or item None. Never fall back to Pix."""
    prices = ExportPrices(document, currency, products.timestamp)
    lang = locale(idioma) or "pt-BR"
    item = products.get(sku)
    result = _preview(products, item, lang) if item else None
    return {
        "fonte": BASE + FEEDS["products"],
        "gerado_em": products.timestamp,
        **_header(prices, lang),
        "item": _row(item, result, prices, lang) if result else None,
        "cuidados": products.care(sku, lang),
        **({} if result else {"aviso": UNAVAILABLE}),
    }
