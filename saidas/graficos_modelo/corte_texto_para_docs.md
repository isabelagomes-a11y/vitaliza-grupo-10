# Texto sugerido para o docs/modelo.md: score, erros, corte e clientes

Gerado por `src/build_corte.py` (não editar à mão; rodar de novo se o modelo mudar). Números da validação de 31/07
(Caminho B, 11.688 pagantes, 711 saídas, AUC
0,834) e do score de 30/09 (Caminho B, 12.503 pagantes). Tabelas em
`saidas/graficos_modelo/corte_*.csv`, números em `corte.json`, gráfico em `corte.png`.

Para a sessão principal: as seções abaixo substituem as pendências do `docs/modelo.md`; a linha do `decisoes.md` e as
`FAIXAS` da API estão no fim.

---

## Score de 30/09 por segmento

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
  mais superestima a saída (seção de erros), então parte desse alto é exagero.
- "Vídeo · constante" é o mais tranquilo (6,4% em média).
- "Sem treino no trimestre" tem 483 pessoas no Caminho B que recebem score, mas
  **não são contatadas** (sleeping dogs, `decisoes.md` de 09/12), qualquer que seja a faixa.
- No Caminho A, 1.171 dos 2.250
  (52%) estão em "Rua · quase parou": quem quase parou de
  treinar é quem mais desliga a renovação. O score de quem ficou no Caminho B é baixo (mediana
  0,3%); uma leitura provável é que quem ia sair já desligou a
  renovação e foi para o Caminho A.

Quem recebe o quê, pela escada do corte (seção seguinte):

| Segmento | CS | WhatsApp | Low-touch | Nenhum | Não contatar |
| --- | --- | --- | --- | --- | --- |
| Rua · constante | 12 | 639 | 1.264 | 2.424 | 0 |
| Vídeo · constante | 9 | 133 | 898 | 3.114 | 0 |
| Chegando | 10 | 605 | 758 | 1.123 | 0 |
| Rua · quase parou | 3 | 123 | 222 | 683 | 0 |
| Sem treino no trimestre | 0 | 0 | 0 | 0 | 483 |
| **Total** | 34 | 1.500 | 3.142 | 7.344 | 483 |

Custo do mês: CS R$ 612 + WhatsApp R$ 600 + low-touch
R$ 31,42 = **R$ 1.243**, longe do teto de R$ 40 mil. Quem passa de 0,20 mas
não coube nas 1.500 vagas do WhatsApp (209 pessoas, as de menor score da faixa alta, até
0,213) recebe low-touch.

## Erros por segmento (validação de 31/07)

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
- **"Sem treino no trimestre"** tem a maior AUC, mas não é contatado: as saídas dali são FN por decisão, não por erro
  do modelo.

## Corte: quem recebe qual contato

**A escada e as premissas.** Low-touch (notificação ou e-mail) R$ 0,01 por contato, sem limite; WhatsApp R$ 0,40, até
1.500 por mês; CS (humano) R$ 18, até 300 por mês; teto de R$ 40 mil por mês. Valor retido por saída evitada:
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

A curva de precisão e recall está em `saidas/graficos_modelo/corte.png`. A taxa de saída é baixa (6,1%),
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
  taxa-base; o modelo fica 4,4 vezes acima. A AUC-ROC nesse mesmo grupo é
  0,828.

**Maximin, Laplace e maximax.** Uma rodada = a lista de um mês (uma foto com score; as capacidades são por mês).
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
  passam de 0,20, para 1.500 vagas.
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
- **O teto de R$ 40 mil não é o limite:** o plano custa cerca de R$ 1.243 por mês. O que limita é a
  capacidade do WhatsApp e, no CS, o valor retido de R$ 89,16 contra R$ 18 por contato.

**O que o corte entrega na validação** (uma rodada, 26 no CS, 1.495 no
WhatsApp, 2.731 no low-touch; 583 dos 683 que saíram
receberiam algum contato): saídas evitadas e valor líquido de
12 e R$ 7 (pessimista),
25 e R$ 1.108 (base),
42 e R$ 2.692 (otimista).
O valor é pequeno porque o Caminho B sai pouco (6,1% em 60 dias) e o valor retido é de três meses. O
Caminho A e o playbook de prevenção ficam com Negócios.

## Três clientes reais de 30/09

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
| probabilidade de sair em 60 dias | 31,2% | 15,5% | 0,1% |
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

---

## Linha para o decisoes.md

| 2026-12-13 | modelo de churn, foto de 30/09/2026 | Definir o corte do score: quem recebe CS, WhatsApp, low-touch ou nada (Caminho B) | **Alto ≥ 0,20 → WhatsApp** (até 1.500 por mês, do maior score para o menor; quem não cabe recebe low-touch); **CS só para ≥ 0,70**, como teste com grupo de controle para medir o uplift; **médio 0,10 a 0,20 → low-touch**; abaixo de 0,10, nenhum contato; "Sem treino no trimestre" nunca é contatado. Critério de Laplace sobre três cenários de uplift (hipóteses, não medidas), valor retido R$ 89,16. Motivo: 0,20 tem a melhor média e é onde a capacidade do WhatsApp acaba; o CS só se paga com precisão alta (0,70); abaixo de 0,10 a precisão fica abaixo da taxa da base. Código `src/build_corte.py` | Score da logística enxuta; na validação de 31/07 (sem "Sem treino"): precisão 20,4% e recall 45,4% em 0,20; precisão 13,7% e recall 85,4% em 0,10 | Em 30/09: 34 CS, 1.500 WhatsApp, 3.142 low-touch, 7.344 sem contato e 483 não contatar, de 12.503; custo R$ 1.243 por mês. 0 linhas alteradas | Isabela, com o agente · revisão do Lucas pendente no PR |

## FAIXAS sugeridas para a API (`src/api.py`)

```python
# Corte de 13/12 (src/build_corte.py; docs/modelo.md, seção do corte). Laplace sobre três cenários de uplift.
# alto (>= 0,20): WhatsApp, até 1.500 por mês; CS (humano) só para >= 0,70, como teste com grupo de controle.
# médio (0,10 a 0,20): low-touch (notificação no app ou e-mail). baixo (< 0,10): sem contato.
# "Sem treino no trimestre" nunca é contatado, qualquer que seja a faixa.
FAIXAS = [(0.20, "alto"), (0.10, "médio"), (0.0, "baixo")]
LIMITE_CS = 0.70
```

Sugestão para `canal_sugerido` (hoje escolhe só entre e-mail e notificação, sem olhar a faixa): alto → "WhatsApp"
(ou "atendimento humano (CS)" se a probabilidade for 0,70 ou mais); médio → "e-mail" se o motivo for a carência,
senão "notificação no app"; baixo → nenhum contato. Lembrar que a capacidade do WhatsApp (1.500 por mês) é da lista
do mês, não de uma chamada da API.
