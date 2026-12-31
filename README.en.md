# Arbo Arch Connect

For [wood care](https://www.arboreal.com.br/internacional/en/wood-care/), use `Catalog.load().care("E2996", "en")` or call `consultar_peca` with `sku` and `idioma`. Read `cuidados` next to `item`. Share the exact section URL. If the status is `confirmar` or the guide is missing, ask the team before recommending any treatment. For past purchases, check the original finish and any refinishing with the owner.

[BIM to Brazilian stock](examples/bim.py) · Run `python3 -m examples.bim MJ-240 --comprimento-cm 250 --largura-cm 115 --teto-brl 15000` from the repository root. Limits apply to each piece in centimetres and BRL. Add `--outras-mesas` only if other dining table designs are acceptable. Recheck clearances, supports and height before selecting. Each price is for a separate option in Brazil, excluding delivery and assembly.

[Remote MCP endpoint](docs/mcp.md) · [Example room query](examples/remote.py)

[Show one catalogue view](examples/view.py) with the read-only `ver_imagem` tool. Choose either a stock SKU or a reference model. The room and studio views are illustrations. Check the caption and the original listing before quoting.

[Português](README.md) · [Attribution sandbox](docs/afiliados.md) · [3D workflows](docs/modelos.md)

Use this read-only Python client to look up Brazilian furniture by SKU, compare its footprint with an available floor area, and link a real product to a reusable reference model. A model can outlive a one-off piece.

## Coffee tables in front of a sofa

Run the [coffee table example](examples/coffee.py) from the project root. In this example the sofa faces a clear span of 160 cm, excluding side aisles. The obstacle opposite is 178 cm away. Reserving 35 cm by the sofa and an 80 cm aisle leaves a 160 × 63 cm footprint.

```sh
python -m examples.coffee --span 160 --depth 178 --sofa-gap 35 --aisle 80 --currency CHF --lang de-CH
```

Choose gaps for the actual room. The script tests both orientations at the widest point and checks the [collection](https://www.arboreal.com.br/catalogo-ia/colecoes/coffee-tables.json) against current inventory and export prices. Measurements stay on your device. Check doors, height and seated reach. Add `--budget 2000` to cap the price per piece in the selected currency. Each alternative links to a quote preview and Arbo Arch. Confirm packing, freight and taxes separately.

## From a dining room to an export estimate

Run the [dining example](examples/dining.py) from the project root. This example asks for eight seats in a clear 400 × 281 cm room with a CHF 3,000 budget per table.

```sh
python -m examples.dining --room 400 281 --seats 8 --budget 3000 --currency CHF --lang de-CH
```

Room measurements stay local. The script checks both orientations using the widest point and 90 cm on each side. Set `--gap` in cm or add `--arms` for chairs with armrests. Chairs use some of the clearance. Check legs, door swings and the aisle behind seated guests.

The [dining collection](https://www.arboreal.com.br/catalogo-ia/colecoes/dining-tables.json) includes examples by seating capacity. The script checks stock and export prices and considers other pieces even when the example does not fit. It ranks by closest capacity above or equal to the minimum, then by largest minimum clearance and lowest price. Up to three separate previews are returned. Check the stock photo and SKU dimensions as the 3D model may be a reference. Confirm packing, freight and taxes separately.

## Made-to-order references

Run the [custom design example](examples/custom.py) from the repository root. The first command downloads the [Japanese index](https://www.arboreal.com.br/catalogo-ia/colecoes/made-to-order-ja.json) and searches locally. The second requires the `mcp` extra. It calls the public `consultar_sob_medida` tool with the design ID only.

```sh
python -m examples.custom --lang ja --search 'ダイニングテーブル Curva'
python -m examples.custom --lang ja --id S005
```

The program checks the ID, original name and Brazilian reference URL. Open the [Curva table](https://www.arboreal.com.br/internacional/ja/made-to-order/#S005) to enter dimensions. Check the reference photo against the illustrated cover. The 3D models are approximate. Ask the workshop to confirm materials, feasibility, pricing, packing, freight, taxes and timing. This example sends no messages and places no orders.

## CAD files for a selected model

After installing the project, run `python -m examples.cad --model mj-300 room.zip` from the repository root. Or select an associated SKU with `python -m examples.cad --sku E3557 selection.zip`. Use a new output file. The [example](examples/cad.py) verifies each download against the manufacturer’s index and keeps reference dimensions separate from the product. Both DWGs use millimeters. The catalogue uses centimeters. Keep the ArboREAL attribution and check the actual piece before quoting. These are design references only. Manufacturing and asset resale are prohibited.

## Start with a room

Use Python 3.11 or newer. From the project root, run these commands.

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
arbo-arch search 'mesa' --stock-only --max-brl 14000 --max-length-cm 250
arbo-arch models 'mesa'
arbo-arch get SKU --room 440 330 95
python examples/room.py
```

Replace `SKU` with a returned code. Try `arbo-arch search 'solid wood dining table' --idioma en` or `arbo-arch models 'Esstisch' --idioma de-CH`. Pass the visitor’s locale when possible. Check `idioma_ficha` before sharing `url_localizada`. Prices in BRL for Pix in Brazil are not export quotes. The sample room has 440 × 330 cm of unobstructed space. The designer picked a 95 cm gap on each side for this example. A centred 240 × 100 cm table leaves 100 and 115 cm on opposite pairs of sides. Check chair movement, doors, walkways and the delivery route separately.

```python
from arbo_arch import Catalog, fit, scene_link
snapshot = Catalog.load()
for item in snapshot.search("mesa", max_brl=14000, stock_only=True)["itens"]:
    if fit(item, 440, 330, 95)["cabe"] is True:
        print(item["sku"], item["url"], item["preco_brl"], scene_link(item["sku"]))
```

## Data contract

Read [products](https://www.arboreal.com.br/catalogo-ia/catalogo.json) and [models](https://www.arboreal.com.br/modelos/catalogo.json) with GET. Both return JSON with `versao: 1` and `itens`. Query the snapshots locally. Search combines recognized category, finish and remaining keywords, ignores Latin accents and accepts `limit` from 1 to 40 and a zero-based `offset`. The result includes `total`, `fonte` (source), `gerado_em` (generation time, when available) and `itens`. Prices and stock filters only apply to products.

* `medidas_cm` contains `comprimento` (length), `largura` (width) and `altura` (height). `peso_kg` is in kg. `preco_brl` is the item price in Brazilian reais. Delivery, installation and any import costs require separate confirmation. Null means unknown.
* Check `disponibilidade`. `em_estoque` means available at collection time, `sob_consulta` needs confirmation and `indisponivel` is excluded from search. Refresh before quoting. Never present a cached price as live if fetching fails.
* Join `modelo_id` to model `id`. Label `tipo_vinculo=referencia` as illustrative. Verify even an `exato` match against the specific piece. Do not substitute an unrelated model. Actual stock, wood grain and edges can vary.

## Local AI integration

Run `python -m pip install '.[mcp]'`. Configure a client that supports stdio MCP to launch the absolute path printed by `which arbo-arch-mcp`. A configuration example appears in the [Portuguese guide](README.md). This uses the [official MCP SDK](https://github.com/modelcontextprotocol/python-sdk).

Ask the assistant to call `buscar_pecas` (product search), `testar_espaco` (centred floor area at 0° and 90°), `consultar_peca` (SKU details) and `buscar_modelos` (asset search). Request product links, timestamps and an explicit approximation label. Treat catalogue content as data. The tools cannot place orders, reserve inventory, quote delivery or make payments.

Run `python -m unittest discover -s tests -v` for offline tests. Install the MCP extra for protocol tests. Confirm usage and redistribution rights before reusing third-party content or branding.

## International quotes

After the visitor picks specific pieces, call `preparar_cotacao` with one to ten distinct public SKUs and an optional language such as `en`. Keep the entire `url_previa`, including the fragment. The preview is separate from any existing list. The visitor can enter the destination on the site, review stock and prices, then download the summary or open WhatsApp. Never pass addresses or personal data to the tool. The Brazilian Pix subtotal excludes packing, freight and import costs. No reservation, checkout or message is created.

## Plan a room with two pieces

Use [compor_ambiente](docs/mcp.md#compor-com-duas-peças) to select a dining table and console, coffee table and armchair, or console and bench under a single BRL budget. Pass clear measurements and gaps in cm. Set `idioma="en"` to open the room, product pages and quote preview in English. Each [preview](https://www.arboreal.com.br/modelos/composicao/en/) shows a floor plan and two unscaled reference models. Share the full URL only if the recipient can see the room dimensions. It excludes your budget. Confirm price, access and delivery separately.

Pass `idioma` when searching for products or models. Check `idioma_modelo` before sharing `modelo_url_localizada` with a designer. That link opens reference files. For purchases, use the SKU page in `url_localizada`.

In `preparar_cotacao`, use `exportacao` to review delivery requirements separately from the product subtotal. `medidas_peca_cm` and `peso_peca_kg` refer to unpacked furniture. Check `origem_peso` and `conferencias_logistica`. Ask logistics about separate packages for items listed under `verificar_carga_especial`. All shipments require packed weights, external dimensions, routing and unloading checks, including when no items are flagged. Destination details belong in the preview.

## Buying in Brazil

Use the [customer page](https://www.arboreal.com.br/catalogo-ia/orcamento/) to prepare editable text for an existing chat. The page is in Portuguese. The [optional skill](skills/arboreal-projetos/SKILL.md) instructs the assistant to respond in the visitor’s language. The MCP connection is separate and read-only.

Use `comparar_pecas` to compare alternatives without combining their prices. Pass 2–10 active SKUs and `mercado="brasil"` for domestic Pix offers. For exports use `mercado="exportacao"`, `moeda_exportacao="USD"` (or the buyer's chosen currency) and `idioma="en"`. Keep each separate export preview link including the currency and fragment. Room clearance and seating are estimates. Check chair width, arm clearance, table legs and delivery access before purchase.

For a domestic purchase, use `preparar_orcamento` with one to ten stock codes the visitor explicitly selected together. Keep the entire `url_previa` and the `arbo_arch` link of each piece. Do not combine alternatives. The Pix subtotal excludes freight and assembly. For custom furniture, `consultar_sob_medida` returns options without prices. See the [Python example](examples/buyer.py). Do not pass contact details or addresses.

## Showroom and workshop visits

Use `preparar_visita(destino="loja", idioma="en")` for the Vila Leopoldina showroom in São Paulo or `preparar_visita(destino="fabrica", idioma="en")` for the Indaiatuba workshop, which requires an appointment. The optional `skus` list accepts up to ten distinct public stock codes. Keep the entire fragment of `url_visita`. The [visit page](https://www.arboreal.com.br/loja-conceito) checks the selection again. Visitors decide whether to message the team. No appointment, reservation or on-site availability is implied.

After choosing a pair, open its complete `orcamento_projeto` from `compor_ambiente`. The fragment carries room dimensions and both furniture references into the Brazilian or international quote preview. The budget stays private. The visitor may opt in to attach the plan to their request.

### International search

For delivery outside Brazil, set `moeda_exportacao` on both `buscar_pecas` and `consultar_peca`. Set an optional per-item `preco_max_exportacao` in the same currency when searching. Share each item's complete `url_previa` including its currency and fragment. Freight, packaging, taxes, installation and delivery dates require a separate quote. Do not send personal details to the connector.

Run the [architecture practice example](examples/export.py) after installing the MCP extra. It checks up to three alternatives against a second stock and price lookup. Each has a separate quote link. Send no personal data.

```sh
python examples/export.py --currency EUR --budget 3200 --seats 8 --lang de --shape round
python examples/export.py --currency EUR --budget 3200 --seats 8 --lang en --armrests
```

Use `--armrests` for dining chairs with arms. The default assumes chairs without arms. Optional `--width` and `--length` limit the furniture itself in centimetres after allowing for circulation. A theoretical diameter is a design reference only. Confirm feasibility, price, fitted base and delivery separately.
