"""Select ready-to-ship furniture with room for a user-specified clearance."""

import re
from typing import Annotated

from .catalog import BASE, FEEDS, Catalog, _positive, fit, max_width, scene_link
from .languages import localize, parse
from .redondas import ONLY_CONFIRMED, publish


# The base SDK also runs without the MCP extra or its dependencies.
try:
    from annotated_types import Ge, Le
except ImportError:
    ProjectLimit = int
else:
    ProjectLimit = Annotated[int, Ge(1), Le(5)]


def presentation(item):
    """Keep an explicitly withheld studio view separate from the documentary photo."""
    views = item.get("apresentacao")
    if item.get("disponibilidade") != "em_estoque" or not isinstance(views, dict):
        return {}
    pair = {k: views.get(k) for k in ("ambiente", "estudio")}
    review = views.get("estudio_em_revisao") is True
    if review:
        pair.pop("estudio")
    for url in pair.values():
        if (not isinstance(url, str) or ".." in url or
                not re.fullmatch(r"https://(?:www|img)\.arboreal\.com\.br/[A-Za-z0-9_./%:+-]+", url)):
            return {}
    if pair["ambiente"] == pair.get("estudio") or item.get("foto_peca") in pair.values():
        return {}
    if review:
        return {"apresentacao": {**pair, "estudio_em_revisao": True,
                                  "uso": "Estúdio em revisão. Ambiente ilustrativo. Confira a foto da peça."}}
    return {"apresentacao": {**pair, "uso": "Vistas ilustrativas. Confirme a peça e o acabamento em foto_peca."}}


def brief(item):
    item = publish(item)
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
    extra = (
        "caracteristica",
        "url_localizada",
        "modelo_url_localizada",
        "idioma_modelo",
        "idioma_consulta",
        "idioma_ficha",
        "tipo_localizado",
        "acabamento_localizado",
        "condicao_localizada",
        "pendencia_medidas",
        "perfil_largura_cm",
        "lugares_estimados",
        "mesa_redonda",
        "espessura_cm",
        "espessura_referencia_cm",
        "unidades_arquivos",
        "projecao_2d",
        "revisao_dimensional",
        "inclui_base",
        "pendencia_altura",
        "imagem_representativa",
        "colecao_modelo",
        "observacao_modelo",
    )
    return {
        **{k: item.get(k) for k in fields},
        **presentation(item),
        **{k: item[k] for k in extra if k in item},
    }


def select(products, text, length, width, gap, budget, limit=3, idioma=None):
    if not all(_positive(v) for v in (length, width, gap, budget)):
        raise ValueError(
            "Confirme as duas medidas, o orçamento e a folga positiva em cm."
        )
    if type(limit) is not int or not 1 <= limit <= 5:
        raise ValueError("Selecione de uma a cinco peças.")
    query = parse(text, idioma)
    if not query.usable:
        raise ValueError("Informe o tipo de móvel ou código.")
    choices = []
    for item in products.items.values():
        if item.get("disponibilidade") != "em_estoque":
            continue
        price = item.get("preco_brl")
        if not _positive(price) or price > budget:
            continue
        if not query.matches(item):
            continue
        placement = fit(item, length, width, gap)
        if placement["cabe"] is not True:
            continue
        size = item["medidas_cm"]
        row = {
            **brief(localize(item, query.lang)),
            "arbo_arch": scene_link(item["sku"]),
            "encaixe": placement,
            "arquivos_referencia": item.get("arquivos", {})
            if item.get("modelo_id")
            else {},
        }
        choices.append(
            (-(size["comprimento"] * max_width(item)), price, item["sku"], row)
        )
    choices.sort(key=lambda x: x[:3])
    return {
        "fonte": BASE + FEEDS["products"],
        "gerado_em": products.timestamp,
        "moeda": "BRL",
        "criterio": "Maior área retangular que cabe, depois menor preço. Frete a confirmar.",
        "aviso": (
            "Tampo avulso sem base. O teste considera apenas a projeção no piso. "
            "Espessura não indica altura de instalação. Confirme os apoios e o acesso."
            if any(row[3].get("inclui_base") is False for row in choices[:limit])
            else "Confira a oferta, o acesso e as cadeiras. O bloco de referência pode diferir da peça."
        ),
        "total": len(choices),
        "itens": [x[3] for x in choices[:limit]],
        **({"avisos_ficha": list(query.avisos)} if query.avisos else {}),
        **({"aviso_redondas": ONLY_CONFIRMED} if query.redonda else {}),
    }


def montar_projeto(
    tipo: str,
    comprimento_livre_cm: float,
    largura_livre_cm: float,
    folga_por_lado_cm: float,
    orcamento_brl: float,
    limite: ProjectLimit = 3,
    idioma: str | None = None,
) -> dict[str, object]:
    """Return the largest fitting pieces first. Use limite=1 for the largest, 1 to 5 for a shortlist. Use idioma for pt-BR/en/es/de/de-CH/de-AT/fr/ru/nl/da/ja.
    Ask for free rectangle, desired clearance on EACH side in cm and BRL excluding shipping. Try both orientations."""
    return select(
        Catalog.load(),
        tipo,
        comprimento_livre_cm,
        largura_livre_cm,
        folga_por_lado_cm,
        orcamento_brl,
        limite,
        idioma,
    )
