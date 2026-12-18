r"""Board deck da semana 10 (Negócios): seis slides para o Conselho, na estrutura do passo a passo do Prof. Fabio.

Uso (na raiz, depois de src/entrega/dados_negocios.py e src/entrega/planilha_roi.py):
    .venv\Scripts\python src\entrega\apresentacao_negocios.py
Grava saidas/negocios/Vitaliza_G10_Board_Deck.pptx e saidas/negocios/roi_cenarios.png. O PDF sai pelo PowerPoint.
Todo número vem de saidas/negocios/numeros_negocios.json (conferido por dados_negocios.py) ou de
saidas/entrega_final/numeros_entrega.json. Mesmo estilo de src/entrega/apresentacao.py (semana 5).
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import DATA, GRUPO, INTEGRANTES, RAIZ, br, inteiro  # noqa: E402

PASTA = RAIZ / "saidas" / "negocios"
N = json.loads((PASTA / "numeros_negocios.json").read_text(encoding="utf-8"))
MSG = json.loads((PASTA / "mensagem_cliente_a.json").read_text(encoding="utf-8"))  # mensagem real do Gemini (API /prever)
SAIDA = PASTA / "Vitaliza_G10_Board_Deck.pptx"
GRAF = PASTA / "roi_cenarios.png"

TINTA, TINTA_2, BRANCO, CARTAO = (RGBColor(0x19, 0x19, 0x19), RGBColor(0x66, 0x66, 0x66),
                                  RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xF4, 0xF4, 0xF2))
PREENCHER = RGBColor(0xC0, 0x39, 0x2B)
ORDEM = ["Rua · constante", "Vídeo · constante", "Chegando", "Rua · quase parou", "Sem treino no trimestre"]
COR = dict(zip(ORDEM, [RGBColor(0x25, 0x7D, 0xE0), RGBColor(0xF4, 0x72, 0x30), RGBColor(0x00, 0xB8, 0x94),
                       RGBColor(0xEE, 0x7F, 0xAC), RGBColor(0xB5, 0xB5, 0xB5)]))
PERSONA = {"Rua · constante": "Quem corre com rotina", "Vídeo · constante": "Quem treina em casa",
           "Chegando": "Quem está chegando", "Rua · quase parou": "Quem corria e desacelerou",
           "Sem treino no trimestre": "Quem paga e não treina"}
COR_A, COR_B = "#f47230", "#257de0"   # Caminho A laranja, Caminho B azul (cores do projeto)
FONTE = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
VAZIO = prs.slide_layouts[6]
rs = lambda v: ("−R$\u00a0" if v < 0 else "R$\u00a0") + inteiro(abs(v))
pc = lambda v, c=0: br(100 * v, c) + "%"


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


def cabecalho(s, pergunta, titulo, n, fonte):
    texto(s, 0.6, 0.3, 12.1, 0.3, pergunta.upper(), tam=11, cor=TINTA_2, negrito=True)
    texto(s, 0.6, 0.58, 12.1, 0.9, titulo, tam=24, negrito=True)
    texto(s, 0.6, 7.0, 11.4, 0.35, f"Fonte: {fonte}", tam=9, cor=TINTA_2)
    texto(s, 12.2, 7.0, 0.55, 0.3, str(n), tam=10, cor=TINTA_2, alinhar=PP_ALIGN.RIGHT)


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


def grafico_roi():
    roi = N["roi"]; cen = ["pessimista", "base", "otimista"]
    plt.rcParams.update({"font.family": ["Calibri", "Arial", "DejaVu Sans"], "font.size": 11, "text.color": "#191919",
                         "axes.edgecolor": "#bdbdbd", "xtick.color": "#666666", "ytick.color": "#666666",
                         "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
                         "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e6e6e6", "axes.axisbelow": True})
    fig, ax = plt.subplots(figsize=(6.2, 3.3), dpi=200)
    larg = 0.36
    for k, (cam, cor, nome) in enumerate([("A", COR_A, "Caminho A · cobrança"), ("B", COR_B, "Caminho B · modelo")]):
        xs = [i + (k - 0.5) * (larg + 0.03) for i in range(3)]
        vals = [roi[c][cam]["liquido"] for c in cen]
        ax.bar(xs, vals, larg, color=cor, label=nome, zorder=3)
        for x_, v in zip(xs, vals):
            ax.text(x_, v + (90 if v >= 0 else -90), rs(v), ha="center", va="bottom" if v >= 0 else "top",
                    fontsize=10, color="#191919")
    ax.axhline(0, color="#191919", lw=1, zorder=4)
    ax.set_xticks(range(3), [f"{c}\ntotal {rs(roi[c]['total']['liquido'])}" for c in cen])
    ax.set_ylabel("líquido por mês (R$)", color="#666666")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: inteiro(v)))
    ax.set_ylim(-600, max(roi["otimista"]["A"]["liquido"], roi["otimista"]["B"]["liquido"]) * 1.18)
    ax.legend(frameon=False, loc="upper left", fontsize=10)
    fig.tight_layout()
    fig.savefig(GRAF); plt.close(fig)


def main():
    D, A, B, R, E, T = N["diagnostico"], N["caminho_a"], N["caminho_b"], N["roi"], N["equilibrio"], N["teste"]
    P, SD, SF = N["premissas"], N["sleeping_dogs"], N["sensibilidade_fixo_b"]
    G, K = N["genai_pago"], N["kpis"]
    SA, SI = N["sensibilidade_anual"], N["sinais"]
    seg = {s["segmento"]: s for s in N["segmentos"]}
    base = R["base"]["total"]
    cupom = [-c["efeito_pp"] for c in N["campanha_mensal"] if c["tratamento"] == "cupom"]
    rel = [c["uplift_relativo"] for c in N["campanha_mensal"] if c["tratamento"] == "cupom"]
    grafico_roi()

    # ------------------------------------------------------------------ 1 · diagnóstico
    s = prs.slides.add_slide(VAZIO)
    cabecalho(s, "1 · Diagnóstico: o que está acontecendo e por que agir agora?",
              f"O churn subiu para {br(D['churn_2026'])}% ao mês, e metade de quem sai avisa antes, sem que ninguém aja nesse aviso", 1,
              "enunciado do case (série mensal reconstruída em src/entrega/dados.py); validação de 31/07 (dados_negocios.py, seção 4); "
              "receita: docs/caracterizacao.md, seção 3")
    texto(s, 0.6, 1.5, 12.1, 0.4, f"Vitaliza · {GRUPO} · Board deck de retenção · {DATA} · " + " · ".join(INTEGRANTES), tam=11, cor=TINTA_2)
    tiles = [
        (f"{br(D['churn_2026'])}%", "churn médio por mês de jan a set/2026",
         f"era {br(D['churn_2025'])}% em 2025; pico de {br(D['churn_abril'])}% em abril. Em setembro, {br(D['churn_set'])}%."),
        (rs(D["receita_saiu_60d"]), "de receita mensal saiu em 60 dias (ago–set)",
         f"{pc(D['receita_saiu_60d'] / D['receita_mensal'])} dos R$ {br(D['receita_mensal'] / 1000, 0)} mil por mês da base de 30/09."),
        (f"{br(A['validacao']['pct_saidas_A'], 0)}%", "das saídas foram avisadas antes",
         f"a loja avisa quando a pessoa desliga a renovação; {pc(A['validacao']['saida_anual'])} a {pc(A['validacao']['saida_mensal'])} delas saem."),
    ]
    for i, (num, rot, frase) in enumerate(tiles):
        x = 0.6 + i * 4.1
        caixa(s, x, 2.1, 3.9, 1.85)
        texto(s, x + 0.25, 2.22, 3.4, 1.7, [[(num, {"tam": 34, "negrito": True})], [(rot, {"tam": 13, "negrito": True})],
                                              [(frase, {"tam": 12, "cor": TINTA_2})]])
    texto(s, 0.6, 4.3, 12.1, 2.2, [
        [("Por que agora. ", {"negrito": True}),
         (f"Repor cada assinante que sai custa R$ {inteiro(P['cac'])} (CAC), o mesmo que {br(D['meses_margem_paga_cac'])} meses de margem "
          f"(R$ {br(P['margem_mes'], 2)}). Num mercado em que o Strava já personaliza (análises por treino em 2024; compra do Runna em 2025), "
          f"reter custa menos que repor. {br(D['loja_pct'], 0)}% pagam pela loja e cancelam fora do app: a oferta na tela de "
          "cancelamento não chega a eles.", {})],
        [("O que o deck responde. ", {"negrito": True}),
         (f"Em quem usar as 1.500 mensagens de WhatsApp e os 300 atendimentos de CS do mês, com qual oferta, dentro de "
          f"R$ {inteiro(P['teto_crm'] / 1000)} mil por mês, e quanto isso devolve.", {})]], tam=14, espaco=10)

    # ------------------------------------------------------------------ 2 · quem cancela
    s = prs.slides.add_slide(VAZIO)
    cabecalho(s, "2 · Quem cancela: o que os dados dizem?",
              "Quem está chegando e quem desacelerou concentram o risco; quem paga e não treina não deve ser acordado", 2,
              "docs/segmentacao.md e docs/caracterizacao.md (seções 2, 3 e 4); K-Means de 30/09 (src/build_segmentacao.py); "
              "risco médio: score do modelo em 30/09 (corte.json)")
    acao = {"Rua · constante": ("Alto valor, risco médio", "Proteger: celebrar a meta e propor a próxima"),
            "Vídeo · constante": ("Alto valor, risco baixo", "Fora do playbook agora; investigar a renovação"),
            "Chegando": ("Valor médio, risco alto", "Agir nas primeiras semanas"),
            "Rua · quase parou": ("Valor baixo, risco alto", "Agir na cobrança (Caminho A)"),
            "Sem treino no trimestre": ("Não acordar", f"Nunca contatar: o contato fez +{br(SD['efeito_min'], 0)} a +{br(SD['efeito_max'], 0)} pontos desligarem a renovação")}
    linhas = [["Segmento (persona)", "Assinantes", "Saída em 60 dias\nmensal · anual", "Risco médio\n(modelo, fora o A)", "% receita →\n% do que saiu", "Valor × risco", "O que fazer"]]
    for sg in ORDEM:
        x = seg[sg]
        linhas.append([[(f"{PERSONA[sg]}", {"negrito": True}), (f"\n{sg}", {"tam": 9.5, "cor": TINTA_2})],
                       f"{inteiro(x['assinantes'])} ({br(x['pct_base'], 0)}%)",
                       f"{br(x['saida_mensal_pct'])}% · {br(x['saida_anual_pct'])}%" if sg != "Sem treino no trimestre" else f"(7 mensais) · {br(x['saida_anual_pct'])}%",
                       pc(x["risco_medio_b"], 1),
                       f"{br(x['pct_receita'], 0)}% → {br(x['pct_receita_saiu'], 0)}%",
                       acao[sg][0], acao[sg][1]])
    larg = [2.55, 1.35, 1.6, 1.15, 1.35, 1.65, 2.5]
    yfim = tabela(s, 0.6, 1.55, larg, linhas, tam=11, altura_linha=[0.55] + [0.62] * 5)
    for i, sg in enumerate(ORDEM):
        faixa(s, 0.5, 1.55 + 0.55 + i * 0.62 + 0.06, 0.07, 0.5, COR[sg])
    caixa(s, 0.6, yfim + 0.2, 12.15, 1.55)
    texto(s, 0.85, yfim + 0.3, 11.7, 1.4, [
        [("O que mudou desde o Artefato 1. ", {"negrito": True}),
         ("Os grupos passaram a ser formados só pelo comportamento (treinos por mês, % ao ar livre e meses de casa), sem a saída, "
          "o valor e o plano, que antes misturavam quem é a pessoa com quando ela sai. \"Sem treino no trimestre\" virou um grupo à parte, "
          "e a regra \"não contatar\" ficou só para ele: em \"Rua · quase parou\" a campanha de agosto não mostrou dano "
          "(decisoes.md, 09/12, revisão do Igor no PR #9).", {})],
        [("Idade e sexo descrevem, mas não são gatilho: ", {"negrito": True}),
         ("não separam quem sai e ficam fora do modelo pela necessidade e pela não discriminação (LGPD, art. 6º, III e IX).", {})]],
        tam=12, espaco=6)

    # ------------------------------------------------------------------ 3 · duas apostas
    s = prs.slides.add_slide(VAZIO)
    cabecalho(s, "3 · As duas apostas: o que cada caminho entrega?",
              f"O Caminho A acerta quase sempre, mas não vê metade das saídas; o B olha os outros {inteiro(sum(x['assinantes'] for x in N['segmentos']) - A['total'])}, mas acerta 1 em 5", 3,
              "dados_negocios.py (seções 4 a 7) e saidas/negocios/Vitaliza_G10_ROI.xlsx; modelo e corte: docs/modelo.md e corte.json")
    ra, rb = R["base"]["A"], R["base"]["B"]
    linhas = [["", "Caminho A · oferta na cobrança", "Caminho B · modelo de risco"],
              ["O que é", "O win-back do case, no aviso que medimos: quem desligou a renovação recebe a oferta antes da cobrança "
                          "(o cupom de 30% no mensal; um mês grátis no anual)",
               f"A regressão logística com 10 variáveis (AUC {br(B['auc'], 2)}) dá o score; a escada põe cada pessoa num canal "
               f"(CS a partir de 0,70; WhatsApp a partir de 0,20; low-touch de 0,10 a 0,20)"],
              ["Quem alcança", f"{inteiro(A['total'])} já desligaram; ~{inteiro(sum(A['por_mes'].values()))} por mês com cobrança. "
                               f"{pc(N['teste']['saida_A'])} deles sairiam",
               f"{inteiro(sum(B['contatos'].values()))} contatos por mês; precisão de {pc(B['precisao_validacao']['whatsapp'])} no WhatsApp "
               f"e {pc(B['precisao_validacao']['low_touch'])} no low-touch"],
              ["Impacto (base, por mês)", f"{br(ra['evitadas'], 0)} renovações recuperadas; líquido de {rs(ra['liquido'])} "
                                          f"({rs(SA['liquido_A']['base'])} se a oferta não funcionar no anual)",
               f"{br(rb['evitadas'], 0)} saídas evitadas; líquido de {rs(rb['liquido'])}"],
              ["Pior caso (uplift zero)", f"perde {rs(E['perda_se_uplift_zero']['A'])} por mês", f"perde {rs(E['perda_se_uplift_zero']['B'])} por mês"],
              ["Prazo", "4 semanas: é uma regra sobre o aviso da loja, sem modelo",
               "6 semanas: o modelo e a API já existem; falta a lista mensal no CRM e o grupo de controle"],
              ["Risco", f"Ponto cego: {br(A['validacao']['pct_saidas_B'], 0)}% das saídas não desligam a renovação antes. "
                        "No anual, o mês grátis não mudou o desligamento em agosto",
               f"Superestima o risco ({br(B['superestima_total'], 2)} vezes; {br(B['superestima_rua'], 1)} em Rua · constante). "
               f"O uplift só aparece no teste se passar de {pc(T['efeito_minimo_B_6meses'])} em 6 meses"],
              ["Frente ao Strava", "Não diferencia: é retenção pelo preço",
               "Diferencia: a mensagem é escrita pela GenAI para o segmento da pessoa e, quando há, o motivo dela"]]
    tabela(s, 0.6, 1.6, [2.3, 4.95, 4.9], linhas, tam=12, altura_linha=[0.45, 0.85, 0.65, 0.5, 0.42, 0.6, 0.85, 0.55])

    # ------------------------------------------------------------------ 4 · recomendação
    s = prs.slides.add_slide(VAZIO)
    cabecalho(s, "4 · A recomendação: o que propomos?",
              "Começar pelo Caminho A e pôr o modelo no ponto cego, com o WhatsApp primeiro para quem já avisou", 4,
              "corte: corte.json e corte_matriz_confusao_metricas.csv (validação de 31/07, sem \"Sem treino\"); "
              "clientes: corte_tres_clientes.csv; dados_negocios.py")
    args = [
        ("1 · Cada WhatsApp rende mais no A.", f"No cenário base, uma mensagem vale R$ {br(E['valor_msg_whatsapp_A'], 2)} no A "
         f"(R$ {br(SA['valor_msg_whatsapp_A'], 2)} sem efeito no anual) e R$ {br(E['valor_msg_whatsapp_B'], 2)} no B."),
        ("2 · No pessimista, só se pagam se a oferta funcionar no anual.", f"{rs(R['pessimista']['total']['liquido'])} por mês; sem efeito no "
         f"anual, {rs(SA['liquido_total']['pessimista'])}. No base, {rs(R['base']['total']['liquido'])} ou {rs(SA['liquido_total']['base'])}."),
        ("3 · O B cobre o que o A não vê.", f"{br(A['validacao']['pct_saidas_B'], 0)}% das saídas não avisam. O modelo acha "
         f"{pc(B['recall_medio'])} delas no corte de 0,10."),
    ]
    for i, (t, d) in enumerate(args):
        caixa(s, 0.6, 1.55 + i * 0.98, 5.7, 0.88)
        texto(s, 0.8, 1.62 + i * 0.98, 5.35, 0.8, [[(t, {"negrito": True})], d], tam=12, espaco=2)
    # corte
    caixa(s, 6.55, 1.55, 6.2, 2.84)
    texto(s, 6.75, 1.62, 5.85, 2.75, [
        [("O corte: de 24/11 a 13/12", {"negrito": True, "tam": 13})],
        [("24/11: ", {"negrito": True}), ("não registramos a frase. Seria: priorizar o recall, porque a mensagem custa "
                                          "centavos e um cliente perdido vale R$ 89.", {})],
        [("Antes (registro de 03/12): ", {"negrito": True}), ("corte de 0,25, o exemplo da aula de 26/11; precisão de 74% e recall de 62%, inflados por quem já "
                                                  "tinha desligado a renovação.", {})],
        [("Depois (13/12): ", {"negrito": True}),
         (f"esse grupo virou o Caminho A. No B, 0,20 → WhatsApp (precisão {pc(B['precisao_alto'])}, recall "
          f"{pc(B['recall_alto'])}); 0,10 → baixo custo (recall {pc(B['recall_medio'])}).", {})],
        [("Lição: ", {"negrito": True}), ("a precisão alta era ilusão; separar quem já decidiu mostrou onde o modelo ajuda.", {})],
        [("CS ≥ 0,70 em teste ", {"negrito": True}),
         (f"({inteiro(B['contatos']['cs'])} por mês). ", {}),
         ("Primeiro segmento: ", {"negrito": True}),
         (f"Rua · quase parou ({inteiro(A['por_segmento']['Rua · quase parou'])} dos {inteiro(A['total'])} do A).", {})]],
        tam=11, espaco=4)
    # marcos
    marcos = [("Semana 4", "Caminho A no ar: aviso da loja → WhatsApp e e-mail; "
               f"{pc(P['controle_a'])} de controle sorteado, separado em mensal e anual"),
              ("Semana 6", "Caminho B no ar: lista mensal pelo score, CS ≥ 0,70 em teste, 10% de controle"),
              ("Semana 10", f"Leitura do A ({inteiro(T['por_grupo_A'])} por grupo): manter ou trocar a oferta; por plano, só "
                            "indicativa. Com menos gente que o previsto, semana 13. Modelo recalibrado")]
    for i, (q, o) in enumerate(marcos):
        x = 0.6 + i * 4.1
        faixa(s, x, 4.55, 3.95, 0.06, TINTA)
        texto(s, x, 4.66, 3.95, 0.95, [[(q, {"negrito": True})], o], tam=11.5, espaco=2)
    # três clientes
    cl = N["clientes"]
    linhas = [["Cliente (id)", "Segmento", "Score", "Dentro do corte?", "O que a Vitaliza faz"]]
    for c in cl:
        linhas.append([c["id"], c["segmento"], pc(c["probabilidade"], 1),
                       {"alto": "sim, alto", "médio": "sim, médio", "baixo": "não"}[c["faixa"]],
                       (f"{c['canal_negocios']}: {c['acao']}" if c["canal_negocios"] != "Nenhum contato" else "Nenhum contato: só a comunicação normal do app (risco baixo)")])
    tabela(s, 0.6, 5.65, [1.6, 2.0, 0.9, 1.7, 5.95], linhas, tam=10.5, cab_tam=10, alt=0.3)

    # ------------------------------------------------------------------ 5 · plano, ROI e métricas
    s = prs.slides.add_slide(VAZIO)
    cabecalho(s, "5 · Plano e métricas: quanto custa, quanto volta e como acompanhamos?",
              f"O líquido é de {rs(base['liquido'])} por mês no cenário base, e de {rs(SA['liquido_total']['base'])} se a oferta não funcionar no anual", 5,
              "saidas/negocios/Vitaliza_G10_ROI.xlsx (fórmulas abertas); premissas: enunciado, seção 03; uplift: premissa do grupo; "
              "campanha de agosto: docs/caracterizacao.md, seção 4")
    linhas = [["Segmento", "Sinal, quando houver", "Canal", "Oferta", "Quando"],
              ["Chegando", "muitos dias sem treinar", f"WhatsApp ({inteiro(B['por_segmento']['Chegando']['whatsapp'])})", "plano de início, treino de 20 min", "1ªs semanas"],
              ["Rua · constante", "cumpriu a meta", f"WhatsApp ({inteiro(B['por_segmento']['Rua · constante']['whatsapp'])})", "próxima prova ou desafio", "após a meta"],
              ["Rua · quase parou", "desligou a renovação", f"WhatsApp + e-mail ({inteiro(A['vagas_whatsapp_mes'])} no A)", "cupom 30% · mês grátis", "antes da cobrança"],
              ["Sem treino", "—", "nenhum", "nenhuma", "nunca"]]
    tabela(s, 0.6, 1.55, [1.6, 1.85, 1.75, 1.95, 1.2], linhas, tam=10.5, cab_tam=10, alt=0.36)
    texto(s, 0.6, 3.45, 8.35, 0.5, f"Desconto só no Caminho A, onde {pc(T['saida_A'])} sairiam. No B, {pc(1 - B['precisao_validacao']['whatsapp'])} ficariam de qualquer jeito: o cupom "
          f"no WhatsApp custaria R$ {br(N['custos']['cupom_b_para_todos_whatsapp'] / 1000, 0)} mil por mês. "
          f"{pc(SI['pct_sem_motivo'])} do risco alto não tem sinal: a mensagem sai só pelo segmento.",
          tam=10.5, cor=TINTA_2)
    s.shapes.add_picture(str(GRAF), Inches(0.6), Inches(4.0), width=Inches(5.3))
    texto(s, 6.05, 4.05, 2.9, 2.85, [
        [("Custo: ", {"negrito": True}), (f"{rs(base['custo'])} por mês. ", {}), ("Retido: ", {"negrito": True}), (f"{rs(base['valor'])}.", {})],
        [("Sem efeito no anual ", {"negrito": True}),
         (f"({pc(SA['pct_valor_A_anual'])} do valor do A): {rs(SA['liquido_total']['pessimista'])} · {rs(SA['liquido_total']['base'])} · "
          f"{rs(SA['liquido_total']['otimista'])} nos três cenários.", {})],
        f"Valor retido: R$ {br(P['valor_retido'], 2)} = 3 × (R$ {br(P['liquido_loja'], 2)} − R$ {br(P['custo_servir'], 2)}).",
        f"Uplift: A {pc(P['uplift_a']['pessimista'])} · {pc(P['uplift_a']['base'])} · {pc(P['uplift_a']['otimista'])}; "
        f"B (WhatsApp) {pc(P['uplift_b']['pessimista']['whatsapp'])} · {pc(P['uplift_b']['base']['whatsapp'])} · {pc(P['uplift_b']['otimista']['whatsapp'])}.",
        f"GenAI: R$ 0 no piloto; no plano pago, R$ {br(G['reais_mes'], 2)} por mês. Servidor: R$ 0 (API no computador).",
        [("Equilíbrio: ", {"negrito": True}), (f"uplift de {pc(E['uplift_medio_B'], 1)} no B e {pc(E['uplift_A'], 1)} no A.", {})],
        [("Dado nosso: ", {"negrito": True}), (f"em agosto, o cupom cortou de {br(min(cupom), 1)} a {br(max(cupom), 1)} pontos da saída do mensal ({pc(min(rel))} a {pc(max(rel))} de quem sairia).", {})]],
        tam=10.5, espaco=3)
    caixa(s, 9.2, 1.55, 3.55, 5.3)
    texto(s, 9.4, 1.65, 3.2, 5.15, [
        [("Briefing da GenAI (7 campos)", {"negrito": True, "tam": 12})],
        "Persona: o segmento · Dados: faixa, motivos e plano (sem score, nome ou idade) · Objetivo: voltar a treinar · "
        "Tom e tamanho pelo canal (WhatsApp: até 2 frases) · Canal: o da escada · Restrições: sem saúde, sem citar risco, sem "
        "prometer oferta não dada. No Caminho A, a oferta do plano entra no prompt.",
        [(f"Mensagem do Gemini no app, Cliente A ({MSG['saida_prever']['segmento']} · {MSG['entrada_prever']['plano']} · "
          f"faixa {MSG['saida_prever']['faixa_de_risco']} · {MSG['saida_prever']['canal_sugerido']}):", {"negrito": True, "tam": 11})],
        [(f"\"{MSG['saida_prever']['mensagem']}\"", {"tam": 10.5})],
        [(f"Origem: {MSG['saida_prever']['mensagem_origem']}, {MSG['data'][8:10]}/{MSG['data'][5:7]}. Score na API: "
          f"{br(100 * MSG['saida_prever']['probabilidade_saida_60d'], 1)}% (31,2% no corte: a API arredonda o % ao ar livre).",
          {"tam": 9.5, "cor": TINTA_2})],
        [("KPIs e reavaliação", {"negrito": True, "tam": 12})],
        [("Retenção 60 dias: ", {"negrito": True}),
         (f"A {pc(K['retencao_60d']['A_sem_acao'])} → {pc(K['retencao_60d']['A_com_acao'])}; B {pc(K['retencao_60d']['B_sem_acao'], 1)} → "
          f"{pc(K['retencao_60d']['B_com_acao'], 1)}.", {})],
        [("Uplift contra o controle: ", {"negrito": True}), (f"A {pc(K['uplift_base']['A'])}; B {pc(K['uplift_base']['B_whatsapp'])} no WhatsApp.", {})],
        [("Custo por saída evitada: ", {"negrito": True}), (f"R$ {br(K['custo_por_saida_evitada']['total'], 0)} (retém R$ {br(P['valor_retido'], 0)}).", {})],
        [("Líquido: ", {"negrito": True}), (f"{rs(K['liquido_mes']['total'])} por mês. ", {}), ("Payback: ", {"negrito": True}), ("1º mês.", {})],
        f"Controle: {pc(P['controle_a'])} no A e {pc(P['controle_b'])} no B; o ROI não desconta o controle (no teste, o líquido base é de "
        f"{rs(N['durante_o_teste']['liquido_total'])}). Leitura: semana 10 (A) e mês 6 (B)."],
        tam=10.5, espaco=4)

    # ------------------------------------------------------------------ 6 · riscos
    s = prs.slides.add_slide(VAZIO)
    perda0 = E["perda_se_uplift_zero"]["A"] + E["perda_se_uplift_zero"]["B"]
    cabecalho(s, "6 · Riscos: o que pode dar errado e qual é o plano B?",
              f"A premissa mais frágil é o uplift: se ele for zero, perdemos {rs(perda0)} por mês, e o A mostra isso em 10 semanas", 6,
              "dados_negocios.py (seções 6 e 7); erros por segmento: corte.json; LGPD e GenAI: decisoes.md (07/11, 12/12 e 13/12); "
              "sleeping dogs: docs/caracterizacao.md, seção 5")
    linhas = [["Risco", "Impacto em R$", "Como percebemos antes", "Plano B"],
              ["Uplift abaixo do equilíbrio (a premissa mais frágil)",
               f"até {rs(-perda0)} por mês (A {rs(-E['perda_se_uplift_zero']['A'])}; B {rs(-E['perda_se_uplift_zero']['B'])})",
               f"Semana 10: renovações religadas no A iguais às do controle ({inteiro(T['por_grupo_A'])} por grupo); mensal e anual lidos "
               "separados, só como indicação",
               "Trocar a oferta do A, começando pelo anual. No B, subir o WhatsApp para 0,30 (melhor pior caso no corte) e manter o low-touch"],
              ["Acordar sleeping dogs",
               f"{rs(SD['receita_mensal'])} por mês de receita em \"Sem treino\" ({inteiro(SD['pagantes'])} pessoas)",
               "Desligamento da renovação maior no contatado que no controle, por segmento, todo mês",
               "\"Sem treino\" fica fora por regra; parar o canal no segmento em que o controle ganhar"],
              ["Modelo superestima o risco e envelhece",
               f"Probabilidade {br(B['superestima_total'], 2)} vezes a real ({br(B['superestima_rua'], 1)} em Rua · constante); AUC de {br(B['auc_chegando'], 2)} em Chegando",
               "Prevista ÷ real por segmento todo mês; alerta acima de 1,3",
               "Recalibrar com os dados de agosto e setembro na semana 10; o ROI já usa a precisão medida, não a probabilidade"],
              ["GenAI falhar ou LGPD",
               "R$ 0: o texto de reserva já está na API",
               "Parcela de mensagens com origem \"padrão (sem GenAI)\"",
               "Reserva pelo motivo. Saúde fora do modelo (art. 11); só segmento, motivo e plano para a GenAI (art. 6º, III); "
               "revisão humana a pedido (art. 20)"]]
    yfim = tabela(s, 0.6, 1.55, [2.7, 2.75, 3.1, 3.6], linhas, tam=11, altura_linha=[0.45, 1.0, 0.9, 0.95, 1.05])
    texto(s, 0.6, yfim + 0.12, 12.15, 1.0, [
        [("Por que esses quatro: ", {"negrito": True}),
         ("são os que mudam a decisão. O Strava e o atraso do pipeline mudam o prazo, não a escolha: o A não depende do modelo "
          f"e entra antes. O plano custa {pc(base['custo'] / P['teto_crm'])} do teto do CRM, então o orçamento não é o risco.", {})],
        [("E se o B tivesse custo fixo? ", {"negrito": True}),
         (f"Com os R$ {inteiro(SF['custo_fixo_mes'] / 1000)} mil por mês de infraestrutura e engenheiro do guia (no nosso case, R$ 0), "
          f"o B daria {rs(SF['liquido_B']['base'])} por mês no cenário base e precisaria de um uplift médio de "
          f"{pc(SF['uplift_medio_equilibrio'])} para empatar. Por isso o A, que é barato, vem primeiro, e o B é decidido pelo teste.", {})]],
        tam=11.5, espaco=5)

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    prs.save(SAIDA)
    print("gravado:", SAIDA.relative_to(RAIZ))


if __name__ == "__main__":
    main()
