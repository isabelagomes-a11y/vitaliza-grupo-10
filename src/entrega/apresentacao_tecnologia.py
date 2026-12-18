r"""Apresentação executiva de Tecnologia da semana 10: a história do projeto em 4 slides, com notas do apresentador.

Uso (na raiz, depois de src/build_modelo.py e src/build_corte.py):
    .venv\Scripts\python src\entrega\apresentacao_tecnologia.py
Grava saidas/entrega_semana10/Vitaliza_G10_Tecnologia.pptx, o gráfico do slide 2
(saidas/entrega_semana10/auc_modelos.png, com letra de 12 pt) e o texto de apoio docs/resumo_executivo_tecnologia.md,
com as notas de cada slide (o que não cabe nos slides fica nas notas). Letra mínima de 12 pt no corpo. O PDF sai pelo PowerPoint. Mesmo estilo de src/entrega/apresentacao_negocios.py.

A história é a pedida na aula de 17/12 ("as três páginas viram uma apresentação executiva em slides"):
(1) do negócio aos segmentos: negócio e dados, preparação, exploração e K-Means; (2) o modelo de churn; (3) fechamento:
corte, erros, limites e próximos passos; (4) aplicação em lote com IA.

Os números vêm dos arquivos, sem recalcular nada:
- saidas/entrega_final/numeros_entrega.json (conferência com o enunciado)
- saidas/recontagem_treinos/recontagem_treinos.json, saidas/graficos_eda/numeros_eda.json,
  saidas/graficos_segmentacao/segmentacao.json
- saidas/graficos_modelo/comparacao_modelos.csv, variaveis_modelo.csv, corte.json, corte_matriz_confusao_metricas.csv,
  corte_erros_por_segmento.csv; saidas/modelo/logistica_enxuta.json
- saidas/lote/resumo_lote.json (aplicação em lote): enquanto não existir, o slide 4 sai com a marca PENDENTE
Os que só existem no texto de decisoes.md ou de docs/*.md ficam em FIXOS, com a origem ao lado.
"""
import csv
import json
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.dml import MSO_LINE  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import DATA, GRUPO, INTEGRANTES, RAIZ, br, inteiro  # noqa: E402

S = RAIZ / "saidas"
GM = S / "graficos_modelo"
PASTA = S / "entrega_semana10"
SAIDA = PASTA / "Vitaliza_G10_Tecnologia.pptx"
GRAF_MODELOS = PASTA / "auc_modelos.png"
LOTE = S / "lote" / "resumo_lote.json"
NOTAS_MD = RAIZ / "docs" / "resumo_executivo_tecnologia.md"

# números que estão só no texto das fontes (não há CSV/JSON com eles)
FIXOS = {
    "treino_n": 11965, "treino_taxa": 8.5,            # docs/modelo.md, seção 2
    "auc_com_renovacao": "0,93",                      # docs/modelo.md, seção 1; decisoes.md 12/12
    "caminho_a_saem": "96% a 99%",                    # docs/modelo.md, seção 1
    "candidatas": 42,                                 # docs/modelo.md, seções 3 e 6
    "auc_idade_sexo": "0,48 a 0,51",                  # docs/modelo.md, seção 3
    "auc_cv_com_saude": "0,855", "auc_cv_sem_saude": "0,850",  # docs/modelo.md, seção 3
    "repetidos": 9975,                                # docs/modelo.md, seção 2; decisoes.md 15/12
    "auc_mensal": "0,667", "auc_anual": "0,952",      # docs/modelo.md, seção 7; decisoes.md 15/12
    "auc_so_mensal": "0,707",                         # docs/modelo.md, seção 7
    "alto_sem_motivo": 1056,                          # revisão do PR #14 (Roberto); risco alto em 30/09 sem motivo de ação
    "treinos_antes_limpeza": 1254475,                 # decisoes.md 08/12 e docs/preparacao.md, seção 1
    "copias_removidas": 9392,                         # idem (9.392 cópias do app juntadas a 9.391 treinos do relógio)
    "garmin_fuso": 207954,                            # decisoes.md 08/12
    "pagamentos_antes": 165548, "pagamentos_dup": 1941, "pagamentos_depois": 163607,  # decisoes.md 07/11
    "contas_internas": 60,                            # decisoes.md 07/11
    "idade_impossivel": 133, "idade_vazia": 897,      # decisoes.md 08/12; docs/preparacao.md, seção 2
    "campanha_sorteados": 13778,                      # decisoes.md 07/11
    "super_controle": "1,17", "super_contatados": "1,63",  # decisoes.md 15/12; docs/modelo.md, seção 14
}

TINTA, TINTA_2, BRANCO, CARTAO = (RGBColor(0x19, 0x19, 0x19), RGBColor(0x66, 0x66, 0x66),
                                  RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xF4, 0xF4, 0xF2))
PENDENTE = RGBColor(0xC0, 0x39, 0x2B)
AZUL, LARANJA = RGBColor(0x25, 0x7D, 0xE0), RGBColor(0xF4, 0x72, 0x30)
ORDEM = ["Rua · constante", "Vídeo · constante", "Chegando", "Rua · quase parou", "Sem treino no trimestre"]
COR = dict(zip(ORDEM, [AZUL, LARANJA, RGBColor(0x00, 0xB8, 0x94), RGBColor(0xEE, 0x7F, 0xAC), RGBColor(0xB5, 0xB5, 0xB5)]))
FONTE = "Calibri"


def ler_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8").replace("NaN", "null"))


def ler_csv(p):
    with open(p, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


pc = lambda v, c=0: br(100 * v, c) + "%"   # noqa: E731
n3 = lambda v: br(v, 3)                     # noqa: E731

# ------------------------------------------------------------------ números
ENUN = ler_json(S / "entrega_final" / "numeros_entrega.json")["enunciado"]
enun = {r["item"]: float(r["reconstruido"]) for r in ENUN}
REC = ler_json(S / "recontagem_treinos" / "recontagem_treinos.json")
EDA = ler_json(S / "graficos_eda" / "numeros_eda.json")
SEG = ler_json(S / "graficos_segmentacao" / "segmentacao.json")
modelos = {(r["conjunto"], r["modelo"]): r for r in ler_csv(GM / "comparacao_modelos.csv")}
variaveis = {r["variavel"]: r for r in ler_csv(GM / "variaveis_modelo.csv")}
matriz = ler_csv(GM / "corte_matriz_confusao_metricas.csv")
erros_csv = {r["segmento"]: r for r in ler_csv(GM / "corte_erros_por_segmento.csv")}
corte = ler_json(GM / "corte.json")
salvo = ler_json(S / "modelo" / "logistica_enxuta.json")

ENX = "enxuta (10)"
log = modelos[(ENX, "Regressão logística")]
auc_val = float(log["auc_validacao"])
assert abs(auc_val - salvo["auc_validacao"]) < 1e-4 and abs(auc_val - corte["validacao"]["auc"]) < 1e-4
val, plano = corte["validacao"], corte["plano_30set"]
seg_score = {s["segmento"]: s for s in corte["score_por_segmento"]}
erros = {s["segmento"]: s for s in corte["erros_por_segmento"]}
alto, medio, ninguem = matriz
peso = salvo["pesos_padronizados"]
lim020 = next(x for x in corte["tabela_por_limite"] if x["limite"] == 0.2)
mt = corte["metricas_aula"]
relogio = {r["relogio"]: r for r in REC["frequencia_por_relogio"]}
camada = REC["camada_anual"]
segs = {s["segmento"]: s for s in SEG["segmentos"]}
k4 = next(x for x in SEG["avaliacao_k"] if x["k"] == 4)

# conferências entre fontes
assert REC["treinos"]["depois_da_limpeza"] == FIXOS["treinos_antes_limpeza"] - FIXOS["copias_removidas"] - REC["treinos"]["repetidos_juntados"]
assert FIXOS["pagamentos_antes"] - FIXOS["pagamentos_dup"] == FIXOS["pagamentos_depois"]
assert enun["ativos em 30/09/2026 (fim do dia)"] == SEG["assinantes"] == EDA["assinantes"]
assert all(float(r["diferenca"]) == 0 for r in ENUN)
assert EDA["idade_vazia"] == FIXOS["idade_vazia"]
assert corte["fotos"]["score_caminho_a"] + seg_score["Total"]["caminho_b"] == SEG["assinantes"]


def saida_com_sem(v):
    """'16,6% × 1,2%' a partir da evidência de variaveis_modelo.csv."""
    m = re.search(r"saída ([\d,]+%) × ([\d,]+%)", variaveis[v]["evidencia"])
    return f"{m.group(1)} × {m.group(2)}".replace("100,0%", "100%")


# ------------------------------------------------------------------ pptx: as mesmas peças do deck de Negócios
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
VAZIO = prs.slide_layouts[6]
NOTAS = []   # (número, título, notas) para o texto de apoio


def texto(s, x, y, w, h, linhas, tam=14, cor=TINTA, negrito=False, alinhar=PP_ALIGN.LEFT, ancora=MSO_ANCHOR.TOP, espaco=4):
    cx = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = cx.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = ancora
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
    for i, linha in enumerate([linhas] if isinstance(linhas, str) else linhas):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = alinhar
        par.space_after = Pt(espaco)
        for conteudo, opc in (linha if isinstance(linha, list) else [(linha, {})]):
            r = par.add_run()
            r.text = conteudo
            r.font.name = FONTE
            r.font.size = Pt(opc.get("tam", tam))
            r.font.bold = opc.get("negrito", negrito)
            r.font.color.rgb = opc.get("cor", cor)
    return cx


def caixa(s, x, y, w, h, cor=CARTAO):
    f = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    f.fill.solid(); f.fill.fore_color.rgb = cor
    f.line.fill.background(); f.shadow.inherit = False
    f.adjustments[0] = 0.05
    return f


def faixa(s, x, y, w, h, cor):
    f = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    f.fill.solid(); f.fill.fore_color.rgb = cor; f.line.fill.background(); f.shadow.inherit = False
    return f


def seta(s, x, y, w, h, cor=TINTA_2):
    f = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    f.fill.solid(); f.fill.fore_color.rgb = cor; f.line.fill.background(); f.shadow.inherit = False


def novo_slide(etapa, titulo, fonte, notas):
    s = prs.slides.add_slide(VAZIO)
    n = len(prs.slides)
    texto(s, 0.6, 0.3, 12.1, 0.3, f"{n} · {etapa}".upper(), tam=12, cor=TINTA_2, negrito=True)
    texto(s, 0.6, 0.58, 12.1, 0.9, titulo, tam=24, negrito=True)
    texto(s, 0.6, 7.0, 11.4, 0.35, f"Fonte: {fonte}", tam=9, cor=TINTA_2)
    texto(s, 12.2, 7.0, 0.55, 0.3, str(n), tam=10, cor=TINTA_2, alinhar=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notas
    NOTAS.append((n, etapa, titulo, notas, fonte))
    return s


def tabela(s, x, y, larguras, linhas, tam=11, alt=0.3, cab_tam=10.5, altura_linha=None):
    """Tabela simples: cabeçalho cinza e linhas com fundo alternado; cada célula é texto (ou [(texto, opc)])."""
    alturas = altura_linha or [alt] * len(linhas)
    yy = y
    for i, linha in enumerate(linhas):
        h = alturas[i]
        if i == 0:
            faixa(s, x, yy, sum(larguras), h, RGBColor(0xE6, 0xE6, 0xE3))
        elif i % 2 == 0:
            faixa(s, x, yy, sum(larguras), h, CARTAO)
        xx = x
        for j, cel in enumerate(linha):
            conteudo = cel if isinstance(cel, list) else [(cel, {})]
            texto(s, xx + 0.08, yy + 0.04, larguras[j] - 0.16, h - 0.06, [conteudo],
                  tam=cab_tam if i == 0 else tam, negrito=(i == 0), ancora=MSO_ANCHOR.MIDDLE, espaco=0)
            xx += larguras[j]
        yy += h
    return yy


def figura(s, arq, x, y, w=None, h=None):
    kw = {"width": Inches(w)} if w else {"height": Inches(h)}
    return s.shapes.add_picture(str(arq), Inches(x), Inches(y), **kw)


def grafico_modelos():
    """AUC na validação de 31/07 dos 5 modelos com as 10 variáveis, com a faixa de empate (letra de 12 pt no slide)."""
    plt.rcParams.update({"font.family": ["Calibri", "Arial", "DejaVu Sans"], "font.size": 12, "text.color": "#191919",
                         "axes.edgecolor": "#bdbdbd", "xtick.color": "#666666", "ytick.color": "#191919",
                         "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
                         "axes.grid": True, "axes.grid.axis": "x", "grid.color": "#e6e6e6", "axes.axisbelow": True})
    ordem = [("Árvore de decisão", "Árvore podada"), ("Random Forest", "Random Forest"), ("XGBoost", "XGBoost"),
             ("Rede neural", "Rede neural"), ("Regressão logística", "Regressão logística")]
    aucs = [float(modelos[(ENX, m)]["auc_validacao"]) for m, _ in ordem]
    melhor = max(aucs)
    fig, ax = plt.subplots(figsize=(6.0, 3.3), dpi=200)
    ax.axvspan(melhor - 0.01, melhor, color="#f0f0ee", zorder=0)
    ax.text(melhor - 0.005, 4.55, "empate (até 0,01\nabaixo da melhor)", ha="center", va="bottom", fontsize=11, color="#666666")
    for i, ((m, nome), a) in enumerate(zip(ordem, aucs)):
        cor = "#f47230" if m == "Regressão logística" else "#257de0"
        ax.plot([0.80, a], [i, i], color="#d0d0d0", lw=2, zorder=1)
        ax.scatter([a], [i], s=90, color=cor, zorder=3)
        ax.text(a + 0.0012, i, br(a, 3), va="center", fontsize=12, color="#191919")
    ax.set_yticks(range(len(ordem)), [n for _, n in ordem])
    ax.set_xlim(0.80, 0.845)
    ax.set_ylim(-0.5, 5.3)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: br(v, 2)))
    ax.set_xlabel("AUC na validação de 31/07 (10 variáveis)", color="#666666")
    fig.tight_layout()
    fig.savefig(GRAF_MODELOS); plt.close(fig)


def main():
    PASTA.mkdir(parents=True, exist_ok=True)
    grafico_modelos()
    integrantes = " · ".join(INTEGRANTES)
    c25, c26 = enun["churn médio mensal 2025 %"], enun["churn médio mensal jan-set/2026 %"]
    pa, ra, pm, rm = (float(alto["precisao"]), float(alto["recall"]), float(medio["precisao"]), float(medio["recall"]))
    ch, tot = erros["Chegando"], erros["Total"]
    sup_tot = float(erros_csv["Total"]["previsto_sobre_real"])
    sup_rua = float(erros_csv["Rua · constante"]["previsto_sobre_real"])
    sem_motivo = FIXOS["alto_sem_motivo"] / lim020["no_30set"]
    rep = FIXOS["repetidos"] / val["caminho_b"]

    # ------------------------------------------------------------------ 1 · do negócio aos segmentos
    s = novo_slide(
        "Do negócio aos segmentos",
        f"O churn subiu de {br(c25)}% para {br(c26)}% ao mês; com o relógio contado, os {inteiro(SEG['assinantes'])} pagantes "
        "formam quatro jeitos de treinar, mais quem não treina",
        "enunciado do case e numeros_entrega.json (série conferida); decisoes.md (07/11 e 08/12); docs/preparacao.md, "
        "exploracao.md e segmentacao.md; recontagem_treinos.json, numeros_eda.json e segmentacao.json",
        f"Somos o {GRUPO}: {integrantes}. A Vitaliza perde mais assinantes em 2026: o churn médio foi de {br(c25)}% ao mês "
        f"em 2025 para {br(c26)}% de janeiro a setembro de 2026. A pergunta é quem vai sair nos próximos 60 dias, a tempo de "
        f"agir. A data de corte é 30/09/2026 e nenhuma análise usa informação posterior. Reconstruímos a base e conferimos "
        f"{len(ENUN)} números do enunciado, todos sem diferença, incluindo os {inteiro(SEG['assinantes'])} pagantes de 30/09. "
        "O negócio e os dados se ligam assim: o eventos_assinatura.csv diz quem saiu e quando (o assinaturas.csv é só o "
        "retrato de 01/10); o atividades.parquet diz como cada pessoa treina; cadastro, questionário e posts dizem quem é e "
        "o que declarou; pagamentos e campanha de agosto dizem se a cobrança falhou e se o contato funciona.\n\n"
        "Preparação. Toda decisão de limpeza está no decisoes.md com motivo, critério e linhas. A que mais mudou números: "
        "até a semana 5 a frequência vinha do uso_mensal, que só conta o app. Contando também Garmin e Apple Health, a "
        f"mediana de quem usa Garmin vai de {br(relogio['garmin']['antes'])} para {br(relogio['garmin']['depois'])} treinos "
        f"por mês, e a de Apple Watch de {br(relogio['apple_watch']['antes'])} para {br(relogio['apple_watch']['depois'])}; os "
        f"anuais com pouco uso caem de {inteiro(camada['pouco_uso_antes'])} para {inteiro(camada['pouco_uso_depois'])}. Para "
        f"isso juntamos {inteiro(FIXOS['copias_removidas'])} cópias relógio + app e {inteiro(REC['treinos']['repetidos_juntados'])} "
        f"registros repetidos ({inteiro(FIXOS['treinos_antes_limpeza'])} → {inteiro(REC['treinos']['depois_da_limpeza'])} treinos) "
        f"e corrigimos o fuso de {inteiro(FIXOS['garmin_fuso'])} treinos do Garmin. Também removemos "
        f"{inteiro(FIXOS['pagamentos_dup'])} cobranças duplicadas, excluímos {FIXOS['contas_internas']} contas da própria "
        f"empresa e deixamos vazias {inteiro(FIXOS['idade_impossivel'])} idades impossíveis.\n\n"
        f"Exploração, sem olhar saída nem valor. O % ao ar livre não tem meio: {br(EDA['ar_livre_ate20_pct'], 0)}% treinam até "
        f"20% ao ar livre e {br(EDA['ar_livre_60mais_pct'], 0)}%, 60% ou mais. {inteiro(EDA['sem_treino'])} pessoas não "
        f"treinaram de julho a setembro ({inteiro(EDA['sem_treino_por_plano']['anual'])} anuais): para elas o % ao ar livre "
        "não existe, então formam um grupo à parte. O plano fica fora do K-Means: entre quem treina 4 ou mais vezes por mês, "
        "anual e mensal treinam igual.\n\n"
        "Segmentação. O K-Means usa três variáveis de comportamento: treinos por mês (raiz), % ao ar livre e meses de casa "
        f"(log), padronizadas. Saída, valor e plano ficam fora. k = 4: só de 3 a 5 os grupos se repetem em qualquer "
        f"subamostra; dentro da faixa, o 4 tem a maior silhueta ({n3(k4['silhueta'])}, estabilidade {n3(k4['estabilidade_ari'])}) "
        "e é o menor k que separa quem quase parou de quem está chegando.")
    texto(s, 0.6, 1.5, 12.1, 0.3, f"{GRUPO} · {integrantes} · {DATA}", tam=12, cor=TINTA_2)
    blocos = [
        ("A pergunta", f"Quem sai nos próximos 60 dias? Base de {inteiro(SEG['assinantes'])} pagantes em 30/09/2026, conferida "
                       f"com o enunciado ({len(ENUN)} de {len(ENUN)} números)."),
        ("A preparação", f"Contando o relógio, o Garmin vai de {br(relogio['garmin']['antes'])} para "
                         f"{br(relogio['garmin']['depois'])} treinos por mês; o anual com pouco uso cai de "
                         f"{inteiro(camada['pouco_uso_antes'])} para {inteiro(camada['pouco_uso_depois'])}."),
        ("A exploração", f"O % ao ar livre separa vídeo ({br(EDA['ar_livre_ate20_pct'], 0)}% até 20%) e rua "
                         f"({br(EDA['ar_livre_60mais_pct'], 0)}% com 60% ou mais); quem não treinou fica à parte."),
    ]
    for i, (t, d) in enumerate(blocos):
        x = 0.6 + i * 4.1
        caixa(s, x, 1.95, 3.95, 1.4)
        texto(s, x + 0.2, 2.03, 3.6, 1.3, [[(t, {"negrito": True, "tam": 14})], d], tam=12.5, espaco=3)
    # tabela dos segmentos
    linhas = [["Segmento (K-Means, k = 4)", "Assinantes", "Treinos por mês", "% ao ar livre", "Meses de casa"]]
    for sg in ORDEM:
        x = segs[sg]
        linhas.append([[(sg, {"negrito": True})], f"{inteiro(x['assinantes'])} ({br(x['pct_base'], 0)}%)", br(x["treinos_mes"]),
                       "—" if x["pct_ar_livre"] is None else pc(x["pct_ar_livre"]), br(x["meses_casa"])])
    yfim = tabela(s, 0.75, 3.6, [3.6, 2.0, 2.0, 2.0, 2.4], linhas, tam=13, cab_tam=12.5, alt=0.47)
    for i, sg in enumerate(ORDEM):
        faixa(s, 0.6, 3.6 + 0.47 * (i + 1) + 0.07, 0.08, 0.33, COR[sg])
    texto(s, 0.75, yfim + 0.1, 12.0, 0.4, "Medianas de cada segmento. \"Sem treino no trimestre\" é definido antes do K-Means "
          "(nenhum treino de julho a setembro). Saída, valor e plano não formam os grupos.", tam=12, cor=TINTA_2)

    # ------------------------------------------------------------------ 2 · o modelo de churn
    LINHAS_VAR = [
        ("mensal", "Plano mensal", "contexto"), ("anual_na_janela", "Anual com renovação em 60 dias", "contexto"),
        ("carencia_60d", "Cobrança falhou (carência)", "ação"), ("tempo_casa_d", "Tempo de casa", "contexto"),
        ("dias_desde_treino", "Dias sem treinar", "ação"), ("ar_livre_share", "% de treinos ao ar livre", "contexto"),
        ("android", "Usa Android", "contexto"), ("post_meta_cumprida", "Postou que cumpriu a meta", "ação"),
        ("post_vida_mudou", "Postou mudança de vida", "ação"), ("obj_evento_com_data", "Objetivo com data no cadastro", "contexto"),
    ]
    assert {v for v, *_ in LINHAS_VAR} == set(salvo["variaveis"])
    assert {v for v, _, papel in LINHAS_VAR if papel == "ação"} == set(salvo["motivo_de_acao"])
    mods = [("Regressão logística", "logística"), ("Rede neural", "rede neural"), ("XGBoost", "XGBoost"),
            ("Random Forest", "Random Forest"), ("Árvore de decisão", "árvore podada")]
    sem_lim = modelos[(ENX, "Árvore sem limite (exemplo de sobreajuste)")]
    comp_xgb = modelos[("completa (42)", "XGBoost")]
    dist = "; ".join(f"{nome} {n3(float(modelos[(ENX, m)]['treino_menos_validacao']))}" for m, nome in mods)
    s = novo_slide(
        "O modelo de churn",
        f"Treinada em 31/05 e medida em 31/07, a regressão logística com 10 variáveis empata com os modelos complexos "
        f"(AUC {n3(auc_val)}) e é a única que explica cada cliente",
        "docs/modelo.md (seções 1 a 3, 6 a 8); decisoes.md (12, 13 e 15/12); comparacao_modelos.csv; "
        "logistica_enxuta.json (pesos padronizados); variaveis_modelo.csv",
        "O modelo responde: qual a chance de o assinante sair nos 60 dias seguintes à foto? Treinamos no passado e medimos no "
        f"futuro, como ele será usado: treino na foto de 31/05 ({inteiro(FIXOS['treino_n'])} pessoas, {br(FIXOS['treino_taxa'])}% "
        f"saíram), validação na de 31/07 ({inteiro(val['caminho_b'])}, {pc(val['taxa'], 1)}), a última com desfecho conhecido, "
        f"e score em 30/09 ({inteiro(seg_score['Total']['caminho_b'])} pessoas). Quem já desligou a renovação "
        f"({FIXOS['caminho_a_saem']} saem) não passa pelo modelo: vai para a regra do Caminho A "
        f"({inteiro(corte['fotos']['score_caminho_a'])} em 30/09). Com essa variável a AUC iria a {FIXOS['auc_com_renovacao']}, "
        "mas o modelo só leria uma decisão já tomada.\n\n"
        "Comparamos os 5 modelos vistos em aula com as mesmas 10 variáveis e fixamos a regra antes de medir: diferença de "
        "AUC menor que 0,01 é empate, e no empate fica o mais explicável. Logística, rede neural e XGBoost empatam; só a "
        f"logística dá um peso por informação. Sobreajuste (AUC do treino menos a da validação): {dist}. Uma árvore sem "
        f"limite tira {n3(float(sem_lim['auc_treino']))} no treino e {n3(float(sem_lim['auc_validacao']))} na validação. Com "
        f"as {FIXOS['candidatas']} candidatas, o melhor modelo (XGBoost) tira {n3(float(comp_xgb['auc_validacao']))}: empate, "
        "então ficamos com 10.\n\n"
        "As 10 variáveis: cada uma entrou com um número e uma frase de negócio. Motivo de ação é algo sobre o que a Vitaliza "
        "pode agir e vira o motivo da mensagem; contexto ajusta o risco, mas nunca vira motivo. Ficaram fora, de propósito, "
        f"a renovação desligada (Caminho A), idade e sexo (sozinhas, AUC de {FIXOS['auc_idade_sexo']}; LGPD: necessidade e "
        f"não discriminação) e lesão e objetivo de saúde (dado sensível; AUC de {FIXOS['auc_cv_com_saude']} para "
        f"{FIXOS['auc_cv_sem_saude']} sem elas).\n\n"
        f"Por plano, a AUC é {FIXOS['auc_mensal']} no mensal e {FIXOS['auc_anual']} no anual; só a variável do plano já dá "
        f"{FIXOS['auc_so_mensal']}. Boa parte da AUC geral vem de separar mensal de anual.")
    fotos = [("31/05 · treino", f"{inteiro(FIXOS['treino_n'])} pessoas, {br(FIXOS['treino_taxa'])}% saíram", AZUL),
             ("31/07 · validação", f"{inteiro(val['caminho_b'])} pessoas, {pc(val['taxa'], 1)} saíram", LARANJA),
             ("30/09 · score", f"{inteiro(seg_score['Total']['caminho_b'])} pessoas (+{inteiro(corte['fotos']['score_caminho_a'])} "
                               "no Caminho A)", TINTA_2)]
    for i, (t, d, cor) in enumerate(fotos):
        x = 0.6 + i * 2.05
        faixa(s, x, 1.6, 0.07, 0.62, cor)
        texto(s, x + 0.17, 1.6, 1.85, 0.65, [[(t, {"negrito": True})], d], tam=12, espaco=0)
    figura(s, GRAF_MODELOS, 0.6, 2.4, w=6.0)
    texto(s, 0.6, 5.8, 6.0, 1.1, [
        [("Regra fixada antes de medir: ", {"negrito": True}), ("diferença de AUC menor que 0,01 é empate; no empate, fica o "
                                                               "mais explicável.", {})],
        [("AUC por plano: ", {"negrito": True}), (f"mensal {FIXOS['auc_mensal']}, anual {FIXOS['auc_anual']}.", {})]],
        tam=12.5, espaco=4)
    linhas = [["As 10 variáveis", "Papel", "Peso"]]
    for v, nome, papel in LINHAS_VAR:
        p = peso[v]
        linhas.append([nome, [(papel, {"negrito": papel == "ação", "cor": TINTA if papel == "ação" else TINTA_2})],
                       ("−" + br(abs(p), 2)) if p < 0 else "+" + br(p, 2)])
    tabela(s, 7.0, 1.6, [3.45, 1.35, 0.95], linhas, tam=12.5, cab_tam=12.5, alt=0.42)
    texto(s, 7.0, 6.3, 5.75, 0.6, [[("ação", {"negrito": True}), (" vira o motivo da mensagem; ", {}),
                                    ("contexto", {"cor": TINTA_2}), (" só ajusta o risco. Pesos na mesma escala.", {})]],
          tam=12, cor=TINTA)

    # ------------------------------------------------------------------ 3 · fechamento
    s = novo_slide(
        "Fechamento",
        f"Score de 0,20 ou mais vai para o WhatsApp e acha {pc(ra)} de quem sai; antes de escalar, falta medir o modelo "
        "numa foto nunca usada",
        "corte.json, corte_matriz_confusao_metricas.csv e corte_erros_por_segmento.csv (validação de 31/07, sem \"Sem treino\"); "
        "docs/modelo.md, seções 2, 7, 9.2, 10 e 14; decisoes.md (13 e 15/12); revisão do PR #14",
        "O modelo dá uma probabilidade; a Vitaliza precisa de uma regra. Score de 0,20 ou mais vai para o WhatsApp (até "
        f"{inteiro(plano['contatos']['whatsapp'])} por mês; atendimento humano só a partir de 0,70, como teste com grupo de "
        "controle); de 0,10 a 0,20, notificação ou e-mail; abaixo de 0,10, nenhum contato. Quem não treinou no trimestre "
        "nunca é contatado. Precisão e recall puxam para lados opostos: em 0,20, de cada 5 contatados 1 ia sair "
        f"({pc(pa, 1)}) e achamos {pc(ra)} de quem sai; em 0,10, achamos {pc(rm)}, mas só {pc(pm, 1)} dos contatados iam sair. "
        "O equilíbrio vem do custo de cada canal. A acurácia engana: dizer que ninguém sai acerta "
        f"{pc(float(ninguem['acuracia']), 1)} sem achar ninguém. A precisão média do modelo (AUC-PR {n3(mt['auc_pr'])}) é "
        f"{br(mt['ganho_auc_pr'])} vezes a do acaso. Em 30/09: {inteiro(plano['contatos']['cs'])} no atendimento humano, "
        f"{inteiro(plano['contatos']['whatsapp'])} no WhatsApp, {inteiro(plano['contatos']['low_touch'])} por notificação ou "
        f"e-mail; custo de R$ {inteiro(plano['custo_total'])} por mês.\n\n"
        f"Onde o modelo erra: ordena pior em \"Chegando\" (AUC {n3(ch['auc'])}, contra {n3(tot['auc'])} no total), porque "
        f"quem acabou de chegar tem pouco histórico. E superestima o risco: prevê {br(sup_tot, 2)} vez as saídas reais "
        f"({br(sup_rua, 1)} em Rua · constante; {FIXOS['super_controle']} no controle da campanha de agosto e "
        f"{FIXOS['super_contatados']} em quem foi contatado). A ordem continua certa, então o corte usa a precisão medida, "
        "não a probabilidade.\n\n"
        "Limites: a validação de 31/07 entrou na escolha do tipo de modelo e do corte, então os números podem estar "
        f"otimistas; {inteiro(FIXOS['repetidos'])} das {inteiro(val['caminho_b'])} pessoas da validação ({pc(rep)}) já estavam "
        f"no treino, em outra data; {inteiro(FIXOS['alto_sem_motivo'])} dos {inteiro(lim020['no_30set'])} com score de 0,20 "
        f"ou mais em 30/09 ({pc(sem_motivo)}) não têm motivo de ação, e a mensagem sai só pelo segmento.\n\n"
        "Próximos passos: medir numa foto posterior a 30/09, nunca usada; recalibrar a probabilidade antes de usá-la no ROI; "
        "medir o efeito do contato com grupo de controle; revisar uma amostra das mensagens da GenAI antes de enviar em escala.")
    linhas = [["Na validação de 31/07", "Contatados", "Iam sair", "Precisão", "Recall", "Acurácia"]]
    nomes = {0: "Score ≥ 0,20 · WhatsApp", 1: "Score ≥ 0,10 · + notificação", 2: "Ninguém contatado"}
    for i, r in enumerate(matriz):
        linhas.append([[(nomes[i], {"negrito": True})], inteiro(float(r["contatados"])), inteiro(float(r["vp"])),
                       pc(float(r["precisao"]), 1) if r["precisao"] else "—", pc(float(r["recall"])), pc(float(r["acuracia"]), 1)])
    yfim = tabela(s, 0.6, 1.65, [2.9, 1.2, 1.0, 1.0, 0.85, 1.0], linhas, tam=13, cab_tam=12.5, alt=0.5)
    texto(s, 0.6, yfim + 0.15, 7.95, 2.6, [
        [("Precisão × recall: ", {"negrito": True}),
         (f"em 0,20, 1 em cada 5 contatados ia sair; em 0,10, achamos {pc(rm)} de quem sai, com precisão de {pc(pm, 1)}. "
          "O WhatsApp, mais caro e limitado, fica com o risco mais alto.", {})],
        [("A acurácia engana: ", {"negrito": True}),
         (f"não contatar ninguém acerta {pc(float(ninguem['acuracia']), 1)}, sem achar ninguém.", {})],
        [("Onde erra: ", {"negrito": True}),
         (f"ordena pior em \"Chegando\" (AUC {n3(ch['auc'])}) e prevê {br(sup_tot, 2)} vez as saídas reais.", {})]],
        tam=13, espaco=8)
    caixa(s, 8.85, 1.65, 3.9, 4.55)
    texto(s, 9.05, 1.75, 3.55, 4.4, [
        [("Limites", {"negrito": True, "tam": 14})],
        [("Validação usada na escolha: ", {"negrito": True}), ("31/07 escolheu o tipo de modelo e o corte.", {})],
        [("Período novo, pessoas não: ", {"negrito": True}), (f"{pc(rep)} da validação já estava no treino.", {})],
        [("Risco sem motivo: ", {"negrito": True}), (f"{pc(sem_motivo)} do risco alto não tem motivo de ação.", {})],
        [("Superestima: ", {"negrito": True}), (f"{br(sup_tot, 2)} vez no total; {br(sup_rua, 1)} em Rua · constante.", {})],
        [("AUC por plano: ", {"negrito": True}), (f"mensal {FIXOS['auc_mensal']}, anual {FIXOS['auc_anual']}.", {})]],
        tam=12.5, espaco=7)
    faixa(s, 0.6, 6.35, 12.15, 0.03, TINTA)
    texto(s, 0.6, 6.45, 12.15, 0.45, [[("Próximos passos: ", {"negrito": True}),
          ("medir numa foto nunca usada · recalibrar a probabilidade · medir o contato com grupo de controle · "
           "revisar as mensagens da GenAI.", {})]], tam=12.5)

    # ------------------------------------------------------------------ 4 · aplicação em lote com IA
    lote = ler_json(LOTE) if LOTE.exists() else None
    titulo_padrao = "O modelo e a GenAI rodam em lote sobre a base de 30/09: score, canal e mensagem para cada assinante"
    s = novo_slide(
        "Aplicação do modelo com IA em lote",
        (lote or {}).get("titulo_slide") or titulo_padrao,
        "saidas/lote/resumo_lote.json" if lote else
        "saidas/lote/resumo_lote.json, ainda não gerado (PR da aplicação em lote); fluxo: src/api.py, "
        "src/vitaliza/model.py e src/vitaliza/mensagem.py; decisoes.md (13/12)",
        "A última etapa aplica o modelo a toda a base de uma vez. Para cada assinante, o modelo dá o score; o corte escolhe "
        "o canal; e a GenAI escreve a mensagem a partir do segmento e dos motivos de ação daquela pessoa. Para o Google só "
        "vão segmento, faixa, motivos, plano e canal; nunca nome, idade, sexo nem o score. Sem chave ou com erro, sai um "
        "texto de reserva pelo motivo principal. Quem é de \"Sem treino no trimestre\" ou tem risco baixo não recebe "
        "mensagem. "
        + ("Os números do lote (combinações, chamadas e custo) estão no quadro." if lote else
           "PENDENTE: o número de combinações, de chamadas e o custo entram quando saidas/lote/resumo_lote.json for gerado."))
    passos = [("Base de 30/09", f"{inteiro(SEG['assinantes'])} pagantes e o segmento de cada um"),
              ("Modelo", "score de saída em 60 dias"),
              ("Corte", "WhatsApp ≥ 0,20; notificação de 0,10 a 0,20"),
              ("GenAI (Gemini)", "mensagem pelo segmento e pelos motivos"),
              ("Para o CRM", "quem recebe, por qual canal e com qual texto")]
    for i, (t, d) in enumerate(passos):
        x = 0.6 + i * 2.5
        caixa(s, x, 1.7, 2.15, 1.45)
        texto(s, x + 0.12, 1.78, 1.95, 1.35, [[(t, {"negrito": True, "tam": 14})], [(d, {"cor": TINTA_2})]], tam=12.5, espaco=3)
        if i < len(passos) - 1:
            seta(s, x + 2.18, 2.3, 0.28, 0.25)
    if lote is None:
        f = caixa(s, 0.6, 3.45, 12.15, 3.4, BRANCO)
        f.line.color.rgb = PENDENTE; f.line.width = Pt(2.5); f.line.dash_style = MSO_LINE.DASH
        texto(s, 0.6, 3.8, 12.15, 0.7, "PENDENTE", tam=40, negrito=True, cor=PENDENTE, alinhar=PP_ALIGN.CENTER)
        texto(s, 1.2, 4.7, 10.95, 1.9, [
            "O número de combinações enviadas à GenAI, o de chamadas e o custo entram aqui quando "
            "saidas/lote/resumo_lote.json for gerado pelo PR da aplicação em lote.",
            [("Nenhum número deste quadro foi estimado: o slide é refeito a partir do arquivo.", {"cor": TINTA_2})]],
            tam=15, alinhar=PP_ALIGN.CENTER, espaco=10)
    else:
        render_lote(s, lote)

    prs.save(SAIDA)
    gerar_notas(lote is None)
    print("gravado:", SAIDA.relative_to(RAIZ))
    print("gravado:", NOTAS_MD.relative_to(RAIZ))
    print("slide de lote:", "PENDENTE (sem saidas/lote/resumo_lote.json)" if lote is None else "com resumo_lote.json")



def render_lote(s, lote):
    """Quadro do lote a partir de resumo_lote.json: os números de primeiro nível viram cartões; listas de registros, tabela."""
    rot = lote.get("rotulos", {})
    nums = [(k, v) for k, v in lote.items() if isinstance(v, (int, float)) and not isinstance(v, bool)][:8]
    for i, (k, v) in enumerate(nums):
        x, y = 0.6 + (i % 4) * 3.07, 3.4 + (i // 4) * 1.15
        caixa(s, x, y, 2.92, 1.0)
        valor = inteiro(v) if float(v).is_integer() else br(v, 2)
        texto(s, x + 0.15, y + 0.08, 2.65, 0.9, [[(valor, {"tam": 22, "negrito": True})],
                                                  [(rot.get(k, k.replace("_", " ")), {"tam": 12, "cor": TINTA_2})]], espaco=0)
    listas = [(k, v) for k, v in lote.items() if isinstance(v, list) and v and isinstance(v[0], dict)]
    if listas:
        k, regs = listas[0]
        cols = list(regs[0].keys())[:6]
        y0 = 3.4 + 1.15 * ((len(nums) + 3) // 4)
        linhas = [cols] + [[(inteiro(r[c]) if isinstance(r[c], (int, float)) and float(r[c]).is_integer() else
                             br(r[c], 2) if isinstance(r[c], float) else str(r[c])) for c in cols] for r in regs[:6]]
        tabela(s, 0.6, y0, [12.15 / len(cols)] * len(cols), linhas, tam=12, cab_tam=12, alt=min(0.4, (6.85 - y0) / len(linhas)))


def gerar_notas(pendente):
    out = ["# Apresentação executiva de Tecnologia · texto de apoio", "",
           f"Semana 10 · {GRUPO} · {DATA}  ", " · ".join(INTEGRANTES), "",
           "> Gerado por `src/entrega/apresentacao_tecnologia.py`, junto com "
           "`saidas/entrega_semana10/Vitaliza_G10_Tecnologia.pptx`. Cada seção é um slide: o título é a mensagem, e o texto "
           "é a nota do apresentador (a mesma que está no PowerPoint). Detalhes e números: `docs/modelo.md`, `decisoes.md` "
           "e os documentos de preparação, exploração, segmentação e caracterização em `docs/`.", ""]
    if pendente:
        out += ["> **Pendente:** o slide 4 (aplicação em lote) espera `saidas/lote/resumo_lote.json`; até lá, ele mostra a "
                "marca PENDENTE e nenhum número do lote.", ""]
    for n, etapa, titulo, notas, fonte in NOTAS:
        out += [f"## {n}. {etapa}", "", f"**{titulo}**", "", notas, "", f"*Fonte: {fonte}*", ""]
    NOTAS_MD.write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
