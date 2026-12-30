"""Prepare a read-only export preview. Inputs are limited to public catalogue identifiers."""
import math
import re
from decimal import Decimal

from .catalog import BASE, FEEDS
from .languages import locale, localize


def _measure(value):
    return value if type(value) in (int, float) and 0 < value < 1e6 else None


def _piece(item, lang):
    """Unpacked dimensions are for intake only, never a carrier rate request."""
    source = item.get("medidas_cm") or {}
    profile = item.get("perfil_largura_cm") or {}
    if not isinstance(source, dict) or not isinstance(profile, dict):
        raise ValueError("Confira a ficha da peça.")
    dims = {key: _measure(source.get(key)) for key in ("comprimento", "largura", "altura")}
    dims["largura"] = max(filter(None, (dims["largura"], _measure(profile.get("maior")))), default=None)
    top = item.get("inclui_base") is False
    if top:
        dims["altura"] = None
    side = _measure(item.get("espessura_cm")) if top else dims["altura"]
    weight = _measure(item.get("peso_kg"))
    state = "ausente" if not weight else ("informado" if item.get("peso_estimado") is False else "estimado_ou_a_confirmar")
    flags = []
    disputed = bool(item.get("revisao_dimensional") or item.get("pendencia_medidas"))
    if disputed:
        flags.append("medidas_em_revisao")
    if disputed or not all((dims["comprimento"], dims["largura"], side)):
        flags.append("conferir_medidas_da_peca")
    if state != "informado":
        flags.append("conferir_peso_da_peca")
    if weight and weight > 68:
        flags.append("peso_do_produto_acima_de_68_kg")
    if any(v and v > 243 for v in (dims["comprimento"], dims["largura"], side)):
        flags.append("lado_do_produto_acima_de_243_cm")
    localized = localize(item, lang)
    return {
        # A large side still warrants a shipping check, but disputed figures
        # cannot be used as a layout, packing list or carrier rate input.
        "medidas_peca_cm": dict.fromkeys(dims) if disputed else dims,
        "peso_peca_kg": weight,
        "origem_peso": state,
        "conferencias_logistica": flags,
        **{k: localized[k] for k in ("modelo_url_localizada", "idioma_modelo") if k in localized},
    }


def preview(products, skus, idioma, *, mcp=False):
    lang = locale(idioma) or "pt-BR"
    if (not isinstance(skus, list) or not 1 <= len(skus) <= 10 or
            not all(isinstance(s, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", s) for s in skus) or
            len({s.lower() for s in skus}) != len(skus)):
        raise ValueError("Escolha de 1 a 10 códigos públicos diferentes.")
    base = BASE + "/internacional/" + ("" if lang == "pt-BR" else lang.lower() + "/")
    delivery = base + ("entrega/" if lang == "pt-BR" else "delivery/")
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
                     **_piece(item, lang),
                     **{k: item[k] for k in ("inclui_base",) if k in item},
                     **({"espessura_cm": _measure(item["espessura_cm"])} if "espessura_cm" in item
                        and not item.get("revisao_dimensional") and not item.get("pendencia_medidas") else {})})
    return {"fonte": BASE + FEEDS["products"], "gerado_em": products.timestamp,
            "idioma": lang, "itens": rows, "subtotal_brl": float(total),
            "url_projeto": base + "#quote=" + ",".join(r["sku"] for r in rows),
            "url_previa": base + "#quote=" + ",".join(r["sku"] for r in rows) + ("&via=mcp" if mcp else ""),
            "exportacao": {
                "situacao": "aguarda_cotacao",
                "frete_incluido": False,
                "prazo_confirmado": False,
                "demonstracao": {
                    "url": delivery,
                    "embalagem": delivery + "#cena-2",
                    "recebimento": delivery + "#cena-6",
                    "montagem": delivery + "#cena-7",
                    "modelo_ilustrativo": "mj-240",
                    "aplicavel_como_especificacao_do_sku": False,
                    "aviso": "A animação mostra um exemplo. Não derive volumes nem prazo para o pedido. "
                             "Confirme transporte interno e montagem na proposta."
                },
                "conferir_acesso": ["ponto_de_entrega", "vao_livre_das_portas", "curvas_e_patamares",
                                    "porta_cabine_e_capacidade_do_elevador", "horarios_do_edificio",
                                    "transporte_ate_o_comodo", "montagem"],
                "conferir_medidas": [r["sku"] for r in rows
                                      if "conferir_medidas_da_peca" in r["conferencias_logistica"]],
                "verificar_carga_especial": [r["sku"] for r in rows if any(
                    v.startswith(("peso_do_produto_", "lado_do_produto_")) for v in r["conferencias_logistica"])],
                "destino_na_previa": ["pais", "cidade", "codigo_postal"],
                "confirmar_com_logistica": ["quantidade_de_volumes", "medidas_externas_por_volume",
                    "peso_bruto_por_volume", "embalagem", "origem_da_madeira", "restricoes_no_destino",
                    "descarga", "acesso_ao_imovel", "frete", "impostos", "prazo"],
                "aviso": "O peso e as medidas são da peça sem embalagem. Os sinais de carga especial "
                         "são critérios de triagem interna, não limites da transportadora. "
                         "Sem confirmação de serviço, entrega interna ou trânsito em sete dias."
            },
            "condicao": "Referência Pix no Brasil. Embalagem, frete, impostos e prazo a confirmar. "
                        "Sem reserva ou envio. Abra a prévia para conferir as peças e informar o destino."}
