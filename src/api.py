r"""API do modelo de churn da Vitaliza (frente F1), no formato da aula 9 de Tecnologia.

- GET  /saude  : diz se a API está no ar e qual modelo está carregado (sem senha).
- POST /prever : recebe os dados de um assinante e devolve a chance de sair nos 60 dias seguintes,
                 a faixa de risco, os principais motivos e uma mensagem (Gemini ou texto pronto) (com senha).
- /docs        : página para testar, com um exemplo preenchido.

Rodar, na raiz do projeto (Windows): .venv\Scripts\uvicorn src.api:app --host 127.0.0.1 --port 8000
Antes: .venv\Scripts\python src\treinar_modelo.py (gera saidas/modelo/logistica_enxuta.joblib) e um .env com
API_USUARIO e API_SENHA (modelo em .env.example).
"""
import os
import secrets
import sys
import warnings
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field

warnings.filterwarnings("ignore", category=FutureWarning)
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from vitaliza.mensagem import NAO_CONTATAR, SEGMENTOS, gerar_mensagem, gerar_mensagem_caminho_a  # noqa: E402
from vitaliza.model import principais_motivos  # noqa: E402

ARQUIVO_MODELO = RAIZ / "saidas" / "modelo" / "logistica_enxuta.joblib"

# Faixas do corte de 13/12 (docs/modelo.md, seção 10; src/build_corte.py; decisoes.md): abaixo de 0,10 = baixo
# (sem contato); de 0,10 a 0,20 = médio (low-touch); 0,20 ou mais = alto (WhatsApp; CS só a partir de 0,70).
# Critério de Laplace sobre três cenários de uplift, com a precisão medida na validação de 31/07.
# Para referência, 8,5% dos assinantes do treino (sem o Caminho A) saíram em 60 dias.
FAIXAS = [(0.20, "alto"), (0.10, "médio"), (0.0, "baixo")]

# Só variáveis de "motivo de ação" podem aparecer como motivo; as de contexto (plano, tempo de casa,
# renovação do anual, Android, % ao ar livre, objetivo com data) ajustam o risco, mas nunca viram motivo.
MOTIVOS_LEGIVEIS = {
    "dias_desde_treino": "está há muitos dias sem treinar",
    "carencia_60d": "entrou em carência nos últimos 60 dias (a cobrança falhou)",
    "post_meta_cumprida": "postou que cumpriu a meta (pode estar sem próximo objetivo)",
    "post_vida_mudou": "postou uma mudança de vida (rotina nova, menos tempo)",
}


def _ler_env():
    """Lê o .env da raiz para as variáveis de ambiente (sem sobrescrever as que já existem)."""
    p = RAIZ / ".env"
    if p.exists():
        for linha in p.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_ler_env()
ARTEFATO = joblib.load(ARQUIVO_MODELO)
MODELO = ARTEFATO["pipeline"]
VARIAVEIS = ARTEFATO["variaveis"]
MOTIVO_DE_ACAO = set(ARTEFATO["motivo_de_acao"])

app = FastAPI(title="Vitaliza · risco de saída (G10)",
              description="Chance de um assinante pagante sair nos 60 dias seguintes. Modelo: "
                          + ARTEFATO["modelo"] + ". Faixas de risco do corte de 13/12: baixo < 0,10 ≤ médio < 0,20 ≤ alto.")
seguranca = HTTPBasic()


def conferir_senha(cred: HTTPBasicCredentials = Depends(seguranca)):
    usuario, senha = os.environ.get("API_USUARIO"), os.environ.get("API_SENHA")
    ok = (usuario and senha
          and secrets.compare_digest(cred.username.encode(), usuario.encode())
          and secrets.compare_digest(cred.password.encode(), senha.encode()))
    if not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "usuário ou senha inválidos",
                            headers={"WWW-Authenticate": "Basic"})


SimNao = Literal["sim", "não"]


class Assinante(BaseModel):
    renovacao_desligada: SimNao = Field(description="Desligou a renovação automática? Se sim, vai para o Caminho A")
    # obrigatório desde 18/12: sem o segmento, a API não saberia que "Sem treino no trimestre" não pode ser contatado
    segmento: Literal[tuple(SEGMENTOS)] = Field(
        description="Segmento do assinante (obrigatório). \"Sem treino no trimestre\" não recebe mensagem")
    plano: Literal["mensal", "anual"] = Field(description="Plano atual")
    anual_renova_nos_proximos_60_dias: SimNao = Field(
        "não", description="Só para o anual: a renovação cai nos próximos 60 dias?")
    dias_de_casa: int = Field(ge=0, description="Dias desde a primeira assinatura")
    sistema_do_celular: Literal["android", "ios"] = Field(description="Sistema do celular")
    percentual_treinos_ao_ar_livre: float = Field(
        ge=0, le=100, description="% dos treinos dos últimos 90 dias que foram corrida, caminhada ou pedal")
    dias_desde_o_ultimo_treino: int = Field(
        ge=0, description="Dias desde o último treino (app ou relógio); acima de 90 conta como 91")
    entrou_em_carencia_nos_ultimos_60_dias: SimNao = Field(description="Alguma cobrança falhou e entrou em carência?")
    objetivo_declarado_com_data: SimNao = Field(
        description="No cadastro, declarou um objetivo com data (prova, festa, viagem)?")
    postou_meta_cumprida_60_dias: SimNao = Field(description="Postou no feed que cumpriu a meta?")
    postou_mudanca_de_vida_60_dias: SimNao = Field(
        description="Postou sobre mudança de vida (emprego, cidade, filho, falta de tempo)?")

    model_config = {"json_schema_extra": {"examples": [{
        "renovacao_desligada": "não", "segmento": "Rua · constante", "plano": "mensal", "anual_renova_nos_proximos_60_dias": "não",
        "dias_de_casa": 120, "sistema_do_celular": "android", "percentual_treinos_ao_ar_livre": 80,
        "dias_desde_o_ultimo_treino": 25, "entrou_em_carencia_nos_ultimos_60_dias": "não",
        "objetivo_declarado_com_data": "sim", "postou_meta_cumprida_60_dias": "sim",
        "postou_mudanca_de_vida_60_dias": "não"}]}}

    def linha(self) -> pd.DataFrame:
        s = lambda x: int(x == "sim")
        v = dict(
            mensal=int(self.plano == "mensal"),
            anual_na_janela=int(self.plano == "anual" and self.anual_renova_nos_proximos_60_dias == "sim"),
            tempo_casa_d=self.dias_de_casa,
            android=int(self.sistema_do_celular == "android"),
            ar_livre_share=self.percentual_treinos_ao_ar_livre / 100,
            dias_desde_treino=min(self.dias_desde_o_ultimo_treino, 91),
            carencia_60d=s(self.entrou_em_carencia_nos_ultimos_60_dias),
            obj_evento_com_data=s(self.objetivo_declarado_com_data),
            post_meta_cumprida=s(self.postou_meta_cumprida_60_dias),
            post_vida_mudou=s(self.postou_mudanca_de_vida_60_dias),
        )
        return pd.DataFrame([v])[VARIAVEIS]


@app.get("/saude")
def saude():
    return {"status": "no ar", "modelo": ARTEFATO["modelo"], "treinado_em": ARTEFATO["treinado_em"],
            "variaveis": VARIAVEIS, "auc_validacao": ARTEFATO["auc_validacao"],
            "faixas_de_risco": "baixo < 0,10 ≤ médio < 0,20 ≤ alto (corte de 13/12, docs/modelo.md seção 10)"}


@app.post("/prever", dependencies=[Depends(conferir_senha)])
def prever(a: Assinante):
    if a.renovacao_desligada == "sim":
        r = {"caminho": "A", "segmento": a.segmento, "acao": "Caminho A: oferta na hora da cobrança",
             "probabilidade_saida_60d": None, "faixa_de_risco": None, "principais_motivos": [],
             "observacao": "desligou a renovação: já decidiu sair; o modelo não é usado"}
        if a.segmento == NAO_CONTATAR:
            return {**r, "mensagem": None, "mensagem_origem": None, "canal_sugerido": None,
                    "observacao": r["observacao"] + "; não contatar: no segmento \"Sem treino no trimestre\" o "
                                  "contato aumentou o desligamento da renovação na campanha de agosto (decisoes.md, 09/12)"}
        texto, origem, canal = gerar_mensagem_caminho_a(a.segmento, a.plano)
        return {**r, "mensagem": texto, "mensagem_origem": origem, "canal_sugerido": canal}
    x = a.linha()
    p = float(MODELO.predict_proba(x)[0, 1])
    faixa = next(nome for limite, nome in FAIXAS if p >= limite)
    contrib = principais_motivos(MODELO, x, VARIAVEIS, n=len(VARIAVEIS) * 2)
    chaves = [v for v, c in contrib.items() if v in MOTIVO_DE_ACAO and c > 0][:2]
    r = {"caminho": "B", "segmento": a.segmento, "probabilidade_saida_60d": round(p, 3), "faixa_de_risco": faixa,
         "principais_motivos": [MOTIVOS_LEGIVEIS[v] for v in chaves]}
    if a.segmento == NAO_CONTATAR:
        return {**r, "mensagem": None, "mensagem_origem": None, "canal_sugerido": None,
                "observacao": "não contatar: no segmento \"Sem treino no trimestre\" o contato aumentou o "
                              "desligamento da renovação na campanha de agosto (decisoes.md, 09/12)"}
    if faixa == "baixo":
        return {**r, "mensagem": None, "mensagem_origem": None, "canal_sugerido": None,
                "observacao": "risco baixo: sem contato (corte de 13/12, docs/modelo.md seção 10); "
                              "contatar quem não ia sair só gasta e pode incomodar"}
    texto, origem, canal = gerar_mensagem(a.segmento, faixa, chaves, a.plano, p)
    return {**r, "mensagem": texto, "mensagem_origem": origem, "canal_sugerido": canal}
