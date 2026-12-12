# Modelo de churn · Vitaliza

Documento da frente F1 do plano da entrega final (`docs/plano_entrega_final.md`). Responde qual a chance de
cada assinante ativo em 30/09/2026 sair nos 60 dias seguintes, a partir de que corte a Vitaliza age e o que o
modelo acerta e erra em cada segmento.

> **Status:** esqueleto. Dono: Lucas. Revisor: Roberto. As células "—" são preenchidas a cada etapa, e cada
> número aponta para a célula do notebook ou para o arquivo em `saidas/` de onde saiu.

- **Notebook:** `notebooks/modelo.ipynb`, gerado e executado por `src/build_modelo.py`.
- **Código:** `src/vitaliza/model.py` (montar a tabela, treinar, salvar, carregar e pontuar).
- **Modelo salvo:** `saidas/modelo/` (arquivo carregável para o app da frente F2).
- **Resultado:** `dados/processados/score_30set.parquet` (`user_id`, `segmento`, `score`, `acima_do_corte`).
- **Gráficos e números:** `saidas/graficos_modelo/` (curva ROC, curva de precisão × recall, matriz de confusão,
  importância das variáveis e `modelo.json`).
- **Decisões:** `decisoes.md`, entradas da frente F1.

## 1. A pergunta e o alvo

| Item | Definição |
| --- | --- |
| Pergunta | Qual a probabilidade de o assinante sair nos 60 dias seguintes à data da foto? |
| População | Pagantes ativos no fim da data da foto, sem as contas internas (`base.ativos_em`) |
| Rótulo `saiu` | 1 se o período pago terminou até 60 dias depois da foto; 0 caso contrário |
| Origem do rótulo | `eventos_assinatura.csv` (nunca o retrato de `assinaturas.csv`) |
| Janela das variáveis | Até a data da foto. Treinos: os 3 meses completos anteriores |
| Unidade | Uma linha por `user_id` |

## 2. Bases e divisão

| Papel | Foto | Assinantes | Saídas | Taxa de saída | Observação |
| --- | --- | --- | --- | --- | --- |
| Treino | — | — | — | — | — |
| Validação | — | — | — | — | — |
| Teste (desfecho real liberado em 10/12) | 30/09/2026 | 14.753 | — | — | Nunca usada para treinar nem para escolher o modelo ou o corte |

- Divisão fora do tempo (treina no passado, testa no futuro), porque é assim que o modelo será usado.
- `random_state` = —.

## 3. Variáveis

| Variável | Grupo | Origem | Janela | Tratamento de nulos | Transformação |
| --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — |

**Ficam fora, de propósito:**

| Variável | Motivo | Evidência |
| --- | --- | --- |
| Idade e sexo | LGPD (art. 6º, IX): não podem ser gatilho de ação | Não separam a saída (AUC 0,50); retirar não muda o modelo (`decisoes.md`, 07/11) |
| Heatmaps | Não melhoram a captura | −0,4 p.p. (`decisoes.md`, 07/11) |
| — | — | — |

## 4. Conferência de vazamento

- [ ] Toda variável é calculada só com dados até a data da foto.
- [ ] Nenhuma variável usa `assinaturas.csv` (retrato de 01/10) como histórico.
- [ ] A contagem de treinos é a nova, com app, Garmin e Apple Watch (frente A).
- [ ] Variáveis de texto (onboarding, feed, tickets) usam só registros anteriores à foto.
- [ ] A base de teste não entra em nenhuma escolha (variáveis, hiperparâmetros, corte).
- [ ] O que acontece com as métricas sem `renovacao_desligada`: — (variável legítima, mas quase determina a
      saída do anual; registrar o efeito dela).

## 5. Antes e depois da contagem nova de treinos

Mesmo modelo, mesma divisão. Só muda a contagem de treinos e as idades vazias.

| Versão | AUC | AUC-PR | Captura no top 10% | Observação |
| --- | --- | --- | --- | --- |
| Semana 5 (só app, idades limitadas) | 0,936 | — | — | Registrado em `ACOMPANHAMENTO.md` |
| Contagem nova (app + relógio, idades vazias) | — | — | — | — |

## 6. Comparação dos modelos

Métricas na validação. O teste só é aberto para o modelo escolhido (seção 8).

| Modelo | Família | Hiperparâmetros | AUC | AUC-PR | Precisão | Recall | F1 | Captura no top 10% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Regressão logística | Explicável | — | — | — | — | — | — | — |
| Árvore de decisão | Explicável | profundidade máx. —, mín. por folha — | — | — | — | — | — | — |
| Random Forest | Conjunto (bagging) | nº de árvores — | — | — | — | — | — | — |
| XGBoost | Conjunto (boosting) | — | — | — | — | — | — | — |

Precisão, recall e F1 calculados no corte de —.

## 7. Métricas por plano

A AUC geral mistura grupos com risco muito diferente por construção: o anual com renovação fora da janela de
60 dias quase não tem como sair nela (5 saídas em 60 dias, `docs/caracterizacao.md`, seção 3). Por isso o
modelo é avaliado também dentro de cada grupo de contrato.

### 7.1 Validação

| Grupo de contrato | Assinantes | Saídas | Taxa de saída | AUC | AUC-PR | Captura no top 10% |
| --- | --- | --- | --- | --- | --- | --- |
| Mensal | — | — | — | — | — | — |
| Anual · renovação na janela | — | — | — | — | — | — |
| Anual · renovação fora da janela | — | — | — | — | — | — |
| **Total** | — | — | — | — | — | — |

### 7.2 Teste (desfecho real)

| Grupo de contrato | Assinantes | Saídas | Taxa de saída | AUC | AUC-PR | Captura no top 10% |
| --- | --- | --- | --- | --- | --- | --- |
| Mensal | — | — | — | — | — | — |
| Anual · renovação na janela | — | — | — | — | — | — |
| Anual · renovação fora da janela | — | — | — | — | — | — |
| **Total** | 14.753 | — | — | — | — | — |

## 8. A escolha do modelo: performance × explicabilidade

- **Modelo escolhido:** —
- **Por quê, em até três argumentos:**
  1. —
  2. —
  3. —
- **O que se perde em relação ao melhor candidato:** — pontos de AUC-PR e — pontos de captura.
- **Como é explicado:** — (pesos da logística, regras da árvore ou SHAP, se for um conjunto).

**Em linguagem de negócio:** —

## 9. Interpretação

### 9.1 Variáveis que mais pesam

| Posição | Variável | Direção (aumenta ou reduz o risco) | Peso ou importância | Leitura de negócio |
| --- | --- | --- | --- | --- |
| 1 | — | — | — | — |
| 2 | — | — | — | — |
| 3 | — | — | — | — |
| 4 | — | — | — | — |
| 5 | — | — | — | — |

### 9.2 Análise de erros

No corte escolhido, na base de teste.

| Segmento | Assinantes | Saídas | Falsos negativos (saiu e o modelo não viu) | Falsos positivos (acionado e ficou) | Leitura |
| --- | --- | --- | --- | --- | --- |
| Rua · constante | 4.495 | — | — | — | — |
| Vídeo · constante | 4.655 | — | — | — | — |
| Chegando | 2.664 | — | — | — | — |
| Rua · quase parou | 2.202 | — | — | — | — |
| Sem treino no trimestre | 737 | — | — | — | — |
| **Base** | 14.753 | — | — | — | — |

Perguntas para esta seção:
- Por que "Vídeo · constante" perde mais de um terço na renovação, apesar de treinar com regularidade
  (`docs/caracterizacao.md`, seção 3)? O modelo vê esse grupo?
- Quem o modelo deixa passar: perfil dos falsos negativos contra a base.

## 10. O ponto de corte

### 10.1 O preço de cada erro

| Erro | O que custa | Valor | Origem |
| --- | --- | --- | --- |
| Falso negativo: perder quem sai | Receita do cliente perdido | R$ — | — (case ou premissa do grupo) |
| Falso positivo: acionar quem ficaria | Custo da intervenção (cupom, disparo, CS, IA) | R$ — | — |

**Frase do grupo:** "Para o segmento —, acreditamos que — pesa mais porque —. Queremos verificar —."

### 10.2 Simulação dos cortes

| Corte (score) | Assinantes acionados | Precisão | Recall | Saídas capturadas | Falsos positivos | Custo estimado | Receita protegida estimada |
| --- | --- | --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — | — | — |
| — | — | — | — | — | — | — | — |
| — | — | — | — | — | — | — | — |

### 10.3 Corte escolhido

- **Corte:** — (proposta de dois níveis de 03/12 como ponto de partida: —).
- **Critério:** —
- **Quem fica de fora e por quê:** —
- **Exclusão obrigatória:** "Sem treino no trimestre" não é acionado perto da renovação, mesmo acima do corte.
  Na campanha de agosto, o contato aumentou em 18 a 21 pontos quem desligou a renovação
  (`docs/caracterizacao.md`, seção 5).

## 11. Score e segmento na base de 30/09

| Segmento | Assinantes | Score mediano | Acima do corte | % acima do corte | Acionados (após a exclusão) |
| --- | --- | --- | --- | --- | --- |
| Rua · constante | 4.495 | — | — | — | — |
| Vídeo · constante | 4.655 | — | — | — | — |
| Chegando | 2.664 | — | — | — | — |
| Rua · quase parou | 2.202 | — | — | — | — |
| Sem treino no trimestre | 737 | — | — | — | 0 |
| **Base** | 14.753 | — | — | — | — |

## 12. Três clientes reais

Para o Slide 4 do Board Deck e para o teste do app (F2).

| `user_id` | Segmento | Score | Dentro ou fora do corte | Variáveis que mais pesaram | O que a Vitaliza faz |
| --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — |
| — | — | — | — | — | — |
| — | — | — | — | — | — |

## 13. O que a F1 entrega às outras frentes

| Para | O quê | Onde |
| --- | --- | --- |
| F2 · app | Modelo salvo, função de score e as variáveis que mais pesam por cliente | `src/vitaliza/model.py`, `saidas/modelo/` |
| F3 · ROI | Acionados por segmento, precisão e recall no corte | Seções 10 e 11 |
| Board Deck · Slide 4 | Corte, critério, alcance e três clientes reais | Seções 10 e 12 |
| Board Deck · Slides 2 e 5 | Precisão, recall e a célula do notebook de origem | Seções 6 a 8 |

## 14. Limites

- —

## Como refazer

```powershell
.venv\Scripts\python src\build_modelo.py
```

Precisa de `dados/processados/base_30set.parquet` (`src/build_base_30set.py`) e de
`dados/processados/segmentos_30set.parquet` (`src/build_segmentacao.py`).
