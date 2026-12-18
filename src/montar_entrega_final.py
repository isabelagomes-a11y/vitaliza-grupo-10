"""Monta a pasta da entrega final (semana 10) para o Google Drive, só com o que vai ser entregue.

Uso (na raiz do projeto, depois de gerar os decks e salvar os PDFs pelo Word e pelo PowerPoint):
    python src/montar_entrega_final.py [pasta_de_destino]
Padrão: ~/Downloads/Vitaliza_G10_Entrega_Final. Não copia dados do case, .venv nem .env, nem a lista por pessoa
do lote (saidas/lote/lote_30set.csv), que é refeita por src/build_lote.py a partir dos dados.
"""
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DEST = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Downloads" / "Vitaliza_G10_Entrega_Final"
S = RAIZ / "saidas"

OBRIGATORIOS = {
    "1_Negocios": [S / "negocios" / "Vitaliza_G10_Board_Deck.pdf", S / "negocios" / "Vitaliza_G10_Board_Deck.pptx",
                   S / "negocios" / "Vitaliza_G10_ROI.xlsx", RAIZ / "docs" / "negocios.md"],
    "2_Tecnologia": [S / "entrega_semana10" / "Vitaliza_G10_Tecnologia.pdf",
                     S / "entrega_semana10" / "Vitaliza_G10_Tecnologia.pptx",
                     RAIZ / "docs" / "resumo_executivo_tecnologia.md", RAIZ / "docs" / "modelo.md"],
    "3_Segmentacao_semana5_revisada": [S / "entrega_final" / "Vitaliza_G10_Relatorio_Segmentacao.pdf",
                                       S / "entrega_final" / "Vitaliza_G10_Apresentacao.pdf"],
}
faltam = [str(p.relative_to(RAIZ)) for ps in OBRIGATORIOS.values() for p in ps if not p.exists()]
if faltam:
    sys.exit("Faltam arquivos (gere os decks e salve os PDFs pelo Word e pelo PowerPoint):\n  " + "\n  ".join(faltam))

if DEST.exists():
    shutil.rmtree(DEST)
for pasta, arquivos in OBRIGATORIOS.items():
    (DEST / pasta).mkdir(parents=True)
    for a in arquivos:
        shutil.copy2(a, DEST / pasta / a.name)
shutil.copy2(RAIZ / "decisoes.md", DEST / "decisoes.md")

# código: a mesma estrutura do repositório, para rodar a partir de "codigo/"
C = DEST / "codigo"
ignorar = shutil.ignore_patterns("__pycache__", "*.pyc", ".ipynb_checkpoints")
for pasta in ("src", "notebooks"):
    shutil.copytree(RAIZ / pasta, C / pasta, ignore=ignorar)
for doc in ("preparacao.md", "exploracao.md", "segmentacao.md", "caracterizacao.md", "modelo.md", "negocios.md"):
    (C / "docs").mkdir(parents=True, exist_ok=True)
    shutil.copy2(RAIZ / "docs" / doc, C / "docs" / doc)
for pasta in ("graficos_eda", "graficos_segmentacao", "graficos_caracterizacao", "graficos_modelo", "modelo"):
    shutil.copytree(S / pasta, C / "saidas" / pasta)
(C / "saidas" / "lote").mkdir(parents=True)
for a in ("resumo_lote.json", "mensagens_por_combinacao.csv", "cache_mensagens.json"):
    shutil.copy2(S / "lote" / a, C / "saidas" / "lote" / a)
for a in ("README.md", "requirements.txt", ".env.example", "decisoes.md", "AGENTS.md"):
    shutil.copy2(RAIZ / a, C / a)

(DEST / "LEIA-ME.md").write_text("""# Vitaliza · G10 · Entrega final (semana 10)

Igor Moreira · Isabela Gomes · Lucas Murta · Roberto Fernandes Fortes Neto

A entrega conta uma história só: negócio e dados → preparação dos dados → análise exploratória → segmentação
(K-Means) → modelo de churn → fechamento (corte, erros e ROI) → aplicação do modelo com GenAI em lote.

| Artefato | Arquivo |
|---|---|
| Negócios: board deck (6 slides) | `1_Negocios/Vitaliza_G10_Board_Deck.pdf` (editável em `.pptx`) |
| Negócios: ROI com fórmulas abertas | `1_Negocios/Vitaliza_G10_ROI.xlsx` |
| Negócios: playbook, briefing, ROI, LGPD, plano B e registro de uso de IA (Anexo B) | `1_Negocios/negocios.md` |
| Tecnologia: apresentação executiva (4 slides, com notas do apresentador) | `2_Tecnologia/Vitaliza_G10_Tecnologia.pdf` (editável em `.pptx`) |
| Tecnologia: texto de apoio da apresentação | `2_Tecnologia/resumo_executivo_tecnologia.md` |
| Tecnologia: modelo de churn, corte, erros, API e aplicação em lote | `2_Tecnologia/modelo.md` |
| Segmentação (semana 5, revisada): relatório e apresentação | `3_Segmentacao_semana5_revisada/` |
| Decisões de dados e de modelo, com motivo, critério e linhas afetadas | `decisoes.md` |
| Código, notebooks executados, gráficos, modelo treinado e mensagens do lote | `codigo/` |

Repositório: github.com/isabelagomes-a11y/vitaliza-grupo-11 (branch main). O nome do repositório é antigo; o grupo é o G10.

**Para rodar:** os dados do case não estão nesta pasta. Dentro de `codigo/`, siga o `README.md`: o modelo já vem
treinado (`saidas/modelo/`), então a API roda sem os dados ("Como rodar a API"). Para refazer tudo, coloque o data
room em `dados/brutos/` (ou indique a pasta na variável `VITALIZA_DADOS`) e siga "Como rodar do zero". Sem a chave
do Gemini, o lote usa as mensagens já aprovadas em `saidas/lote/`.
""", encoding="utf-8")

for p in sorted(DEST.rglob("*")):
    if p.is_file() and "codigo" not in p.relative_to(DEST).parts[:1]:
        print(p.relative_to(DEST))
n = sum(1 for p in C.rglob("*") if p.is_file())
print(f"codigo/: {n} arquivos")
assert not any(DEST.rglob(".env")), ".env não pode ir para a pasta"
assert not (C / "dados").exists(), "dados do case não podem ir para a pasta"
