r"""Apresentação executiva de Tecnologia da semana 10: a história do projeto em 4 slides, com notas do apresentador.

Uso (na raiz, depois de src/build_modelo.py e src/build_corte.py):
    .venv\Scripts\python src\entrega\apresentacao_tecnologia.py
Grava saidas/entrega_semana10/Vitaliza_G10_Tecnologia.pptx, o gráfico do slide 2
(saidas/entrega_semana10/auc_modelos.png, com letra de 12 pt) e o texto de apoio docs/resumo_executivo_tecnologia.md,
com as notas de cada slide (o que não cabe nos slides fica nas notas). Letra mínima de 12 pt no corpo. O PDF sai pelo PowerPoint. Mesmo estilo de src/entrega/apresentacao_negocios.py.

A história é a pedida na aula de 17/12 ("as três páginas viram uma apresentação executiva em slides"):
(1) do negócio aos segmentos: negócio e dados, preparação, exploração e K-Means; (2) o modelo de churn; (3) fechamento:
corte, onde o modelo erra e os limites conhecidos; (4) aplicação em lote com IA.

Os números vêm dos arquivos, sem recalcular nada:
- saidas/entrega_final/numeros_entrega.json (conferência com o enunciado)
- saidas/recontagem_treinos/recontagem_treinos.json, saidas/graficos_eda/numeros_eda.json,
  saidas/graficos_segmentacao/segmentacao.json
- saidas/graficos_modelo/comparacao_modelos.csv, variaveis_modelo.csv, corte.json, corte_matriz_confusao_metricas.csv,
  corte_erros_por_segmento.csv; saidas/modelo/logistica_enxuta.json
- saidas/lote/resumo_lote.json (aplicação em lote, src/build_lote.py); o exemplo de mensagem do slide 4 é a combinação
  C013 de saidas/lote/mensagens_por_combinacao.csv (conferido contra o CSV quando ele está na pasta)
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
EXEMPLO_CSV = S / "lote" / "mensagens_por_combinacao.csv"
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

EXEMPLO = {  # saidas/lote/mensagens_por_combinacao.csv, combinação C013 (PR #17)
    "combinacao": "C013", "pessoas": 200,
    "descricao": "Rua · constante · risco alto · WhatsApp · postou que cumpriu a meta · mensal",
    "mensagem": "Parabéns por bater sua meta recente e, para manter esse ritmo, abre o Vitaliza e define qual vai ser o seu próximo grande objetivo de treino.",
}

TINTA, TINTA_2, BRANCO, CARTAO = (RGBColor(0x19, 0x19, 0x19), RGBColor(0x66, 0x66, 0x66),
                                  RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xF4, 0xF4, 0xF2))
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
NEG = ler_json(S / "negocios" / "numeros_negocios.json")   # divisão do WhatsApp do plano de Negócios (300 A, 1.200 B)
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
    nb = NEG["caminho_b"]["contatos"]   # capacidade do mês na divisão de Negócios
    assert NEG["caminho_b"]["corte_original"] == plano["contatos"]
    assert nb["whatsapp"] + NEG["caminho_a"]["vagas_whatsapp_mes"] == plano["contatos"]["whatsapp"]
    assert abs(NEG["caminho_b"]["precisao_alto"] - pa) < 1e-3 and abs(NEG["caminho_b"]["auc"] - auc_val) < 1e-4

    # ------------------------------------------------------------------ 1 · do negócio aos segmentos
    s = novo_slide(
        "Do negócio aos segmentos",
        f"O churn subiu de {br(c25)}% para {br(c26)}% ao mês: para saber quem sai em 60 dias, partimos de como os "
        f"{inteiro(SEG['assinantes'])} pagantes treinam",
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
    texto(s, 0.75, yfim + 0.1, 12.0, 0.4, "Quatro jeitos de treinar, mais quem não treina (medianas). \"Sem treino no trimestre\" é definido antes do "
          "K-Means; saída, valor e plano não formam os grupos.", tam=12, cor=TINTA_2)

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
        f"(AUC {n3(auc_val)}) e é a mais simples de explicar",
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
        "AUC menor que 0,01 é empate, e no empate fica o mais explicável. Logística, rede neural e XGBoost empatam. A "
        "árvore podada e o XGBoost com SHAP também explicam o risco, mas a logística é a mais simples de explicar: um peso "
        f"por informação, que vira o motivo da mensagem. Sobreajuste (AUC do treino menos a da validação): {dist}. Uma árvore sem "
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
        f"Score de 0,20 ou mais vai para o WhatsApp e acha {pc(ra)} de quem sai; como o modelo superestima o risco, o corte "
        "usa a precisão medida",
        "corte.json e corte_matriz_confusao_metricas.csv (validação de 31/07, sem \"Sem treino\"); "
        "divisão do WhatsApp: numeros_negocios.json; docs/modelo.md (seções 9.2, 10 e 14); decisoes.md (13 e 15/12)",
        "O modelo dá uma probabilidade; a Vitaliza precisa de uma regra. Score de 0,20 ou mais vai para o WhatsApp "
        f"(atendimento humano só a partir de 0,70, como teste com grupo de controle); de 0,10 a 0,20, notificação ou e-mail; abaixo de 0,10, nenhum contato. Quem não treinou no trimestre "
        "nunca é contatado. Precisão e recall puxam para lados opostos: em 0,20, de cada 5 contatados 1 ia sair "
        f"({pc(pa, 1)}) e achamos {pc(ra)} de quem sai; em 0,10, achamos {pc(rm)}, mas só {pc(pm, 1)} dos contatados iam sair. "
        "O equilíbrio vem do custo de cada canal. A acurácia engana: dizer que ninguém sai acerta "
        f"{pc(float(ninguem['acuracia']), 1)} sem achar ninguém. A precisão média do modelo (AUC-PR {n3(mt['auc_pr'])}) é "
        f"{br(mt['ganho_auc_pr'])} vezes a do acaso.\n\n"
        f"Capacidade do mês, pela divisão do plano de Negócios: das {inteiro(plano['contatos']['whatsapp'])} vagas de WhatsApp, "
        f"{inteiro(NEG['caminho_a']['vagas_whatsapp_mes'])} vão para o Caminho A e {inteiro(nb['whatsapp'])} para o modelo. Em "
        f"30/09: {inteiro(nb['cs'])} no atendimento humano, {inteiro(nb['whatsapp'])} no WhatsApp e {inteiro(nb['low_touch'])} por "
        f"notificação ou e-mail; custo do Caminho B de R$ {inteiro(NEG['roi']['base']['B']['custo'])} por mês. O corte antes da "
        f"divisão com o Caminho A dava {inteiro(plano['contatos']['whatsapp'])} no WhatsApp, {inteiro(plano['contatos']['low_touch'])} "
        f"por notificação e R$ {inteiro(plano['custo_total'])}. A precisão de {pc(pa, 1)} é a da validação com o corte de 0,20 "
        f"e a capacidade inteira; com as {inteiro(nb['whatsapp'])} vagas de Negócios, que ficam com o topo do score, ela é "
        f"{pc(NEG['caminho_b']['precisao_validacao']['whatsapp'], 1)}.\n\n"
        f"Onde o modelo erra: ordena pior em \"Chegando\" (AUC {n3(ch['auc'])}, contra {n3(tot['auc'])} no total), porque "
        f"quem acabou de chegar tem pouco histórico. E superestima o risco: prevê {br(sup_tot, 2)} vez as saídas reais "
        f"({br(sup_rua, 1)} em Rua · constante; {FIXOS['super_controle']} no controle da campanha de agosto e "
        f"{FIXOS['super_contatados']} em quem foi contatado). A ordem continua certa, então o corte usa a precisão medida, "
        "não a probabilidade.\n\n"
        "Limites conhecidos, cada um com o seu controle: a validação de 31/07 entrou na escolha do tipo de modelo e do "
        "corte, então a AUC pode estar um pouco otimista; "
        f"{inteiro(FIXOS['repetidos'])} das {inteiro(val['caminho_b'])} pessoas da validação ({pc(rep)}) já estavam no treino, "
        "em outra data, então a validação mede um período novo, e não pessoas novas; o modelo superestima o risco "
        f"({br(sup_tot, 2)} vez), por isso o corte usa a precisão medida, e não a probabilidade; e "
        f"{inteiro(FIXOS['alto_sem_motivo'])} dos {inteiro(lim020['no_30set'])} com score de 0,20 ou mais em 30/09 "
        f"({pc(sem_motivo)}) não têm motivo de ação, então a mensagem dessas pessoas é escrita pelo segmento.")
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
         (f"ordena pior em \"Chegando\" (AUC {n3(ch['auc'])}) e prevê {br(sup_tot, 2)} vez as saídas reais.", {})],
        [("Em 30/09, com a divisão de Negócios: ", {"negrito": True}),
         (f"{inteiro(nb['cs'])} no CS · {inteiro(nb['whatsapp'])} no WhatsApp (+{inteiro(NEG['caminho_a']['vagas_whatsapp_mes'])} "
          f"do Caminho A) · {inteiro(nb['low_touch'])} por notificação; custo do Caminho B de "
          f"R$\u00a0{inteiro(NEG['roi']['base']['B']['custo'])} por mês.", {})]],
        tam=13, espaco=8)
    caixa(s, 8.85, 1.65, 3.9, 3.3)
    texto(s, 9.05, 1.75, 3.55, 3.7, [
        [("Limites conhecidos", {"negrito": True, "tam": 14})],
        [("Validação na escolha: ", {"negrito": True}),
         ("31/07 entrou na escolha do modelo e do corte, então a AUC pode estar um pouco otimista.", {})],
        [("Período novo: ", {"negrito": True}), (f"{pc(rep)} da validação já estava no treino, em outra data.", {})],
        [("Superestima o risco ", {"negrito": True}),
         (f"({br(sup_tot, 2)} vez): por isso o corte usa a precisão medida, e não a probabilidade.", {})],
        [("Risco sem motivo: ", {"negrito": True}),
         (f"{pc(sem_motivo)} do risco alto não tem motivo de ação; a mensagem sai pelo segmento.", {})]],
        tam=12.5, espaco=7)

    # ------------------------------------------------------------------ 4 · aplicação em lote com IA
    L = ler_json(LOTE)
    ct, sm, cu = L["contatos"], L["sem_mensagem"], L["custo"]
    assert sum(ct.values()) == L["contatadas"] == L["chamadas_se_uma_por_pessoa"] == L["pessoas_com_texto_gemini"]
    assert L["contatadas"] + sum(sm.values()) == L["pessoas"] == SEG["assinantes"]
    assert L["mensagens_gemini"] == L["combinacoes"] == L["conferencia_automatica"]["textos_aprovados"]
    assert L["mensagens_reserva"] == 0 and sum(L["combinacoes_por_canal"].values()) == L["combinacoes"]
    assert sm["nao_contatar"] == plano["nao_contatar"] and sm["sem_contato"] == plano["sem_contato"]
    assert (ct["cs"], ct["whatsapp"], ct["low_touch"]) == (nb["cs"], nb["whatsapp"], nb["low_touch"])
    assert ct["caminho_a_whatsapp"] == NEG["caminho_a"]["vagas_whatsapp_mes"]
    if EXEMPLO_CSV.exists():   # o texto do exemplo é o do CSV do lote, quando ele está na branch
        ex = next(r for r in ler_csv(EXEMPLO_CSV) if r["combinacao"] == EXEMPLO["combinacao"])
        assert ex["mensagem"] == EXEMPLO["mensagem"] and int(ex["pessoas"]) == EXEMPLO["pessoas"]
    reducao = 1 - L["combinacoes"] / L["chamadas_se_uma_por_pessoa"]
    assert abs(reducao - L["reducao_chamadas"]) < 1e-4
    rs = lambda v: "R$\u00a0" + br(v, 2)   # noqa: E731
    s = novo_slide(
        "Aplicação do modelo com IA em lote",
        f"Em lote, {L['combinacoes']} mensagens do Gemini cobrem as {inteiro(L['contatadas'])} pessoas contatadas em 30/09, "
        f"a {rs(cu['plano_pago_por_combinacao']['reais'])} por mês no plano pago",
        "saidas/lote/resumo_lote.json e mensagens_por_combinacao.csv (src/build_lote.py, PR #17); preço do Gemini: "
        "aistudio.google.com/docs/pricing, consultado em 13/12/2026, câmbio de R$ 5,50; decisoes.md (13/12)",
        f"A última etapa aplica o modelo a toda a base de 30/09 de uma vez: {inteiro(L['pessoas'])} pessoas. Cada uma recebe o "
        "score e, pelo corte, um canal. Com a capacidade do plano de Negócios, são "
        f"{inteiro(L['contatadas'])} contatadas: {inteiro(ct['caminho_a_whatsapp'])} do Caminho A por WhatsApp, "
        f"{inteiro(ct['cs'])} no atendimento humano, {inteiro(ct['whatsapp'])} no WhatsApp e {inteiro(ct['low_touch'])} por "
        f"notificação. Não recebem mensagem {inteiro(sm['nao_contatar'])} de \"Sem treino no trimestre\", {inteiro(sm['sem_contato'])} "
        f"com risco baixo e {inteiro(sm['caminho_a_proximo_mes'] + sm['caminho_a_nao_contatar'])} do Caminho A sem cobrança neste "
        "mês ou que não devem ser contatados.\n\n"
        "A GenAI não escreve uma mensagem por pessoa, mas uma por combinação de caminho, segmento, faixa, canal, motivos de "
        f"ação e plano: são {L['combinacoes']} combinações, e as {inteiro(L['contatadas'])} pessoas recebem o texto da sua. Isso "
        f"reduz as chamadas ao Gemini em {pc(reducao, 1)} ({L['combinacoes']} contra {inteiro(L['chamadas_se_uma_por_pessoa'])}). "
        f"No plano gratuito o custo é R$ 0; no pago, {rs(cu['plano_pago_por_combinacao']['reais'])} por mês, contra "
        f"{rs(cu['plano_pago_uma_por_pessoa']['reais'])} se fosse uma chamada por pessoa. As {L['mensagens_gemini']} mensagens "
        f"vieram do Gemini ({L['modelo_genai']}) e passaram por uma conferência automática com "
        f"{len(L['conferencia_automatica']['regras'])} regras (por exemplo: não citar risco ou cancelamento, não prometer "
        "desconto fora do Caminho A, não inventar datas); nenhuma precisou do texto de reserva. Nesta rodada, as mensagens "
        "vieram do cache das gerações anteriores. Para o Google só vão segmento, faixa, motivos, plano e canal; nunca nome, "
        "idade, sexo nem o score.\n\n"
        f"Exemplo real ({EXEMPLO['combinacao']}): {EXEMPLO['descricao']}, {EXEMPLO['pessoas']} pessoas. Mensagem: "
        f"\"{EXEMPLO['mensagem']}\"")
    passos = [("Base de 30/09", f"{inteiro(L['pessoas'])} pagantes, cada um com o seu segmento"),
              ("Score", "regressão logística; o Caminho A vai direto para a oferta"),
              ("Canal", f"{inteiro(L['contatadas'])} contatadas; {inteiro(sum(sm.values()))} sem mensagem"),
              ("Combinação", f"{L['combinacoes']} grupos de segmento, faixa, canal, motivos e plano"),
              ("Mensagem", f"{L['mensagens_gemini']} textos do Gemini, conferidos por {len(L['conferencia_automatica']['regras'])} regras")]
    for i, (t, d) in enumerate(passos):
        x = 0.6 + i * 2.5
        caixa(s, x, 1.65, 2.15, 1.5)
        texto(s, x + 0.12, 1.73, 1.95, 1.4, [[(t, {"negrito": True, "tam": 14})], [(d, {"cor": TINTA_2})]], tam=12.5, espaco=3)
        if i < len(passos) - 1:
            seta(s, x + 2.18, 2.27, 0.28, 0.25)
    # escala e custo
    caixa(s, 0.6, 3.4, 5.9, 3.45)
    texto(s, 0.85, 3.5, 5.45, 3.3, [
        [("A escala", {"negrito": True, "tam": 14})],
        [(f"{L['combinacoes']}", {"tam": 40, "negrito": True, "cor": LARANJA}),
         ("  textos do Gemini, um por combinação", {"tam": 14, "negrito": True})],
        [(f"contra {inteiro(L['chamadas_se_uma_por_pessoa'])} chamadas se fosse uma por pessoa: {pc(reducao, 0)} a menos.", {})],
        [("Contatadas: ", {"negrito": True}),
         (f"{inteiro(ct['caminho_a_whatsapp'])} Caminho A · {inteiro(ct['cs'])} CS · {inteiro(ct['whatsapp'])} WhatsApp · "
          f"{inteiro(ct['low_touch'])} notificação.", {})],
        [("Custo por mês: ", {"negrito": True}),
         (f"R$ 0 no plano gratuito; {rs(cu['plano_pago_por_combinacao']['reais'])} no pago "
          f"({rs(cu['plano_pago_uma_por_pessoa']['reais'])} se fosse uma por pessoa).", {})]],
        tam=13, espaco=8)
    # exemplo real
    caixa(s, 6.75, 3.4, 6.0, 3.45)
    texto(s, 7.0, 3.5, 5.5, 3.3, [
        [("Uma mensagem real do lote", {"negrito": True, "tam": 14})],
        [(f"{EXEMPLO['descricao']} · {EXEMPLO['pessoas']} pessoas", {"cor": TINTA_2})],
        [(f"\"{EXEMPLO['mensagem']}\"", {"tam": 15})],
        [("No prompt: ", {"negrito": True}), ("segmento, faixa de risco (vem do score), motivos de ação, plano e canal; "
                                                  "nunca nome, idade, sexo nem o score.", {})],
        [("Origem: Gemini; aprovada na conferência automática.", {"cor": TINTA_2})]],
        tam=12.5, espaco=8)

    prs.save(SAIDA)
    gerar_notas()
    print("gravado:", SAIDA.relative_to(RAIZ))
    print("gravado:", NOTAS_MD.relative_to(RAIZ))



def gerar_notas():
    out = ["# Apresentação executiva de Tecnologia · texto de apoio", "",
           f"Semana 10 · {GRUPO} · {DATA}  ", " · ".join(INTEGRANTES), "",
           "> Gerado por `src/entrega/apresentacao_tecnologia.py`, junto com "
           "`saidas/entrega_semana10/Vitaliza_G10_Tecnologia.pptx`. Cada seção é um slide: o título é a mensagem, e o texto "
           "é a nota do apresentador (a mesma que está no PowerPoint). Detalhes e números: `docs/modelo.md`, `decisoes.md` "
           "e os documentos de preparação, exploração, segmentação e caracterização em `docs/`.", ""]
    for n, etapa, titulo, notas, fonte in NOTAS:
        out += [f"## {n}. {etapa}", "", f"**{titulo}**", "", notas, "", f"*Fonte: {fonte}*", ""]
    NOTAS_MD.write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
