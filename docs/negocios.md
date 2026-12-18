# Negócios · semana 10 · Vitaliza · G10

Board deck de retenção, playbook, briefing da GenAI, ROI, LGPD, plano B e recalibração. Base: assinantes pagantes
em 30/09/2026 (14.753) e validação de 31/07/2026. Nenhum número usa informação posterior a 30/09.

Arquivos desta entrega (gerados, não editar à mão):

| Arquivo | O que é | Como gerar |
| --- | --- | --- |
| `saidas/negocios/numeros_negocios.json` | todos os números, com 31 conferências contra o corte de Tecnologia | `src/entrega/dados_negocios.py` (~4 min) |
| `saidas/negocios/Vitaliza_G10_ROI.xlsx` | planilha do ROI com fórmulas abertas (premissas em azul) | `src/entrega/planilha_roi.py` |
| `saidas/negocios/Vitaliza_G10_Board_Deck.pptx` | deck de 6 slides para o Conselho | `src/entrega/apresentacao_negocios.py` |

Premissas de preço, custo e oferta: `docs/Vitaliza - Enunciado do case.pdf`, seção 03. Modelo e corte:
`docs/modelo.md` e `saidas/graficos_modelo/corte.json`. Segmentos e campanha: `docs/caracterizacao.md`.

---

## 1. A decisão em uma frase

**Começar pelo Caminho A (oferta na cobrança para quem desligou a renovação) e usar o modelo (Caminho B) no ponto
cego, com o WhatsApp primeiro para quem já avisou.** No cenário base, o plano custa R$ 2.376 por mês (com o servidor
na nuvem e a GenAI), retém R$ 4.802 e deixa R$ 2.426 líquidos (retorno de 1,02 sobre o custo). Isso tira 0,37 ponto do
churn: de 6,6% para cerca de 6,2% ao mês. No pessimista, deixa R$ 434, mas só se a oferta também funcionar no anual.
Sem efeito no anual, o base cai para R$ 1.093 e o pessimista vai para −R$ 233 (seção 4).

**Por que essa e não outra (a nossa tese, tirada dos dados):** metade das saídas avisa antes. Na validação de 31/07,
758 das 1.469 saídas (52%) foram de quem já tinha desligado a renovação, e 96% (anual) a 99% (mensal) dessas pessoas
saem. 69% delas (no Caminho A de 30/09; na base inteira, 70%) pagam pela loja e cancelam fora do app, então a oferta na tela de cancelamento não chega a elas: a
oferta tem que ir no intervalo entre o aviso da loja e a cobrança. Com uma precisão de 97%, uma mensagem de WhatsApp
vale R$ 5,91 no Caminho A, contra R$ 1,11 no Caminho B (precisão de 20,8% nas 1.200 vagas do B). Por isso o A fica com 300 das 1.500 vagas
do WhatsApp, e o B fica com as 1.200 restantes.

**A objeção mais forte, respondida.** "Quem desligou a renovação já decidiu; a oferta é desconto jogado fora."
Só 3% dessa turma ficariam de qualquer jeito. Mesmo dando a oferta a todos eles, o Caminho A se paga com um uplift
de 2,1%. Se o uplift for zero, a perda é de R$ 366 por mês. O ponto fraco é o anual, que responde por 71% do valor do A:
sem efeito nele, o A dá só R$ 75 por mês no cenário base. Mesmo assim ele continua primeiro: a mensagem ainda vale
R$ 1,47 no A contra R$ 1,11 no B, a perda máxima é menor e o teste responde antes. Por isso o teste lê o mensal e o
anual separados (seção 6). A objeção do outro lado é: "o modelo é a aposta
estratégica contra o Strava; o A é paliativo". O B sozinho dá R$ 1.084 por mês no cenário base e −R$ 21 no
pessimista. Além disso, um uplift de 6% no WhatsApp não é mensurável em menos de seis meses (seção 6). O B entra,
mas em segundo lugar e com teste.

---

## 2. Playbook por segmento

Escada de custos (enunciado, canais): low-touch (push sem custo, 1 por semana; e-mail R$ 0,01), WhatsApp R$ 0,40 (até
1.500 por mês), CS R$ 18 (até 300 por mês), teto do CRM de R$ 40 mil por mês, incluídos os descontos e a GenAI. Corte
do score (Tecnologia, `corte.json`): CS a partir de 0,70 (como teste); WhatsApp a partir de 0,20; low-touch de 0,10 a
0,20; abaixo de 0,10, nenhum contato.

Contatos de 30/09 com o WhatsApp dividido (`numeros_negocios.json`, `caminho_b.por_segmento`; Caminho A:
`caminho_a`):

| Segmento | CS | WhatsApp (B) | Low-touch | Não contatar | Caminho A (total) |
| --- | --- | --- | --- | --- | --- |
| Rua · constante | 12 | 490 | 1.413 | 0 | 156 |
| Vídeo · constante | 9 | 115 | 916 | 0 | 501 |
| Chegando | 10 | 487 | 876 | 0 | 168 |
| Rua · quase parou | 3 | 108 | 237 | 0 | 1.171 |
| Sem treino no trimestre | 0 | 0 | 0 | 483 | 254 (fora) |
| **Total** | **34** | **1.200** | **3.442** | **483** | **2.250** |

Com 1.200 vagas no WhatsApp, a última vaga vai para o score 0,229, e 509 pessoas acima de 0,20 recebem low-touch (no
corte original, com 1.500 vagas, eram 209).

**O sinal só vale quando existe.** O gatilho de cada segmento abaixo é o motivo de ação do modelo, e nem todo mundo tem
um. Das 1.743 pessoas de risco alto em 30/09 (score a partir de 0,20, sem "Sem treino"), **1.056 (61%) não têm nenhum
motivo de ação**: o risco delas vem do contexto (plano, tempo de casa, % ao ar livre, aparelho), e a mensagem sai só pelo segmento. Em
Chegando, 86 de 664 (13%) têm "muitos dias sem treinar"; em Rua · constante, 250 de 766 (33%) têm "cumpriu a meta"
(`numeros_negocios.json`, chave `sinais`).

### 2.1 Chegando · "Quem está chegando" (2.664; 18% da base)

- **Quem é:** está no primeiro ou no segundo mês de casa e treina um terço do que pretendia. Veio mais por
  influenciador. É o maior risco médio no modelo (12,5%), e 19,3% dos mensais saem em 60 dias.
- **Gatilho (motivo do modelo, quando houver; 13% do risco alto):** `dias_desde_treino` acima da média, o motivo de ação do Cliente A (`u_f34f63b3`,
  score 31,2%).
- **Canal:** WhatsApp a partir de 0,20 (487 pessoas); low-touch de 0,10 a 0,20 (876); CS só a partir de 0,70 (10).
- **Oferta:** nenhuma com custo. Um plano de início com uma meta realista e um treino de 20 minutos. Na campanha de
  agosto, o desafio tirou 5,9 pontos da saída do mensal e 7,6 pontos do desligamento do anual, sem custo
  (`docs/caracterizacao.md`, seção 4).
- **Momento:** nas primeiras semanas, assim que o treino falha.
- **Mensagem real do app** (Gemini, Cliente A, WhatsApp; `saidas/negocios/mensagem_cliente_a.json`): "Passando para
  saber se está tudo bem por aí e te lembrar que qualquer treino de 15 minutinhos hoje já te ajuda a retomar o pique.
  Bora voltar juntos?" Se a GenAI falhar, vai o texto de reserva: "Oi! Sentimos sua falta por aqui. Que
  tal voltar com um treino curto hoje? Separamos algumas opções de 20 minutos no app para você retomar no seu ritmo."
- **Quando não agir:** abaixo de 0,10. **Cuidado:** é o segmento onde o modelo ordena pior (AUC 0,758), então parte do
  alto é ruído. O grupo de controle diz se vale a pena.

### 2.2 Rua · constante · "Quem corre com rotina" (4.495; 30%)

- **Quem é:** corre, caminha ou pedala cerca de 3 vezes por semana e chega perto da meta. É 31% da receita.
- **Gatilho (quando houver; 33% do risco alto):** `post_meta_cumprida`. Quem cumpriu a meta fica sem motivo para continuar (Cliente B, `u_7d248ee4`,
  score 15,5%, low-touch).
- **Canal:** WhatsApp a partir de 0,20 (490); low-touch de 0,10 a 0,20 (1.413).
- **Oferta:** sem custo. A próxima prova ou um desafio de distância. O cupom funcionou no mensal (−5,4 pontos), mas
  aqui 80% dos contatados ficariam de qualquer jeito, então não usamos.
- **Momento:** logo depois do post da meta, quando houver; sem o post, na lista do mês.
- **Mensagem de exemplo:** "Parabéns pela meta cumprida! Que tal escolher o próximo desafio? No app você monta uma
  nova meta em poucos minutos."
- **Quando não agir:** no anual fora da janela de renovação (o anual só sai na renovação). **Cuidado:** aqui o modelo
  mais superestima o risco (1,70 vez o real), porque o treino olhou junho e julho, quando quem corre na rua saiu mais.
  Parte do exagero vem da campanha de 10/08, que caiu dentro da janela de validação. No total da validação (não só em
  Rua · constante), o previsto é 1,17 vez o real no controle e 1,63 vez em quem foi contatado (`docs/modelo.md`, seção 9.2).
  É o primeiro segmento a recalibrar (seção 6).

### 2.3 Rua · quase parou + Caminho A · "Quem corria e desacelerou" (2.202; 15%)

- **Quem é:** treina na rua de 1 a 2 vezes por mês, há quase um ano. É 13% da receita e 19% do que saiu. **53% já
  desligaram a renovação**: são 1.171 dos 2.250 do Caminho A.
- **Gatilho:** o aviso da loja de "renovação desligada" (Caminho A). Não é um score: é uma regra.
- **Canal:** WhatsApp, antes da cobrança (o mesmo canal do lote de 30/09). No mês, são cerca de 300 pessoas de todos os segmentos (84 mensais
  e 216 anuais), tiradas das 600 com cobrança nos próximos 60 dias, já sem "Sem treino".
- **Oferta (enunciado, seção 03):** no mensal, 30% de desconto por 3 meses (R$ 35,91); no anual, 1 mês grátis no fim
  do ciclo (R$ 25). É **o único lugar do plano com desconto**, porque é onde 97% sairiam sem ação. Dar o cupom às 1.200
  pessoas do WhatsApp do B custaria R$ 34 mil por mês, quase o teto do CRM, e 79% delas ficariam de qualquer jeito.
- **Momento:** entre o aviso da loja e a cobrança. No mensal, é a próxima cobrança; no anual, a renovação.
- **Mensagem real do lote** (Gemini, combinação C006: Rua · quase parou, anual, 152 pessoas;
  `saidas/lote/mensagens_por_combinacao.csv`, PR #17): "Como sua renovação automática está desligada, você pode religar
  agora no app para garantir um mês grátis no fim do seu plano anual e continuar com seus treinos, vídeos, metas e
  desafios."
- **Quando não agir:** "Sem treino no trimestre", mesmo dentro do Caminho A (101 das 701 cobranças em 60 dias).
  **Cuidado:** no anual, o mês grátis não mudou o desligamento em agosto (+0,3 a +2,6 pontos, intervalos cruzando o
  zero). Por isso o uplift do A é a premissa mais frágil e a primeira a ser medida.

### 2.4 Quando não agir: "Sem treino no trimestre" (737; 5%)

Nunca é contatado, qualquer que seja o score ou o caminho. Na campanha de agosto, o contato fez de +18 a +21 pontos
dos anuais desligarem a renovação (controle: 5,1%) nas três ações, com os intervalos acima de zero (`decisoes.md`,
09/12). É o caso clássico dos sleeping dogs: o contato lembra a pessoa de que paga por algo que não usa. O grupo tem
R$ 16.376 por mês de receita.

**Vídeo · constante** (4.655; 32%) **não tem oferta própria**, mas não fica fora do plano: recebe a mesma escada do
modelo, com a mensagem escrita para o segmento. Em 30/09 são 1.040 contatos (9 CS, 115 WhatsApp e 916 low-touch). Tem o
menor risco no modelo (6,4%), mas um terço dos anuais não renova (38%), e nenhuma ação de agosto mudou isso: a
renovação do anual vai também para investigação de produto.

---

## 3. Briefing da GenAI (7 campos)

É o briefing que já está no prompt (`src/vitaliza/mensagem.py`, `montar_prompt`), documentado aqui para o Caminho B:

| Campo | O que vai |
| --- | --- |
| 1. Persona | O segmento e uma frase de comportamento (por exemplo, "chegou há pouco tempo e ainda está criando o hábito") |
| 2. Dados de entrada | A faixa de risco (alto ou médio), o plano (mensal ou anual) e os motivos de ação do modelo (dias sem treinar, carência, meta cumprida, mudança de rotina). **Sem score, nome, e-mail, idade ou sexo** |
| 3. Objetivo | Que a pessoa volte a usar o app e continue assinando, agindo sobre o sinal principal |
| 4. Tom | Próximo, positivo e respeitoso, como um treinador que incentiva; o jeito muda com o canal (WhatsApp: pessoal e direto, como uma conversa) |
| 5. Canal | O da escada (WhatsApp, e-mail ou notificação) |
| 6. Comprimento | Pelo canal: WhatsApp até 2 frases curtas; e-mail e CS até 3; notificação 1 frase de até 120 caracteres |
| 7. Restrições | Português do Brasil; não citar score, probabilidade, risco nem que a pessoa pode cancelar; não usar nem supor dado de saúde; não prometer desconto, brinde ou condição que não foi dada; sem culpa ou cobrança pessoal; sem nome nem placeholders |

**Para o Caminho A**, o campo 7 muda: a oferta foi dada, então a mensagem pode citá-la, mas só a oferta do plano da
pessoa (30% por 3 meses no mensal; 1 mês grátis no anual), sem prazo inventado. A API já faz isso
(`montar_prompt_caminho_a` em `src/vitaliza/mensagem.py`).

---

## 4. ROI em três números (por mês, cenário base)

| | Custo | Valor retido | Líquido | Retorno (líquido ÷ custo) |
| --- | --- | --- | --- | --- |
| **Plano (A + B)** | **R$ 2.376** | **R$ 4.802** | **R$ 2.426** | **1,02** |

Por cenário (só o uplift muda; `Vitaliza_G10_ROI.xlsx`, aba ROI):

| Cenário | Caminho A, líquido | Caminho B, líquido | Total, líquido (− R$ 66 de infraestrutura) | Retorno | Saídas evitadas | Queda do churn |
| --- | --- | --- | --- | --- | --- | --- |
| pessimista | R$ 521 | −R$ 21 | R$ 434 | 0,22 | 27 | −0,18 ponto (6,6% → 6,4%) |
| base | R$ 1.408 | R$ 1.084 | R$ 2.426 | 1,02 | 54 | −0,37 ponto (6,6% → 6,2%) |
| otimista | R$ 3.182 | R$ 2.709 | R$ 5.825 | 1,82 | 101 | −0,69 ponto (6,6% → 5,9%) |

**Quanto o churn cai:** saídas evitadas por mês ÷ 14.753 pagantes de 30/09. Supõe o plano inteiro no ar e sem o grupo
de controle; no teste, a queda é um pouco menor.

**Como a conta é feita** (dá para refazer na planilha):

- **Valor retido por saída evitada: R$ 89,16** = 3 × (R$ 33,92 líquidos pela loja − R$ 4,20 de custo de servir). O
  horizonte é de 3 meses porque o modelo olha 60 dias. É a mesma conta do corte de Tecnologia (`src/build_corte.py`).
  Para o anual que renova, é uma conta conservadora: um ano de margem valeria mais.
- **Caminho B:** saídas evitadas = Σ (contatos do canal × precisão do canal na validação × uplift do canal). As
  precisões são 92% no CS, 20,8% no WhatsApp e 10% no low-touch (validação de 31/07, nas vagas que o B tem depois da
  divisão; no corte original de 0,20, com as 1.500 vagas, a precisão é de 20,4%). Usamos a precisão medida, e não a probabilidade do
  modelo, porque o modelo superestima o risco. Custo = contatos × preço do canal, sem oferta com custo.
- **Caminho A:** recuperadas = alvo do mês × saída sem ação (98,7% no mensal; 96,2% no anual) × uplift. O custo da
  oferta conta quem volta **e** quem ficaria de qualquer jeito (conservador: supõe que todos aceitam), mais o WhatsApp.
- **GenAI em lote:** a lista do mês não chama o Gemini uma vez por pessoa. Os 4.976 contatados de 30/09 caem em **94
  combinações** de segmento, faixa, canal, motivos e plano, e cada combinação recebe uma mensagem (`src/build_lote.py`,
  `saidas/lote/resumo_lote.json`, PR #17). No plano gratuito, o custo é R$ 0. **No plano pago**, o
  `gemini-3.5-flash-lite` custa US$ 0,30 por milhão de tokens de entrada e US$ 2,50 por milhão de saída (aba Standard de
  https://aistudio.google.com/docs/pricing, consultada em 13/12/2026). Os 94 prompts somam 154.445 caracteres e as
  respostas, 14.388 (cerca de 411 e 38 tokens por chamada, com 4 caracteres por token): **R$ 0,11 por mês** com o câmbio
  de R$ 5,50 (premissa do grupo). Se fosse uma chamada por pessoa, seriam R$ 5,08 por mês. A conferência automática
  pode gerar o texto de uma combinação duas vezes; no pior caso, R$ 0,23.
- **Servidor na nuvem:** a API e o lote do mês rodam num servidor pequeno: AWS Lightsail, Linux, 2 GB de memória, 2 vCPUs
  e 60 GB de SSD, por **US$ 12 por mês** (https://aws.amazon.com/lightsail/pricing/, consultada em 18/12/2026), ou
  **R$ 66 por mês**. O tamanho é premissa do grupo: o modelo e o lote cabem com folga em 2 GB. O servidor e a GenAI
  (R$ 66,11 por mês) entram no custo total, fora do A e do B, e estão na planilha como células de entrada.
- **Nunca 100% de conversão.** O uplift é uma hipótese em três cenários:

| Uplift (premissa) | pessimista | base | otimista |
| --- | --- | --- | --- |
| B · low-touch / WhatsApp / CS | 0,5% / 3% / 10% | 1% / 6% / 20% | 2% / 10% / 35% |
| A · oferta na cobrança | 5% | 10% | 20% |

  Os cenários do B são os do corte de Tecnologia, para os números baterem com o `docs/modelo.md`. **Dado nosso que
  apoia o cenário base:** na campanha sorteada de agosto, o cupom tirou de 5,2 a 7,3 pontos da saída do mensal em
  Rua · constante, Vídeo · constante e Chegando. Isso é de 36% a 45% de quem sairia no controle, bem acima dos 6% que
  supomos no WhatsApp. Usamos o número menor porque a campanha deu desconto, e o B não dá.

**Sensibilidade: e se a oferta não funcionar no anual?** 71% do valor do Caminho A vem do anual, e em agosto o mês grátis
não mudou o desligamento do anual. Não é o mesmo teste (lá, a oferta foi para quem ainda tinha a renovação ligada; aqui,
vai para quem já desligou), mas é a única evidência que temos. Com uplift zero no anual (aba ROI, linhas 42 a 47):

| Cenário | A, líquido | Plano (A + B), líquido | Plano com efeito no anual |
| --- | --- | --- | --- |
| pessimista | −R$ 145 | **−R$ 233** | R$ 434 |
| base | R$ 75 | **R$ 1.093** | R$ 2.426 |
| otimista | R$ 517 | **R$ 3.160** | R$ 5.825 |

Ou seja, **o plano só se paga no pessimista se a oferta também funcionar no anual.** Sem o anual, o A precisa de um uplift
de 8,3% no mensal para se pagar sozinho, perto dos 10% do cenário base.

**O ROI não desconta o grupo de controle.** Os números acima são do plano com todos contatados. Durante o teste, 30% do A
e 10% do B não recebem nada, e o líquido base cai de R$ 2.426 para cerca de R$ 1.895 por mês (A R$ 986; B R$ 976; menos a infraestrutura).

**Ponto de equilíbrio (o uplift mínimo que paga a operação):**

- **Caminho B:** um uplift médio de **2,0%**: 12,6 saídas evitadas por mês pagam os R$ 1.126 de contatos, entre as 633
  pessoas contatadas que iam sair. Só no WhatsApp, 2,2%.
- **Caminho A:** um uplift de **2,1%**.
- **Se o uplift for zero:** a perda é de R$ 366 por mês no A e R$ 1.126 no B, ou seja, R$ 1,5 mil por mês (mais os R$ 66
  de infraestrutura). É o pior
  caso do plano.
- **Sensibilidade: custo fixo do B.** O guia do professor cita R$ 18 mil por mês de infraestrutura mais 1 engenheiro
  (cerca de R$ 240 mil por ano), ou seja, R$ 38 mil por mês para o Caminho B. No nosso case esse custo não existe: o
  modelo e a API já estão prontos, e a infraestrutura é o servidor de R$ 66 por mês acima (célula "Custo fixo do
  Caminho B" zerada na planilha). Se existisse, o B daria
  −R$ 36.916 por mês no cenário base (−R$ 35.291 no otimista) e precisaria de um uplift médio de cerca de 69% para
  empatar, mais de dez vezes o cenário base. É mais um motivo para começar pelo A, que é barato, e decidir sobre o B
  pelo teste com grupo de controle.
- **Payback:** o plano não tem investimento inicial (o modelo, a API e o lote já foram feitos pelo grupo); o servidor e
  a GenAI entram todo mês no custo. Por isso o payback é o primeiro mês em que o líquido fica positivo: **1º mês** nos
  três cenários (pessimista R$ 434, base R$ 2.426, otimista R$ 5.825). Sem efeito no anual, o base e o otimista também
  se pagam no 1º mês, e **o pessimista não se paga** (−R$ 233 por mês). O custo é 6% do teto do CRM: o orçamento não é
  o que limita, e sim a capacidade do WhatsApp e a precisão.

---

## 4.1 KPIs de acompanhamento

Valores esperados no cenário base (`numeros_negocios.json`, chave `kpis`; aba ROI da planilha). O grupo de controle é
sorteado: 30% no Caminho A e 10% no Caminho B. O ROI não desconta o controle (seção 4).

| KPI | Definição | Fórmula | Fonte do dado | Esperado (base) | Frequência |
| --- | --- | --- | --- | --- | --- |
| Retenção em 60 dias, por caminho e segmento | Parte dos tratados que continua assinante 60 dias depois do contato | 1 − saídas em 60 dias ÷ tratados | `eventos_assinatura` (assinatura ativa), lista do mês com caminho e segmento | A: 3,1% sem ação → 12,8% com a oferta. B (contatados): 86,5% → 87,0%. Linha de base da saída em 60 dias por segmento: Rua · constante 7,5%, Vídeo · constante 8,8%, Chegando 11,3%, Rua · quase parou 15,9% | mensal |
| Uplift contra o controle | Quanto o contato reduz a saída, comparado com quem não recebeu nada | (saída do controle − saída do tratado) ÷ saída do controle | Grupos tratado e controle do mês, mesmo segmento e plano | A: 10%. B: 6% no WhatsApp, 1% no low-touch, 20% no CS. Equilíbrio: 2,1% (A) e 2,0% (B) | mensal; primeira leitura do A na semana 10 (mensal e anual separados, só como indicação), do B no mês 6 |
| Custo por saída evitada | Quanto custa cada assinante que fica por causa da ação | custo do mês ÷ saídas evitadas | Planilha do ROI (custo) e uplift medido (evitadas) | cerca de R$ 44 no total (A R$ 40,72; B R$ 45,44; com a infraestrutura), contra R$ 89,16 de valor retido e R$ 118 de CAC | mensal |
| Payback | Em quantos meses o valor retido cobre o custo | primeiro mês com líquido acumulado positivo (não há investimento inicial; servidor e GenAI entram no custo do mês) | Planilha do ROI | 1º mês nos três cenários; sem efeito no anual, o pessimista não se paga | trimestral |
| Queda do churn | Quanto o plano tira do churn mensal da base | saídas evitadas ÷ pagantes × 100 | Planilha do ROI e `eventos_assinatura` | −0,37 ponto por mês (6,6% → 6,2%); −0,18 no pessimista e −0,69 no otimista | mensal |
| Líquido por mês | O que sobra depois de pagar contatos, ofertas, servidor e GenAI | valor retido − custo | Planilha do ROI, com o uplift medido no lugar da premissa | R$ 2.426 (A R$ 1.408; B R$ 1.084; infraestrutura −R$ 66); R$ 1.093 sem efeito no anual; cerca de R$ 1.895 durante o teste | mensal |

## 5. LGPD

- **Dado de saúde fora do modelo (art. 5º, II, e art. 11).** `post_lesao` (lesão deduzida de posts, sem a pessoa
  declarar) e `obj_saude` (objetivo de saúde do cadastro) saíram do modelo em 12/12. O modelo ficou com 10 variáveis.
  O briefing proíbe a mensagem de usar ou supor dado de saúde.
- **A GenAI recebe só o necessário (princípio da necessidade, art. 6º, III).** O prompt leva o segmento, a faixa, os
  motivos de ação, o plano e o canal. Não leva nome, e-mail, idade, sexo nem o score. O Gemini está no plano gratuito,
  em que o Google pode usar o conteúdo enviado para melhorar os produtos dele. Esse é mais um motivo para não mandar
  nada que identifique a pessoa (`decisoes.md`, 13/12).
- **Idade e sexo ficam fora por necessidade e não discriminação (art. 6º, III e IX), e não porque a lei proíbe.**
  Idade e sexo não são dados sensíveis no art. 5º, II. Ficam fora porque não separam quem sai (AUC 0,50) e porque
  tratar pessoas de forma diferente por idade ou sexo, sem necessidade, seria discriminação. Servem só para descrever
  a persona (`decisoes.md`, 07/11, com a redação substituída em 12/12).
- **Direito de revisão de decisão automatizada (art. 20).** A escada decide sozinha quem recebe desconto, WhatsApp ou
  nada. Quem pedir pode ter a decisão revista por uma pessoa do CS, e a Vitaliza explica os critérios: o plano, o aviso
  de renovação desligada e os motivos de ação. O score nunca é citado na mensagem.

---

## 6. Plano B, teste e recalibração

**O teste A/B com grupo de controle é o que transforma a premissa em número.** Em cada caminho, uma parte sorteada da
lista não recebe nada, e o uplift é a diferença de saída (ou de renovação religada) entre os dois grupos.

| | Caminho A | Caminho B (WhatsApp) |
| --- | --- | --- |
| Controle sorteado | 30% (90 pessoas por mês) | 10% (cerca de 120 pessoas por mês) |
| Saída sem ação | 96,9% | 20,8% |
| Pessoas por grupo para ver o uplift base (95%, poder 80%) | 119 | 16.178 |
| Quando dá para ler | **semana 10** (6 semanas, cerca de 124 no controle) | em 6 meses, só um uplift de 28% ou mais aparece |

**Por que 30% no A (decisão de 15/12, na revisão do PR #15).** O A entra no ar na semana 4 e é lido na semana 10: são 6
semanas. Com 20% de controle (60 por mês), entrariam cerca de 83 pessoas, e o teste pede 119. Com 30%, entram cerca de
124, e a data da decisão fica de pé. O custo é deixar de contatar mais 30 pessoas por mês durante o teste (cerca de
R$ 140 por mês de líquido no cenário base). **A folga é pequena, de 5 pessoas:** se entrarem menos cobranças que o
previsto, a leitura passa para a semana 13.

**Mensal e anual são lidos separados, mas só como indicação.** Os 119 por grupo valem para o A inteiro. Na semana 10, o
controle tem cerca de 34 mensais e 89 anuais, e por plano só aparece um uplift de 21% ou mais no mensal e de 13% ou mais
no anual. Um resultado fraco no anual pede mais tempo de teste ou outra oferta; não prova que ela não funciona.

**Leitura:** o uplift do A é mensurável dentro das 10 semanas, e o do B não é. Para o B, o teste de 6 meses só confirma
efeitos grandes, da ordem dos que a campanha de agosto mostrou (36% a 45% com cupom). É por isso que o B entra com o
custo mais baixo possível (R$ 1.126 por mês) e sem desconto.

**Plano B por risco:**

- **O uplift do A fica abaixo de 2,1% na semana 10:** trocar a oferta (por exemplo, a pausa de 60 dias no lugar do
  desconto) e medir de novo. A troca começa pelo anual, onde a evidência é mais fraca. Com 119 por
  grupo, o teste enxerga um uplift de 10%, não de 2,1%: entre os dois, a leitura é inconclusiva, e o teste continua até a
  semana 13. Se nada funcionar, ficar só com o e-mail (R$ 0,01).
- **O uplift do B fica abaixo de 2,0% no mês 6:** subir o WhatsApp para 0,30, o melhor pior caso (maximin) no corte de
  Tecnologia, e manter o low-touch.
- **O modelo superestima o risco** (1,41 vez no total; 1,70 em Rua · constante; `corte.json`, `erros_por_segmento`):
  recalibrar na semana 10 com os dados de agosto e setembro, que já têm o rótulo. O sinal de alerta é a relação
  prevista ÷ real por segmento, todo mês, acima de 1,3. Enquanto isso, o ROI já usa a precisão medida, e não a
  probabilidade.
- **A GenAI falha** (sem chave, limite do plano gratuito, tempo esgotado ou resposta bloqueada): a API já devolve o
  texto de reserva pelo motivo principal (`mensagem_origem = "padrão (sem GenAI)"`). O custo é R$ 0, e a operação não
  para. O sinal de alerta é a parcela de mensagens com essa origem.
- **Sleeping dogs:** "Sem treino" fica fora por regra. Nos outros segmentos, o sinal de alerta é o desligamento da
  renovação maior no grupo contatado do que no controle. Se isso acontecer, o canal para naquele segmento.

**Marcos das 10 semanas:**

- **Semana 4:** o Caminho A entra no ar. O aviso de renovação desligada que chega da loja dispara o WhatsApp e o
  com 30% de controle, sorteado dentro do mensal e dentro do anual.
- **Semana 6:** o Caminho B entra no ar. A lista mensal sai pelo score, com o CS a partir de 0,70 em teste e 10% de
  controle.
- **Semana 10:** primeira leitura do A, com pelo menos 119 por grupo: manter ou trocar a oferta. Mensal e anual saem
  separados, só como indicação. Se o controle não chegar a 119, a leitura passa para a semana 13. O modelo é recalibrado
  com agosto e setembro.

---

## 7. Alinhamento com Tecnologia

Negócios e Tecnologia usam os mesmos segmentos (o K-Means de 30/09), o mesmo corte (0,20 e 0,10), o mesmo briefing de 7
campos, a mesma regra "Sem treino não recebe mensagem" e a mesma minimização de dados. A API (`src/api.py` e
`src/vitaliza/mensagem.py`) segue o plano: o canal vem da faixa (alto → WhatsApp, e CS a partir de 0,70; médio → e-mail
se o motivo for a carência, senão notificação; baixo → nenhum), com o tom e o comprimento do canal. Com
`renovacao_desligada = "sim"`, ela não usa o modelo e escreve a mensagem da oferta do plano pelo WhatsApp (o Caminho A),
também sem contatar "Sem treino". A capacidade do WhatsApp (300 para o A e 1.200 para o B) é regra da lista do mês, que o
lote monta (`src/build_lote.py`). A mensagem real do Cliente A está em `saidas/negocios/mensagem_cliente_a.json`
(seção 2.1); o score dele é de 31,2% no corte e de 31,3% na API, que arredonda o % de treinos ao ar livre.

---

## 8. A frase de 24/11 e o corte antes e depois

O texto abaixo é o mesmo do slide 4 (lá, resumido para caber).

- **24/11.** Não registramos a frase no chat. Se tivéssemos escrito, seria: preferimos errar contatando quem não ia
  sair a deixar escapar quem vai sair, porque a mensagem custa centavos e um cliente perdido vale R$ 89. Ou seja,
  priorizamos o recall.
- **Antes (registro de 03/12).** O primeiro corte que registramos foi 0,25, o exemplo da aula de 26/11. A precisão era de 74% e o recall
  de 62%. Mas o modelo ainda incluía quem já tinha desligado a renovação, um grupo que o modelo acerta quase sempre,
  e isso inflava a precisão.
- **Depois.** Tiramos esse grupo do modelo e ele virou o Caminho A, com uma oferta na hora da cobrança. No modelo que
  sobrou, o Caminho B, usamos dois cortes: a partir de 0,20, WhatsApp (precisão de 20%, recall de 45%); a partir de
  0,10, uma ação de baixo custo (recall de 85%). A precisão caiu, mas agora mede só quem ainda dá para convencer.
- **A lição.** A precisão alta do começo era ilusão. Separar quem já tinha decidido sair mostrou onde o modelo ajuda
  de verdade.

Números de detalhe:

| Corte | VP | FP | FN | VN | Precisão | Recall | Fonte |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 03/12 · 0,25 (com quem desligou a renovação) | 273 | 94 | 168 | 3.675 | 74,4% | 61,9% | registro do grupo de 03/12 |
| 13/12 · alto ≥ 0,20 (Caminho B) | 310 | 1.211 | 373 | 9.264 | 20,4% | 45,4% | `corte_matriz_confusao_metricas.csv` |
| 13/12 · médio ≥ 0,10 (Caminho B) | 583 | 3.669 | 100 | 6.806 | 13,7% | 85,4% | `corte_matriz_confusao_metricas.csv` |

Em 03/12 a proposta era de dois níveis: a partir de 0,70, "já decidiu" (oferta na cobrança); de 0,10 a 0,70,
"convencível" (ação barata); abaixo de 0,10, sem ação. A AUC no grupo de quem tinha desligado a renovação era de 0,992.

---

## Anexo A · Diário de decisões (de `decisoes.md`, com as decisões de Negócios de 13/12 a 18/12)

| Data | Decisão | Alternativas descartadas | Evidência que decidiu | Quem |
| --- | --- | --- | --- | --- |
| 07/11 · **mudada em 12/12** | Idade e sexo fora do modelo e de qualquer gatilho | Usar como variável | AUC 0,936 sem as duas (0,935 com elas). Em 12/12, o motivo foi reescrito: não é proibição da LGPD, e sim necessidade e não discriminação (art. 6º, III e IX) | grupo; redação revista pela Isabela |
| 09/12 · **depois da devolutiva do Artefato 1** | Personas só pelo comportamento; saída, valor e campanha só depois, como leitura | Personas que já falavam de saída (semana 5) | A correção pediu segmentos que não mudem com o calendário; 3 variáveis do K-Means | Isabela |
| 09/12 · **mudada na revisão** | "Não contatar" só para "Sem treino no trimestre" (saiu "Rua · quase parou") | Manter a regra da semana 5 nos dois | Agosto: Sem treino de +18 a +21 pontos (intervalos acima de zero); Rua · quase parou de +0,6 a +2,6 (cruzam o zero) | Igor, na revisão do PR #9 |
| 12/12 · **depois da conversa com o professor (10/12)** | Quem desligou a renovação sai do modelo e vai para a regra do Caminho A | Deixar a variável no modelo (AUC 0,93, mas lendo uma decisão já tomada) | 96% a 99% desses saem; são ações e custos diferentes | Isabela; aceito pelo professor |
| 12/12 | Dados de saúde fora (`post_lesao`, `obj_saude`); a logística fica com 10 variáveis | Manter (AUC na validação cruzada de 0,855 contra 0,849) | LGPD, art. 11; a lesão é deduzida de posts | Isabela |
| 13/12 | Corte: WhatsApp a partir de 0,20, low-touch de 0,10 a 0,20, CS a partir de 0,70 como teste | Os cortes do curso (0,70, 0,55, 0,40); CS para os 300 maiores | Laplace sobre três cenários de uplift: 0,20 dá R$ 1.388 por rodada; o CS dos 300 maiores perde nos três cenários | Isabela, com Tecnologia |
| 13/12 | O WhatsApp atende o Caminho A primeiro (300 por mês); o B fica com 1.200 | Todo o WhatsApp para o B (corte original) | Uma mensagem vale R$ 5,91 no A contra R$ 1,11 no B | Isabela (este documento) |
| 13/12 | Desconto só no Caminho A; no B, só ofertas sem custo | Cupom para todos os contatados | No B, 79% ficariam de qualquer jeito; o cupom custaria R$ 34 mil por mês | Isabela (este documento) |
| 15/12 · **mudada na revisão** | Controle de 30% no Caminho A, com leitura na semana 10 | Manter 20% e ler na semana 13 | Da semana 4 à 10, 20% dão cerca de 83 pessoas, e o teste pede 119; 30% dão cerca de 124 | Roberto, na revisão do PR #15; confirmada pela Isabela |
| 15/12 · **mudada na revisão** | O ROI mostra o caso em que a oferta não funciona no anual, e o teste lê mensal e anual separados | Dizer que o plano se paga no pior cenário | 71% do valor do A vem do anual: sem ele, R$ 1.156 no base e −R$ 170 no pessimista (antes da infraestrutura; hoje, R$ 1.093 e −R$ 233) | Roberto, na revisão do PR #15 |
| 18/12 · **mudada na revisão final** | Servidor na nuvem (R$ 66 por mês) e GenAI em lote (R$ 0,11) no ROI; Caminho A só pelo WhatsApp | "API no computador, R$ 0"; uma chamada do Gemini por pessoa (R$ 5,08); WhatsApp + e-mail no A | O lote do PR #17 usa uma chamada por combinação e só o WhatsApp no A; o servidor tem preço oficial (AWS Lightsail, US$ 12) | Isabela |

---

## Anexo B · Registro de uso de IA

Cada integrante registra o próprio uso.

| Quem | Ferramenta | Para quê | O que a IA propôs (trecho) | O que o grupo fez e por quê |
| --- | --- | --- | --- | --- |
| Isabela | Claude Code (agente no repositório) | Preparação da base, segmentação, modelo, corte, API, resumo de Tecnologia e o deck, sempre com o plano aprovado antes | "Usar os números do case v2 (27.901 assinantes, R$ 39,90, LTV de R$ 287) para escalar o impacto" | **Descartado:** não existe case v2 para o grupo; a base é a de 14.753 e o valor retido é o do corte (R$ 89,16) |
| Isabela | Claude Code | Escolha das variáveis do modelo | "Idade e sexo ficam fora porque a LGPD proíbe" | **Corrigido pela Isabela:** a LGPD não proíbe. Testamos as duas (AUC sozinhas de 0,48 a 0,51) e elas ficam fora por necessidade e não discriminação (art. 6º, III e IX) |
| Isabela | Claude Code | Revisão das variáveis do modelo | "`post_lesao` e `obj_saude` são dado de saúde (art. 11)" | **Mantido:** saíram em 12/12 |
| Isabela | Claude Code | Desenho do plano de Negócios | "O WhatsApp atende o Caminho A primeiro, porque a precisão é de 97% contra 21%" | **Mantido** (a precisão do B é de 20,8% nas vagas que sobram), com o número no slide 4 |
| Isabela | Claude Code | Desenho do plano de Negócios | "Tirar 'Sem treino' também do Caminho A" | **Mantido:** a mesma regra de sleeping dogs em todo o plano |
| Isabela | Claude Code | Slide 4 (frase de 24/11) | Sem registro da frase no chat, a IA recusou criar uma como se tivesse sido postada e propôs dizer que não houve registro e qual seria a frase | **Mantido:** o slide diz que não registramos; o corte de antes vem do registro real de 03/12 |
| Isabela | Gemini (Google), dentro do produto | Escrever a mensagem de retenção na API `/prever` | O texto da mensagem, pelo briefing de 7 campos | Plano gratuito, com dados mínimos; texto de reserva quando falha. Trocamos o `gemini-3.8-flash` pelo `gemini-3.5-flash-lite`, que respondia em ~1 s em vez de 15 a 30 s (`decisoes.md`, 13/12) |
| Igor | Claude Code (agente no repositório) | Revisar os PRs #6 a #10: ler o código e conferir os números da descrição contra o `decisoes.md` e os `.json` | "A descrição do #6 fala em 9.390 cópias, 1.244.973 treinos e 47.719 sobrepostos, mas o json diz 9.391, 1.244.971 e 48.096" | **Mantido:** levei para a revisão do #6 e a Isabela corrigiu a descrição (commit a559956) |
| Igor | Claude Code | Revisão do PR #8 (segmentação) | "Chegando tem 2.664, mas 1.744 na rua + 919 em vídeo dá 2.663; deve ser alguém exatamente nos 50% ou sem o percentual" | **Mantida a conta, descartada a explicação:** a diferença existia, mas a causa era outra: 1 pessoa em vídeo com 6 meses ou mais, que a conta do doc não pegava. O texto passou a 920 em vídeo (commit 98c8592) |
| Igor | Claude Code | Revisão do PR #7 (exploração) | "Contar as entradas por trimestre de todos os assinantes: se o total também saltar em 2024T3, é crescimento; se só os ativos saltarem, é efeito da reconstrução" | **Mantido:** a Isabela fez a conferência (commit 5be9b00). O salto aparece no total (de cerca de 350 para 2.489 por trimestre), e o tempo de casa ficou como estava |
| Igor | Claude Code | Decisões que os PRs deixaram para o revisor | "Deixar os treinos sobrepostos só marcados: a média vai de 5,99 para 5,76, a mediana não muda e 71 de 22.030 usuários cairiam abaixo de 2 por mês" | **Mantido, decisão minha como revisor**, registrada no `decisoes.md`. Também confirmei k = 4, o plano fora do K-Means e o "não contatar" só para "Sem treino no trimestre" (#8 e #9) |
| Igor | Claude Code | Limite da revisão | A IA avisou que não tinha rodado os scripts (meu computador não tinha Python nem os dados) e escreveu os comentários sem dizer que rodou | **Mantido:** a minha revisão foi de leitura e conferência de números. Quem rodou e reproduziu os números foi o Roberto (comentários de 12/12) |
| Lucas | NotebookLM | Resumir os PDFs das aulas e as transcrições, para montar o checklist da entrega final | "O desfecho real (quem saiu depois de 30/09) foi liberado em 10/12 para validar o modelo" | **Descartado:** conferi com o grupo e no data room, que termina em 30/09; o arquivo não existe. A validação ficou fora do tempo: treino até 31/05 e teste na foto de 31/07 |
| Lucas | Claude (chat) | Ler a correção da semana 5 e o repositório para organizar a minha frente (F1) | "O guia de Negócios cita '14.753 assinantes' como erro que custa nota; confirmar com o professor antes de usar essa base no deck" | **Mantido o alerta; decisão do grupo:** seguir com a base de 14.753 do data room (não existe case v2 para o grupo), citando a fonte de cada número no deck |
| Lucas | Claude (chat) | Revisar o PR #13 (modelo de churn) | "Escolher pela AUC de validação e checar a diferença entre treino e validação, que indica overfit" | **Mantido, com o critério definido por mim:** vence a maior AUC-ROC na validação e quem mostrar overfit é descartado. Conferi na tabela: logística 0,834 na validação, 0,018 abaixo do treino; árvore sem limite cai de 1,000 para 0,590. Aprovei o PR |
| Lucas | Claude (chat) | Revisar o corte do PR #13 | "No corte de 0,20, precisão de 20,4% é cerca do dobro da taxa de saída geral, adequada a um canal barato" | **Mantido:** concordei com o corte de 0,20 para o WhatsApp (recall de 45,4%) e registrei a concordância na revisão do PR |
| Roberto | Claude Code (agente no repositório) | Decidir o que fazer com o anual de pouco uso na entrega da semana 5 | "Não contatar em massa e fazer um teste pequeno, sorteado e com controle" | **Corrigido por mim:** decidi não contatar, nem em teste. No sorteio de agosto, o contato aumentou o desligamento da renovação nesse grupo (cupom +5,9 pp, conteúdo +4,7 pp). Em 09/12, o grupo redefiniu a regra com os segmentos novos: só "Sem treino no trimestre" |
| Roberto | Claude Code | Comparar os três trabalhos do grupo e juntar o melhor de cada um | "Erro da nossa solução: a Solução 3 removeu 1.941 cobranças duplicadas que a nossa não pegou" | **Mantido:** a remoção entrou no código unificado e os números foram conferidos na mesma base (14.032 assinantes e 1.469 saídas) |
| Roberto | Claude Code | Organizar o repositório para a entrega da semana 5 | Manter as três soluções originais no repositório, como registro, ao lado da entrega final | **Descartado:** pedi uma entrega só, com o código que a gera. As versões antigas continuam no histórico do Git |
| Roberto | Claude Code | Conferir se o PR #5 deixaria a `main` igual à `dev` | "O resultado é idêntico à `dev`, arquivo por arquivo" | **Mantido, depois de conferir:** eu achava que os arquivos antigos continuariam na `main` e pedi a checagem. Depois do merge, as duas ficaram idênticas (77 arquivos) |

---

## Para o decisoes.md

As três decisões de Negócios de 13/12 (WhatsApp para o Caminho A primeiro, desconto só no A, premissas do ROI) e a
de 15/12 (controle de 30% no A e ROI sem efeito no anual) estão no `decisoes.md`.

## Como refazer

Na raiz do projeto, com o ambiente ativado, depois do `src/build_corte.py`:

```
.venv\Scripts\python src\entrega\dados_negocios.py
.venv\Scripts\python src\entrega\planilha_roi.py
.venv\Scripts\python src\entrega\apresentacao_negocios.py
```

O `planilha_roi.py` abre o arquivo no Excel (Windows), recalcula, salva e confere os valores gravados com o JSON. Sem esse
passo, as fórmulas ficam salvas com valor 0, e a prévia do Mac e do Drive mostra R$ 0. Em máquina sem Excel para Windows,
o script para com erro: abra o arquivo no Excel, recalcule, salve e confira com
`python src/entrega/planilha_roi.py --conferir`.
