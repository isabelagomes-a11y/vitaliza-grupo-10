r"""Planilha do ROI com fórmulas abertas (anexo do board deck): troque uma premissa e o resultado muda.

Uso (na raiz, depois de src/entrega/dados_negocios.py):  .venv\Scripts\python src\entrega\planilha_roi.py
Grava saidas/negocios/Vitaliza_G10_ROI.xlsx. As premissas (células azuis) vêm de saidas/negocios/numeros_negocios.json;
todo resultado é fórmula. O Excel recalcula ao abrir; a conta deve dar o mesmo que o JSON (conferido no fim do
apresentacao_negocios.py pela leitura do Excel, quando houver Excel na máquina).
"""
import json
import sys
from pathlib import Path

import xlsxwriter

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import GRUPO  # noqa: E402

N = json.loads((RAIZ / "saidas" / "negocios" / "numeros_negocios.json").read_text(encoding="utf-8"))
SAIDA = RAIZ / "saidas" / "negocios" / "Vitaliza_G10_ROI.xlsx"
P, A, B = N["premissas"], N["caminho_a"], N["caminho_b"]

wb = xlsxwriter.Workbook(SAIDA)
f_tit = wb.add_format({"bold": True, "font_size": 14})
f_cab = wb.add_format({"bold": True, "bottom": 1, "bg_color": "#F4F4F2", "text_wrap": True, "valign": "top"})
f_txt = wb.add_format({"text_wrap": True, "valign": "top", "font_color": "#666666"})
f_lbl = wb.add_format({"valign": "top"})
f_bold = wb.add_format({"bold": True})
ent = {"rs": wb.add_format({"font_color": "#0000FF", "num_format": "R$ #,##0.00"}),
       "usd": wb.add_format({"font_color": "#0000FF", "num_format": "\"US$\" #,##0.00"}),
       "pct": wb.add_format({"font_color": "#0000FF", "num_format": "0.0%"}),
       "n": wb.add_format({"font_color": "#0000FF", "num_format": "#,##0"})}
calc = {"rs": wb.add_format({"num_format": "R$ #,##0;[Red]-R$ #,##0"}),
        "rs2": wb.add_format({"num_format": "R$ #,##0.00"}),
        "pct": wb.add_format({"num_format": "0.0%"}),
        "n": wb.add_format({"num_format": "#,##0"}),
        "n1": wb.add_format({"num_format": "#,##0.0"}),
        "x": wb.add_format({"num_format": "0.00"})}
calc_b = {"rs": wb.add_format({"bold": True, "num_format": "R$ #,##0;[Red]-R$ #,##0", "top": 1}),
          "x": wb.add_format({"bold": True, "num_format": "0.00", "top": 1})}

# ------------------------------------------------------------------ aba Premissas
ws = wb.add_worksheet("Premissas")
ws.set_column("A:A", 46); ws.set_column("B:B", 14); ws.set_column("C:C", 90)
ws.write("A1", f"Vitaliza · {GRUPO} · premissas do ROI (azul = entrada; troque e veja o ROI mudar)", f_tit)
ws.write_row("A3", ["Premissa", "Valor", "Fonte"], f_cab)
linhas = [
    # nome, rótulo, valor, formato, fonte
    ("liquido_loja", "Mensalidade líquida pela loja (R$)", P["liquido_loja"], "rs", "Enunciado, seção 03: R$ 39,90 menos 15% da loja; 7 em 10 pagam pela loja"),
    ("custo_servir", "Custo de servir por mês (R$)", P["custo_servir"], "rs", "Enunciado, seção 03"),
    ("meses", "Meses de margem retida por saída evitada", P["meses"], "n", "Premissa do grupo: o modelo olha 60 dias; 3 meses = mesma conta do corte (src/build_corte.py)"),
    ("oferta_mensal", "Oferta do mensal: 30% por 3 meses (R$)", P["oferta"]["mensal"], "rs", "Enunciado, seção 03"),
    ("oferta_anual", "Oferta do anual: 1 mês grátis (R$)", P["oferta"]["anual"], "rs", "Enunciado, seção 03"),
    ("custo_cs", "CS por atendimento (R$)", P["custo"]["cs"], "rs", "Enunciado, canais (teto 300/mês)"),
    ("custo_wa", "WhatsApp por mensagem (R$)", P["custo"]["whatsapp"], "rs", "Enunciado, canais"),
    ("cap_wa", "Teto do WhatsApp por mês", P["capacidade"]["whatsapp"], "n", "Enunciado, canais"),
    ("custo_lt", "Low-touch: e-mail ou push (R$)", P["custo"]["low_touch"], "rs", "Enunciado: e-mail R$ 0,01; push sem custo (1 por semana)"),
    ("custo_genai", "GenAI por mensagem (R$)", P["custo_genai_msg"], "rs", "Gemini, plano gratuito (decisoes.md, 13/12). Se passar ao pago, pôr o preço da tabela do Google"),
    ("preco_in", "Gemini pago: US$ por 1 milhão de tokens de entrada", N["genai_pago"]["preco_usd_por_milhao"]["entrada"], "usd", "gemini-3.5-flash-lite, aba Standard: aistudio.google.com/docs/pricing, consultada em 13/12/2026"),
    ("preco_out", "Gemini pago: US$ por 1 milhão de tokens de saída", N["genai_pago"]["preco_usd_por_milhao"]["saida"], "usd", "idem (inclui tokens de raciocínio)"),
    ("tok_in", "Tokens de entrada por mensagem", N["genai_pago"]["tokens_entrada"], "n", f"Prompt real do Cliente A: {N['genai_pago']['caracteres_prompt']} caracteres ÷ 4 (saidas/negocios/mensagem_cliente_a.json)"),
    ("tok_out", "Tokens de saída por mensagem", N["genai_pago"]["tokens_saida"], "n", f"Resposta real do Gemini: {N['genai_pago']['caracteres_resposta']} caracteres ÷ 4"),
    ("cambio", "Câmbio (R$ por US$)", N["genai_pago"]["cambio"], "rs", "Premissa do grupo; trocar pela cotação do dia"),
    ("custo_fixo_b", "Custo fixo do Caminho B por mês (R$)", 0, "rs", "Cenário do grupo: R$ 0 (modelo, API e Gemini já existem e não têm custo mensal). Troque para testar"),
    ("custo_fixo_guia", "Sensibilidade: custo fixo do B no guia do professor (R$)", P["custo_fixo_b_guia"], "rs", "Guia do Artefato 2: R$ 18 mil/mês de infraestrutura + 1 engenheiro (~R$ 240 mil/ano ÷ 12). Não existe no nosso case"),
    ("teto_crm", "Orçamento de CRM por mês (R$)", P["teto_crm"], "rs", "Enunciado: inclui descontos e GenAI"),
    ("alvo_a_m", "Caminho A: mensais com cobrança no mês", A["por_mes"]["mensal"], "n", f"30/09: {A['alvo_60d_por_plano']['mensal']} em 60 dias ÷ 2 (sem 'Sem treino'); dados_negocios.py, seção 4"),
    ("alvo_a_a", "Caminho A: anuais com renovação no mês", A["por_mes"]["anual"], "n", f"30/09: {A['alvo_60d_por_plano']['anual']} em 60 dias ÷ 2 (sem 'Sem treino'); dados_negocios.py, seção 4"),
    ("saida_a_m", "Caminho A: saída do mensal sem ação", A["validacao"]["saida_mensal"], "pct", "Validação 31/07: desligou a renovação e tem cobrança em 60 dias"),
    ("saida_a_a", "Caminho A: saída do anual sem ação", A["validacao"]["saida_anual"], "pct", "Validação 31/07: idem"),
    ("cont_cs", "Caminho B: contatos CS (score ≥ 0,70)", B["contatos"]["cs"], "n", "Score de 30/09, corte de Tecnologia (corte.json)"),
    ("cont_lt", "Caminho B: contatos low-touch (0,10 a 0,20 e alto sem vaga)", B["contatos"]["low_touch"], "n", "Score de 30/09; recebe também quem passou de 0,20 e não coube no WhatsApp"),
    ("prec_cs", "Caminho B: precisão CS", B["precisao_validacao"]["cs"], "pct", "Validação 31/07 (quem ia sair entre os contatados)"),
    ("prec_wa", "Caminho B: precisão WhatsApp", B["precisao_validacao"]["whatsapp"], "pct", "Validação 31/07"),
    ("prec_lt", "Caminho B: precisão low-touch", B["precisao_validacao"]["low_touch"], "pct", "Validação 31/07"),
]
for i, (nome, rot, val, fmt, fonte) in enumerate(linhas):
    r = 3 + i
    ws.write(r, 0, rot, f_lbl); ws.write(r, 1, val, ent[fmt]); ws.write(r, 2, fonte, f_txt)
    wb.define_name(nome, f"=Premissas!$B${r + 1}")
r = 3 + len(linhas)
ws.write(r, 0, "Margem por mês (R$)", f_bold); ws.write_formula(r, 1, "=liquido_loja-custo_servir", calc["rs2"]); ws.write_string(r, 2, "= líquido pela loja − custo de servir (R$ 29,72)", f_txt)
wb.define_name("margem", f"=Premissas!$B${r + 1}")
ws.write(r + 1, 0, "Valor retido por saída evitada (R$)", f_bold); ws.write_formula(r + 1, 1, "=margem*meses", calc["rs2"]); ws.write_string(r + 1, 2, "= margem × meses (R$ 89,16)", f_txt)
wb.define_name("valor_retido", f"=Premissas!$B${r + 2}")
ws.write(r + 2, 0, "Caminho A: WhatsApp usado por mês", f_bold); ws.write_formula(r + 2, 1, "=ROUNDUP(alvo_a_m+alvo_a_a,0)", calc["n"]); ws.write(r + 2, 2, "O A tem prioridade no WhatsApp (precisão de ~97%)", f_txt)
wb.define_name("wa_a", f"=Premissas!$B${r + 3}")
ws.write(r + 3, 0, "Caminho B: WhatsApp (vagas que sobram)", f_bold); ws.write_formula(r + 3, 1, "=cap_wa-wa_a", calc["n"]); ws.write_string(r + 3, 2, "= teto − Caminho A", f_txt)
wb.define_name("cont_wa", f"=Premissas!$B${r + 4}")

r += 6
ws.write(r, 0, "Uplift (hipótese; nunca 100%)", f_cab)
ws.write_row(r, 1, ["pessimista", "base", "otimista"], f_cab)
ws.write(r, 4, "O que é", f_cab)
ups = [("up_lt", "Caminho B · low-touch", "low_touch"), ("up_wa", "Caminho B · WhatsApp", "whatsapp"), ("up_cs", "Caminho B · CS", "cs")]
for j, (nome, rot, c) in enumerate(ups):
    rr = r + 1 + j
    ws.write(rr, 0, rot, f_lbl)
    for k, cen in enumerate(["pessimista", "base", "otimista"]):
        ws.write(rr, 1 + k, P["uplift_b"][cen][c], ent["pct"])
    ws.write(rr, 4, "Fração de quem ia sair, foi contatado e fica por causa do contato. Mesmos cenários do corte de Tecnologia", f_txt)
rr = r + 4
ws.write(rr, 0, "Caminho A · oferta na cobrança", f_lbl)
for k, cen in enumerate(["pessimista", "base", "otimista"]):
    ws.write(rr, 1 + k, P["uplift_a"][cen], ent["pct"])
ws.write(rr, 4, "Premissa do grupo: fração de quem ia sair que volta a ligar a renovação por causa da oferta", f_txt)
ws.set_column("D:D", 12); ws.set_column("E:E", 70)
LIN_UP = {"lt": r + 2, "wa": r + 3, "cs": r + 4, "a": r + 5}   # linha (1-based) de cada uplift
COL = ["B", "C", "D"]

# ------------------------------------------------------------------ aba ROI
w2 = wb.add_worksheet("ROI")
w2.set_column("A:A", 54); w2.set_column("B:D", 14); w2.set_column("E:E", 80)
w2.write("A1", f"Vitaliza · {GRUPO} · ROI de um mês do plano (todas as células são fórmulas)", f_tit)
w2.write_row("A3", ["Linha", "pessimista", "base", "otimista", "Fórmula"], f_cab)


def up(t, k):
    return f"Premissas!{COL[k]}{LIN_UP[t]}"


linhas2 = [
    ("Caminho B (modelo): saídas evitadas", lambda k: f"=cont_cs*prec_cs*{up('cs', k)}+cont_wa*prec_wa*{up('wa', k)}+cont_lt*prec_lt*{up('lt', k)}", "n1", "Σ contatos × precisão × uplift do canal"),
    ("Caminho B: valor retido", lambda k: "=B4*valor_retido".replace("B4", f"{COL[k]}4"), "rs", "saídas evitadas × R$ 89,16"),
    ("Caminho B: custo dos contatos", lambda k: "=cont_cs*custo_cs+cont_wa*custo_wa+cont_lt*custo_lt+custo_fixo_b", "rs", "CS + WhatsApp + low-touch + custo fixo do B (R$ 0 no cenário do grupo); sem oferta com custo no B"),
    ("Caminho B: líquido", lambda k: f"={COL[k]}5-{COL[k]}6", "rs", "valor − custo"),
    ("Caminho A (cobrança): renovações recuperadas", lambda k: f"=(alvo_a_m*saida_a_m+alvo_a_a*saida_a_a)*{up('a', k)}", "n1", "alvo × saída sem ação × uplift"),
    ("Caminho A: valor retido", lambda k: f"={COL[k]}8*valor_retido", "rs", "recuperadas × R$ 89,16"),
    ("Caminho A: custo da oferta", lambda k: f"=(alvo_a_m*saida_a_m*{up('a', k)}+alvo_a_m*(1-saida_a_m))*oferta_mensal+(alvo_a_a*saida_a_a*{up('a', k)}+alvo_a_a*(1-saida_a_a))*oferta_anual", "rs", "oferta para quem volta e para quem ficaria de qualquer jeito (conservador)"),
    ("Caminho A: custo dos contatos", lambda k: "=(alvo_a_m+alvo_a_a)*(custo_wa+custo_lt)", "rs", "WhatsApp + e-mail na cobrança"),
    ("Caminho A: líquido", lambda k: f"={COL[k]}9-{COL[k]}10-{COL[k]}11", "rs", "valor − oferta − contatos"),
    ("GenAI (mensagens do mês)", lambda k: "=(cont_cs+cont_wa+cont_lt+wa_a)*custo_genai", "rs", "mensagens × custo por mensagem"),
    ("Custo total", lambda k: f"={COL[k]}6+{COL[k]}10+{COL[k]}11+{COL[k]}13", "rs", "B + A + GenAI (teto: R$ 40 mil)"),
    ("Valor retido total", lambda k: f"={COL[k]}5+{COL[k]}9", "rs", ""),
    ("Líquido total por mês", lambda k: f"={COL[k]}15-{COL[k]}14", "rs", "valor − custo"),
    ("Retorno (líquido ÷ custo)", lambda k: f"={COL[k]}16/{COL[k]}14", "x", "(receita preservada − custo) ÷ custo"),
]
for i, (rot, form, fmt, expl) in enumerate(linhas2):
    rr = 3 + i
    negrito = rot.startswith(("Líquido total", "Retorno"))
    w2.write(rr, 0, rot, f_bold if negrito else f_lbl)
    for k in range(3):
        w2.write_formula(rr, 1 + k, form(k), (calc_b if negrito else calc)[fmt])
    w2.write(rr, 4, expl, f_txt)
r = 3 + len(linhas2) + 1
w2.write(r, 0, "Ponto de equilíbrio (o uplift que paga a operação)", f_cab); w2.write_row(r, 1, ["valor", "", "", "Fórmula"], f_cab)
eq = [
    ("Caminho B: uplift médio mínimo", "=C6/((cont_cs*prec_cs+cont_wa*prec_wa+cont_lt*prec_lt)*valor_retido)", "pct", "custo do B ÷ (quem ia sair entre os contatados × R$ 89,16)"),
    ("Caminho B: uplift mínimo do WhatsApp", "=custo_wa/(prec_wa*valor_retido)", "pct", "R$ 0,40 ÷ (precisão × R$ 89,16)"),
    ("Caminho A: uplift mínimo", "=(alvo_a_m*(1-saida_a_m)*oferta_mensal+alvo_a_a*(1-saida_a_a)*oferta_anual+C11)/(alvo_a_m*saida_a_m*(valor_retido-oferta_mensal)+alvo_a_a*saida_a_a*(valor_retido-oferta_anual))", "pct", "custos que não dependem do uplift ÷ ganho líquido por ponto de uplift"),
    ("Valor de 1 WhatsApp no Caminho A (base)", "=(C9-(alvo_a_m*saida_a_m*Premissas!C%d)*oferta_mensal-(alvo_a_a*saida_a_a*Premissas!C%d)*oferta_anual)/wa_a" % (LIN_UP["a"], LIN_UP["a"]), "rs2", "ganho líquido da oferta ÷ mensagens"),
    ("Valor de 1 WhatsApp no Caminho B (base)", "=prec_wa*Premissas!C%d*valor_retido" % LIN_UP["wa"], "rs2", "precisão × uplift × R$ 89,16"),
    ("Perda se o uplift for zero: Caminho A", "=alvo_a_m*(1-saida_a_m)*oferta_mensal+alvo_a_a*(1-saida_a_a)*oferta_anual+C11", "rs", "o pior caso do A"),
    ("Perda se o uplift for zero: Caminho B", "=C6", "rs", "o pior caso do B"),
]
for i, (rot, form, fmt, expl) in enumerate(eq):
    w2.write(r + 1 + i, 0, rot, f_lbl); w2.write_formula(r + 1 + i, 1, form, calc[fmt]); w2.write(r + 1 + i, 4, expl, f_txt)
rs_ = r + 9
w2.write(rs_, 0, "Sensibilidade: custo fixo do B do guia do professor", f_cab); w2.write_row(rs_, 1, ["pessimista", "base", "otimista", "Fórmula"], f_cab)
w2.write(rs_ + 1, 0, "Caminho B: líquido com o custo fixo do guia", f_lbl)
for k in range(3):
    w2.write_formula(rs_ + 1, 1 + k, f"={COL[k]}7-custo_fixo_guia", calc["rs"])
w2.write(rs_ + 1, 4, "líquido do B − custo fixo do guia", f_txt)
w2.write(rs_ + 2, 0, "Plano (A + B): líquido com o custo fixo do guia", f_lbl)
for k in range(3):
    w2.write_formula(rs_ + 2, 1 + k, f"={COL[k]}16-custo_fixo_guia", calc["rs"])
w2.write(rs_ + 2, 4, "líquido total − custo fixo do guia", f_txt)
w2.write(rs_ + 3, 0, "Caminho B: uplift médio para empatar com o custo do guia", f_lbl)
w2.write_formula(rs_ + 3, 1, "=(cont_cs*custo_cs+cont_wa*custo_wa+cont_lt*custo_lt+custo_fixo_guia)/((cont_cs*prec_cs+cont_wa*prec_wa+cont_lt*prec_lt)*valor_retido)", calc["pct"])
w2.write(rs_ + 3, 4, "(contatos + custo fixo) ÷ (quem ia sair entre os contatados × R$ 89,16)", f_txt)
w2.write(rs_ + 4, 0, "GenAI no plano pago (R$ por mês)", f_lbl)
w2.write_formula(rs_ + 4, 2, "=(cont_cs+cont_wa+cont_lt+wa_a)*(tok_in*preco_in+tok_out*preco_out)/1000000*cambio", calc["rs2"])
w2.write(rs_ + 4, 4, "mensagens × (tokens × preço) × câmbio; no piloto, plano gratuito (R$ 0). A API roda no computador: servidor R$ 0 no piloto; escalar está nos R$ 38 mil", f_txt)
rk = rs_ + 6
w2.write(rk, 0, "KPIs (valor esperado no cenário base)", f_cab); w2.write_row(rk, 1, ["Caminho A", "Caminho B", "Total", "Fórmula"], f_cab)
kpis = [
    ("Retenção em 60 dias sem ação", "=1-(alvo_a_m*saida_a_m+alvo_a_a*saida_a_a)/(alvo_a_m+alvo_a_a)",
     "=1-(cont_cs*prec_cs+cont_wa*prec_wa+cont_lt*prec_lt)/(cont_cs+cont_wa+cont_lt)", None, "pct", "1 − quem ia sair ÷ tratados"),
    ("Retenção em 60 dias com a ação", "=1-((alvo_a_m*saida_a_m+alvo_a_a*saida_a_a)-C8)/(alvo_a_m+alvo_a_a)",
     "=1-((cont_cs*prec_cs+cont_wa*prec_wa+cont_lt*prec_lt)-C4)/(cont_cs+cont_wa+cont_lt)", None, "pct", "1 − (quem ia sair − saídas evitadas) ÷ tratados"),
    ("Custo por saída evitada (R$)", "=(C10+C11)/C8", "=C6/C4", "=C14/(C4+C8)", "rs2", "custo ÷ saídas evitadas (comparar com R$ 89,16 retidos e o CAC de R$ 118)"),
    ("Líquido por mês (R$)", "=C12", "=C7", "=C16", "rs", "valor retido − custo"),
]
for i, (rot, fa, fb, ft, fmt, expl) in enumerate(kpis):
    w2.write(rk + 1 + i, 0, rot, f_lbl)
    for j, f in enumerate([fa, fb, ft]):
        if f:
            w2.write_formula(rk + 1 + i, 1 + j, f, calc[fmt])
    w2.write(rk + 1 + i, 4, expl, f_txt)
w2.write(rk + 5, 0, "Uplift contra o controle (premissa do base)", f_lbl)
w2.write_formula(rk + 5, 1, f"=Premissas!C{LIN_UP['a']}", calc["pct"]); w2.write_formula(rk + 5, 2, f"=Premissas!C{LIN_UP['wa']}", calc["pct"])
w2.write(rk + 5, 4, "(saída do controle − saída do tratado) ÷ saída do controle; controle sorteado de 20% no A e 10% no B (B: valor do WhatsApp)", f_txt)
w2.write(rk + 6, 0, "Payback", f_lbl); w2.write_string(rk + 6, 3, "1º mês", f_lbl)
w2.write(rk + 6, 4, "sem investimento inicial: modelo, API e GenAI já existem", f_txt)
r = rk + 8 - 9
w2.write(r + 9, 0, "Fonte de cada premissa: aba Premissas. Números de origem: saidas/negocios/numeros_negocios.json "
         "(src/entrega/dados_negocios.py) e saidas/graficos_modelo/corte.json.", f_txt)
wb.close()
print("gravado:", SAIDA.relative_to(RAIZ))
