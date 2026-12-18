# Quem vai sair nos próximos 60 dias: o modelo de churn da Vitaliza

Resumo executivo de Tecnologia · semana 10 · G10 · dezembro de 2026  
Igor Moreira · Isabela Gomes · Lucas Murta · Roberto Fernandes Fortes Neto

> Gerado por `src/entrega/resumo_tecnologia.py`, com o mesmo texto de `saidas/entrega_semana10/resumo_executivo_tecnologia.docx`. Fontes: `docs/modelo.md`, `decisoes.md` (12 e 13/12) e `saidas/graficos_modelo/`.

## 1. A pergunta e a resposta

- **A pergunta:** entre os assinantes pagantes, quem vai sair nos próximos 60 dias?
- **A resposta:** uma regressão logística com 10 informações que a Vitaliza já tem. Em um período que o modelo nunca viu, ela ordena o risco com **AUC 0,834** (0,5 seria sortear; 1, acertar sempre).
- **Quem desligou a renovação automática já decidiu sair** (96% a 99% dos que têm cobrança em 60 dias saem). Essa pessoa não precisa de modelo: vai para uma regra, o **Caminho A** (oferta na hora da cobrança). O modelo cuida de quem ainda não decidiu. Em 30/09, 2.250 pessoas no Caminho A e 12.503 com score.

## 2. Como garantimos que o modelo funciona fora do treino

- **Treinamos no passado e medimos no futuro**, como o modelo será usado: treino na foto de 31/05/2026 (11.965 assinantes, 8,5% saíram) e medição na de 31/07 (11.688, 6,1% saíram), a última com resultado conhecido antes do corte. As variáveis e os ajustes foram escolhidos só no treino; o tipo de modelo e o corte, na foto de 31/07. E 9.975 das 11.688 pessoas (85%) também estavam no treino, em outra data: o que é novo é o período, não as pessoas.
- **Comparação justa:** os 5 modelos vistos em aula, com as mesmas 10 variáveis. **Regra fixada antes de medir:** diferença de AUC menor que 0,01 é empate, e no empate fica o mais explicável. Logística 0,834, rede neural 0,833 e XGBoost 0,833: empate. Só a logística dá um peso por informação, que explica o motivo de cada cliente.
- **Sobreajuste (decorar o treino):** a distância entre a AUC do treino e a da validação é a menor na logística (logística 0,018; rede neural 0,024; árvore podada 0,037; XGBoost 0,054; Random Forest 0,073). Uma árvore sem limite tira 1,000 no treino e 0,590 na validação: decorou.
- **Menos é mais:** com todas as 42 variáveis candidatas, a logística tira 0,834 e o melhor modelo, 0,837 (XGBoost); dentro do empate. Ficamos com 10.

![Fig. 1. AUC na validação de 31/07 por modelo, com 10 e com 42 variáveis. Fonte: comparacao_modelos.csv.](../saidas/graficos_modelo/explicabilidade_desempenho.png)

*Fig. 1. AUC na validação de 31/07 por modelo, com 10 e com 42 variáveis. Fonte: comparacao_modelos.csv.*

## 3. As 10 informações que o modelo usa

Cada informação entrou com um número e uma frase de negócio; sem a frase, saía. **Motivo de ação** é algo sobre o que a Vitaliza pode agir e vira o motivo da mensagem. **Contexto** ajusta o risco, mas nunca vira motivo (não se pede a ninguém que troque de celular). O peso mostra quanto cada uma muda o risco, todas na mesma escala; nenhuma tem sinal contrário ao esperado.

| Informação | Papel | Peso | Saída no treino (com × sem) | Por que importa |
| --- | --- | --- | --- | --- |
| Plano mensal | contexto | +2,88 | 16,6% × 1,2% | Decide todo mês se continua; o anual, só na renovação |
| Anual com renovação nos próximos 60 dias | contexto | +1,12 | 11,5% × 8,4% | A renovação é o único momento em que o anual sai |
| Cobrança falhou (carência) | ação | +0,51 | 100% × 8,4% | Os 22 casos do treino saíram: avisar para atualizar o pagamento |
| Tempo de casa | contexto | −0,45 | 6,2% × 10,8% | Quem está há mais tempo já criou o hábito (acima × abaixo da mediana) |
| Dias sem treinar | ação | +0,44 | 9,0% × 8,2% | Parar de treinar é o primeiro sinal de que o app perdeu valor |
| % de treinos ao ar livre | contexto | +0,32 | 10,3% × 6,8% | Depende de GPS e clima e tem alternativas grátis |
| Usa Android | contexto | +0,31 | 10,3% × 6,7% | Toda falha de GPS é de Android |
| Postou que cumpriu a meta | ação | +0,29 | 16,4% × 7,9% | Ficou sem próximo objetivo: propor a próxima meta |
| Postou mudança de vida | ação | +0,18 | 26,4% × 8,4% | Rotina nova: treinos curtos ou pausa (91 pessoas) |
| Objetivo com data no cadastro | contexto | +0,14 | 10,3% × 8,2% | A data (prova, festa) passou: propor a próxima |

**Ficou de fora, de propósito.** *Renovação desligada:* com ela a AUC iria a 0,93, mas o modelo só leria uma decisão já tomada; é o Caminho A. *Idade e sexo:* a LGPD não os proíbe, mas não ajudam (sozinhas, AUC de 0,48 a 0,51, o mesmo que sortear) e ficam fora pelos princípios de necessidade e não discriminação. *Lesão e objetivo de saúde:* são dados de saúde, sensíveis pela LGPD, e a lesão seria deduzida de posts, sem a pessoa declarar; tirá-las custa pouco (AUC de 0,855 para 0,850 na validação cruzada do treino). As demais candidatas (uso do app, canal de aquisição, chamados, relógio) não acrescentam.

## 4. O corte: de uma probabilidade a quem recebe o quê

O modelo dá a cada pessoa uma probabilidade; a Vitaliza precisa de uma regra. **Score de 0,20 ou mais → WhatsApp** (até 1.500 por mês; atendimento humano só a partir de 0,70, como teste com grupo de controle); **de 0,10 a 0,20 → notificação ou e-mail**; abaixo de 0,10, nenhum contato. Quem não treinou no trimestre nunca é contatado: na campanha de agosto, o contato fez mais gente desligar a renovação.

| Na validação de 31/07 | Contatados | Iam sair e foram contatados | Contatados à toa | Saíram sem contato | Precisão | Recall | Acurácia |
| --- | --- | --- | --- | --- | --- | --- | --- |
| alto (≥ 0,20) | 1.521 | 310 | 1.211 | 373 | 20,4% | 45,4% | 85,8% |
| médio (≥ 0,10) | 4.252 | 583 | 3.669 | 100 | 13,7% | 85,4% | 66,2% |
| ninguém contatado | 0 | 0 | 0 | 683 | — | 0,0% | 93,9% |

- **Precisão e recall puxam para lados opostos.** Em 0,20, de cada 5 contatados 1 ia sair (20,4%) e achamos 45% de quem sai. Em 0,10, achamos 85%, mas só 13,7% dos contatados iam sair. O equilíbrio vem do custo de cada canal: notificação custa R$ 0,01 e pode ir a muitos; WhatsApp custa R$ 0,40 e tem 1.500 vagas, então vai para quem tem mais risco. Em 30/09, 1.743 pessoas passam de 0,20: é ali que as vagas acabam. Entre os limites testados, 0,20 teve o melhor resultado médio nos três cenários de efeito do contato.
- **Por que a acurácia engana:** só 6,1% saem, então dizer "ninguém sai" acerta 93,9%, mais que os nossos limites, sem achar ninguém. Por isso medimos precisão e recall. Comparada ao acaso, a precisão média do modelo (AUC-PR 0,267) é 4,4 vezes a de contatar sem critério (6,1%).
- **Em 30/09, em pessoas:** 34 no atendimento humano, 1.500 no WhatsApp, 3.142 por notificação ou e-mail, 7.344 sem contato e 483 que não devem ser contatados. Custo: **R$ 1.243 por mês**, longe do teto de R$ 40 mil. Aqui a capacidade toda do WhatsApp vai para o modelo. No plano de Negócios, 300 vagas vão para o Caminho A, e o modelo fica com 1.200 e R$ 1.126: essa divisão é decisão de Negócios.

![Fig. 2. À esquerda, precisão × recall na validação; à direita, quem recebe o quê em 30/09. Fonte: corte.json.](../saidas/graficos_modelo/corte.png)

*Fig. 2. À esquerda, precisão × recall na validação; à direita, quem recebe o quê em 30/09. Fonte: corte.json.*

## 5. Onde o modelo erra

- **Ordena pior em "Chegando"** (AUC 0,758, contra 0,834 no total; nos outros segmentos, de 0,821 a 0,902). Quem acabou de chegar tem pouco histórico: com um ou dois meses de casa, dias sem treinar e posts ainda dizem pouco.
- **Superestima o risco:** previu 8,6% de saída e saíram 6,1% (1,4 vez); em "Rua · constante", 9,6% contra 5,6% (1,7 vez). O treino olhou junho e julho, inverno, quando quem treina na rua saía mais (10,2% contra 6,3% no vídeo); em agosto e setembro a diferença caiu (6,7% contra 5,3%). A ordem continua certa, então o corte usa a precisão medida na validação, e não a probabilidade.
- **Os erros têm custo diferente:** contatar à toa (1.211 no WhatsApp) custa R$ 0,40 e algum incômodo; deixar de contatar quem sai (373 fora do WhatsApp, parte com notificação) custa a assinatura.
- **Boa parte da AUC geral vem do plano:** dentro do mensal ela é 0,667; dentro do anual, 0,952. Entre quem tem cobrança nos próximos 60 dias, 0,671.

## 6. A API: o modelo e a mensagem num só lugar

A API roda no computador e tem três endereços: **/saude** (diz se está no ar), **/prever** (com usuário e senha) e **/docs** (uma página para testar sem programar). Quem usa envia as 10 informações e o segmento e recebe a probabilidade, a faixa de risco, até dois motivos de ação e uma mensagem pronta. Exemplo real, o que já vem preenchido no /docs: uma pessoa de "Rua · constante", plano mensal, Android, 120 dias de casa, 80% dos treinos ao ar livre, 25 dias sem treinar e que postou que cumpriu a meta.

- **Probabilidade de sair em 60 dias:** 0,693 · **faixa:** alto · **canal:** WhatsApp
- **Motivos:** "postou que cumpriu a meta (pode estar sem próximo objetivo)"; "está há muitos dias sem treinar"
- **Mensagem gerada pelo Gemini (teste de 13/12):** "Bateu a meta da corrida e agora sente falta de um novo horizonte para o próximo treino ao ar livre? Que tal traçar um novo desafio leve para esta semana e voltar a registrar seus passos por aqui? Vamos juntos rumo à sua próxima conquista!"

- **O prompt é montado com o que o modelo produziu:** o segmento vira a persona, e entram a faixa de risco, os motivos de ação daquele cliente, o plano e o canal, nos 7 campos do briefing (persona, dados, objetivo, tom, canal, tamanho e restrições). As restrições proíbem citar risco ou cancelamento, usar dado de saúde e prometer desconto.
- **Só o mínimo vai para o Google:** no plano gratuito, o Google pode usar o que recebe. Por isso vão segmento, faixa, motivos, plano e canal; nunca nome, e-mail, idade, sexo nem o score.
- **Texto de reserva:** sem chave, com erro, com o limite do plano gratuito estourado ou se o Gemini demorar, vai um texto pronto pelo motivo principal ("Parabéns pela meta cumprida! Que tal escolher o próximo desafio?…"). A resposta diz de onde veio a mensagem; a API nunca para por causa da GenAI.
- **Quando não há mensagem:** risco baixo (sem contato, pelo corte) e "Sem treino no trimestre" (não contatar).
- **Caminho A:** quem desligou a renovação não passa pelo modelo e recebe, por WhatsApp, a mensagem da oferta do plano (mensal: 30% de desconto por 3 meses; anual: 1 mês grátis no fim do plano). O prompt proíbe mudar o valor ou inventar prazo; é o único caso em que a mensagem fala de desconto.

**Como rodar, em 4 passos** (Windows, na pasta do projeto; o modelo já vem treinado e a API não precisa dos dados):

1. Instalar: `python -m venv .venv` e `.venv\Scripts\python -m pip install -r requirements.txt`.
2. Criar o arquivo de senha: `copy .env.example .env` (a senha de exemplo já funciona; a chave do Gemini é opcional).
3. Ligar: `.venv\Scripts\uvicorn src.api:app --host 127.0.0.1 --port 8000` e deixar o terminal aberto.
4. Abrir http://127.0.0.1:8000/docs, clicar em Authorize (senha do .env), depois em POST /prever → Try it out → Execute.

O código fica separado por papel: modelo em src/vitaliza/model.py, mensagem em src/vitaliza/mensagem.py, API em src/api.py. O teste src/testar_api.py roda 9 casos sem chamar o Gemini, e todos passam.

## 7. Limites e próximos passos

- **Falta medir numa foto posterior, nunca usada.** O tipo de modelo e o corte foram escolhidos na mesma foto que mede o resultado (31/07), então os números podem estar otimistas. Ainda não há resultado após 30/09.
- **Nem todo risco alto tem motivo:** dos 1.743 com score de 0,20 ou mais em 30/09 (fora "Sem treino"), 1.056 (61%) não têm motivo de ação: o prompt diz "nenhum sinal específico" e a mensagem sai só pelo segmento.
- A probabilidade está alta demais (seção 5): recalibrar numa foto mais recente antes de usá-la no ROI.
- O efeito do contato é hipótese; o atendimento humano a partir de 0,70 é um teste, com grupo de controle, para medi-lo.
- Revisar uma amostra das mensagens do Gemini antes de enviar em escala.

Detalhes, números e decisões: docs/modelo.md e decisoes.md (12 e 13/12), no repositório vitaliza-grupo-11.
