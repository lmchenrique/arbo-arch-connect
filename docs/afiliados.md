# Afiliados e atribuição em teste

## Como funciona

O escritório, lojista ou criador recebe um código público depois de combinar as condições da parceria. Gere o link apenas para uma peça com disponibilidade confirmada na consulta. Perto da indicação, avise o cliente que o parceiro pode receber comissão pela compra. Se o móvel não serve ao projeto, descarte a indicação.

```sh
arbo-arch partner SKU CODIGO_PUBLICO --channel projeto
```

Os canais aceitos são `projeto`, `catalogo`, `bloco` e `assistente`. Use `utm_source=arbo_afiliados`, `utm_medium=referral`, `utm_campaign` com o código e `utm_content` com o canal. Não inclua nomes, e-mails, telefones ou dados do orçamento na URL.

## Simulação privada

O operador executa o exemplo abaixo em um diretório privado, com permissões restritas. O código, a alíquota de 300 pontos-base (3%) e o valor de R$ 10.000 são fictícios. O resultado seria uma estimativa de R$ 300. O endereço de demonstração é uma string de teste e não precisa abrir no navegador.

```sh
umask 077
DB="$(mktemp -d)/demo.sqlite"
URL='https://www.arboreal.com.br/loja/DEMO1?utm_source=arbo_afiliados&utm_medium=referral&utm_campaign=DEMO&utm_content=projeto'
arbo-attribution "$DB" register DEMO 300
arbo-attribution "$DB" track visita01 "$URL"
arbo-attribution "$DB" convert item01 visita01 DEMO1 1000000
arbo-attribution "$DB" report
arbo-attribution "$DB" review item01 validated
arbo-attribution "$DB" review item01 reversed
arbo-attribution "$DB" report
```

O registro local começa com a indicação candidata. Para converter, confira no sistema do vendedor a referência opaca do item vendido, o SKU e o valor líquido em centavos, excluindo frete e serviços. O cálculo arredonda ao centavo mais próximo. A demonstração aceita um item por indicação e rejeita repetição. A validação depende da conferência da entrega e das condições de devolução. Um estorno integral zera a estimativa e preserva o histórico. Devolução parcial e disputa entre canais exigem análise separada.

O código na URL é editável por terceiros. Ele não comprova a autoria da venda. A ferramenta local não registra automaticamente os visitantes da loja, não comprova identidade, não autoriza pagamento e não cria contrato. Antes de integrar em produção, defina a janela de atribuição, os critérios comerciais e a privacidade dos registros. Vincule a sessão ao pedido no servidor, verifique cadastro e elegibilidade e concilie as vendas com registros confiáveis. Mantenha o banco fora do repositório. Não exponha o comando na internet.

## English guide

A merchant-approved public partner code may be placed in `utm_campaign`. The fixed source is `arbo_afiliados`, the medium is `referral` and the channel in `utm_content` is one of `projeto`, `catalogo`, `bloco` or `assistente`. Disclose the commercial relationship next to the recommendation. Never include personal data in URLs. Generate a product link with `arbo-arch partner SKU PUBLIC_CODE --channel projeto`.

The example above runs locally with entirely fictitious values. Register a code and a proposed rate in basis points, record an opaque visit reference, and independently verify the order line and SKU before entering net product cents. One sale line per referral is supported. The audit report records pending, validated and fully reversed estimates. In this example, 300 basis points on BRL 10,000 gives an estimated BRL 300 before reversal. A full reversal keeps the original record and sets the effective estimate to zero.

URL parameters can be edited and cannot prove a sale. The sandbox has no automatic visitor logging or payouts. No commercial terms are granted. Keep the database private. For production, implement authenticated merchant-side reconciliation, privacy controls, an attribution window and manual handling for partial returns and conflicting referrals.
