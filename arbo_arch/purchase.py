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


def custom(data, termo="", inicio=0):
    """Return only the public reference and options, never a made-to-order price."""
    from unicodedata import normalize
    def words(text):
        return normalize("NFKD", text.casefold()).encode("ascii", "ignore").decode().split()
    if inicio < 0 or len(termo) > 60:
        raise ValueError("Use o nome do modelo ou seu código.")
    options = []
    for row in data["itens"]:
        code = row["id"]
        if not (code.isascii() and code.isalnum() and row["url"] == BASE + "/sob-medida#" + code):
            raise ValueError("Referência inválida. Consulte a equipe.")
        keys = words(" ".join(str(row.get(k) or "") for k in ("id", "nome", "descricao")))
        if not all(w in keys for w in words(termo)):
            continue
        options.append({k: row[k] for k in ("id", "nome", "descricao", "url", "medida_referencia", "opcoes") if k in row})
    return {"referencias": options[inicio:inicio+10], "total": len(options),
            "proximo_inicio": inicio+10 if len(options)>inicio+10 else None, "preco_brl": None, "url": BASE + "/sob-medida",
            "arbo_arch": BASE + "/3D", "fonte": BASE + "/catalogo-ia/sob-medida.json",
            "levantar": ["uso e lugares", "medidas em cm e espaço livre", "espécie", "borda",
                         "espessura", "acabamento", "tampo ou móvel completo", "base e fixação", "acesso e montagem"],
            "condicao": "Referências de encomenda. Pergunte só o que faltar. A fábrica confirma viabilidade, "
                        "preço e prazo. Não atribua o preço de uma peça de estoque a uma encomenda."}
