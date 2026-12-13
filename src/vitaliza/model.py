"""Modelo de churn (frente F1): tabela, filtro do Caminho A, escolha de variáveis e candidatos.

Pergunta: qual a chance de um assinante pagante sair nos 60 dias seguintes à foto?

Desenho (decisões de 12/12 no decisoes.md):
- treino na foto de 31/05/2026 (saída até 30/07) e validação "no futuro" na foto de 31/07/2026 (saída até
  29/09, o último dia com desfecho conhecido antes do corte). A foto de 30/09 só recebe o score;
- quem já desligou a renovação automática fica FORA do modelo: já decidiu sair (96% a 99% saem) e vai para
  a regra do Caminho A (oferta na hora da cobrança). O modelo cuida de quem ainda não decidiu (Caminho B);
- treinos contados de todas as origens (app + relógio), pela base limpa de `treinos.py`.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegressionCV
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from .features import snapshot, text_features

SEMENTE = 42
HORIZONTE = 60
FOTO_TREINO = pd.Timestamp("2026-06-01")      # fim de 31/05/2026
FOTO_VALIDACAO = pd.Timestamp("2026-08-01")   # fim de 31/07/2026
FOTO_SCORE = pd.Timestamp("2026-10-01")       # fim de 30/09/2026 (data de corte)

# Fora do modelo, de propósito (motivo no decisoes.md):
FORA = {
    "y": "rótulo",
    "plano": "texto; entra como `mensal`",
    "canal": "texto; entra como `loja`",
    # idade e sexo não são dados sensíveis (LGPD art. 5º, II); ficam fora porque não ajudam (AUC sozinha ~0,49-0,50,
    # ganho < 0,001 ao incluir), pelos princípios de necessidade e não discriminação (art. 6º, III e IX). 12/12
    "idade": "não ajuda; necessidade e não discriminação (LGPD art. 6º, III e IX), decisão de 12/12",
    "mulher": "não ajuda; necessidade e não discriminação (LGPD art. 6º, III e IX), decisão de 12/12",
    # dados de saúde são sensíveis (LGPD art. 5º, II e art. 11); a lesão é deduzida de posts, sem a pessoa
    # declarar. Tirar as duas custa ~0,006 de AUC na validação cruzada do treino (< 0,01). Decisão de 12/12
    "post_lesao": "dado de saúde, sensível (LGPD art. 5º, II e art. 11), deduzido de posts; decisão de 12/12",
    "obj_saude": "dado de saúde, sensível (LGPD art. 5º, II e art. 11); decisão de 12/12",
    "renov_desligada": "define o Caminho A: quem desligou sai da base do modelo",
    "dias_desde_desligou": "só existe para quem desligou a renovação",
    # uso_mensal conta só o app; a contagem de treinos passou a vir de todas as origens (decisão de 08/12)
    **{f"{v}_m{k}": "uso_mensal conta só treinos do app (decisão de 08/12)"
       for v in ("dias_ativos", "sessoes_app", "minutos") for k in (1, 2, 3)},
    "tend_dias": "uso_mensal conta só treinos do app (decisão de 08/12)",
    # o mensal paga todo mês: "dias até a cobrança" e "cobrança na janela" repetem o plano (Spearman 0,83 e
    # 0,90 com `mensal`). O sinal que importa é o anual perto da renovação: `anual_na_janela`
    "mensal_preco_novo": "igual a `mensal` em todas as fotos depois de 01/03/2026",
    "dias_ate_cobranca": "repete o plano; trocada por `anual_na_janela`",
    "cobranca_na_janela": "repete o plano; trocada por `anual_na_janela`",
}
# Versão enxuta: escolhida só no treino pela regra da seção 3 de notebooks/modelo.ipynb (12/12 e 13/12)
# Defesa de cada variável em saidas/graficos_modelo/variaveis_modelo.csv
# post_lesao e obj_saude saíram depois (dados de saúde, ver FORA); em 13/12 `obj_evento_com_data` entrou no
# lugar de `gps_falha_90d` (a frase de negócio dela faltava em DEFESA). Ficam 10
ENXUTA_MOTIVO = ["dias_desde_treino", "carencia_60d", "post_meta_cumprida",
                 "post_vida_mudou"]  # podem virar motivo da mensagem ou gatilho
ENXUTA_CONTEXTO = ["mensal", "anual_na_janela", "tempo_casa_d", "android", "ar_livre_share",
                   "obj_evento_com_data"]  # ajustam o risco; nunca viram motivo da mensagem
ENXUTA = ENXUTA_CONTEXTO + ENXUTA_MOTIVO

# Defesa de negócio (uma frase) e o sinal esperado do peso. Variável sem frase aqui não entra na enxuta,
# mesmo que ajude no número; peso com sinal diferente do esperado também não (investigar antes de aceitar).
DEFESA = {
    "mensal": (+1, "o mensal decide todo mês se continua; o anual só na renovação"),
    "anual_na_janela": (+1, "a renovação é o único momento em que o anual pode sair"),
    "tempo_casa_d": (-1, "quem está há mais tempo já criou o hábito"),
    "android": (+1, "toda falha de GPS é de Android; mesmo sem falha, o Android sai mais"),
    "ar_livre_share": (+1, "quem treina na rua depende de GPS e clima e tem alternativas grátis"),
    "dias_desde_treino": (+1, "parar de treinar é o primeiro sinal de que o app deixou de ter valor"),
    "treinos_30d": (-1, "quem treina mais vê mais valor no app"),
    "carencia_60d": (+1, "cobrança falhada vira saída se ninguém avisa para atualizar o pagamento"),
    "gps_falha_90d": (+1, "o app falhou com a pessoa no treino; corrigir ou avisar mostra cuidado"),
    "post_meta_cumprida": (+1, "quem cumpriu a meta fica sem motivo para continuar: propor a próxima"),
    "post_vida_mudou": (+1, "a rotina mudou: oferecer treinos curtos ou pausa"),
    # contexto, não motivo: é uma resposta do onboarding, às vezes de anos atrás, e não um sinal recente; a ação
    # (propor a próxima meta) dispara pelo sinal recente `post_meta_cumprida`. Decisão de 13/12
    "obj_evento_com_data": (+1, "quem tinha uma data marcada (prova, festa) tende a sair depois que ela passa; "
                                "a ação é propor a próxima meta"),
}
TAMANHO_ENXUTA = 10
LIMITE_CORRELACAO = 0.7   # Spearman: acima disso, as duas variáveis contam a mesma história


def tabela(ref, sp, e, a, X, horizonte=HORIZONTE):
    """Uma linha por pagante ativo na foto, com as variáveis até a foto e o rótulo dos 60 dias seguintes."""
    f = snapshot(ref, sp, e, a, X, horizon=horizonte)
    f = f.join(text_features(ref, f, X))
    # anual com renovação nos próximos 60 dias: a janela em que o anual pode sair
    f["anual_na_janela"] = ((f.plano == "anual") & f.cobranca_na_janela.eq(1)).astype(int)
    # candidatas de 12/12 (versão enxuta):
    # nível declarado no onboarding; intermediário é a referência; sem resposta (ou sem onboarding) = vazio
    nivel = X["ob"].drop_duplicates("user_id").set_index("user_id").nivel.reindex(f.index)
    for k in ("iniciante", "avancado"):
        f[f"nivel_{k}"] = nivel.eq(k).astype(int)
    f["nivel_vazio"] = nivel.isna().astype(int)
    # queda recente de treinos, todas as origens: últimos 30 dias menos a média mensal dos 90 dias
    f["queda_treinos"] = f.treinos_30d - f.treinos_90d / 3
    # uso do app (não é treino): média mensal de sessões no app nos 3 meses completos antes da foto
    f["sessoes_app_media"] = f[["sessoes_app_m1", "sessoes_app_m2", "sessoes_app_m3"]].mean(axis=1)
    return f


def caminho_a(f):
    """True para quem já desligou a renovação automática antes da foto (já decidiu sair)."""
    return f.renov_desligada.eq(1)


def candidatas(f):
    return [c for c in f.columns if c not in FORA]


def tirar_repetidas(Xt, y, limite=LIMITE_CORRELACAO):
    """Das variáveis que contam a mesma história (Spearman >= limite), fica a que mais separa a saída no treino.

    Devolve (variáveis mantidas, tabela de quem saiu e por causa de quem).
    """
    from sklearn.metrics import roc_auc_score
    sep = {c: abs(roc_auc_score(y, Xt[c].fillna(Xt[c].median())) - 0.5) for c in Xt.columns}
    ordem = sorted(Xt.columns, key=lambda c: -sep[c])
    rho = Xt.rank().corr()  # Spearman
    fica, saiu = [], []
    for c in ordem:
        par = [k for k in fica if abs(rho.loc[c, k]) >= limite]
        if par:
            saiu.append((c, par[0], round(rho.loc[c, par[0]], 2)))
        else:
            fica.append(c)
    return fica, pd.DataFrame(saiu, columns=["saiu", "parecida_com", "spearman"])


def candidatos():
    """Os 5 modelos comparados (um por família vista em aula) + a árvore sem limite, só como exemplo de
    sobreajuste. Ajustes simples; onde há escolha, ela é feita por validação cruzada só no treino."""
    cv = StratifiedKFold(5, shuffle=True, random_state=SEMENTE)
    imp = lambda: SimpleImputer(strategy="median", add_indicator=True)
    return {
        "Regressão logística": dict(
            familia="Linear", explicabilidade=4, nota="um peso por variável",
            modelo=make_pipeline(imp(), StandardScaler(), LogisticRegressionCV(
                Cs=[0.01, 0.1, 1], cv=cv, scoring="roc_auc", max_iter=5000))),
        "Árvore de decisão": dict(
            familia="Árvore", explicabilidade=3, nota="regras de sim/não",
            modelo=make_pipeline(imp(), GridSearchCV(
                DecisionTreeClassifier(random_state=SEMENTE),
                {"max_depth": [3, 4, 5, 6, 8], "min_samples_leaf": [25, 50, 100]}, cv=cv, scoring="roc_auc"))),
        "Random Forest": dict(
            familia="Conjunto (bagging)", explicabilidade=2, nota="só importância geral",
            modelo=make_pipeline(imp(), RandomForestClassifier(
                n_estimators=500, min_samples_leaf=20, n_jobs=-1, random_state=SEMENTE))),
        "XGBoost": dict(
            familia="Conjunto (boosting)", explicabilidade=2, nota="só importância geral",
            modelo=make_pipeline(imp(), XGBClassifier(
                n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                eval_metric="logloss", random_state=SEMENTE, n_jobs=-1))),
        "Rede neural": dict(
            familia="Rede neural", explicabilidade=1, nota="caixa-preta",
            modelo=make_pipeline(imp(), StandardScaler(), MLPClassifier(
                hidden_layer_sizes=(32, 16), alpha=1e-3, early_stopping=True, n_iter_no_change=20,
                max_iter=1000, random_state=SEMENTE))),
        "Árvore sem limite (exemplo de sobreajuste)": dict(
            familia="Árvore", explicabilidade=None, nota="fora da escolha",
            modelo=make_pipeline(imp(), DecisionTreeClassifier(random_state=SEMENTE))),
    }


def principais_motivos(modelo_logistico, linha: pd.DataFrame, nomes, n=2):
    """Para a regressão logística: as variáveis que mais empurram o score de um cliente para cima
    (peso × valor padronizado). É o 'principal motivo' que a API devolve e o briefing da GenAI usa."""
    imp, esc, lr = modelo_logistico.steps[0][1], modelo_logistico.steps[1][1], modelo_logistico.steps[2][1]
    z = esc.transform(imp.transform(linha))[0]
    contrib = pd.Series(lr.coef_[0] * z, index=imp.get_feature_names_out(nomes))
    return contrib.sort_values(ascending=False).head(n)


def treinar_final(tr, va):
    """Treina a logística com as variáveis de `ENXUTA` no treino (sem o Caminho A) e mede na validação.
    Devolve o artefato que a API carrega: o pipeline e um resumo legível."""
    import warnings
    from sklearn.metrics import average_precision_score, roc_auc_score
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)  # avisos do scikit-learn 1.9 sobre a versão 1.10
        modelo = candidatos()["Regressão logística"]["modelo"].fit(tr[ENXUTA], tr.y)
        lr = modelo.steps[-1][1]
        C = float(lr.C_[0])
    p_tr, p_va = modelo.predict_proba(tr[ENXUTA])[:, 1], modelo.predict_proba(va[ENXUTA])[:, 1]
    resumo = dict(
        modelo=f"regressão logística, versão enxuta ({len(ENXUTA)} variáveis)",
        treinado_em="foto de 31/05/2026 (saída até 30/07/2026), sem quem desligou a renovação",
        variaveis=ENXUTA, motivo_de_acao=ENXUTA_MOTIVO, contexto=ENXUTA_CONTEXTO, C=C,
        pesos_padronizados={v: round(float(w), 4) for v, w in zip(ENXUTA, lr.coef_[0][:len(ENXUTA)])},
        auc_treino=round(roc_auc_score(tr.y, p_tr), 4), auc_validacao=round(roc_auc_score(va.y, p_va), 4),
        auc_pr_validacao=round(average_precision_score(va.y, p_va), 4),
        taxa_saida_treino=round(float(tr.y.mean()), 4),
    )
    return dict(pipeline=modelo, **resumo)


def salvar_final(artefato, pasta):
    """Grava o artefato com joblib (para a API) e o resumo em JSON."""
    import json
    import joblib
    from pathlib import Path
    pasta = Path(pasta); pasta.mkdir(parents=True, exist_ok=True)
    joblib.dump(artefato, pasta / "logistica_enxuta.joblib")
    resumo = {k: v for k, v in artefato.items() if k != "pipeline"}
    json.dump(resumo, open(pasta / "logistica_enxuta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return resumo
