r"""Ponte do modelo de churn com Negócios: score de 30/09 por segmento, erros por segmento, o corte e três clientes.

Usa o modelo final já salvo (saidas/modelo/logistica_enxuta.joblib), sem treinar de novo, e as fotos do modelo em
dados/processados/ (gere antes com src/build_modelo.py). Os segmentos vêm do K-Means de src/vitaliza/segmentacao.py:
ajustado na base de 30/09 (o mesmo de src/build_segmentacao.py) e APLICADO, sem reajuste, à base de 31/07, para ler os
erros da validação por segmento. Tudo usa só dados até 30/09/2026.

Rodar a partir da raiz do repositório (~4 min): .venv\Scripts\python src\build_corte.py
(macOS: .venv/bin/python src/build_corte.py).
Saídas em saidas/graficos_modelo/: corte_*.csv, corte.json, corte.png/.svg e corte_texto_para_docs.md (texto sugerido
para o docs/modelo.md, a linha do decisoes.md e as FAIXAS da API; a sessão principal aplica).
"""
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score

from vitaliza.base import load_assinaturas, load_eventos, spells
from vitaliza.base_descritiva import base_descritiva
from vitaliza.config import RAIZ, SAIDAS
from vitaliza.features import load_all
from vitaliza.model import ENXUTA, ENXUTA_MOTIVO, caminho_a, principais_motivos
from vitaliza.segmentacao import ORDEM, SEM_TREINO, ajustar, aplicar

PROC = RAIZ / "dados" / "processados"
G = SAIDAS / "graficos_modelo"; G.mkdir(parents=True, exist_ok=True)
N = {}  # números citados no texto
br = lambda v, d=0: f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
pct = lambda v, d=1: br(100 * v, d) + "%"

# ---------------------------------------------------------------- premissas de negócio (Aula 8)
VALOR_RETIDO = 29.72 * 3            # R$ 89,16: três meses do mensal
CUSTO = {"cs": 18.0, "whatsapp": 0.40, "low_touch": 0.01}
CAPACIDADE = {"cs": 300, "whatsapp": 1500}   # por mês; low-touch sem limite
TETO_CRM = 40_000
# Uplift: HIPÓTESE explícita, não medida. Fração de quem ia sair, foi contatado e fica por causa do contato.
# Quem não ia sair não muda (uplift 0). "Sem treino no trimestre" fica fora (sleeping dogs, decisoes.md 09/12).
UPLIFT = {"pessimista": {"low_touch": .005, "whatsapp": .03, "cs": .10},
          "base":       {"low_touch": .01,  "whatsapp": .06, "cs": .20},
          "otimista":   {"low_touch": .02,  "whatsapp": .10, "cs": .35}}
# Corte escolhido (justificativa na seção 3 do texto gerado)
LIMITE_CS, LIMITE_ALTO, LIMITE_MEDIO = 0.70, 0.20, 0.10
EXEMPLOS_CURSO = [0.70, 0.55, 0.40]
CANAIS = ["cs", "whatsapp", "low_touch"]
NOME_CANAL = {"cs": "CS (humano)", "whatsapp": "WhatsApp", "low_touch": "Low-touch (app/e-mail)",
              None: "Nenhum contato", "nao_contatar": "Não contatar (Sem treino)"}

# ---------------------------------------------------------------- estilo do projeto (src/build_segmentacao.py)
TXT, TXT2, GRADE, EIXO = "#191919", "#666666", "#e6e6e6", "#bdbdbd"
S1, S2, CTX = "#257de0", "#f47230", "#b5b5b5"
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 9, "text.color": TXT,
    "axes.edgecolor": EIXO, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2,
    "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRADE,
    "grid.linewidth": .6, "axes.axisbelow": True, "figure.dpi": 110, "svg.fonttype": "none",
    "text.parse_math": False})


def titulo(t):
    print(f"\n{'=' * 100}\n{t}\n{'=' * 100}")


def canais(p, segmento, limite_cs=LIMITE_CS, limite_alto=LIMITE_ALTO, limite_medio=LIMITE_MEDIO):
    """Canal de cada assinante pela escada: CS para quem tem p >= limite_cs (até 300), WhatsApp para p >= limite_alto
    (até 1.500, do maior score para o menor), low-touch para p >= limite_medio (e para quem passou do limite alto mas
    não coube na capacidade). "Sem treino no trimestre" nunca é contatado."""
    p = pd.Series(p); segmento = pd.Series(segmento, index=p.index)
    out = pd.Series(None, index=p.index, dtype=object)
    out[segmento.eq(SEM_TREINO)] = "nao_contatar"
    livre = out.isna()
    ordem = p[livre].sort_values(ascending=False, kind="stable").index
    n = {"cs": 0, "whatsapp": 0}
    for i in ordem:
        if p[i] >= limite_cs and n["cs"] < CAPACIDADE["cs"]:
            out[i] = "cs"; n["cs"] += 1
        elif p[i] >= limite_alto and n["whatsapp"] < CAPACIDADE["whatsapp"]:
            out[i] = "whatsapp"; n["whatsapp"] += 1
        elif p[i] >= limite_medio:
            out[i] = "low_touch"
    return out


def resultado(canal, y, cenario):
    """Valor líquido de uma rodada: saídas evitadas × R$ 89,16 − custo dos contatos."""
    linhas = {}
    for c in CANAIS:
        s = canal.eq(c)
        evitadas = y[s].sum() * UPLIFT[cenario][c]
        linhas[c] = dict(contatos=int(s.sum()), saem=int(y[s].sum()), evitadas=evitadas,
                         custo=s.sum() * CUSTO[c], valor=evitadas * VALOR_RETIDO)
    t = pd.DataFrame(linhas).T
    return dict(contatos=int(t.contatos.sum()), custo=float(t.custo.sum()), evitadas=float(t.evitadas.sum()),
                valor_retido=float(t.valor.sum()), liquido=float(t.valor.sum() - t.custo.sum()))


# ================================================================ 0 · dados
titulo("0 · Dados: fotos do modelo, modelo salvo e segmentos")
art = joblib.load(SAIDAS / "modelo" / "logistica_enxuta.joblib")
modelo = art["pipeline"]
assert art["variaveis"] == ENXUTA, "o modelo salvo não tem as variáveis de ENXUTA"
va = pd.read_parquet(PROC / "modelo_foto_20260731.parquet").set_index("user_id")
sc = pd.read_parquet(PROC / "modelo_foto_20260930.parquet").set_index("user_id")
assert "y" not in sc.columns
print(f"foto 31/07 (validação): {len(va):,} pagantes · Caminho A {caminho_a(va).sum():,} · Caminho B {(~caminho_a(va)).sum():,}")
print(f"foto 30/09 (score):     {len(sc):,} pagantes · Caminho A {caminho_a(sc).sum():,} · Caminho B {(~caminho_a(sc)).sum():,}")
N["fotos"] = dict(validacao_pagantes=len(va), validacao_caminho_a=int(caminho_a(va).sum()),
                  score_pagantes=len(sc), score_caminho_a=int(caminho_a(sc).sum()))

e = load_eventos(); a = load_assinaturas(); sp = spells(e, a); X = load_all()
b9 = base_descritiva(sp, e, a, X, verbose=False)                       # fim de 30/09
b7 = base_descritiva(sp, e, a, X, ref="2026-08-01", verbose=False)     # fim de 31/07
seg9, escala, km, nomes = ajustar(b9)          # o mesmo ajuste de src/build_segmentacao.py (semente 42)
seg7 = aplicar(b7, escala, km, nomes)          # o modelo de 30/09 aplicado a 31/07, sem treinar de novo
print(f"base 30/09: {len(b9):,} assinantes · base 31/07: {len(b7):,}")
arq = PROC / "segmentos_30set.parquet"
if arq.exists():
    ref = pd.read_parquet(arq).set_index("user_id").segmento
    igual = (ref.reindex(seg9.index) == seg9).mean()
    print(f"conferência com {arq.name}: {pct(igual)} iguais"); assert igual == 1
else:
    print(f"({arq.name} não existe; segmentos de 30/09 refeitos aqui com o mesmo código e a mesma semente)")
print("segmentos em 30/09:", seg9.value_counts().reindex(ORDEM).to_dict())
print("segmentos em 31/07:", seg7.value_counts().reindex(ORDEM).to_dict())

for nome_, f, s in [("31/07", va, seg7), ("30/09", sc, seg9)]:
    antes = len(f)
    f["segmento"] = s.reindex(f.index)
    print(f"junção foto {nome_} × segmentos: {antes:,} → {len(f):,} linhas; sem segmento: {f.segmento.isna().sum()}")
    assert f.segmento.notna().all()
    f["p"] = modelo.predict_proba(f[ENXUTA])[:, 1]

vb = va[~caminho_a(va)].copy()   # validação, Caminho B
sb = sc[~caminho_a(sc)].copy()   # score, Caminho B
print(f"validação Caminho B: {len(vb):,} (saíram {vb.y.sum():,}, {pct(vb.y.mean())}) · AUC {roc_auc_score(vb.y, vb.p):.3f}")
print(f"score Caminho B: {len(sb):,}")
N["validacao"] = dict(caminho_b=len(vb), saidas=int(vb.y.sum()), taxa=round(float(vb.y.mean()), 4),
                      prob_media=round(float(vb.p.mean()), 4), auc=round(roc_auc_score(vb.y, vb.p), 4))

# ================================================================ 1 · score de 30/09 por segmento
titulo("1 · Score de 30/09 por segmento")
faixa = lambda p: np.select([p >= LIMITE_ALTO, p >= LIMITE_MEDIO], ["alto", "médio"], "baixo")
sb["faixa"] = faixa(sb.p)
sb["canal"] = canais(sb.p, sb.segmento)
t1 = pd.crosstab(pd.Categorical(sb.segmento, ORDEM), pd.Categorical(sb.faixa, ["alto", "médio", "baixo"]))
t1.index.name, t1.columns.name = "segmento", "faixa"
t1["caminho_b"] = t1.sum(axis=1)
t1["prob_media"] = sb.groupby("segmento").p.mean().reindex(ORDEM).round(3)
t1["prob_mediana"] = sb.groupby("segmento").p.median().reindex(ORDEM).round(3)
t1["caminho_a"] = sc[caminho_a(sc)].segmento.value_counts().reindex(ORDEM).fillna(0).astype(int)
t1["pagantes"] = t1.caminho_b + t1.caminho_a
t1.loc["Total"] = [*(t1[c].sum() for c in ["alto", "médio", "baixo", "caminho_b"]), round(sb.p.mean(), 3),
                   round(sb.p.median(), 3), t1.caminho_a.sum(), t1.pagantes.sum()]
print(t1.to_string())
assert t1.loc["Total", "caminho_b"] == len(sb) and t1.loc["Total", "caminho_a"] == caminho_a(sc).sum()
t1.to_csv(G / "corte_score_30set_por_segmento.csv")
N["score_por_segmento"] = t1.reset_index().to_dict("records")

t1c = pd.crosstab(pd.Categorical(sb.segmento, ORDEM), sb.canal.fillna("nenhum")).reindex(
    columns=["cs", "whatsapp", "low_touch", "nenhum", "nao_contatar"], fill_value=0)
t1c.index.name, t1c.columns.name = "segmento", "canal"
t1c.loc["Total"] = t1c.sum()
print("\ncanal em 30/09 (escada do corte escolhido):\n" + t1c.to_string())
t1c.to_csv(G / "corte_canal_30set_por_segmento.csv")
cont = {c: int(sb.canal.eq(c).sum()) for c in CANAIS}
custo = {c: cont[c] * CUSTO[c] for c in CANAIS}
alto_sem_vaga = int(((sb.p >= LIMITE_ALTO) & sb.canal.eq("low_touch")).sum())
N["plano_30set"] = dict(contatos=cont, custo=custo, custo_total=sum(custo.values()), alto_sem_vaga=alto_sem_vaga,
                        nao_contatar=int(sb.canal.eq("nao_contatar").sum()), sem_contato=int(sb.canal.isna().sum()),
                        p_ultimo_whatsapp=round(float(sb.p[sb.canal.eq("whatsapp")].min()), 3))
print(f"\ncusto do mês: {N['plano_30set']['custo_total']:,.2f} (teto {TETO_CRM:,}) · contatos {cont}")
print(f"alto que não coube no WhatsApp (vai para low-touch): {alto_sem_vaga}; menor p no WhatsApp: "
      f"{N['plano_30set']['p_ultimo_whatsapp']}")

# ================================================================ 2 · erros por segmento (validação de 31/07)
titulo("2 · Erros por segmento na validação de 31/07 (Caminho B)")
vb["canal"] = canais(vb.p, vb.segmento)
vb["alto"] = vb.p >= LIMITE_ALTO
vb["contatado"] = vb.p >= LIMITE_MEDIO
linhas = []
for s in ORDEM + ["Total"]:
    d = vb if s == "Total" else vb[vb.segmento.eq(s)]
    linhas.append(dict(
        segmento=s, assinantes=len(d), saidas=int(d.y.sum()), auc=round(roc_auc_score(d.y, d.p), 3),
        taxa_real=round(d.y.mean(), 4), taxa_prevista=round(d.p.mean(), 4),
        previsto_sobre_real=round(d.p.mean() / d.y.mean(), 2),
        # no limite alto (0,20)
        alto=int(d.alto.sum()), vp_alto=int((d.alto & d.y.eq(1)).sum()), fp_alto=int((d.alto & d.y.eq(0)).sum()),
        fn_alto=int((~d.alto & d.y.eq(1)).sum()),
        # no limite médio (0,10): qualquer contato
        fp_medio=int((d.contatado & d.y.eq(0)).sum()), fn_medio=int((~d.contatado & d.y.eq(1)).sum())))
t2 = pd.DataFrame(linhas).set_index("segmento")
t2["precisao_alto"] = (t2.vp_alto / t2.alto).round(3)
t2["recall_alto"] = (t2.vp_alto / t2.saidas).round(3)
t2["recall_medio"] = (1 - t2.fn_medio / t2.saidas).round(3)
print(t2.to_string())
t2.to_csv(G / "corte_erros_por_segmento.csv")
N["erros_por_segmento"] = t2.reset_index().to_dict("records")
# calibração por faixa de score
bins = [0, .05, .10, .20, .30, .40, .55, .70, 1.0001]
cal = vb.groupby(pd.cut(vb.p, bins, right=False), observed=True).agg(
    assinantes=("y", "size"), taxa_real=("y", "mean"), taxa_prevista=("p", "mean")).round(3)
print("\ncalibração por faixa de score:\n" + cal.to_string())
cal.to_csv(G / "corte_calibracao_validacao.csv")
N["calibracao"] = {str(k): v for k, v in cal.to_dict("index").items()}
# composição de quem tem p >= 0,70
topo = vb[vb.p >= LIMITE_CS]
N["topo_070"] = dict(n=len(topo), taxa_real=round(float(topo.y.mean()), 3),
                     carencia=round(float(topo.carencia_60d.gt(0).mean()), 3), mensal=round(float(topo.mensal.mean()), 3))
print(f"\np >= 0,70 na validação: {N['topo_070']}")
# sazonalidade da rua: taxa de saída de quem treina ao ar livre, treino × validação
tr = pd.read_parquet(PROC / "modelo_foto_20260531.parquet").set_index("user_id")
tr = tr[~caminho_a(tr)]
saz = {nome_: {"rua": round(float(d.y[d.ar_livre_share >= .5].mean()), 4),
               "video": round(float(d.y[d.ar_livre_share < .5].mean()), 4)} for nome_, d in [("treino_31mai", tr), ("validacao_31jul", vb)]}
N["saida_rua_video"] = saz
print("saída em 60 dias, rua × vídeo (pela % ao ar livre):", saz)

# ================================================================ 3 · o corte
titulo("3 · Corte: tabela por limite, curva de precisão e recall, decisão")
vc = vb[~vb.segmento.eq(SEM_TREINO)].copy()   # quem pode ser contatado
print(f"validação contatável (sem 'Sem treino'): {len(vb):,} → {len(vc):,} (saíram {vc.y.sum():,})")
lin = []
for t in [.70, .55, .40, .30, .25, .20, .15, .10, .05]:
    s = vc.p >= t
    c_wa = min(s.sum(), CAPACIDADE["whatsapp"] + CAPACIDADE["cs"])
    lin.append(dict(limite=t, contatados=int(s.sum()), pct_base=round(s.mean(), 3), saem=int(vc.y[s].sum()),
                    precisao=round(vc.y[s].mean(), 3), recall=round(vc.y[s].sum() / vc.y.sum(), 3),
                    custo_low_touch=round(s.sum() * CUSTO["low_touch"], 2), custo_whatsapp=round(s.sum() * CUSTO["whatsapp"], 2),
                    custo_cs=round(s.sum() * CUSTO["cs"], 2), cabe_whatsapp=bool(s.sum() <= CAPACIDADE["whatsapp"]),
                    cabe_cs=bool(s.sum() <= CAPACIDADE["cs"]),
                    no_30set=int(((sb.p >= t) & ~sb.segmento.eq(SEM_TREINO)).sum())))
t3 = pd.DataFrame(lin)
print(t3.to_string(index=False))
t3.to_csv(G / "corte_tabela_por_limite.csv", index=False)
N["tabela_por_limite"] = t3.to_dict("records")
print(f"\nponto de equilíbrio (precisão × uplift ≥ custo / R$ {VALOR_RETIDO:.2f}):",
      {c: f"{CUSTO[c] / VALOR_RETIDO:.4f}" for c in CANAIS})
N["equilibrio"] = {c: round(CUSTO[c] / VALOR_RETIDO, 5) for c in CANAIS}

# Métricas de aula nos dois limites escolhidos: matriz de confusão, precisão, recall, F1 e acurácia
mt = []
for nome_, t in [("alto (≥ 0,20)", LIMITE_ALTO), ("médio (≥ 0,10)", LIMITE_MEDIO), ("ninguém sai (ninguém contatado)", None)]:
    prev = (vc.p >= t) if t is not None else pd.Series(False, index=vc.index)
    vp = int((prev & vc.y.eq(1)).sum()); fp = int((prev & vc.y.eq(0)).sum())
    fn = int((~prev & vc.y.eq(1)).sum()); vn = int((~prev & vc.y.eq(0)).sum())
    pr = vp / (vp + fp) if vp + fp else np.nan; rc = vp / (vp + fn)
    mt.append(dict(limite=nome_, vp=vp, fp=fp, fn=fn, vn=vn, contatados=vp + fp, precisao=round(pr, 3),
                   recall=round(rc, 3), f1=round(2 * pr * rc / (pr + rc), 3) if vp else np.nan,
                   acuracia=round((vp + vn) / len(vc), 3)))
tm = pd.DataFrame(mt).set_index("limite")
assert (tm[["vp", "fp", "fn", "vn"]].sum(axis=1) == len(vc)).all()
print("\nmatriz de confusão e métricas (validação, sem 'Sem treino'):\n" + tm.to_string())
tm.to_csv(G / "corte_matriz_confusao_metricas.csv")
auc_pr = average_precision_score(vc.y, vc.p)
N["metricas_aula"] = dict(tabela=tm.reset_index().to_dict("records"), auc_pr=round(auc_pr, 4),
                          taxa_base=round(float(vc.y.mean()), 4), auc_roc=round(roc_auc_score(vc.y, vc.p), 4),
                          ganho_auc_pr=round(auc_pr / vc.y.mean(), 2))
print(f"AUC-PR {auc_pr:.3f} contra a taxa-base {vc.y.mean():.3f} (sorteio): {auc_pr / vc.y.mean():.1f}×")

# Decisão 1: o limite alto (quem sobe do low-touch para o WhatsApp), CS fora; low-touch a partir de 0,10
def matriz(alternativas, montar):
    m = {}
    for nome_, kw in alternativas:
        c = montar(**kw)
        m[nome_] = {cen: round(resultado(c, vc.y, cen)["liquido"]) for cen in UPLIFT}
    m = pd.DataFrame(m).T
    m["maximin (pior)"] = m[list(UPLIFT)].min(axis=1)
    m["Laplace (média)"] = m[list(UPLIFT)].mean(axis=1).round()
    m["maximax (melhor)"] = m[list(UPLIFT)].max(axis=1)
    return m

alt1 = [(f"alto ≥ {br(t, 2)}", dict(limite_alto=t)) for t in EXEMPLOS_CURSO + [0.30, LIMITE_ALTO]]
m1 = matriz(alt1, lambda limite_alto: canais(vc.p, vc.segmento, limite_cs=9, limite_alto=limite_alto))
print("\nDecisão 1 · limite alto (WhatsApp), sem CS, low-touch a partir de 0,10; valor líquido por rodada (R$):\n" + m1.to_string())
# Decisão 2: quem vai para o CS (o 'alto' do curso), com o WhatsApp a partir de 0,20
alt2 = [("sem CS", dict(limite_cs=9))] + [(f"CS ≥ {br(t, 2)}", dict(limite_cs=t)) for t in EXEMPLOS_CURSO] + \
       [("CS = 300 maiores", dict(limite_cs=0))]
m2 = matriz(alt2, lambda limite_cs: canais(vc.p, vc.segmento, limite_cs=limite_cs))
print("\nDecisão 2 · quem vai para o CS (WhatsApp ≥ 0,20, low-touch ≥ 0,10); valor líquido por rodada (R$):\n" + m2.to_string())
# Decisão 3: o limite médio (low-touch), com WhatsApp ≥ 0,20 e sem CS
alt3 = [(f"médio ≥ {br(t, 2)}", dict(limite_medio=t)) for t in [0.20, 0.15, 0.10, 0.05, 0.0]]
m3 = matriz(alt3, lambda limite_medio: canais(vc.p, vc.segmento, limite_cs=9, limite_medio=limite_medio))
m3["contatos_low_touch"] = [int(canais(vc.p, vc.segmento, limite_cs=9, limite_medio=t).eq("low_touch").sum())
                            for t in [0.20, 0.15, 0.10, 0.05, 0.0]]
print("\nDecisão 3 · limite médio (low-touch), WhatsApp ≥ 0,20, sem CS; valor líquido por rodada (R$):\n" + m3.to_string())
pd.concat({"1_limite_alto": m1, "2_cs": m2, "3_limite_medio": m3}).to_csv(G / "corte_maximin_laplace_maximax.csv")
N["decisao"] = {"1_limite_alto": m1.to_dict("index"), "2_cs": m2.to_dict("index"), "3_limite_medio": m3.to_dict("index")}

# O plano escolhido na validação, nos três cenários
escolhido = canais(vc.p, vc.segmento)
res = {cen: resultado(escolhido, vc.y, cen) for cen in UPLIFT}
cont_v = {c: int(escolhido.eq(c).sum()) for c in CANAIS}
print("\nplano escolhido na validação:", cont_v, {k: round(v["liquido"]) for k, v in res.items()})
N["escolhido_validacao"] = dict(contatos=cont_v, resultado=res,
                                vp={c: int(vc.y[escolhido.eq(c)].sum()) for c in CANAIS})

# curva de precisão e recall (validação, contatáveis)
prec, rec, lim = precision_recall_curve(vc.y, vc.p)
pd.DataFrame({"limite": np.r_[lim, np.nan], "precisao": prec, "recall": rec}).to_csv(
    G / "corte_curva_precisao_recall.csv", index=False)

# ---------------------------------------------------------------- gráfico
fig, ax = plt.subplots(1, 2, figsize=(12, 4.0), gridspec_kw=dict(width_ratios=[1.15, 1], wspace=.6))
a0 = ax[0]
a0.plot(100 * rec, 100 * prec, color=S1, lw=2)
a0.axhline(100 * vc.y.mean(), color=TXT2, ls="--", lw=1)
a0.text(2, 100 * vc.y.mean() - 1.5, f"contato ao acaso: {pct(vc.y.mean())} saem", ha="left", va="top", fontsize=8, color=TXT2)
for _, r in t3[t3.limite.isin([.70, .55, .40, LIMITE_ALTO, LIMITE_MEDIO])].iterrows():
    nosso = r.limite in (LIMITE_ALTO, LIMITE_MEDIO)
    a0.plot(100 * r.recall, 100 * r.precisao, "o", ms=8, color=S2 if nosso else "white",
            mec=S2 if nosso else TXT2, mew=1.4, zorder=3)
    dx, ha = (8, "left") if r.limite >= .40 else (6, "left")
    a0.annotate(f"{br(r.limite, 2)} · {br(r.contatados)} contatos", (100 * r.recall, 100 * r.precisao),
                xytext=(dx, 4), textcoords="offset points", fontsize=8, ha=ha,
                color=TXT if nosso else TXT2, fontweight="bold" if nosso else "normal")
a0.set_xlim(0, 100); a0.set_ylim(0, 100)
a0.set_xlabel("recall: % de quem saiu que seria contatado"); a0.set_ylabel("precisão: % dos contatados que saem")
a0.set_title("Precisão e recall na validação (31/07, sem 'Sem treino')")
a0.text(0, -.2, "Laranja: os nossos limites (0,20 e 0,10). Branco: os limites de exemplo do curso.",
        transform=a0.transAxes, fontsize=8, color=TXT2)

a1 = ax[1]
ordem_c = ["cs", "whatsapp", "low_touch", None, "nao_contatar"]
qt = [int(sb.canal.eq(c).sum()) if c else int(sb.canal.isna().sum()) for c in ordem_c]
cores = [S2, S2, S1, CTX, CTX]
rot = [NOME_CANAL[c] for c in ordem_c]
y = np.arange(len(ordem_c))[::-1]
a1.barh(y, qt, color=cores, height=.62)
for yy, c, q in zip(y, ordem_c, qt):
    extra = f" · R$ {br(q * CUSTO[c])}" if c in CUSTO else ""
    a1.text(q + max(qt) * .015, yy, f"{br(q)}{extra}", va="center", fontsize=8, color=TXT2)
a1.set_yticks(y, rot); a1.tick_params(axis="y", length=0)
a1.set_xlim(0, max(qt) * 1.45); a1.set_xticks([]); a1.spines["bottom"].set_visible(False); a1.grid(False)
a1.set_title(f"Quem recebe o quê em 30/09 ({br(len(sb))} do Caminho B)")
a1.text(0, -.2, f"Custo do mês: R$ {br(N['plano_30set']['custo_total'])}, contra o teto de R$ {br(TETO_CRM)}.",
        transform=a1.transAxes, fontsize=8, color=TXT2)
fig.suptitle("O corte: WhatsApp para score de 0,20 ou mais, low-touch de 0,10 a 0,20, CS só a partir de 0,70",
             x=.01, ha="left", fontweight="bold", fontsize=10.5, y=1.03)
for ext in ("svg", "png"):
    fig.savefig(G / f"corte.{ext}", bbox_inches="tight", **({"dpi": 160} if ext == "png" else {}))
plt.close(fig)
print("\ngráfico: saidas/graficos_modelo/corte.png e .svg")

# ================================================================ 4 · três clientes reais de 30/09
titulo("4 · Três clientes reais de 30/09")
LEGIVEL = {"dias_desde_treino": "muitos dias sem treinar", "carencia_60d": "cobrança falhou (carência)",
           "post_meta_cumprida": "postou que cumpriu a meta", "post_vida_mudou": "postou mudança de rotina"}
ACAO = {"carencia_60d": "lembrar de atualizar o pagamento, com o link direto",
        "dias_desde_treino": "convite para voltar com um treino curto de 20 minutos",
        "post_meta_cumprida": "parabéns pela meta e proposta da próxima",
        "post_vida_mudou": "treinos curtos para a rotina nova e ajuste da meta",
        None: "nenhuma ação: risco baixo, só a comunicação normal do app"}


def motivos(linha):
    c = principais_motivos(modelo, linha[ENXUTA], ENXUTA, n=2 * len(ENXUTA))
    return [v for v, x in c.items() if v in ENXUTA_MOTIVO and x > 0][:2]


cand = sb[~sb.segmento.eq(SEM_TREINO)].copy()
cand["motivos"] = [motivos(cand.loc[[i]]) for i in cand.index]
# um por faixa, de segmentos diferentes; dentro da faixa, quem tem motivo de ação e o score mais perto da mediana
# da faixa no segmento (um caso típico, não o extremo). Escolha determinística.
plano_escolha = [("alto", "Chegando"), ("médio", "Rua · constante"), ("baixo", "Vídeo · constante")]
clientes = []
for fx, s in plano_escolha:
    d = cand[cand.faixa.eq(fx) & cand.segmento.eq(s)]
    if fx != "baixo":
        d = d[d.motivos.str.len() > 0]
    alvo = d.p.median()
    i = (d.p - alvo).abs().sort_values(kind="stable").index[0]
    r = cand.loc[i]
    canal = NOME_CANAL[r.canal if isinstance(r.canal, str) else None]
    acao = ACAO[r.motivos[0] if r.motivos and fx != "baixo" else None]
    clientes.append(dict(
        id=i, segmento=s, faixa=fx, probabilidade=round(float(r.p), 3), canal=canal,
        motivos=[LEGIVEL[m] for m in r.motivos], acao=acao,
        **{v: (round(float(r[v]), 2) if v == "ar_livre_share" else int(r[v])) for v in ENXUTA}))
t4 = pd.DataFrame(clientes).set_index("id")
print(t4.T.to_string())
t4.to_csv(G / "corte_tres_clientes.csv")
N["tres_clientes"] = clientes

json.dump(N, open(G / "corte.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)

# ================================================================ 5 · texto para o docs/modelo.md
titulo("5 · Texto sugerido para docs/modelo.md, decisoes.md e FAIXAS")
P = N["plano_30set"]; E = N["escolhido_validacao"]
tl = t1.loc["Total"]


def linha_md(vals):
    return "| " + " | ".join(str(v) for v in vals) + " |"


tab1 = [linha_md(["Segmento", "Alto (≥ 0,20)", "Médio (0,10–0,20)", "Baixo (< 0,10)", "Caminho B", "Prob. média",
                  "Caminho A"]), linha_md(["---"] * 7)]
for s, r in t1.iterrows():
    tab1.append(linha_md([f"**{s}**" if s == "Total" else s, br(r.alto), br(r["médio"]), br(r.baixo), br(r.caminho_b),
                          pct(r.prob_media), br(r.caminho_a)]))
tabc = [linha_md(["Segmento", "CS", "WhatsApp", "Low-touch", "Nenhum", "Não contatar"]), linha_md(["---"] * 6)]
for s, r in t1c.iterrows():
    tabc.append(linha_md([f"**{s}**" if s == "Total" else s, *(br(r[c]) for c in t1c.columns)]))
tab2 = [linha_md(["Segmento", "Assinantes", "Saídas", "AUC", "Saída real", "Prevista", "Prev./real",
                  "Precisão ≥ 0,20", "Recall ≥ 0,20", "FP ≥ 0,20", "FN ≥ 0,20", "FN ≥ 0,10"]), linha_md(["---"] * 12)]
for s, r in t2.iterrows():
    tab2.append(linha_md([f"**{s}**" if s == "Total" else s, br(r.assinantes), br(r.saidas), br(r.auc, 3),
                          pct(r.taxa_real), pct(r.taxa_prevista), br(r.previsto_sobre_real, 2),
                          pct(r.precisao_alto, 0), pct(r.recall_alto, 0), br(r.fp_alto), br(r.fn_alto), br(r.fn_medio)]))
tab3 = [linha_md(["Limite", "Contatados", "Precisão", "Recall", "Custo low-touch", "Custo WhatsApp", "Custo CS",
                  "Cabe no WhatsApp?", "Em 30/09"]), linha_md(["---"] * 9)]
for _, r in t3.iterrows():
    tab3.append(linha_md([br(r.limite, 2), br(r.contatados), pct(r.precisao), pct(r.recall), f"R$ {br(r.custo_low_touch)}",
                          f"R$ {br(r.custo_whatsapp)}", f"R$ {br(r.custo_cs)}", "sim" if r.cabe_whatsapp else "não",
                          br(r.no_30set)]))


def tab_m(m, extra=()):
    cols = list(UPLIFT) + ["maximin (pior)", "Laplace (média)", "maximax (melhor)", *extra]
    out = [linha_md(["Alternativa", *cols]), linha_md(["---"] * (len(cols) + 1))]
    for k, r in m.iterrows():
        out.append(linha_md([k, *(br(r[c]) if c in extra else f"R$ {br(r[c])}" for c in cols)]))
    return out


tab_cal = [linha_md(["Faixa de score", "Assinantes", "Saída real", "Prevista"]), linha_md(["---"] * 4)]
for k, r in cal.iterrows():
    tab_cal.append(linha_md([f"{br(k.left, 2)} a {br(min(k.right, 1), 2)}", br(r.assinantes), pct(r.taxa_real),
                             pct(r.taxa_prevista)]))
tab4 = [linha_md(["", *[f"Cliente {k}" for k in "ABC"]]), linha_md(["---"] * 4)]
for campo, rot_ in [("id", "id (anonimizado)"), ("segmento", "segmento"), ("faixa", "faixa"),
                    ("probabilidade", "probabilidade de sair em 60 dias"), *[(v, v) for v in ENXUTA],
                    ("motivos", "motivos (principais_motivos)"), ("canal", "canal"), ("acao", "ação sugerida")]:
    vals = []
    for c in clientes:
        v = c[campo]
        if campo == "probabilidade": v = pct(v)
        elif campo == "motivos": v = "; ".join(v) or "—"
        elif campo == "ar_livre_share": v = pct(v, 0)
        elif campo == "id": v = f"`{v}`"
        vals.append(v)
    tab4.append(linha_md([rot_, *vals]))

MI = N["metricas_aula"]; MA = {r["limite"]: r for r in MI["tabela"]}
tab_m_aula = [linha_md(["Limite", "VP", "FP", "FN", "VN", "Precisão", "Recall", "F1", "Acurácia"]), linha_md(["---"] * 9)]
for k, r in tm.iterrows():
    f_ = lambda v: "—" if pd.isna(v) else pct(v)
    tab_m_aula.append(linha_md([k, br(r.vp), br(r.fp), br(r.fn), br(r.vn), f_(r.precisao), f_(r.recall),
                                "—" if pd.isna(r.f1) else br(r.f1, 3), pct(r.acuracia)]))
pior = t2.drop("Total").sort_values("auc").index[0]
mais_sobre = t2.drop("Total").sort_values("previsto_sobre_real", ascending=False).index[0]
d1 = N["decisao"]["1_limite_alto"]; d2 = N["decisao"]["2_cs"]; d3 = N["decisao"]["3_limite_medio"]
k_alto = f"alto ≥ {br(LIMITE_ALTO, 2)}"
k_cs = f"CS ≥ {br(LIMITE_CS, 2)}"
txt = f"""# Texto sugerido para o docs/modelo.md: score, erros, corte e clientes

Gerado por `src/build_corte.py` (não editar à mão; rodar de novo se o modelo mudar). Números da validação de 31/07
(Caminho B, {br(N['validacao']['caminho_b'])} pagantes, {br(N['validacao']['saidas'])} saídas, AUC
{br(N['validacao']['auc'], 3)}) e do score de 30/09 (Caminho B, {br(len(sb))} pagantes). Tabelas em
`saidas/graficos_modelo/corte_*.csv`, números em `corte.json`, gráfico em `corte.png`.

Para a sessão principal: as seções abaixo substituem as pendências do `docs/modelo.md`; a linha do `decisoes.md` e as
`FAIXAS` da API estão no fim.

---

## Score de 30/09 por segmento

Cada um dos {br(len(sb))} pagantes do Caminho B recebe a probabilidade de sair em 60 dias. Os
{br(N['fotos']['score_caminho_a'])} do Caminho A (desligaram a renovação) não recebem score: seguem a regra própria
(oferta na hora da cobrança). Os segmentos são os do K-Means de 30/09 (`src/vitaliza/segmentacao.py`).

{chr(10).join(tab1)}

**Leitura.**
- "Chegando" tem o maior risco médio ({pct(t1.loc['Chegando', 'prob_media'])}): {br(t1.loc['Chegando', 'alto'])}
  pessoas na faixa alta, {pct(t1.loc['Chegando', 'alto'] / t1.loc['Chegando', 'caminho_b'], 0)} do grupo.
- "Rua · constante" tem mais gente na faixa alta ({br(t1.loc['Rua · constante', 'alto'])},
  {pct(t1.loc['Rua · constante', 'alto'] / tl.alto, 0)} da faixa), porque é um grupo grande; é também onde o modelo
  mais superestima a saída (seção de erros), então parte desse alto é exagero.
- "Vídeo · constante" é o mais tranquilo ({pct(t1.loc['Vídeo · constante', 'prob_media'])} em média).
- "Sem treino no trimestre" tem {br(t1.loc[SEM_TREINO, 'caminho_b'])} pessoas no Caminho B que recebem score, mas
  **não são contatadas** (sleeping dogs, `decisoes.md` de 09/12), qualquer que seja a faixa.
- No Caminho A, {br(t1.loc['Rua · quase parou', 'caminho_a'])} dos {br(tl.caminho_a)}
  ({pct(t1.loc['Rua · quase parou', 'caminho_a'] / tl.caminho_a, 0)}) estão em "Rua · quase parou": quem quase parou de
  treinar é quem mais desliga a renovação. O score de quem ficou no Caminho B é baixo (mediana
  {pct(t1.loc['Rua · quase parou', 'prob_mediana'])}); uma leitura provável é que quem ia sair já desligou a
  renovação e foi para o Caminho A.

Quem recebe o quê, pela escada do corte (seção seguinte):

{chr(10).join(tabc)}

Custo do mês: CS R$ {br(P['custo']['cs'])} + WhatsApp R$ {br(P['custo']['whatsapp'])} + low-touch
R$ {br(P['custo']['low_touch'], 2)} = **R$ {br(P['custo_total'])}**, longe do teto de R$ 40 mil. Quem passa de 0,20 mas
não coube nas 1.500 vagas do WhatsApp ({br(P['alto_sem_vaga'])} pessoas, as de menor score da faixa alta, até
{br(P['p_ultimo_whatsapp'], 3)}) recebe low-touch.

## Erros por segmento (validação de 31/07)

Para saber onde o modelo erra, cada pagante da foto de 31/07 recebeu o segmento que teria naquela data: o K-Means
ajustado em 30/09 foi **aplicado**, sem treinar de novo, às variáveis de 31/07 (o mesmo procedimento da seção 4.2 do
`notebooks/segmentacao.ipynb`). Assim o segmento usa só o que se sabia em 31/07. FP = contatado que não sairia;
FN = saiu sem ser contatado.

{chr(10).join(tab2)}

Calibração por faixa de score:

{chr(10).join(tab_cal)}

**Onde o modelo erra mais.**
- **Ordenar: em "{pior}"** (AUC {br(t2.loc[pior, 'auc'], 3)}, a menor). Hipótese: quem acabou de chegar tem pouco
  histórico. Com um ou dois meses de casa, "dias desde o último treino" e os posts ainda dizem pouco, e o modelo não
  separa bem quem vai ficar de quem só está testando o app. A precisão no limite alto (20%) fica perto da média, mas
  a ordem dentro do grupo é a pior.
- **Calibrar: o modelo superestima a saída em todos os segmentos, menos em "Sem treino"** (prevê {pct(t2.loc['Total', 'taxa_prevista'])},
  saíram {pct(t2.loc['Total', 'taxa_real'])}), e mais em "{mais_sobre}" ({br(t2.loc[mais_sobre, 'previsto_sobre_real'], 2)}×).
  Hipótese: o treino olha junho e julho, inverno, quando quem treina na rua saiu mais
  ({pct(saz['treino_31mai']['rua'])} na rua contra {pct(saz['treino_31mai']['video'])} em vídeo); em agosto e setembro a
  diferença caiu ({pct(saz['validacao_31jul']['rua'])} contra {pct(saz['validacao_31jul']['video'])}). A ordem continua
  boa (AUC {br(N['validacao']['auc'], 3)}), mas **a probabilidade não deve ser lida como taxa exata**: por isso o corte
  usa a precisão medida na validação, e não a probabilidade, para calcular o retorno.
- **"Sem treino no trimestre"** tem a maior AUC, mas não é contatado: as saídas dali são FN por decisão, não por erro
  do modelo.

## Corte: quem recebe qual contato

**A escada e as premissas.** Low-touch (notificação ou e-mail) R$ 0,01 por contato, sem limite; WhatsApp R$ 0,40, até
1.500 por mês; CS (humano) R$ 18, até 300 por mês; teto de R$ 40 mil por mês. Valor retido por saída evitada:
R$ 89,16 (três meses do mensal, 29,72 × 3). **Nunca supomos que todo contato segura a pessoa:** o uplift (a fração de
quem ia sair, foi contatado e fica por causa do contato) é uma hipótese, em três cenários; quem não ia sair não muda.

| Cenário de uplift | Low-touch | WhatsApp | CS |
| --- | --- | --- | --- |
| pessimista | 0,5% | 3% | 10% |
| base | 1% | 6% | 20% |
| otimista | 2% | 10% | 35% |

Um contato se paga quando precisão × uplift × R$ 89,16 ≥ custo, ou seja, precisão × uplift ≥
{br(100 * N['equilibrio']['low_touch'], 3)}% no low-touch, {br(100 * N['equilibrio']['whatsapp'], 2)}% no WhatsApp e
{br(100 * N['equilibrio']['cs'], 1)}% no CS. O CS só se paga com precisão e uplift altos ao mesmo tempo.

**Tabela por limite** (validação, sem "Sem treino": {br(len(vc))} pagantes, {br(vc.y.sum())} saídas; custo se todos
os contatados fossem por aquele canal):

{chr(10).join(tab3)}

A curva de precisão e recall está em `saidas/graficos_modelo/corte.png`. A taxa de saída é baixa ({pct(vc.y.mean())}),
então as probabilidades também são: com o limite de 0,70 dos exemplos do curso, contataríamos só
{br(t3.set_index('limite').loc[.70, 'contatados'])} pessoas e acharíamos {pct(t3.set_index('limite').loc[.70, 'recall'])}
de quem sai.

**Métricas vistas em aula, nos dois limites** (validação, sem "Sem treino"; `corte_matriz_confusao_metricas.csv`):

{chr(10).join(tab_m_aula)}

- **Matriz de confusão no limite alto (0,20, WhatsApp ou CS):** {br(MA['alto (≥ 0,20)']['vp'])} pessoas contatadas
  pelo WhatsApp ou CS que iam sair (VP); {br(MA['alto (≥ 0,20)']['fp'])} pessoas contatadas que não iam sair (FP);
  {br(MA['alto (≥ 0,20)']['fn'])} pessoas que saíram e não foram contatadas pelo WhatsApp ou CS (FN; parte delas
  recebeu low-touch); {br(MA['alto (≥ 0,20)']['vn'])} que não iam sair e ficaram fora do WhatsApp e do CS (VN).
- **No limite médio (0,10, qualquer contato):** {br(MA['médio (≥ 0,10)']['vp'])} contatadas que iam sair;
  {br(MA['médio (≥ 0,10)']['fp'])} pessoas contatadas que não iam sair; {br(MA['médio (≥ 0,10)']['fn'])} pessoas que
  saíram e não foram contatadas; {br(MA['médio (≥ 0,10)']['vn'])} que não iam sair e não foram contatadas.
- **Por que a acurácia não serve aqui:** com {pct(MI['taxa_base'])} de saídas, dizer "ninguém sai" já acerta
  {pct(MA['ninguém sai (ninguém contatado)']['acuracia'])}, mais que o limite alto
  ({pct(MA['alto (≥ 0,20)']['acuracia'])}) e o médio ({pct(MA['médio (≥ 0,10)']['acuracia'])}), sem achar nenhuma
  saída. Por isso a escolha usa precisão, recall e custo, não a acurácia. O F1 também não decide: ele pesa precisão e
  recall por igual, e aqui o peso certo vem do custo de cada canal (seção abaixo).
- **AUC-PR {br(MI['auc_pr'], 3)} contra a taxa-base de {pct(MI['taxa_base'])}:** um sorteio teria AUC-PR igual à
  taxa-base; o modelo fica {br(MI['ganho_auc_pr'], 1)} vezes acima. A AUC-ROC nesse mesmo grupo é
  {br(MI['auc_roc'], 3)}.

**Maximin, Laplace e maximax.** Uma rodada = a lista de um mês (uma foto com score; as capacidades são por mês).
Valor líquido de uma rodada (saídas evitadas × R$ 89,16 − custo), na validação. Cada
linha é uma alternativa; cada coluna, um cenário de uplift. Maximin escolhe a de melhor pior caso; Laplace, a de
melhor média (cenários igualmente prováveis); maximax, a de melhor caso.

*Decisão 1 · limite alto (quem sobe do low-touch para o WhatsApp), sem CS, low-touch a partir de 0,10:*

{chr(10).join(tab_m(m1))}

*Decisão 2 · quem vai para o CS (WhatsApp a partir de 0,20, low-touch a partir de 0,10):*

{chr(10).join(tab_m(m2))}

*Decisão 3 · limite médio (quem recebe low-touch), WhatsApp a partir de 0,20, sem CS:*

{chr(10).join(tab_m(m3, extra=("contatos_low_touch",)))}

**Por que escolhemos o nosso.**
- **Usamos Laplace.** Não temos medida do uplift de cada canal; não há motivo para achar o cenário pessimista ou o
  otimista mais provável. Maximin protege contra o pior caso, mas deixa capacidade parada; maximax aposta no melhor.
- **Limite alto = 0,20 (WhatsApp).** Ganha em Laplace (R$ {br(d1[k_alto]['Laplace (média)'])} por rodada) e em
  maximax. Maximin preferiria 0,30 (R$ {br(d1['alto ≥ 0,30']['maximin (pior)'])} contra
  R$ {br(d1[k_alto]['maximin (pior)'])}): no pior cenário, a faixa de 0,20 a 0,30 quase empata com o low-touch.
  Os limites do curso (0,70, 0,55 e 0,40) perdem nos três critérios porque deixam o WhatsApp quase vazio. Na prática,
  0,20 é também onde a capacidade acaba: em 30/09, {br(t3.set_index('limite').loc[LIMITE_ALTO, 'no_30set'])} pessoas
  passam de 0,20, para 1.500 vagas.
- **CS só a partir de 0,70.** Com os limites do curso, os três critérios concordam em 0,70 para o CS (0,55 e 0,40 dão
  prejuízo no cenário base: a precisão de 0,40 a 0,70 fica perto de 40% e o CS pede precisão × uplift ≥
  {br(100 * N['equilibrio']['cs'], 1)}%). Mandar os 300 de maior score para o CS perde dinheiro nos três cenários.
  Entre "CS ≥ 0,70" e "sem CS", Laplace prefere sem CS por R$ {br(d2['sem CS']['Laplace (média)'] - d2[k_cs]['Laplace (média)'])}
  por rodada, e maximax prefere o CS. **Ficamos com o CS a partir de 0,70 como teste**, com grupo de controle:
  são cerca de {br(P['contatos']['cs'])} pessoas por mês (R$ {br(P['custo']['cs'])}), quase todas com a cobrança
  falhando ({pct(N['topo_070']['carencia'], 0)} em carência na validação, {pct(N['topo_070']['taxa_real'], 0)} saíram),
  e o teste mede o uplift do CS, que é o número que decide se ele vale. No pior cenário, o teste custa
  R$ {br(d2['sem CS']['pessimista'] - d2[k_cs]['pessimista'])} por rodada a mais que mandar essas pessoas para o WhatsApp.
- **Limite médio = 0,10 (low-touch).** Abaixo de 0,10 a precisão ({pct(cal.iloc[1].taxa_real)} de 0,05 a 0,10) fica
  abaixo da taxa de saída da base ({pct(vc.y.mean())}): contatar ali é o mesmo que contatar ao acaso. Descer para 0,05
  rende só mais R$ {br(d3['médio ≥ 0,05']['Laplace (média)'] - d3['médio ≥ 0,10']['Laplace (média)'])} por rodada
  (Laplace), com {br(d3['médio ≥ 0,05']['contatos_low_touch'] - d3['médio ≥ 0,10']['contatos_low_touch'])} notificações a
  mais, e o custo de cansar a pessoa com mensagens (e de ela desligar as notificações) não está no R$ 0,01.
- **"Sem treino no trimestre" nunca é contatado**, qualquer que seja o score.
- **O teto de R$ 40 mil não é o limite:** o plano custa cerca de R$ {br(P['custo_total'])} por mês. O que limita é a
  capacidade do WhatsApp e, no CS, o valor retido de R$ 89,16 contra R$ 18 por contato.

**O que o corte entrega na validação** (uma rodada, {br(E['contatos']['cs'])} no CS, {br(E['contatos']['whatsapp'])} no
WhatsApp, {br(E['contatos']['low_touch'])} no low-touch; {br(sum(E['vp'].values()))} dos {br(vc.y.sum())} que saíram
receberiam algum contato): saídas evitadas e valor líquido de
{br(E['resultado']['pessimista']['evitadas'], 0)} e R$ {br(E['resultado']['pessimista']['liquido'])} (pessimista),
{br(E['resultado']['base']['evitadas'], 0)} e R$ {br(E['resultado']['base']['liquido'])} (base),
{br(E['resultado']['otimista']['evitadas'], 0)} e R$ {br(E['resultado']['otimista']['liquido'])} (otimista).
O valor é pequeno porque o Caminho B sai pouco ({pct(vc.y.mean())} em 60 dias) e o valor retido é de três meses. O
Caminho A e o playbook de prevenção ficam com Negócios.

## Três clientes reais de 30/09

Um de cada faixa, de segmentos diferentes, fora de "Sem treino". Em cada faixa e segmento, o cliente com motivo de ação
e score mais perto da mediana (um caso típico, não o extremo). Só o id anonimizado do data room: sem nome, e-mail,
idade ou sexo. Os motivos vêm de `principais_motivos` (só as variáveis de motivo de ação que empurram o score para
cima); as de contexto ajustam o risco mas não viram motivo. "Muitos dias sem treinar" quer dizer acima da média da base,
não um número fixo. No risco baixo os motivos aparecem, mas não geram contato.

{chr(10).join(tab4)}

---

## Linha para o decisoes.md

| 2026-12-13 | modelo de churn, foto de 30/09/2026 | Definir o corte do score: quem recebe CS, WhatsApp, low-touch ou nada (Caminho B) | **Alto ≥ 0,20 → WhatsApp** (até 1.500 por mês, do maior score para o menor; quem não cabe recebe low-touch); **CS só para ≥ 0,70**, como teste com grupo de controle para medir o uplift; **médio 0,10 a 0,20 → low-touch**; abaixo de 0,10, nenhum contato; "Sem treino no trimestre" nunca é contatado. Critério de Laplace sobre três cenários de uplift (hipóteses, não medidas), valor retido R$ 89,16. Motivo: 0,20 tem a melhor média e é onde a capacidade do WhatsApp acaba; o CS só se paga com precisão alta (0,70); abaixo de 0,10 a precisão fica abaixo da taxa da base. Código `src/build_corte.py` | Score da logística enxuta; na validação de 31/07 (sem "Sem treino"): precisão {pct(t3.set_index('limite').loc[LIMITE_ALTO, 'precisao'])} e recall {pct(t3.set_index('limite').loc[LIMITE_ALTO, 'recall'])} em 0,20; precisão {pct(t3.set_index('limite').loc[LIMITE_MEDIO, 'precisao'])} e recall {pct(t3.set_index('limite').loc[LIMITE_MEDIO, 'recall'])} em 0,10 | Em 30/09: {br(P['contatos']['cs'])} CS, {br(P['contatos']['whatsapp'])} WhatsApp, {br(P['contatos']['low_touch'])} low-touch, {br(P['sem_contato'])} sem contato e {br(P['nao_contatar'])} não contatar, de {br(len(sb))}; custo R$ {br(P['custo_total'])} por mês. 0 linhas alteradas | Isabela, com o agente · revisão do Lucas pendente no PR |

## FAIXAS sugeridas para a API (`src/api.py`)

```python
# Corte de 13/12 (src/build_corte.py; docs/modelo.md, seção do corte). Laplace sobre três cenários de uplift.
# alto (>= 0,20): WhatsApp, até 1.500 por mês; CS (humano) só para >= 0,70, como teste com grupo de controle.
# médio (0,10 a 0,20): low-touch (notificação no app ou e-mail). baixo (< 0,10): sem contato.
# "Sem treino no trimestre" nunca é contatado, qualquer que seja a faixa.
FAIXAS = [(0.20, "alto"), (0.10, "médio"), (0.0, "baixo")]
LIMITE_CS = 0.70
```

Sugestão para `canal_sugerido` (hoje escolhe só entre e-mail e notificação, sem olhar a faixa): alto → "WhatsApp"
(ou "atendimento humano (CS)" se a probabilidade for 0,70 ou mais); médio → "e-mail" se o motivo for a carência,
senão "notificação no app"; baixo → nenhum contato. Lembrar que a capacidade do WhatsApp (1.500 por mês) é da lista
do mês, não de uma chamada da API.
"""
(G / "corte_texto_para_docs.md").write_text(txt, encoding="utf-8")
print("texto: saidas/graficos_modelo/corte_texto_para_docs.md")
