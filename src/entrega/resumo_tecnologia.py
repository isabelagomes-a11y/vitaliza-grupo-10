"""Resumo executivo de Tecnologia da semana 10 (modelo de churn, corte, API e mensagem por GenAI), em .docx e .md.

Uso (na raiz do projeto, depois de src/build_modelo.py e src/build_corte.py):  python src/entrega/resumo_tecnologia.py
Grava saidas/entrega_semana10/resumo_executivo_tecnologia.docx e docs/resumo_executivo_tecnologia.md, com o mesmo
texto (os dois saem da mesma lista de blocos). O PDF sai pelo Word (Salvar como PDF).

Os números vêm dos arquivos do modelo, sem recalcular nada:
- saidas/graficos_modelo/comparacao_modelos.csv, variaveis_modelo.csv, corte.json, corte_matriz_confusao_metricas.csv
- saidas/modelo/logistica_enxuta.json (pesos e AUC do modelo salvo)
Os que só existem no texto de docs/modelo.md (seções 1 a 3 e 9.2) ou em decisoes.md (12 e 13/12) ficam em FIXOS,
com a origem ao lado. O exemplo do /prever é a resposta de src/testar_api.py para o exemplo do /docs; a frase do
Gemini é a do teste de 13/12 (o script não chama o Gemini).
"""
import csv
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import GRUPO, INTEGRANTES, RAIZ, br, inteiro  # noqa: E402

GM = RAIZ / "saidas" / "graficos_modelo"
SAIDA_DOCX = RAIZ / "saidas" / "entrega_semana10" / "resumo_executivo_tecnologia.docx"
SAIDA_MD = RAIZ / "docs" / "resumo_executivo_tecnologia.md"
TINTA, TINTA_2, BRANCO = RGBColor(0x19, 0x19, 0x19), RGBColor(0x66, 0x66, 0x66), RGBColor(0xFF, 0xFF, 0xFF)

# números que estão só no texto das fontes (não há CSV/JSON com eles)
FIXOS = {
    "treino_n": 11965, "treino_taxa": 8.5,           # docs/modelo.md, seção 2 (nb §1)
    "auc_com_renovacao": "0,93",                      # docs/modelo.md, seção 1; decisoes.md 12/12
    "caminho_a_saem": "96% a 99%",                    # docs/modelo.md, seção 1
    "auc_cv_com_saude": "0,855", "auc_cv_sem_saude": "0,850",  # docs/modelo.md, seção 3 (nb §4)
    "auc_idade_sexo": "0,48 a 0,51",                  # docs/modelo.md, seção 3: idade 0,484/0,489, sexo 0,505/0,492
    "candidatas": 42,                                 # docs/modelo.md, seções 3 e 6
    "auc_cobranca_60d": "0,671",                      # docs/modelo.md, seção 7
    "saida_rua_video": None,                          # vem de corte.json
    # conferidos na revisão do PR #14 (comentários do Roberto); ainda não há CSV/JSON com eles
    "repetidos": 9975,                                # pessoas da validação (31/07) que também estavam no treino (31/05)
    "alto_sem_motivo": 1056,                          # risco alto em 30/09, sem "Sem treino", sem motivo de ação
    "auc_mensal": "0,667", "auc_anual": "0,952",      # AUC na validação, por plano
    "negocios_wa": 1200, "negocios_custo": 1126, "negocios_vagas_a": 300,  # Caminho B no plano de Negócios
    "testes_api": 9,                                  # src/testar_api.py: 9 casos, todos passam (rodado em 13/12)
}
GEMINI_13DEZ = ("Bateu a meta da corrida e agora sente falta de um novo horizonte para o próximo treino ao ar livre? "
                "Que tal traçar um novo desafio leve para esta semana e voltar a registrar seus passos por aqui? "
                "Vamos juntos rumo à sua próxima conquista!")


def ler_csv(nome):
    with open(GM / nome, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def pct(x, casas=1):
    return br(100 * x, casas) + "%"


def num(x, casas=3):
    return br(x, casas)


# ------------------------------------------------------------------ números
modelos = {(r["conjunto"], r["modelo"]): r for r in ler_csv("comparacao_modelos.csv")}
variaveis = {r["variavel"]: r for r in ler_csv("variaveis_modelo.csv")}
matriz = ler_csv("corte_matriz_confusao_metricas.csv")
corte = json.loads((GM / "corte.json").read_text(encoding="utf-8").replace("NaN", "null"))
salvo = json.loads((RAIZ / "saidas" / "modelo" / "logistica_enxuta.json").read_text(encoding="utf-8"))

ENX = "enxuta (10)"
log = modelos[(ENX, "Regressão logística")]
auc_val = float(log["auc_validacao"])
assert abs(auc_val - salvo["auc_validacao"]) < 1e-4 and abs(auc_val - corte["validacao"]["auc"]) < 1e-4
val, plano = corte["validacao"], corte["plano_30set"]
seg_score = {s["segmento"]: s for s in corte["score_por_segmento"]}
erros = {s["segmento"]: s for s in corte["erros_por_segmento"]}
alto, medio, ninguem = matriz
peso = salvo["pesos_padronizados"]


def saida_com_sem(v):
    """'16,6% × 1,2%' a partir da evidência de variaveis_modelo.csv."""
    m = re.search(r"saída ([\d,]+%) × ([\d,]+%)", variaveis[v]["evidencia"])
    return f"{m.group(1)} × {m.group(2)}".replace("100,0%", "100%")


# ------------------------------------------------------------------ texto (mesma lista para .docx e .md)
B = []  # blocos: (tipo, ...)


def h(t):
    B.append(("h", t))


def par(t, pequeno=False):
    B.append(("p", t, pequeno))


def itens(lista, numerada=False):
    B.append(("ul", lista, numerada))


def tabela(cab, linhas, larguras):
    B.append(("t", cab, linhas, larguras))


def figura(arq, largura, legenda):
    B.append(("f", arq, largura, legenda))


TITULO = "Quem vai sair nos próximos 60 dias: o modelo de churn da Vitaliza"
SUB = f"Resumo executivo de Tecnologia · semana 10 · {GRUPO} · dezembro de 2026"

h("1. A pergunta e a resposta")
itens([
    "**A pergunta:** entre os assinantes pagantes, quem vai sair nos próximos 60 dias?",
    f"**A resposta:** uma regressão logística com 10 informações que a Vitaliza já tem. Em um período que o modelo nunca "
    f"viu, ela ordena o risco com **AUC {num(auc_val)}** (0,5 seria sortear; 1, acertar sempre).",
    f"**Quem desligou a renovação automática já decidiu sair** ({FIXOS['caminho_a_saem']} dos que têm cobrança em 60 dias "
    f"saem). Essa pessoa não precisa de modelo: vai para uma regra, o **Caminho A** (oferta na hora da cobrança). O modelo "
    f"cuida de quem ainda não decidiu. Em 30/09, {inteiro(corte['fotos']['score_caminho_a'])} pessoas no Caminho A e "
    f"{inteiro(seg_score['Total']['caminho_b'])} com score.",
])

h("2. Como garantimos que o modelo funciona fora do treino")
mods = [("Regressão logística", "logística"), ("Rede neural", "rede neural"), ("Árvore de decisão", "árvore podada"),
        ("XGBoost", "XGBoost"), ("Random Forest", "Random Forest")]
dist = "; ".join(f"{nome} {num(float(modelos[(ENX, m)]['treino_menos_validacao']))}" for m, nome in mods)
sem_lim = modelos[(ENX, "Árvore sem limite (exemplo de sobreajuste)")]
comp_log, comp_xgb = modelos[("completa (42)", "Regressão logística")], modelos[("completa (42)", "XGBoost")]
itens([
    f"**Treinamos no passado e medimos no futuro**, como o modelo será usado: treino na foto de 31/05/2026 "
    f"({inteiro(FIXOS['treino_n'])} assinantes, {br(FIXOS['treino_taxa'])}% saíram) e medição na de 31/07 "
    f"({inteiro(val['caminho_b'])}, {pct(val['taxa'])} saíram), a última com resultado conhecido antes do corte. "
    "As variáveis e os ajustes foram escolhidos só no treino; o tipo de modelo e o corte, na foto de 31/07. E "
    f"{inteiro(FIXOS['repetidos'])} das {inteiro(val['caminho_b'])} pessoas ({pct(FIXOS['repetidos'] / val['caminho_b'], 0)}) "
    "também estavam no treino, em outra data: o que é novo é o período, não as pessoas.",
    "**Comparação justa:** os 5 modelos vistos em aula, com as mesmas 10 variáveis. **Regra fixada antes de medir:** "
    "diferença de AUC menor que 0,01 é empate, e no empate fica o mais explicável. Logística "
    f"{num(auc_val)}, rede neural {num(float(modelos[(ENX, 'Rede neural')]['auc_validacao']))} e XGBoost "
    f"{num(float(modelos[(ENX, 'XGBoost')]['auc_validacao']))}: empate. Só a logística dá um peso por informação, que "
    "explica o motivo de cada cliente.",
    f"**Sobreajuste (decorar o treino):** a distância entre a AUC do treino e a da validação é a menor na logística ({dist}). "
    f"Uma árvore sem limite tira {num(float(sem_lim['auc_treino']))} no treino e {num(float(sem_lim['auc_validacao']))} "
    "na validação: decorou.",
    f"**Menos é mais:** com todas as {FIXOS['candidatas']} variáveis candidatas, a logística tira "
    f"{num(float(comp_log['auc_validacao']))} e o melhor modelo, {num(float(comp_xgb['auc_validacao']))} (XGBoost); "
    "dentro do empate. Ficamos com 10.",
])
figura(GM / "explicabilidade_desempenho.png", 12.5,
       "Fig. 1. AUC na validação de 31/07 por modelo, com 10 e com 42 variáveis. Fonte: comparacao_modelos.csv.")

h("3. As 10 informações que o modelo usa")
par("Cada informação entrou com um número e uma frase de negócio; sem a frase, saía. **Motivo de ação** é algo sobre o "
    "que a Vitaliza pode agir e vira o motivo da mensagem. **Contexto** ajusta o risco, mas nunca vira motivo (não se pede "
    "a ninguém que troque de celular). O peso mostra quanto cada uma muda o risco, todas na mesma escala; nenhuma tem "
    "sinal contrário ao esperado.")
LINHAS_VAR = [
    ("mensal", "Plano mensal", "contexto", "Decide todo mês se continua; o anual, só na renovação"),
    ("anual_na_janela", "Anual com renovação nos próximos 60 dias", "contexto", "A renovação é o único momento em que o anual sai"),
    ("carencia_60d", "Cobrança falhou (carência)", "ação", "Os 22 casos do treino saíram: avisar para atualizar o pagamento"),
    ("tempo_casa_d", "Tempo de casa", "contexto", "Quem está há mais tempo já criou o hábito (acima × abaixo da mediana)"),
    ("dias_desde_treino", "Dias sem treinar", "ação", "Parar de treinar é o primeiro sinal de que o app perdeu valor"),
    ("ar_livre_share", "% de treinos ao ar livre", "contexto", "Depende de GPS e clima e tem alternativas grátis"),
    ("android", "Usa Android", "contexto", "Toda falha de GPS é de Android"),
    ("post_meta_cumprida", "Postou que cumpriu a meta", "ação", "Ficou sem próximo objetivo: propor a próxima meta"),
    ("post_vida_mudou", "Postou mudança de vida", "ação", "Rotina nova: treinos curtos ou pausa (91 pessoas)"),
    ("obj_evento_com_data", "Objetivo com data no cadastro", "contexto", "A data (prova, festa) passou: propor a próxima"),
]
assert {v for v, *_ in LINHAS_VAR} == set(salvo["variaveis"])
assert {v for v, _, papel, _ in LINHAS_VAR if papel == "ação"} == set(salvo["motivo_de_acao"])
tabela(["Informação", "Papel", "Peso", "Saída no treino (com × sem)", "Por que importa"],
       [(nome, papel, br(peso[v], 2).replace("-", "−") if peso[v] < 0 else "+" + br(peso[v], 2), saida_com_sem(v), porque)
        for v, nome, papel, porque in LINHAS_VAR],
       [4.4, 1.6, 1.2, 3.0, 7.2])
par(f"**Ficou de fora, de propósito.** *Renovação desligada:* com ela a AUC iria a {FIXOS['auc_com_renovacao']}, mas o "
    "modelo só leria uma decisão já tomada; é o Caminho A. *Idade e sexo:* a LGPD não os proíbe, mas não ajudam (sozinhas, "
    f"AUC de {FIXOS['auc_idade_sexo']}, o mesmo que sortear) e ficam fora pelos princípios de necessidade e não discriminação. "
    "*Lesão e objetivo de saúde:* são dados de saúde, sensíveis pela LGPD, e a lesão seria deduzida de posts, sem a pessoa "
    f"declarar; tirá-las custa pouco (AUC de {FIXOS['auc_cv_com_saude']} para {FIXOS['auc_cv_sem_saude']} na validação "
    "cruzada do treino). As demais candidatas (uso do app, canal de aquisição, chamados, relógio) não acrescentam.")

h("4. O corte: de uma probabilidade a quem recebe o quê")
cs, wa, lt = plano["contatos"]["cs"], plano["contatos"]["whatsapp"], plano["contatos"]["low_touch"]
par("O modelo dá a cada pessoa uma probabilidade; a Vitaliza precisa de uma regra. **Score de 0,20 ou mais → WhatsApp** "
    f"(até 1.500 por mês; atendimento humano só a partir de 0,70, como teste com grupo de controle); **de 0,10 a 0,20 → "
    "notificação ou e-mail**; abaixo de 0,10, nenhum contato. Quem não treinou no trimestre nunca é contatado: na campanha "
    "de agosto, o contato fez mais gente desligar a renovação.")
tabela(["Na validação de 31/07", "Contatados", "Iam sair e foram contatados", "Contatados à toa",
        "Saíram sem contato", "Precisão", "Recall", "Acurácia"],
       [(r["limite"].replace("ninguém sai (ninguém contatado)", "ninguém contatado"), inteiro(float(r["contatados"])),
         inteiro(float(r["vp"])), inteiro(float(r["fp"])), inteiro(float(r["fn"])),
         pct(float(r["precisao"])) if r["precisao"] else "—", pct(float(r["recall"])), pct(float(r["acuracia"])))
        for r in matriz],
       [3.5, 1.9, 2.4, 1.9, 1.9, 1.7, 1.6, 1.7])
pa, ra, pm, rm = (float(alto["precisao"]), float(alto["recall"]), float(medio["precisao"]), float(medio["recall"]))
mt = corte["metricas_aula"]
lim020 = next(x for x in corte["tabela_por_limite"] if x["limite"] == 0.2)
itens([
    f"**Precisão e recall puxam para lados opostos.** Em 0,20, de cada 5 contatados 1 ia sair ({pct(pa)}) e achamos "
    f"{pct(ra, 0)} de quem sai. Em 0,10, achamos {pct(rm, 0)}, mas só {pct(pm)} dos contatados iam sair. O equilíbrio vem do "
    "custo de cada canal: notificação custa R$ 0,01 e pode ir a muitos; WhatsApp custa R$ 0,40 e tem 1.500 vagas, então vai "
    f"para quem tem mais risco. Em 30/09, {inteiro(lim020['no_30set'])} pessoas passam de 0,20: é ali que as vagas acabam. "
    "Entre os limites testados, 0,20 teve o melhor resultado médio nos três cenários de efeito do contato.",
    f"**Por que a acurácia engana:** só {pct(val['taxa'])} saem, então dizer \"ninguém sai\" acerta {pct(float(ninguem['acuracia']))}, "
    f"mais que os nossos limites, sem achar ninguém. Por isso medimos precisão e recall. Comparada ao acaso, a precisão média "
    f"do modelo (AUC-PR {num(mt['auc_pr'])}) é {br(mt['ganho_auc_pr'])} vezes a de contatar sem critério ({pct(mt['taxa_base'])}).",
    f"**Em 30/09, em pessoas:** {inteiro(cs)} no atendimento humano, {inteiro(wa)} no WhatsApp, {inteiro(lt)} por notificação "
    f"ou e-mail, {inteiro(plano['sem_contato'])} sem contato e {inteiro(plano['nao_contatar'])} que não devem ser contatados. "
    f"Custo: **R$ {inteiro(plano['custo_total'])} por mês**, longe do teto de R$ 40 mil. Aqui a capacidade toda do "
    f"WhatsApp vai para o modelo. No plano de Negócios, {inteiro(FIXOS['negocios_vagas_a'])} vagas vão para o Caminho A, e o "
    f"modelo fica com {inteiro(FIXOS['negocios_wa'])} e R$ {inteiro(FIXOS['negocios_custo'])}: essa divisão é decisão de Negócios.",
])
figura(GM / "corte.png", 17.0,
       "Fig. 2. À esquerda, precisão × recall na validação; à direita, quem recebe o quê em 30/09. Fonte: corte.json.")

h("5. Onde o modelo erra")
ch, rc, tot = erros["Chegando"], erros["Rua · constante"], erros["Total"]
rv = corte["saida_rua_video"]
itens([
    f"**Ordena pior em \"Chegando\"** (AUC {num(ch['auc'])}, contra {num(tot['auc'])} no total; nos outros segmentos, de "
    f"{num(rc['auc'])} a {num(erros['Sem treino no trimestre']['auc'])}). Quem acabou de chegar tem pouco histórico: com um ou "
    "dois meses de casa, dias sem treinar e posts ainda dizem pouco.",
    f"**Superestima o risco:** previu {pct(val['prob_media'])} de saída e saíram {pct(val['taxa'])} ({br(tot['previsto_sobre_real'])} "
    f"vez); em \"Rua · constante\", {pct(rc['taxa_prevista'])} contra {pct(rc['taxa_real'])} ({br(rc['previsto_sobre_real'])} vez). "
    f"O treino olhou junho e julho, inverno, quando quem treina na rua saía mais ({pct(rv['treino_31mai']['rua'])} contra "
    f"{pct(rv['treino_31mai']['video'])} no vídeo); em agosto e setembro a diferença caiu ({pct(rv['validacao_31jul']['rua'])} "
    f"contra {pct(rv['validacao_31jul']['video'])}). A ordem continua certa, então o corte usa a precisão medida na validação, "
    "e não a probabilidade.",
    f"**Os erros têm custo diferente:** contatar à toa ({inteiro(float(alto['fp']))} no WhatsApp) custa R$ 0,40 e algum "
    f"incômodo; deixar de contatar quem sai ({inteiro(float(alto['fn']))} fora do WhatsApp, parte com notificação) custa a "
    "assinatura.",
    f"**Boa parte da AUC geral vem do plano:** dentro do mensal ela é {FIXOS['auc_mensal']}; dentro do anual, "
    f"{FIXOS['auc_anual']}. Entre quem tem cobrança nos próximos 60 dias, {FIXOS['auc_cobranca_60d']}.",
])

h("6. A API: o modelo e a mensagem num só lugar")
par("A API roda no computador e tem três endereços: **/saude** (diz se está no ar), **/prever** (com usuário e senha) e "
    "**/docs** (uma página para testar sem programar). Quem usa envia as 10 informações e o segmento e recebe a "
    "probabilidade, a faixa de risco, até dois motivos de ação e uma mensagem pronta. Exemplo real, o que já vem preenchido "
    "no /docs: uma pessoa de \"Rua · constante\", plano mensal, Android, 120 dias de casa, 80% dos treinos ao ar livre, "
    "25 dias sem treinar e que postou que cumpriu a meta.")
itens([
    "**Probabilidade de sair em 60 dias:** 0,693 · **faixa:** alto · **canal:** WhatsApp",
    "**Motivos:** \"postou que cumpriu a meta (pode estar sem próximo objetivo)\"; \"está há muitos dias sem treinar\"",
    f"**Mensagem gerada pelo Gemini (teste de 13/12):** \"{GEMINI_13DEZ}\"",
])
itens([
    "**O prompt é montado com o que o modelo produziu:** o segmento vira a persona, e entram a faixa de risco, os motivos "
    "de ação daquele cliente, o plano e o canal, nos 7 campos do briefing (persona, dados, objetivo, tom, canal, tamanho "
    "e restrições). As restrições proíbem citar risco ou cancelamento, usar dado de saúde e prometer desconto.",
    "**Só o mínimo vai para o Google:** no plano gratuito, o Google pode usar o que recebe. Por isso vão segmento, faixa, "
    "motivos, plano e canal; nunca nome, e-mail, idade, sexo nem o score.",
    "**Texto de reserva:** sem chave, com erro, com o limite do plano gratuito estourado ou se o Gemini demorar, vai um texto "
    "pronto pelo motivo principal (\"Parabéns pela meta cumprida! Que tal escolher o próximo desafio?…\"). A resposta "
    "diz de onde veio a mensagem; a API nunca para por causa da GenAI.",
    "**Quando não há mensagem:** risco baixo (sem contato, pelo corte) e \"Sem treino no trimestre\" (não contatar).",
    "**Caminho A:** quem desligou a renovação não passa pelo modelo e recebe, por WhatsApp, a mensagem da oferta do plano "
    "(mensal: 30% de desconto por 3 meses; anual: 1 mês grátis no fim do plano). O prompt proíbe mudar o valor ou "
    "inventar prazo; é o único caso em que a mensagem fala de desconto.",
])
par("**Como rodar, em 4 passos** (Windows, na pasta do projeto; o modelo já vem treinado e a API não precisa dos dados):")
itens([
    "Instalar: `python -m venv .venv` e `.venv\\Scripts\\python -m pip install -r requirements.txt`.",
    "Criar o arquivo de senha: `copy .env.example .env` (a senha de exemplo já funciona; a chave do Gemini é opcional).",
    "Ligar: `.venv\\Scripts\\uvicorn src.api:app --host 127.0.0.1 --port 8000` e deixar o terminal aberto.",
    "Abrir http://127.0.0.1:8000/docs, clicar em Authorize (senha do .env), depois em POST /prever → "
    "Try it out → Execute.",
], numerada=True)
par(f"O código fica separado por papel: modelo em src/vitaliza/model.py, mensagem em src/vitaliza/mensagem.py, API em "
    f"src/api.py. O teste src/testar_api.py roda {FIXOS['testes_api']} casos sem chamar o Gemini, e todos passam.", pequeno=True)

h("7. Limites e próximos passos")
itens([
    "**Falta medir numa foto posterior, nunca usada.** O tipo de modelo e o corte foram escolhidos na mesma foto que mede o "
    "resultado (31/07), então os números podem estar otimistas. Ainda não há resultado após 30/09.",
    f"**Nem todo risco alto tem motivo:** dos {inteiro(lim020['no_30set'])} com score de 0,20 ou mais em 30/09 (fora \"Sem treino\"), "
    f"{inteiro(FIXOS['alto_sem_motivo'])} ({pct(FIXOS['alto_sem_motivo'] / lim020['no_30set'], 0)}) não têm motivo de ação: "
    "o prompt diz \"nenhum sinal específico\" e a mensagem sai só pelo segmento.",
    "A probabilidade está alta demais (seção 5): recalibrar numa foto mais recente antes de usá-la no ROI.",
    "O efeito do contato é hipótese; o atendimento humano a partir de 0,70 é um teste, com grupo de controle, para medi-lo.",
    "Revisar uma amostra das mensagens do Gemini antes de enviar em escala.",
])
par("Detalhes, números e decisões: docs/modelo.md e decisoes.md (12 e 13/12), no repositório vitaliza-grupo-11.", pequeno=True)


# ------------------------------------------------------------------ .docx
def runs(paragrafo, texto, tam=None, cor=None):
    """**negrito**, *itálico* e `código` dentro do texto."""
    for parte in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)", texto):
        if not parte:
            continue
        if parte.startswith("**"):
            r = paragrafo.add_run(parte[2:-2])
            r.bold = True
        elif parte.startswith("`"):
            r = paragrafo.add_run(parte[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(8.5)
            continue
        elif parte.startswith("*"):
            r = paragrafo.add_run(parte[1:-1])
            r.italic = True
        else:
            r = paragrafo.add_run(parte)
        if tam:
            r.font.size = Pt(tam)
        if cor:
            r.font.color.rgb = cor


def sombrear(celula, cor):
    shd = OxmlElement("w:shd")
    for k, v in [("w:val", "clear"), ("w:color", "auto"), ("w:fill", cor)]:
        shd.set(qn(k), v)
    celula._tc.get_or_add_tcPr().append(shd)


def gerar_docx():
    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.left_margin = sec.right_margin = Cm(1.8)
    sec.top_margin = sec.bottom_margin = Cm(1.5)
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size, normal.font.color.rgb = "Calibri", Pt(10), TINTA
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    normal.paragraph_format.space_after, normal.paragraph_format.line_spacing = Pt(3), 1.05
    for nome, tam, antes in [("Heading 1", 12.5, 8), ("Title", 18, 0)]:
        st = doc.styles[nome]
        st.font.name, st.font.size, st.font.bold, st.font.color.rgb = "Calibri", Pt(tam), True, TINTA
        st.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
        st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(antes), Pt(3)
        st.paragraph_format.keep_with_next = True

    doc.add_paragraph(style="Title").add_run(TITULO)
    pp = doc.add_paragraph()
    runs(pp, SUB, tam=10, cor=TINTA_2)
    pp.paragraph_format.space_after = Pt(0)
    pp = doc.add_paragraph()
    runs(pp, " · ".join(INTEGRANTES), tam=10)
    pp.paragraph_format.space_after = Pt(6)

    for b in B:
        if b[0] == "h":
            doc.add_heading(b[1], level=1)
        elif b[0] == "p":
            pp = doc.add_paragraph()
            runs(pp, b[1], tam=9 if b[2] else None, cor=TINTA_2 if b[2] else None)
        elif b[0] == "ul":
            for i, t in enumerate(b[1], 1):
                pp = doc.add_paragraph(style="List Number" if b[2] else "List Bullet")
                runs(pp, t)
                pp.paragraph_format.space_after = Pt(2)
        elif b[0] == "t":
            cab, linhas, larg = b[1], b[2], b[3]
            t = doc.add_table(rows=1, cols=len(cab))
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.style = "Table Grid"
            for i, txt in enumerate(cab):
                c = t.rows[0].cells[i]
                r = c.paragraphs[0].add_run(txt)
                r.bold, r.font.size, r.font.color.rgb = True, Pt(8.5), BRANCO
                sombrear(c, "2E2E2B")
            for linha in linhas:
                cells = t.add_row().cells
                for i, txt in enumerate(linha):
                    r = cells[i].paragraphs[0].add_run(str(txt))
                    r.font.size = Pt(8.5)
                    r.bold = i == 0
            for linha in t.rows:
                for i, w in enumerate(larg):
                    linha.cells[i].width = Cm(w)
                    linha.cells[i].paragraphs[0].paragraph_format.space_after = Pt(0)
                linha._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif b[0] == "f":
            doc.add_picture(str(b[1]), width=Cm(b[2]))
            doc.paragraphs[-1].alignment = 1
            doc.paragraphs[-1].paragraph_format.keep_with_next = True
            pp = doc.add_paragraph()
            runs(pp, b[3], tam=8.5, cor=TINTA_2)
            pp.alignment = 1
            pp.paragraph_format.space_after = Pt(4)
    SAIDA_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(SAIDA_DOCX)


# ------------------------------------------------------------------ .md
def gerar_md():
    out = [f"# {TITULO}", "", f"{SUB}  ", " · ".join(INTEGRANTES), "",
           "> Gerado por `src/entrega/resumo_tecnologia.py`, com o mesmo texto de "
           "`saidas/entrega_semana10/resumo_executivo_tecnologia.docx`. Fontes: `docs/modelo.md`, `decisoes.md` (12 e 13/12) "
           "e `saidas/graficos_modelo/`.", ""]
    for b in B:
        if b[0] == "h":
            out += [f"## {b[1]}", ""]
        elif b[0] == "p":
            out += [b[1], ""]
        elif b[0] == "ul":
            out += [(f"{i}. " if b[2] else "- ") + t for i, t in enumerate(b[1], 1)] + [""]
        elif b[0] == "t":
            out += ["| " + " | ".join(b[1]) + " |", "| " + " | ".join("---" for _ in b[1]) + " |"]
            out += ["| " + " | ".join(str(x) for x in linha) + " |" for linha in b[2]] + [""]
        elif b[0] == "f":
            rel = Path("..") / b[1].relative_to(RAIZ)
            out += [f"![{b[3]}]({rel.as_posix()})", "", f"*{b[3]}*", ""]
    SAIDA_MD.write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    gerar_docx()
    gerar_md()
    for s in (SAIDA_DOCX, SAIDA_MD):
        print("gravado:", s.relative_to(RAIZ))
