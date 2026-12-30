"""Use the same sofa geometry in both MCP transports, before counting and paging."""
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from .catalog import Catalog, scene_link
from .coffee import footprint, place
from .export_search import search_export, with_sofa
from .project import brief

Distance = Annotated[float, Field(strict=True, gt=0, le=10000, allow_inf_nan=False)]
Gap = Annotated[float, Field(strict=True, ge=0, le=10000, allow_inf_nan=False)]


class Sofa(BaseModel):
    model_config = ConfigDict(extra="forbid")
    trecho_livre_cm: Distance = Field(description="Clear span along the sofa, excluding side aisles.")
    profundidade_total_cm: Distance = Field(description="From sofa front to opposite obstacle, before subtracting gaps.")
    vao_sofa_cm: Gap = Field(description="Requested gap by the sofa. Zero only if explicit.")
    passagem_oposta_cm: Gap = Field(description="Requested minimum opposite aisle. Zero only if explicit.")


def choose(room, products, read_prices, text, domestic_cap, length, width, limit, offset,
           language, currency, export_cap, seats, arms):
    room = Sofa.model_validate(room)
    span, depth = room.trecho_livre_cm, room.profundidade_total_cm
    gap, aisle = room.vao_sofa_cm, room.passagem_oposta_cm
    if depth - gap - aisle <= 1e-8:
        raise ValueError("O vão e a passagem ocupam toda a profundidade. Confira as medidas.")
    if seats is not None or arms:
        raise ValueError("Use lugares e braços apenas para mesas de jantar.")
    placements, items = {}, []
    for item in products.items.values():
        placement = place(footprint(item), span, depth, gap, aisle)
        if placement:
            placements[item["sku"]] = placement
            items.append(item)
    items.sort(key=lambda i: (-i["medidas_cm"]["comprimento"], i["sku"]))
    subset = Catalog(dict(versao=1, moeda="BRL", gerado_em=products.timestamp, itens=items))
    if currency is not None:
        result = search_export(subset, read_prices(), currency, text, export_cap,
                               length, width, limit, offset, language)
    else:
        result = subset.search(text, domestic_cap, length, width, True, limit, offset, language)
        result["moeda"] = "BRL"
        result["itens"] = [brief(row) for row in result["itens"]]
    for row in result["itens"]:
        row["arbo_arch"] = (with_sofa(row, span, depth, gap, aisle) if currency is not None
                            else scene_link(row["sku"]))
        row["encaixe_sofa"] = placements[row["sku"]]
    result["espaco_sofa"] = {**room.model_dump(), "profundidade_util_cm": round(depth-gap-aisle, 6)}
    result["criterio_sofa"] = (
        "Uma mesa por vez, em ordem de comprimento decrescente. O lado paralelo ao sofá cabe no trecho livre. "
        "Teste pelo retângulo máximo, com giro de 90° se necessário. A sobra lateral é total. "
        "Confirme circulação, altura, alcance, cantos e abertura de portas. Não somar as alternativas.")
    return result
