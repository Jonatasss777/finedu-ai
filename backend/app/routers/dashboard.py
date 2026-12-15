"""Resumo financeiro do mês (Sprint V): saldo, receitas, despesas, gastos por categoria e fluxo de 6 meses."""
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..deps import usuario_autenticado
from .metas import para_saida as meta_para_saida
from .orcamentos import listar_do_usuario as listar_orcamentos

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def _somar(transacoes, tipo):
    return round(sum(t.valor for t in transacoes if t.tipo == tipo), 2)


@router.get("")
def resumo(mes: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$"), db: Session = Depends(get_db),
           usuario: models.Usuario = Depends(usuario_autenticado)):
    hoje = date.today()
    ano, m = map(int, mes.split("-")) if mes else (hoje.year, hoje.month)
    todas = db.query(models.Transacao).filter(models.Transacao.usuario_id == usuario.id).all()
    do_mes = [t for t in todas if t.data.year == ano and t.data.month == m]

    receitas, despesas, investido_mes = (_somar(do_mes, k) for k in ("receita", "despesa", "investimento"))

    despesas_por_categoria: dict[str, float] = {}
    for t in do_mes:
        if t.tipo == "despesa":
            despesas_por_categoria[t.categoria.nome] = round(despesas_por_categoria.get(t.categoria.nome, 0) + t.valor, 2)

    fluxo = []
    for i in range(5, -1, -1):
        mm, aa = m - i, ano
        while mm < 1:
            mm, aa = mm + 12, aa - 1
        mes_t = [t for t in todas if t.data.year == aa and t.data.month == mm]
        fluxo.append({"mes": MESES[mm - 1], "receitas": _somar(mes_t, "receita"), "despesas": _somar(mes_t, "despesa")})

    metas = db.query(models.Meta).filter(models.Meta.usuario_id == usuario.id).order_by(models.Meta.id).all()
    return {
        "mes": f"{ano:04d}-{m:02d}",
        "mes_nome": MESES[m - 1],
        "receitas": receitas,
        "despesas": despesas,
        "investido_mes": investido_mes,
        "saldo": round(receitas - despesas - investido_mes, 2),
        "investido_total": _somar(todas, "investimento"),
        "despesas_por_categoria": despesas_por_categoria,
        "fluxo_6_meses": fluxo,
        "metas": [meta_para_saida(x) for x in metas[:3]],
        # Sprint VI: orçamentos que passaram de 80% ou estouraram no mês
        "alertas_orcamento": [o for o in listar_orcamentos(db, usuario, ano, m) if o.status != "ok"],
    }
