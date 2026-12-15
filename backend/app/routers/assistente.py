"""Assistente FinEdu (Sprint VI): IA de educação financeira rodando 100% local com o Ollama.

Nenhum dado sai da máquina: a API conversa com o Ollama em http://localhost:11434, que executa
um modelo de linguagem aberto (padrão: qwen2.5:3b) no próprio computador.
"""
import json
import os
import time
import urllib.error
import urllib.request
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import usuario_autenticado
from .metas import para_saida as meta_para_saida
from .orcamentos import listar_do_usuario as listar_orcamentos

router = APIRouter(prefix="/api/assistente", tags=["Assistente (IA local)"])

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
TIMEOUT_SEGUNDOS = float(os.getenv("OLLAMA_TIMEOUT", "180"))

INSTRUCOES = """Você é o Assistente FinEdu, um educador financeiro para jovens brasileiros de 18 a 30 anos.
Regras:
- Responda sempre em português do Brasil, com linguagem simples, em no máximo 3 parágrafos curtos ou uma lista curta.
- Explique conceitos (juros compostos, CDI, Selic, Tesouro Direto, CDB, ações, ETFs, inflação, reserva de emergência, orçamento).
- Use os dados do usuário abaixo quando a pergunta for sobre a vida financeira dele. Cite valores em reais.
- Desencoraje apostas e jogos de azar e mostre a alternativa de investir.
- Não recomende um produto ou corretora específica e lembre que é conteúdo educativo, não recomendação de investimento.
- Se não souber, diga que não sabe. Nunca invente dados do usuário."""


def _pedir_ollama(caminho: str, corpo: dict | None = None, timeout: float = 5) -> dict:
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(OLLAMA_URL + caminho, data=dados,
                                 headers={"Content-Type": "application/json"},
                                 method="POST" if dados else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def contexto_do_usuario(db: Session, usuario: models.Usuario) -> str:
    """Resumo dos dados do usuário no mês atual, enviado ao modelo como contexto."""
    hoje = date.today()
    do_mes = [t for t in usuario.transacoes if t.data.year == hoje.year and t.data.month == hoje.month]
    soma = lambda tipo: round(sum(t.valor for t in do_mes if t.tipo == tipo), 2)
    receitas, despesas, investido = soma("receita"), soma("despesa"), soma("investimento")
    por_cat: dict[str, float] = {}
    for t in do_mes:
        if t.tipo == "despesa":
            por_cat[t.categoria.nome] = round(por_cat.get(t.categoria.nome, 0) + t.valor, 2)
    linhas = [
        f"Nome: {usuario.nome}. Perfil de investidor: {usuario.perfil_investidor or 'não informado'}.",
        f"Mês atual ({hoje:%m/%Y}): receitas R$ {receitas:.2f}, despesas R$ {despesas:.2f}, "
        f"investido R$ {investido:.2f}, saldo R$ {receitas - despesas - investido:.2f}.",
    ]
    if por_cat:
        linhas.append("Despesas por categoria no mês: " +
                      "; ".join(f"{k} R$ {v:.2f}" for k, v in sorted(por_cat.items(), key=lambda x: -x[1])) + ".")
    orcs = listar_orcamentos(db, usuario, hoje.year, hoje.month)
    if orcs:
        linhas.append("Orçamentos do mês: " + "; ".join(
            f"{o.categoria_nome} gastou R$ {o.gasto:.2f} de R$ {o.valor_limite:.2f} ({o.percentual}%, {o.status})"
            for o in orcs) + ".")
    metas = [meta_para_saida(m) for m in usuario.metas]
    if metas:
        linhas.append("Metas: " + "; ".join(
            f"{m.titulo} R$ {m.valor_guardado:.2f} de R$ {m.valor_alvo:.2f} ({m.percentual}%)" for m in metas) + ".")
    return "\n".join(linhas)


@router.get("/status")
def status_ia():
    """Diz se o Ollama está rodando e se o modelo configurado já foi baixado."""
    try:
        modelos = [m["name"] for m in _pedir_ollama("/api/tags").get("models", [])]
    except (urllib.error.URLError, OSError, ValueError):
        return {"online": False, "modelo": OLLAMA_MODEL, "modelo_instalado": False,
                "dica": f"Inicie o Ollama (ollama serve) e baixe o modelo: ollama pull {OLLAMA_MODEL}"}
    instalado = any(m == OLLAMA_MODEL or m.split(":")[0] == OLLAMA_MODEL for m in modelos)
    return {"online": True, "modelo": OLLAMA_MODEL, "modelo_instalado": instalado, "modelos_disponiveis": modelos,
            "dica": None if instalado else f"Baixe o modelo com: ollama pull {OLLAMA_MODEL}"}


@router.post("/chat", response_model=schemas.RespostaAssistente,
             responses={503: {"model": schemas.ErrorOut}})
def conversar(pergunta: schemas.PerguntaAssistente, db: Session = Depends(get_db),
              usuario: models.Usuario = Depends(usuario_autenticado)):
    """Envia a pergunta ao modelo local junto com o resumo financeiro do usuário e devolve a resposta."""
    mensagens = [{"role": "system",
                  "content": INSTRUCOES + "\n\nDados do usuário:\n" + contexto_do_usuario(db, usuario)}]
    mensagens += [{"role": m.papel, "content": m.texto} for m in pergunta.historico[-10:]]
    mensagens.append({"role": "user", "content": pergunta.mensagem})

    inicio = time.perf_counter()
    try:
        resultado = _pedir_ollama("/api/chat", {"model": OLLAMA_MODEL, "messages": mensagens, "stream": False,
                                                "options": {"temperature": 0.3}}, timeout=TIMEOUT_SEGUNDOS)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise HTTPException(503, f"O modelo {OLLAMA_MODEL} não está instalado. Rode: ollama pull {OLLAMA_MODEL}")
        raise HTTPException(503, f"O Ollama respondeu com erro {e.code}.")
    except (urllib.error.URLError, OSError):
        raise HTTPException(503, "A IA local está desligada. Abra um terminal e rode: ollama serve")
    resposta = (resultado.get("message") or {}).get("content", "").strip()
    if not resposta:
        raise HTTPException(503, "O modelo não devolveu resposta. Tente de novo.")
    return schemas.RespostaAssistente(resposta=resposta, modelo=OLLAMA_MODEL,
                                      segundos=round(time.perf_counter() - inicio, 1))
