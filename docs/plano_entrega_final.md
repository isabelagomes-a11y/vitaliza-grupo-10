# Plano da entrega final (20/12/2026) · Vitaliza

> **Histórico do planejamento.** Este é o documento interno com que o grupo planejou a entrega final, mantido como
> registro. Todas as frentes foram entregues e revisadas nos PRs #6 a #15, e as decisões que ele deixava em aberto foram
> tomadas na revisão (`decisoes.md`). O resultado está nos documentos de cada etapa e em `docs/negocios.md`.

Este plano parte dos dois retornos da entrega parcial da semana 5: a correção de Tecnologia (nota
demonstrativa 4,00) e o comentário de Negócios do Prof. Fabio. Ele liga cada crítica a uma ação e
divide as ações em frentes, cada uma com um dono e um revisor.

## A ideia central

A semana 5 respondeu "quem sai da Vitaliza". A etapa pedia "quem são os assinantes". O trabalho
feito continua valendo (a reconstrução da base, o registro de decisões, a campanha de agosto e o
modelo de churn), mas a ordem muda:

1. **Base confiável**, sem rótulo de saída nem variáveis de valor.
2. **Quem são os assinantes**: retrato da base.
3. **Segmentos do K-Means, sem usar a saída**, descritos como pessoas.
4. **Só depois, o churn**: o modelo dá o risco de cada assinante dentro do segmento.
5. **Threshold e ação**, com a renovação como gatilho, fora da definição dos segmentos.
6. **Mensagem** gerada pela GenAI com o segmento, o score e as variáveis do cliente.
7. **ROI e KPIs** com premissas rastreáveis (LTV, custo da intervenção, custo de IA, conversão
   tirada da campanha de agosto, uplift e payback).

## O que cada critério pede (Tecnologia)

| Critério | Conceito na semana 5 | Ações pedidas |
| --- | --- | --- |
| 1.1 Ambiente e contribuição | Não atende | Os quatro integrantes com commits e frente própria; PR só entra com revisão de colega; um só caminho de trabalho, sem soluções paralelas unificadas no fim; decisões do grupo registradas no PR ou em ata; notebook do K-Means sem os avisos de fonte; README e `AGENTS.md` com o escopo desta etapa |
| 1.2 Documento executivo | Atende parcialmente | Relatório e apresentação abrem pelo perfil dos assinantes de cada segmento; a saída vem depois, como uma das leituras; AUC, silhueta e estabilidade traduzidas para negócio ou levadas para a documentação técnica |
| 1.3 Documentação técnica | Atende parcialmente | Um documento para a preparação, um para a exploração e um para a segmentação, cada um apontando para o `decisoes.md` e para o notebook; revisão de outro integrante no PR antes de entrar na `main` |
| 2.1 Conteúdo | Atende parcialmente | Ordem: montar a base, descrever os assinantes, segmentar com o K-Means; a base não nasce com o rótulo de saída nem com as variáveis de valor; churn e valor só como leitura dos segmentos; segmentos aplicados à base de 30/09 (a de 31/07 serviu para medir a saída) |
| 2.2 Storytelling | Atende parcialmente | A história parte de "quem são os assinantes"; a exploração apresenta as variáveis que entram no K-Means; a história fecha com os segmentos do K-Means e o perfil de cada um |
| 2.3 Conexão com o módulo | Atende parcialmente | Grupos formados sem a informação de saída; ciclo de plano, aprovação e conferência por outro integrante visível no repositório |
| 3.1 Limpeza e preparação | Atende parcialmente | Recontar os treinos com todas as origens (app, Garmin, Apple Health), tratando as cópias do relógio e o fuso do Garmin; frequência e % ao ar livre da mesma contagem; refazer a camada de pouco uso do anual; idades impossíveis vazias, como na decisão original; registrar a tradução dos tipos e o fuso no `decisoes.md` |
| 3.2 Análise exploratória | Atende parcialmente | Descrever a base antes de olhar a saída (plano, canal, aquisição, relógio, frequência, modalidade, região, objetivo declarado); gráfico de distribuição de cada variável do K-Means com forma, assimetria, extremos e tratamento; gráfico que justifica o log; a ordenação por AUC sai do centro da exploração |
| 3.3 Segmentação | Atende parcialmente | k escolhido pelas lentes (inércia, silhueta, estabilidade) e pelo sentido de negócio, sem impor k = 4; o plano não define os grupos sozinho (nem pelo 0/1, nem pelos meses até a renovação, que valem zero no mensal); conferir que os grupos não se dividem só por plano; quem não treinou fora do 0% ao ar livre, com o tratamento explicado; K-Means avaliado sem a saída; os grupos do K-Means são a segmentação da entrega |
| 3.4 Caracterização | Não atende | Segmentos que não mudam com o calendário; perfil com variáveis que não repetem a regra; cada grupo descrito pelas pessoas (como e quando treinam, plano, canal, tempo de casa, relógio, objetivo declarado, região, idade, sexo); para cada grupo, o que o perfil significa para produto, conteúdo e comunicação; nomes e blocos das personas sem foco em saída; renovação como gatilho de ação |
| 3.5 Interpretação | Atende parcialmente | Refazer a camada de uso com todos os treinos e reler o efeito da campanha de agosto nesse grupo antes de transformá-lo em regra; para cada segmento, o que a Vitaliza aprende e o que muda; saída como leitura adicional dos grupos |

## O que pede o retorno de Negócios (Prof. Fabio)

- Consolidar a história.
- Resolver a diferença entre o total do cartão A e os subconjuntos do relatório.
- Padronizar a identificação do grupo (G10 em todo documento; o repositório passou a se chamar `vitaliza-grupo-10` em 18/12).
- Conectar segmentos e métricas do modelo ao threshold, à recomendação, à mensagem do app e às
  métricas de acompanhamento.
- Estruturar a narrativa nos seis slides do guia. **A confirmar com o Prof. Fabio ou a Profa.
  Natália:** o guia de artefatos em `docs/` não detalha os seis slides.
- Usar somente o case v1.
- ROI na entrega final, com premissas e custos rastreáveis.

## Frentes de trabalho

Cada frente é um PR com um dono e um revisor. O PR só entra na `main` depois da revisão, com
comentário, conferência dos números e pedido de mudança quando for o caso. O plano da frente e a
aprovação ficam registrados na descrição do PR.

| Frente | O que entrega | Critérios | Depende de | Dono | Revisor |
| --- | --- | --- | --- | --- | --- |
| A. Preparação (concluída, PR #6) | Recontagem dos treinos (fuso do Garmin, cópias do relógio, tipos traduzidos); idades impossíveis vazias; base de 30/09 descritiva, sem rótulo nem valor; entradas no `decisoes.md`; documento de preparação | 3.1, 2.1, 1.3 | — | Isabela | Igor |
| B. Exploração (concluída, PR #7) | Retrato da base com as oito variáveis; distribuição de cada candidata do K-Means (binário do plano, zeros do ar livre, motivo do log); documento de exploração | 3.2, 2.2, 1.3 | A | | |
| C. Segmentação (concluída, PR #8) | K-Means sem a saída; tratamento do plano e de quem não treinou; k pelas lentes; notebook sem avisos; documento de segmentação | 3.3, 2.3, 1.3 | A, B | | |
| D. Caracterização e leitura (concluída, PR #9) | Persona de cada grupo descrita pelas pessoas, com implicações para produto, conteúdo e comunicação; depois, saída, valor e campanha de agosto como leitura de cada grupo; renovação como gatilho | 3.4, 3.5 | C | | |
| E. Executivo | Relatório e apresentação reescritos (assinantes → segmentos → leitura de risco), métricas traduzidas, total do cartão A conferido, identificação G10 padronizada, seis slides | 1.2, 2.1, 2.2, Negócios | D | | |
| F1. Modelo de churn | Modelo refeito com a contagem nova, interpretação, análise de erros, threshold, score na base de 30/09 | Semana 10, Tecnologia | A, C | | |
| F2. App preditivo-generativo | App em Marimo com o score e a mensagem de retenção gerada pela GenAI a partir do segmento, do score e das variáveis | Semana 10, Tecnologia | F1, D | | |
| F3. Plano de intervenção e ROI | Segmentos-alvo, oferta e comunicação por segmento, ROI com premissas rastreáveis, desenho do teste e KPIs | Semana 10, Negócios | D, F1, F2 | | |
| G. Processo | README e `AGENTS.md` com o escopo novo; ata curta das decisões do grupo; conferência de que toda frente passou por revisão | 1.1, 2.3 | — | | |

## Passo a passo de cada frente

Para cada frente: o ponto de partida, os passos e quando ela está pronta. Toda frente termina com o
mesmo fechamento: registrar as escolhas no `decisoes.md` (motivo, critério e linhas afetadas), abrir o PR
com o plano na descrição e pedir a revisão de um colega que não seja o dono.

### A. Preparação · concluída (PR #6)

Entregue no PR #6 (`recontagem-treinos`). Detalhes em `docs/preparacao.md`. As duas decisões que ficavam com o revisor
foram tomadas (`decisoes.md`):

- Treinos sobrepostos (48.096): **marcados com `sobreposto`, sem remover**; seguem na contagem (08/12).
- Regra "não contatar o anual com pouco uso": **decidida com os segmentos prontos, na frente D** (veja abaixo).

### B. Exploração · concluída (PR #7)

Entregue no PR #7 (`exploracao` dona: Isabela). Resultado em `docs/exploracao.md`, com a proposta de
variáveis para a frente C. Achado que voltou para a limpeza: o relógio grava HIIT como "funcional".

O que foi pedido:

**Parte de:** `dados/processados/base_30set.parquet`, que sai de `src/build_base_30set.py`, e de
`saidas/base_30set/resumo_variaveis.csv`. Não usar a saída nem a base de 31/07.

1. Retrato da base: um gráfico por variável descritiva, mostrando a distribuição e não a saída. Plano,
   canal de cobrança, canal de aquisição, relógio, treinos/mês, modalidade, horário, região, objetivo,
   idade e sexo.
2. Para cada candidata ao K-Means (treinos/mês, % ao ar livre, meses de casa e as que o grupo propuser),
   o gráfico de distribuição com a forma, a assimetria, os extremos e o que fazer com eles.
3. O gráfico que justifica o log nas variáveis de cauda longa, antes e depois do log.
4. Mostrar o que a correção apontou: o plano é binário e quem não treinou (737) não tem % ao ar livre.
5. Cruzamentos descritivos entre as variáveis (ex.: relógio × modalidade, aquisição × objetivo), sem
   olhar a saída.
6. Reescrever `src/build_eda.py` e `notebooks/eda.ipynb`. A ordenação por AUC contra a saída sai da
   exploração.
7. Escrever `docs/exploracao.md`, apontando para o notebook e para o `decisoes.md`.

**Pronta quando:** quem lê sabe como é a base e por que cada variável do K-Means foi escolhida, sem ter
visto nenhuma taxa de saída.

### C. Segmentação · concluída (PR #8)

Entregue no PR #8 (`segmentacao`; dona: Isabela). Resultado em `docs/segmentacao.md`: 4 grupos do K-Means
(k pelas três lentes e pelo negócio) e o segmento de quem não treinou no trimestre.

O que foi pedido:

**Parte de:** a base de 30/09 e das variáveis escolhidas na frente B. Código atual em
`src/vitaliza/kmeans.py` e `src/build_kmeans.py`.

1. Tirar a saída de todo o processo: nada de AUC nem churn para escolher variáveis, k ou grupos.
2. Tratar o plano para que ele não defina os grupos sozinho. Duas opções para o grupo escolher e
   registrar: deixá-lo fora das variáveis e usá-lo só para descrever, ou rodar o K-Means dentro de cada
   plano. Os dias até a renovação ficam fora.
3. Tratar quem não treinou no período (737): por exemplo, separá-los como um grupo à parte antes do
   K-Means. Explicar a escolha.
4. Log e padronização das variáveis, como justificado na frente B.
5. Escolher o k pelas lentes (inércia, silhueta e estabilidade entre subamostras) e pelo sentido de
   negócio. Não impor k = 4.
6. Conferir que os grupos não se dividem só por plano: cruzar grupo × plano.
7. Limpar os avisos de fonte do notebook do K-Means.
8. Gravar o segmento de cada assinante (ex.: `dados/processados/segmentos_30set.parquet`).
9. Escrever `docs/segmentacao.md`.

**Pronta quando:** os grupos saem só do K-Means, são estáveis e cada um tem uma diferença clara de
comportamento que não seja só o plano.

### D. Caracterização e leitura · concluída (PR #9)

Entregue no PR #9 (`caracterizacao`; dona: Isabela). Resultado em `docs/caracterizacao.md`: personas sem saída,
depois saída, valor, campanha e gatilho por segmento. A regra "não contatar" foi **decidida na revisão do PR #9
(Igor, 09/12)**: vale só para "Sem treino no trimestre".

O que foi pedido:

**Parte de:** os segmentos da frente C e a base de 30/09.

1. Para cada grupo, o perfil comparado com a média da base: como e quando treina, modalidade, plano e
   canal, tempo de casa, relógio, objetivo declarado, região, idade e sexo.
2. Nome e persona de cada grupo descritos pelas pessoas, sem falar de saída.
3. Para cada grupo, o que o perfil significa para produto, conteúdo e comunicação.
4. **Só depois**, a leitura de risco e de valor de cada grupo: saída, receita e o resultado da campanha
   de agosto por grupo.
5. A renovação como gatilho de ação (quando agir), fora da definição dos grupos.
6. Decidir com o grupo a regra do anual com pouco uso, se a frente A não tiver fechado isso.

**Pronta quando:** quem lê consegue imaginar quem está em cada grupo e o que oferecer a ele, antes de ver
qualquer taxa de saída.

### E. Executivo (Negócios)

**Parte de:** as frentes B, C e D. Código atual em `src/entrega/` (relatório, mini deck, gráficos).

1. Reescrever o relatório e o deck na ordem: quem são os assinantes → segmentos → leitura de risco.
2. Traduzir AUC, silhueta e estabilidade para linguagem de negócio, ou levar para a documentação técnica.
3. Conferir o total do cartão A contra os subconjuntos do relatório (pedido do Prof. Fabio).
4. Padronizar a identificação do grupo: G10 em todo documento; o repositório passou a se chamar `vitaliza-grupo-10` em 18/12.
5. Estruturar a narrativa nos seis slides do guia. Antes, confirmar com o Prof. Fabio ou a Profa.
   Natália qual é esse guia, porque ele não está em `docs/`.
6. Usar só o case v1.

**Pronta quando:** um diretor sem formação técnica entende a escolha dos segmentos e a recomendação.

### Próximos passos: a entrega nova da semana 10 (F1 a F3)

As frentes B a E ajustam a entrega da semana 5. As frentes F1 a F3 são o que a entrega final pede de
novo (guia de artefatos, semana 10):

- **Tecnologia:** aplicativo web que roda um modelo preditivo de churn em Python, mostra o risco de um
  assinante e chama uma API de GenAI para gerar um texto de retenção personalizado.
- **Negócios:** plano de intervenção que define quais segmentos de risco serão alvo, a oferta e a
  comunicação de cada um e o ROI esperado da campanha.

Como o guia avalia na semana 10:

| Trilha | Critério | Peso | O que separa o "excepcional" |
| --- | --- | ---: | --- |
| Tecnologia | Modelo preditivo de churn | 40% | Interpretação crítica (importância das variáveis, análise de erros) e trade-off entre precisão e recall justificado para retenção |
| Tecnologia | Integração preditivo-generativo | 40% | O prompt usa dinamicamente o segmento, o score e as variáveis do cliente |
| Tecnologia | Adequação ao problema | 20% | Código organizado e documentado; interface navegável por quem não é técnico |
| Negócios | Segmentação e estratégia de intervenção | 40% | Estratégia por segmento, com hipóteses de driver de churn e teste/aprendizado embutidos |
| Negócios | Racional financeiro (ROI) | 40% | Modelo realista, com custos de IA (tokens, infraestrutura) e KPIs (retenção, uplift, payback) |
| Negócios | Alinhamento ambidestro | 20% | Os segmentos alimentam o briefing da GenAI e a interpretação do modelo |

### F1. Modelo de churn

**Parte de:** o modelo feito em dezembro (regressão logística enxuta com 12 variáveis, a árvore e o
boosting). **Ele está na `dev` local da Isabela e ainda não foi commitado**: o primeiro passo é ela subir
esse código num PR próprio.

1. Refazer a tabela do modelo com a contagem de treinos nova e as idades vazias, e comparar as métricas
   com as de antes (AUC, AUC-PR, matriz de confusão).
2. Fechar a escolha entre logística, árvore e boosting e registrar o motivo.
3. Interpretação: importância das variáveis e análise de erros (onde o modelo erra e por quê).
4. Threshold: escolher o corte com o trade-off entre precisão e recall justificado pelo custo de contatar
   quem não sairia e de perder quem sai. A proposta de dois níveis registrada em 03/12 é o ponto de
   partida.
5. Aplicar o modelo à base de 30/09: o score de cada assinante, ao lado do seu segmento (frente C).
6. Escrever `docs/modelo.md`.

**Pronta quando:** cada assinante de 30/09 tem segmento e score, e o threshold está justificado.

### F2. App preditivo-generativo

**Parte de:** o modelo da F1 e as personas da frente D.

1. App em Marimo: escolher um assinante e ver o score, o segmento e as variáveis que mais pesam.
2. Prompt para a API de GenAI montado com o segmento, o score e as variáveis do cliente, mais o briefing
   de comunicação de cada persona (frente D).
3. Chave da API só no `.env`, nunca no código.
4. Registrar o custo por mensagem (tokens) para o ROI da F3.
5. Teste com assinantes de perfis diferentes, conferindo que o texto muda com o segmento e o risco.
6. README do app: como rodar e como usar, para quem não é técnico.

**Pronta quando:** uma pessoa não técnica escolhe um assinante e recebe uma mensagem de retenção coerente
com o perfil dele.

### F3. Plano de intervenção e ROI (Negócios)

**Parte de:** os segmentos (C), as personas (D), o score e o threshold (F1) e o custo da GenAI (F2).

1. Quais segmentos de risco serão alvo, com o driver de churn de cada um como hipótese.
2. Oferta e comunicação por segmento, coerentes com a mensagem gerada no app.
3. Conversão esperada tirada da campanha sorteada de agosto, não suposta. Inclui o resultado para quem
   treina com relógio (desafio −4,0 pp) e para o anual que de fato não treina (o contato aumentou o
   desligamento).
4. ROI com premissas rastreáveis: LTV dos assinantes em risco, custo da intervenção (cupom, desconto),
   custo de IA e conversão. Nada de conversão de 100%.
5. Desenho do teste: grupo de controle sorteado para medir o efeito da nova campanha.
6. KPIs de acompanhamento: retenção, uplift contra o controle e payback.

**Pronta quando:** segmento → score → threshold → recomendação → mensagem → métricas de acompanhamento
formam uma linha só, como pediu o Prof. Fabio, e cada número do ROI tem origem.

### G. Processo (o tempo todo)

1. Reescrever o README e o `AGENTS.md`: o projeto descreve os assinantes e segmenta antes de olhar o
   churn (hoje dizem "estudo de quem sai").
2. Preencher dono e revisor de cada frente na tabela acima.
3. Manter uma ata curta das decisões do grupo (ou registrá-las nos PRs).
4. Conferir que nenhum PR entrou na `main` sem revisão de colega.

## Ordem e prazos sugeridos

B e F1 podem começar juntas logo depois da A: F1 começa refazendo o modelo, que não depende dos
segmentos, e só no passo 5 precisa da frente C.

| Até | O que precisa estar na `main` |
| --- | --- |
| 10/12 | A (preparação) e G (README e `AGENTS.md`) |
| 12/12 | B (exploração); F1 com o modelo refeito |
| 14/12 | C (segmentação) |
| 16/12 | D (caracterização); F1 com threshold e score de 30/09 |
| 18/12 | E (executivo), F2 (app) e F3 (plano e ROI) |
| 19/12 | Revisão final do grupo e pasta do Drive |
| 20/12 | Envio no AdaLove, até 23:59 |
