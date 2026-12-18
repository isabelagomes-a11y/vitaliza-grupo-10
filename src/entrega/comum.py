"""Caminhos, identificação do grupo e formatação comuns ao relatório e à apresentação da entrega final."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SAIDAS = RAIZ / "saidas"
ENTREGA = SAIDAS / "entrega_final"
NUMEROS = ENTREGA / "numeros_entrega.json"
GRAFICOS = {"eda": SAIDAS / "graficos_eda", "seg": SAIDAS / "graficos_segmentacao", "car": SAIDAS / "graficos_caracterizacao"}

# identificação única do grupo (pedido do Prof. Fabio): G10 no AdaLove e no repositório (vitaliza-grupo-10).
GRUPO = "G10"
INTEGRANTES = ["Igor Moreira", "Isabela Gomes", "Lucas Murta", "Roberto Fernandes Fortes Neto"]
REPO = "github.com/isabelagomes-a11y/vitaliza-grupo-10"
DATA = "dezembro de 2026"


def carregar():
    return json.loads(NUMEROS.read_text(encoding="utf-8"))


def png(chave, nome):
    """Caminho do PNG de um gráfico gerado pelos notebooks (eda, seg ou car)."""
    return GRAFICOS[chave] / f"{nome}.png"


def br(v, casas=1):
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def inteiro(v):
    return f"{int(round(v)):,}".replace(",", ".")


def sinal(v, casas=1):
    """Efeito com sinal explícito: +6,2 ou −6,6 (sinal de menos tipográfico)."""
    return ("+" if v > 0 else "−" if v < 0 else "") + br(abs(v), casas)


def n_decisoes():
    return sum(1 for l in (RAIZ / "decisoes.md").read_text(encoding="utf-8").splitlines() if l.startswith("| 2026-"))
