\# Ponderações



O enunciado não especifica como tratar certos casos, compreensível dado a natureza do teste, como:



\- Qual valor escolher em casos de pedidos com mesma data e hora e valores diferentes.

\- Pedidos enviados e posteriormente cancelados devem ser contabilizados ou não.

\- Pedidos com valores zerados devem ser cancelados e ou excluídos.

\- O que o sistema permitia ser imputado ou não, pedidos sem valor, foram erros manuais ou da base.

\- Como tratar pedidos atribuídos a mais de um cliente.



Então foram tomadas algumas premissas tentando ser conservador e político. Logo o relatório tenta mostrar as diferenças, mas não a causa.



\# Premissas assumidas



\- O campo atualizado\_em representa a ordem correta dos eventos.

\- As datas da origem possuem indicação de fuso horário e foram convertidas para UTC. Como as datas do destino não informam fuso, foi assumido que já estão em UTC.

\- O último evento valido define o estado atual do pedido.

\- D significa exclusão logica: o pedido deixa de existir na tabela analítica.

\- Não há necessidade de considerar fuso horário diferente entre origem e destino, pois ambos foram convertidos para UTC.

\- O relatório deve conter apenas pedidos ativos na origem.



\# Decisão



Para esta análise, o faturamento foi aproximado pela soma do valor dos pedidos existentes após a reconstrução do estado, independentemente do status. No destino, a soma considera apenas um registro por pedido. Valores ausentes não contribuem para a soma e são apresentados separadamente no arquivo de checagem. Portanto, os totais representam a comparação sob essas premissas, não uma confirmação contábil de receita recebida.



\# Decisões técnicas



\## Como o estado atual foi reconstruído



O arquivo de origem não foi considerado uma lista de pedidos, mas sim um historico de eventos. Por isso, o codigo ordena os eventos de cada id\_pedido pela coluna atualizado\_em e considera o último evento como o estado atual/real.



\- I cria o pedido.

\- U altera o pedido.

\- D exclui o pedido.



Se o último evento de um pedido for D, ele é considerado excluído e não deve aparecer na tabela destino.



\# Decisões tomadas



\## Eventos repetidos



Foram encontrados 5 eventos totalmente idênticos no log. Eles foram removidos antes da reconstrução do estado.



A decisão foi segura porque todos os campos do evento eram iguais. Não havia como diferenciar um evento repetido de um evento novo.



\## Eventos com o mesmo horário



O log pode ter mais de um evento para o mesmo pedido no mesmo horário.



Como o enunciado não disse como tratar especificamente foi escolhida uma ordem de desempate:



1\. I — criação.

2\. U — alteração.

3\. D — exclusão.



Ou seja, se houver um U e um D no mesmo horário, o D prevalece. Essa foi uma escolha conservadora.



\## Status com espaços e maiúsculas diferentes



O destino traz valores como " NOVO" (espaço no início), "PAGO " e "pago". Isso não foi tratado como divergência real.



Antes da comparação, o código remove espaços extras e converte o status para maiúsculas. Assim, "pago" e "PAGO" são considerados o mesmo status.



\## Diferenca pequena de valor



Foi usada uma tolerância de R$ 0,005 na comparação de valores. Diferenças menores que meio centavo não são reportadas como divergência.



Isso evita falsos positivos causados por arredondamento.



\## Pedido duplicado no destino



Foram encontrados 4 id\_pedido repetidos no destino. O codigo mantem apenas o registro com atualizado\_em mais recente.



A premissa e que, se houver duplicidade, a linha mais recente representa o estado mais atual da tabela analítica.



\# Casos sem resposta única



\## Evento D seguido de outro evento



Existem casos em que um pedido recebe D e, depois, aparece outro evento. A regra adotada foi simples.



Se o último evento for D, o pedido está excluído. Se depois houver um I, o pedido volta a existir. Se depois houver um U, ele continua excluído, pois uma alteração em um pedido que não existe não o recria.



A escolha é mais conservadora e depende da ordem cronológica dos eventos.



\## Valor nulo no log



Alguns eventos U possuem valor\_total vazio. Não há informação suficiente para saber se:



\- O valor não mudou.

\- O valor foi zerado.

\- O sistema falhou ao registrar o valor.



A decisão foi tratar valor nulo como ausência de informação, não como zero. Por isso, um pedido com valor nulo na origem é considerado como divergência caso o destino tenha um valor.



\# Limitações



\- Se houver dois eventos com exatamente o mesmo horário e a mesma operação, mas valores diferentes, o codigo escolhe um deles pela ordem de leitura. Isso pode gerar erros.

\- A solução carrega todos os dados em memória. Para um volume 1000 vezes maior, seria melhor processar por lotes ou usar um banco de dados.

\- A comparação assume que id\_pedido é a chave correta. Se a origem permitir reutilização de IDs, seria necessária outra chave.

\- Não foi possível identificar se uma divergência veio de falha na fila, falha na gravação do log ou falha na atualização do destino. O relatório mostra a diferenca, mas não a causa raiz.



\# Uso de IA



Foi usada IA para estruturar o codigo, revisar a lógica de reconstrução do estado e redigir a documentação. Assim como para revisão e teste de lógica da resolução do problema.



Como é esperado no dia a dia a IA não é, e não foi uma ferramenta perfeita, e foram necessárias correções e modificações em suas lógicas e códigos, especialmente na lógica de exclusão e novo evento posterior. No caso foi usada a plataforma perplexity, pelo hábito e pelo acesso a vários modelos como o GPT-SOL 6.2 e Claude Sonnet 5.5.

