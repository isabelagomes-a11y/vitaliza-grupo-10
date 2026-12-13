r"""Monta as tabelas do modelo de churn (frente F1) nas três fotos: 31/05 (treino), 31/07 (validação) e
30/09 (score). Treinos de todas as origens (base limpa); variáveis só até a data de cada foto.

Rodar a partir da raiz do repositório: .venv/bin/python src/build_tabela_modelo.py
(Windows: .venv\Scripts\python src\build_tabela_modelo.py).
Saídas: dados/processados/modelo_foto_<data>.parquet (uma por foto).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vitaliza.base import load_assinaturas, load_eventos, spells
from vitaliza.config import RAIZ
from vitaliza.features import load_all
from vitaliza.model import FOTO_SCORE, FOTO_TREINO, FOTO_VALIDACAO, caminho_a, tabela

PROC = RAIZ / "dados" / "processados"
PROC.mkdir(parents=True, exist_ok=True)

e = load_eventos(); a = load_assinaturas(); sp = spells(e, a)
X = load_all()

for nome, ref in [("treino", FOTO_TREINO), ("validacao", FOTO_VALIDACAO), ("score", FOTO_SCORE)]:
    f = tabela(ref, sp, e, a, X)
    dia = ref - pd.Timedelta(days=1)
    ca = caminho_a(f)
    msg = f"{nome:10s} foto {dia:%d/%m/%Y}: {len(f):,} pagantes ativos"
    if nome != "score":  # em 30/09 o desfecho ainda não existe
        msg += (f"; saídas em 60 dias {f.y.sum():,} ({f.y.mean():.1%})"
                f" | renovação desligada {ca.sum():,} (saem {f.y[ca].mean():.1%})"
                f" | ficam no modelo {(~ca).sum():,} com {f.y[~ca].sum():,} saídas ({f.y[~ca].mean():.1%})")
    else:
        f = f.drop(columns="y")
        msg += f" | renovação desligada {ca.sum():,} | recebem score {(~ca).sum():,}"
    print(msg)
    f.reset_index().to_parquet(PROC / f"modelo_foto_{dia:%Y%m%d}.parquet", index=False)
