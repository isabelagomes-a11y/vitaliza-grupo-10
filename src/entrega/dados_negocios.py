r"""Números da entrega de Negócios da semana 10 (board deck, playbook e ROI), conferidos num só arquivo.

Uso (na raiz do projeto, ~4 min):  .venv\Scripts\python src\entrega\dados_negocios.py
Grava saidas/negocios/numeros_negocios.json, lido por src/entrega/apresentacao_negocios.py e por
src/entrega/planilha_roi.py. Para se algum total não bater com o corte de Tecnologia (saidas/graficos_modelo/corte.json).

O que faz, sem treinar nada de novo:
  1. Lê o modelo salvo (saidas/modelo/logistica_enxuta.joblib) e as fotos de 31/07 (validação) e 30/09 (score).
  2. Refaz os segmentos de 30/09 com o mesmo código e semente de src/build_corte.py e confere com corte.json.
  3. Refaz a escada do corte (0,70 CS · 0,20 WhatsApp · 0,10 low-touch) e confere: 34 / 1.500 / 3.142.
  4. Plano de Negócios: o WhatsApp atende primeiro o Caminho A (quem desligou a renovação e tem cobrança no mês);
     o Caminho B fica com as vagas que sobram. A precisão de cada canal vem da validação de 31/07.
  5. ROI em três cenários de uplift (hipóteses), ponto de equilíbrio e tamanho do teste A/B.
Tudo usa só dados até 30/09/2026. Premissas de preço, custo e oferta: docs/Vitaliza - Enunciado do case.pdf, seção 03.
"""
import json
import math
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
import joblib  # noqa: E402
import pandas as pd  # noqa: E402

from vitaliza.base import load_assinaturas, load_eventos, spells  # noqa: E402
from vitaliza.base_descritiva import base_descritiva  # noqa: E402
from vitaliza.features import load_all  # noqa: E402
from vitaliza.model import ENXUTA, ENXUTA_MOTIVO, caminho_a, principais_motivos  # noqa: E402
from vitaliza.segmentacao import ORDEM, SEM_TREINO, ajustar, aplicar  # noqa: E402

PROC = RAIZ / "dados" / "processados"
SAIDAS = RAIZ / "saidas"
OUT = SAIDAS / "negocios"; OUT.mkdir(parents=True, exist_ok=True)
CORTE = json.loads((SAIDAS / "graficos_modelo" / "corte.json").read_text(encoding="utf-8"))
ENTREGA = json.loads((SAIDAS / "entrega_final" / "numeros_entrega.json").read_text(encoding="utf-8"))

# ------------------------------------------------------------------ premissas (fonte ao lado de cada uma)
PRECO_MENSAL = 39.90                 # enunciado, seção 03
LIQUIDO_LOJA = 33.92                 # enunciado: R$ 39,90 pela loja (15% da loja); 7 em 10 pagam pela loja
CUSTO_SERVIR = 4.20                  # enunciado: custo de manter um assinante por mês
MARGEM_MES = round(LIQUIDO_LOJA - CUSTO_SERVIR, 2)     # R$ 29,72 (o mesmo do corte de Tecnologia)
MESES = 3                            # horizonte: a janela do modelo é de 60 dias; 3 meses de margem
VALOR_RETIDO = round(MARGEM_MES * MESES, 2)            # R$ 89,16 (build_corte.py, VALOR_RETIDO)
CAC = 118.0                          # enunciado: custo de trazer um assinante novo em 2026
OFERTA = {"mensal": 35.91, "anual": 25.00}   # enunciado: 30% × 3 meses no mensal; 1 mês grátis no anual
CUSTO = {"cs": 18.0, "whatsapp": 0.40, "low_touch": 0.01, "email": 0.01}  # enunciado, canais
CAPACIDADE = {"cs": 300, "whatsapp": 1500}
TETO_CRM = 40_000
# Sensibilidade (não entra no plano): o guia do professor cita R$ 18 mil/mês de infraestrutura + 1 engenheiro
# (~R$ 240 mil/ano) para o Caminho B. No nosso case esse custo não existe (modelo, API e Gemini custam R$ 0).
CUSTO_FIXO_B_GUIA = 18_000 + 240_000 / 12      # R$ 38 mil por mês
# GenAI no plano pago (sensibilidade): preço oficial do gemini-3.5-flash-lite, aba Standard, por 1 milhão de tokens,
# em https://aistudio.google.com/docs/pricing (redirecionada de ai.google.dev/gemini-api/docs/pricing), consultada em
# 13/12/2026. Tokens: ~4 caracteres por token (regra da documentação do Gemini), medidos no prompt e na resposta reais
# do Cliente A (saidas/negocios/mensagem_cliente_a.json). Câmbio: premissa do grupo.
PRECO_GEMINI_USD = {"entrada": 0.30, "saida": 2.50}
CARACTERES_POR_TOKEN = 4
CAMBIO = 5.50                                  # R$ por US$, premissa do grupo (trocar pela cotação do dia)
CUSTO_GENAI_MSG = 0.0                # Gemini, plano gratuito (decisoes.md, 13/12); premissa trocável na planilha
# Aplicação em lote (PR #17, src/build_lote.py e saidas/lote/resumo_lote.json): uma chamada por combinação de segmento,
# faixa, canal, motivos e plano. Caracteres somados dos prompts e das respostas das 94 combinações, e a média por pessoa
# (cada combinação pesada pelo número de pessoas), para comparar com "uma chamada por pessoa".
LOTE = dict(combinacoes=94, contatadas=4976, caracteres_prompt=154445, caracteres_resposta=14388,
            caracteres_prompt_por_pessoa=1609.1720, caracteres_resposta_por_pessoa=103.8555,
            reais_mes=0.1132, reais_mes_uma_por_pessoa=5.0794, geracoes_max=2)
# Servidor na nuvem para a API e o lote do mês: AWS Lightsail, Linux, 2 GB de memória, 2 vCPUs, 60 GB de SSD,
# US$ 12 por mês (https://aws.amazon.com/lightsail/pricing/, consultada em 18/12/2026). Premissa do grupo: o modelo
# (scikit-learn) e o lote (pandas) cabem com folga em 2 GB; a API recebe poucas chamadas por dia.
SERVIDOR_USD = 12.0
PAGANTES_30SET = 14753                 # base de 30/09 (numeros_entrega.json, eda.assinantes)
LIMITE_CS, LIMITE_ALTO, LIMITE_MEDIO = 0.70, 0.20, 0.10   # corte de Tecnologia (corte.json)
# Uplift do Caminho B: os mesmos três cenários do corte (build_corte.py, UPLIFT), para os números baterem
UPLIFT_B = CORTE_UPLIFT = {"pessimista": {"low_touch": .005, "whatsapp": .03, "cs": .10},
                          "base":       {"low_touch": .01,  "whatsapp": .06, "cs": .20},
                          "otimista":   {"low_touch": .02,  "whatsapp": .10, "cs": .35}}
# Uplift do Caminho A: premissa do grupo (fração de quem ia sair que volta a ligar a renovação por causa da oferta)
UPLIFT_A = {"pessimista": .05, "base": .10, "otimista": .20}
# Fração sorteada para o controle. A: 30% desde 15/12 (revisão do PR #15): com 20%, da semana 4 à 10 entravam ~83 pessoas,
# e o teste pede 119. O B segue em 10%.
CONTROLE_A, CONTROLE_B = 0.30, 0.10
SEMANAS_LEITURA_A = 10 - 4             # o A entra no ar na semana 4 e é lido na semana 10
SEMANAS_POR_MES = 365.25 / 12 / 7
CENARIOS = ["pessimista", "base", "otimista"]
CANAIS = ["cs", "whatsapp", "low_touch"]

N = {"premissas": dict(preco_mensal=PRECO_MENSAL, liquido_loja=LIQUIDO_LOJA, custo_servir=CUSTO_SERVIR,
                       margem_mes=MARGEM_MES, meses=MESES, valor_retido=VALOR_RETIDO, cac=CAC, oferta=OFERTA,
                       custo=CUSTO, capacidade=CAPACIDADE, teto_crm=TETO_CRM, custo_fixo_b_guia=CUSTO_FIXO_B_GUIA, custo_genai_msg=CUSTO_GENAI_MSG, cambio=CAMBIO,
                       limites=dict(cs=LIMITE_CS, alto=LIMITE_ALTO, medio=LIMITE_MEDIO),
                       uplift_b=UPLIFT_B, uplift_a=UPLIFT_A, controle_a=CONTROLE_A, controle_b=CONTROLE_B)}
CONF = []


def igual(nome, a, b, tol=0):
    ok = abs(a - b) <= tol
    CONF.append(dict(conferencia=nome, valor=a, esperado=b, ok=ok))
    print(f"  {'ok ' if ok else 'ERRO'} {nome}: {a} (esperado {b})")
    if not ok:
        raise SystemExit(f"conferência falhou: {nome}")


def titulo(t):
    print(f"\n{'=' * 90}\n{t}\n{'=' * 90}")


def escada(p, segmento, vagas_whatsapp=CAPACIDADE["whatsapp"]):
    """A mesma regra de src/build_corte.py (canais), com o número de vagas do WhatsApp como parâmetro."""
    p = pd.Series(p); segmento = pd.Series(segmento, index=p.index)
    out = pd.Series(None, index=p.index, dtype=object)
    out[segmento.eq(SEM_TREINO)] = "nao_contatar"
    n = {"cs": 0, "whatsapp": 0}
    for i in p[out.isna()].sort_values(ascending=False, kind="stable").index:
        if p[i] >= LIMITE_CS and n["cs"] < CAPACIDADE["cs"]:
            out[i] = "cs"; n["cs"] += 1
        elif p[i] >= LIMITE_ALTO and n["whatsapp"] < vagas_whatsapp:
            out[i] = "whatsapp"; n["whatsapp"] += 1
        elif p[i] >= LIMITE_MEDIO:
            out[i] = "low_touch"
    return out


def amostra_teste(p1, p2, alfa_z=1.96, poder_z=0.84):
    """Pessoas por grupo para detectar p1 contra p2 (teste de duas proporções, 95% e poder de 80%)."""
    return math.ceil((alfa_z + poder_z) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p1 - p2) ** 2)


# ================================================================== 1 · dados
titulo("1 · Modelo salvo, fotos e segmentos")
art = joblib.load(SAIDAS / "modelo" / "logistica_enxuta.joblib")
assert art["variaveis"] == ENXUTA
va = pd.read_parquet(PROC / "modelo_foto_20260731.parquet").set_index("user_id")
sc = pd.read_parquet(PROC / "modelo_foto_20260930.parquet").set_index("user_id")
print(f"foto 31/07: {len(va):,} linhas · foto 30/09: {len(sc):,} linhas")
e = load_eventos(); a = load_assinaturas(); sp = spells(e, a); X = load_all()
b9 = base_descritiva(sp, e, a, X, verbose=False)
b7 = base_descritiva(sp, e, a, X, ref="2026-08-01", verbose=False)
seg9, escala, km, nomes = ajustar(b9)
seg7 = aplicar(b7, escala, km, nomes)
for nome, f, s in [("31/07", va, seg7), ("30/09", sc, seg9)]:
    antes = len(f)
    f["segmento"] = s.reindex(f.index)
    f["p"] = art["pipeline"].predict_proba(f[ENXUTA])[:, 1]
    f["A"] = caminho_a(f)
    print(f"junção {nome} × segmentos: {antes:,} → {len(f):,}; sem segmento: {f.segmento.isna().sum()}")
    assert f.segmento.notna().all()

titulo("2 · Conferência com o corte de Tecnologia (corte.json)")
igual("pagantes 30/09", len(sc), CORTE["fotos"]["score_pagantes"])
igual("Caminho A 30/09", int(sc.A.sum()), CORTE["fotos"]["score_caminho_a"])
igual("Caminho A 31/07", int(va.A.sum()), CORTE["fotos"]["validacao_caminho_a"])
tot = {r["segmento"]: r for r in CORTE["score_por_segmento"]}
for sg in ORDEM:
    igual(f"30/09 · {sg} · Caminho B", int((~sc.A & sc.segmento.eq(sg)).sum()), tot[sg]["caminho_b"])
    igual(f"30/09 · {sg} · Caminho A", int((sc.A & sc.segmento.eq(sg)).sum()), tot[sg]["caminho_a"])
sb, vb = sc[~sc.A].copy(), va[~va.A].copy()
sb["canal_corte"] = escada(sb.p, sb.segmento)
for c in CANAIS:
    igual(f"corte 30/09 · {c}", int(sb.canal_corte.eq(c).sum()), CORTE["plano_30set"]["contatos"][c])
igual("corte 30/09 · não contatar", int(sb.canal_corte.eq("nao_contatar").sum()), CORTE["plano_30set"]["nao_contatar"])

# ================================================================== 3 · diagnóstico (já conferido em entrega/dados.py)
titulo("3 · Diagnóstico e segmentos (numeros_entrega.json)")
enun = {r["item"]: float(r["enunciado"]) for r in ENTREGA["enunciado"]}
car = ENTREGA["caracterizacao"]
N["diagnostico"] = dict(
    assinantes=ENTREGA["eda"]["assinantes"], anual_pct=ENTREGA["eda"]["anual_pct"],
    churn_2025=enun["churn médio mensal 2025 %"], churn_2026=enun["churn médio mensal jan-set/2026 %"],
    churn_abril=enun["abril/2026: churn %"], churn_set=enun["setembro/2026: churn %"],
    receita_mensal=car["receita_mensal_total"], receita_saiu_60d=car["receita_perdida_total"],
    saida_60d_pct=car["saida_60d_pct"]["base"], loja_pct=ENTREGA["eda"]["loja_pct"],
    meses_margem_paga_cac=round(CAC / MARGEM_MES, 1))
print(N["diagnostico"])
seg = {s["segmento"]: s for s in ENTREGA["segmentacao"]["segmentos"]}
N["segmentos"] = []
for sg in ORDEM:
    sc_s = sc[sc.segmento.eq(sg)]
    N["segmentos"].append(dict(
        segmento=sg, assinantes=seg[sg]["assinantes"], pct_base=seg[sg]["pct_base"],
        saida_60d_pct=car["saida_60d_pct"]["total"][sg], saida_mensal_pct=car["saida_60d_pct"]["por_plano"][sg]["mensal"],
        saida_anual_pct=car["saida_60d_pct"]["por_plano"][sg]["anual"],
        pct_receita=car["valor"][sg]["pct_receita"], pct_receita_saiu=car["valor"][sg]["pct_da_receita_perdida"],
        receita_mensal=car["valor"][sg]["receita_mensal_30set"],
        treinos_mes=seg[sg]["treinos_mes"], meses_casa=seg[sg]["meses_casa"],
        risco_medio_b=tot[sg]["prob_media"], alto_b=tot[sg]["alto"], caminho_a=tot[sg]["caminho_a"],
        renov_desligada_pct=car["renov_desligada_pct"][sg]))
    igual(f"segmento {sg}: foto 30/09 = segmentação", len(sc_s), seg[sg]["assinantes"])
igual("soma dos segmentos", sum(s["assinantes"] for s in N["segmentos"]), ENTREGA["eda"]["assinantes"])
camp = pd.DataFrame(car["campanha"])
mens = camp[camp.plano.eq("mensal") & camp.segmento.isin(["Rua · constante", "Vídeo · constante", "Chegando"])].copy()
mens["uplift_relativo"] = -mens.efeito_pp / mens.controle_pct
N["campanha_mensal"] = mens[["segmento", "tratamento", "efeito_pp", "ic_baixo", "ic_alto", "controle_pct",
                             "uplift_relativo", "claro"]].round(3).to_dict("records")
sem = camp[camp.segmento.eq(SEM_TREINO)]
N["sleeping_dogs"] = dict(efeito_min=float(sem.efeito_pp.min()), efeito_max=float(sem.efeito_pp.max()),
                          controle_pct=float(sem.controle_pct.iloc[0]), pagantes=tot[SEM_TREINO]["pagantes"],
                          caminho_b=tot[SEM_TREINO]["caminho_b"], caminho_a=tot[SEM_TREINO]["caminho_a"],
                          receita_mensal=car["valor"][SEM_TREINO]["receita_mensal_30set"])
anual_mes_gratis = camp[camp.plano.eq("anual") & camp.tratamento.eq("cupom")]
N["anual_mes_gratis_efeito"] = anual_mes_gratis[["segmento", "efeito_pp", "ic_baixo", "ic_alto", "claro"]].to_dict("records")
print("campanha (mensal, uplift relativo = efeito ÷ saída do controle):")
print(mens[["segmento", "tratamento", "efeito_pp", "controle_pct", "uplift_relativo", "claro"]].to_string(index=False))

# ================================================================== 4 · Caminho A
titulo("4 · Caminho A: quem desligou a renovação (validação 31/07 e 30/09)")
vA = va[va.A & va.cobranca_na_janela.eq(1)]
saida_A = {pl: float(vA[vA.mensal.eq(m)].y.mean()) for pl, m in [("mensal", 1), ("anual", 0)]}
print(f"validação: desligaram e têm cobrança em 60 dias: {len(vA):,}; saída mensal {saida_A['mensal']:.1%}, anual {saida_A['anual']:.1%}")
saidas_tot = int(va.y.sum()); saidas_A = int(va[va.A].y.sum())
igual("saídas na validação (A + B)", saidas_tot, saidas_A + CORTE["validacao"]["saidas"])
A30 = sc[sc.A]
A60 = A30[A30.cobranca_na_janela.eq(1)]
A60_ok = A60[~A60.segmento.eq(SEM_TREINO)]
n_A = {pl: int(A60_ok.mensal.eq(m).sum()) for pl, m in [("mensal", 1), ("anual", 0)]}
print(f"30/09: Caminho A {len(A30):,} → cobrança em 60 dias {len(A60):,} → sem 'Sem treino' {len(A60_ok):,} "
      f"(mensal {n_A['mensal']}, anual {n_A['anual']})")
igual("Caminho A 30/09: anual + mensal", len(A30), int(A30.mensal.eq(0).sum()) + int(A30.mensal.eq(1).sum()))
por_mes = {pl: n_A[pl] / 2 for pl in n_A}       # 60 dias = 2 meses de cobranças
vagas_A = math.ceil(sum(por_mes.values()))
N["caminho_a"] = dict(
    total=len(A30), anual=int(A30.mensal.eq(0).sum()), mensal=int(A30.mensal.eq(1).sum()),
    cobranca_60d=len(A60), cobranca_60d_anual=int(A60.mensal.eq(0).sum()), cobranca_60d_mensal=int(A60.mensal.eq(1).sum()),
    sem_treino_60d=int(A60.segmento.eq(SEM_TREINO).sum()), alvo_60d=len(A60_ok), alvo_60d_por_plano=n_A,
    por_mes=por_mes, vagas_whatsapp_mes=vagas_A, loja_pct=round(100 * float(A30.loja.mean()), 1),
    por_segmento={sg: int(A30.segmento.eq(sg).sum()) for sg in ORDEM},
    validacao=dict(caminho_a=int(va.A.sum()), saidas_A=saidas_A, saidas_total=saidas_tot,
                   pct_saidas_A=round(100 * saidas_A / saidas_tot, 1), pct_saidas_B=round(100 * (1 - saidas_A / saidas_tot), 1),
                   cobranca_60d=len(vA), saida_mensal=saida_A["mensal"], saida_anual=saida_A["anual"]))
print(N["caminho_a"])

# ================================================================== 5 · Caminho B com as vagas que sobram
titulo("5 · Caminho B: escada com o WhatsApp dividido")
vagas_B = CAPACIDADE["whatsapp"] - vagas_A
sb["canal"] = escada(sb.p, sb.segmento, vagas_B)
vb["canal"] = escada(vb.p, vb.segmento, vagas_B)
prec = {}
for c in CANAIS:
    s = vb.canal.eq(c)
    prec[c] = float(vb[s].y.mean())
    print(f"validação · {c}: {s.sum():,} contatos, {int(vb[s].y.sum())} saíram, precisão {prec[c]:.1%}")
cont_B = {c: int(sb.canal.eq(c).sum()) for c in CANAIS}
igual("B: WhatsApp = vagas que sobram", cont_B["whatsapp"], vagas_B)
igual("B: contatos totais iguais ao corte", sum(cont_B.values()), sum(CORTE["plano_30set"]["contatos"].values()))
saem_B = {c: cont_B[c] * prec[c] for c in CANAIS}
por_seg = (sb.groupby(["segmento", "canal"], dropna=False).size().unstack(fill_value=0)
             .reindex(ORDEM).fillna(0).astype(int))
N["caminho_b"] = dict(vagas_whatsapp=vagas_B, contatos=cont_B, precisao_validacao={c: prec[c] for c in CANAIS},
                      saem_esperado={c: round(saem_B[c], 1) for c in CANAIS},
                      alto_para_low_touch=int(((sb.p >= LIMITE_ALTO) & sb.canal.eq("low_touch")).sum()),
                      p_ultimo_whatsapp=round(float(sb[sb.canal.eq("whatsapp")].p.min()), 3),
                      sem_contato=int(sb.canal.isna().sum()), nao_contatar=int(sb.canal.eq("nao_contatar").sum()),
                      por_segmento={sg: {c: int(por_seg.loc[sg].get(c, 0)) for c in CANAIS + ["nao_contatar"]} for sg in ORDEM},
                      corte_original=CORTE["plano_30set"]["contatos"],
                      precisao_alto=CORTE["metricas_aula"]["tabela"][0]["precisao"],
                      recall_alto=CORTE["metricas_aula"]["tabela"][0]["recall"],
                      precisao_medio=CORTE["metricas_aula"]["tabela"][1]["precisao"],
                      recall_medio=CORTE["metricas_aula"]["tabela"][1]["recall"],
                      auc=CORTE["validacao"]["auc"],
                      superestima_total=CORTE["erros_por_segmento"][-1]["previsto_sobre_real"],
                      superestima_rua=CORTE["erros_por_segmento"][0]["previsto_sobre_real"],
                      auc_chegando=CORTE["erros_por_segmento"][2]["auc"])
print(N["caminho_b"])

# sinais (motivos de ação do modelo) no risco alto: a mesma regra da API e do corte (até 2 motivos com peso positivo)
alto = sb[(sb.p >= LIMITE_ALTO) & ~sb.segmento.eq(SEM_TREINO)].copy()


def motivos_de_acao(i):
    c = principais_motivos(art["pipeline"], alto.loc[[i], ENXUTA], ENXUTA, n=2 * len(ENXUTA))
    return [v for v, x in c.items() if v in ENXUTA_MOTIVO and x > 0][:2]


alto["motivos"] = [motivos_de_acao(i) for i in alto.index]
N["sinais"] = dict(alto=len(alto), sem_motivo=int(alto.motivos.str.len().eq(0).sum()), por_segmento={})
N["sinais"]["pct_sem_motivo"] = round(N["sinais"]["sem_motivo"] / len(alto), 4)
for sg in ORDEM[:-1]:
    ms = alto[alto.segmento.eq(sg)].motivos
    N["sinais"]["por_segmento"][sg] = dict(alto=len(ms), sem_motivo=int(ms.str.len().eq(0).sum()),
                                           **{v: int(ms.map(lambda m: v in m).sum()) for v in ENXUTA_MOTIVO})
igual("sinais: risco alto = CS + WhatsApp + alto sem vaga", len(alto),
      cont_B["cs"] + cont_B["whatsapp"] + N["caminho_b"]["alto_para_low_touch"])
print("sinais no risco alto:", N["sinais"])

# ================================================================== 6 · ROI
titulo("6 · ROI por mês em três cenários")
msgs = sum(cont_B.values()) + vagas_A
igual("lote: contatados = mensagens do plano", LOTE["contatadas"], msgs)
LOTE_JSON = SAIDAS / "lote" / "resumo_lote.json"
if LOTE_JSON.exists():
    rl = json.loads(LOTE_JSON.read_text(encoding="utf-8"))
    igual("lote: combinações", rl["combinacoes"], LOTE["combinacoes"])
    igual("lote: R$ por mês (por combinação)", rl["custo"]["plano_pago_por_combinacao"]["reais"], LOTE["reais_mes"], tol=0.0001)
usd_lote = (LOTE["caracteres_prompt"] / CARACTERES_POR_TOKEN * PRECO_GEMINI_USD["entrada"]
            + LOTE["caracteres_resposta"] / CARACTERES_POR_TOKEN * PRECO_GEMINI_USD["saida"]) / 1e6
custo_genai = usd_lote * CAMBIO                 # plano pago, uma chamada por combinação (no piloto, plano gratuito: R$ 0)
custo_servidor = SERVIDOR_USD * CAMBIO
custo_infra = custo_genai + custo_servidor      # entra no custo total do plano, fora do A e do B
roi = {}
for cen in CENARIOS:
    # B: saídas evitadas = quem ia sair (precisão da validação) × uplift do canal; sem oferta com custo
    ev_B = sum(saem_B[c] * UPLIFT_B[cen][c] for c in CANAIS)
    custo_B = sum(cont_B[c] * CUSTO[c] for c in CANAIS)
    # A: WhatsApp + e-mail na cobrança; oferta para quem volta e (conservador) para quem ficaria de qualquer jeito
    ret_A = {pl: por_mes[pl] * saida_A[pl] * UPLIFT_A[cen] for pl in por_mes}
    ficariam = {pl: por_mes[pl] * (1 - saida_A[pl]) for pl in por_mes}
    custo_oferta_A = sum((ret_A[pl] + ficariam[pl]) * OFERTA[pl] for pl in por_mes)
    custo_contato_A = sum(por_mes.values()) * CUSTO["whatsapp"]   # só WhatsApp, como no lote
    linha = dict(
        B=dict(evitadas=ev_B, valor=ev_B * VALOR_RETIDO, custo=custo_B, liquido=ev_B * VALOR_RETIDO - custo_B),
        A=dict(evitadas=sum(ret_A.values()), valor=sum(ret_A.values()) * VALOR_RETIDO,
               custo=custo_oferta_A + custo_contato_A, custo_oferta=custo_oferta_A, custo_contato=custo_contato_A))
    linha["A"]["liquido"] = linha["A"]["valor"] - linha["A"]["custo"]
    linha["total"] = {k: linha["A"][k] + linha["B"][k] for k in ["evitadas", "valor", "custo", "liquido"]}
    linha["total"]["custo"] += custo_infra; linha["total"]["liquido"] -= custo_infra
    linha["total"]["queda_churn_pp"] = 100 * linha["total"]["evitadas"] / PAGANTES_30SET
    linha["total"]["retorno"] = linha["total"]["liquido"] / linha["total"]["custo"]
    for k in ["A", "B", "total"]:
        linha[k] = {x: round(v, 2) for x, v in linha[k].items()}
    roi[cen] = linha
    print(f"{cen:>10}: A evita {linha['A']['evitadas']:.1f}, líquido R$ {linha['A']['liquido']:,.0f} · "
          f"B evita {linha['B']['evitadas']:.1f}, líquido R$ {linha['B']['liquido']:,.0f} · "
          f"total custo R$ {linha['total']['custo']:,.0f}, líquido R$ {linha['total']['liquido']:,.0f}, "
          f"retorno {linha['total']['retorno']:.2f}")
assert roi["base"]["total"]["custo"] < TETO_CRM
# conferência: com o WhatsApp todo no B, o resultado deve ser o do corte (validação, cenário base, sem "Sem treino")
vb["canal_corte"] = escada(vb.p, vb.segmento)
ev_val = sum(vb[vb.canal_corte.eq(c)].y.sum() * UPLIFT_B["base"][c] for c in CANAIS)
igual("corte na validação: saídas evitadas (base)", round(ev_val, 2), round(CORTE["escolhido_validacao"]["resultado"]["base"]["evitadas"], 2), tol=0.01)

# ponto de equilíbrio
saem_tot_B = sum(saem_B.values())
custo_B = roi["base"]["B"]["custo"]
eq_B = custo_B / (saem_tot_B * VALOR_RETIDO)                    # uplift médio que paga o B
eq_B_wa = CUSTO["whatsapp"] / (prec["whatsapp"] * VALOR_RETIDO)  # por contato de WhatsApp
den_A = sum(por_mes[pl] * saida_A[pl] * (VALOR_RETIDO - OFERTA[pl]) for pl in por_mes)
fixo_A = sum(por_mes[pl] * (1 - saida_A[pl]) * OFERTA[pl] for pl in por_mes) + sum(por_mes.values()) * CUSTO["whatsapp"]
eq_A = fixo_A / den_A
# valor de uma mensagem de WhatsApp em cada caminho (cenário base): por que o A vem primeiro
msg_A = sum(por_mes[pl] * saida_A[pl] * UPLIFT_A["base"] * (VALOR_RETIDO - OFERTA[pl]) for pl in por_mes) / sum(por_mes.values())
msg_B = prec["whatsapp"] * UPLIFT_B["base"]["whatsapp"] * VALOR_RETIDO
N["roi"] = roi
N["equilibrio"] = dict(uplift_medio_B=round(eq_B, 4), uplift_whatsapp_B=round(eq_B_wa, 4), uplift_A=round(eq_A, 4),
                       saem_contatados_B=round(saem_tot_B, 1), evitadas_para_pagar_B=round(custo_B / VALOR_RETIDO, 1),
                       valor_msg_whatsapp_A=round(msg_A, 2), valor_msg_whatsapp_B=round(msg_B, 2),
                       perda_se_uplift_zero=dict(A=round(fixo_A, 2), B=round(custo_B, 2)))
N["sensibilidade_fixo_b"] = dict(
    custo_fixo_mes=CUSTO_FIXO_B_GUIA,
    liquido_B={c: round(roi[c]["B"]["liquido"] - CUSTO_FIXO_B_GUIA, 2) for c in CENARIOS},
    liquido_total={c: round(roi[c]["total"]["liquido"] - CUSTO_FIXO_B_GUIA + custo_servidor, 2) for c in CENARIOS},  # o guia já inclui a infraestrutura
    uplift_medio_equilibrio=round((custo_B + CUSTO_FIXO_B_GUIA) / (saem_tot_B * VALOR_RETIDO), 4),
    multiplo_do_base=round((custo_B + CUSTO_FIXO_B_GUIA) / (roi["base"]["B"]["valor"]), 1))
print("sensibilidade (custo fixo do B do guia):", N["sensibilidade_fixo_b"])
MSG_A = json.loads((OUT / "mensagem_cliente_a.json").read_text(encoding="utf-8"))
tok_in = math.ceil(len(MSG_A["prompt_enviado_ao_gemini"]) / CARACTERES_POR_TOKEN)
tok_out = math.ceil(len(MSG_A["saida_prever"]["mensagem"]) / CARACTERES_POR_TOKEN)
usd_msg = (tok_in * PRECO_GEMINI_USD["entrada"] + tok_out * PRECO_GEMINI_USD["saida"]) / 1e6
N["genai_pago"] = dict(preco_usd_por_milhao=PRECO_GEMINI_USD, fonte="https://aistudio.google.com/docs/pricing (Standard), consultada em 13/12/2026",
                       caracteres_prompt=len(MSG_A["prompt_enviado_ao_gemini"]), caracteres_resposta=len(MSG_A["saida_prever"]["mensagem"]),
                       tokens_entrada=tok_in, tokens_saida=tok_out, cambio=CAMBIO, mensagens_mes=msgs,
                       usd_por_mensagem=round(usd_msg, 6), usd_mes=round(usd_msg * msgs, 2), reais_mes=round(usd_msg * msgs * CAMBIO, 2),
                       pct_do_custo_base=round(usd_msg * msgs * CAMBIO / roi["base"]["total"]["custo"], 4),
                       lote=dict(**LOTE, tokens_entrada_por_combinacao=LOTE["caracteres_prompt"] / LOTE["combinacoes"] / CARACTERES_POR_TOKEN,
                                 tokens_saida_por_combinacao=LOTE["caracteres_resposta"] / LOTE["combinacoes"] / CARACTERES_POR_TOKEN,
                                 reais_mes_calculado=round(custo_genai, 4),
                                 reais_mes_uma_por_pessoa_calculado=round(msgs * (LOTE["caracteres_prompt_por_pessoa"] / CARACTERES_POR_TOKEN * PRECO_GEMINI_USD["entrada"]
                                                                             + LOTE["caracteres_resposta_por_pessoa"] / CARACTERES_POR_TOKEN * PRECO_GEMINI_USD["saida"]) / 1e6 * CAMBIO, 4)))
igual("lote: custo por combinação refeito", round(custo_genai, 2), round(LOTE["reais_mes"], 2))
igual("lote: custo uma por pessoa refeito", round(N["genai_pago"]["lote"]["reais_mes_uma_por_pessoa_calculado"], 2), round(LOTE["reais_mes_uma_por_pessoa"], 2))
N["infraestrutura"] = dict(servidor_usd=SERVIDOR_USD, servidor_reais=round(custo_servidor, 2), genai_lote_reais=round(custo_genai, 4),
                           total_reais=round(custo_infra, 2), cambio=CAMBIO,
                           fonte_servidor="AWS Lightsail, Linux, 2 GB, 2 vCPUs, 60 GB SSD: https://aws.amazon.com/lightsail/pricing/, consultada em 18/12/2026",
                           queda_churn_pp={c: round(roi[c]["total"]["queda_churn_pp"], 3) for c in CENARIOS},
                           pagantes=PAGANTES_30SET, churn_2026=N["diagnostico"]["churn_2026"],
                           payback={c: ("1º mês" if roi[c]["total"]["liquido"] > 0 else "não se paga") for c in CENARIOS})
print("infraestrutura, queda do churn e payback:", N["infraestrutura"])
print("GenAI no plano pago:", N["genai_pago"])

# Sensibilidade: a oferta do anual não funciona (uplift zero no anual). Em agosto, o mês grátis não mudou o desligamento
# do anual, e a maior parte do valor do A vem dele. A oferta de quem ficaria e o contato continuam sendo pagos.
ganho = {pl: por_mes[pl] * saida_A[pl] for pl in por_mes}          # quem ia sair, por plano
liq_A0 = {c: ganho["mensal"] * UPLIFT_A[c] * (VALOR_RETIDO - OFERTA["mensal"]) - fixo_A for c in CENARIOS}
N["sensibilidade_anual"] = dict(
    pct_valor_A_anual=round(ganho["anual"] / sum(ganho.values()), 4),
    liquido_A={c: round(v, 2) for c, v in liq_A0.items()},
    liquido_total={c: round(liq_A0[c] + roi[c]["B"]["liquido"] - custo_infra, 2) for c in CENARIOS},
    uplift_mensal_equilibrio=round(fixo_A / (ganho["mensal"] * (VALOR_RETIDO - OFERTA["mensal"])), 4),
    valor_msg_whatsapp_A=round(ganho["mensal"] * UPLIFT_A["base"] * (VALOR_RETIDO - OFERTA["mensal"]) / sum(por_mes.values()), 2))
print("sensibilidade (uplift zero no anual):", N["sensibilidade_anual"])
# Durante o teste, o controle não recebe nada: o ganho do mês cai na mesma proporção (o ROI acima não desconta isso)
N["durante_o_teste"] = dict(
    liquido_A=round(roi["base"]["A"]["liquido"] * (1 - CONTROLE_A), 2),
    liquido_B=round(roi["base"]["B"]["liquido"] * (1 - CONTROLE_B), 2))
N["durante_o_teste"]["liquido_total"] = round(sum(N["durante_o_teste"].values()) - custo_infra, 2)
print("líquido base durante o teste:", N["durante_o_teste"])

# KPIs de acompanhamento (valores esperados no cenário base, todos derivados dos números acima)
rb, ra, rt = roi["base"]["B"], roi["base"]["A"], roi["base"]["total"]
pA = (saida_A["mensal"] * por_mes["mensal"] + saida_A["anual"] * por_mes["anual"]) / sum(por_mes.values())
alvo_A = sum(por_mes.values()); cont_tot_B = sum(cont_B.values())
N["kpis"] = dict(
    retencao_60d=dict(A_sem_acao=round(1 - pA, 4), A_com_acao=round(1 - pA * (1 - UPLIFT_A["base"]), 4),
                      B_sem_acao=round(1 - saem_tot_B / cont_tot_B, 4), B_com_acao=round(1 - (saem_tot_B - rb["evitadas"]) / cont_tot_B, 4),
                      linha_base_segmento=car["saida_60d_pct"]["total"]),
    uplift_base=dict(A=UPLIFT_A["base"], **{f"B_{c}": UPLIFT_B["base"][c] for c in CANAIS}),
    custo_por_saida_evitada=dict(A=round(ra["custo"] / ra["evitadas"], 2), B=round(rb["custo"] / rb["evitadas"], 2),
                                 total=round(rt["custo"] / rt["evitadas"], 2), valor_retido=VALOR_RETIDO, cac=CAC),
    payback=dict(N["infraestrutura"]["payback"], sem_anual={c: ("1º mês" if v > 0 else "não se paga")
                                                         for c, v in N["sensibilidade_anual"]["liquido_total"].items()}),
    queda_churn_pp=N["infraestrutura"]["queda_churn_pp"], liquido_mes=dict(A=ra["liquido"], B=rb["liquido"], total=rt["liquido"]))
print("KPIs:", N["kpis"])
N["custos"] = dict(mensagens_genai_mes=msgs, custo_genai=round(custo_genai, 4), custo_servidor=round(custo_servidor, 2),
                   cupom_b_para_todos_whatsapp=round(cont_B["whatsapp"] * (1 - prec["whatsapp"]) * OFERTA["mensal"], 0))
print(N["equilibrio"]); print(N["custos"])

# ================================================================== 7 · teste A/B
titulo("7 · Tamanho do teste com grupo de controle (95%, poder 80%)")
pA = (saida_A["mensal"] * por_mes["mensal"] + saida_A["anual"] * por_mes["anual"]) / sum(por_mes.values())
nA = amostra_teste(pA, pA * (1 - UPLIFT_A["base"]))
pB = prec["whatsapp"]
nB = amostra_teste(pB, pB * (1 - UPLIFT_B["base"]["whatsapp"]))
ctrl_A_mes = sum(por_mes.values()) * CONTROLE_A
N["teste"] = dict(saida_A=round(pA, 3), por_grupo_A=nA, meses_controle_A=round(nA / ctrl_A_mes, 1),
                  controle_A_mes=round(ctrl_A_mes, 1), saida_B_whatsapp=round(pB, 3), por_grupo_B=nB,
                  efeito_minimo_B_6meses=None)
# a leitura do A na semana 10 (6 semanas de controle), no total e por plano
ctrl_sem = {pl: por_mes[pl] * CONTROLE_A / SEMANAS_POR_MES for pl in por_mes}
N["teste"]["semanas_para_ler_A"] = round(nA / sum(ctrl_sem.values()), 1)
N["teste"]["controle_A_semana10"] = int(sum(ctrl_sem.values()) * SEMANAS_LEITURA_A)
N["teste"]["controle_A_semana13"] = int(sum(ctrl_sem.values()) * (SEMANAS_LEITURA_A + 3))
N["teste"]["por_plano_A"] = {}
for pl in por_mes:
    n_pl = int(ctrl_sem[pl] * SEMANAS_LEITURA_A)
    minimo = next(u / 100 for u in range(1, 101) if amostra_teste(saida_A[pl], saida_A[pl] * (1 - u / 100)) <= n_pl)
    N["teste"]["por_plano_A"][pl] = dict(controle_semana10=n_pl, efeito_minimo=minimo,
                                         por_grupo=amostra_teste(saida_A[pl], saida_A[pl] * (1 - UPLIFT_A["base"])))
assert N["teste"]["controle_A_semana10"] >= nA, "o controle do A não chega ao tamanho do teste na semana 10"
# efeito que o B consegue ver em 6 meses com 10% de controle no WhatsApp
ctrl_B = math.floor(vagas_B * CONTROLE_B * 6)
for u in [x / 100 for x in range(5, 101)]:
    if amostra_teste(pB, pB * (1 - u)) <= ctrl_B:
        N["teste"]["efeito_minimo_B_6meses"] = u; break
N["teste"]["controle_B_6meses"] = ctrl_B
print(N["teste"])

# ================================================================== 8 · três clientes
clientes = pd.read_csv(SAIDAS / "graficos_modelo" / "corte_tres_clientes.csv")
for _, r in clientes.iterrows():
    igual(f"cliente {r.id}: score refeito", round(float(sc.loc[r.id, "p"]), 3), float(r.probabilidade), tol=0.0005)
    clientes.loc[_, "canal_negocios"] = {"cs": "CS (humano)", "whatsapp": "WhatsApp", "low_touch": "Low-touch (app/e-mail)"}.get(
        sb.canal.get(r.id), "Nenhum contato")
N["clientes"] = clientes.to_dict("records")

N["conferencias"] = CONF
(OUT / "numeros_negocios.json").write_text(json.dumps(N, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
print(f"\n{len(CONF)} conferências, todas certas. Gravado: saidas/negocios/numeros_negocios.json")
