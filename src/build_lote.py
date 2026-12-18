r"""Aplicação do modelo em lote: a lista do mês de 30/09/2026, com uma mensagem por GenAI para cada combinação.

O que faz, sem treinar nada de novo:
  1. Pontua a base de 30/09 com o modelo salvo (saidas/modelo/logistica_enxuta.joblib) e junta os segmentos de 30/09,
     refeitos com o mesmo código e a mesma semente de src/build_corte.py (base_descritiva + ajustar, semente 42).
  2. Aplica o plano de Negócios do mês (docs/negocios.md, seção 2; numeros_negocios.json): o Caminho A (renovação
     desligada) fica com 300 vagas do WhatsApp (84 mensais e 216 anuais, os de cobrança mais próxima, sem "Sem
     treino"); o Caminho B fica com a escada do corte (CS a partir de 0,70, WhatsApp a partir de 0,20 nas 1.200 vagas
     que sobram, low-touch a partir de 0,10). Confere por assert os totais de numeros_negocios.json.
  3. Agrupa quem tem a mesma combinação (Caminho B: segmento, faixa, canal, motivos e plano; Caminho A: segmento e
     plano) e chama gerar_mensagem UMA vez por combinação. O texto vale para todos da combinação. Isso é o que escala:
     o número de chamadas depende das combinações, não do número de assinantes.
  4. Confere cada texto (`conferir`: risco, link, recurso inventado, gênero, "tu", desconto fora do Caminho A...).
     Reprovado, gera de novo; depois de TENTATIVAS_CONFERENCIA, fica o texto de reserva, com a origem registrada.
  5. Grava os textos aprovados num cache por combinação (saidas/lote/cache_mensagens.json): numa nova rodada, a
     combinação que já tem texto aprovado não é chamada de novo.

Plano gratuito do Gemini: pausa de PAUSA_S entre as chamadas e nova tentativa no 429. Se a chamada falhar, entra o
texto de reserva (src/vitaliza/mensagem.py) e a origem fica registrada. Sem GEMINI_API_KEY o script roda inteiro: usa
o cache e, onde não houver, o texto de reserva, sem pausas.

Rodar a partir da raiz do repositório (~5 min sem chamadas novas):  .venv\Scripts\python src\build_lote.py
  --so-reserva   ignora o cache e o Gemini: todas as mensagens vêm do texto de reserva
Dados: dados/brutos/ (ou VITALIZA_DADOS) e as fotos do modelo em dados/processados/ (ou VITALIZA_PROCESSADOS),
geradas por src/build_modelo.py. Tudo usa só dados até 30/09/2026.
Saídas em saidas/lote/: lote_30set.csv, mensagens_por_combinacao.csv, resumo_lote.json e cache_mensagens.json.
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from vitaliza import mensagem as M  # noqa: E402
from vitaliza.base import load_assinaturas, load_eventos, spells  # noqa: E402
from vitaliza.base_descritiva import base_descritiva  # noqa: E402
from vitaliza.features import load_all  # noqa: E402
from vitaliza.model import ENXUTA, ENXUTA_MOTIVO, caminho_a, principais_motivos  # noqa: E402
from vitaliza.segmentacao import ORDEM, SEM_TREINO, ajustar  # noqa: E402

for _f in (sys.stdout, sys.stderr):  # setas e acentos também quando a saída vai para um arquivo (cp1252 no Windows)
    _f.reconfigure(encoding="utf-8")
T0 = time.time()
PROC = Path(os.environ.get("VITALIZA_PROCESSADOS", RAIZ / "dados" / "processados"))
SAIDAS = RAIZ / "saidas"
OUT = SAIDAS / "lote"; OUT.mkdir(parents=True, exist_ok=True)
NEG = json.loads((SAIDAS / "negocios" / "numeros_negocios.json").read_text(encoding="utf-8"))
CACHE_ARQ = OUT / "cache_mensagens.json"

# corte e capacidade: os mesmos de src/entrega/dados_negocios.py (premissas em numeros_negocios.json)
LIM = NEG["premissas"]["limites"]
LIMITE_CS, LIMITE_ALTO, LIMITE_MEDIO = LIM["cs"], LIM["alto"], LIM["medio"]
CAPACIDADE = NEG["premissas"]["capacidade"]
POR_MES_A = {pl: int(n) for pl, n in NEG["caminho_a"]["por_mes"].items()}   # 84 mensais e 216 anuais
VAGAS_A = NEG["caminho_a"]["vagas_whatsapp_mes"]                              # 300
VAGAS_B = CAPACIDADE["whatsapp"] - VAGAS_A                                     # 1.200

# plano gratuito: 4,5 s entre as chamadas (~13 por minuto) é uma premissa conservadora, não um limite conferido no
# Google (o limite muda; ver https://aistudio.google.com/docs/rate-limits). No 429 ou 503, espera 30 s e tenta de novo.
PAUSA_S, TENTATIVAS, ESPERA_429_S = 4.5, 3, 30.0
ORIGEM_CACHE = "genai (Gemini, cache)"
ORIGEM_REPROVADA = "padrão (Gemini reprovado na conferência)"
TENTATIVAS_CONFERENCIA = 2   # gerações do Gemini por combinação antes de ficar com o texto de reserva

# Conferência automática de cada texto antes de entrar na lista (revisão de 18/12; docs/modelo.md, seção 15).
# O que o prompt proíbe e o Gemini às vezes faz. O texto reprovado não entra no cache nem na lista.
PROIBIDO = {
    "cita risco, score ou cancelamento": r"\brisco|\bscore\b|probabilidade|cancel",
    "link ou botão inventado": r"https?://|\blink\b|clique|\bbot[aã]o\b",
    "recurso que o app pode não ter": r"[aá]udio|playlist|podcast|ao vivo|ranking|ferramenta",
    "diz que a Vitaliza preparou algo": r"prepar[aeo]",
    "conteúdo novo inventado": r"novidade|nov[oa]s (opç|conteúd|treinos|vídeos|recursos|percursos|metas)",
    "data inventada": r"essa semana|esta semana|\bontem\b",
    "supõe o gênero": r"\bjuntas\b|\bativos?\b|ver ativa|animad[oa]",
    "português de Portugal ou 'tu'": r"\btu\b|\bteu\b|\btua\b|\bvós\b|\b(bateste|fizeste|conseguiste|treinaste|chegaste|correste|mandaste)\b",
    "quebra de linha": r"\n",
}
# Caminho A (revisão de 18/12): "pausou" está errado (a renovação foi desligada; o plano segue até a cobrança) e
# "vi que" / "notei que" soa como vigilância
PROIBIDO_A = {"Caminho A: 'pausou' ou 'vi/notei que'":
              r"\bpaus(ou|ad[oa]|ar)\b|\b(vi|vimos|notei|notamos|percebi|percebemos|reparei|reparamos)\b"}
PROIBIDO_B = {"promete desconto ou brinde": r"desconto|%|gr[aá]tis|brinde|cupom|oferta|promo"}
NOMES_PROPRIOS = {"Vitaliza", "WhatsApp"}
INATIVIDADE = r"sentimos (sua )?falta|sinto (sua )?falta|senti (sua )?falta|faz falta|\bsumiu|\bparou\b"


def conferir(texto, caminho, motivos):
    """Lista de problemas do texto (vazia = aprovado)."""
    regras = dict(PROIBIDO, **(PROIBIDO_B if caminho == "B" else PROIBIDO_A))
    falhas = [nome for nome, pad in regras.items() if re.search(pad, texto, re.I)]
    # maiúscula no meio da frase ("dar um Rolê"): só nomes próprios do app passam
    if any(w not in NOMES_PROPRIOS for w in re.findall(r"(?<=[a-zà-ú,] )[A-ZÀ-Ú]\w*", texto)):
        falhas.append("maiúscula no meio da frase")
    if caminho == "B" and "dias_desde_treino" not in motivos and re.search(INATIVIDADE, texto, re.I):
        falhas.append("fala de inatividade sem o sinal")
    return falhas


def chave_combinacao(r):
    """Chave do cache: a combinação e o modelo do Gemini (não o prompt). Um texto aprovado fica no cache até ser
    reprovado na conferência; para gerar de novo, apague a entrada."""
    txt = "|".join([M.MODELO_GENAI, r.caminho, r.segmento, r.faixa, r.canal, r.motivos_txt, r.plano])
    return hashlib.sha1(txt.encode("utf-8")).hexdigest()[:16]

ACAO = {  # a mesma ação de src/build_corte.py, pelo motivo principal
    "carencia_60d": "lembrar de atualizar o pagamento, com o link direto",
    "dias_desde_treino": "convite para voltar com um treino curto de 20 minutos",
    "post_meta_cumprida": "parabéns pela meta e proposta da próxima",
    "post_vida_mudou": "treinos curtos para a rotina nova e ajuste da meta",
    None: "mensagem pelo segmento (sem motivo de ação)",
}
CANAL_NOME = {"cs": M.CS, "whatsapp": M.WHATSAPP}


def titulo(t):
    print(f"\n{'=' * 90}\n{t}\n{'=' * 90}")


def escada(p, segmento, vagas_whatsapp):
    """A regra de src/entrega/dados_negocios.py: do maior score para o menor, CS, WhatsApp (com vagas) e low-touch."""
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


def main(so_reserva=False):
    # ============================================================== 1 · score e segmentos
    titulo("1 · Base de 30/09: modelo salvo e segmentos")
    art = joblib.load(SAIDAS / "modelo" / "logistica_enxuta.joblib")
    assert art["variaveis"] == ENXUTA
    modelo = art["pipeline"]
    sc = pd.read_parquet(PROC / "modelo_foto_20260930.parquet").set_index("user_id")
    print(f"foto 30/09 (pagantes): {len(sc):,} linhas")
    e = load_eventos(); a = load_assinaturas(); sp = spells(e, a); X = load_all()
    b9 = base_descritiva(sp, e, a, X, verbose=False)
    seg9, *_ = ajustar(b9)                       # o mesmo ajuste de src/build_corte.py (semente 42)
    print(f"base descritiva 30/09: {len(b9):,} assinantes; segmentos:", seg9.value_counts().reindex(ORDEM).to_dict())
    antes = len(sc)
    sc["segmento"] = seg9.reindex(sc.index)
    print(f"junção foto × segmentos: {antes:,} → {len(sc):,} linhas; sem segmento: {sc.segmento.isna().sum()}")
    assert sc.segmento.notna().all() and len(sc) == NEG["diagnostico"]["assinantes"]
    for s in NEG["segmentos"]:
        assert int(sc.segmento.eq(s["segmento"]).sum()) == s["assinantes"], s["segmento"]
    sc["score"] = modelo.predict_proba(sc[ENXUTA])[:, 1]
    sc["A"] = caminho_a(sc)
    print(f"Caminho A (renovação desligada): {int(sc.A.sum()):,} · Caminho B: {int((~sc.A).sum()):,}")
    assert int(sc.A.sum()) == NEG["caminho_a"]["total"]

    # ============================================================== 2 · capacidade do mês
    titulo("2 · Lista do mês: capacidade do plano de Negócios")
    sc["contato"] = None
    # Caminho A: cobrança nos próximos 60 dias, sem "Sem treino"; no mês, metade: os de cobrança mais próxima
    A = sc[sc.A]
    A60 = A[A.cobranca_na_janela.eq(1)]
    A60_ok = A60[~A60.segmento.eq(SEM_TREINO)]
    print(f"Caminho A {len(A):,} → cobrança em 60 dias {len(A60):,} → sem 'Sem treino' {len(A60_ok):,}")
    assert len(A60_ok) == NEG["caminho_a"]["alvo_60d"]
    escolhidos = []
    for pl, n in POR_MES_A.items():
        d = A60_ok[A60_ok.plano.eq(pl)].sort_values("dias_ate_cobranca", kind="stable")
        print(f"  {pl}: {len(d):,} com cobrança em 60 dias → {n} no mês (cobrança mais próxima; até o dia "
              f"{int(d.dias_ate_cobranca.iloc[n - 1])})")
        escolhidos += list(d.index[:n])
    sc.loc[escolhidos, "contato"] = "A_whatsapp"
    sc.loc[sc.A & sc.segmento.eq(SEM_TREINO), "contato"] = "A_nao_contatar"
    sc.loc[sc.A & sc.contato.isna(), "contato"] = "A_proximo_mes"
    # Caminho B: a escada do corte, com o WhatsApp dividido
    b = ~sc.A
    sc.loc[b, "contato"] = escada(sc.loc[b, "score"], sc.loc[b, "segmento"], VAGAS_B).fillna("sem_contato")
    cont = sc.contato.value_counts()
    print(cont.to_string())
    cb = NEG["caminho_b"]
    assert cont["A_whatsapp"] == VAGAS_A == 300
    assert cont["cs"] == cb["contatos"]["cs"] == 34
    assert cont["whatsapp"] == cb["contatos"]["whatsapp"] == 1200
    assert cont["low_touch"] == cb["contatos"]["low_touch"] == 3442
    assert cont["nao_contatar"] == cb["nao_contatar"] == 483
    assert cont["sem_contato"] == cb["sem_contato"] == 7344
    print("conferência com numeros_negocios.json: ok (300 A · 34 CS · 1.200 WhatsApp · 3.442 low-touch · "
          "483 não contatar · 7.344 sem contato)")

    # ============================================================== 3 · faixa, canal, motivos e ação
    titulo("3 · Faixa, canal, motivos de ação e ação por pessoa")
    sc["caminho"] = np.where(sc.A, "A", "B")
    sc.loc[sc.A, "score"] = np.nan                      # o Caminho A não usa o score
    sc["faixa"] = np.select([sc.score >= LIMITE_ALTO, sc.score >= LIMITE_MEDIO, sc.score.notna()],
                            ["alto", "médio", "baixo"], None)
    contatados_b = sc.contato.isin(["cs", "whatsapp", "low_touch"])

    def motivos(i):  # a mesma regra de src/build_corte.py e da API: até 2 motivos que empurram o score para cima
        c = principais_motivos(modelo, sc.loc[[i], ENXUTA], ENXUTA, n=2 * len(ENXUTA))
        return [v for v, x in c.items() if v in ENXUTA_MOTIVO and x > 0][:2]

    sc["motivos"] = [[] for _ in range(len(sc))]
    sc.loc[contatados_b, "motivos"] = pd.Series([motivos(i) for i in sc.index[contatados_b]],
                                                index=sc.index[contatados_b], dtype=object)
    canal = pd.Series(None, index=sc.index, dtype=object)
    canal[sc.contato.eq("A_whatsapp")] = M.WHATSAPP
    canal[sc.contato.eq("cs")] = M.CS
    canal[sc.contato.eq("whatsapp")] = M.WHATSAPP
    lt = sc.contato.eq("low_touch")
    canal[lt] = [M.EMAIL if "carencia_60d" in m else M.NOTIFICACAO for m in sc.loc[lt, "motivos"]]
    sc["canal"] = canal
    acao = pd.Series(None, index=sc.index, dtype=object)
    acao[contatados_b] = [ACAO[m[0] if m else None] for m in sc.loc[contatados_b, "motivos"]]
    acao[sc.contato.eq("A_whatsapp")] = ["oferta do plano: " + M.OFERTA[pl] for pl in sc.loc[sc.contato.eq("A_whatsapp"), "plano"]]
    acao[sc.contato.eq("A_proximo_mes")] = "Caminho A: oferta na lista do mês da cobrança"
    acao[sc.contato.isin(["A_nao_contatar", "nao_contatar"])] = "não contatar (Sem treino no trimestre)"
    acao[sc.contato.eq("sem_contato")] = "nenhuma ação: risco baixo, só a comunicação normal do app"
    sc["acao"] = acao
    print(sc.groupby(["contato", "canal"], dropna=False).size().to_string())
    print("motivos nos contatados do B:", sc.loc[contatados_b, "motivos"].map(tuple).value_counts().head(8).to_dict())

    # ============================================================== 4 · combinações e mensagens
    titulo("4 · Uma mensagem por combinação")
    contatados = sc.contato.isin(["A_whatsapp", "cs", "whatsapp", "low_touch"])
    ct = sc[contatados].copy()
    ct["motivos_txt"] = ct.motivos.map(lambda m: "|".join(m))
    ct["faixa"] = ct.faixa.fillna("")                    # o Caminho A não tem faixa
    chave = ["caminho", "segmento", "faixa", "canal", "motivos_txt", "plano"]
    ordem_canal = {M.WHATSAPP: 0, M.CS: 1, M.EMAIL: 2, M.NOTIFICACAO: 3}
    comb = (ct.groupby(chave, sort=False).size().rename("pessoas").reset_index())
    comb["_o"] = list(zip(comb.caminho, comb.canal.map(ordem_canal), comb.segmento.map(ORDEM.index),
                          comb.plano, comb.faixa, -comb.pessoas))
    comb = comb.sort_values("_o").drop(columns="_o").reset_index(drop=True)
    comb.insert(0, "combinacao", [f"C{i + 1:03d}" for i in range(len(comb))])
    print(f"contatados: {len(ct):,} pessoas → {len(comb):,} combinações "
          f"(Caminho A: {int(comb.caminho.eq('A').sum())}; Caminho B: {int(comb.caminho.eq('B').sum())})")

    cache = {} if so_reserva or not CACHE_ARQ.exists() else json.loads(CACHE_ARQ.read_text(encoding="utf-8"))
    tem_chave = bool(os.environ.get("GEMINI_API_KEY")) and not so_reserva
    print(f"cache: {len(cache)} textos · chave do Gemini: {'sim' if tem_chave else 'não (texto de reserva)'}")
    chamadas, t_msg, ultima = 0, time.time(), 0.0
    textos, origens, prompts, erros, conf = [], [], [], [], []
    for r in comb.itertuples():
        motivos_r = r.motivos_txt.split("|") if r.motivos_txt else []
        if r.caminho == "A":
            prompt = M.montar_prompt_caminho_a(r.segmento, r.plano)
            reserva = M.PADRAO_CAMINHO_A[r.plano]
        else:
            prompt = M.montar_prompt(r.segmento, r.faixa, motivos_r, r.plano, r.canal)
            reserva = M.mensagem_padrao(motivos_r)
        k = chave_combinacao(r)
        texto, origem, erro, falhas = None, None, None, []
        if k in cache:
            falhas = conferir(cache[k]["texto"], r.caminho, motivos_r)
            if not falhas:
                texto, origem = cache[k]["texto"], ORIGEM_CACHE
            else:  # texto do cache reprovado (por exemplo, depois de uma restrição nova): sai do cache
                print(f"  {r.combinacao}: texto do cache reprovado na conferência ({'; '.join(falhas)})")
                del cache[k]
        if texto is None and tem_chave:
            for _ in range(TENTATIVAS_CONFERENCIA):
                espera = PAUSA_S - (time.time() - ultima)
                if espera > 0:
                    time.sleep(espera)
                ultima = time.time(); chamadas += 1
                chamada = dict(tentativas=TENTATIVAS, espera_429=ESPERA_429_S)
                if r.caminho == "A":
                    t, o, _ = M.gerar_mensagem_caminho_a(r.segmento, r.plano, **chamada)
                else:
                    t, o, _ = M.gerar_mensagem(r.segmento, r.faixa, motivos_r, r.plano, canal=r.canal, **chamada)
                if o != M.ORIGEM_GENAI:  # falha da API (não da conferência): reserva com o erro da API
                    erro, falhas = M.ULTIMO_ERRO, []
                    break
                falhas = conferir(t, r.caminho, motivos_r)
                print(f"  {r.combinacao} ({r.pessoas:>4} pessoas, {r.canal}): Gemini, "
                      f"{'aprovado' if not falhas else 'reprovado: ' + '; '.join(falhas) + ' | ' + t}")
                if not falhas:
                    texto, origem = t, M.ORIGEM_GENAI
                    cache[k] = dict(texto=t, combinacao=r.combinacao, modelo=M.MODELO_GENAI,
                                    prompt_sha1=hashlib.sha1(prompt.encode("utf-8")).hexdigest()[:16],
                                    data=time.strftime("%Y-%m-%d"))
                    CACHE_ARQ.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
                    break
            if texto is None and falhas:
                erro = "reprovado na conferência: " + "; ".join(falhas)
                origem = ORIGEM_REPROVADA
        if texto is None:
            texto, origem = reserva, origem or M.ORIGEM_PADRAO
        assert not conferir(texto, r.caminho, motivos_r), (r.combinacao, texto)
        textos.append(texto); origens.append(origem); prompts.append(prompt); erros.append(erro)
    if not so_reserva:
        CACHE_ARQ.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    t_msg = time.time() - t_msg
    comb["mensagem"], comb["origem"], comb["erro"] = textos, origens, erros
    comb["conferencia"] = "aprovada"
    comb["caracteres_prompt"] = [len(p) for p in prompts]
    comb["caracteres_resposta"] = comb.mensagem.str.len()

    # ============================================================== 5 · tabela por pessoa
    titulo("5 · Tabela por pessoa")
    ct = ct.reset_index().merge(comb[chave + ["combinacao", "mensagem", "origem"]],
                                on=chave, how="left", validate="many_to_one")
    print(f"junção contatados × combinações: {int(contatados.sum()):,} → {len(ct):,} linhas; "
          f"sem mensagem: {ct.mensagem.isna().sum()}")
    assert len(ct) == int(contatados.sum()) and ct.mensagem.notna().all()
    lote = sc.reset_index().merge(ct[["user_id", "combinacao", "mensagem", "origem"]], on="user_id", how="left",
                                  validate="one_to_one")
    print(f"junção base × mensagens: {len(sc):,} → {len(lote):,} linhas")
    assert len(lote) == len(sc)
    lote["motivos"] = lote.motivos.map(lambda m: "; ".join(m))
    lote["score"] = lote.score.round(4)
    lote = lote.rename(columns={"origem": "origem_mensagem"})[
        ["user_id", "segmento", "plano", "caminho", "score", "faixa", "contato", "canal", "motivos", "acao",
         "combinacao", "origem_mensagem", "mensagem"]]
    lote.to_csv(OUT / "lote_30set.csv", index=False, encoding="utf-8")
    comb.rename(columns={"motivos_txt": "motivos"}).to_csv(
        OUT / "mensagens_por_combinacao.csv", index=False, encoding="utf-8")
    print("gravados: saidas/lote/lote_30set.csv e mensagens_por_combinacao.csv")

    # ============================================================== 6 · resumo, custo e escala
    titulo("6 · Resumo do lote")
    g = NEG["genai_pago"]
    preco_in, preco_out = g["preco_usd_por_milhao"]["entrada"] / 1e6, g["preco_usd_por_milhao"]["saida"] / 1e6
    cpt = 4  # ~4 caracteres por token (a mesma regra de numeros_negocios.json, genai_pago)
    usd = lambda ci, co: ci / cpt * preco_in + co / cpt * preco_out  # noqa: E731
    usd_comb = float(usd(comb.caracteres_prompt.sum(), comb.caracteres_resposta.sum()))
    usd_pessoa = float(usd((comb.caracteres_prompt * comb.pessoas).sum(), (comb.caracteres_resposta * comb.pessoas).sum()))
    n_gemini = int(comb.origem.isin([M.ORIGEM_GENAI, ORIGEM_CACHE]).sum())
    R = dict(
        data_corte="2026-09-30", modelo_genai=M.MODELO_GENAI,
        pessoas=len(lote), contatadas=int(contatados.sum()),
        contatos={"caminho_a_whatsapp": int(cont["A_whatsapp"]), "cs": int(cont["cs"]), "whatsapp": int(cont["whatsapp"]),
                  "low_touch": int(cont["low_touch"])},
        sem_mensagem={"nao_contatar": int(cont["nao_contatar"]), "sem_contato": int(cont["sem_contato"]),
                      "caminho_a_proximo_mes": int(cont["A_proximo_mes"]),
                      "caminho_a_nao_contatar": int(cont["A_nao_contatar"])},
        combinacoes=len(comb), combinacoes_por_canal=comb.groupby("canal").size().to_dict(),
        chamadas_reais=chamadas, chamadas_se_uma_por_pessoa=int(contatados.sum()),
        reducao_chamadas=round(1 - len(comb) / int(contatados.sum()), 4),
        mensagens_gemini=n_gemini, mensagens_gemini_desta_rodada=int(comb.origem.eq(M.ORIGEM_GENAI).sum()),
        mensagens_gemini_do_cache=int(comb.origem.eq(ORIGEM_CACHE).sum()),
        mensagens_reserva=int(comb.origem.isin([M.ORIGEM_PADRAO, ORIGEM_REPROVADA]).sum()),
        mensagens_reserva_por_conferencia=int(comb.origem.eq(ORIGEM_REPROVADA).sum()),
        conferencia_automatica=dict(regras=list(PROIBIDO) + list(PROIBIDO_B) + list(PROIBIDO_A) + ["fala de inatividade sem o sinal", "maiúscula no meio da frase"],
                                    textos_aprovados=int(comb.conferencia.eq("aprovada").sum()),
                                    geracoes_por_combinacao=TENTATIVAS_CONFERENCIA),
        pessoas_com_texto_gemini=int(comb.loc[comb.origem.isin([M.ORIGEM_GENAI, ORIGEM_CACHE]), "pessoas"].sum()),
        tempo_mensagens_s=round(t_msg, 1), tempo_total_s=round(time.time() - T0, 1),
        pausa_entre_chamadas_s=PAUSA_S,
        custo={"plano_gratuito_reais": 0.0,
               "plano_pago_por_combinacao": {"usd": round(usd_comb, 4), "reais": round(usd_comb * g["cambio"], 4)},
               "plano_pago_uma_por_pessoa": {"usd": round(usd_pessoa, 4), "reais": round(usd_pessoa * g["cambio"], 4)},
               "preco": g["preco_usd_por_milhao"], "fonte_preco": g["fonte"], "cambio": g["cambio"],
               "caracteres_por_token": cpt},
    )
    (OUT / "resumo_lote.json").write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(R, ensure_ascii=False, indent=1))
    print(f"\n{R['contatadas']:,} contatos com {R['combinacoes']} textos: {R['chamadas_se_uma_por_pessoa']:,} chamadas "
          f"virariam {R['combinacoes']} ({R['reducao_chamadas']:.1%} a menos).")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--so-reserva", action="store_true", help="ignora cache e Gemini: só o texto de reserva")
    main(**vars(ap.parse_args()))
