r"""Planilha do ROI com fórmulas abertas (anexo do board deck): troque uma premissa e o resultado muda.

Uso (na raiz, depois de src/entrega/dados_negocios.py):  .venv\Scripts\python src\entrega\planilha_roi.py
Grava saidas/negocios/Vitaliza_G10_ROI.xlsx. As premissas (células azuis) vêm de saidas/negocios/numeros_negocios.json;
todo resultado é fórmula. O XlsxWriter grava as fórmulas com o valor 0, e as prévias (Mac, Drive) mostram esse zero. Por
isso, no fim, o script abre o arquivo no Excel (Windows), recalcula, salva e confere os valores salvos com o JSON. Sem
Excel na máquina, ele para com erro: abra o arquivo no Excel, recalcule (Ctrl+Alt+F9), salve e rode com --conferir.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from xml.etree import ElementTree
from pathlib import Path

import xlsxwriter

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import GRUPO  # noqa: E402

inteiro = lambda v: f"{v:,.0f}".replace(",", ".")  # noqa: E731

N = json.loads((RAIZ / "saidas" / "negocios" / "numeros_negocios.json").read_text(encoding="utf-8"))
SAIDA = RAIZ / "saidas" / "negocios" / "Vitaliza_G10_ROI.xlsx"
P, A, B = N["premissas"], N["caminho_a"], N["caminho_b"]


def recalcular_no_excel(arquivo):
    """Abre uma cópia no Excel, recalcula tudo e salva: as fórmulas ficam, e os valores vão gravados no arquivo."""
    copia = Path(tempfile.mkdtemp()) / arquivo.name
    shutil.copy(arquivo, copia)
    ps = ("$ErrorActionPreference='Stop'; $x = New-Object -ComObject Excel.Application; $x.Visible=$false; $x.DisplayAlerts=$false; "
          "try { $w=$x.Workbooks.Open($env:ROI_XLSX); $x.CalculateFull(); $w.Save(); $w.Close($true) } finally { $x.Quit() }")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, env={**os.environ, "ROI_XLSX": str(copia)})
    shutil.copy(copia, arquivo)
    shutil.rmtree(copia.parent, ignore_errors=True)


def valores_salvos(arquivo):
    """Lê direto do .xlsx (sem recalcular) o valor salvo de cada fórmula: {(aba, célula): texto}."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    out = {}
    with zipfile.ZipFile(arquivo) as z:
        for i, aba in enumerate(["Premissas", "ROI"], 1):
            for c in ElementTree.fromstring(z.read(f"xl/worksheets/sheet{i}.xml")).iterfind(".//m:c", ns):
                if c.find("m:f", ns) is not None:
                    v = c.find("m:v", ns)
                    out[aba, c.get("r")] = None if v is None else v.text
    return out


def conferir(arquivo):
    v = valores_salvos(arquivo)
    S = N["sensibilidade_anual"]
    esperado = {}
    for col, c in zip("BCD", ["pessimista", "base", "otimista"]):
        esperado[f"{col}16"] = N["roi"][c]["total"]["liquido"]
        esperado[f"{col}43"] = S["liquido_A"][c]
        esperado[f"{col}44"] = S["liquido_total"][c]
    esperado["B50"] = N["teste"]["por_grupo_A"]
    for col, c in zip("BCD", ["pessimista", "base", "otimista"]):
        esperado[f"{col}58"] = N["infraestrutura"]["queda_churn_pp"][c]
    esperado["C13"] = N["infraestrutura"]["total_reais"]
    esperado["C32"] = N["infraestrutura"]["genai_lote_reais"]
    esperado["D32"] = N["genai_pago"]["lote"]["reais_mes_uma_por_pessoa_calculado"]
    for cel, e in esperado.items():
        salvo = float(v["ROI", cel] or 0)
        e = float(e)
        if abs(salvo - e) > 0.02:
            raise SystemExit(f"valor salvo errado em ROI!{cel}: {salvo} (esperado {e}). Recalcule no Excel e salve.")
    zeros = [f"{a}!{c}" for (a, c), x in v.items() if x is None or (re.fullmatch(r"-?[\d.]+(E-?\d+)?", x) and float(x) == 0)]
    print(f"valores salvos no arquivo: {len(v)} fórmulas; líquido base (ROI!C16) = {float(v['ROI', 'C16']):.2f}; "
          f"com valor zero ou vazio: {zeros}")


if "--conferir" in sys.argv:
    conferir(SAIDA)
    raise SystemExit

wb = xlsxwriter.Workbook(SAIDA)
f_tit = wb.add_format({"bold": True, "font_size": 14})
f_cab = wb.add_format({"bold": True, "bottom": 1, "bg_color": "#F4F4F2", "text_wrap": True, "valign": "top"})
f_txt = wb.add_format({"text_wrap": True, "valign": "top", "font_color": "#666666"})
f_lbl = wb.add_format({"valign": "top"})
f_bold = wb.add_format({"bold": True})
ent = {"rs": wb.add_format({"font_color": "#0000FF", "num_format": "R$ #,##0.00"}),
       "usd": wb.add_format({"font_color": "#0000FF", "num_format": "\"US$\" #,##0.00"}),
       "pct": wb.add_format({"font_color": "#0000FF", "num_format": "0.0%"}),
       "n": wb.add_format({"font_color": "#0000FF", "num_format": "#,##0"}),
       "n1": wb.add_format({"font_color": "#0000FF", "num_format": "#,##0.0"})}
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
    ("combinacoes", "GenAI em lote: chamadas por mês (uma por combinação)", N["genai_pago"]["lote"]["combinacoes"], "n", "Lote de 30/09 (src/build_lote.py, saidas/lote/resumo_lote.json): 4.976 contatados em 94 combinações de segmento, faixa, canal, motivos e plano"),
    ("preco_in", "Gemini pago: US$ por 1 milhão de tokens de entrada", N["genai_pago"]["preco_usd_por_milhao"]["entrada"], "usd", "gemini-3.5-flash-lite, aba Standard: aistudio.google.com/docs/pricing, consultada em 13/12/2026"),
    ("preco_out", "Gemini pago: US$ por 1 milhão de tokens de saída", N["genai_pago"]["preco_usd_por_milhao"]["saida"], "usd", "idem (inclui tokens de raciocínio)"),
    ("tok_in", "Tokens de entrada por chamada (média das combinações)", N["genai_pago"]["lote"]["tokens_entrada_por_combinacao"], "n1", f"{inteiro(N['genai_pago']['lote']['caracteres_prompt'])} caracteres dos 94 prompts ÷ 94 ÷ 4 caracteres por token"),
    ("tok_out", "Tokens de saída por chamada (média das combinações)", N["genai_pago"]["lote"]["tokens_saida_por_combinacao"], "n1", f"{inteiro(N['genai_pago']['lote']['caracteres_resposta'])} caracteres das 94 respostas ÷ 94 ÷ 4"),
    ("tok_in_p", "Comparação: tokens de entrada por pessoa", N["genai_pago"]["lote"]["caracteres_prompt_por_pessoa"] / 4, "n1", "Se fosse uma chamada por pessoa: média dos prompts pesada pelo número de pessoas de cada combinação ÷ 4"),
    ("tok_out_p", "Comparação: tokens de saída por pessoa", N["genai_pago"]["lote"]["caracteres_resposta_por_pessoa"] / 4, "n1", "idem, respostas"),
    ("servidor_usd", "Servidor na nuvem para a API e o lote (US$ por mês)", N["infraestrutura"]["servidor_usd"], "usd", "AWS Lightsail, Linux, 2 GB, 2 vCPUs, 60 GB SSD: aws.amazon.com/lightsail/pricing, consultada em 18/12/2026"),
    ("pagantes", "Pagantes em 30/09 (para a queda do churn)", N["infraestrutura"]["pagantes"], "n", "Base de 30/09 (numeros_entrega.json)"),
    ("churn_atual", "Churn médio por mês, jan a set/2026", N["infraestrutura"]["churn_2026"] / 100, "pct", "Enunciado do case (série mensal reconstruída em src/entrega/dados.py)"),
    ("cambio", "Câmbio (R$ por US$)", N["genai_pago"]["cambio"], "rs", "Premissa do grupo; trocar pela cotação do dia"),
    ("custo_fixo_b", "Custo fixo do Caminho B por mês (R$)", 0, "rs", "Cenário do grupo: R$ 0 (modelo, API e Gemini já existem e não têm custo mensal). Troque para testar"),
    ("custo_fixo_guia", "Sensibilidade: custo fixo do B no guia do professor (R$)", P["custo_fixo_b_guia"], "rs", "Guia do Artefato 2: R$ 18 mil/mês de infraestrutura + 1 engenheiro (~R$ 240 mil/ano ÷ 12). Não existe no nosso case"),
    ("teto_crm", "Orçamento de CRM por mês (R$)", P["teto_crm"], "rs", "Enunciado: inclui descontos e GenAI"),
    ("controle_a", "Teste: parte sorteada do Caminho A que não recebe nada", P["controle_a"], "pct", "Decisão de 15/12 (revisão do PR #15): 30%, para ler o A na semana 10. Antes, 20%"),
    ("controle_b", "Teste: parte sorteada do Caminho B que não recebe nada", P["controle_b"], "pct", "Decisão de 13/12"),
    ("semanas_teste", "Teste: semanas de controle do A até a leitura", 6, "n", "O A entra no ar na semana 4 e é lido na semana 10"),
    ("up_anual_sens", "Sensibilidade: uplift da oferta no anual", 0, "pct", "Em agosto, o mês grátis não mudou o desligamento do anual (docs/caracterizacao.md, seção 4)"),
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
    ("Caminho A: custo dos contatos", lambda k: "=(alvo_a_m+alvo_a_a)*custo_wa", "rs", "WhatsApp na cobrança (o mesmo canal do lote)"),
    ("Caminho A: líquido", lambda k: f"={COL[k]}9-{COL[k]}10-{COL[k]}11", "rs", "valor − oferta − contatos"),
    ("Infraestrutura: servidor + GenAI em lote", lambda k: "=servidor_usd*cambio+combinacoes*(tok_in*preco_in+tok_out*preco_out)/1000000*cambio", "rs", "servidor na nuvem + uma chamada do Gemini (plano pago) por combinação; fora do A e do B"),
    ("Custo total", lambda k: f"={COL[k]}6+{COL[k]}10+{COL[k]}11+{COL[k]}13", "rs", "B + A + infraestrutura (teto: R$ 40 mil)"),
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
    w2.write_formula(rs_ + 2, 1 + k, f"={COL[k]}16-custo_fixo_guia+servidor_usd*cambio", calc["rs"])
w2.write(rs_ + 2, 4, "líquido total − custo fixo do guia (que já inclui a infraestrutura: o servidor sai da conta)", f_txt)
w2.write(rs_ + 3, 0, "Caminho B: uplift médio para empatar com o custo do guia", f_lbl)
w2.write_formula(rs_ + 3, 1, "=(cont_cs*custo_cs+cont_wa*custo_wa+cont_lt*custo_lt+custo_fixo_guia)/((cont_cs*prec_cs+cont_wa*prec_wa+cont_lt*prec_lt)*valor_retido)", calc["pct"])
w2.write(rs_ + 3, 4, "(contatos + custo fixo) ÷ (quem ia sair entre os contatados × R$ 89,16)", f_txt)
w2.write(rs_ + 4, 0, "GenAI em lote, plano pago (R$ por mês) · se fosse uma por pessoa", f_lbl)
w2.write_formula(rs_ + 4, 2, "=combinacoes*(tok_in*preco_in+tok_out*preco_out)/1000000*cambio", calc["rs2"])
w2.write_formula(rs_ + 4, 3, "=(cont_cs+cont_wa+cont_lt+wa_a)*(tok_in_p*preco_in+tok_out_p*preco_out)/1000000*cambio", calc["rs2"])
w2.write(rs_ + 4, 4, "C: chamadas × (tokens × preço) × câmbio, uma por combinação (no plano gratuito, R$ 0). D: uma chamada por pessoa, para comparar", f_txt)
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
w2.write(rk + 5, 4, "(saída do controle − saída do tratado) ÷ saída do controle; controle sorteado de 30% no A e 10% no B (B: valor do WhatsApp)", f_txt)
w2.write(rk + 6, 0, "Payback (cenário base)", f_lbl); w2.write_formula(rk + 6, 3, '=IF(C16>0,"1º mês","não se paga")', f_lbl, N["infraestrutura"]["payback"]["base"])
w2.write(rk + 6, 4, "sem investimento inicial (modelo, API e lote já existem); o servidor e a GenAI entram todo mês no custo. Se o líquido do mês é positivo, paga no 1º mês", f_txt)
# sensibilidade: a oferta do anual não funciona
ra_ = rk + 8
w2.write(ra_, 0, "Sensibilidade: a oferta não funciona no anual", f_cab); w2.write_row(ra_, 1, ["pessimista", "base", "otimista", "Fórmula"], f_cab)
sens = [
    ("Caminho A: líquido", lambda k: f"=alvo_a_m*saida_a_m*{up('a', k)}*(valor_retido-oferta_mensal)+alvo_a_a*saida_a_a*up_anual_sens*(valor_retido-oferta_anual)-$B$25", "ganho do mensal (e do anual, com o uplift da aba Premissas) − custos que não dependem do uplift (B25)"),
    ("Plano (A + B): líquido", lambda k: f"={COL[k]}{ra_ + 2}+{COL[k]}7-{COL[k]}13", "A nessa hipótese + líquido do B − GenAI"),
]
for i, (rot, form, expl) in enumerate(sens):
    w2.write(ra_ + 1 + i, 0, rot, f_lbl)
    for k in range(3):
        w2.write_formula(ra_ + 1 + i, 1 + k, form(k), calc["rs"])
    w2.write(ra_ + 1 + i, 4, expl, f_txt)
um = [
    ("Parte do valor do A que vem do anual", "=alvo_a_a*saida_a_a/(alvo_a_m*saida_a_m+alvo_a_a*saida_a_a)", "pct", "recuperadas do anual ÷ recuperadas do A (mesmo uplift nos dois planos)"),
    ("Uplift mínimo do mensal para o A se pagar sozinho", "=B25/(alvo_a_m*saida_a_m*(valor_retido-oferta_mensal))", "pct", "custos fixos do A ÷ ganho do mensal por ponto de uplift"),
    ("Valor de 1 WhatsApp no A, sem efeito no anual (base)", "=alvo_a_m*saida_a_m*Premissas!C%d*(valor_retido-oferta_mensal)/wa_a" % LIN_UP["a"], "rs2", "comparar com o valor de 1 WhatsApp no B (B24)"),
]
for i, (rot, form, fmt, expl) in enumerate(um):
    w2.write(ra_ + 3 + i, 0, rot, f_lbl); w2.write_formula(ra_ + 3 + i, 1, form, calc[fmt]); w2.write(ra_ + 3 + i, 4, expl, f_txt)
# teste do A
rt_ = ra_ + 7
w2.write(rt_, 0, "Teste do Caminho A (o ROI acima não desconta o controle)", f_cab); w2.write_row(rt_, 1, ["valor", "", "", "Fórmula"], f_cab)
pa = "(1-B35)"
teste = [
    ("Pessoas por grupo para ver o uplift base", f"=ROUNDUP((1.96+0.84)^2*({pa}*B35+{pa}*(1-C{{u}})*(1-{pa}*(1-C{{u}})))/({pa}*C{{u}})^2,0)".replace("C{u}", f"Premissas!C{LIN_UP['a']}"), "n", "duas proporções, 95% e poder de 80%"),
    ("Pessoas no controle até a leitura", "=ROUNDDOWN((alvo_a_m+alvo_a_a)*controle_a*semanas_teste/(365.25/12/7),0)", "n", "alvo do mês × controle × semanas ÷ 4,35 semanas por mês"),
    ("Líquido do A durante o teste (base)", "=C12*(1-controle_a)", "rs", "quem está no controle não recebe a oferta e não gera ganho"),
    ("Líquido do B durante o teste (base)", "=C7*(1-controle_b)", "rs", "idem, com 10% de controle"),
    ("Plano durante o teste (base)", f"=B{rt_ + 4}+B{rt_ + 5}-C13", "rs", "A + B durante o teste − infraestrutura"),
]
for i, (rot, form, fmt, expl) in enumerate(teste):
    w2.write(rt_ + 1 + i, 0, rot, f_lbl); w2.write_formula(rt_ + 1 + i, 1, form, calc[fmt]); w2.write(rt_ + 1 + i, 4, expl, f_txt)
rq = rt_ + 7
w2.write(rq, 0, "Quanto o churn cai (pontos percentuais por mês)", f_cab); w2.write_row(rq, 1, ["pessimista", "base", "otimista", "Fórmula"], f_cab)
w2.write(rq + 1, 0, "Saídas evitadas por mês (A + B)", f_lbl)
w2.write(rq + 2, 0, "Queda do churn (pontos percentuais)", f_lbl)
w2.write(rq + 3, 0, "Churn por mês com o plano", f_lbl)
for k in range(3):
    w2.write_formula(rq + 1, 1 + k, f"={COL[k]}4+{COL[k]}8", calc["n1"])
    w2.write_formula(rq + 2, 1 + k, f"=100*{COL[k]}{rq + 2}/pagantes", wb.add_format({"num_format": "0.00"}))
    w2.write_formula(rq + 3, 1 + k, f"=churn_atual-{COL[k]}{rq + 2}/pagantes", calc["pct"])
w2.write(rq + 1, 4, "Caminho B + Caminho A", f_txt)
w2.write(rq + 2, 4, "saídas evitadas ÷ pagantes de 30/09 × 100", f_txt)
w2.write(rq + 3, 4, "churn médio de 2026 − queda (supõe o plano inteiro no ar, sem o controle)", f_txt)
r = rq + 5 - 9
w2.write(r + 9, 0, "Fonte de cada premissa: aba Premissas. Números de origem: saidas/negocios/numeros_negocios.json "
         "(src/entrega/dados_negocios.py) e saidas/graficos_modelo/corte.json.", f_txt)
wb.close()
recalcular_no_excel(SAIDA)
conferir(SAIDA)
print("gravado:", SAIDA.relative_to(RAIZ))
