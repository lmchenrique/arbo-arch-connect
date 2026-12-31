# Arbo Arch pelo assistente de projetos

O endereço para um cliente de MCP remoto é `https://www.arboreal.com.br/catalogo-ia/mcp`. Escolha a opção de adicionar servidor compatível com Streamable HTTP, sem chave. Revise quais consultas você autoriza. Acesse o [manual no navegador](https://www.arboreal.com.br/catalogo-ia/#conectar-mcp) se o cliente não oferecer essa função. Esta conexão é opcional. Ela não instala uma extensão no computador.

O serviço tem acesso aos catálogos públicos de peças, blocos e encomendas. Use apenas os termos da peça, medidas livres, folga desejada e preço máximo. Evite incluir dados de quem compra ou imagens da casa. Não envie documentos, chaves, endereços, cadastros ou histórico de atendimento. Prefira a opção [local](../README.md) para processar os parâmetros do projeto no computador do escritório.

## Pedido de um arquiteto

“Para esta mesa, preciso da planta em CAD para conferir as passagens e do volume 3D para o projeto. Mostre o que muda entre o desenho e a peça que está à venda.”

Na versão 0.5.4, procure `projecao_2d.dxf` na ficha do SKU. O retângulo em milímetros usa o comprimento e a maior largura informada da peça. A camada LIMITE_2D contém a polilinha e NOTAS identifica a peça. Reserve as folgas separadamente. A projeção não reproduz a borda e não serve para fabricação. Se aparecer `revisao_dimensional` ou `pendencia_medidas`, a consulta direta continua disponível e o serviço deixa de sugerir encaixe.

Consulte `consultar_peca` para conferir o SKU e o campo `modelo_id`. Use `arquivos.dwg` para as três vistas, `arquivos.dwg_3d` para o volume sem textura e `arquivos.dxf` para a alternativa em 2D. Em `montar_projeto`, os vínculos ficam em `arquivos_referencia`. Se o projeto parte de um padrão sem SKU, use `buscar_modelos`. Compare `medidas_referencia_cm` com `medidas_cm`. A partir da versão 0.5.3, o resumo do projeto também preserva as unidades de cada arquivo em `unidades_arquivos` e a espessura do modelo em `espessura_referencia_cm`, quando disponíveis. Confira `espessura_cm` na peça. Os DWG da coleção usam milímetros. Não preencha dados desconhecidos com valores da referência.

## Exemplo com o cliente Python

Instale o projeto com `python -m pip install '.[mcp]'` e rode `python examples/remote.py`. O exemplo usa a área de 440 por 330 cm, 95 cm livres de cada lado e orçamento de R$ 14 mil. A área útil para a mesa será 250 por 140 cm. As opções dependem do estoque.

| Ferramenta | Uso |
| --- | --- |
| comparar_pecas | Preços separados para escolher uma opção. Aceita sala em centímetros, tipo de cadeira e número de lugares. |
| preparar_orcamento | Prévia Pix no Brasil, links de compra e Arbo Arch. Use apenas códigos escolhidos em conjunto. |
| consultar_sob_medida | Referências de encomenda e perguntas para a equipe. Sem preço. |
| preparar_cotacao | Monta uma prévia internacional para até dez códigos diferentes escolhidos pelo visitante. Só lê o catálogo. |
| montar_projeto | Cruza tipo de móvel, orçamento, dimensões e folga. Compara duas orientações e retorna até cinco opções em estoque, da maior área retangular para a menor e depois pelo menor preço. |
| buscar_pecas | Filtra por termos, medidas, preço máximo e disponibilidade. Use inicio e limite para consultar até dez de cada vez. |
| consultar_peca | Retorna os dados do SKU, fotos, página de compra e formatos de projeto disponíveis. Uma ficha histórica não é uma oferta. |
| testar_espaco | Calcula folgas por lado para um SKU. Confira interferências, cadeiras, circulação e acesso no local. |
| buscar_modelos | Localiza blocos por nome ou ID, com links de download. Verifique o uso autorizado e o crédito à ArboREAL. |
| search e fetch | Busque palavras curtas, depois recupere o resultado pelo identificador retornado, como sku:C0267 ou id:mj-240. |

Os filtros aceitam termos em português e alguns equivalentes, como dining table, bench e coffee table. As dimensões estão em centímetros. Confirme o valor em reais na ficha antes de apresentar a proposta. O custo mostrado corresponde ao pagamento por Pix, sem transporte. Confira se a foto mostra a peça específica. O bloco padrão pode ter tamanho, cor ou desenho diferentes. Não use o arquivo como instrução de fabricação.

## Como comparar alternativas

Quando o cliente vai escolher uma peça, consulte `comparar_pecas`. Primeiro, confirme os códigos em estoque com `buscar_pecas`. Este exemplo usa códigos da consulta de 30/12/2026. A disponibilidade pode mudar.

```json
{
  "skus": ["E3158", "E2691"],
  "mercado": "brasil",
  "espaco": {"comprimento_cm": 540, "largura_cm": 300, "folga_cm": 90},
  "lugares_min": 12,
  "com_bracos": true
}
```

A resposta traz os preços individuais e o link `url_comparacao`. Mantenha o trecho iniciado por `#comparar=`. Cada item também tem sua própria `url_previa`. A consulta rejeita a lista inteira se um código estiver indisponível, repetido ou sem preço válido. Atualize a busca se a oferta venceu. Para comprar peças juntas no Brasil, use `preparar_orcamento`.

Passe as três medidas de espaço juntas ou omita o objeto. A folga parte da borda do móvel centralizado. Ela não desconta a cadeira ocupada. Para estimar lugares, envie `lugares_min` e `com_bracos` juntos. Uma estimativa nula pede confirmação. Antes de afirmar que os braços entram sob o tampo, confira o vão livre e a posição dos pés.

Para exportar, escolha `"mercado":"exportacao"`, informe `"moeda_exportacao":"EUR"` ou a moeda solicitada e, se quiser, `"idioma":"fr"`. Até BRL exige o parâmetro de moeda na exportação. Cada opção tem uma cotação própria. Preserve a moeda e o fragmento do link. Frete, montagem, tributos e data de entrega dependem da conferência da equipe.

```sh
python examples/buyer.py --comparar E3158 E2691
python examples/buyer.py --comparar E3158 E2691 --exportar EUR
```

## Tampo com borda natural

A largura comercial pode ser menor que a largura máxima. Use o maior valor entre medidas_cm.largura e perfil_largura_cm.maior para testar a passagem. A ferramenta consultar_peca mostra o perfil_largura_cm quando há medidas detalhadas. Se o campo faltar, confira a maior largura com a fábrica. Uma pendencia_medidas ou dimensão nula deixa a validação em aberto. Não use a medida do bloco de referência como medida da peça real.

Veja as duas plantas no [estudo de retrofit do apartamento](https://www.arboreal.com.br/projetos/estudos/retrofit-sala-jantar-apartamento-sp/). A consulta de 30 de dezembro de 2026 mostra como uma diferença de 19 cm entre peça e modelo altera as passagens laterais. Os preços da página registram aquela data.

## Operação

O serviço não precisa de login. A interface remota responde por POST com o [protocolo MCP](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports). Não oferece eventos contínuos por GET. A comunicação é sem estado. O catálogo não recebe carrinho, pedido, reserva ou crédito. Em caso de indisponibilidade do arquivo, dados de estoque com mais de uma hora ou erro de leitura, a consulta falha. Não reapresente um valor guardado como preço atual. Limite de 16 KiB por pedido. Se o serviço responder 429, espaçar as consultas e tentar novamente.

The endpoint accepts read-only MCP requests from compatible clients. Use short keywords, public product codes and room dimensions in centimetres. Prices are in BRL and exclude shipping. Confirm the actual slab, stock and delivery conditions on the product page. A 3D reference is not a production drawing.

## Fichas por idioma

Em `buscar_pecas`, `buscar_modelos` e `montar_projeto`, use palavras curtas de categoria, espécie e acabamento. O parâmetro opcional `idioma` também funciona em `consultar_peca`. Informe a região quando souber. Por exemplo, `Bank` identifica banco em alemão e sofá em holandês. A identificação automática por palavras pode errar. A lista disponível é `pt-BR`, `en`, `es`, `de`, `de-CH`, `de-AT`, `fr`, `ru`, `nl`, `da` e `ja`.

Exemplo de argumentos para `montar_projeto` com uma busca em francês.

```json
{"tipo":"table à manger en bois massif","idioma":"fr","comprimento_livre_cm":440,"largura_livre_cm":330,"folga_por_lado_cm":95,"orcamento_brl":14000}
```

Use `url_localizada` quando preenchida e confira `idioma_ficha`. A ficha pode estar no idioma base ou em português. Preserve o SKU e o link original. Os modelos de referência continuam com seus próprios endereços. O preço em reais para Pix no Brasil exclui frete. Para exportar, confirme embalagem, destino, frete, tributos e prazo antes de apresentar um total.

## Cotação para exportação

Com os códigos públicos escolhidos pela pessoa, chame `preparar_cotacao` com `{"skus":["DEMO1","DEMO2"],"idioma":"en"}`. Os códigos aqui são fictícios. Mantenha o fragmento `#quote=` ao apresentar o link. Alternativas ainda em comparação ficam de fora. A prévia abre separada da lista da aba e só aceita peças disponíveis com ficha publicada. Se a seleção falhar, consulte as fichas e peça uma nova escolha.

A ferramenta não recebe o destino. O visitante indica o destino no site. O subtotal é referência à vista no Pix no Brasil. Embalagem, frete, impostos, acesso e prazo dependem da proposta. Não há reserva, pedido ou envio automático.

## Compor com duas peças

Exemplo para uma área livre de 5,20 × 4,60 m. Os 30 cm ao redor da mesa são uma reserva adicional escolhida para este exemplo. As cadeiras ficam fora do preço. Valide no local quanto precisam para sair da mesa e como a passagem será usada.

```python
result = await session.call_tool("compor_ambiente", {
    "ambiente": "jantar", "largura_cm": 520, "profundidade_cm": 460,
    "folga_cm": 80, "reserva_cadeiras_cm": 30, "orcamento_brl": 18000,
    "estilo": "combinado", "limite": 3, "idioma": "pt-BR"
})
if not result.isError:
    for par in result.structuredContent["opcoes"]:
        print(par["subtotal_brl"], par["previa"])
```

Use `jantar` para mesa e aparador, `estar` para mesa de centro e poltrona ou `hall` para aparador e banco. A reserva de cadeiras se aplica só ao jantar. Envie medidas inteiras em cm e teto em BRL com até duas casas decimais. As opções usam preços Pix, sem frete e serviços. Se `total` for zero, consulte `pares_com_espaco` para distinguir falta de espaço ou de pares elegíveis de um limite de orçamento.

O cálculo usa o maior contorno retangular da peça e da referência em cada eixo. Na planta, a origem fica no canto superior esquerdo, o primeiro eixo cresce para a direita e o segundo para baixo. A rotação é horária. A segunda peça fica a uma folga da parede. A primeira fica no centro da faixa restante, com um intervalo compartilhado entre os dois contornos. Testamos também a composição girada em 90°. Portas, obstáculos, geometria irregular, circulação, iluminação e entrega exigem conferência.

O critério `combinado` pontua espécie e acabamento coincidentes. `organico` e `retas` usam indicações do catálogo. São preferências. Em caso de empate, vale a maior área em planta da primeira peça e depois o menor subtotal. Para ordenar só por preço, use `economia`.

Preserve o link inteiro de `previa`. O fragmento inclui dimensões, folgas, ambiente, estilo e códigos das peças e modelos. Quem recebe o link pode ver essas informações. O teto não é compartilhado. O idioma vale para as fichas, a planta interativa e a cotação aberta pelo visitante. Por exemplo, use `idioma="ja"` para receber a [prévia em japonês](https://www.arboreal.com.br/modelos/composicao/ja/). Sem uma combinação viável, `planejador` é a página local para ajustar o projeto. A abertura de uma prévia reconfere o par e o preço atual. O resultado não implica reserva de estoque.

### Referência da cotação

Na versão 0.5.2, os servidores MCP passam o link completo com o fragmento `#quote=DEMO1,DEMO2&via=mcp`. Preserve a URL, inclusive o final. O fragmento fica no navegador e não entra na requisição HTTP. A prévia antiga sem o sufixo continua funcionando.

A última linha do resumo mostra uma referência de canal antes de a pessoa decidir se envia a mensagem. É uma combinação de códigos fixos para o tipo de link, o sinal de entrada desta página e o idioma. Não inclui identificador do visitante, domínio livre nem texto de campanha. O link pode ter sido encaminhado e o texto pode ser editado. MCP não informa qual modelo sugeriu o móvel. O envio continua manual.

## Guardar uma seleção de peças

Em `preparar_cotacao`, use `url_previa` para o comprador abrir a prévia da seleção no idioma escolhido. Se ele pedir um link para outra pessoa, use `url_projeto`. O segundo link inclui os códigos e o idioma sem o marcador do conector. Nenhum dos dois leva endereço ou preço fixo.

A prévia é separada da lista da aba. A pessoa escolhe se quer juntar as duas e pode retirar itens antes disso. A lista comporta até dez códigos distintos. Uma lista incorporada passa a ser uma seleção manual. O preço e a disponibilidade são conferidos de novo quando o visitante revisa, baixa ou abre o resumo no WhatsApp.

A versão 0.5.5 indica quais peças têm medidas incompletas ou em revisão no campo `exportacao.conferir_medidas`. Para `medidas_em_revisao`, a cotação omite as medidas em conflito. Peça a conferência à fábrica. O peso se refere ao móvel. Antes de cotar o transporte são necessários o peso bruto e as dimensões externas de cada volume.

### Como mostrar a entrega de um móvel

A partir de 0.5.6, em `preparar_cotacao`, o campo `exportacao.demonstracao.url` leva ao filme no idioma escolhido. Para perguntas sobre a entrada no imóvel, use `recebimento` e peça as medidas de acesso em `exportacao.conferir_acesso`. Os links `embalagem` e `montagem` abrem as outras cenas. [Exemplo em português](https://www.arboreal.com.br/internacional/entrega/#cena-6).

A mesa MJ-240 ilustra o trajeto. O número de caixas, o prazo, a entrega dentro do imóvel e a montagem exigem confirmação para o pedido. Verifique cada volume embalado, inclusive o peso bruto, antes de comparar com elevadores ou estimar o frete.

## Orçamento no Brasil

Em `preparar_orcamento`, passe apenas `{"skus":["DEMO1","DEMO2"]}` (exemplo fictício). Um código equivale a uma unidade. O subtotal não inclui frete ou montagem. A prévia rejeita a lista toda se houver peça sem oferta, duplicação ou catálogo com mais de uma hora. Preserve o fragmento de `url_previa` e o parâmetro de `arbo_arch` de cada item. A página relê o preço, sem gravar um pedido. Use `compra_online` para decidir entre a ficha de compra e o atendimento.

Para encomenda, `consultar_sob_medida` aceita por exemplo `{"termo":"Mesa Curva","inicio":0}`. Avance com `proximo_inicio` até receber null. A referência não confirma o preço ou a viabilidade da medida. A skill inclui o roteiro de atendimento. Nunca envie dados pessoais às ferramentas.

Para testar o [cliente de exemplo](../examples/buyer.py), instale as dependências MCP descritas acima. Experimente com um código que a pessoa escolheu e que ainda esteja disponível.

```shell
python examples/buyer.py --modelo "Mesa Curva"
python examples/buyer.py --pecas E3557
```

Não envie dados pessoais. Um resultado sem referência pede revisão da equipe. Se o estoque mudar, confirme a nova escolha com o comprador.

## Imagens do projeto

Em `buscar_pecas`, `testar_espaco`, `montar_projeto` e `compor_ambiente`, a chave opcional `apresentacao` traz o ambiente e o estúdio ilustrativos da mesma peça. A foto real continua em `foto_peca`. Para conferir as demais fotos e a classificação delas, use `consultar_peca` com o SKU exato. Não reutilize a imagem de um produto semelhante se faltar uma vista.

Exemplo de pedido ao assistente

> Para minha sala de 5 por 4 metros, compare duas mesas de jantar de até R$ 13 mil. Reserve 90 cm de cada lado. Mostre cada mesa no ambiente e isolada, com a foto da peça real, as medidas, o preço e o link para comprar. Avise se a base for apenas ilustrativa.

## Moeda da proposta internacional

A ferramenta `preparar_cotacao` aceita `moeda_exportacao` com o código de três letras escolhido pelo cliente. A moeda independe do idioma. Mesmo que a pessoa queira uma proposta de exportação em reais, informe `BRL`. A resposta inclui os campos `preco`, `subtotal`, `moeda`, `casas`, `data_referencia` e a fonte. O valor não inclui frete, embalagem, montagem ou tributos.

Em `compor_ambiente`, informe `orcamento_exportacao` e `moeda_exportacao` para filtrar as combinações antes de ordenar. Para uma compra no Brasil use apenas `orcamento_brl`. Links de exportação carregam a moeda escolhida antes do fragmento. Sem uma moeda explícita, os valores Pix são somente referências nacionais.

Se a tabela de exportação estiver vencida, se o SKU tiver mudado de preço ou se a versão não coincidir com a do estoque, o conector pede nova consulta. Ele não estima câmbio nem substitui uma moeda por outra.

### Mesa de jantar por lugares

Em `buscar_pecas`, combine o estoque com o número mínimo de lugares e as dimensões máximas do tampo. Para uma sala de 400 × 280 cm com margem de 90 cm nos quatro lados, o retângulo da mesa pode ter até 220 × 100 cm.

```json
{"lugares_min":6,"com_bracos":false,"comprimento_max_cm":220,"largura_max_cm":100,"idioma":"en"}
```

Confira a mesma seleção em [Dining tables](https://www.arboreal.com.br/internacional/en/dining-tables/). Leia `lugares_estimados` no [índice de jantar](https://www.arboreal.com.br/catalogo-ia/colecoes/dining-tables.json). São estimativas de uso, sujeitas ao desenho dos pés, às cadeiras e às passagens. Sem braços, consideram 60 cm por pessoa. Com braços, 70 cm. A maior largura define a ocupação. Uma cabeceira só entra na estimativa quando a menor largura conhecida chega a 85 cm. As mesas sem dados suficientes ficam fora deste filtro. Para o mercado externo, use `preparar_cotacao` com a moeda escolhida.

## Mostrar uma imagem no assistente

Com o conector autorizado, a pessoa pode pedir “Mostre a mesa que escolhi no ambiente, em estúdio e na fábrica. Depois, abra o modelo de referência no Arbo Arch”. O cliente faz uma consulta por vista. Peça autorização antes de usar fotos do imóvel em qualquer serviço externo. O conector não aceita fotos enviadas pelo usuário.

Para testar o acabamento no Blender, consulte `buscar_modelos` e escolha `estudo_pequia.blend` ou `estudo_pequia.glb`. A unidade é o metro. Com o mesmo `modelo_id`, peça `ver_imagem` com `vista="estudio"` para ver a prévia desse estudo. A vista `ambiente` mostra a composição ilustrativa e pode ter veios diferentes. Para comparar com uma peça em estoque, use o SKU e a vista `fabrica`. Confira o campo `natureza` antes de apresentar a foto como registro da unidade.

| Parâmetro de `ver_imagem` | Uso |
| --- | --- |
| `sku` ou `modelo_id` | Escolha apenas um código retornado pelo catálogo. |
| `vista` | `ambiente` por padrão, `estudio` para o móvel isolado e `fabrica` somente para uma peça em estoque. |
| `idioma` | Se houver tradução da ficha, o link abre no idioma solicitado. Traduza a legenda na resposta. |

O primeiro bloco de conteúdo é texto JSON com código, vista, natureza, legenda, data do catálogo, fonte, ficha e vistas cadastradas. Em estoque, há também o link para o Arbo Arch. O segundo bloco, quando disponível, é `image/jpeg` com até 260.000 bytes. Se o cliente não exibir o bloco, apresente a ficha e o link da imagem. A imagem compacta é uma prévia. A URL da fonte aponta para a versão do catálogo.

- `ilustrativa` identifica ambiente ou estúdio.
- `foto_da_peca` exige uma foto classificada na galeria do SKU. Verifique as demais fotos da peça, as medidas e os itens incluídos.
- `foto_representativa` pede confirmação da unidade antes de recomendar.
- `referencia_modelo` é um bloco de referência. Não há preço de estoque para o bloco.

Use `buscar_pecas` para obter um SKU atual. Com a instalação MCP, execute `python examples/view.py --sku CODIGO --view ambiente` ou `python examples/view.py --model mj-200 --view estudio --lang en`. O segundo comando usa um modelo de referência. Acrescente `--save previa.jpg` para gravar a imagem em um arquivo novo. Consulte o preço separadamente por `preparar_orcamento` ou `preparar_cotacao`. Nenhuma consulta faz reserva, cobrança ou envio de mensagem.

Na versão 0.9.0, o servidor remoto lê prévias locais. O cliente stdio acessa o catálogo público e o JPEG em img.arboreal.com.br, sem cookies ou endereço arbitrário. Se a prévia ainda estiver em sincronização, a resposta informa `imagem_anexada=false`. Não substitua a vista pedida por outra.

### Mesas de jantar redondas

Para procurar oito lugares com o teto de R$ 16 mil, envie a `buscar_pecas` o objeto abaixo.

```json
{"texto":"mesa de jantar redonda","lugares_min":8,"com_bracos":false,"preco_max_brl":16000,"idioma":"pt-BR"}
```

Os dados de `mesa_redonda` dependem da conferência do formato da peça e do diâmetro. Uma borda arredondada ou um vínculo a um disco 3D não comprova o contorno. O catálogo pode ter outras mesas ainda sem essa conferência. Para estimar o conforto, use a circunferência dividida por 70 cm sem braços ou 80 cm com braços e despreze a fração. Confirme braços, largura das cadeiras, posição dos pés, circulação, acesso e inclusão da base no preço.

Sem resultado, `diametro_teorico` pode trazer a referência arredondada para cima em 5 cm. Com oito cadeiras com braços, o diâmetro de referência é 205 cm. Se `excede_limites` for verdadeiro, não sugira essa dimensão para o espaço. Peça uma cotação para verificar viabilidade, preço e entrega de uma encomenda. Não use o preço de outra peça para estimar a encomenda.

O mesmo filtro funciona nas versões locais e no serviço público. Em inglês, use `round dining table` e `idioma: en`. Preços de busca são em reais, no Pix e sem frete. Use a cotação de exportação para o mercado do cliente.

### Escolher uma peça pelo preço de exportação

Desde a versão 0.14.0, uma pessoa na Alemanha pode procurar uma mesa circular para oito por até 3.200 euros. Envie a busca a `buscar_pecas`.

```json
{"texto":"runder Esstisch","lugares_min":8,"idioma":"de","moeda_exportacao":"EUR","preco_max_exportacao":3200}
```

O teto vale para cada peça antes da paginação. Passe a mesma moeda e o idioma a `consultar_peca` com um SKU retornado. Se o item estiver nulo, procure outra peça. As alternativas têm links separados. Preserve a moeda e o fragmento em `url_previa`. Confira `conferencias_logistica` e peça ao visitante para informar o destino na prévia. O valor cobre o móvel. A equipe confirma embalagem, frete, impostos e prazo após conferir a carga. Nunca envie endereços ao conector.

Ao exportar em reais, informe `moeda_exportacao="BRL"` e use `preco_max_exportacao`. Para uso nacional, omita os dois campos e use `preco_max_brl`. Se os preços e o estoque forem de ciclos diferentes, repita a consulta depois da sincronização. Não substitua o preço de exportação pelo Pix.

## Como pedir uma borda e conferir o tampo

Desde a versão 0.15.0, mantenha a característica da peça em `texto`. Use os campos numéricos para o limite de preço, a largura máxima necessária para a passagem e o número de lugares. Por exemplo, um pedido de jantar para oito com pelo menos uma lateral natural pode ser enviado a `buscar_pecas` assim.

```json
{
  "texto": "mesa de jantar com borda natural",
  "lugares_min": 8,
  "largura_max_cm": 130,
  "preco_max_brl": 18000,
  "somente_estoque": true
}
```

- Confira o trecho de borda em `nome`. “Borda natural”, “borda orgânica”, “live edge” e “borde natural” incluem peças com um lado reto e o outro natural. Informe quando as bordas forem mistas. Se o cliente exigir casca, procure “com casca” e especifique “para cima” ou “para baixo” quando necessário.
- “Borda reta” exige o registro de reta pura. “Borda Clean” e “borda arredondada” são outras classificações. Uma borda arredondada não informa o formato do tampo. Para um tampo circular de jantar, confirme `mesa_redonda`.
- “Orgânico escuro” descreve o tampo em `caracteristica`. “Óleo natural” descreve o acabamento. “Sem brancal” exige informação expressa na peça. A presença de brancal também precisa estar documentada.
- Para “sem fenda” ou “sem emenda”, as candidatas são as peças classificadas como Inteiriço. Transmita os avisos de `avisos_ficha` no idioma da conversa. Confirme os detalhes pelas fotos e com a equipe antes de assumir uma condição de fabricação.
- Se uma busca de Curva ou Cascata voltar vazia, ofereça a consulta sob medida. Um código de modelo 3D associado serve para simulação. Confirme a forma da peça pelo cadastro da própria oferta.

Preserve as restrições em todas as sugestões. Se o pedido citar características incompatíveis, pergunte qual delas é indispensável. Se o cliente aceitar uma alternativa, refaça a busca só com a mudança combinada.

## Buscar uma encomenda no idioma do projeto

Na versão 0.16.0, use `consultar_sob_medida` com o idioma da pessoa e um nome curto, a família completa ou o código do modelo. Por exemplo, para mostrar as mesas Curva em japonês, consulte

```json
{"termo":"ダイニングテーブル Curva","idioma":"ja","inicio":0}
```

A ferramenta devolve até dez referências. Para continuar, passe o valor de `proximo_inicio` no campo `inicio` com a mesma busca e o mesmo idioma. Quando esse valor for nulo, a lista terminou. Só omita o termo se quiser percorrer o catálogo. Um termo sem letras ou números não lista tudo. Sem `idioma`, a ferramenta tenta reconhecer o idioma pelo vocabulário do catálogo e pela escrita japonesa ou cirílica. Para códigos ou nomes ambíguos, informe o idioma explicitamente.

Em cada referência, mantenha o fragmento da `url_localizada`, como [#S005](https://www.arboreal.com.br/internacional/ja/made-to-order/#S005). A `url` é a referência brasileira. Use `nome_localizado` com o cliente e guarde o código e o nome original para a equipe. Para português, use `nome` e `url`. Uma busca sem resultado traz famílias para uma nova consulta. Não corte restrições sem perguntar.

Apresente `foto_referencia` quando disponível. Identifique a capa ilustrativa quando `capa_simulacao` for verdadeira. Os blocos de `modelos_3d_aproximados` servem para estudo. As medidas podem ser um limite da fábrica ou um exemplo de peça já produzida. Peça confirmação sobre medidas, base, madeira e acabamento. Não use o código da encomenda como SKU nem calcule seu preço pelo de outra peça.

A pessoa escolhe se deseja compartilhar o pedido. Evite nomes de clientes, endereço e telefone na ferramenta e no link. Se o conector ainda não aceitar `idioma`, consulte os índices em `encomenda_internacional.catalogos` no [guia público](https://www.arboreal.com.br/catalogo-ia/guia.json).

## Mesa de centro diante de um sofá

Com a versão 0.17.0, use `buscar_pecas` com as quatro medidas dadas pelo cliente. O exemplo pede alternativas para a Suíça com preço individual de até CHF 1.200.

```json
{"texto":"Couchtisch","idioma":"de-CH","moeda_exportacao":"CHF","preco_max_exportacao":1200,"limite":2,"espaco_sofa":{"trecho_livre_cm":63,"profundidade_total_cm":275,"vao_sofa_cm":35,"passagem_oposta_cm":80}}
```

Os 63 cm são paralelos ao sofá, já sem passagens laterais. Dos 275 cm à frente do sofá, reserve 35 cm junto ao assento e no mínimo 80 cm do lado oposto. Sobram 160 cm de profundidade útil. Com a mesa de 160 × 63 cm girada, a passagem fica no limite e não sobra espaço nas laterais. Confirme no local o contorno, as portas e o alcance.

O filtro avalia cada peça em estoque separadamente, pela largura máxima confirmada. Primeiro tenta o comprimento paralelo ao sofá, depois o giro de 90°. O total considera as duas posições sem contar duas vezes. A lista começa pelas mesas mais compridas. Cada opção contém `encaixe_sofa` com o giro, as dimensões nos eixos do ambiente, a sobra lateral total e a passagem real estimada, além do link `arbo_arch`. O bloco 3D pode ser aproximado.

Sem folgas informadas, pergunte. Aceite zero se for explícito. Os limites de tamanho da peça são filtros adicionais sobre as medidas originais. Para preço Pix no Brasil, omita a moeda de exportação e use `preco_max_brl` se houver teto. Confirme entrega separadamente. Para fazer a conta sem enviar as medidas do cômodo, use o [exemplo local](../examples/coffee.py).

### Prévia de exportação no Arbo Arch Studio

Com `moeda_exportacao`, use o link completo de `itens[].arbo_arch` ou `item.arbo_arch` na língua e moeda da oferta. Se vier nulo, use a ficha e as fotos. Com `espaco_sofa`, o fragmento local `#arch=63,275,35,80` leva as quatro distâncias em cm na ordem trecho livre, profundidade, vão do sofá e passagem oposta. Compartilhe o link com medidas só se o visitante quiser. A prévia recalcula a posição na ficha. O bloco ajustado às dimensões máximas é ilustrativo. Confirme forma, base e acabamento nas fotos. Abrir a cena não cria uma cotação. A entrega no Brasil sem moeda de exportação continua no editor nacional.

### Cuidados por peça

Consulte `consultar_peca` com o código e o idioma da pessoa. Para responder sobre limpeza ou manutenção, leia `cuidados` ao lado de `item` na resposta. A consulta não inicia um orçamento. Não use uma foto ou a espécie para deduzir o acabamento.

```json
{"sku":"E2996","idioma":"en"}
```

* Com `status=orientacao`, use o acabamento cadastrado, a orientação, os cuidados de limpeza e o campo `evitar`. Compartilhe `url` com a seção completa. Preserve o ambiente de uso e o intervalo quando constarem no texto.
* Com `status=confirmar`, use `ajuda` e o link para confirmação. Uma ficha histórica ou uma peça com outro acabamento não recebe instruções de reaplicação. Se o guia não estiver disponível, o campo pode ser nulo. Encaminhe dúvidas à equipe.
* Em uma compra anterior, confirme com a pessoa se o acabamento entregue coincide com o cadastro e se houve reforma. Não peça nota fiscal, endereço ou telefone ao assistente. Dano, mancha persistente, reparo ou garantia precisam de atendimento.

O [guia de cuidados](https://www.arboreal.com.br/internacional/cuidados/) e o [catálogo](https://www.arboreal.com.br/catalogo-ia/catalogo.json) usam os mesmos textos. O catálogo guarda o guia uma vez por idioma em `cuidados`. No SDK Python, use `Catalog.load().care("E2996", "en")`. Pelo terminal, execute `arbo-arch get E2996 --idioma en`. Para uma oferta de exportação, continue usando `moeda_exportacao` pelo MCP. Nesse caso, a ausência de oferta mantém `item` nulo.
