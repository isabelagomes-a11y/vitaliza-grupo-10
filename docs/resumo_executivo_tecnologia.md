# Apresentação executiva de Tecnologia · texto de apoio

Semana 10 · G10 · dezembro de 2026  
Igor Moreira · Isabela Gomes · Lucas Murta · Roberto Fernandes Fortes Neto

> Gerado por `src/entrega/apresentacao_tecnologia.py`, junto com `saidas/entrega_semana10/Vitaliza_G10_Tecnologia.pptx`. Cada seção é um slide: o título é a mensagem, e o texto é a nota do apresentador (a mesma que está no PowerPoint). Detalhes e números: `docs/modelo.md`, `decisoes.md` e os documentos de preparação, exploração, segmentação e caracterização em `docs/`.

> **Pendente:** o slide 9 (aplicação em lote) espera `saidas/lote/resumo_lote.json`; até lá, ele mostra a marca PENDENTE e nenhum número do lote.

## 1. Negócio e dados

**O churn subiu de 5,6% para 6,6% ao mês; a pergunta é quem sai nos próximos 60 dias, e cada arquivo responde uma parte dela**

Somos o G10: Igor Moreira · Isabela Gomes · Lucas Murta · Roberto Fernandes Fortes Neto. A Vitaliza perde mais assinantes em 2026 do que em 2025: o churn médio foi de 5,6% ao mês para 6,6%. A pergunta de negócio é quem vai sair nos próximos 60 dias, a tempo de agir. A data de corte é 30/09/2026: nada depois dela entra na análise. Primeiro reconstruímos a base e conferimos com o enunciado: 17 números, todos sem diferença, incluindo os 14.753 pagantes de 30/09. A tabela liga cada pergunta do negócio ao arquivo que a responde e ao lugar em que ela entra. Um cuidado: o assinaturas.csv é um retrato de 01/10; a situação numa data vem do eventos_assinatura.csv.

*Fonte: enunciado do case; série reconstruída e conferida em saidas/entrega_final/numeros_entrega.json; decisoes.md (07/11 e 08/12); docs/modelo.md, seção 1*

## 2. Preparação dos dados

**A limpeza mudou os números: contar os treinos do relógio tirou 1.207 anuais do grupo de pouco uso**

Cada decisão de limpeza está no decisoes.md com motivo, critério e número de linhas. Mostramos as que mudaram números. A maior: até a semana 5, a frequência de treino vinha do uso_mensal, que só conta os treinos do app. Quem treina com Garmin aparecia com 1,0 treino por mês; contando o relógio, 7,3. Com isso, o grupo de anuais com pouco uso caiu de 3.342 para 2.135. Para contar o relógio sem contar duas vezes, juntamos as cópias relógio + app e corrigimos o fuso do Garmin. Também tiramos cobranças duplicadas, contas internas e idades impossíveis. Quem não treinou no trimestre fica com vazio, não com zero.

*Fonte: decisoes.md (07/11 e 08/12), com motivo, critério e linhas; docs/preparacao.md, seções 1 a 3; saidas/recontagem_treinos/recontagem_treinos.json*

## 3. Análise exploratória

**Há dois jeitos de treinar, rua e vídeo, e um grupo que não treina: a exploração definiu o que entra no K-Means**

A exploração foi feita sem olhar quem saiu nem quanto paga: ela descreve os assinantes e escolhe as variáveis. Três achados levam ao K-Means e ao modelo. Primeiro, o % de treinos ao ar livre não tem meio: 32% treinam até 20% ao ar livre e 58%, 60% ou mais. É uma boa variável para separar perfis. Segundo, 737 assinantes não treinaram de julho a setembro, quase todos anuais: para eles o % ao ar livre não existe, então viram um grupo à parte. Terceiro, o plano: entre quem treina 4 vezes ou mais por mês, anual e mensal treinam igual. O plano fica fora do K-Means, mas volta no modelo, porque o mensal decide todo mês se continua.

*Fonte: docs/exploracao.md (seções 2 e 4); saidas/graficos_eda/07_ar_livre_e_sem_treino.png e numeros_eda.json (base de 30/09, sem saída nem valor)*

## 4. Modelo de segmentação

**O K-Means com três variáveis de comportamento forma quatro segmentos estáveis, mais quem não treinou**

Os segmentos saem do K-Means com três variáveis de comportamento: treinos por mês, com raiz quadrada; % ao ar livre; e meses de casa, com log. Todas padronizadas. Ficam fora a saída e o valor, porque os grupos se formam sem saber quem saiu, e o plano, que dividia os grupos sozinho na semana 5. Escolhemos k = 4: só de 3 a 5 os grupos se repetem em qualquer subamostra; dentro dessa faixa, o 4 tem a maior silhueta (0,334) e é o menor k que separa quem quase parou de quem está chegando, que pedem ações diferentes. Os nomes saem do perfil mediano de cada grupo.

*Fonte: docs/segmentacao.md (seções 1 a 3); decisoes.md (08/12); saidas/graficos_segmentacao/02_segmentos.png e segmentacao.json*

## 5. Análise preditiva do churn

**Treinada em 31/05 e medida em 31/07, a regressão logística empata com os modelos complexos (AUC 0,834) e é a única que explica cada cliente**

O modelo responde: qual a chance de o assinante sair nos 60 dias seguintes à foto? Treinamos no passado e medimos no futuro: treino na foto de 31/05, com 11.965 pessoas; validação na de 31/07, a última com desfecho conhecido. Quem já desligou a renovação (96% a 99% saem) não passa pelo modelo: vai para uma regra, o Caminho A. Com essa variável a AUC iria a 0,93, mas o modelo só leria uma decisão tomada. Comparamos os 5 modelos vistos em aula, com as mesmas 10 variáveis, e fixamos a regra antes de medir: diferença de AUC menor que 0,01 é empate, e no empate fica o mais explicável. Logística, rede neural e XGBoost empatam; só a logística dá um peso por informação. Um limite: o tipo de modelo e o corte foram escolhidos olhando 31/07, e 85% das pessoas da validação já estavam no treino, em outra data.

*Fonte: docs/modelo.md (seções 2, 6 e 8); decisoes.md (12/12 e 15/12); saidas/graficos_modelo/comparacao_modelos.csv e explicabilidade_desempenho.png*

## 6. Análise preditiva do churn · as variáveis

**Dez informações que a Vitaliza já tem: quatro viram o motivo da mensagem, seis ajustam o risco**

Cada variável entrou com um número e uma frase de negócio; sem a frase, saía. Motivo de ação é algo sobre o que a Vitaliza pode agir, e vira o motivo da mensagem. Contexto ajusta o risco, mas nunca vira motivo: não se pede a ninguém que troque de celular. O peso mostra quanto cada uma muda o risco, todas na mesma escala, e nenhuma tem sinal contrário ao esperado. O plano pesa mais. Ficaram de fora, de propósito: a renovação desligada (é o Caminho A); idade e sexo, que não ajudam e ficam fora pela necessidade e pela não discriminação da LGPD; e lesão e objetivo de saúde, dados sensíveis, que custam pouco tirar.

*Fonte: saidas/modelo/logistica_enxuta.json (pesos padronizados); saidas/graficos_modelo/variaveis_modelo.csv (saída no treino de 31/05); docs/modelo.md, seção 3; decisoes.md (12 e 13/12)*

## 7. Fechamento · o corte

**Score de 0,20 ou mais vai para o WhatsApp: de cada 5 contatados, 1 ia sair, e achamos 45% de quem sai**

O modelo dá uma probabilidade; a Vitaliza precisa de uma regra. Score de 0,20 ou mais vai para o WhatsApp, que tem 1.500 vagas por mês; de 0,10 a 0,20, notificação ou e-mail; abaixo de 0,10, nenhum contato. Atendimento humano só a partir de 0,70, como teste. Precisão e recall puxam para lados opostos: em 0,20 a precisão é 20,4% e o recall 45%; em 0,10 o recall sobe para 85%, mas a precisão cai para 13,7%. O equilíbrio vem do custo de cada canal: notificação custa centavos e pode ir a muitos; o WhatsApp vai para quem tem mais risco. A acurácia engana: dizer que ninguém sai acerta 93,9%, sem achar ninguém. Por isso medimos precisão e recall.

*Fonte: corte.json e corte_matriz_confusao_metricas.csv (validação de 31/07, sem "Sem treino"); saidas/graficos_modelo/corte.png; docs/modelo.md, seção 10; decisoes.md (13/12)*

## 8. Fechamento · onde o modelo erra

**O modelo ordena pior quem está chegando, superestima o risco e ainda não foi medido numa foto nunca usada**

Onde o modelo erra: ordena pior em "Chegando" (AUC 0,758, contra 0,834 no total), porque quem acabou de chegar tem pouco histórico. E superestima o risco: previu 8,6% de saída e saíram 6,1%. O treino olhou junho e julho, quando quem treina na rua saía mais, e parte vem da campanha de agosto, dentro da janela. A ordem continua certa, então o corte usa a precisão medida, não a probabilidade. Os limites que a revisão pediu para deixar claros: a validação de 31/07 entrou na escolha do tipo de modelo e do corte; 85% das pessoas da validação já estavam no treino; dentro do mensal a AUC é 0,667 e no anual 0,952; e 61% do risco alto não tem motivo de ação.

*Fonte: corte_erros_por_segmento.csv e corte.json (validação de 31/07); docs/modelo.md, seções 2, 7, 9.2 e 14; decisoes.md (15/12, revisão do Roberto no PR #13); risco alto sem motivo: revisão do PR #14*

## 9. Aplicação do modelo com IA em lote

**O modelo e a GenAI rodam em lote sobre a base de 30/09: score, canal e mensagem para cada assinante**

A última etapa aplica o modelo a toda a base de uma vez. Para cada assinante, o modelo dá o score; o corte escolhe o canal; e a GenAI escreve a mensagem a partir do segmento e dos motivos de ação daquela pessoa. Para o Google só vão segmento, faixa, motivos, plano e canal; nunca nome, idade, sexo nem o score. Sem chave ou com erro, sai um texto de reserva pelo motivo principal. Quem é de "Sem treino no trimestre" ou tem risco baixo não recebe mensagem. PENDENTE: os números do lote entram quando saidas/lote/resumo_lote.json for gerado.

*Fonte: saidas/lote/resumo_lote.json, ainda não gerado (PR da aplicação em lote); fluxo: src/api.py, src/vitaliza/model.py e src/vitaliza/mensagem.py; decisoes.md (13/12)*

## 10. Próximos passos

**Antes de escalar: medir numa foto nunca usada, recalibrar a probabilidade e medir o efeito do contato**

Os próximos passos saem dos limites. Primeiro, medir o modelo numa foto posterior a 30/09, nunca usada em nenhuma escolha. Segundo, recalibrar a probabilidade, que está alta demais, antes de usá-la como taxa esperada no ROI. Terceiro, medir o efeito do contato: ele ainda é hipótese, e o atendimento humano a partir de 0,70 entra como teste com grupo de controle. Quarto, revisar uma amostra das mensagens da GenAI antes de enviar em escala.

*Fonte: docs/modelo.md, seção 14; decisoes.md (13 e 15/12); revisão do PR #14*
