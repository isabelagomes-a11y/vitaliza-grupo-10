# Vitaliza · G10

Projeto do MBA Inteli (módulo 2) sobre o case Vitaliza, um app de assinatura para quem treina. Esta é a
**entrega final** (semana 10). Ela conta uma história só, do negócio à aplicação do modelo:

| Etapa | Pergunta | Onde está |
|---|---|---|
| 1. Negócio e dados | Por que o churn importa e o que os dados permitem responder? | `docs/` (enunciado e dicionário), `saidas/completude_*`, `src/conferencia_enunciado.py` |
| 2. Preparação dos dados | Que limpezas mudaram os números? | `decisoes.md`, `src/vitaliza/`, `src/build_base_30set.py`, `src/recontagem_treinos.py` |
| 3. Análise exploratória | Como os assinantes treinam e pagam? | `notebooks/eda.ipynb`, `src/build_eda.py` |
| 4. Segmentação | Quais são os jeitos de treinar? (K-Means, sem a saída) | `notebooks/segmentacao.ipynb`, `docs/caracterizacao.md` |
| 5. Modelo de churn | Quem sai nos próximos 60 dias, e por quê? | `docs/modelo.md`, `notebooks/modelo.ipynb` |
| 6. Fechamento | Que corte usar, onde o modelo erra e quanto o plano devolve? | `docs/modelo.md` (seções 10 a 14), `docs/negocios.md`, `saidas/negocios/Vitaliza_G10_ROI.xlsx` |
| 7. Aplicação com IA | Score, canal e mensagem da GenAI para a base de 30/09, em lote, e a API | `src/build_lote.py`, `saidas/lote/`, `src/api.py` |

**Para ler primeiro:** `saidas/entrega_semana10/Vitaliza_G10_Tecnologia.pptx` (4 slides, com notas e texto de
apoio em `docs/resumo_executivo_tecnologia.md`) e `saidas/negocios/Vitaliza_G10_Board_Deck.pptx` (6 slides).
A entrega da semana 5, como foi avaliada, fica em `saidas/entrega_semana5/`.

As regras de trabalho do grupo (e do agente) estão em [AGENTS.md](AGENTS.md).

## Pastas

- `docs/`: enunciado do case, dicionário de dados e premissas.
- `dados/brutos/`: arquivos originais do data room, somente leitura. Não vão para o GitHub.
- `dados/processados/`: tabelas intermediárias geradas pelas análises. Não vão para o GitHub.
- `notebooks/`: notebooks Jupyter de análise.
- `src/`: código Python reutilizável.
- `saidas/`: resultados (tabelas, gráficos, relatórios).

## Arquivos

- `AGENTS.md`: regras do projeto, lidas pelo agente no início de cada conversa.
- `CLAUDE.md`: aponta o Claude Code para o AGENTS.md.
- `decisoes.md`: registro de todas as decisões de limpeza de dados.
- `.gitignore`: mantém dados, ambiente Python e `.env` fora do GitHub.

## Como rodar do zero

Testado num clone limpo em 10/12/2026 (Windows, Python 3.12): ambiente novo, só o `requirements.txt`, e os
sete passos abaixo em cerca de 6 minutos. Todos os números (JSON e CSV em `saidas/`) saíram idênticos aos do
repositório; nos notebooks mudam só os ids das células e os horários de execução.

1. Clonar o repositório e criar o ambiente (Python 3.12):
   `python -m venv .venv` e `.venv\Scripts\python -m pip install -r requirements.txt`
   (macOS: `.venv/bin/python`; sem `pywinpty`, que é só do Windows).
2. Colocar os arquivos do data room em `dados/brutos/` (não vão para o Git) ou indicar a pasta na variável
   `VITALIZA_DADOS`.
3. Na raiz do projeto, nesta ordem:
   - base, exploração, segmentação e caracterização: `src/build_base_30set.py` → `src/build_eda.py` →
     `src/build_segmentacao.py` → `src/build_caracterizacao.py`;
   - modelo, corte e lote: `src/build_modelo.py` → `src/build_corte.py` → `src/build_lote.py` (sem a chave do
     Gemini, o lote usa as mensagens já aprovadas e guardadas em `saidas/lote/`);
   - documentos: `src/entrega/dados.py` → `src/entrega/relatorio.py` e `src/entrega/apresentacao.py` (semana 5);
     `src/entrega/dados_negocios.py` → `src/entrega/planilha_roi.py` → `src/entrega/apresentacao_negocios.py`
     e `src/entrega/apresentacao_tecnologia.py` (semana 10).
   Os scripts de números param se algum total não bater com a soma das partes.
4. Os PDFs saem pelo Word e pelo PowerPoint (Salvar como PDF).

## Como rodar a API (modelo de churn)

A API recebe os dados de um assinante e responde a chance de ele sair nos próximos 60 dias, a faixa de risco e
os principais motivos. Quem desligou a renovação automática recebe "Caminho A: oferta na hora da cobrança", sem
score, com a mensagem da oferta do plano (mensal: 30% de desconto por 3 meses; anual: 1 mês grátis no fim do plano).

1. **Instalar** (uma vez): `python -m venv .venv` e `.venv\Scripts\python -m pip install -r requirements.txt`.
2. **O modelo já vem pronto** em `saidas/modelo/logistica_enxuta.joblib`: a API não precisa dos dados. Só para
   refazer o modelo (precisa dos dados em `dados/brutos/`): `.venv\Scripts\python src\build_modelo.py`.
3. **Criar o `.env`:** copie o `.env.example` com o nome `.env` (`copy .env.example .env`). Para testar, o
   usuário e a senha de exemplo já funcionam; para apresentar, troque `API_SENHA`. O `.env` não vai para o GitHub.
4. **Ligar a API:** `.venv\Scripts\uvicorn src.api:app --host 127.0.0.1 --port 8000`. Espere aparecer
   "Uvicorn running on http://127.0.0.1:8000" e deixe esse terminal aberto (Ctrl+C desliga a API).
   A API lê o `.env` só ao ligar: se mudar o `.env`, desligue e ligue de novo.
5. **Abrir** http://127.0.0.1:8000/docs no navegador (se der "conexão recusada", a API ainda não ligou: recarregue).
6. **Informar a senha:** clique em **Authorize** (cadeado, canto superior direito), digite o usuário e a senha
   do `.env`, clique em **Authorize** e depois em **Close**. O navegador não pede a senha sozinho.
7. **Testar:** em `POST /prever`, clique em **Try it out** (o exemplo já vem preenchido) e em **Execute**.
   A resposta **200** traz a probabilidade, a faixa de risco e os motivos. **401** quer dizer usuário ou senha
   errados (ou passo 6 pulado). O campo `segmento` é obrigatório (o exemplo já vem com ele): sem ele, a resposta é
   **422**, porque a API não saberia que "Sem treino no trimestre" não pode ser contatado. Para ver o Caminho A, troque `"renovacao_desligada"` para `"sim"` e execute de novo.

**Mensagem por GenAI (Gemini, Google):** o `/prever` também devolve uma mensagem de retenção e o canal
sugerido. Sem chave, a mensagem vem do modelo de texto pronto (`"mensagem_origem": "padrão (sem GenAI)"`); para
usar o Gemini, coloque `GEMINI_API_KEY` no `.env` (`"mensagem_origem": "genai (Gemini)"`). Para criar a chave:
Google AI Studio → Get API key (plano gratuito). **LGPD:** no plano gratuito o Google pode usar o que for enviado
para melhorar os produtos dele; por isso só vão segmento, faixa de risco, motivo, plano e canal, nada que
identifique a pessoa. Quem é do segmento "Sem treino no trimestre" não recebe mensagem (não contatar). Modelo em
`MODELO_GENAI` (`src/vitaliza/mensagem.py`).

As faixas de risco (baixo < 0,10 ≤ médio < 0,20 ≤ alto; `FAIXAS` em `src/api.py`) vêm do corte de 13/12,
em `docs/modelo.md`, seção 10 ("O ponto de corte"): alto vai para o WhatsApp (CS só a partir de 0,70), médio
recebe e-mail se o motivo for a carência e notificação no app nos outros casos, e baixo não é contatado. O canal
muda o tom e o tamanho da mensagem. O limite de 1.500 WhatsApp e 300 CS por mês vale para a lista do mês, não para
cada chamada da API. Para testar sem ligar o servidor:
`.venv\Scripts\python src\testar_api.py`. Detalhes do modelo em `docs/modelo.md`.

## Arquivos de cada etapa

| Onde | O quê |
|---|---|
| `saidas/entrega_final/` | **entrega final** (G10: Igor Moreira, Isabela Gomes, Lucas Murta, Roberto Fernandes Fortes Neto): relatório de segmentação (Word) e apresentação de 6 slides (PowerPoint); os PDFs saem pelo Word e pelo PowerPoint |
| `src/entrega/` | gera os dois documentos: `dados.py` junta e confere os números (`numeros_entrega.json`) → `relatorio.py`, `apresentacao.py` |
| `src/entrega/dados_negocios.py` → `planilha_roi.py` → `apresentacao_negocios.py` | plano de Negócios da semana 10: playbook, ROI com fórmulas e board deck (`saidas/negocios/`, `docs/negocios.md`) |
| `src/build_base_30set.py` | base descritiva de 30/09/2026 (`saidas/base_30set/`, `docs/preparacao.md`) |
| `src/build_eda.py` → `notebooks/eda.ipynb` | exploração da base, sem saída nem valor (`saidas/graficos_eda/`, `docs/exploracao.md`) |
| `src/build_segmentacao.py` → `notebooks/segmentacao.ipynb` | K-Means com k = 4 e o grupo sem treino (`saidas/graficos_segmentacao/`, `docs/segmentacao.md`) |
| `src/build_caracterizacao.py` → `notebooks/caracterizacao.ipynb` | personas, saída, valor e campanha por segmento (`saidas/graficos_caracterizacao/`, `docs/caracterizacao.md`) |
| `src/build_modelo.py` → `notebooks/modelo.ipynb` · `src/api.py` | modelo de churn (logística com 10 variáveis) e a API (`saidas/graficos_modelo/`, `saidas/modelo/`, `docs/modelo.md`) |
| `src/build_corte.py` | corte do score (CS, WhatsApp, low-touch), score de 30/09 e erros por segmento, matriz de confusão e três clientes reais (`saidas/graficos_modelo/corte*`, `docs/modelo.md` seções 9.2 a 12) |
| `src/build_lote.py` | aplicação em lote: a lista do mês de 30/09 (Caminho A e B, com a capacidade do plano de Negócios) e uma mensagem do Gemini por combinação, não por pessoa, com cache e texto de reserva sem a chave (`saidas/lote/`, `docs/modelo.md` seção 15). Rodar: `.venv\Scripts\python src\build_lote.py` |
| `src/entrega/apresentacao_tecnologia.py` | apresentação executiva de Tecnologia da semana 10, 4 slides (do negócio aos segmentos; o modelo de churn; fechamento; aplicação em lote com IA), com notas do apresentador (`saidas/entrega_semana10/Vitaliza_G10_Tecnologia.pptx`; texto de apoio em `docs/resumo_executivo_tecnologia.md`; o PDF sai pelo PowerPoint). Lê `saidas/lote/resumo_lote.json` |
| `src/recontagem_treinos.py` | treinos com todas as origens (app, Garmin, Apple Watch) (`saidas/recontagem_treinos/`) |
| `src/vitaliza/` | código: leitura, limpeza, status de cada assinatura, variáveis, segmentação e caracterização |
| `src/montar_entrega_final.py` | monta a pasta para o Google Drive só com o que vai ser entregue |
| `src/conferencia_enunciado.py` | confere a reconstrução das assinaturas contra o enunciado (`saidas/conferencia_enunciado.csv`, 17 de 17) |
| `src/completude.py` · `.claude/skills/avaliar-completude/` | completude e criticidade de cada base (`saidas/completude_*`) |
| `saidas/entrega_semana5/` · `notebooks/segmentacao_kmeans.ipynb` · `notebooks/leitura_saida_semana5.ipynb` | entrega da semana 5 como foi avaliada, para comparação |
| tag `pipeline-s3` | scripts originais de limpeza e os notebooks de EDA e segmentação anteriores à unificação |
| `ROADMAP.md` · `ACOMPANHAMENTO.md` | caminho até 15/11 e 20/12; decisões e status |

Ordem, na raiz do projeto (Windows: `.venv\Scripts\python src\...`): `build_base_30set.py` → `build_eda.py` →
`build_segmentacao.py` → `build_caracterizacao.py` → `entrega/dados.py` → `entrega/relatorio.py` e `entrega/apresentacao.py`.
