# Do catálogo ao projeto

## Seleção e arquivos

Use `arbo-arch models mesa`. Escolha um registro, confira `medidas_cm` e abra somente os links de `arquivos` que estiverem presentes. Guarde o ID com a cena. Consulte a peça real separadamente pelo SKU. Se o estoque mudar, preserve a composição e ofereça outra peça só depois de comparar medidas, acabamento e valor.

| Formato dos blocos Arbo Arch | Escala | Vertical | Uso |
| --- | --- | --- | --- |
| GLB | metros | +Y | Blender e visualização 3D na web |
| SKP com textura | componente 1:1 | +Z | SketchUp Pro 2021 |
| DAE e JPG em ZIP | metros | +Z | COLLADA |
| DWG 2D e DXF | milímetros | plano XY | Planta, frente e lateral em camadas distintas |
| DWG 3D | milímetros | +Z | Malha de faces triangulares sem textura |
| IFC4 | milímetros | +Z | Referência BIM para conferência de volumes |
| OBJ triangulado | metros | +Y | Geometria para SketchUp e intercâmbio |
| STL | milímetros | +Z | Malha para FreeCAD e outros importadores |

Para uma planta, use a camada PLANTA e o campo `arquivos.dwg`. Para o volume, use `arquivos.dwg_3d`. Confira a escala com o lado maior de uma referência conhecida. MJ-300 mede 3.000 mm de comprimento. Para um tampo avulso, considere a espessura da madeira e projete a altura de instalação à parte. Confira o [índice DWG](https://www.arboreal.com.br/modelos/arquivos/dwg/catalogo.json) e o [guia de inserção](https://github.com/lmchenrique/arbo-modelos-3d/blob/main/cad/README.md).

O OBJ usa materiais e texturas externos quando disponíveis. Guarde OBJ, MTL e imagem com os nomes originais na mesma pasta. O importador Ruby abaixo lê apenas a geometria. Antes de apresentar o render, confira o comprimento em X com o indicado no catálogo. Uma borda orgânica pode ter largura variável.

## Do IFC ao orçamento

[Pacote IFC4](https://img.arboreal.com.br/arbo-arch/bim-97-v1/arboreal-ifc4-97.zip) · [Índice BIM](https://img.arboreal.com.br/arbo-arch/bim-97-v1/catalogo-bim.json) · [Piloto pyRevit](https://github.com/lmchenrique/arbo-modelos-3d/tree/v1.8.0/revit)

Guarde no projeto o código da referência em IFC. Para consultar o estoque brasileiro, rode o [exemplo em Python](../examples/bim.py) na raiz do repositório. Na primeira consulta, procure apenas peças vinculadas ao bloco.

```sh
python3 -m examples.bim MJ-240 --comprimento-cm 250 --largura-cm 115 --teto-brl 15000
```

Os limites em centímetros são da peça, com a circulação já descontada por quem fez o projeto. O valor máximo em reais vale por alternativa. O programa compara a maior largura informada, inclusive quando supera a nominal. As diferenças que aparecem no resultado estão em milímetros. Um número positivo indica que a peça é maior que o bloco naquele eixo.

Se o cliente aceitar outra referência da fábrica com o mesmo padrão, acrescente `--mesmo-padrao`. Se aceitar outros modelos de mesa de jantar, use `--outras-mesas` no lugar dessa opção. Confira `outra_referencia`, `mesmo_padrao` e a ficha de cada opção. Quando a referência mudar, troque o bloco e refaça o estudo de circulação com as medidas da peça real.

```sh
python3 -m examples.bim MJ-240 --comprimento-cm 250 --largura-cm 115 --teto-brl 15000 --outras-mesas
```

São exibidas até três sugestões. Primeiro vêm as ligadas ao bloco, depois as do mesmo padrão. Dentro de cada grupo, pesam a proximidade das medidas e em seguida o preço. Use o link de comparação para o cliente escolher uma peça. Abra a prévia individual para conferir o preço Pix, sem frete ou montagem. Confirme altura, base, acesso e disponibilidade. A consulta exclui tampos identificados como avulsos e medidas em revisão. Se nenhuma peça atender, há um caminho para pedir sob medida sem atribuir o preço de outra peça à encomenda. A execução não envia pedidos nem reserva estoque.

## Blender

Baixe o GLB. A partir da raiz do repositório, execute o comando com o nome do arquivo local e um destino novo.

```sh
blender --background --factory-startup --python-exit-code 1 --python examples/blender_import.py -- mesa.glb estudo.blend
```

O script cria uma cena limpa, conserva a escala, registra o ID pelo nome do arquivo e imprime as dimensões em centímetros. Para preservar o ID, não renomeie o original. Confira a medida, a posição e o material antes de usar a cena.

## SketchUp e FreeCAD

Para SketchUp, baixe o link `arquivos.skp` da ficha do bloco. A ferramenta `montar_projeto` devolve esse link em `arquivos_referencia.skp`. A textura já está no componente. Confira o [índice de 63 modelos](https://www.arboreal.com.br/modelos/arquivos/sketchup/catalogo.json) e o [guia de importação](https://github.com/lmchenrique/arbo-modelos-3d/tree/main/intercambio). Para COLLADA, extraia o DAE e o JPG de `arquivos.dae_zip` na mesma pasta. Prefira o SKP para manter detalhes pequenos de MC-110, MC-140 e AP-120.

Se precisar testar o exemplo de importador OBJ com Ruby, em um desenho separado, use `load '/caminho/absoluto/examples/arbo_sketchup.rb'` no console Ruby. Selecione Arbo Arch | OBJ no menu de extensões e escolha o arquivo. O script converte (X,Y,Z) em (X,−Z,Y), cria um grupo e mantém a escala. Confira visualmente as faces pequenas. [Referência da API de geometria do SketchUp](https://ruby.sketchup.com/Sketchup/Entities.html)

No FreeCAD, execute `examples/ArboArch.FCMacro` como macro e selecione um STL. A malha abre em um documento novo. Confira as dimensões. Uma malha de estudo não substitui um desenho de fabricação, uma família de Revit ou um sólido paramétrico.

## Assistentes e renderização

No [Claude 3D Builds](https://support.claude.com/en/articles/19151300-get-started-with-claude-3d-builds), importe o OBJ ou STL se o recurso estiver disponível. Informe a unidade e a dimensão de controle. Peça para preservar a geometria e testar a peça no espaço livre. Confira a escala resultante.

Para um planejador inspirado no [Architecture Studio da OpenAI](https://developers.openai.com/showcase/architecture-studio), mantenha planta e cena em um único documento. Registre ID da instância, `modelo_id`, SKU opcional, comprimento, largura, altura, posição no piso e rotação em graus. A planta usa o retângulo do produto. A cena usa o GLB na escala original. Se a referência divergir da peça, apresente ambas as dimensões. Aponte o botão de compra para `url` da peça. Recarregue a ficha antes de orçar.

Em um assistente de imagens, como Gemini ou ChatGPT, anexe a foto autorizada de estúdio, a planta cotada e uma vista do modelo com a câmera escolhida. Informe a direção da luz, o estilo e os elementos a preservar. Compare base, borda, tom e veios após a geração. Mantenha a foto da peça real ao lado do estudo, com o preço vindo da ficha. Essas rotas dependem dos recursos do cliente e não constituem uma integração nativa dessas plataformas.

## English workflow

Run `arbo-arch models mesa` and inspect the available `arquivos` links. Keep the model ID and product SKU separate. Confirm X length and vertical axis after import. GLB and OBJ use metres with +Y up. STL uses millimetres with +Z up. Retain OBJ, MTL and any texture together for material-aware applications.

Use the Blender command above with a local GLB and a new .blend path. For SketchUp, use `arquivos.skp` for a ready-to-use textured component, or extract the DAE and JPEG from `arquivos.dae_zip` together. If testing the optional OBJ importer in SketchUp Desktop, load `examples/arbo_sketchup.rb` by absolute path in the Ruby console, then select Arbo Arch | OBJ in Extensions. This importer creates a geometry-only group. In FreeCAD, run `examples/ArboArch.FCMacro` and choose a local STL. Inspect scale and faces in each application. These meshes are intended for design studies.

For [Claude 3D Builds](https://support.claude.com/en/articles/19151300-get-started-with-claude-3d-builds), import OBJ or STL where supported and state units and target size. For a planner inspired by [OpenAI Architecture Studio](https://developers.openai.com/showcase/architecture-studio), share the same instance ID, dimensions, position and rotation between plan and scene. Keep indicative geometry separate from the actual SKU. When using an image assistant, supply an authorized studio photograph, dimensioned plan and camera view. Label the output as an illustration, verify visual details and fetch current terms from the product page.
