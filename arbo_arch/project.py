"""Select ready-to-ship furniture with room for a user-specified clearance."""

import re

from .catalog import BASE, FEEDS, Catalog, _norm, _positive, fit, scene_link

ALIASES = {
    "table": "mesa",
    "tables": "mesa",
    "dining": "jantar",
    "coffee": "centro",
    "bench": "banco",
    "benches": "banco",
    "sideboard": "aparador",
    "console": "aparador",
    "mesas": "mesa",
    "bancos": "banco",
    "aparadores": "aparador",
    "laterais": "lateral",
    "rustica": "rustic",
    "rustico": "rustic",
    "organica": "organic",
    "organico": "organic",
}
IGNORE = {
    "de",
    "da",
    "do",
    "em",
    "arboreal",
    "madeira",
    "macica",
    "solid",
    "wood",
    "wooden",
    "a",
    "the",
}


def keywords(text):
    if not isinstance(text, str) or len(text) > 150:
        raise ValueError(
            "Use até 150 caracteres de categoria, material, acabamento ou código."
        )
    words = re.findall(r"[a-z0-9_-]+", _norm(text))
    return " ".join(ALIASES.get(w, w) for w in words if w not in IGNORE)


def brief(item):
    fields = (
        "sku",
        "nome",
        "categoria",
        "especie",
        "acabamento",
        "medidas_cm",
        "preco_brl",
        "condicao",
        "disponibilidade",
        "url",
        "dados",
        "compra_online",
        "foto_peca",
        "modelo_id",
        "tipo_vinculo",
        "modelo_url",
        "medidas_referencia_cm",
    )
    return {k: item.get(k) for k in fields}


def select(products, text, length, width, gap, budget, limit=3):
    if not all(_positive(v) for v in (length, width, gap, budget)):
        raise ValueError(
            "Confirme as duas medidas, o orçamento e a folga positiva em cm."
        )
    if type(limit) is not int or not 1 <= limit <= 5:
        raise ValueError("Selecione de uma a cinco peças.")
    terms = keywords(text).split()
    if not terms:
        raise ValueError("Informe o tipo de móvel ou código.")
    choices = []
    for item in products.items.values():
        if item.get("disponibilidade") != "em_estoque":
            continue
        price = item.get("preco_brl")
        if not _positive(price) or price > budget:
            continue
        match = " ".join(
            _norm(item.get(k))
            for k in ("nome", "categoria", "especie", "acabamento", "sku", "modelo_id")
        )
        if not all(t in match for t in terms):
            continue
        placement = fit(item, length, width, gap)
        if placement["cabe"] is not True:
            continue
        size = item["medidas_cm"]
        row = {
            **brief(item),
            "arbo_arch": scene_link(item["sku"]),
            "encaixe": placement,
            "arquivos_referencia": item.get("arquivos", {})
            if item.get("modelo_id")
            else {},
        }
        choices.append(
            (-(size["comprimento"] * size["largura"]), price, item["sku"], row)
        )
    choices.sort(key=lambda x: x[:3])
    return {
        "fonte": BASE + FEEDS["products"],
        "gerado_em": products.timestamp,
        "moeda": "BRL",
        "criterio": "Maior área retangular que cabe, depois menor preço. Frete a confirmar.",
        "aviso": "Confira a oferta, o acesso e as cadeiras. O bloco de referência pode diferir da peça.",
        "total": len(choices),
        "itens": [x[3] for x in choices[:limit]],
    }


def montar_projeto(
    tipo: str,
    comprimento_livre_cm: float,
    largura_livre_cm: float,
    folga_por_lado_cm: float,
    orcamento_brl: float,
    limite: int = 3,
) -> dict[str, object]:
    """Suggest in-stock furniture, prices and 3D references. Use e.g. 'mesa de jantar' or 'dining table'.
    Ask for free rectangle, desired clearance on EACH side in cm and BRL excluding shipping. Try both orientations."""
    return select(
        Catalog.load(),
        tipo,
        comprimento_livre_cm,
        largura_livre_cm,
        folga_por_lado_cm,
        orcamento_brl,
        limite,
    )
