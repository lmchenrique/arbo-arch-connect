"""Domestic purchase handoff. No identifiers other than public product codes."""
from datetime import UTC, datetime, timedelta

from .catalog import BASE, scene_link
from .quote import preview


def domestic(products, skus):
    now = datetime.now(UTC)
    stamp = datetime.fromisoformat(products.timestamp or "")
    if not stamp.tzinfo or not now - timedelta(hours=1) <= stamp <= now + timedelta(minutes=2):
        raise ValueError("Catálogo sem atualização confirmada. Consulte a equipe.")
    result = preview(products, skus, "pt-BR")
    rows = result["itens"]
    for row in rows:
        item = products.get(row["sku"])
        row.pop("conferencias_logistica")
        row["compra_online"] = item.get("compra_online") is True
        row["proximo_passo"] = "conferir_carrinho" if row["compra_online"] else "consultar_equipe"
        row["medidas_em_revisao"] = bool(item.get("revisao_dimensional") or item.get("pendencia_medidas"))
        for field in ("categoria", "especie", "acabamento"):
            if item.get(field):
                row[field] = item[field]
        link = scene_link(row["sku"])
        if item.get("arbo_arch") == link:
            row["arbo_arch"] = link
    return {
        "fonte": result["fonte"], "gerado_em": result["gerado_em"], "itens": rows,
        "subtotal_pix_brl": result["subtotal_brl"],
        "url_previa": BASE + "/catalogo-ia/orcamento/#pecas=" + ",".join(r["sku"] for r in rows),
        "condicao": "Prévia de uma unidade por código. Pix à vista no Brasil. Sem frete, montagem, "
                    "reserva ou envio. Confira o estoque e o total no site ou com a equipe.",
        "confirmar": ["acesso ao imóvel", "frete pelo CEP no site", "montagem", "prazo", "pagamento"],
    }


def custom(data, termo="", inicio=0, idioma=None, read_localized=None):
    """Search workshop designs. Without a loader the offline API uses the national snapshot."""
    from .made_to_order import language, lookup
    lang = language(termo, idioma) if read_localized or idioma else "pt-BR"
    if lang != "pt-BR" and read_localized is None:
        raise ValueError("Forneça o índice traduzido ou consulte o catálogo em português.")
    translated = read_localized(lang) if lang != "pt-BR" else None
    return lookup(data, termo, inicio, lang, translated)
