"""Mensagem de retenção para o /prever: gerada pelo Gemini (GenAI, Google) ou, na falta dele, um texto pronto.

O prompt segue os 7 campos do briefing da Aula 8: persona (o segmento), dados de entrada, objetivo, tom, canal,
comprimento e restrições. Vai para o Gemini só o necessário: segmento, faixa de risco, motivos de ação, plano e
canal. Nada que identifique a pessoa (nome, e-mail, idade, sexo) nem o score. Minimização (LGPD): no plano
gratuito, o Google pode usar o conteúdo enviado para melhorar os produtos dele.

Credencial: `genai.Client()` lê GEMINI_API_KEY do ambiente (a API carrega o .env ao ligar). Sem chave, com erro,
com limite do plano gratuito estourado, com tempo esgotado ou com resposta bloqueada, a mensagem vem do texto
pronto (`mensagem_origem` = "padrão (sem GenAI)"). A API nunca quebra por causa da GenAI.
"""
import sys
import time

from google import genai
from google.genai import errors, types

# Modelo do Gemini, do plano gratuito ("Free of charge" em https://aistudio.google.com/docs/pricing; "Stable" em
# https://aistudio.google.com/docs/models, consultado em 13/12/2026). Trocar aqui se o Google mudar o modelo.
MODELO_GENAI = "gemini-3.5-flash-lite"  # 13/12: o 3.8-flash levou 15 s a mais de 30 s (504); o lite responde em ~1 s
TEMPO_LIMITE_MS = 15_000  # tempo limite da chamada (o SDK usa milissegundos)

SEGMENTOS = ["Rua · constante", "Vídeo · constante", "Chegando", "Rua · quase parou", "Sem treino no trimestre"]
NAO_CONTATAR = "Sem treino no trimestre"  # na campanha de agosto, o contato aumentou o desligamento (decisoes.md, 09/12)

PERSONA = {
    "Rua · constante": "treina com regularidade, sobretudo ao ar livre (corrida, caminhada, pedal)",
    "Vídeo · constante": "treina com regularidade, sobretudo com os vídeos do app, em casa",
    "Chegando": "chegou há pouco tempo e ainda está criando o hábito",
    "Rua · quase parou": "treinava ao ar livre e quase parou de treinar",
    None: "segmento não informado",
}
MOTIVO_TEXTO = {
    "dias_desde_treino": "está há muitos dias sem treinar",
    "carencia_60d": "a última cobrança falhou e a assinatura está em carência",
    "post_meta_cumprida": "postou que cumpriu a meta e pode estar sem próximo objetivo",
    "post_vida_mudou": "postou uma mudança de rotina (menos tempo)",
}
# texto pronto (reserva), pelo motivo principal
PADRAO = {
    "carencia_60d": "Oi! Não conseguimos processar o pagamento da sua assinatura Vitaliza. Atualize a forma de "
                    "pagamento no app para seguir treinando sem interrupção.",
    "dias_desde_treino": "Oi! Sentimos sua falta por aqui. Que tal voltar com um treino curto hoje? Separamos "
                         "algumas opções de 20 minutos no app para você retomar no seu ritmo.",
    "post_meta_cumprida": "Parabéns pela meta cumprida! Que tal escolher o próximo desafio? No app você monta "
                          "uma nova meta em poucos minutos.",
    "post_vida_mudou": "Rotina nova? A gente se adapta: no app há treinos curtos para encaixar nos dias corridos, "
                       "e você pode ajustar sua meta quando quiser.",
    None: "Oi! Tem novidade no app para o seu próximo treino. Dá uma olhada quando puder.",
}
ORIGEM_GENAI, ORIGEM_PADRAO = "genai (Gemini)", "padrão (sem GenAI)"


# Canal pela faixa (corte de 13/12, docs/modelo.md seção 10; docs/negocios.md seção 7). A capacidade de cada canal
# (até 1.500 por mês no WhatsApp, 300 no CS) é aplicada na lista do mês, não em cada chamada da API.
LIMITE_CS = 0.70  # atendimento humano só a partir de 0,70, como teste
WHATSAPP, CS, EMAIL, NOTIFICACAO = "WhatsApp", "atendimento humano (CS)", "e-mail", "notificação no app"


def canal_sugerido(faixa, motivos, prob=None):
    """alto (>= 0,20) → WhatsApp; alto >= 0,70 → CS; médio → e-mail se for carência, senão notificação; baixo → nenhum."""
    if faixa == "alto":
        return CS if prob is not None and prob >= LIMITE_CS else WHATSAPP
    if faixa == "médio":
        return EMAIL if "carencia_60d" in motivos else NOTIFICACAO
    return None


# o canal muda o tom e o comprimento (campos 4 e 6 do briefing)
ESTILO_CANAL = {
    WHATSAPP: ("pessoal e direto, como uma conversa", "no máximo 2 frases curtas, sem assunto nem assinatura"),
    CS: ("acolhedor; é o roteiro de abertura que a pessoa do atendimento vai usar", "no máximo 3 frases"),
    EMAIL: ("próximo e claro", "no máximo 3 frases curtas, sem linha de assunto"),
    NOTIFICACAO: ("leve e positivo", "1 frase de até 120 caracteres"),
}


# Restrições acrescentadas em 18/12, na revisão das 94 mensagens do lote de 30/09 (src/build_lote.py; docs/modelo.md,
# "Aplicação em lote"): o Gemini inventava link ("clique aqui"), novidade no app e data ("essa semana"), supunha gênero
# ("treinar juntas"), dizia "sentimos sua falta" sem sinal de inatividade e quebrava a mensagem em parágrafos. Na
# segunda revisão (18/12) entraram: recurso que o app pode não ter ("áudio"), "preparamos" e "tu"/"bateste".
RESTRICOES_LOTE = """não invente link, botão, "clique aqui", conteúdo novo,
   funcionalidade, percurso nem data ("essa semana", "ontem"): mande a pessoa para o app; não suponha o gênero da
   pessoa (nada de "juntas", "ativo", "animada" ou "animado"); um parágrafo só, sem quebra de linha; não cite
   recurso que o app pode não ter (áudio, playlist, aula ao vivo, ranking): fale só de treino, vídeo, meta e desafio no
   app; não diga que a Vitaliza ou alguém "preparou" algo; só português do Brasil, falando com a pessoa por "você"
   (nada de "tu", "teu" nem formas como "bateste")."""


def mensagem_padrao(motivos):
    return PADRAO[motivos[0] if motivos else None]


def montar_prompt(segmento, faixa, motivos, plano, canal):
    motivos_txt = "; ".join(MOTIVO_TEXTO[m] for m in motivos) or "nenhum sinal específico"
    tom, comprimento = ESTILO_CANAL.get(canal, ESTILO_CANAL[EMAIL])
    return f"""Escreva uma mensagem de retenção para um assinante da Vitaliza, um app de assinatura para quem treina.

1. Persona: assinante do segmento "{segmento or 'não informado'}" ({PERSONA.get(segmento, PERSONA[None])}).
2. Dados de entrada: risco de cancelar {faixa}; plano {plano}; sinais recentes: {motivos_txt}.
3. Objetivo: que a pessoa volte a usar o app e continue assinando, agindo sobre o sinal principal.
4. Tom: próximo, positivo e respeitoso, como um treinador que incentiva; {tom}.
5. Canal: {canal}.
6. Comprimento: {comprimento}.
7. Restrições: português do Brasil; não cite score, probabilidade, risco nem que a pessoa pode cancelar; não use
   nem suponha dado de saúde (lesão, doença, peso); não prometa desconto, brinde ou condição que não foi dada;
   sem tom de culpa ou cobrança pessoal; sem nome da pessoa nem placeholders; se não houver sinal de que a pessoa
   parou de treinar, não diga que ela sumiu, parou ou faz falta; {RESTRICOES_LOTE}

Responda só com o texto da mensagem."""


# Caminho A: quem desligou a renovação recebe a oferta do plano dele (enunciado, seção 03; docs/negocios.md, 2.3 e 3).
# Sem score. É o único lugar do plano com desconto. Canal: WhatsApp.
OFERTA = {"mensal": "30% de desconto por 3 meses", "anual": "1 mês grátis no fim do plano"}
PADRAO_CAMINHO_A = {
    "mensal": "Sua renovação automática está desligada. Se quiser continuar treinando com a gente, liberamos 30% de "
              "desconto por 3 meses: é só religar a renovação no app.",
    "anual": "Sua renovação automática está desligada. Se quiser continuar treinando com a gente, liberamos 1 mês "
             "grátis no fim do seu plano: é só religar a renovação no app.",
}


def montar_prompt_caminho_a(segmento, plano):
    tom, comprimento = ESTILO_CANAL[WHATSAPP]
    return f"""Escreva uma mensagem para um assinante da Vitaliza, um app de assinatura para quem treina, que desligou a renovação automática.

1. Persona: assinante do segmento "{segmento or 'não informado'}" ({PERSONA.get(segmento, PERSONA[None])}).
2. Dados de entrada: plano {plano}; desligou a renovação automática; oferta para o plano dele: {OFERTA[plano]}.
3. Objetivo: que a pessoa religue a renovação automática no app, aproveitando a oferta, antes da próxima cobrança.
4. Tom: próximo, positivo e respeitoso, sem pressão; {tom}.
5. Canal: {WHATSAPP}.
6. Comprimento: {comprimento}.
7. Restrições: português do Brasil; cite só esta oferta ({OFERTA[plano]}), sem mudar o valor, sem prazo de validade
   inventado e sem outro desconto, brinde ou condição; não cite score, probabilidade nem risco; não use nem suponha dado
   de saúde; sem tom de culpa nem de cobrança; sem nome da pessoa nem placeholders; não diga que a pessoa "pausou"
   a renovação (ela desligou a renovação automática; o plano segue ativo até a cobrança) e não diga que alguém "viu",
   "notou" ou "percebeu" isso: comece a mensagem com "Sua renovação automática está desligada"; {RESTRICOES_LOTE}

Responda só com o texto da mensagem."""


def _cliente():
    # sem novas tentativas: com o limite do plano gratuito estourado, a reserva responde na hora
    return genai.Client(http_options=types.HttpOptions(
        timeout=TEMPO_LIMITE_MS, retry_options=types.HttpRetryOptions(attempts=1)))


ULTIMO_ERRO = None  # motivo da última reserva (o lote registra a origem de cada combinação)


def _chamar_gemini(prompt, tentativas=1, espera_429=0.0):
    """Texto do Gemini ou None (sem chave, erro, limite do plano, tempo esgotado, bloqueio). Nunca levanta exceção.

    A API usa uma tentativa só. O lote (src/build_lote.py) pede mais: no 429 (limite do plano gratuito) ou no 503
    (Google ocupado), espera `espera_429` segundos e tenta de novo, até `tentativas` vezes."""
    global ULTIMO_ERRO
    ULTIMO_ERRO = None
    for t in range(1, tentativas + 1):
        try:
            cliente = _cliente()  # guardar o cliente: criado e descartado na mesma linha, ele fecha antes de enviar
            resp = cliente.models.generate_content(model=MODELO_GENAI, contents=prompt)
            bloqueada = resp.prompt_feedback is not None and resp.prompt_feedback.block_reason is not None
            fim = resp.candidates[0].finish_reason if resp.candidates else None
            texto = (resp.text or "").strip() if not bloqueada else ""
            if bloqueada or fim not in (None, types.FinishReason.STOP) or not texto:
                ULTIMO_ERRO = f"resposta bloqueada ou incompleta ({fim})"
                print(f"[mensagem] reserva usada: {ULTIMO_ERRO}", file=sys.stderr)
                return None
            return texto
        except Exception as e:  # noqa: BLE001 - chave inválida, limite do plano (429), Google fora do ar (503),
            # sem GEMINI_API_KEY, sem rede ou tempo esgotado: a API não pode quebrar; o motivo aparece no terminal
            ULTIMO_ERRO = f"{type(e).__name__}: {str(e)[:150]}"
            if getattr(e, "code", None) in (429, 503) and t < tentativas:  # limite do plano gratuito; Google ocupado
                print(f"[mensagem] {e.code}: nova tentativa em {espera_429:.0f} s", file=sys.stderr)
                time.sleep(espera_429)
                continue
            print(f"[mensagem] reserva usada: {ULTIMO_ERRO}", file=sys.stderr)
            return None
    return None


def gerar_mensagem(segmento, faixa, motivos, plano, prob=None, canal=None, **chamada):
    """Caminho B. Devolve (mensagem, origem, canal). Nunca levanta exceção.

    `canal`: o lote passa o canal da lista do mês (quem tem risco alto e ficou sem vaga no WhatsApp recebe low-touch);
    sem ele, o canal sai da faixa. `chamada`: tentativas e espera_429 (ver _chamar_gemini)."""
    canal = canal or canal_sugerido(faixa, motivos, prob)
    texto = _chamar_gemini(montar_prompt(segmento, faixa, motivos, plano, canal), **chamada)
    return (texto, ORIGEM_GENAI, canal) if texto else (mensagem_padrao(motivos), ORIGEM_PADRAO, canal)


def gerar_mensagem_caminho_a(segmento, plano, **chamada):
    """Caminho A (renovação desligada): oferta do plano, pelo WhatsApp. Devolve (mensagem, origem, canal)."""
    texto = _chamar_gemini(montar_prompt_caminho_a(segmento, plano), **chamada)
    return (texto, ORIGEM_GENAI, WHATSAPP) if texto else (PADRAO_CAMINHO_A[plano], ORIGEM_PADRAO, WHATSAPP)
