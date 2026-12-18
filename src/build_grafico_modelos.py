r"""Gráfico explicabilidade × desempenho dos 5 modelos (frente F1), a partir de
saidas/graficos_modelo/comparacao_modelos.csv. Saídas: explicabilidade_desempenho.svg e .png na mesma pasta.

Rodar a partir da raiz: .venv\Scripts\python src\build_grafico_modelos.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import pandas as pd

PASTA = Path(__file__).resolve().parents[1] / "saidas" / "graficos_modelo"
c = pd.read_csv(PASTA / "comparacao_modelos.csv", encoding="utf-8-sig").dropna(subset=["explicabilidade"])
# posição no eixo: da mais caixa-preta à mais explicável (Random Forest e XGBoost têm a mesma nota, 2)
POS = {"Rede neural": 1, "XGBoost": 2, "Random Forest": 3, "Árvore de decisão": 4, "Regressão logística": 5}
c["x"] = c.modelo.map(POS)

TEXTO, TEXTO2, GRADE = "#191919", "#666666", "#e5e5e5"
COR = {"enxuta (10)": "#257de0", "completa (42)": "#f47230"}  # paleta categórica de referência, slots 1 e 2
NOME = {"Regressão logística": "Regressão\nlogística", "Árvore de decisão": "Árvore\npodada",
        "Random Forest": "Random\nForest", "XGBoost": "XGBoost", "Rede neural": "Rede\nneural"}

fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
# faixa de empate: até 0,01 abaixo da melhor AUC na enxuta (regra fixada antes de medir)
melhor = c[c.conjunto == "enxuta (10)"].auc_validacao.max()
ax.axhspan(melhor - 0.01, melhor, color="#f2f2f2", zorder=0)
ax.text(3.5, melhor - 0.005, "faixa de empate: até 0,01 abaixo\nda melhor AUC na enxuta", ha="center", va="center", fontsize=8, color=TEXTO2)
desloc = {"enxuta (10)": 0.08, "completa (42)": -0.08}
for conj, g in c.groupby("conjunto"):
    x = g.x + desloc[conj]
    ax.scatter(x, g.auc_validacao, s=70, color=COR[conj], edgecolor="white", linewidth=2, zorder=3,
               label=conj.replace("enxuta (10)", "Enxuta: 10 variáveis").replace("completa (42)", "Completa: 42 variáveis"))
esc = c[(c.conjunto == "enxuta (10)") & (c.modelo == "Regressão logística")].iloc[0]
ax.annotate(f"escolhido\nAUC {esc.auc_validacao:.3f}".replace(".", ","), (esc.x + 0.08, esc.auc_validacao),
            xytext=(esc.x - 0.75, esc.auc_validacao - 0.012), fontsize=9, color=TEXTO,
            arrowprops=dict(arrowstyle="-", color=TEXTO2, lw=1))
ax.set_xticks(list(POS.values()), [NOME[m] for m in POS], fontsize=9, color=TEXTO)
ax.set_xlim(0.5, 5.5)
ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.01))
ax.set_xlabel("mais caixa-preta  ←  explicabilidade  →  mais explicável", fontsize=9, color=TEXTO2)
ax.set_ylabel("AUC na validação (foto de 31/07)", fontsize=9, color=TEXTO2)
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.2f}".replace(".", ","))
ax.tick_params(axis="y", labelsize=9, colors=TEXTO2, length=0)
ax.tick_params(axis="x", length=0)
ax.grid(axis="y", color=GRADE, lw=0.8)
ax.set_axisbelow(True)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color(GRADE)
ax.legend(frameon=False, fontsize=9, loc="lower left", labelcolor=TEXTO)
ax.set_title("A logística com 10 variáveis empata com os modelos mais complexos", loc="left", fontsize=11,
             color=TEXTO, pad=12)
fig.text(0.01, 0.01, "Treino na foto de 31/05/2026, sem quem desligou a renovação. A árvore sem limite (AUC 0,59), só exemplo de\n"
         "sobreajuste, fica fora. Fonte: saidas/graficos_modelo/comparacao_modelos.csv", fontsize=7.5, color=TEXTO2)
fig.tight_layout(rect=(0, 0.05, 1, 1))
for ext in ("svg", "png"):
    fig.savefig(PASTA / f"explicabilidade_desempenho.{ext}", facecolor="white")
print("gravado:", PASTA / "explicabilidade_desempenho.svg|png")
