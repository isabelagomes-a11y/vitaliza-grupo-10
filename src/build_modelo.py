r"""Gera e executa notebooks/modelo.ipynb: o modelo de churn da frente F1, do começo ao modelo salvo.

Refaz, só com dados e código do repositório: as fotos (treino 31/05, validação 31/07, score 30/09) e o Caminho A;
a retirada das variáveis repetidas; a escolha da versão enxuta só com o treino; idade, sexo e as variáveis de
saúde; a comparação dos 5 modelos com 10 e com 42 variáveis; e o modelo final salvo para a API.

Rodar a partir da raiz do repositório (~8 min): .venv\Scripts\python src\build_modelo.py
(macOS: .venv/bin/python src/build_modelo.py). No Windows, com o kernel do .venv: $env:VITALIZA_KERNEL = "vitaliza".
Saídas: notebooks/modelo.ipynb executado; dados/processados/modelo_foto_<data>.parquet;
saidas/graficos_modelo/comparacao_modelos.csv e modelo.json; saidas/modelo/logistica_enxuta.joblib e .json.
"""
import os

import nbformat as nbf
from nbclient import NotebookClient

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Vitaliza · Modelo de churn (frente F1)

**Pergunta:** qual a chance de um assinante pagante sair nos 60 dias seguintes à foto?

**Desenho** (`decisoes.md`, 12/12): treino na foto de 31/05/2026, validação "no futuro" na de 31/07/2026 e
score na de 30/09/2026. Quem já desligou a renovação automática fica fora do modelo (Caminho A, regra própria).
Variáveis e hiperparâmetros são escolhidos só no treino (validação cruzada de 5 dobras, semente 42). O tipo de modelo
(seção 5) e o corte (`docs/modelo.md`, seção 10) foram escolhidos olhando a validação de 31/07: a medida pode estar um
pouco otimista, e falta uma foto posterior, nunca usada, para confirmar. 85% das pessoas da validação já estavam no
treino, em outra data: o teste é em um período novo, não em pessoas novas.
Código em `src/vitaliza/model.py`; texto e leitura em `docs/modelo.md`.

Seções: 1 · fotos e Caminho A · 2 · variáveis repetidas · 3 · versão enxuta · 4 · idade, sexo e saúde
· 5 · comparação dos modelos · 6 · modelo final · 7 · foto de 30/09.
""")

code("""
import json, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path.cwd().parent / "src"))
import numpy as np, pandas as pd
from sklearn.base import clone
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, LogisticRegressionCV
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from vitaliza.base import load_eventos, load_assinaturas, spells
from vitaliza.features import load_all
from vitaliza.config import RAIZ, SAIDAS
from vitaliza.model import (FOTO_TREINO, FOTO_VALIDACAO, FOTO_SCORE, SEMENTE, FORA, ENXUTA, DEFESA,
                            TAMANHO_ENXUTA, tabela, caminho_a, candidatas, tirar_repetidas, candidatos,
                            treinar_final, salvar_final)
G = SAIDAS / "graficos_modelo"; G.mkdir(parents=True, exist_ok=True)
PROC = RAIZ / "dados" / "processados"
N = {}  # números citados no docs/modelo.md
cv = StratifiedKFold(5, shuffle=True, random_state=SEMENTE)
pd.set_option("display.width", 160)
""")

md("""
## 1 · Fotos e Caminho A

Uma linha por pagante ativo no fim da foto, com as variáveis até a foto e o rótulo `y` (saiu em até 60 dias).
Treinos de todas as origens. Quem desligou a renovação antes da foto sai da base do modelo.
""")
code("""
e = load_eventos(); a = load_assinaturas(); sp = spells(e, a); X = load_all()
fotos, linhas = {}, []
for nome, ref in [("treino", FOTO_TREINO), ("validacao", FOTO_VALIDACAO), ("score", FOTO_SCORE)]:
    f = tabela(ref, sp, e, a, X)
    dia = ref - pd.Timedelta(days=1)
    if nome == "score":
        f = f.drop(columns="y")
    f.reset_index().to_parquet(PROC / f"modelo_foto_{dia:%Y%m%d}.parquet", index=False)
    ca = caminho_a(f)
    linhas.append(dict(foto=f"{dia:%d/%m/%Y}", papel=nome, pagantes=len(f), caminho_a=int(ca.sum()),
                       saem_caminho_a=f.y[ca].mean() if "y" in f else np.nan, no_modelo=int((~ca).sum()),
                       saidas_no_modelo=f.y[~ca].sum() if "y" in f else np.nan,
                       taxa_no_modelo=f.y[~ca].mean() if "y" in f else np.nan))
    fotos[nome] = f[~ca]
tr, va, sc = fotos["treino"], fotos["validacao"], fotos["score"]
yt, yv = tr.y, va.y
fotos_tab = pd.DataFrame(linhas).set_index("foto")
N["fotos"] = fotos_tab.reset_index().to_dict("records")
fotos_tab.round(3)
""")

md("## 2 · Variáveis repetidas\n\nCandidatas: todas as colunas fora de `FORA`. Das que têm Spearman ≥ 0,7, fica a que mais separa a saída no treino.")
code("""
print("fora, de propósito:", len(FORA), "colunas (motivo em FORA, src/vitaliza/model.py)")
cand = candidatas(tr)
COMPLETA, repetidas = tirar_repetidas(tr[cand], yt)
N["candidatas"], N["completa"] = len(cand), len(COMPLETA)
print(f"candidatas {len(cand)} → {len(COMPLETA)} sem as repetidas")
repetidas
""")

md("""
## 3 · Versão enxuta (só com o treino)

Três medidas na validação cruzada do treino, com a logística da completa (C escolhido por validação cruzada):
peso no lasso (L1), importância por permutação (quanto a AUC cai ao embaralhar a variável) e perda de AUC ao
tirar a variável. Regra: na ordem da permutação, entra a variável que tem **defesa de negócio** (`DEFESA`) e
**peso com o sinal esperado**, até completar 10.
""")
code("""
def logit(C=1.0):
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                         LogisticRegression(C=C, max_iter=5000))

def cv_auc(cols, C=1.0):
    return float(np.mean([roc_auc_score(yt.iloc[j], logit(C).fit(tr.iloc[i][cols], yt.iloc[i])
                                        .predict_proba(tr.iloc[j][cols])[:, 1]) for i, j in cv.split(tr, yt)]))

completa = candidatos()["Regressão logística"]["modelo"].fit(tr[COMPLETA], yt)
C = float(completa[-1].C_[0])
peso = pd.Series(completa[-1].coef_[0][:len(COMPLETA)], index=COMPLETA)
Xs = make_pipeline(SimpleImputer(strategy="median"), StandardScaler()).fit_transform(tr[COMPLETA])
lasso = LogisticRegressionCV(Cs=np.logspace(-3, 0, 20), cv=cv, penalty="l1", solver="liblinear",
                             scoring="roc_auc", max_iter=5000).fit(Xs, yt)
rng = np.random.RandomState(SEMENTE); perm = {c: [] for c in COMPLETA}
for i, j in cv.split(tr, yt):
    m = logit(C).fit(tr.iloc[i][COMPLETA], yt.iloc[i]); Xj, yj = tr.iloc[j][COMPLETA], yt.iloc[j]
    base = roc_auc_score(yj, m.predict_proba(Xj)[:, 1])
    for c in COMPLETA:
        d = []
        for _ in range(5):
            Xp = Xj.copy(); Xp[c] = rng.permutation(Xp[c].values)
            d.append(base - roc_auc_score(yj, m.predict_proba(Xp)[:, 1]))
        perm[c].append(np.mean(d))
auc_completa_cv = cv_auc(COMPLETA, C)
sel = pd.DataFrame({"peso": peso, "lasso": pd.Series(lasso.coef_[0], index=COMPLETA),
                    "permutacao": pd.Series({c: np.mean(v) for c, v in perm.items()}),
                    "perda_sem": pd.Series({c: auc_completa_cv - cv_auc([k for k in COMPLETA if k != c], C) for c in COMPLETA})})
sel = sel.sort_values("permutacao", ascending=False)
sel["defesa"] = sel.index.isin(list(DEFESA))
sel["sinal_ok"] = [DEFESA[c][0] == np.sign(sel.peso[c]) if c in DEFESA else False for c in sel.index]
N["C"], N["lasso_nao_zero"] = C, int((lasso.coef_[0] != 0).sum())
print(f"C = {C}; lasso (C = {lasso.C_[0]:.3f}) deixa {N['lasso_nao_zero']} de {len(COMPLETA)} variáveis com peso ≠ 0")
sel.head(15).round(4)
""")
code("""
escolha = []
for c in sel.index:
    if len(escolha) == TAMANHO_ENXUTA:
        break
    if sel.permutacao[c] > 0 and sel.defesa[c] and sel.sinal_ok[c]:
        escolha.append(c)
    elif sel.permutacao[c] > 0:
        print(f"pula {c}: " + ("sem frase de negócio" if not sel.defesa[c] else "peso com sinal contrário ao esperado"))
print("enxuta:", escolha)
assert set(escolha) == set(ENXUTA), set(escolha) ^ set(ENXUTA)  # é a lista que a API usa
""")

md("## 4 · Idade, sexo e as variáveis de saúde\n\nIdade e sexo: quanto separam sozinhos e quanto a completa ganha com eles. Saúde (`post_lesao`, `obj_saude`): quanto a enxuta perderia sem elas.")
code("""
uni = lambda c, d: roc_auc_score(d.y, d[c].fillna(d[c].median()))
idade_sexo = pd.DataFrame({c: {"auc_sozinha_treino": uni(c, tr), "auc_sozinha_validacao": uni(c, va),
                               "ganho_cv_ao_incluir": cv_auc(COMPLETA + [c], C) - auc_completa_cv} for c in ["idade", "mulher"]}).T
idade_sexo.loc["as duas", "ganho_cv_ao_incluir"] = cv_auc(COMPLETA + ["idade", "mulher"], C) - auc_completa_cv
saude = {"enxuta_10": cv_auc(ENXUTA, C), "enxuta_10_mais_saude": cv_auc(ENXUTA + ["post_lesao", "obj_saude"], C)}
N["idade_sexo"], N["saude_cv"] = idade_sexo.round(4).to_dict("index"), {k: round(v, 4) for k, v in saude.items()}
print("AUC na validação cruzada do treino, sem / com as duas de saúde:", {k: round(v, 4) for k, v in saude.items()})
idade_sexo.round(4)
""")

md("""
## 5 · Comparação dos modelos

Os 5 modelos de `candidatos()` (mais a árvore sem limite, só como exemplo de sobreajuste), com as mesmas
variáveis para todos, nos conjuntos de 10 e de 42. Regra fixada antes de medir: diferença de AUC na validação
menor que 0,01 é empate, e no empate fica o mais explicável. "Cobrança em 60 dias" = AUC só entre quem tem
cobrança na janela.
""")
code("""
jan = va.cobranca_na_janela.eq(1).values
print(f"validação com cobrança em 60 dias: {jan.sum():,} com {yv[jan].sum():,} saídas")
rows = []
for conj, cols in [(f"enxuta ({len(ENXUTA)})", ENXUTA), (f"completa ({len(COMPLETA)})", COMPLETA)]:
    for nome, c in candidatos().items():
        m = c["modelo"]
        auc_cv = cross_val_score(clone(m), tr[cols], yt, cv=cv, scoring="roc_auc").mean()
        m.fit(tr[cols], yt)
        pt, pv = m.predict_proba(tr[cols])[:, 1], m.predict_proba(va[cols])[:, 1]
        rows.append(dict(conjunto=conj, modelo=nome, familia=c["familia"], explicabilidade=c["explicabilidade"],
                         auc_treino=roc_auc_score(yt, pt), auc_cv=auc_cv, auc_validacao=roc_auc_score(yv, pv),
                         auc_pr_validacao=average_precision_score(yv, pv), auc_cobranca_60d=roc_auc_score(yv[jan], pv[jan])))
        rows[-1]["treino_menos_validacao"] = rows[-1]["auc_treino"] - rows[-1]["auc_validacao"]
comp = pd.DataFrame(rows).round(4)
arq = G / "comparacao_modelos.csv"
if arq.exists():  # confere com a versão gravada antes (scripts de análise de 12/12)
    antes = pd.read_csv(arq, encoding="utf-8-sig")
    num = ["auc_treino", "auc_cv", "auc_validacao", "auc_pr_validacao", "auc_cobranca_60d", "treino_menos_validacao"]
    print("maior diferença contra o arquivo anterior:", float((comp[num].values - antes[num].values).__abs__().max()))
comp.to_csv(arq, index=False, encoding="utf-8-sig")
comp.drop(columns=["familia"])
""")
code("""
enx = comp[comp.conjunto.str.startswith("enxuta")].dropna(subset=["explicabilidade"])
melhor = enx.auc_validacao.max()
empate = enx[enx.auc_validacao > melhor - 0.01].sort_values(["explicabilidade", "auc_validacao"], ascending=False)
escolhido = empate.iloc[0]
lg = comp[comp.modelo == "Regressão logística"].set_index("conjunto").auc_validacao
N["escolhido"] = escolhido.modelo
N["empate"] = empate[["modelo", "auc_validacao", "explicabilidade"]].to_dict("records")
N["logistica_enxuta_x_completa"] = {k: float(v) for k, v in lg.items()}
print("empatados (< 0,01 da melhor):", list(empate.modelo))
print("escolhido (mais explicável no empate):", escolhido.modelo)
print("logística, enxuta × completa na validação:", lg.round(4).to_dict(), "diferença", round(lg.iloc[0] - lg.iloc[1], 4))
""")

md("## 6 · Modelo final\n\nLogística com as 10 variáveis, treinada no treino; salva para a API (`src/api.py`). Pesos padronizados e saída no treino de quem tem / não tem cada sinal.")
code("""
art = treinar_final(tr, va)
resumo = salvar_final(art, SAIDAS / "modelo")
taxa = {}
for c in ENXUTA:
    x = tr[c]; g = (x > x.median()) if x.nunique() > 2 else x.astype(bool)
    taxa[c] = dict(peso=resumo["pesos_padronizados"][c], papel="motivo de ação" if c in resumo["motivo_de_acao"] else "contexto",
                   saida_com=yt[g].mean(), saida_sem=yt[~g].mean(), n_com=int(g.sum()), defesa=DEFESA[c][1])
N["final"] = {k: v for k, v in resumo.items() if k.startswith("auc") or k == "C"}
N["variaveis"] = taxa
print({k: v for k, v in resumo.items() if k.startswith("auc")})
pd.DataFrame(taxa).T.sort_values("peso", key=abs, ascending=False).round(3)
""")

md("## 7 · Foto de 30/09: quem recebe score\n\nO score por segmento e o corte estão em `docs/modelo.md` (seções 10 e 11). Aqui só a contagem, incluindo quem está em carência.")
code("""
s0 = pd.read_parquet(PROC / "modelo_foto_20260930.parquet").set_index("user_id")
N["score_30set"] = dict(pagantes=len(s0), caminho_a=int(caminho_a(s0).sum()), recebem_score=len(sc),
                        carencia_todos=int(s0.carencia_60d.gt(0).sum()), carencia_recebem_score=int(sc.carencia_60d.gt(0).sum()))
json.dump(N, open(G / "modelo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
N["score_30set"]
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
NotebookClient(nb, timeout=3600, kernel_name=os.environ.get("VITALIZA_KERNEL", "python3"),
               resources={"metadata": {"path": "notebooks"}}).execute()
nbf.write(nb, "notebooks/modelo.ipynb")
print("notebook ok: notebooks/modelo.ipynb")
