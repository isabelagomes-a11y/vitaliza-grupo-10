r"""Testa a API com o TestClient do FastAPI, sem subir o servidor e sem chamadas reais ao Gemini.

Usa um usuário e senha só de teste (não lê nem mostra os do .env). Os testes rodam SEM chave do Gemini (a chave
carregada do .env é tirada do ambiente do teste), para testar a mensagem de reserva. Com --demo, faz no fim UMA
chamada real ao Gemini, se houver GEMINI_API_KEY no .env, e mostra a mensagem gerada.

Rodar a partir da raiz: .venv\Scripts\python src\testar_api.py   (ou com --demo)
"""
import json
import os
import sys
from pathlib import Path

os.environ["API_USUARIO"], os.environ["API_SENHA"] = "teste", "senha-de-teste"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fastapi.testclient import TestClient  # noqa: E402

from src.api import Assinante, app  # noqa: E402


# sem chave no ambiente do teste: o cliente do Gemini nem chega a chamar a rede (guardada só para o --demo)
_chaves = {k: os.environ.pop(k) for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY") if k in os.environ}

c = TestClient(app)
ok, errada = ("teste", "senha-de-teste"), ("teste", "errada")
ex = Assinante.model_config["json_schema_extra"]["examples"][0]
alto = {**ex, "dias_de_casa": 40, "dias_desde_o_ultimo_treino": 60, "entrou_em_carencia_nos_ultimos_60_dias": "sim"}
casos = [
    ("GET /saude", lambda: c.get("/saude"), 200),
    ("POST /prever sem senha", lambda: c.post("/prever", json=ex), 401),
    ("POST /prever com senha errada", lambda: c.post("/prever", json=ex, auth=errada), 401),
    ("POST /prever exemplo do /docs (sem chave do Gemini: mensagem de reserva)",
     lambda: c.post("/prever", json=ex, auth=ok), 200),
    ("POST /prever Caminho A (renovação desligada)",
     lambda: c.post("/prever", json={**ex, "renovacao_desligada": "sim"}, auth=ok), 200),
    ("POST /prever risco alto (mensal, novo, parado, carência)", lambda: c.post("/prever", json=alto, auth=ok), 200),
    ("POST /prever segmento Sem treino no trimestre (não contatar)",
     lambda: c.post("/prever", json={**ex, "segmento": "Sem treino no trimestre"}, auth=ok), 200),
    ("POST /prever risco baixo (anual fora da janela, 3 anos de casa, treinou ontem)",
     lambda: c.post("/prever", json={**ex, "plano": "anual", "dias_de_casa": 1100, "dias_desde_o_ultimo_treino": 1,
                                     "postou_meta_cumprida_60_dias": "não", "objetivo_declarado_com_data": "não",
                                     "sistema_do_celular": "ios"}, auth=ok), 200),
    # faixas do corte de 13/12: baixo < 0,10 ≤ médio < 0,20 ≤ alto
    ("POST /prever risco médio (mensal, 800 dias de casa, iOS, 15 dias sem treinar)",
     lambda: c.post("/prever", json={**ex, "dias_de_casa": 800, "dias_desde_o_ultimo_treino": 15,
                                     "postou_meta_cumprida_60_dias": "não", "sistema_do_celular": "ios"}, auth=ok), 200),
]
resp = {}
for nome, f, esperado in casos:
    r = f()
    resp[nome] = r.json()
    print(f"\n{nome} → {r.status_code}")
    print(json.dumps(r.json(), ensure_ascii=False, indent=1))
    assert r.status_code == esperado, (nome, r.status_code)

v = list(resp.values())
assert v[3]["mensagem_origem"] == "padrão (sem GenAI)" and v[3]["mensagem"]
assert v[4]["caminho"] == "A" and v[4]["mensagem"] is None
assert v[5]["faixa_de_risco"] == "alto" and v[5]["canal_sugerido"] == "e-mail"
assert v[6]["mensagem"] is None and "não contatar" in v[6]["observacao"]
assert v[7]["faixa_de_risco"] == "baixo" and v[7]["probabilidade_saida_60d"] < 0.10
assert v[7]["mensagem"] is None and "sem contato" in v[7]["observacao"]  # baixo: sem contato pelo corte
assert v[8]["faixa_de_risco"] == "médio" and 0.10 <= v[8]["probabilidade_saida_60d"] < 0.20
assert c.get("/saude").json()["faixas_de_risco"].startswith("baixo < 0,10 ≤ médio < 0,20 ≤ alto")
print("\ntodos os testes passaram (sem chave, nenhuma chamada real ao Gemini)")

if "--demo" in sys.argv:
    os.environ.update(_chaves)
    r = c.post("/prever", json=ex, auth=ok).json()
    print("\nDEMONSTRAÇÃO (uma chamada real, se houver credencial):")
    print(json.dumps({k: r[k] for k in ("segmento", "faixa_de_risco", "principais_motivos", "canal_sugerido",
                                        "mensagem_origem", "mensagem")}, ensure_ascii=False, indent=1))
