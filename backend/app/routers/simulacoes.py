"""Simulador de investimentos com histórico salvo (Sprint V)."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import usuario_autenticado

router = APIRouter(prefix="/api/simulacoes", tags=["Simulador de investimentos"])


def calcular(valor_mensal: float, anos: int, taxa_mensal: float) -> tuple[float, float]:
    """Juros compostos com aporte no fim de cada mês. Retorna (total investido, total final)."""
    total = 0.0
    for _ in range(anos * 12):
        total = total * (1 + taxa_mensal) + valor_mensal
    return round(valor_mensal * anos * 12, 2), round(total, 2)


def para_saida(s: models.SimulacaoInvestimento) -> schemas.SimulacaoOut:
    return schemas.SimulacaoOut(id=s.id, tipo_investimento=s.tipo_investimento, valor_mensal=s.valor_mensal,
                                anos=s.anos, taxa_mensal=s.taxa_mensal, total_investido=s.total_investido,
                                total_final=s.total_final, rendimento=round(s.total_final - s.total_investido, 2))


@router.get("", response_model=List[schemas.SimulacaoOut])
def listar(db: Session = Depends(get_db), usuario: models.Usuario = Depends(usuario_autenticado)):
    sims = db.query(models.SimulacaoInvestimento).filter(
        models.SimulacaoInvestimento.usuario_id == usuario.id
    ).order_by(models.SimulacaoInvestimento.id.desc())
    return [para_saida(s) for s in sims]


@router.post("", response_model=schemas.SimulacaoOut, status_code=status.HTTP_201_CREATED)
def salvar(dados: schemas.SimulacaoIn, db: Session = Depends(get_db),
           usuario: models.Usuario = Depends(usuario_autenticado)):
    investido, final = calcular(dados.valor_mensal, dados.anos, dados.taxa_mensal)
    s = models.SimulacaoInvestimento(**dados.model_dump(), total_investido=investido, total_final=final,
                                     usuario_id=usuario.id)
    db.add(s)
    db.commit()
    db.refresh(s)
    return para_saida(s)


@router.delete("/{simulacao_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(simulacao_id: int, db: Session = Depends(get_db),
            usuario: models.Usuario = Depends(usuario_autenticado)):
    s = db.query(models.SimulacaoInvestimento).filter(
        models.SimulacaoInvestimento.id == simulacao_id, models.SimulacaoInvestimento.usuario_id == usuario.id
    ).first()
    if not s:
        raise HTTPException(status_code=404, detail="Simulação não encontrada.")
    db.delete(s)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
