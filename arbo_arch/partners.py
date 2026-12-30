"""Attribution convention for merchant-issued identifiers. No payout authority."""
import re
from urllib.parse import urlencode
from .catalog import BASE


def _canonical(sku, partner_code, channel):
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,40}", partner_code):
        raise ValueError("Código público inválido.")
    if channel not in ("projeto", "catalogo", "bloco", "assistente"):
        raise ValueError("Canal desconhecido.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", sku):
        raise ValueError("SKU inválido.")
    return BASE + "/loja/" + sku + "?" + urlencode({
        "utm_source": "arbo_afiliados", "utm_medium": "referral",
        "utm_campaign": partner_code, "utm_content": channel,
    })


def affiliate_link(item, partner_code, channel="projeto"):
    link = item.get("url", "")
    if not re.fullmatch(r"https://www\.arboreal\.com\.br/loja/[A-Za-z0-9_-]+/?", link):
        raise ValueError("É preciso usar uma ficha oficial direta.")
    sku = link.rstrip("/").split("/")[-1]
    if sku.casefold() != str(item.get("sku", "")).casefold():
        raise ValueError("A ficha não corresponde ao código.")
    if item.get("disponibilidade") != "em_estoque":
        raise ValueError("Não foi confirmada disponibilidade no catálogo.")
    return _canonical(sku, partner_code, channel)
