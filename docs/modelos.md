# Do catálogo ao projeto

## Seleção e arquivos

Use `arbo-arch models mesa`. Escolha um registro, confira `medidas_cm` e abra somente os links de `arquivos` que estiverem presentes. Guarde o ID com a cena. Consulte a peça real separadamente pelo SKU. Se o estoque mudar, preserve a composição e ofereça outra peça só depois de comparar medidas, acabamento e valor.

| Formato dos blocos Arbo Arch | Escala | Vertical | Uso |
| --- | --- | --- | --- |
| GLB | metros | +Y | Blender e visualização 3D na web |
| OBJ triangulado | metros | +Y | Geometria para SketchUp e intercâmbio |
| STL | milímetros | +Z | Malha para FreeCAD e outros importadores |

O OBJ usa materiais e texturas externos quando disponíveis. Guarde OBJ, MTL e imagem com os nomes originais na mesma pasta. O importador Ruby abaixo lê apenas a geometria. Antes de apresentar o render, confira o comprimento em X com o indicado no catálogo. Uma borda orgânica pode ter largura variável.

## Blender

Baixe o GLB. A partir da raiz do repositório, execute o comando com o nome do arquivo local e um destino novo.

```sh
blender --background --factory-startup --python-exit-code 1 --python examples/blender_import.py -- mesa.glb estudo.blend
```

O script cria uma cena limpa, conserva a escala, registra o ID pelo nome do arquivo e imprime as dimensões em centímetros. Para preservar o ID, não renomeie o original. Confira a medida, a posição e o material antes de usar a cena.

## SketchUp e FreeCAD

No SketchUp Desktop com Ruby, em um desenho separado, use `load '/caminho/absoluto/examples/arbo_sketchup.rb'` no console Ruby. Selecione Arbo Arch | OBJ no menu de extensões e escolha o arquivo. O script converte (X,Y,Z) em (X,−Z,Y), cria um grupo e mantém a escala. Confira visualmente as faces pequenas. [Referência da API de geometria do SketchUp](https://ruby.sketchup.com/Sketchup/Entities.html)

No FreeCAD, execute `examples/ArboArch.FCMacro` como macro e selecione um STL. A malha abre em um documento novo. Confira as dimensões. Uma malha de estudo não substitui um desenho de fabricação, uma família de Revit ou um sólido paramétrico.

## Assistentes e renderização

No [Claude 3D Builds](https://support.claude.com/en/articles/19151300-get-started-with-claude-3d-builds), importe o OBJ ou STL se o recurso estiver disponível. Informe a unidade e a dimensão de controle. Peça para preservar a geometria e testar a peça no espaço livre. Confira a escala resultante.

Para um planejador inspirado no [Architecture Studio da OpenAI](https://developers.openai.com/showcase/architecture-studio), mantenha planta e cena em um único documento. Registre ID da instância, `modelo_id`, SKU opcional, comprimento, largura, altura, posição no piso e rotação em graus. A planta usa o retângulo do produto. A cena usa o GLB na escala original. Se a referência divergir da peça, apresente ambas as dimensões. Aponte o botão de compra para `url` da peça. Recarregue a ficha antes de orçar.

Em um assistente de imagens, como Gemini ou ChatGPT, anexe a foto autorizada de estúdio, a planta cotada e uma vista do modelo com a câmera escolhida. Informe a direção da luz, o estilo e os elementos a preservar. Compare base, borda, tom e veios após a geração. Mantenha a foto da peça real ao lado do estudo, com o preço vindo da ficha. Essas rotas dependem dos recursos do cliente e não constituem uma integração nativa dessas plataformas.

## English workflow

Run `arbo-arch models mesa` and inspect the available `arquivos` links. Keep the model ID and product SKU separate. Confirm X length and vertical axis after import. GLB and OBJ use metres with +Y up. STL uses millimetres with +Z up. Retain OBJ, MTL and any texture together for material-aware applications.

Use the Blender command above with a local GLB and a new .blend path. In SketchUp Desktop, load `examples/arbo_sketchup.rb` by absolute path in the Ruby console, then select Arbo Arch | OBJ in Extensions. This importer creates a geometry-only group. In FreeCAD, run `examples/ArboArch.FCMacro` and choose a local STL. Inspect scale and faces in each application. These meshes are intended for design studies.

For [Claude 3D Builds](https://support.claude.com/en/articles/19151300-get-started-with-claude-3d-builds), import OBJ or STL where supported and state units and target size. For a planner inspired by [OpenAI Architecture Studio](https://developers.openai.com/showcase/architecture-studio), share the same instance ID, dimensions, position and rotation between plan and scene. Keep indicative geometry separate from the actual SKU. When using an image assistant, supply an authorized studio photograph, dimensioned plan and camera view. Label the output as an illustration, verify visual details and fetch current terms from the product page.
