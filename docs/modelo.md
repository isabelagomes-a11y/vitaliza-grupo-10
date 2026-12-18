# Modelo de churn · Vitaliza

Documento da frente F1 do plano da entrega final (`docs/plano_entrega_final.md`). Responde qual a chance de
cada assinante ativo em 30/09/2026 sair nos 60 dias seguintes, a partir de que corte a Vitaliza age e o que o
modelo acerta e erra em cada segmento.

> **Documento final (18/12):** seções 1 a 15 e Anexo A. O corte foi aprovado em 13/12, o texto foi revisado em
> 15/12 (revisão do Roberto) e a aplicação em lote entrou em 18/12 (seção 15). Dono: Lucas. Revisor: Roberto. Cada
> número aponta para a fonte. Decisões em `decisoes.md` (entradas de 12/12 a 18/12).

- **Modelo:** regressão logística com **10 variáveis**, treinada na foto de 31/05/2026.
- **Notebook:** `notebooks/modelo.ipynb`, gerado e executado por `src/build_modelo.py` (~8 min). Cada número
  deste documento aponta para uma seção dele ("nb §3" = seção 3); os números também ficam em
  `saidas/graficos_modelo/modelo.json`.
- **Código:** `src/vitaliza/model.py` (fotos, `FORA`, `ENXUTA`, `caminho_a`, `candidatos`, `principais_motivos`).
- **Modelo salvo:** `saidas/modelo/logistica_enxuta.joblib` (resumo em `logistica_enxuta.json`), pelo notebook (§6)
  ou, sem rodar o notebook, por `src/treinar_modelo.py`.
- **API:** `src/api.py` (`GET /saude`, `POST /prever`, `/docs`); como rodar no `README.md`.
- **Gráficos e números:** `saidas/graficos_modelo/` (`comparacao_modelos.csv`, `variaveis_modelo.csv`,
  `enxuta.json`, `explicabilidade_desempenho.svg/png`).
- **Corte, erros, score de 30/09 e clientes (seções 9.2 a 12):** `src/build_corte.py` (~4 min), que usa o modelo
  salvo sem treinar de novo. Tabelas em `saidas/graficos_modelo/corte_*.csv`, números em `corte.json`, gráfico em
  `corte.png/svg`.
- **Aplicação em lote (seção 15):** `src/build_lote.py`, a lista do mês de 30/09 com uma mensagem do Gemini por
  combinação (`saidas/lote/`).

## 1. A pergunta e o alvo

| Item | Definição |
| --- | --- |
| Pergunta | Qual a probabilidade de o assinante sair nos 60 dias seguintes à data da foto? |
| População | Pagantes ativos no fim da data da foto (`base.ativos_em`), **sem quem já desligou a renovação** (Caminho A) |
| Rótulo `y` | 1 se o período pago terminou até 60 dias depois da foto; 0 caso contrário |
| Origem do rótulo | `eventos_assinatura.csv` (nunca o retrato de `assinaturas.csv`) |
| Janela das variáveis | Até a data da foto. Treinos de todas as origens (app, Garmin, Apple Health): 30 e 90 dias |
| Unidade | Uma linha por `user_id` |

**Dois caminhos.** Quem já desligou a renovação automática já decidiu sair (96% a 99% dos que têm cobrança em
60 dias saem) e vai para uma **regra**, o Caminho A: oferta na hora da cobrança. O modelo cuida de quem ainda
não decidiu, o Caminho B. Com essa variável o modelo pareceria ótimo (AUC 0,936 no modelo da semana 5, que tinha
quem desligou a renovação na base; seção 5), mas só leria uma decisão já tomada (`decisoes.md`, 12/12).

## 2. Bases e divisão "no futuro"

Treina no passado e mede no futuro, porque é assim que o modelo será usado. Fonte: nb §1.

| Papel | Foto | Pagantes | Desligaram a renovação (Caminho A) | No modelo | Saídas em 60 dias | Taxa de saída |
| --- | --- | --- | --- | --- | --- | --- |
| Treino | 31/05/2026 | 14.102 | 2.137 | 11.965 | 1.022 | 8,5% |
| Validação | 31/07/2026 | 14.032 | 2.344 | 11.688 | 711 | 6,1% |
| Score | 30/09/2026 | 14.753 | 2.250 | 12.503 | sem desfecho (é a base que recebe o score) | — |

- Variáveis e hiperparâmetros escolhidos **só no treino**, com validação cruzada de 5 dobras, `random_state` = 42.
- O **tipo de modelo** (comparação e regra de empate, seções 6 e 8) e o **corte** (0,20 e 0,10, seção 10) foram
  escolhidos **olhando a validação de 31/07**. Por isso a medida nessa foto pode estar um pouco otimista: não há
  uma foto posterior, nunca usada, com desfecho (seção 14).
- 9.975 das 11.688 pessoas da validação (85%) já estavam no treino, em outra data. O teste é em um **período novo**,
  não em pessoas novas.
- 31/07 é a última foto com desfecho conhecido antes do corte (saídas até 29/09).

## 3. Variáveis

Regra: cada variável precisa de **número e de uma frase de negócio**; sem a frase, sai. Papel: **motivo de
ação** (pode virar motivo da mensagem ou gatilho) ou **contexto** (ajusta o risco, nunca vira motivo).
Pesos da logística final, padronizados, e taxa de saída no treino: nb §6 (`saidas/modelo/logistica_enxuta.json`);
demais evidências em `saidas/graficos_modelo/variaveis_modelo.csv`.

| Variável | O que mede | Papel | Peso | Saída no treino (com / sem) | Defesa de negócio |
| --- | --- | --- | --- | --- | --- |
| `mensal` | plano mensal | contexto | +2,88 | 16,6% × 1,2% (anual) | O mensal decide todo mês se continua; o anual só na renovação |
| `anual_na_janela` | anual com renovação nos próximos 60 dias | contexto | +1,12 | 11,5% × 8,4% | A renovação é o único momento em que o anual pode sair |
| `tempo_casa_d` | dias desde a primeira assinatura | contexto | −0,45 | 6,2% × 10,8% (acima × abaixo da mediana) | Quem está há mais tempo já criou o hábito |
| `android` | usa Android | contexto | +0,31 | 10,3% × 6,7% | Toda falha de GPS é de Android; mesmo sem falha, o Android sai mais (8,2% × 6,7%) |
| `ar_livre_share` | % dos treinos que são corrida, caminhada ou pedal | contexto | +0,32 | 10,3% × 6,8% (acima × abaixo da mediana) | Quem treina na rua depende de GPS e clima e tem alternativas grátis |
| `dias_desde_treino` | dias desde o último treino (91 = nenhum em 90 dias) | motivo de ação | +0,44 | 9,0% × 8,2% (acima × abaixo da mediana) | Parar de treinar é o primeiro sinal de que o app deixou de ter valor |
| `carencia_60d` | cobrança falhou e entrou em carência (60 dias) | motivo de ação | +0,51 | 100% (22 de 22) × 8,4% | Cobrança falhada vira saída se ninguém avisa para atualizar o pagamento |
| `post_meta_cumprida` | postou que cumpriu a meta (60 dias) | motivo de ação | +0,29 | 16,4% × 7,9% | Quem cumpriu a meta fica sem motivo para continuar: propor a próxima |
| `obj_evento_com_data` | no cadastro, objetivo com data (prova, festa, viagem) | contexto | +0,14 | 10,3% × 8,2% (1.795 pessoas) | Quem tinha uma data marcada tende a sair depois que ela passa; a ação é propor a próxima meta |
| `post_vida_mudou` | postou mudança de vida (60 dias) | motivo de ação | +0,18 | 26,4% (91 pessoas) × 8,4% | A rotina mudou: oferecer treinos curtos ou pausa |

Nenhum peso tem sinal contrário ao esperado. Escolha das 10 (nb §3): lasso L1, importância por permutação e
perda de AUC ao tirar cada variável, tudo na validação cruzada do treino; na ordem da permutação, entra a
variável com frase de negócio (`DEFESA` em `model.py`) e peso com o sinal esperado, até completar 10.
Candidatas 44 → 42 sem as repetidas (`seguindo` e `treinos_90d`; nb §2). **Decisão de 13/12:** `obj_evento_com_data`
(10º na permutação) ficava fora só porque faltava a frase dela em `DEFESA`; com a frase, a regra a escolhe e
`gps_falha_90d` (11º; a AUC não cai sem ela, porque Android e % ao ar livre já contam essa história) sai. Papel:
**contexto**, não motivo de ação: é uma resposta do cadastro, às vezes de anos atrás, e não um sinal recente; a
ação de propor a próxima meta já dispara pelo sinal recente `post_meta_cumprida`. Com a troca, a AUC da logística
vai de 0,849 para 0,850 na validação cruzada do treino e de 0,830 para 0,834 na validação (nb §5).

**Ficam fora, de propósito** (motivos em `FORA`, `src/vitaliza/model.py`; detalhes em `variaveis_modelo.csv`):

| Variável | Motivo | Evidência |
| --- | --- | --- |
| Renovação desligada | Define o Caminho A (regra própria, ação diferente) | 31,9% saem no treino; 96–99% com cobrança em 60 dias |
| Idade e sexo | A LGPD não os proíbe (não são dados sensíveis do art. 5º, II); ficam fora porque não ajudam, pelos princípios de necessidade e não discriminação (art. 6º, III e IX). Substitui a redação de 07/11 | AUC sozinha: idade 0,484 / 0,489, sexo 0,505 / 0,492 (treino / validação); incluir as duas muda a AUC em menos de 0,001 (nb §4) |
| `post_lesao`, `obj_saude` | Dados de saúde, sensíveis (LGPD art. 5º, II e art. 11); a lesão é deduzida de posts, sem a pessoa declarar | Tirar as duas: AUC na validação cruzada 0,855 → 0,850 (nb §4) |
| Colunas do `uso_mensal` | Contam só treinos do app; a contagem de treinos passou a vir de todas as origens (08/12) | Sessões no app (média de 3 meses) testada à parte: AUC sozinha 0,50 / 0,47 |
| Nível declarado, queda de treinos | Candidatas novas de 12/12, não ajudam | AUC sozinha ≈ 0,50; a queda já está em `dias_desde_treino` |
| `treinos_30d` | Repete `dias_desde_treino` (Spearman −0,54) e ganha peso com sinal contrário | AUC não muda sem ela |
| Plano em dias até a cobrança | Repete o plano (Spearman 0,83 e 0,90 com `mensal`); trocado por `anual_na_janela` | `decisoes.md`, 12/12 |
| Heatmaps | Não melhoram o modelo | `decisoes.md`, 03/12 |

## 4. Conferência de vazamento

- [x] Toda variável é calculada só com dados até a data da foto (`snapshot`, `text_features`).
- [x] Nenhuma variável usa `assinaturas.csv` como histórico (só a data da primeira assinatura, para o tempo de casa).
- [x] A contagem de treinos é a nova, com app, Garmin e Apple Health (`treinos.py`).
- [x] Variáveis de texto usam só registros anteriores à foto (60 dias para posts, 90 para chamados).
- [x] A validação de 31/07 não entra na escolha das variáveis nem dos hiperparâmetros (só o treino).
- **Limite conhecido:** a validação de 31/07 entrou na escolha do tipo de modelo e do corte (0,20 e 0,10). Não é
  vazamento no treino, mas a medida pode estar um pouco otimista, e não há foto posterior com desfecho (seção 14).
- [x] Sem `renovacao_desligada`: quem desligou sai da base do modelo (Caminho A); com ela, o modelo da semana 5
  tinha AUC 0,936 (seção 5).

## 5. Antes e depois da contagem nova de treinos

Substituída pelo desenho de 12/12 (validação no futuro e Caminho A fora): os números da semana 5 (AUC 0,936)
vinham de uma divisão sorteada dentro da mesma foto e incluíam quem desligou a renovação, por isso não são
comparáveis com os de agora (`decisoes.md`, 01/12 a 03/12, marcadas como substituídas).

## 6. Comparação dos modelos

Os 5 modelos de `candidatos()`, com as **mesmas 10 variáveis** para todos (nb §5; tabela completa no Anexo A e
em `saidas/graficos_modelo/comparacao_modelos.csv`). AUC, AUC-PR e "cobrança em 60 dias" medidos na validação
**com todo o Caminho B** (11.688 pagantes, inclusive "Sem treino no trimestre"). Na seção 10, as métricas do corte
usam o Caminho B **sem "Sem treino"** (11.158), que é quem pode ser contatado: ali a AUC é 0,828 e a AUC-PR, 0,267.

| Modelo | Família | Ajuste | AUC treino | AUC validação | Treino − validação | AUC-PR | AUC com cobrança em 60 dias |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Regressão logística** | Linear | C por validação cruzada (0,01 / 0,1 / 1 → 1) | 0,852 | **0,834** | 0,018 | 0,270 | 0,671 |
| Rede neural | Rede neural | 32 + 16 neurônios | 0,857 | 0,833 | 0,024 | 0,263 | 0,670 |
| XGBoost | Conjunto (boosting) | 300 árvores, profundidade 3 | 0,886 | 0,833 | 0,054 | 0,262 | 0,669 |
| Random Forest | Conjunto (bagging) | 500 árvores, folha ≥ 20 | 0,892 | 0,819 | 0,073 | 0,210 | 0,657 |
| Árvore de decisão | Árvore | profundidade e folha por validação cruzada | 0,847 | 0,809 | 0,037 | 0,185 | 0,641 |
| Árvore sem limite (exemplo) | Árvore | nenhum | 1,000 | 0,590 | 0,410 | 0,090 | 0,541 |

Precisão, recall, F1, acurácia e a matriz de confusão dependem do corte: estão na seção 10, nos dois limites
escolhidos (`saidas/graficos_modelo/corte_matriz_confusao_metricas.csv`).

![Explicabilidade × desempenho](../saidas/graficos_modelo/explicabilidade_desempenho.png)

## 7. Métricas por plano

Validação de 31/07, só Caminho B. Fonte: modelo salvo (`saidas/modelo/logistica_enxuta.joblib`) aplicado à foto
`dados/processados/modelo_foto_20260731.parquet`, separado por plano; recalculado em 15/12.

| Plano | Pessoas | Saídas | Taxa de saída | AUC |
| --- | --- | --- | --- | --- |
| Mensal | 5.511 | 612 | 11,1% | 0,667 |
| Anual | 6.177 | 99 | 1,6% | 0,952 |
| **Geral** | 11.688 | 711 | 6,1% | 0,834 |

- **Boa parte da AUC geral vem de separar mensal de anual:** só com a variável `mensal`, a AUC já é 0,707.
- **Dentro do mensal o modelo separa menos** (0,667), e é lá que estão 612 das 711 saídas (86%). É essa a AUC a ter em
  mente ao escolher quem contatar entre os mensais.
- **No anual a AUC é alta, mas são só 99 saídas,** e 90 delas vêm das 797 pessoas com renovação nos próximos 60 dias:
  o modelo acerta sobretudo porque sabe quando o anual pode sair.
- Entre quem tem cobrança nos próximos 60 dias (6.277 na validação, 683 saídas) a AUC da logística cai para 0,671
  (nb §5), pelo mesmo motivo: sem quem não pode sair na janela, fica a parte mais difícil.

## 8. A escolha do modelo: performance × explicabilidade

- **Modelo escolhido:** regressão logística com 10 variáveis.
- **Regra fixada antes de medir:** diferença de AUC na validação menor que 0,01 é empate, e no empate fica o
  mais explicável.
- **Por quê:**
  1. Empata com os melhores: logística 0,834, rede neural 0,833, XGBoost 0,833 na validação (nb §5, segunda célula).
  2. É a que menos decora (treino − validação 0,018, contra 0,054 do XGBoost).
  3. Dá um peso por variável, e a API usa esses pesos para dizer o "principal motivo" de cada cliente.
- **Menos é mais:** completa com 42 variáveis, 0,834; enxuta com 10, 0,834; ficamos com a enxuta (diferença
  0,0005, dentro da regra; nb §5).
- **Como é explicado:** peso × valor padronizado de cada variável (`principais_motivos`); só as de motivo de
  ação aparecem como motivo.

**Em linguagem de negócio:** um modelo simples, com dez informações que a Vitaliza já tem, acerta tanto quanto
os modelos complexos e ainda diz por que cada cliente está em risco.

## 9. Interpretação

### 9.1 Variáveis que mais pesam

Pesos padronizados (nb §6; `saidas/modelo/logistica_enxuta.json`).

| Posição | Variável | Direção | Peso | Leitura de negócio |
| --- | --- | --- | --- | --- |
| 1 | `mensal` | aumenta | +2,88 | O plano mensal é o maior risco: a decisão é todo mês |
| 2 | `anual_na_janela` | aumenta | +1,12 | O anual só sai quando chega a renovação |
| 3 | `carencia_60d` | aumenta | +0,51 | Cobrança falhada: todos os 22 casos do treino saíram |
| 4 | `tempo_casa_d` | reduz | −0,45 | Hábito criado protege |
| 5 | `dias_desde_treino` | aumenta | +0,44 | Parar de treinar antecede a saída |

### 9.2 Análise de erros por segmento

Fonte: `src/build_corte.py`; `corte_erros_por_segmento.csv` e `corte_calibracao_validacao.csv`.

Para saber onde o modelo erra, cada pagante da foto de 31/07 recebeu o segmento que teria naquela data: o K-Means
ajustado em 30/09 foi **aplicado**, sem treinar de novo, às variáveis de 31/07 (o mesmo procedimento da seção 4.2 do
`notebooks/segmentacao.ipynb`). Assim o segmento usa só o que se sabia em 31/07. FP = contatado que não sairia;
FN = saiu sem ser contatado.

| Segmento | Assinantes | Saídas | AUC | Saída real | Prevista | Prev./real | Precisão ≥ 0,20 | Recall ≥ 0,20 | FP ≥ 0,20 | FN ≥ 0,20 | FN ≥ 0,10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Rua · constante | 4.009 | 226 | 0,821 | 5,6% | 9,6% | 1,70 | 16% | 49% | 577 | 116 | 17 |
| Vídeo · constante | 3.944 | 194 | 0,847 | 4,9% | 6,3% | 1,27 | 36% | 32% | 110 | 131 | 54 |
| Chegando | 2.084 | 194 | 0,758 | 9,3% | 12,2% | 1,31 | 20% | 52% | 404 | 93 | 20 |
| Rua · quase parou | 1.121 | 69 | 0,877 | 6,2% | 8,0% | 1,30 | 23% | 52% | 120 | 33 | 9 |
| Sem treino no trimestre | 530 | 28 | 0,902 | 5,3% | 5,2% | 0,99 | 29% | 61% | 42 | 11 | 4 |
| **Total** | 11.688 | 711 | 0,834 | 6,1% | 8,6% | 1,41 | 21% | 46% | 1.253 | 384 | 104 |

Calibração por faixa de score:

| Faixa de score | Assinantes | Saída real | Prevista |
| --- | --- | --- | --- |
| 0,00 a 0,05 | 5.883 | 0,4% | 0,4% |
| 0,05 a 0,10 | 1.463 | 5,4% | 7,7% |
| 0,10 a 0,20 | 2.762 | 10,1% | 14,4% |
| 0,20 a 0,30 | 1.079 | 14,8% | 23,8% |
| 0,30 a 0,40 | 282 | 24,8% | 33,6% |
| 0,40 a 0,55 | 143 | 37,1% | 45,8% |
| 0,55 a 0,70 | 48 | 37,5% | 60,0% |
| 0,70 a 1,00 | 28 | 92,9% | 94,0% |

**Onde o modelo erra mais.**
- **Ordenar: em "Chegando"** (AUC 0,758, a menor). Hipótese: quem acabou de chegar tem pouco
  histórico. Com um ou dois meses de casa, "dias desde o último treino" e os posts ainda dizem pouco, e o modelo não
  separa bem quem vai ficar de quem só está testando o app. A precisão no limite alto (20%) fica perto da média, mas
  a ordem dentro do grupo é a pior.
- **Calibrar: o modelo superestima a saída em todos os segmentos, menos em "Sem treino"** (prevê 8,6%,
  saíram 6,1%), e mais em "Rua · constante" (1,70×).
  Hipótese: o treino olha junho e julho, inverno, quando quem treina na rua saiu mais
  (10,2% na rua contra 6,3% em vídeo); em agosto e setembro a
  diferença caiu (6,7% contra 5,3%). A ordem continua
  boa (AUC 0,834), mas **a probabilidade não deve ser lida como taxa exata**: por isso o corte
  usa a precisão medida na validação, e não a probabilidade, para calcular o retorno.
- **A campanha de 10/08 explica parte dessa diferença.** Ela caiu dentro da janela da validação (01/08 a 29/09); a do
  treino terminou antes, em 30/07. Com o modelo salvo e os grupos de `campanha_ago26.csv` (recalculado em 15/12):

  | Grupo na campanha | Pessoas | Prevista | Saída real | Prev./real |
  | --- | --- | --- | --- | --- |
  | Controle (sem contato) | 2.949 | 8,2% | 7,1% | 1,17 |
  | Contatado (cupom, desafio ou conteúdo) | 8.685 | 8,4% | 5,2% | 1,63 |
  | **Total da validação** | 11.688 | 8,6% | 6,1% | 1,41 |

  O total inclui 54 pessoas que não estavam na lista da campanha (todas saíram). O previsto é quase igual nos dois
  grupos, mas quem foi contatado saiu menos: sem o contato, o exagero do modelo é bem menor (1,17 vez). Limite: a
  saída real da validação, e a precisão usada no corte, já trazem o efeito da campanha em 3 de cada 4 pessoas.
- **"Sem treino no trimestre"** tem a maior AUC, mas não é contatado: as saídas dali são FN por decisão, não por erro
  do modelo.

## 10. O ponto de corte

**Decisão (13/12, aprovada pela Isabela; `decisoes.md`):** score de 0,20 ou mais → WhatsApp (1.200 vagas por mês no
Caminho B, porque o plano de Negócios dá 300 das 1.500 ao Caminho A;
CS só a partir de 0,70, como teste com grupo de controle); de 0,10 a 0,20 → low-touch (notificação ou e-mail);
abaixo de 0,10 → nenhum contato. "Sem treino no trimestre" nunca é contatado (`decisoes.md`, 09/12;
`docs/caracterizacao.md`, seção 5). A API usa esses limites (`FAIXAS` em `src/api.py`).

**Canal que a API devolve (`canal_sugerido`, `src/vitaliza/mensagem.py`):** alto (≥ 0,20) → WhatsApp; alto a partir
de 0,70 → atendimento humano (CS); médio → e-mail quando o motivo principal é a carência (a cobrança falhou e o
e-mail leva o link para atualizar o pagamento), senão notificação no app; baixo → nenhum canal e nenhuma mensagem.
O canal entra no briefing da mensagem e muda o tom e o comprimento: WhatsApp curto e pessoal (até 2 frases), CS como
roteiro de abertura, e-mail até 3 frases, notificação em 1 frase. **A capacidade é da lista do mês, não da chamada:**
a API avalia um assinante por vez e não sabe quantos já foram chamados no mês. O limite de 1.200 WhatsApp (mais 300
no Caminho A) e 300 CS por mês é aplicado na lista mensal (`src/build_lote.py`, seção 15: do maior score para o
menor; quem não cabe no WhatsApp desce para low-touch, como na tabela da seção 11). Por isso uma chamada com score
0,21 sempre devolve WhatsApp, mesmo que essa pessoa fique fora das 1.200 vagas do mês.

**Caminho A na API:** quem desligou a renovação (`renovacao_desligada="sim"`) continua sem score, mas recebe a
mensagem da oferta do plano dele, com o mesmo briefing de 7 campos e só pelo WhatsApp: mensal, 30% de desconto por 3
meses; anual, 1 mês grátis no fim do plano (enunciado, seção 03; `docs/negocios.md`, seções 2.3 e 3). O prompt proíbe
mudar o valor, inventar prazo de validade ou somar outra condição. Sem chave ou com erro, vem o texto de reserva da
oferta. "Sem treino no trimestre" não recebe mensagem também no Caminho A.

Fonte: `src/build_corte.py`; `corte_tabela_por_limite.csv`, `corte_curva_precisao_recall.csv`, `corte_matriz_confusao_metricas.csv`, `corte_maximin_laplace_maximax.csv`.

![O corte](../saidas/graficos_modelo/corte.png)

**A escada e as premissas.** Low-touch (notificação ou e-mail) R$ 0,01 por contato, sem limite; WhatsApp R$ 0,40, até
1.500 por mês no total (1.200 no Caminho B e 300 no A); CS (humano) R$ 18, até 300 por mês; teto de R$ 40 mil por mês. Valor retido por saída evitada:
R$ 89,16 (três meses do mensal, 29,72 × 3). **Nunca supomos que todo contato segura a pessoa:** o uplift (a fração de
quem ia sair, foi contatado e fica por causa do contato) é uma hipótese, em três cenários; quem não ia sair não muda.

| Cenário de uplift | Low-touch | WhatsApp | CS |
| --- | --- | --- | --- |
| pessimista | 0,5% | 3% | 10% |
| base | 1% | 6% | 20% |
| otimista | 2% | 10% | 35% |

Um contato se paga quando precisão × uplift × R$ 89,16 ≥ custo, ou seja, precisão × uplift ≥
0,011% no low-touch, 0,45% no WhatsApp e
20,2% no CS. O CS só se paga com precisão e uplift altos ao mesmo tempo.

**Tabela por limite** (validação, sem "Sem treino": 11.158 pagantes, 683 saídas; custo se todos
os contatados fossem por aquele canal):

| Limite | Contatados | Precisão | Recall | Custo low-touch | Custo WhatsApp | Custo CS | Cabe no WhatsApp? | Em 30/09 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0,70 | 26 | 92,3% | 3,5% | R$ 0 | R$ 10 | R$ 468 | sim | 34 |
| 0,55 | 72 | 58,3% | 6,1% | R$ 1 | R$ 29 | R$ 1.296 | sim | 78 |
| 0,40 | 204 | 45,1% | 13,5% | R$ 2 | R$ 82 | R$ 3.672 | sim | 225 |
| 0,30 | 458 | 33,6% | 22,5% | R$ 5 | R$ 183 | R$ 8.244 | sim | 563 |
| 0,25 | 760 | 27,4% | 30,5% | R$ 8 | R$ 304 | R$ 13.680 | sim | 915 |
| 0,20 | 1.521 | 20,4% | 45,4% | R$ 15 | R$ 608 | R$ 27.378 | não | 1.743 |
| 0,15 | 2.516 | 16,5% | 60,6% | R$ 25 | R$ 1.006 | R$ 45.288 | não | 2.769 |
| 0,10 | 4.252 | 13,7% | 85,4% | R$ 43 | R$ 1.701 | R$ 76.536 | não | 4.676 |
| 0,05 | 5.707 | 11,6% | 96,6% | R$ 57 | R$ 2.283 | R$ 102.726 | não | 6.247 |

A curva de precisão e recall está no gráfico abaixo (`saidas/graficos_modelo/corte.png`). A taxa de saída é baixa (6,1%),
então as probabilidades também são: com o limite de 0,70 dos exemplos do curso, contataríamos só
26 pessoas e acharíamos 3,5%
de quem sai.

**Métricas vistas em aula, nos dois limites** (validação, sem "Sem treino"; `corte_matriz_confusao_metricas.csv`):

| Limite | VP | FP | FN | VN | Precisão | Recall | F1 | Acurácia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alto (≥ 0,20) | 310 | 1.211 | 373 | 9.264 | 20,4% | 45,4% | 0,281 | 85,8% |
| médio (≥ 0,10) | 583 | 3.669 | 100 | 6.806 | 13,7% | 85,4% | 0,236 | 66,2% |
| ninguém sai (ninguém contatado) | 0 | 0 | 683 | 10.475 | — | 0,0% | — | 93,9% |

- **Matriz de confusão no limite alto (0,20, WhatsApp ou CS):** 310 pessoas contatadas
  pelo WhatsApp ou CS que iam sair (VP); 1.211 pessoas contatadas que não iam sair (FP);
  373 pessoas que saíram e não foram contatadas pelo WhatsApp ou CS (FN; parte delas
  recebeu low-touch); 9.264 que não iam sair e ficaram fora do WhatsApp e do CS (VN).
- **No limite médio (0,10, qualquer contato):** 583 contatadas que iam sair;
  3.669 pessoas contatadas que não iam sair; 100 pessoas que
  saíram e não foram contatadas; 6.806 que não iam sair e não foram contatadas.
- **Por que a acurácia não serve aqui:** com 6,1% de saídas, dizer "ninguém sai" já acerta
  93,9%, mais que o limite alto
  (85,8%) e o médio (66,2%), sem achar nenhuma
  saída. Por isso a escolha usa precisão, recall e custo, não a acurácia. O F1 também não decide: ele pesa precisão e
  recall por igual, e aqui o peso certo vem do custo de cada canal (seção abaixo).
- **AUC-PR 0,267 contra a taxa-base de 6,1%:** um sorteio teria AUC-PR igual à
  taxa-base; o modelo fica 4,4 vezes acima. A AUC-ROC nesse mesmo grupo (Caminho B sem "Sem treino", 11.158
  pagantes) é 0,828. Com todo o Caminho B (11.688, seção 6), são 0,834 e 0,270.

**Maximin, Laplace e maximax** (calculados no corte antes da divisão com o Caminho A, com as 1.500 vagas do
WhatsApp no Caminho B; com a divisão, as 300 vagas de menor score do WhatsApp do B passam ao Caminho A, e essas
pessoas recebem low-touch; seção 11). Uma rodada = a lista de um mês (uma foto com score; as capacidades são por mês).
Valor líquido de uma rodada (saídas evitadas × R$ 89,16 − custo), na validação. Cada
linha é uma alternativa; cada coluna, um cenário de uplift. Maximin escolhe a de melhor pior caso; Laplace, a de
melhor média (cenários igualmente prováveis); maximax, a de melhor caso.

*Decisão 1 · limite alto (quem sobe do low-touch para o WhatsApp), sem CS, low-touch a partir de 0,10:*

| Alternativa | pessimista | base | otimista | maximin (pior) | Laplace (média) | maximax (melhor) |
| --- | --- | --- | --- | --- | --- | --- |
| alto ≥ 0,70 | R$ 261 | R$ 574 | R$ 1.158 | R$ 261 | R$ 664 | R$ 1.158 |
| alto ≥ 0,55 | R$ 283 | R$ 636 | R$ 1.269 | R$ 283 | R$ 729 | R$ 1.269 |
| alto ≥ 0,40 | R$ 343 | R$ 808 | R$ 1.574 | R$ 343 | R$ 908 | R$ 1.574 |
| alto ≥ 0,30 | R$ 382 | R$ 985 | R$ 1.917 | R$ 382 | R$ 1.095 | R$ 1.917 |
| alto ≥ 0,20 | R$ 314 | R$ 1.256 | R$ 2.595 | R$ 314 | R$ 1.388 | R$ 2.595 |

*Decisão 2 · quem vai para o CS (WhatsApp a partir de 0,20, low-touch a partir de 0,10):*

| Alternativa | pessimista | base | otimista | maximin (pior) | Laplace (média) | maximax (melhor) |
| --- | --- | --- | --- | --- | --- | --- |
| sem CS | R$ 314 | R$ 1.256 | R$ 2.595 | R$ 314 | R$ 1.388 | R$ 2.595 |
| CS ≥ 0,70 | R$ 7 | R$ 1.108 | R$ 2.692 | R$ 7 | R$ 1.269 | R$ 2.692 |
| CS ≥ 0,55 | R$ -690 | R$ 523 | R$ 2.284 | R$ -690 | R$ 706 | R$ 2.284 |
| CS ≥ 0,40 | R$ -2.701 | R$ -1.176 | R$ 1.075 | R$ -2.701 | R$ -934 | R$ 1.075 |
| CS = 300 maiores | R$ -4.253 | R$ -2.591 | R$ -124 | R$ -4.253 | R$ -2.323 | R$ -124 |

*Decisão 3 · limite médio (quem recebe low-touch), WhatsApp a partir de 0,20, sem CS:*

| Alternativa | pessimista | base | otimista | maximin (pior) | Laplace (média) | maximax (melhor) | contatos_low_touch |
| --- | --- | --- | --- | --- | --- | --- | --- |
| médio ≥ 0,20 | R$ 220 | R$ 1.040 | R$ 2.135 | R$ 220 | R$ 1.132 | R$ 2.135 | 21 |
| médio ≥ 0,15 | R$ 256 | R$ 1.123 | R$ 2.311 | R$ 256 | R$ 1.230 | R$ 2.311 | 1.016 |
| médio ≥ 0,10 | R$ 314 | R$ 1.256 | R$ 2.595 | R$ 314 | R$ 1.388 | R$ 2.595 | 2.752 |
| médio ≥ 0,05 | R$ 334 | R$ 1.311 | R$ 2.717 | R$ 334 | R$ 1.454 | R$ 2.717 | 4.207 |
| médio ≥ 0,00 | R$ 290 | R$ 1.277 | R$ 2.704 | R$ 290 | R$ 1.424 | R$ 2.704 | 9.658 |

**Por que escolhemos o nosso.**
- **Usamos Laplace.** Não temos medida do uplift de cada canal; não há motivo para achar o cenário pessimista ou o
  otimista mais provável. Maximin protege contra o pior caso, mas deixa capacidade parada; maximax aposta no melhor.
- **Limite alto = 0,20 (WhatsApp).** Ganha em Laplace (R$ 1.388 por rodada) e em
  maximax. Maximin preferiria 0,30 (R$ 382 contra
  R$ 314): no pior cenário, a faixa de 0,20 a 0,30 quase empata com o low-touch.
  Os limites do curso (0,70, 0,55 e 0,40) perdem nos três critérios porque deixam o WhatsApp quase vazio. Na prática,
  0,20 é também onde a capacidade acaba: em 30/09, 1.743 pessoas
  passam de 0,20, para 1.200 vagas no Caminho B (no corte antes da divisão com o Caminho A, eram 1.500).
- **CS só a partir de 0,70.** Com os limites do curso, os três critérios concordam em 0,70 para o CS (0,55 e 0,40 dão
  prejuízo no cenário base: a precisão de 0,40 a 0,70 fica perto de 40% e o CS pede precisão × uplift ≥
  20,2%). Mandar os 300 de maior score para o CS perde dinheiro nos três cenários.
  Entre "CS ≥ 0,70" e "sem CS", Laplace prefere sem CS por R$ 119
  por rodada, e maximax prefere o CS. **Ficamos com o CS a partir de 0,70 como teste**, com grupo de controle:
  são cerca de 34 pessoas por mês (R$ 612), quase todas com a cobrança
  falhando (79% em carência na validação, 93% saíram),
  e o teste mede o uplift do CS, que é o número que decide se ele vale. No pior cenário, o teste custa
  R$ 307 por rodada a mais que mandar essas pessoas para o WhatsApp.
- **Limite médio = 0,10 (low-touch).** Abaixo de 0,10 a precisão (5,4% de 0,05 a 0,10) fica
  abaixo da taxa de saída da base (6,1%): contatar ali é o mesmo que contatar ao acaso. Descer para 0,05
  rende só mais R$ 66 por rodada
  (Laplace), com 1.455 notificações a
  mais, e o custo de cansar a pessoa com mensagens (e de ela desligar as notificações) não está no R$ 0,01.
- **"Sem treino no trimestre" nunca é contatado**, qualquer que seja o score.
- **O teto de R$ 40 mil não é o limite:** o Caminho B custa cerca de R$ 1.126 por mês (seção 11). O que limita é a
  capacidade do WhatsApp e, no CS, o valor retido de R$ 89,16 contra R$ 18 por contato.

**O que o corte entrega na validação** (uma rodada do corte antes da divisão com o Caminho A: 26 no CS, 1.495 no
WhatsApp, 2.731 no low-touch; 583 dos 683 que saíram
receberiam algum contato): saídas evitadas e valor líquido de
12 e R$ 7 (pessimista),
25 e R$ 1.108 (base),
42 e R$ 2.692 (otimista).
O valor é pequeno porque o Caminho B sai pouco (6,1% em 60 dias) e o valor retido é de três meses. Com o WhatsApp
dividido (1.200 no B), o ROI do plano está em `docs/negocios.md` (seção 4), que também cuida do Caminho A e do
playbook de prevenção.

## 11. Score e segmento na base de 30/09

Contagem (nb §7): 14.753 pagantes, 2.250 no Caminho A, 12.503 recebem score; 25 estão em carência, todos entre os
que recebem score. Fonte: `src/build_corte.py`; `corte_score_30set_por_segmento.csv` e `corte_canal_30set_por_segmento.csv`.

Cada um dos 12.503 pagantes do Caminho B recebe a probabilidade de sair em 60 dias. Os
2.250 do Caminho A (desligaram a renovação) não recebem score: seguem a regra própria
(oferta na hora da cobrança). Os segmentos são os do K-Means de 30/09 (`src/vitaliza/segmentacao.py`).

| Segmento | Alto (≥ 0,20) | Médio (0,10–0,20) | Baixo (< 0,10) | Caminho B | Prob. média | Caminho A |
| --- | --- | --- | --- | --- | --- | --- |
| Rua · constante | 766 | 1.149 | 2.424 | 4.339 | 9,8% | 156 |
| Vídeo · constante | 169 | 871 | 3.114 | 4.154 | 6,4% | 501 |
| Chegando | 664 | 709 | 1.123 | 2.496 | 12,5% | 168 |
| Rua · quase parou | 144 | 204 | 683 | 1.031 | 7,8% | 1.171 |
| Sem treino no trimestre | 52 | 28 | 403 | 483 | 5,3% | 254 |
| **Total** | 1.795 | 2.961 | 7.747 | 12.503 | 8,9% | 2.250 |

**Leitura.**
- "Chegando" tem o maior risco médio (12,5%): 664
  pessoas na faixa alta, 27% do grupo.
- "Rua · constante" tem mais gente na faixa alta (766,
  43% da faixa), porque é um grupo grande; é também onde o modelo
  mais superestima a saída (seção 9.2), então parte desse alto é exagero.
- "Vídeo · constante" é o mais tranquilo (6,4% em média).
- "Sem treino no trimestre" tem 483 pessoas no Caminho B que recebem score, mas
  **não são contatadas** (sleeping dogs, `decisoes.md` de 09/12), qualquer que seja a faixa.
- No Caminho A, 1.171 dos 2.250
  (52%) estão em "Rua · quase parou": quem quase parou de
  treinar é quem mais desliga a renovação. O score de quem ficou no Caminho B é baixo (mediana
  0,3%); uma leitura provável é que quem ia sair já desligou a
  renovação e foi para o Caminho A.

Quem recebe o quê no Caminho B, pela escada do corte (seção 10) com a capacidade do plano de Negócios (1.200 vagas
no WhatsApp; as outras 300 ficam com o Caminho A; `numeros_negocios.json`, `caminho_b.por_segmento`):

| Segmento | CS | WhatsApp | Low-touch | Nenhum | Não contatar |
| --- | --- | --- | --- | --- | --- |
| Rua · constante | 12 | 490 | 1.413 | 2.424 | 0 |
| Vídeo · constante | 9 | 115 | 916 | 3.114 | 0 |
| Chegando | 10 | 487 | 876 | 1.123 | 0 |
| Rua · quase parou | 3 | 108 | 237 | 683 | 0 |
| Sem treino no trimestre | 0 | 0 | 0 | 0 | 483 |
| **Total** | 34 | 1.200 | 3.442 | 7.344 | 483 |

Custo do mês no Caminho B: CS R$ 612 + WhatsApp R$ 480 + low-touch R$ 34,42 = **R$ 1.126**, longe do teto de
R$ 40 mil. Quem passa de 0,20 mas não coube nas 1.200 vagas do WhatsApp (509 pessoas, as de menor score da faixa
alta, abaixo de 0,229) recebe low-touch. No corte antes da divisão com o Caminho A, eram 1.500 no WhatsApp, 3.142 no
low-touch e R$ 1.243 (`corte.json`). A lista do mês por pessoa está em `saidas/lote/lote_30set.csv` (seção 15).

## 12. Três clientes reais

Fonte: `src/build_corte.py`; `corte_tres_clientes.csv`.

Um de cada faixa, de segmentos diferentes, fora de "Sem treino". Em cada faixa e segmento, o cliente com motivo de ação
e score mais perto da mediana (um caso típico, não o extremo). Só o id anonimizado do data room: sem nome, e-mail,
idade ou sexo. Os motivos vêm de `principais_motivos` (só as variáveis de motivo de ação que empurram o score para
cima); as de contexto ajustam o risco mas não viram motivo. "Muitos dias sem treinar" quer dizer acima da média da base,
não um número fixo. No risco baixo os motivos aparecem, mas não geram contato.

|  | Cliente A | Cliente B | Cliente C |
| --- | --- | --- | --- |
| id (anonimizado) | `u_f34f63b3` | `u_7d248ee4` | `u_f3ad9969` |
| segmento | Chegando | Rua · constante | Vídeo · constante |
| faixa | alto | médio | baixo |
| probabilidade de sair em 60 dias | 31,2%* | 15,5% | 0,1% |
| mensal | 1 | 1 | 0 |
| anual_na_janela | 0 | 0 | 0 |
| tempo_casa_d | 57 | 1699 | 636 |
| android | 1 | 0 | 0 |
| ar_livre_share | 92% | 86% | 22% |
| obj_evento_com_data | 0 | 0 | 0 |
| dias_desde_treino | 12 | 24 | 13 |
| carencia_60d | 0 | 0 | 0 |
| post_meta_cumprida | 0 | 1 | 1 |
| post_vida_mudou | 0 | 0 | 0 |
| motivos (principais_motivos) | muitos dias sem treinar | postou que cumpriu a meta; muitos dias sem treinar | postou que cumpriu a meta; muitos dias sem treinar |
| canal | WhatsApp | Low-touch (app/e-mail) | Nenhum contato |
| ação sugerida | convite para voltar com um treino curto de 20 minutos | parabéns pela meta e proposta da próxima | nenhuma ação: risco baixo, só a comunicação normal do app |

\* Score do modelo sobre a foto de 30/09. Pela API, o mesmo cliente dá 31,3%
(`saidas/negocios/mensagem_cliente_a.json`), porque a API recebe o % de treinos ao ar livre arredondado (92%).

## 13. O que a F1 entrega às outras frentes

| Para | O quê | Onde |
| --- | --- | --- |
| F2 · app | Modelo salvo e API com o principal motivo por cliente | `saidas/modelo/`, `src/api.py` |
| F3 · ROI | Acionados por segmento, precisão e recall no corte, custo por canal | Seções 10 e 11 |
| Board Deck · Slide 4 | Corte, critério, alcance e três clientes reais | Seções 10 e 12 (gráfico `corte.png`) |
| Deck de Tecnologia · Slide 2 | Comparação e escolha do modelo | Seções 6 e 8 |

## 14. Limites

- Uma foto de treino e uma de validação; não há desfecho depois de 30/09.
- **A validação de 31/07 não é um teste intocado.** Variáveis e hiperparâmetros saíram só do treino, mas o tipo de
  modelo e o corte (0,20 e 0,10) foram escolhidos olhando essa foto: as medidas podem estar um pouco otimistas, e
  não há uma foto posterior, nunca usada, com desfecho.
- **Período novo, não pessoas novas:** 9.975 das 11.688 pessoas da validação (85%) já estavam no treino, em outra data.
- **Dentro do mensal o modelo separa menos** (AUC 0,667, contra 0,834 no geral); no anual (0,952) são só 99 saídas
  (seção 7).
- Carência é rara (22 no treino, todas saíram; 25 na foto de 30/09): o peso é grande e, com ela, o score vai a
  quase 100%.
- Entre quem tem cobrança em 60 dias o modelo separa menos (AUC 0,671).
- **O modelo prevê mais saídas do que acontecem.** Na validação de 31/07 prevê 8,6% e saíram 6,1% (1,4 vez); em
  "Rua · constante", 9,6% contra 5,6% (1,7 vez). A taxa de saída caiu de 8,5% no treino (junho e julho) para 6,1%
  na validação (agosto e setembro), e caiu mais na rua (10,2% → 6,7%) que no vídeo (6,3% → 5,3%); seção 9.2. Parte
  vem da campanha de 10/08, dentro da janela: o exagero é de 1,17 vez no controle e 1,63 vez em quem foi contatado. A
  ordem de risco continua certa (AUC 0,834). **Por causa desse limite, a probabilidade não é usada como taxa:** o
  corte e o ROI usam a precisão medida em cada faixa na validação, e não a probabilidade do modelo; o score só
  ordena quem recebe qual canal.
- O uplift de cada canal é hipótese, não medida (três cenários, seção 10); o CS a partir de 0,70 entra como teste
  com grupo de controle para medi-lo.
- A mensagem do `/prever` é gerada pelo Gemini (`gemini-3.5-flash-lite`, plano gratuito; `src/vitaliza/mensagem.py`;
  briefing de 7 campos da Aula 8). No plano gratuito o Google pode usar o que for enviado: só vão segmento, faixa,
  motivos de ação, plano e canal. Sem chave, com erro ou limite estourado, vem um texto pronto pelo motivo principal.
  Em 13/12 houve uma chamada real, para o Cliente A da seção 12 (`saidas/negocios/mensagem_cliente_a.json`, com
  entrada, prompt e resposta). "Sem treino no trimestre" não recebe mensagem. As mensagens da lista do mês são
  geradas por combinação, conferidas e aprovadas antes do envio (seção 15).

## 15. Aplicação em lote

A API gera uma mensagem por vez. Para a lista do mês, `src/build_lote.py` aplica o modelo à base de 30/09 inteira e
gera as mensagens por GenAI **uma vez por combinação, não uma vez por pessoa**.

**Como roda.** (1) Pontua os 14.753 pagantes de 30/09 com o modelo salvo e junta os segmentos de 30/09, refeitos com
o código e a semente de `src/build_corte.py`. (2) Aplica a capacidade do mês do plano de Negócios
(`docs/negocios.md`, seção 2) e confere por `assert` os totais de `numeros_negocios.json`. (3) Agrupa quem tem a
mesma combinação (Caminho B: segmento, faixa, canal, motivos de ação e plano; Caminho A: segmento e plano) e chama
`gerar_mensagem` uma vez por combinação. O texto vale para todos da combinação. (4) Confere cada texto (próximo
parágrafo). (5) Guarda os textos aprovados num cache por combinação (`cache_mensagens.json`): numa nova rodada, a
combinação aprovada não chama o Gemini de novo. Entre as chamadas há uma pausa de 4,5 s (premissa conservadora para
o plano gratuito). No 429 (limite do plano) ou no 503 (Google ocupado), espera 30 s e tenta de novo, até 3 vezes. Se
a chamada falhar, entra o texto de reserva, e a origem fica registrada. Sem a chave, o script roda inteiro: usa o
cache e, onde não houver texto no cache, usa o texto de reserva (`--so-reserva` ignora o cache).

**Como as mensagens são conferidas e aprovadas.** O processo tem três camadas:
- **O prompt:** recebe só segmento, faixa, motivos, plano e canal e traz as restrições do briefing (sem risco, score
  ou cancelamento; desconto só no Caminho A, com a oferta do plano). Também traz as restrições da lista do mês,
  reunidas em `RESTRICOES_LOTE` (`src/vitaliza/mensagem.py`, que valem também para a API): não inventar link,
  botão, conteúdo novo, recurso que o app pode não ter (como áudio), percurso ou data; não dizer que a Vitaliza
  "preparou" algo; não supor o gênero da pessoa; só português do Brasil, falando por "você"; um parágrafo só. No
  Caminho A, a mensagem começa por "Sua renovação automática está desligada": sem "pausou" (o plano segue ativo até
  a cobrança) e sem "vi que" ou "notei que", que soam como vigilância.
- **A conferência automática** (`conferir` em `src/build_lote.py`): cada texto do Gemini passa por 13 regras: as
  restrições acima, desconto fora do Caminho A, "pausou" ou "vi/notei que" no Caminho A, falar que a pessoa parou de
  treinar sem o sinal de inatividade e maiúscula no meio da frase. O texto reprovado não entra no cache: o Gemini gera de novo e, depois de duas
  gerações reprovadas, a combinação fica com o texto de reserva, com a origem "padrão (Gemini reprovado na
  conferência)". Um texto do cache que uma regra nova reprova sai do cache e é gerado de novo.
- **A conferência do grupo:** a equipe lê os textos de `mensagens_por_combinacao.csv`. Como a mensagem é por
  combinação, a lista do mês inteira tem 94 textos, e não 4.976. O texto que a equipe reprova sai do cache e é
  gerado de novo na rodada seguinte. A lista vai para o envio depois dessa aprovação.

Na lista de 30/09, as 94 mensagens foram aprovadas nas três camadas: as 94 vieram do Gemini, nenhuma da reserva.
Nenhuma cita risco, score ou cancelamento, e só as 7 do Caminho A citam a oferta do plano (30% por 3 meses no
mensal; 1 mês grátis no anual). As regras de `RESTRICOES_LOTE` e da conferência automática vieram da leitura das
rodadas de 18/12: cada problema encontrado virou uma regra. Na construção do lote, foram 217 chamadas ao Gemini no
plano gratuito: duas rodadas completas e 29 gerações nas revisões.

**A lista do mês (30/09).** No Caminho A, dos 2.250 que desligaram a renovação, 701 têm cobrança em 60 dias, e 600
ficam depois de tirar "Sem treino". O canal do Caminho A é só o WhatsApp. No mês entram 300: os 84 mensais e os 216 anuais de cobrança mais próxima. Os
outros 1.696 vão para a lista do mês da cobrança deles, e os 254 de "Sem treino" não são contatados. No Caminho B,
a escada do corte, com 1.200 vagas no WhatsApp, dá **34 CS, 1.200 WhatsApp, 3.442 low-touch, 483 não contatar e
7.344 sem contato**. Os totais batem com `numeros_negocios.json`. O canal do low-touch é e-mail quando o motivo é a
carência e notificação no app nos outros casos. Em 30/09, os 3.442 ficaram todos com notificação, porque os 19
contatados com carência estão no CS ou no WhatsApp.

**Números** (`saidas/lote/resumo_lote.json`):

| | Uma chamada por combinação (o lote) | Uma chamada por pessoa |
| --- | --- | --- |
| Pessoas contatadas | 4.976 | 4.976 |
| Chamadas ao Gemini numa lista nova | **94** (42 WhatsApp, 15 CS, 37 notificação) | 4.976 |
| Tempo das mensagens | 620 s (~10 min, com a pausa e as novas tentativas) | ~6 h com a mesma pausa |
| Custo no plano gratuito | R$ 0 | R$ 0, se o limite diário permitir |
| Custo no plano pago (US$ 0,30 e US$ 2,50 por milhão de tokens; câmbio R$ 5,50) | **R$ 0,11** por mês | R$ 5,08 por mês |

São 98,1% menos chamadas. O número de chamadas depende das combinações, não do tamanho da base: com 10 vezes mais
assinantes, as combinações quase não aumentam (o teto teórico é de 824: 4 segmentos × 6 pares de faixa e canal × 17
listas de motivos × 2 planos, mais 8 do Caminho A). Os tokens foram estimados como em `numeros_negocios.json`
(`genai_pago`): ~4 caracteres por token, contados nos prompts e nas respostas. O `resumo_lote.json` é o da rodada
com o cache e sem a chave, a mesma que o professor faz: 0 chamadas, as 94 mensagens vêm do cache, 1 a 2 min no total,
e os textos são iguais aos da rodada com a chave.

**Saídas** (`saidas/lote/`): `lote_30set.csv` (uma linha por pessoa: `user_id`, segmento, plano, caminho, score, que
fica vazio no A, faixa, contato, canal, motivos, ação, combinação, origem e texto); `mensagens_por_combinacao.csv`
(combinação, pessoas, texto, origem, conferência e tamanho do prompt e da resposta); `resumo_lote.json`;
`cache_mensagens.json` (os textos aprovados, por combinação).

**Limites.** (1) Uma mensagem por combinação é menos pessoal que uma por pessoa: só muda com segmento, faixa, canal,
motivos e plano. É o mesmo nível de informação que a API já manda ao Gemini, então nada do que o prompt usava se
perde. (2) A lista é de 30/09. Em produção, o lote roda uma vez por mês, com a foto nova, e só as combinações novas
chamam o Gemini e passam pelas três camadas de conferência. (3) A pausa de 4,5 s é uma premissa, não o limite
oficial, que o Google pode mudar. Com mais combinações, o 429 tem nova tentativa e, no pior caso, entra a reserva com
a origem registrada. (4) No plano gratuito, o Google pode usar o conteúdo enviado: só vão segmento, faixa, motivos,
plano e canal, sem dado pessoal nem score.

## Como refazer

Na raiz do projeto (Windows; no macOS troque `.venv\Scripts\python` por `.venv/bin/python`). Uma vez:
`.venv\Scripts\python -m ipykernel install --prefix .venv --name vitaliza`.

```powershell
$env:VITALIZA_KERNEL = "vitaliza"; .venv\Scripts\python src\build_modelo.py
```

```powershell
.venv\Scripts\python src\build_grafico_modelos.py
```

```powershell
.venv\Scripts\python src\build_corte.py
```

```powershell
.venv\Scripts\python src\testar_api.py
```

```powershell
.venv\Scripts\python src\build_lote.py
```

O último (1 a 2 min com o cache; ~12 min sem cache e com a chave) faz o lote de 30/09 com as mensagens (seção 15).

O primeiro gera e executa `notebooks/modelo.ipynb` (~8 min): fotos, Caminho A, repetidas, versão enxuta,
idade, sexo e saúde, comparação dos modelos (`comparacao_modelos.csv`), modelo salvo e contagem de 30/09
(`modelo.json`). O segundo faz o gráfico; o terceiro (~4 min, depois do primeiro) faz o corte, os erros por
segmento, o score de 30/09 por segmento e os três clientes (seções 9.2 a 12) e grava `corte_texto_para_docs.md`,
de onde saiu o texto dessas seções; o quarto testa a API. Para só regerar as tabelas ou o modelo salvo,
sem o notebook: `src/build_tabela_modelo.py` e `src/treinar_modelo.py`. Conferência de 13/12: antes da troca
de `gps_falha_90d` por `obj_evento_com_data`, o notebook reproduziu `comparacao_modelos.csv` sem nenhuma
diferença (0,0); depois da troca, as linhas da completa (42) continuam iguais e o modelo salvo tem AUC 0,8516
no treino e 0,8336 na validação.

## Anexo A. Comparação completa (10 e 42 variáveis)

Fonte: `saidas/graficos_modelo/comparacao_modelos.csv`. AUC na validação cruzada = média das 5 dobras do treino.

| Conjunto | Modelo | AUC treino | AUC val. cruzada | AUC validação | Treino − validação | AUC-PR | Cobrança em 60 dias |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Enxuta (10) | Regressão logística | 0,852 | 0,850 | 0,834 | 0,018 | 0,270 | 0,671 |
| Enxuta (10) | Árvore podada | 0,847 | 0,828 | 0,809 | 0,037 | 0,185 | 0,641 |
| Enxuta (10) | Random Forest | 0,892 | 0,837 | 0,819 | 0,073 | 0,210 | 0,657 |
| Enxuta (10) | XGBoost | 0,886 | 0,849 | 0,833 | 0,054 | 0,262 | 0,669 |
| Enxuta (10) | Rede neural | 0,857 | 0,840 | 0,833 | 0,024 | 0,263 | 0,670 |
| Enxuta (10) | Árvore sem limite | 1,000 | 0,598 | 0,590 | 0,410 | 0,090 | 0,541 |
| Completa (42) | Regressão logística | 0,860 | 0,852 | 0,834 | 0,025 | 0,264 | 0,673 |
| Completa (42) | Árvore podada | 0,854 | 0,822 | 0,797 | 0,057 | 0,180 | 0,617 |
| Completa (42) | Random Forest | 0,927 | 0,840 | 0,810 | 0,117 | 0,197 | 0,642 |
| Completa (42) | XGBoost | 0,906 | 0,852 | 0,837 | 0,069 | 0,267 | 0,679 |
| Completa (42) | Rede neural | 0,853 | 0,824 | 0,802 | 0,051 | 0,233 | 0,630 |
| Completa (42) | Árvore sem limite | 1,000 | 0,603 | 0,589 | 0,411 | 0,089 | 0,539 |
