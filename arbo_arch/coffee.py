"""Geometry for one stock coffee table. No assumption about a comfortable aisle."""
from .catalog import _positive


def footprint(item):
    if (not item or item.get("categoria") != "Mesa de Centro" or item.get("inclui_base") is False
            or item.get("disponibilidade") != "em_estoque" or item.get("revisao_dimensional")
            or item.get("pendencia_medidas") or item.get("confirmar_medidas")):
        return None
    size, profile = item.get("medidas_cm") or {}, item.get("perfil_largura_cm") or {}
    if not isinstance(size, dict) or not isinstance(profile, dict):
        return None
    x, y = size.get("comprimento"), size.get("largura")
    if _positive(x) and _positive(y):
        return [x, max([y, *filter(_positive, profile.values())])]
    return None


def place(size, span, depth, sofa_gap, aisle):
    if size is None:
        return None
    x, y = size
    for angle, across, along in ((0, x, y), (90, y, x)):
        gap = depth - sofa_gap - along
        if across <= span + 1e-8 and gap + 1e-8 >= aisle:
            return dict(rotacao_graus=angle, paralelo_sofa_cm=across, perpendicular_sofa_cm=along,
                        sobra_lateral_total_cm=max(0, round(span-across, 6)),
                        passagem_oposta_real_cm=max(0, round(gap, 6)))
    return None
