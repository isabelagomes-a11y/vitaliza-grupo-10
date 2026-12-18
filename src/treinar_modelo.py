r"""Treina o modelo final de churn (frente F1) e salva com joblib para a API, sem rodar o notebook inteiro.

Modelo: regressão logística com as 10 variáveis de `ENXUTA` (`src/vitaliza/model.py`), treinada na foto de
31/05/2026, sem quem desligou a renovação (Caminho A); C por validação cruzada de 5 dobras só no treino.
O mesmo modelo é treinado e salvo na seção 6 de notebooks/modelo.ipynb (src/build_modelo.py).

Precisa de dados/processados/modelo_foto_20260531.parquet e ..._20260731.parquet (src/build_tabela_modelo.py).
Rodar a partir da raiz: .venv\Scripts\python src\treinar_modelo.py
Saída: saidas/modelo/logistica_enxuta.joblib e saidas/modelo/logistica_enxuta.json (resumo legível).
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vitaliza.config import RAIZ
from vitaliza.model import FOTO_TREINO, FOTO_VALIDACAO, caminho_a, salvar_final, treinar_final

PROC = RAIZ / "dados" / "processados"


def ler(foto):
    dia = foto - pd.Timedelta(days=1)
    f = pd.read_parquet(PROC / f"modelo_foto_{dia:%Y%m%d}.parquet").set_index("user_id")
    antes = len(f)
    f = f[~caminho_a(f)]
    print(f"foto {dia:%d/%m/%Y}: {antes:,} pagantes → {len(f):,} sem quem desligou a renovação; {f.y.sum():,} saídas")
    return f


resumo = salvar_final(treinar_final(ler(FOTO_TREINO), ler(FOTO_VALIDACAO)), RAIZ / "saidas" / "modelo")
print(json.dumps(resumo, ensure_ascii=False, indent=1))
