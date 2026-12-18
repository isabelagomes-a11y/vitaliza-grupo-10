# Apresentação executiva de Tecnologia · texto de apoio

Semana 10 · G10 · dezembro de 2026  
Igor Moreira · Isabela Gomes · Lucas Murta · Roberto Fernandes Fortes Neto

> Gerado por `src/entrega/apresentacao_tecnologia.py`, junto com `saidas/entrega_semana10/Vitaliza_G10_Tecnologia.pptx`. Cada seção é um slide: o título é a mensagem, e o texto é a nota do apresentador (a mesma que está no PowerPoint). Detalhes e números: `docs/modelo.md`, `decisoes.md` e os documentos de preparação, exploração, segmentação e caracterização em `docs/`.

## 1. Do negócio aos segmentos

**O churn subiu de 5,6% para 6,6% ao mês: para saber quem sai em 60 dias, partimos de como os 14.753 pagantes treinam**

Somos o G10: Igor Moreira · Isabela Gomes · Lucas Murta · Roberto Fernandes Fortes Neto. A Vitaliza perde mais assinantes em 2026: o churn médio foi de 5,6% ao mês em 2025 para 6,6% de janeiro a setembro de 2026. A pergunta é quem vai sair nos próximos 60 dias, a tempo de agir. A data de corte é 30/09/2026 e nenhuma análise usa informação posterior. Reconstruímos a base e conferimos 17 números do enunciado, todos sem diferença, incluindo os 14.753 pagantes de 30/09. O negócio e os dados se ligam assim: o eventos_assinatura.csv diz quem saiu e quando (o assinaturas.csv é só o retrato de 01/10); o atividades.parquet diz como cada pessoa treina; cadastro, questionário e posts dizem quem é e o que declarou; pagamentos e campanha de agosto dizem se a cobrança falhou e se o contato funciona.

Preparação. Toda decisão de limpeza está no decisoes.md com motivo, critério e linhas. A que mais mudou números: até a semana 5 a frequência vinha do uso_mensal, que só conta o app. Contando também Garmin e Apple Health, a mediana de quem usa Garmin vai de 1,0 para 7,3 treinos por mês, e a de Apple Watch de 2,3 para 8,0; os anuais com pouco uso caem de 3.342 para 2.135. Para isso juntamos 9.392 cópias relógio + app e 112 registros repetidos (1.254.475 → 1.244.971 treinos) e corrigimos o fuso de 207.954 treinos do Garmin. Também removemos 1.941 cobranças duplicadas, excluímos 60 contas da própria empresa e deixamos vazias 133 idades impossíveis.

Exploração, sem olhar saída nem valor. O % ao ar livre não tem meio: 32% treinam até 20% ao ar livre e 58%, 60% ou mais. 737 pessoas não treinaram de julho a setembro (734 anuais): para elas o % ao ar livre não existe, então formam um grupo à parte. O plano fica fora do K-Means: entre quem treina 4 ou mais vezes por mês, anual e mensal treinam igual.

Segmentação. O K-Means usa três variáveis de comportamento: treinos por mês (raiz), % ao ar livre e meses de casa (log), padronizadas. Saída, valor e plano ficam fora. k = 4: só de 3 a 5 os grupos se repetem em qualquer subamostra; dentro da faixa, o 4 tem a maior silhueta (0,334, estabilidade 0,986) e é o menor k que separa quem quase parou de quem está chegando.

*Fonte: enunciado do case e numeros_entrega.json (série conferida); decisoes.md (07/11 e 08/12); docs/preparacao.md, exploracao.md e segmentacao.md; recontagem_treinos.json, numeros_eda.json e segmentacao.json*

## 2. O modelo de churn

**Treinada em 31/05 e medida em 31/07, a regressão logística com 10 variáveis empata com os modelos complexos (AUC 0,834) e é a mais simples de explicar**

O modelo responde: qual a chance de o assinante sair nos 60 dias seguintes à foto? Treinamos no passado e medimos no futuro, como ele será usado: treino na foto de 31/05 (11.965 pessoas, 8,5% saíram), validação na de 31/07 (11.688, 6,1%), a última com desfecho conhecido, e score em 30/09 (12.503 pessoas). Quem já desligou a renovação (96% a 99% saem) não passa pelo modelo: vai para a regra do Caminho A (2.250 em 30/09). Com essa variável a AUC iria a 0,93, mas o modelo só leria uma decisão já tomada.

Comparamos os 5 modelos vistos em aula com as mesmas 10 variáveis e fixamos a regra antes de medir: diferença de AUC menor que 0,01 é empate, e no empate fica o mais explicável. Logística, rede neural e XGBoost empatam. A árvore podada e o XGBoost com SHAP também explicam o risco, mas a logística é a mais simples de explicar: um peso por informação, que vira o motivo da mensagem. Sobreajuste (AUC do treino menos a da validação): logística 0,018; rede neural 0,024; XGBoost 0,054; Random Forest 0,073; árvore podada 0,037. Uma árvore sem limite tira 1,000 no treino e 0,590 na validação. Com as 42 candidatas, o melhor modelo (XGBoost) tira 0,837: empate, então ficamos com 10.

As 10 variáveis: cada uma entrou com um número e uma frase de negócio. Motivo de ação é algo sobre o que a Vitaliza pode agir e vira o motivo da mensagem; contexto ajusta o risco, mas nunca vira motivo. Ficaram fora, de propósito, a renovação desligada (Caminho A), idade e sexo (sozinhas, AUC de 0,48 a 0,51; LGPD: necessidade e não discriminação) e lesão e objetivo de saúde (dado sensível; AUC de 0,855 para 0,850 sem elas).

Por plano, a AUC é 0,667 no mensal e 0,952 no anual; só a variável do plano já dá 0,707. Boa parte da AUC geral vem de separar mensal de anual.

*Fonte: docs/modelo.md (seções 1 a 3, 6 a 8); decisoes.md (12, 13 e 15/12); comparacao_modelos.csv; logistica_enxuta.json (pesos padronizados); variaveis_modelo.csv*

## 3. Fechamento

**Score de 0,20 ou mais vai para o WhatsApp e acha 45% de quem sai; como o modelo superestima o risco, o corte usa a precisão medida**

O modelo dá uma probabilidade; a Vitaliza precisa de uma regra. Score de 0,20 ou mais vai para o WhatsApp (atendimento humano só a partir de 0,70, como teste com grupo de controle); de 0,10 a 0,20, notificação ou e-mail; abaixo de 0,10, nenhum contato. Quem não treinou no trimestre nunca é contatado. Precisão e recall puxam para lados opostos: em 0,20, de cada 5 contatados 1 ia sair (20,4%) e achamos 45% de quem sai; em 0,10, achamos 85%, mas só 13,7% dos contatados iam sair. O equilíbrio vem do custo de cada canal. A acurácia engana: dizer que ninguém sai acerta 93,9% sem achar ninguém. A precisão média do modelo (AUC-PR 0,267) é 4,4 vezes a do acaso.

Capacidade do mês, pela divisão do plano de Negócios: das 1.500 vagas de WhatsApp, 300 vão para o Caminho A e 1.200 para o modelo. Em 30/09: 34 no atendimento humano, 1.200 no WhatsApp e 3.442 por notificação ou e-mail; custo do Caminho B de R$ 1.126 por mês. O corte antes da divisão com o Caminho A dava 1.500 no WhatsApp, 3.142 por notificação e R$ 1.243. A precisão de 20,4% é a da validação com o corte de 0,20 e a capacidade inteira; com as 1.200 vagas de Negócios, que ficam com o topo do score, ela é 20,8%.

Onde o modelo erra: ordena pior em "Chegando" (AUC 0,758, contra 0,834 no total), porque quem acabou de chegar tem pouco histórico. E superestima o risco: prevê 1,41 vez as saídas reais (1,7 em Rua · constante; 1,17 no controle da campanha de agosto e 1,63 em quem foi contatado). A ordem continua certa, então o corte usa a precisão medida, não a probabilidade.

Limites conhecidos, cada um com o seu controle: a validação de 31/07 entrou na escolha do tipo de modelo e do corte, então a AUC pode estar um pouco otimista; 9.975 das 11.688 pessoas da validação (85%) já estavam no treino, em outra data, então a validação mede um período novo, e não pessoas novas; o modelo superestima o risco (1,41 vez), por isso o corte usa a precisão medida, e não a probabilidade; e 1.056 dos 1.743 com score de 0,20 ou mais em 30/09 (61%) não têm motivo de ação, então a mensagem dessas pessoas é escrita pelo segmento.

*Fonte: corte.json e corte_matriz_confusao_metricas.csv (validação de 31/07, sem "Sem treino"); divisão do WhatsApp: numeros_negocios.json; docs/modelo.md (seções 9.2, 10 e 14); decisoes.md (13 e 15/12)*

## 4. Aplicação do modelo com IA em lote

**Em lote, 94 mensagens do Gemini cobrem as 4.976 pessoas contatadas em 30/09, a R$ 0,11 por mês no plano pago**

A última etapa aplica o modelo a toda a base de 30/09 de uma vez: 14.753 pessoas. Cada uma recebe o score e, pelo corte, um canal. Com a capacidade do plano de Negócios, são 4.976 contatadas: 300 do Caminho A por WhatsApp, 34 no atendimento humano, 1.200 no WhatsApp e 3.442 por notificação. Não recebem mensagem 483 de "Sem treino no trimestre", 7.344 com risco baixo e 1.950 do Caminho A sem cobrança neste mês ou que não devem ser contatados.

A GenAI não escreve uma mensagem por pessoa, mas uma por combinação de caminho, segmento, faixa, canal, motivos de ação e plano: são 94 combinações, e as 4.976 pessoas recebem o texto da sua. Isso reduz as chamadas ao Gemini em 98,1% (94 contra 4.976). No plano gratuito o custo é R$ 0; no pago, R$ 0,11 por mês, contra R$ 5,08 se fosse uma chamada por pessoa. As 94 mensagens vieram do Gemini (gemini-3.5-flash-lite) e passaram por uma conferência automática com 12 regras (por exemplo: não citar risco ou cancelamento, não prometer desconto fora do Caminho A, não inventar datas); nenhuma precisou do texto de reserva. Nesta rodada, as mensagens vieram do cache das gerações anteriores. Para o Google só vão segmento, faixa, motivos, plano e canal; nunca nome, idade, sexo nem o score.

Exemplo real (C013): Rua · constante · risco alto · WhatsApp · postou que cumpriu a meta · mensal, 200 pessoas. Mensagem: "Parabéns por bater sua meta recente e, para manter esse ritmo, abre o Vitaliza e define qual vai ser o seu próximo grande objetivo de treino."

*Fonte: saidas/lote/resumo_lote.json e mensagens_por_combinacao.csv (src/build_lote.py, PR #17); preço do Gemini: aistudio.google.com/docs/pricing, consultado em 13/12/2026, câmbio de R$ 5,50; decisoes.md (13/12)*
