"""Same contract on the optional local MCP and the hosted read-only connection."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool

from .comparison import compare
from .export_prices import ExportPrices

Cm = Annotated[float, Field(gt=0, le=100000, strict=True, allow_inf_nan=False)]
Sku = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")]


class Espaco(BaseModel):
    model_config = ConfigDict(extra="forbid")
    comprimento_cm: Cm
    largura_cm: Cm
    folga_cm: Cm


def register_comparison(server, read, load, load_prices):
    @server.tool(annotations=read)
    def comparar_pecas(
        skus: Annotated[list[Sku], Field(min_length=2, max_length=10)],
        mercado: Literal["brasil", "exportacao"],
        idioma: str = "pt-BR",
        moeda_exportacao: Annotated[str, Field(pattern=r"^[A-Za-z]{3}$")] | None = None,
        espaco: Espaco | None = None,
        lugares_min: Annotated[int, Field(strict=True, ge=1, le=100)] | None = None,
        com_bracos: StrictBool | None = None,
    ) -> dict[str, object]:
        """Compare 2-10 in-stock alternatives, one price each. Never add their prices.
        Brazil: share the full url_comparacao including #comparar=. Export: ask for
        moeda_exportacao (even BRL) and share each item's individual url_previa instead.
        Use espaco for rectangular room dimensions and requested table-to-wall clearance in cm.
        Pass lugares_min and com_bracos together for estimated seats.
        mesa_redonda appears only for a confirmed round outline. Check height, leg placement
        and arm clearance separately. Never guarantee fit or delivery. No personal details."""
        if (mercado == "exportacao") != (moeda_exportacao is not None):
            raise ValueError("Informe a moeda somente para exportação, inclusive se for BRL.")
        products = load()
        prices = None
        if moeda_exportacao is not None:
            book = load_prices()
            if isinstance(book, dict) and book.get("gerado_em") != products.timestamp:
                # Stock can rotate between the two reads. Retry one complete pair.
                products, book = load(), load_prices()
            prices = ExportPrices(book, moeda_exportacao, products.timestamp)
        return compare(products, skus, mercado, prices=prices, idioma=idioma,
                       espaco=espaco.model_dump() if espaco else None,
                       lugares_min=lugares_min, com_bracos=com_bracos)
