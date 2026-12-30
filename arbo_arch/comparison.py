"""Compare alternatives side by side. Each price stands alone: no subtotal, no mixed markets."""
import re
from datetime import UTC, datetime

from .catalog import BASE, FEEDS, FeedError, fit
from .export_prices import INVALID, TERMS, ExportPrices
from .export_search import visit
from .languages import locale
from .purchase import domestic
from .quote import preview
from .redondas import round_table

COMPARE = BASE + "/catalogo-ia/orcamento/#comparar="
MAX_CM = 100_000
SPACE = ("comprimento_cm", "largura_cm", "folga_cm")
STALE = "Catálogo sem atualização confirmada. Verifique a ficha antes de comparar."
ALTERNATIVES = "Opções para comparar, uma unidade por código. Os preços são individuais e não formam um pedido. "


def _number(value, low, high):
    """Finite, in (low, high]. Rejects bool, NaN and infinity."""
    return type(value) in (int, float) and low < value <= high


def _codes(skus):
    if (not isinstance(skus, list) or not 2 <= len(skus) <= 10
            or not all(isinstance(s, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", s) for s in skus)
            or len({s.casefold() for s in skus}) != len(skus)):
        raise ValueError("Escolha de 2 a 10 códigos públicos diferentes.")
    return skus


def _fresh(timestamp):
    try:
        stamp = datetime.fromisoformat(timestamp)
        valid = stamp.tzinfo is not None and -120 <= (datetime.now(UTC) - stamp).total_seconds() <= 3600
    except (TypeError, ValueError, OverflowError):
        valid = False
    if not valid:
        raise FeedError(STALE)


def _check_market(products, mercado, prices):
    if mercado == "brasil":
        if prices is not None:
            raise ValueError("A comparação no Brasil usa somente o preço Pix em BRL.")
    elif mercado == "exportacao":
        if not isinstance(prices, ExportPrices):
            raise ValueError("Informe a moeda de exportação.")
        if prices.timestamp != products.timestamp:
            raise FeedError(INVALID)
    else:
        raise ValueError("Escolha brasil ou exportacao para o mercado.")


def _check_space(espaco):
    if espaco is not None and (not isinstance(espaco, dict) or set(espaco) != set(SPACE)
                               or not all(_number(espaco[k], 0, MAX_CM) for k in SPACE)):
        raise ValueError("Informe comprimento_cm, largura_cm e folga_cm, positivos e até 100000.")


def _check_seats(lugares_min, com_bracos):
    if lugares_min is None and com_bracos is None:
        return
    if type(lugares_min) is not int or not 1 <= lugares_min <= 100 or type(com_bracos) is not bool:
        raise ValueError("Informe juntos lugares_min, de 1 a 100, e com_bracos.")


def _offer(products, sku, mercado, prices, lang):
    """One SKU per call, so the reused helpers never add up or link alternatives together."""
    try:
        if mercado == "brasil":
            result = domestic(products, [sku])
        else:
            result = prices.quote(preview(products, [sku], lang, mcp=True))
    except FeedError as exc:
        raise FeedError(f"{sku}: {exc}") from exc
    except ValueError as exc:
        raise ValueError(f"{sku}: {exc}") from exc
    return result["itens"][0], result["url_previa"]


def _seats(item, disputed, length, wanted, armrests):
    """Return the published estimate and its warnings. This is not a layout check."""
    key = "com_bracos" if armrests else "sem_bracos"
    disc = round_table(item)
    if disc:
        # Chairs follow the circumference, so there is no side to measure.
        seats = disc[key]
        notes = ["Lugares em mesa redonda são uma estimativa. Confirme: " + ", ".join(disc["confirmar"]) + "."]
        if seats < wanted:
            notes.append(f"Estimativa de {seats} lugares, abaixo dos {wanted} pedidos.")
        return seats, notes
    data = item.get("lugares_estimados")
    seats = data.get(key) if isinstance(data, dict) and data.get("estimativa") is True else None
    if (disputed or item.get("categoria") != "Mesa de Jantar" or item.get("inclui_base") is False
            or type(seats) is not int or not 1 <= seats <= 100):
        return None, ["Sem estimativa de lugares para esta peça. Confirme com a equipe."]
    notes = ["Lugares são uma estimativa. Confirme largura das cadeiras, posição dos pés e circulação."]
    if seats < wanted:
        notes.append(f"Estimativa de {seats} lugares, abaixo dos {wanted} pedidos.")
    layouts = data.get("distribuicao")
    layout = layouts.get(key) if isinstance(layouts, dict) else None
    side = layout.get("por_lateral") if isinstance(layout, dict) else None
    chair = layout.get("cm_por_cadeira") if isinstance(layout, dict) else None
    if type(side) is not int or not 0 <= side <= 100 or not _number(chair, 0, MAX_CM) or length is None:
        notes.append("Distribuição das cadeiras não informada. Não é possível avaliar a sobra na lateral.")
    elif side and length - side * chair <= 0:
        notes.append(f"Com {side} cadeiras de {chair:g} cm, não há sobra nos {length:g} cm de comprimento.")
    return seats, notes


def compare(products, skus, mercado, *, prices=None, idioma="pt-BR", espaco=None,
            lugares_min=None, com_bracos=None):
    """Compare 2-10 distinct in-stock SKUs in one market. Any invalid SKU rejects the whole request."""
    _codes(skus)
    _check_market(products, mercado, prices)
    _check_space(espaco)
    _check_seats(lugares_min, com_bracos)
    if not isinstance(idioma, str):
        raise ValueError("Informe o idioma.")
    lang = locale(idioma) or "pt-BR"
    _fresh(products.timestamp)

    domestic_market = mercado == "brasil"
    rows = []
    for key in skus:
        offer, link = _offer(products, key, mercado, prices, lang)
        sku = offer["sku"]
        item = products.get(sku)
        size = offer["medidas_peca_cm"]
        disputed = bool(item.get("revisao_dimensional") or item.get("pendencia_medidas"))
        notes = []
        if disputed:
            notes.append("Medidas em revisão. Consulte a fábrica antes de avaliar o encaixe.")
        elif size["comprimento"] is None or size["largura"] is None:
            notes.append("Comprimento ou largura não informados. Confirme com a equipe.")
        if item.get("inclui_base") is False:
            notes.append("Somente o tampo, sem base. A altura instalada depende da base escolhida.")
        elif size["altura"] is None:
            notes.append("Altura não confirmada. Consulte a equipe.")
        if item.get("tipo_vinculo") == "referencia":
            notes.append("O modelo 3D é uma referência aproximada. Confira a peça na ficha.")

        row = {
            "sku": sku,
            # The Portuguese listing sells for Pix, so exports open the international preview.
            "url": link if not domestic_market and lang == "pt-BR" else offer["url"],
            "url_previa": link,
            "disponibilidade": offer["disponibilidade"],
            "preco": offer["preco_brl"] if domestic_market else offer["preco"],
            "moeda": "BRL" if domestic_market else prices.code,
            "medidas_peca_cm": size,
            "medidas_em_revisao": disputed,
        }
        for field in ("inclui_base", "espessura_cm", "peso_peca_kg", "origem_peso"):
            if field in offer:
                row[field] = offer[field]
        disc = round_table(item)
        if disc:
            row["mesa_redonda"] = disc
        if domestic_market:
            row["compra_online"] = offer["compra_online"]
        else:
            row["conferencias_logistica"] = offer["conferencias_logistica"]
        if domestic_market and "arbo_arch" in offer:
            row["arbo_arch"] = offer["arbo_arch"]
        elif not domestic_market and (scene := visit(item, lang, prices)):
            row["arbo_arch"] = scene
        if espaco is not None:
            row["encaixe"] = fit(item, *(espaco[k] for k in SPACE))
        if lugares_min is not None:
            row["lugares_estimados"], extra = _seats(
                item, disputed, size["comprimento"], lugares_min, com_bracos)
            notes += extra
        row["avisos"] = notes
        rows.append(row)

    result = {
        "mercado": mercado,
        "moeda": "BRL" if domestic_market else prices.code,
        "fonte": BASE + FEEDS["products"],
        "gerado_em": products.timestamp,
        "condicao": ALTERNATIVES + (
            "Pix à vista no Brasil. Sem frete, montagem ou reserva." if domestic_market
            else f"{TERMS} Tabela de {prices.day}."),
        "itens": rows,
    }
    if domestic_market:
        result["url_comparacao"] = COMPARE + ",".join(r["sku"] for r in rows)
    else:
        result["tabela"] = prices.info()["tabela"]
        result["data_referencia"] = prices.day
    return result
