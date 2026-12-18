# Projeto Vitaliza · G10

## O case
A Vitaliza é um app de assinatura para quem treina. Enunciado e dicionário de dados estão em docs/.

## O escopo desta etapa
- A ordem é: preparar a base de 30/09/2026 → descrever os assinantes → formar os segmentos com o K-Means →
  caracterizar cada segmento pelas pessoas (como treinam, plano, canal, relógio, o que declararam).
- Os segmentos são formados sem a informação de saída e sem valor. Saída, valor e campanha entram só depois,
  como leitura dos segmentos. Modelo de churn e plano de ação são da semana 10.
- Números e decisões entram na `main` só depois da revisão de outro integrante no PR.

## Os dados
- Os arquivos originais estão em dados/brutos/. Nunca altere, mova ou apague esses arquivos.
- Data de corte: 30/09/2026. Nenhuma análise usa informação posterior ao corte.
- assinaturas.csv é um retrato de 01/10/2026, não um histórico. Para a situação de um
  assinante numa data, use eventos_assinatura.csv.
- As lojas gravam horários em UTC (terminados em "Z"); o site grava em horário de Brasília.
- atividades.parquet é lido com pandas e pyarrow.

## Como trabalhar
- Antes de uma tarefa com mais de um passo, apresente o plano e espere a aprovação.
- Código em notebooks/ ou src/; resultados em saidas/; tabelas intermediárias em dados/processados/.
- Mostre os números intermediários: linhas antes e depois de cada filtro e de cada junção.
- Toda decisão de limpeza (corrigir, remover ou marcar) vai para decisoes.md, com motivo,
  critério e quantidade de linhas afetadas.
- Quando o significado de uma coluna não estiver claro, consulte o dicionário e diga o que
  não encontrou, em vez de supor.

## O que não fazer
- Não coloque chaves de API, senhas ou tokens em nenhum arquivo do projeto, exceto no .env.
- Nunca mostre o conteúdo do .env na tela.
- Não processe o data room inteiro de uma vez: use só os arquivos que a pergunta da vez pede.

## Comandos
- Ambiente (Windows, PowerShell, na pasta do projeto): `.venv\Scripts\Activate.ps1`
  (se o Windows bloquear o script, rode antes: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`)
- JupyterLab (Windows): `.venv\Scripts\jupyter lab`
- Recriar o ambiente: `python -m venv .venv` e depois `.venv\Scripts\python -m pip install -r requirements.txt`
- macOS: `source .venv/bin/activate` · JupyterLab: `.venv/bin/jupyter lab` · recriar: `uv venv --python 3.12 .venv` e `uv pip install --python .venv/bin/python -r requirements.txt` (sem `pywinpty`, que é só do Windows)
- Entrega final, na raiz do projeto (macOS: `.venv/bin/python`; Windows: `.venv\Scripts\python`, com barras `\`):
  - base, exploração, segmentação e caracterização, nessa ordem: `src/build_base_30set.py`, `src/build_eda.py`,
    `src/build_segmentacao.py`, `src/build_caracterizacao.py` · pasta para o Drive: `src/montar_entrega_final.py`
  - conferência com o enunciado: `src/conferencia_enunciado.py` · completude de uma base: `src/completude.py <base>`
  - relatório e apresentação: `src/entrega/dados.py` (junta e confere os números), depois `src/entrega/relatorio.py`
    e `src/entrega/apresentacao.py` (o PDF sai do Word e do PowerPoint)
  - o grupo é o G10 em todo documento de entrega; o repositório é `vitaliza-grupo-10` (a pasta local pode manter o nome antigo, `vitaliza-grupo-11`)
  - no Windows, os scripts que executam notebooks precisam do kernel do `.venv`: registre uma vez com
    `.venv\Scripts\python -m ipykernel install --prefix .venv --name vitaliza` e rode com `$env:VITALIZA_KERNEL = "vitaliza"`
- Python 3.12; pandas 3.1.0, pyarrow 26.0.0, matplotlib 3.11.2, jupyterlab 4.6.4 (lista completa em requirements.txt)
