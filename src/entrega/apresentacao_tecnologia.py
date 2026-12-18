r"""Apresentação executiva de Tecnologia da semana 10: a história do projeto em 10 slides, com notas do apresentador.

Uso (na raiz, depois de src/build_modelo.py e src/build_corte.py):
    .venv\Scripts\python src\entrega\apresentacao_tecnologia.py
Grava saidas/entrega_semana10/Vitaliza_G10_Tecnologia.pptx, o gráfico novo do slide 2
(saidas/entrega_semana10/treinos_por_relogio.png) e o texto de apoio docs/resumo_executivo_tecnologia.md, com as
notas de cada slide. O PDF sai pelo PowerPoint. Mesmo estilo de src/entrega/apresentacao_negocios.py.

A ordem é a pedida na aula de 17/12: negócio e dados → preparação → exploração → segmentação → modelo de churn →
fechamento → aplicação em lote com IA → próximos passos.

Os números vêm dos arquivos, sem recalcular nada:
- saidas/entrega_final/numeros_entrega.json (conferência com o enunciado)
- saidas/recontagem_treinos/recontagem_treinos.json, saidas/graficos_eda/numeros_eda.json,
  saidas/graficos_segmentacao/segmentacao.json
- saidas/graficos_modelo/comparacao_modelos.csv, variaveis_modelo.csv, corte.json, corte_matriz_confusao_metricas.csv,
  corte_erros_por_segmento.csv; saidas/modelo/logistica_enxuta.json
- saidas/lote/resumo_lote.json (aplicação em lote): enquanto não existir, o slide 9 sai com a marca PENDENTE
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
GRAF_RELOGIO = PASTA / "treinos_por_relogio.png"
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
    texto(s, 0.6, 0.3, 12.1, 0.3, f"{n} · {etapa}".upper(), tam=11, cor=TINTA_2, negrito=True)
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


def grafico_relogio():
    """Treinos por mês antes (só app) e depois (todas as origens), por relógio declarado, base de 31/07."""
    plt.rcParams.update({"font.family": ["Calibri", "Arial", "DejaVu Sans"], "font.size": 12, "text.color": "#191919",
                         "axes.edgecolor": "#bdbdbd", "xtick.color": "#191919", "ytick.color": "#666666",
                         "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
                         "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e6e6e6", "axes.axisbelow": True})
    nomes = [("garmin", "Garmin"), ("apple_watch", "Apple Watch"), ("nenhum", "Sem relógio")]
    fig, ax = plt.subplots(figsize=(4.6, 3.9), dpi=200)
    larg = 0.36
    for k, (campo, cor, rot) in enumerate([("antes", "#b5b5b5", "só app (antes)"), ("depois", "#257de0", "todas as origens (agora)")]):
        xs = [i + (k - 0.5) * (larg + 0.04) for i in range(3)]
        vals = [relogio[c][campo] for c, _ in nomes]
        ax.bar(xs, vals, larg, color=cor, label=rot, zorder=3)
        for x_, v in zip(xs, vals):
            ax.text(x_, v + 0.15, br(v), ha="center", va="bottom", fontsize=12, color="#191919")
    ax.set_xticks(range(3), [f"{n}\n{inteiro(relogio[c]['n'])} pessoas" for c, n in nomes])
    ax.set_ylabel("treinos por mês (mediana, mai–jul)", color="#666666")
    ax.set_ylim(0, 10.5)
    ax.legend(frameon=False, loc="upper left", fontsize=11, ncol=1)
    fig.tight_layout()
    fig.savefig(GRAF_RELOGIO); plt.close(fig)


def main():
    PASTA.mkdir(parents=True, exist_ok=True)
    grafico_relogio()
    integrantes = " · ".join(INTEGRANTES)

    # ------------------------------------------------------------------ 1 · negócio e dados
    c25, c26 = enun["churn médio mensal 2025 %"], enun["churn médio mensal jan-set/2026 %"]
    s = novo_slide(
        "Negócio e dados",
        f"O churn subiu de {br(c25)}% para {br(c26)}% ao mês; a pergunta é quem sai nos próximos 60 dias, "
        "e cada arquivo responde uma parte dela",
        "enunciado do case; série reconstruída e conferida em saidas/entrega_final/numeros_entrega.json; "
        "decisoes.md (07/11 e 08/12); docs/modelo.md, seção 1",
        f"Somos o {GRUPO}: {integrantes}. A Vitaliza perde mais assinantes em 2026 do que em 2025: o churn médio foi de "
        f"{br(c25)}% ao mês para {br(c26)}%. A pergunta de negócio é quem vai sair nos próximos 60 dias, a tempo de agir. "
        f"A data de corte é 30/09/2026: nada depois dela entra na análise. Primeiro reconstruímos a base e conferimos com o "
        f"enunciado: {len(ENUN)} números, todos sem diferença, incluindo os {inteiro(SEG['assinantes'])} pagantes de 30/09. "
        "A tabela liga cada pergunta do negócio ao arquivo que a responde e ao lugar em que ela entra. Um cuidado: o "
        "assinaturas.csv é um retrato de 01/10; a situação numa data vem do eventos_assinatura.csv.")
    texto(s, 0.6, 1.5, 12.1, 0.35, f"Vitaliza · {GRUPO} · Apresentação executiva de Tecnologia · {DATA} · {integrantes}",
          tam=11, cor=TINTA_2)
    tiles = [
        (inteiro(SEG["assinantes"]), "pagantes em 30/09/2026", f"{br(EDA['anual_pct'])}% no plano anual. É a base que recebe o score e os segmentos."),
        ("30/09/2026", "data de corte", "Nenhuma análise usa informação posterior. O último desfecho conhecido é o da foto de 31/07."),
        (f"{len(ENUN)} de {len(ENUN)}", "números do enunciado reconstruídos", "Ativos, perdas e churn por mês batem sem diferença: a base é a mesma da empresa."),
    ]
    for i, (num, rot, frase) in enumerate(tiles):
        caixa(s, 0.6, 2.0 + i * 1.6, 3.6, 1.45)
        texto(s, 0.8, 2.08 + i * 1.6, 3.25, 1.35, [[(num, {"tam": 26, "negrito": True})], [(rot, {"tam": 12, "negrito": True})],
                                                   [(frase, {"tam": 11, "cor": TINTA_2})]], espaco=1)
    linhas = [["O negócio precisa saber", "O dado que mostra", "Onde entra"],
              ["Quem saiu, e quando", "eventos_assinatura.csv: início, renovação desligada, fim (o histórico; o "
                                      "assinaturas.csv é só o retrato de 01/10)", "O rótulo do modelo e o Caminho A"],
              ["Como a pessoa treina", f"atividades.parquet: app, Garmin e Apple Health "
                                       f"({inteiro(REC['treinos']['depois_da_limpeza'])} treinos depois da limpeza)",
               "Os segmentos (K-Means) e o modelo"],
              ["Quem é e o que quer", "usuarios.csv e onboarding.csv: cadastro, objetivo, nível, dias pretendidos",
               "Descrever os segmentos; idade e sexo ficam fora do modelo"],
              ["O que postou", "feed_posts.csv: meta cumprida, mudança de vida (60 dias antes da foto)", "Motivos de ação do modelo"],
              ["Se a cobrança falhou", f"pagamentos.csv ({inteiro(FIXOS['pagamentos_depois'])} cobranças sem as cópias)",
               "Carência no modelo; receita"],
              ["Se o contato funciona", f"campanha_ago26.csv ({inteiro(FIXOS['campanha_sorteados'])} sorteados em 10/08)",
               "A regra de não contatar \"Sem treino\""]]
    tabela(s, 4.45, 2.0, [2.05, 4.0, 2.25], linhas, tam=11.5, cab_tam=11,
           altura_linha=[0.4, 0.78, 0.62, 0.62, 0.62, 0.55, 0.62])
    texto(s, 4.45, 6.35, 8.3, 0.5, [[("A ponte: ", {"negrito": True}),
          ("o modelo tira uma foto dos pagantes numa data e olha quem saiu nos 60 dias seguintes, como a Vitaliza usará na prática.", {})]],
          tam=12)

    # ------------------------------------------------------------------ 2 · preparação
    s = novo_slide(
        "Preparação dos dados",
        "A limpeza mudou os números: contar os treinos do relógio tirou "
        f"{inteiro(camada['viraram_ativos'])} anuais do grupo de pouco uso",
        "decisoes.md (07/11 e 08/12), com motivo, critério e linhas; docs/preparacao.md, seções 1 a 3; "
        "saidas/recontagem_treinos/recontagem_treinos.json",
        "Cada decisão de limpeza está no decisoes.md com motivo, critério e número de linhas. Mostramos as que mudaram "
        "números. A maior: até a semana 5, a frequência de treino vinha do uso_mensal, que só conta os treinos do app. "
        f"Quem treina com Garmin aparecia com {br(relogio['garmin']['antes'])} treino por mês; contando o relógio, "
        f"{br(relogio['garmin']['depois'])}. Com isso, o grupo de anuais com pouco uso caiu de {inteiro(camada['pouco_uso_antes'])} "
        f"para {inteiro(camada['pouco_uso_depois'])}. Para contar o relógio sem contar duas vezes, juntamos as cópias "
        "relógio + app e corrigimos o fuso do Garmin. Também tiramos cobranças duplicadas, contas internas e idades "
        "impossíveis. Quem não treinou no trimestre fica com vazio, não com zero.")
    figura(s, GRAF_RELOGIO, 0.5, 1.65, h=4.2)
    texto(s, 0.6, 5.95, 4.8, 0.9, f"Base de 31/07. Sem relógio, nada muda ({br(relogio['nenhum']['antes'])} → "
          f"{br(relogio['nenhum']['depois'])}): a correção só alcança quem usa relógio.", tam=11, cor=TINTA_2)
    linhas = [["Decisão", "Critério", "Linhas afetadas", "O que mudou"],
              ["Contar os treinos de todas as origens", "app + Garmin + Apple Health", "toda a base",
               f"anual com pouco uso: {inteiro(camada['pouco_uso_antes'])} → {inteiro(camada['pouco_uso_depois'])}"],
              ["Juntar cópias relógio + app", "mesmo tipo, início ≤ 2 min, duração ≤ 1 min", f"{inteiro(FIXOS['copias_removidas'])} removidas",
               f"{inteiro(FIXOS['treinos_antes_limpeza'])} → {inteiro(FIXOS['treinos_antes_limpeza'] - FIXOS['copias_removidas'])} treinos"],
              ["Juntar registros repetidos", "mesmo critério, qualquer origem", f"{inteiro(REC['treinos']['repetidos_juntados'])} removidas",
               f"→ {inteiro(REC['treinos']['depois_da_limpeza'])} treinos"],
              ["Fuso do Garmin (UTC → Brasília)", "origem = garmin; −3h", f"{inteiro(FIXOS['garmin_fuso'])} corrigidas",
               "horários iguais nas três origens"],
              ["Cobranças duplicadas", "tudo igual menos o id", f"{inteiro(FIXOS['pagamentos_dup'])} removidas",
               f"{inteiro(FIXOS['pagamentos_antes'])} → {inteiro(FIXOS['pagamentos_depois'])}: receita sem inflar"],
              ["Contas da própria empresa", "aquisição \"interno\"", f"{inteiro(FIXOS['contas_internas'])} excluídas",
               f"ativos batem com o enunciado ({inteiro(SEG['assinantes'])})"],
              ["Idade impossível vira vazia", "fora de 0 a 100 anos", f"{inteiro(FIXOS['idade_impossivel'])} marcadas",
               f"{inteiro(FIXOS['idade_vazia'])} vazias ({br(100 * FIXOS['idade_vazia'] / SEG['assinantes'])}%), sem remover ninguém"],
              ["Sem treino no trimestre: vazio, não zero", "nenhum treino de jul a set", f"{inteiro(SEG['sem_treino'])} marcados",
               "não se misturam a quem treina em vídeo"]]
    tabela(s, 5.45, 1.65, [2.3, 1.9, 1.4, 1.7], linhas, tam=10.5, cab_tam=10.5,
           altura_linha=[0.36] + [0.58] * 8)

    # ------------------------------------------------------------------ 3 · exploração
    s = novo_slide(
        "Análise exploratória",
        "Há dois jeitos de treinar, rua e vídeo, e um grupo que não treina: a exploração definiu o que entra no K-Means",
        "docs/exploracao.md (seções 2 e 4); saidas/graficos_eda/07_ar_livre_e_sem_treino.png e numeros_eda.json "
        "(base de 30/09, sem saída nem valor)",
        "A exploração foi feita sem olhar quem saiu nem quanto paga: ela descreve os assinantes e escolhe as variáveis. "
        f"Três achados levam ao K-Means e ao modelo. Primeiro, o % de treinos ao ar livre não tem meio: {br(EDA['ar_livre_ate20_pct'], 0)}% "
        f"treinam até 20% ao ar livre e {br(EDA['ar_livre_60mais_pct'], 0)}%, 60% ou mais. É uma boa variável para separar "
        f"perfis. Segundo, {inteiro(EDA['sem_treino'])} assinantes não treinaram de julho a setembro, quase todos anuais: "
        "para eles o % ao ar livre não existe, então viram um grupo à parte. Terceiro, o plano: entre quem treina 4 vezes "
        "ou mais por mês, anual e mensal treinam igual. O plano fica fora do K-Means, mas volta no modelo, porque "
        "o mensal decide todo mês se continua.")
    figura(s, S / "graficos_eda" / "07_ar_livre_e_sem_treino.png", 0.6, 1.6, w=12.1)
    achados = [
        ("Rua ou vídeo", f"{br(EDA['ar_livre_ate20_pct'], 0)}% treinam até 20% ao ar livre; {br(EDA['ar_livre_60mais_pct'], 0)}%, 60% ou mais.",
         "→ % ao ar livre entra no K-Means."),
        ("Quem não treina", f"{inteiro(EDA['sem_treino'])} sem treino de jul a set; {inteiro(EDA['sem_treino_por_plano']['anual'])} são anuais.",
         "→ segmento à parte, antes do K-Means."),
        ("O plano", f"{br(EDA['menos_de_2_treinos_pct_plano']['anual'], 0)}% dos anuais treinam menos de 2 vezes por mês, contra "
                    f"{br(EDA['menos_de_2_treinos_pct_plano']['mensal'], 0)}% dos mensais; com 4 ou mais, a mediana é a mesma "
                    f"({br(EDA['treinos_mes_mediana_plano_4mais']['anual'])} × {br(EDA['treinos_mes_mediana_plano_4mais']['mensal'])}).",
         "→ fora do K-Means; no modelo, é contexto."),
    ]
    for i, (t, d, c) in enumerate(achados):
        x = 0.6 + i * 4.1
        caixa(s, x, 5.0, 3.95, 1.5)
        texto(s, x + 0.2, 5.08, 3.6, 1.4, [[(t, {"negrito": True, "tam": 14})], [(d, {})], [(c, {"negrito": True})]], tam=12, espaco=3)

    # ------------------------------------------------------------------ 4 · segmentação
    s = novo_slide(
        "Modelo de segmentação",
        "O K-Means com três variáveis de comportamento forma quatro segmentos estáveis, mais quem não treinou",
        "docs/segmentacao.md (seções 1 a 3); decisoes.md (08/12); saidas/graficos_segmentacao/02_segmentos.png e segmentacao.json",
        "Os segmentos saem do K-Means com três variáveis de comportamento: treinos por mês, com raiz quadrada; % ao ar "
        "livre; e meses de casa, com log. Todas padronizadas. Ficam fora a saída e o valor, porque os grupos se formam "
        "sem saber quem saiu, e o plano, que dividia os grupos sozinho na semana 5. Escolhemos k = 4: só de 3 a 5 os "
        f"grupos se repetem em qualquer subamostra; dentro dessa faixa, o 4 tem a maior silhueta ({n3(k4['silhueta'])}) e é "
        "o menor k que separa quem quase parou de quem está chegando, que pedem ações diferentes. Os nomes saem do perfil "
        "mediano de cada grupo.")
    figura(s, S / "graficos_segmentacao" / "02_segmentos.png", 0.6, 1.55, w=12.1)
    caixa(s, 0.6, 6.05, 5.9, 0.75)
    texto(s, 0.8, 6.11, 5.55, 0.75, [[("Por que essas variáveis: ", {"negrito": True}),
          ("dizem como a pessoa usa o app. Saída e valor ficam fora (leitura depois); o plano também, porque diz "
           "quando agir, não quem é.", {})]], tam=11.5)
    caixa(s, 6.75, 6.05, 5.95, 0.75)
    texto(s, 6.95, 6.11, 5.6, 0.75, [[("Por que k = 4: ", {"negrito": True}),
          (f"estável (ARI {n3(k4['estabilidade_ari'])}), maior silhueta da faixa estável ({n3(k4['silhueta'])}) e o menor k que "
           "separa quem quase parou de quem está chegando.", {})]], tam=11.5)

    # ------------------------------------------------------------------ 5 · modelo de churn
    mods = [("Regressão logística", "Logística"), ("Rede neural", "Rede neural"), ("XGBoost", "XGBoost"),
            ("Random Forest", "Random Forest"), ("Árvore de decisão", "Árvore podada")]
    sem_lim = modelos[(ENX, "Árvore sem limite (exemplo de sobreajuste)")]
    comp_xgb = modelos[("completa (42)", "XGBoost")]
    s = novo_slide(
        "Análise preditiva do churn",
        f"Treinada em 31/05 e medida em 31/07, a regressão logística empata com os modelos complexos (AUC {n3(auc_val)}) "
        "e é a única que explica cada cliente",
        "docs/modelo.md (seções 2, 6 e 8); decisoes.md (12/12 e 15/12); saidas/graficos_modelo/comparacao_modelos.csv "
        "e explicabilidade_desempenho.png",
        "O modelo responde: qual a chance de o assinante sair nos 60 dias seguintes à foto? Treinamos no passado e "
        f"medimos no futuro: treino na foto de 31/05, com {inteiro(FIXOS['treino_n'])} pessoas; validação na de 31/07, a última "
        f"com desfecho conhecido. Quem já desligou a renovação ({FIXOS['caminho_a_saem']} saem) não passa pelo modelo: vai "
        f"para uma regra, o Caminho A. Com essa variável a AUC iria a {FIXOS['auc_com_renovacao']}, mas o modelo só leria uma "
        "decisão tomada. Comparamos os 5 modelos vistos em aula, com as mesmas 10 variáveis, e fixamos a regra antes "
        "de medir: diferença de AUC menor que 0,01 é empate, e no empate fica o mais explicável. Logística, rede neural "
        "e XGBoost empatam; só a logística dá um peso por informação. Um limite: o tipo de modelo e o corte foram "
        f"escolhidos olhando 31/07, e {pc(FIXOS['repetidos'] / val['caminho_b'])} das pessoas da validação já estavam no "
        "treino, em outra data.")
    # linha do tempo das fotos
    fotos = [("31/05/2026", "Treino", f"{inteiro(FIXOS['treino_n'])} pessoas · {br(FIXOS['treino_taxa'])}% saíram",
              "variáveis e ajustes escolhidos aqui", AZUL),
             ("31/07/2026", "Validação", f"{inteiro(val['caminho_b'])} pessoas · {pc(val['taxa'], 1)} saíram",
              "mede o modelo; escolhe o tipo e o corte", LARANJA),
             ("30/09/2026", "Score", f"{inteiro(seg_score['Total']['caminho_b'])} recebem score · "
                                     f"{inteiro(corte['fotos']['score_caminho_a'])} no Caminho A", "ainda sem desfecho", TINTA_2)]
    texto(s, 0.6, 1.65, 5.4, 0.3, "Três fotos no tempo (sem quem já desligou a renovação)", tam=12, negrito=True)
    for i, (d, papel, n_, obs, cor) in enumerate(fotos):
        y = 2.05 + i * 0.95
        faixa(s, 0.6, y, 0.09, 0.82, cor)
        texto(s, 0.85, y, 5.2, 0.85, [[(f"{d} · {papel}", {"negrito": True, "tam": 13})], [(n_, {})],
                                        [(obs, {"cor": TINTA_2, "tam": 11})]], tam=12, espaco=0)
    caixa(s, 0.6, 4.95, 5.45, 1.7)
    dist = " · ".join(f"{nome} {n3(float(modelos[(ENX, m)]['treino_menos_validacao']))}" for m, nome in mods)
    texto(s, 0.8, 5.02, 5.1, 1.8, [
        [("Regra fixada antes de medir: ", {"negrito": True}),
         ("diferença de AUC < 0,01 é empate; no empate, fica o mais explicável.", {})],
        [("Sobreajuste (treino − validação): ", {"negrito": True}), (dist + ". ", {}),
         (f"Uma árvore sem limite tira {n3(float(sem_lim['auc_treino']))} no treino e {n3(float(sem_lim['auc_validacao']))} na validação.", {})],
        [("Menos é mais: ", {"negrito": True}),
         (f"com as {FIXOS['candidatas']} candidatas, o melhor (XGBoost) tira {n3(float(comp_xgb['auc_validacao']))}: empate.", {})]],
        tam=11, espaco=3)
    figura(s, GM / "explicabilidade_desempenho.png", 6.35, 1.6, w=6.4)
    texto(s, 6.35, 5.55, 6.4, 1.3, [
        [("AUC na validação de 31/07: ", {"negrito": True}),
         (" · ".join(f"{nome} {n3(float(modelos[(ENX, m)]['auc_validacao']))}" for m, nome in mods) + ".", {})],
        [("0,5 é sortear; 1 é acertar sempre.", {"cor": TINTA_2})]], tam=11.5, espaco=3)

    # ------------------------------------------------------------------ 6 · as 10 variáveis
    LINHAS_VAR = [
        ("mensal", "Plano mensal", "contexto", "Decide todo mês se continua; o anual, só na renovação"),
        ("anual_na_janela", "Anual com renovação em 60 dias", "contexto", "A renovação é o único momento em que o anual sai"),
        ("carencia_60d", "Cobrança falhou (carência)", "ação", "Os 22 casos do treino saíram: avisar para atualizar o pagamento"),
        ("tempo_casa_d", "Tempo de casa", "contexto", "Quem está há mais tempo já criou o hábito"),
        ("dias_desde_treino", "Dias sem treinar", "ação", "Parar de treinar é o primeiro sinal de que o app perdeu valor"),
        ("ar_livre_share", "% de treinos ao ar livre", "contexto", "Depende de GPS e clima e tem alternativas grátis"),
        ("android", "Usa Android", "contexto", "Toda falha de GPS é de Android"),
        ("post_meta_cumprida", "Postou que cumpriu a meta", "ação", "Ficou sem próximo objetivo: propor a próxima meta"),
        ("post_vida_mudou", "Postou mudança de vida", "ação", "Rotina nova: treinos curtos ou pausa"),
        ("obj_evento_com_data", "Objetivo com data no cadastro", "contexto", "A data (prova, festa) passou: propor a próxima"),
    ]
    assert {v for v, *_ in LINHAS_VAR} == set(salvo["variaveis"])
    assert {v for v, _, papel, _ in LINHAS_VAR if papel == "ação"} == set(salvo["motivo_de_acao"])
    n_acao = len(salvo["motivo_de_acao"])
    s = novo_slide(
        "Análise preditiva do churn · as variáveis",
        "Dez informações que a Vitaliza já tem: " + ("quatro viram o motivo da mensagem, seis ajustam o risco" if n_acao == 4 else f"{n_acao} viram o motivo da mensagem, {10 - n_acao} ajustam o risco"),
        "saidas/modelo/logistica_enxuta.json (pesos padronizados); saidas/graficos_modelo/variaveis_modelo.csv "
        "(saída no treino de 31/05); docs/modelo.md, seção 3; decisoes.md (12 e 13/12)",
        "Cada variável entrou com um número e uma frase de negócio; sem a frase, saía. Motivo de ação é algo sobre o que a "
        "Vitaliza pode agir, e vira o motivo da mensagem. Contexto ajusta o risco, mas nunca vira motivo: não se pede a "
        "ninguém que troque de celular. O peso mostra quanto cada uma muda o risco, todas na mesma escala, e nenhuma tem "
        "sinal contrário ao esperado. O plano pesa mais. Ficaram de fora, de propósito: a renovação desligada (é o "
        "Caminho A); idade e sexo, que não ajudam e ficam fora pela necessidade e pela não discriminação da LGPD; e "
        "lesão e objetivo de saúde, dados sensíveis, que custam pouco tirar.")
    linhas = [["Informação", "Papel", "Peso", "Saída no treino\n(com × sem)", "Por que importa"]]
    for v, nome, papel, porque in LINHAS_VAR:
        p = peso[v]
        cor = TINTA if papel == "ação" else TINTA_2
        linhas.append([[(nome, {"negrito": True})], [(papel, {"cor": cor, "negrito": papel == "ação"})],
                       ("−" + br(abs(p), 2)) if p < 0 else "+" + br(p, 2), saida_com_sem(v), porque])
    tabela(s, 0.6, 1.6, [3.0, 1.05, 0.85, 1.65, 5.6], linhas, tam=11.5, cab_tam=11, altura_linha=[0.55] + [0.4] * 10)
    caixa(s, 0.6, 6.28, 12.15, 0.62)
    texto(s, 0.8, 6.32, 11.8, 0.55, [[("Fora, de propósito: ", {"negrito": True}),
          (f"renovação desligada (AUC iria a {FIXOS['auc_com_renovacao']}, mas é o Caminho A) · idade e sexo (sozinhas, AUC "
           f"{FIXOS['auc_idade_sexo']}; LGPD: necessidade e não discriminação) · lesão e objetivo de saúde (dado sensível; AUC "
           f"{FIXOS['auc_cv_com_saude']} → {FIXOS['auc_cv_sem_saude']} sem elas).", {})]], tam=11, ancora=MSO_ANCHOR.MIDDLE)

    # ------------------------------------------------------------------ 7 · o corte
    pa, ra, pm, rm = (float(alto["precisao"]), float(alto["recall"]), float(medio["precisao"]), float(medio["recall"]))
    s = novo_slide(
        "Fechamento · o corte",
        f"Score de 0,20 ou mais vai para o WhatsApp: de cada 5 contatados, 1 ia sair, e achamos {pc(ra)} de quem sai",
        "corte.json e corte_matriz_confusao_metricas.csv (validação de 31/07, sem \"Sem treino\"); "
        "saidas/graficos_modelo/corte.png; docs/modelo.md, seção 10; decisoes.md (13/12)",
        "O modelo dá uma probabilidade; a Vitaliza precisa de uma regra. Score de 0,20 ou mais vai para o WhatsApp, que "
        "tem 1.500 vagas por mês; de 0,10 a 0,20, notificação ou e-mail; abaixo de 0,10, nenhum contato. Atendimento "
        "humano só a partir de 0,70, como teste. Precisão e recall puxam para lados opostos: "
        f"em 0,20 a precisão é {pc(pa, 1)} e o recall {pc(ra)}; em 0,10 o recall sobe para {pc(rm)}, mas a precisão cai para "
        f"{pc(pm, 1)}. O equilíbrio vem do custo de cada canal: notificação custa centavos e pode ir a muitos; o WhatsApp "
        f"vai para quem tem mais risco. A acurácia engana: dizer que ninguém sai acerta {pc(float(ninguem['acuracia']), 1)}, "
        "sem achar ninguém. Por isso medimos precisão e recall.")
    figura(s, GM / "corte.png", 1.37, 1.5, w=10.6)
    tiles = [
        (f"{pc(pa, 1)} · {pc(ra)}", "precisão · recall em 0,20",
         f"Em 0,10: {pc(pm, 1)} · {pc(rm)}. Contatando ao acaso, {pc(val['taxa'], 1)} dos contatados sairiam."),
        (pc(float(ninguem["acuracia"]), 1), "de acurácia sem contatar ninguém",
         f"Mais que os nossos limites ({pc(float(alto['acuracia']), 1)} em 0,20): por isso a acurácia não decide."),
        (f"{br(mt['ganho_auc_pr'])} vezes", "a precisão média do acaso",
         f"AUC-PR de {n3(mt['auc_pr'])}, contra {pc(mt['taxa_base'], 1)} de quem sai. Custo em 30/09: R$ {inteiro(plano['custo_total'])} por mês."),
    ]
    for i, (num, rot, frase) in enumerate(tiles):
        x = 0.6 + i * 4.1
        caixa(s, x, 5.98, 3.95, 0.92)
        texto(s, x + 0.2, 6.03, 3.6, 0.85, [[(num, {"tam": 16, "negrito": True}), ("  " + rot, {"tam": 11, "negrito": True})],
                                          [(frase, {"tam": 10.5, "cor": TINTA_2})]], espaco=1)

    # ------------------------------------------------------------------ 8 · onde erra e limites
    ch, tot = erros["Chegando"], erros["Total"]
    s = novo_slide(
        "Fechamento · onde o modelo erra",
        "O modelo ordena pior quem está chegando, superestima o risco e ainda não foi medido numa foto nunca usada",
        "corte_erros_por_segmento.csv e corte.json (validação de 31/07); docs/modelo.md, seções 2, 7, 9.2 e 14; "
        "decisoes.md (15/12, revisão do Roberto no PR #13); risco alto sem motivo: revisão do PR #14",
        f"Onde o modelo erra: ordena pior em \"Chegando\" (AUC {n3(ch['auc'])}, contra {n3(tot['auc'])} no total), porque quem "
        "acabou de chegar tem pouco histórico. E superestima o risco: previu "
        f"{pc(val['prob_media'], 1)} de saída e saíram {pc(val['taxa'], 1)}. O treino olhou junho e julho, quando quem treina na "
        "rua saía mais, e parte vem da campanha de agosto, dentro da janela. A ordem continua certa, então o corte usa a "
        "precisão medida, não a probabilidade. Os limites que a revisão pediu para deixar claros: a validação de 31/07 "
        f"entrou na escolha do tipo de modelo e do corte; {pc(FIXOS['repetidos'] / val['caminho_b'])} das pessoas da validação "
        f"já estavam no treino; dentro do mensal a AUC é {FIXOS['auc_mensal']} e no anual {FIXOS['auc_anual']}; e "
        f"{pc(FIXOS['alto_sem_motivo'] / lim020['no_30set'])} do risco alto não tem motivo de ação.")
    linhas = [["Segmento", "Pessoas", "AUC", "Saída prevista", "Saída real", "Previsto ÷ real"]]
    for sg in ORDEM + ["Total"]:
        e = erros_csv[sg]
        neg = {"negrito": True} if sg in ("Chegando", "Total") else {}
        linhas.append([[(sg, {"negrito": True})], inteiro(float(e["assinantes"])), [(n3(float(e["auc"])), neg)],
                       pc(float(e["taxa_prevista"]), 1), pc(float(e["taxa_real"]), 1), [(br(float(e["previsto_sobre_real"]), 2), neg)]])
    yfim = tabela(s, 0.6, 1.6, [2.45, 1.0, 0.8, 1.25, 1.1, 1.25], linhas, tam=12, cab_tam=11, alt=0.44)
    for i, sg in enumerate(ORDEM):
        faixa(s, 0.5, 1.6 + 0.44 * (i + 1) + 0.06, 0.07, 0.32, COR[sg])
    texto(s, 0.6, yfim + 0.15, 7.85, 1.6, [
        [("Superestima: ", {"negrito": True}),
         (f"{br(float(erros_csv['Total']['previsto_sobre_real']), 2)} vez no total; {FIXOS['super_controle']} no controle da campanha e "
          f"{FIXOS['super_contatados']} em quem foi contatado. A ordem continua certa: o corte usa a precisão medida na validação.", {})],
        [("Erros têm custo diferente: ", {"negrito": True}),
         (f"contatar à toa ({inteiro(float(alto['fp']))} no WhatsApp) custa centavos; deixar de contatar quem sai "
          f"({inteiro(float(alto['fn']))} fora do WhatsApp) custa a assinatura.", {})]], tam=12, espaco=6)
    caixa(s, 8.75, 1.6, 4.0, 5.25)
    texto(s, 8.95, 1.7, 3.65, 5.1, [
        [("Limites que ficam no registro", {"negrito": True, "tam": 14})],
        [("A validação não é intocada. ", {"negrito": True}),
         ("A foto de 31/07 entrou na escolha do tipo de modelo e do corte: os números podem estar otimistas.", {})],
        [("Período novo, não pessoas novas. ", {"negrito": True}),
         (f"{inteiro(FIXOS['repetidos'])} das {inteiro(val['caminho_b'])} pessoas da validação "
          f"({pc(FIXOS['repetidos'] / val['caminho_b'])}) já estavam no treino.", {})],
        [("A AUC geral vem muito do plano. ", {"negrito": True}),
         (f"Mensal {FIXOS['auc_mensal']}; anual {FIXOS['auc_anual']}; só o plano já dá {FIXOS['auc_so_mensal']}.", {})],
        [("Nem todo risco alto tem motivo. ", {"negrito": True}),
         (f"{inteiro(FIXOS['alto_sem_motivo'])} dos {inteiro(lim020['no_30set'])} com score ≥ 0,20 em 30/09 "
          f"({pc(FIXOS['alto_sem_motivo'] / lim020['no_30set'])}) não têm motivo de ação: a mensagem sai só pelo segmento.", {})]],
        tam=12, espaco=8)

    # ------------------------------------------------------------------ 9 · aplicação em lote com IA
    lote = ler_json(LOTE) if LOTE.exists() else None
    fonte_lote = ("saidas/lote/resumo_lote.json" if lote else
                  "saidas/lote/resumo_lote.json, ainda não gerado (PR da aplicação em lote); fluxo: src/api.py, "
                  "src/vitaliza/model.py e src/vitaliza/mensagem.py; decisoes.md (13/12)")
    titulo_lote = ("O modelo e a GenAI rodam em lote sobre a base de 30/09: score, canal e mensagem para cada assinante"
                   if lote is None else lote.get("titulo_slide") or
                   "O modelo e a GenAI rodam em lote sobre a base de 30/09: score, canal e mensagem para cada assinante")
    s = novo_slide(
        "Aplicação do modelo com IA em lote",
        titulo_lote, fonte_lote,
        "A última etapa aplica o modelo a toda a base de uma vez. Para cada assinante, o modelo dá o score; o corte "
        "escolhe o canal; e a GenAI escreve a mensagem a partir do segmento e dos motivos de ação daquela pessoa. "
        "Para o Google só vão segmento, faixa, motivos, plano e canal; nunca nome, idade, sexo nem o score. Sem chave ou "
        "com erro, sai um texto de reserva pelo motivo principal. Quem é de \"Sem treino no trimestre\" ou tem risco "
        "baixo não recebe mensagem. "
        + ("Os números do lote estão no quadro." if lote else
           "PENDENTE: os números do lote entram quando saidas/lote/resumo_lote.json for gerado."))
    passos = [("Base de 30/09", f"{inteiro(SEG['assinantes'])} pagantes; segmento de cada um"),
              ("Modelo", "score de saída em 60 dias (10 variáveis)"),
              ("Corte", "WhatsApp ≥ 0,20 · notificação 0,10–0,20 · nada abaixo"),
              ("GenAI (Gemini)", "mensagem pelo segmento e pelos motivos de ação"),
              ("Arquivo para o CRM", "quem recebe, por qual canal e com qual texto")]
    for i, (t, d) in enumerate(passos):
        x = 0.6 + i * 2.5
        caixa(s, x, 1.75, 2.15, 1.35)
        texto(s, x + 0.12, 1.83, 1.95, 1.25, [[(t, {"negrito": True, "tam": 13})], [(d, {"tam": 11, "cor": TINTA_2})]], espaco=3)
        if i < len(passos) - 1:
            seta(s, x + 2.18, 2.3, 0.28, 0.25)
    if lote is None:
        f = caixa(s, 0.6, 3.4, 12.15, 3.45, BRANCO)
        f.line.color.rgb = PENDENTE; f.line.width = Pt(2.5); f.line.dash_style = MSO_LINE.DASH
        texto(s, 0.6, 3.75, 12.15, 0.7, "PENDENTE", tam=40, negrito=True, cor=PENDENTE, alinhar=PP_ALIGN.CENTER)
        texto(s, 1.2, 4.6, 10.95, 1.9, [
            "Os números do lote (quantas pessoas, por canal, quantas mensagens geradas pela GenAI e quantas pelo texto de reserva) "
            "entram aqui quando saidas/lote/resumo_lote.json for gerado pelo PR da aplicação em lote.",
            [("Nenhum número deste quadro foi estimado: o slide é refeito a partir do arquivo.", {"cor": TINTA_2})]],
            tam=15, alinhar=PP_ALIGN.CENTER, espaco=10)
    else:
        render_lote(s, lote)

    # ------------------------------------------------------------------ 10 · próximos passos
    s = novo_slide(
        "Próximos passos",
        "Antes de escalar: medir numa foto nunca usada, recalibrar a probabilidade e medir o efeito do contato",
        "docs/modelo.md, seção 14; decisoes.md (13 e 15/12); revisão do PR #14",
        "Os próximos passos saem dos limites. Primeiro, medir o modelo numa foto posterior a 30/09, nunca usada em nenhuma "
        "escolha. Segundo, recalibrar a probabilidade, que está alta demais, antes de usá-la como taxa esperada no ROI. "
        "Terceiro, medir o efeito do contato: ele ainda é hipótese, e o atendimento humano a partir de 0,70 entra como teste "
        "com grupo de controle. Quarto, revisar uma amostra das mensagens da GenAI antes de enviar em escala.")
    linhas = [["Passo", "Por quê", "Como saberemos"],
              ["Medir numa foto nunca usada", "A foto de 31/07 entrou na escolha do modelo e do corte",
               "AUC, precisão e recall na primeira foto com desfecho depois de 30/09"],
              ["Recalibrar a probabilidade", f"Prevê {br(float(erros_csv['Total']['previsto_sobre_real']), 2)} vez as saídas reais "
                                             f"({br(float(erros_csv['Rua · constante']['previsto_sobre_real']), 1)} em Rua · constante)",
               "Previsto ÷ real perto de 1 por segmento; só então a probabilidade entra no ROI"],
              ["Medir o efeito do contato", "O uplift de cada canal é hipótese", "Grupo de controle sorteado; CS a partir de 0,70 como teste"],
              ["Revisar as mensagens da GenAI", "Houve uma chamada real ao Gemini (13/12); as outras mensagens ainda não foram lidas por uma pessoa",
               "Amostra lida por uma pessoa antes do envio em escala"]]
    tabela(s, 0.6, 1.65, [3.3, 4.35, 4.5], linhas, tam=13, cab_tam=12, altura_linha=[0.5] + [0.95] * 4)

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
                                                  [(rot.get(k, k.replace("_", " ")), {"tam": 11, "cor": TINTA_2})]], espaco=0)
    listas = [(k, v) for k, v in lote.items() if isinstance(v, list) and v and isinstance(v[0], dict)]
    if listas:
        k, regs = listas[0]
        cols = list(regs[0].keys())[:6]
        y0 = 3.4 + 1.15 * ((len(nums) + 3) // 4)
        linhas = [cols] + [[(inteiro(r[c]) if isinstance(r[c], (int, float)) and float(r[c]).is_integer() else
                             br(r[c], 2) if isinstance(r[c], float) else str(r[c])) for c in cols] for r in regs[:6]]
        tabela(s, 0.6, y0, [12.15 / len(cols)] * len(cols), linhas, tam=11, alt=min(0.32, (6.85 - y0) / len(linhas)))


def gerar_notas(pendente):
    out = ["# Apresentação executiva de Tecnologia · texto de apoio", "",
           f"Semana 10 · {GRUPO} · {DATA}  ", " · ".join(INTEGRANTES), "",
           "> Gerado por `src/entrega/apresentacao_tecnologia.py`, junto com "
           "`saidas/entrega_semana10/Vitaliza_G10_Tecnologia.pptx`. Cada seção é um slide: o título é a mensagem, e o texto "
           "é a nota do apresentador (a mesma que está no PowerPoint). Detalhes e números: `docs/modelo.md`, `decisoes.md` "
           "e os documentos de preparação, exploração, segmentação e caracterização em `docs/`.", ""]
    if pendente:
        out += ["> **Pendente:** o slide 9 (aplicação em lote) espera `saidas/lote/resumo_lote.json`; até lá, ele mostra a "
                "marca PENDENTE e nenhum número do lote.", ""]
    for n, etapa, titulo, notas, fonte in NOTAS:
        out += [f"## {n}. {etapa}", "", f"**{titulo}**", "", notas, "", f"*Fonte: {fonte}*", ""]
    NOTAS_MD.write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
