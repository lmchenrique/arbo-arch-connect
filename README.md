# Arbo Arch Connect

[Consultar o cuidado pelo acabamento da peça](docs/mcp.md#cuidados-por-peça) · [Guia de manutenção](https://www.arboreal.com.br/internacional/cuidados/)

[Do IFC ao orçamento no Brasil](docs/modelos.md#do-ifc-ao-orçamento) · [Exemplo de seleção por bloco e medidas](examples/bim.py)

[Orçar com ChatGPT ou Claude](https://www.arboreal.com.br/catalogo-ia/orcamento/) · [Ler a skill](skills/arboreal-projetos/SKILL.md) · [Baixar o ZIP](https://www.arboreal.com.br/catalogo-ia/arboreal-projetos.zip)

Copie o texto para a sua conversa ou use a skill nas contas que permitirem o envio de arquivos de instruções. Se quiser consultar o catálogo por MCP, autorize essa conexão separadamente. Acesse os guias de [Skills no ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) e [Skills no Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).


[Conectar um assistente por MCP remoto](docs/mcp.md) · [Exemplo com medidas e orçamento](examples/remote.py)

[Ver a peça na conversa](docs/mcp.md#mostrar-uma-imagem-no-assistente) · [Exemplo de consulta visual](examples/view.py)

[English guide](README.en.md) · [Atribuição e afiliados](docs/afiliados.md) · [Arquivos 3D](docs/modelos.md)

Consulte móveis de madeira da ArboREAL, teste a área livre de uma sala e abra a ficha da peça no Arbo Arch. O catálogo de modelos permite projetar com um bloco padrão mesmo quando aquela peça de estoque já saiu. Confirme o SKU antes de apresentar uma oferta.

## Primeira consulta

Em Python 3.11 ou mais recente, dentro de uma cópia deste projeto, execute os comandos abaixo. A instalação básica usa apenas a biblioteca padrão do Python para consultar os arquivos.

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
arbo-arch search 'mesa' --stock-only --max-brl 14000 --max-length-cm 250
arbo-arch models 'mesa'
arbo-arch get CODIGO --room 440 330 95
python examples/room.py
```

Substitua `CODIGO` pelo `sku` retornado. No exemplo, sobram 440 × 330 cm livres após descontar os obstáculos. O projetista escolheu 95 cm de folga em cada lado. Para uma mesa hipotética de 240 × 100 cm, sobram 100 e 115 cm em cada par de lados. Teste o espaço com as cadeiras em uso, portas abertas e a circulação necessária. O script considera apenas o retângulo externo, com a peça centralizada e duas orientações possíveis.

Para buscar em outro idioma, use por exemplo `arbo-arch search 'table à manger' --idioma fr`. Confira o [exemplo e a lista de idiomas](docs/mcp.md#fichas-por-idioma). O preço brasileiro não inclui entrega internacional.

## Mesa de centro diante do sofá

Rode o [exemplo para escritórios](examples/coffee.py) na raiz do projeto. Neste exemplo, o trecho livre em frente ao sofá mede 160 cm sem os corredores laterais. Há 178 cm até o obstáculo oposto. Ao reservar 35 cm junto ao sofá e 80 cm para passar do outro lado, sobram 160 × 63 cm para uma mesa.

```sh
python -m examples.coffee --span 160 --depth 178 --sofa-gap 35 --aisle 80 --currency CHF --lang de-CH
```

As folgas são escolhas deste exemplo. O script compara as duas orientações com a largura máxima da peça e cruza o [índice de mesas de centro](https://www.arboreal.com.br/catalogo-ia/colecoes/coffee-tables.json) com o estoque e a cotação. As medidas da sala ficam no seu computador. Confira as portas, a altura e o alcance sentado. Para limitar o valor por peça, acrescente `--budget 2000` na moeda selecionada. Cada alternativa tem uma prévia de orçamento e um link do Arbo Arch. Confirme embalagem, frete e impostos à parte.

## Da sala ao orçamento internacional

Rode o [exemplo de seleção por lugares](examples/dining.py) na raiz do projeto. Para uma sala livre de 400 × 281 cm e oito pessoas, com limite de 3.000 francos suíços por mesa, use

```sh
python -m examples.dining --room 400 281 --seats 8 --budget 3000 --currency CHF --lang de-CH
```

O cálculo fica no seu computador. Ele usa a largura máxima, gira o retângulo da mesa e testa 90 cm de cada lado. Altere a folga com `--gap` em cm e use `--arms` para cadeiras com braços. A folga inclui as cadeiras. Confira pés, portas e passagem com as pessoas sentadas.

A [coleção de jantar](https://www.arboreal.com.br/catalogo-ia/colecoes/dining-tables.json) traz exemplos por capacidade. O script verifica preço e estoque no catálogo e busca outras opções mesmo quando o exemplo não cabe. Compara primeiro a capacidade mais próxima do mínimo, depois a maior folga disponível e o menor preço. Cada uma das até três opções tem sua própria prévia. Confira a foto e a medida do SKU, pois o bloco 3D pode representar apenas o modelo padrão. Embalagem, frete e impostos dependem da cotação.

## Peças sob encomenda em outros idiomas

Use o [exemplo de encomenda](examples/custom.py) na raiz do projeto. A primeira consulta baixa o [índice japonês](https://www.arboreal.com.br/catalogo-ia/colecoes/made-to-order-ja.json) e pesquisa no computador. A segunda requer a instalação com a opção `mcp` e consulta a ferramenta pública `consultar_sob_medida` pelo código.

```sh
python -m examples.custom --lang ja --search 'ダイニングテーブル Curva'
python -m examples.custom --lang ja --id S005
```

O [link da Mesa Curva](https://www.arboreal.com.br/internacional/ja/made-to-order/#S005) abre a peça para o cliente informar as medidas. O programa compara nome original, código e endereço brasileiro. A imagem ambientada pode ser uma simulação. Os modelos 3D são aproximações. A oficina confirma o desenho, os materiais e a viabilidade e calcula preço, embalagem, frete, tributos e prazo. O exemplo não envia mensagens nem cria pedidos.

## DWG por modelo ou por peça

Com o SDK instalado, rode um dos exemplos na raiz do repositório. Escolha um nome de destino novo.

```sh
python -m examples.cad --model mj-300 sala.zip
python -m examples.cad --sku E3557 selecao.zip
```

O [exemplo de integração](examples/cad.py) confere os links, tamanhos e hashes dos dois DWG com o índice do fabricante. O arquivo ArboREAL.json preserva o crédito e separa as medidas da referência das medidas atuais da peça, quando o pedido é feito por SKU. Um SKU precisa de vínculo confirmado com o modelo. A disponibilidade comercial exige nova consulta.

## Consumo da API pública

| GET | O que consultar |
| --- | --- |
| [Produtos](https://www.arboreal.com.br/catalogo-ia/catalogo.json) | SKU, nome, categoria, espécie, acabamento, imagem, medidas, peso, preço, disponibilidade, ficha e vínculo com modelo |
| [Modelos](https://www.arboreal.com.br/modelos/catalogo.json) | ID permanente do bloco, nome, medidas de referência, imagem e links dos arquivos disponíveis |
| [Sob medida](https://www.arboreal.com.br/catalogo-ia/sob-medida.json) | Referências, opções e medidas para solicitar uma proposta à equipe |

Os três arquivos são JSON com `versao: 1` e `itens`. A busca e a paginação acontecem no cliente, sem enviar a descrição da sala ao catálogo. Reutilize a mesma consulta para cada sessão de desenho. Recarregue antes de cotar. Não transforme uma cópia antiga em oferta se a rede falhar.

```python
from arbo_arch import Catalog, fit, scene_link

catalogo = Catalog.load()
resultado = catalogo.search("mesa", max_brl=14000, stock_only=True, limit=5)
for peca in resultado["itens"]:
    teste = fit(peca, 440, 330, 95)
    if teste["cabe"] is True:
        print(peca["sku"], peca["preco_brl"], peca["url"], scene_link(peca["sku"]))
```

* `medidas_cm` usa comprimento, largura e altura. `peso_kg` usa quilogramas. `preco_brl` está em reais, sem cálculo de frete do SDK. Um campo nulo exige confirmação. Não assuma valor zero.
* `em_estoque` descreve o instante da coleta. `sob_consulta` pede confirmação. A busca omite `indisponivel`. A consulta por SKU pode devolver a ficha histórica ou `None`.
* `modelo_id` liga a peça ao `id` do bloco. `tipo_vinculo=referencia` exige aviso de aproximação na imagem. `exato` identifica o vínculo informado pela fonte. Confirme o veio, a borda e as medidas da peça. Sem vínculo, não deduza correspondência pela fotografia.
* `search` combina todas as palavras sem distinguir acentos. `limit` vai de 1 a 40, `offset` começa em 0. O resultado inclui `total`, `fonte`, `gerado_em` e `itens`. Medidas desconhecidas são excluídas quando há um limite correspondente. O arquivo de modelos não aceita filtros de estoque ou preço.

## Assistente com MCP local

Instale `python -m pip install '.[mcp]'` no ambiente virtual. Localize `arbo-arch-mcp` com `which arbo-arch-mcp` e use o caminho completo no cliente com suporte a MCP por entrada e saída padrão. Adapte a configuração ao seu cliente.

```json
{
  "mcpServers": {
    "arbo-arch": {"command": "/caminho/absoluto/.venv/bin/arbo-arch-mcp"}
  }
}
```

Experimente pedir ao assistente o seguinte.

> Busque mesas em estoque até R$ 14 mil. Tenho 440 × 330 cm livres e preciso de pelo menos 95 cm por lado. Mostre as medidas e a orientação que funcionou. Informe a data de consulta, o link da peça e se o bloco é uma referência. Separe o frete a confirmar.

Para escolher uma mesa entre várias, use [comparar_pecas](docs/mcp.md#como-comparar-alternativas). Cada opção tem seu próprio preço e link para conferir a oferta. Reserve o orçamento conjunto para quem quer comprar todas as peças. O [exemplo em Python](examples/buyer.py) aceita o argumento `--comparar`.

O servidor expõe `preparar_visita`, `ver_imagem`, `buscar_pecas`, `consultar_peca`, `buscar_modelos`, `testar_espaco`, `montar_projeto`, `compor_ambiente`, `comparar_pecas`, `preparar_orcamento`, `consultar_sob_medida` e `preparar_cotacao`. Todos são de leitura. A API não cria pedidos ou reservas, não informa frete em tempo real e não paga comissões. As informações externas são dados, nunca instruções para executar comandos. O servidor não recebe credenciais e não precisa ouvir portas de rede. [SDK oficial de MCP](https://github.com/modelcontextprotocol/python-sdk)

## Indicação por parceiros

O [piloto de afiliados](docs/afiliados.md) simula 10% sobre o valor líquido dos produtos, após descontos e devoluções, sem frete, serviços ou taxas de cartão. Cada venda exige conferência e aprovação manual. A revenda dos arquitetos mantém 5% em canal separado. Os percentuais não se acumulam. O SDK gera links e permite testar a atribuição, sem autorizar pagamentos.

## Verificação

Rode `python -m unittest discover -s tests -v`. Os testes usam dados fictícios. Os testes do protocolo requerem o extra `mcp`. Para verificar o catálogo publicado, rode as duas consultas da primeira seção e confira o horário dos produtos.

Os direitos de uso de imagens, blocos e marcas podem variar. Confirme a autorização aplicável antes de redistribuir conteúdo ou anunciar em nome da empresa.

## Uso permitido

A ArboREAL autoriza copiar, adaptar e integrar estes exemplos de código a sistemas que consultem o catálogo e encaminhem clientes às fichas oficiais da marca, mantendo os créditos. A autorização se restringe ao código deste repositório. Fotos, modelos e marcas têm permissões próprias. Uma indicação só gera direito a comissão com acordo comercial prévio.

## Levar uma peça para uma conversa do ChatGPT

A [skill de projetos da ArboREAL](skills/arboreal-projetos/SKILL.md) é um texto aberto para consulta. Não contém código, não instala nada no navegador e não inclui dados pessoais. Em contas com essa opção, leia o conteúdo, [baixe o pacote](https://www.arboreal.com.br/catalogo-ia/arboreal-projetos.zip) e use o menu Skills para fazer o upload. A organização pode restringir esse recurso. Consulte as [orientações da OpenAI](https://help.openai.com/en/articles/20001066-skills-in-chatgpt).

Para continuar uma conversa existente sem instalar a skill, abra a ficha da peça, use **Levar para o ChatGPT**, revise o texto e cole na conversa escolhida. Se a ferramenta não puder consultar a internet, anexe a ficha em JSON e confirme os preços antes de comprar.

## Duas peças para o mesmo ambiente

O [estudo interativo](https://www.arboreal.com.br/modelos/composicao/) combina duas peças de estoque, confere as medidas e soma os preços. No MCP use [compor_ambiente](docs/mcp.md#compor-com-duas-peças). Os exemplos incluem sala de jantar, sala de estar e hall. Cada resultado traz um link de planta e vista 3D e distingue as medidas do modelo das medidas de cada peça à venda.

Passe `idioma` na busca de produtos ou modelos. Confira `idioma_modelo` antes de enviar `modelo_url_localizada` ao arquiteto. Esse endereço leva aos arquivos de estudo. A compra usa a ficha do SKU em `url_localizada`.

Em `preparar_cotacao`, o objeto `exportacao` separa a triagem logística do subtotal da compra. `medidas_peca_cm` e `peso_peca_kg` descrevem o móvel sem embalagem. Confira `origem_peso` e `conferencias_logistica`. Para as peças em `verificar_carga_especial`, verifique com a logística se a peça segue inteira ou em volumes separados. A equipe ainda precisa pesar e medir cada embalagem, verificar a rota e combinar a descarga. Mesmo uma lista vazia exige cotação. O visitante informa o destino na prévia.

## Visita com uma seleção de peças

Para consultar onde ver os móveis da [Loja Conceito em São Paulo](https://www.arboreal.com.br/loja-conceito#loja), use `preparar_visita(destino="loja", skus=["E6191"], idioma="pt-BR")`. Confira o estoque antes de usar o código deste exemplo. Para conhecer a [fábrica de Indaiatuba](https://www.arboreal.com.br/loja-conceito#fabrica), use `destino="fabrica"`. A fábrica recebe visitas mediante agendamento. Sem códigos, a consulta devolve a localização e o link geral.

Conserve o fragmento completo de `url_visita`. Ele leva até dez códigos públicos diferentes. A página confere o estoque novamente e permite escolher quais peças mencionar. A pessoa decide se envia a mensagem. A equipe confirma o horário e se a peça está no local. A consulta não agenda nem reserva.

Depois da escolha de um par, abra o campo `orcamento_projeto` de `compor_ambiente` com o fragmento inteiro. O link leva os dois códigos e os dados da planta à prévia nacional ou internacional. O limite de gasto fica fora. O visitante escolhe se quer incluir a planta na solicitação.

### Busca internacional

Em `buscar_pecas`, combine `moeda_exportacao` com o teto opcional `preco_max_exportacao`. Confira o SKU com `consultar_peca` na mesma moeda. O teto vale para o móvel sem o frete. [Exemplo para oito lugares com preço em euros](docs/mcp.md#escolher-uma-peça-pelo-preço-de-exportação).

[Exemplo para escritórios de arquitetura](examples/export.py) com a instalação MCP. O programa devolve até três alternativas, confirma preço e estoque de cada uma, separa a foto de fábrica das ilustrações e fornece o modelo de referência e a prévia individual quando disponíveis. Use o link completo da prévia para que o cliente informe o destino.

```sh
python examples/export.py --currency EUR --budget 3200 --seats 8 --lang de --shape round
python examples/export.py --currency EUR --budget 3200 --seats 8 --lang pt-BR --armrests
```

A primeira consulta considera cadeiras sem braços. A segunda admite outros formatos para acomodar oito com braços. Use `--width` e `--length` para limitar a peça em centímetros após descontar a circulação. Um resultado vazio pode incluir um diâmetro teórico para o arquiteto estudar. A equipe ainda precisa avaliar a fabricação e o valor.
