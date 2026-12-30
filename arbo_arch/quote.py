"""Prepare a read-only export preview. Inputs are limited to public catalogue identifiers."""
import math
import re
from decimal import Decimal

from .catalog import BASE, FEEDS
from .languages import locale


def preview(products, skus, idioma):
    lang = locale(idioma) or "pt-BR"
    if (not isinstance(skus, list) or not 1 <= len(skus) <= 10 or
            not all(isinstance(s, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", s) for s in skus) or
            len({s.lower() for s in skus}) != len(skus)):
        raise ValueError("Escolha de 1 a 10 códigos públicos diferentes.")
    base = BASE + "/internacional/" + ("" if lang == "pt-BR" else lang.lower() + "/")
    total = Decimal(0)
    rows = []
    for key in skus:
        item = products.get(key) or {}
        sku = item.get("sku", "")
        price = item.get("preco_brl")
        url = BASE + "/loja/" + sku if lang == "pt-BR" else base + "p/" + sku + "/"
        if (not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", sku)
                or sku.lower() != key.lower() or item.get("disponibilidade") != "em_estoque"
                or type(price) not in (int, float) or not math.isfinite(price) or price <= 0
                or not item.get("foto_peca") or (item.get("fichas_por_idioma") or {}).get(lang) != url):
            raise ValueError("Seleção incompleta. Confira cada ficha e peça uma nova seleção antes de cotar.")
        value = Decimal(str(price))
        if value != value.quantize(Decimal("0.01")):
            raise ValueError("Confirme o preço com a equipe.")
        total += value
        rows.append({"sku": sku, "url": url, "preco_brl": price, "disponibilidade": "em_estoque",
                     **{k: item[k] for k in ("inclui_base", "espessura_cm") if k in item}})
    return {"fonte": BASE + FEEDS["products"], "gerado_em": products.timestamp,
            "idioma": lang, "itens": rows, "subtotal_brl": float(total),
            "url_previa": base + "#quote=" + ",".join(r["sku"] for r in rows),
            "condicao": "Referência Pix no Brasil. Embalagem, frete, impostos e prazo a confirmar. "
                        "Sem reserva ou envio. Abra a prévia para conferir as peças e informar o destino."}
