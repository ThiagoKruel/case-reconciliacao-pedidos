# Resumo

Foram analisados 133 pedidos ativos no sistema origem e 133 pedidos na tabela do relatório.

Ao todo, 29 pedidos apresentaram algum tipo de divergência. Isso representa aproximadamente 21,8% da base. 

Um mesmo pedido pode apresentar mais de um tipo de problema; por isso, a soma dos casos da tabela é maior que a quantidade de pedidos divergentes.



Além das divergências foram constatados pedidos que estão com valor faltante ou zerado tanto na origem quanto no destino, o código cria um arquivo csv chamado pedidos\_a\_checar que mostra esses pedidos e ou pedidos com valores negativos, mas nenhum valor negativo foi achado.



## Principais problemas

|Tipo de problema|Quantidade de casos|
|-|-|
|Valor do pedido diferente|12|
|Status do pedido diferente|7|
|Pedido que existe na origem, mas não aparece no relatório|5|
|Pedido que aparece no relatório, mas não existe mais na origem|5|
|Cliente vinculado ao pedido diferente|3|

## 

## Impacto financeiro

* Faturamento real, calculado a partir do log da origem: R$ 290.059,47.
* Faturamento apresentado no relatório: R$ 296.066,28.
* Diferença: o relatório está R$ 6.006,81 acima do faturamento real.

Isso acontece principalmente porque alguns pedidos excluídos na origem continuam aparecendo no relatório e porque alguns valores foram atualizados sem que a tabela analítica acompanhasse a mudança.



## Sugestões de correções

O primeiro problema a resolver é a atualização da tabela analítica a partir do log de eventos.

Hoje, pedidos excluídos continuam no relatório e alterações de status e valor não chegam corretamente ao destino. Isso explica tanto pedidos que somem quanto valores errados no faturamento.

A correção deve garantir que:

* Todo pedido criado na origem apareça no relatório.
* Toda alteração de status, valor ou cliente seja aplicada no relatório.
* Todo pedido excluído seja removido do relatório.
* Eventos repetidos não causem atualizações duplicadas.

