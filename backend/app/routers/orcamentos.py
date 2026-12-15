"""Orçamento mensal por categoria (Sprint VI): limite de gasto, acompanhamento e alertas."""
from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import usuario_autenticado
from .categorias import buscar_categoria

router = APIRouter(prefix="/api/orcamentos", tags=["Orçamentos"])

LIMIAR_ATENCAO = 80  # a partir de 80% do limite o orçamento entra em "atenção"


def _mes(mes: Optional[str]) -> tuple[int, int]:
    hoje = date.today()
    return tuple(map(int, mes.split("-"))) if mes else (hoje.year, hoje.month)


def gasto_no_mes(o: models.Orcamento, ano: int, mes: int) -> float:
    return round(sum(t.valor for t in o.categoria.transacoes
                     if t.tipo == "despesa" and t.data.year == ano and t.data.month == mes), 2)


def para_saida(o: models.Orcamento, ano: int, mes: int) -> schemas.OrcamentoOut:
    gasto = gasto_no_mes(o, ano, mes)
    pct = round(gasto / o.valor_limite * 100) if o.valor_limite else 0
    situacao = "estourado" if gasto > o.valor_limite else "atencao" if pct >= LIMIAR_ATENCAO else "ok"
    return schemas.OrcamentoOut(
        id=o.id, categoria_id=o.categoria_id, valor_limite=o.valor_limite,
        categoria_nome=o.categoria.nome, categoria_icone=o.categoria.icone, mes=f"{ano:04d}-{mes:02d}",
        gasto=gasto, restante=round(o.valor_limite - gasto, 2), percentual=pct, status=situacao,
    )


def listar_do_usuario(db: Session, usuario: models.Usuario, ano: int, mes: int) -> List[schemas.OrcamentoOut]:
    orcs = db.query(models.Orcamento).filter(models.Orcamento.usuario_id == usuario.id).all()
    saida = [para_saida(o, ano, mes) for o in orcs]
    return sorted(saida, key=lambda o: -o.percentual)  # os mais apertados primeiro


def _buscar(db: Session, usuario: models.Usuario, orcamento_id: int) -> models.Orcamento:
    o = db.query(models.Orcamento).filter(models.Orcamento.id == orcamento_id,
                                          models.Orcamento.usuario_id == usuario.id).first()
    if not o:
        raise HTTPException(status_code=404, detail="Orçamento não encontrado.")
    return o


def _validar_categoria(db: Session, usuario: models.Usuario, categoria_id: int,
                       ignorar_id: Optional[int] = None) -> models.Categoria:
    cat = buscar_categoria(db, usuario, categoria_id)
    if cat.tipo != "despesa":
        raise HTTPException(status_code=400, detail="Só é possível definir orçamento para categorias de despesa.")
    if cat.orcamento and cat.orcamento.id != ignorar_id:
        raise HTTPException(status_code=400, detail="Essa categoria já tem um orçamento. Edite o existente.")
    return cat


@router.get("", response_model=List[schemas.OrcamentoOut])
def listar(mes: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$"), db: Session = Depends(get_db),
           usuario: models.Usuario = Depends(usuario_autenticado)):
    """Lista os orçamentos com o gasto do mês informado (padrão: mês atual)."""
    return listar_do_usuario(db, usuario, *_mes(mes))


@router.post("", response_model=schemas.OrcamentoOut, status_code=status.HTTP_201_CREATED)
def criar(dados: schemas.OrcamentoIn, db: Session = Depends(get_db),
          usuario: models.Usuario = Depends(usuario_autenticado)):
    _validar_categoria(db, usuario, dados.categoria_id)
    o = models.Orcamento(categoria_id=dados.categoria_id, valor_limite=dados.valor_limite, usuario_id=usuario.id)
    db.add(o)
    db.commit()
    db.refresh(o)
    return para_saida(o, *_mes(None))


@router.put("/{orcamento_id}", response_model=schemas.OrcamentoOut)
def atualizar(orcamento_id: int, dados: schemas.OrcamentoIn, db: Session = Depends(get_db),
              usuario: models.Usuario = Depends(usuario_autenticado)):
    o = _buscar(db, usuario, orcamento_id)
    _validar_categoria(db, usuario, dados.categoria_id, ignorar_id=o.id)
    o.categoria_id, o.valor_limite = dados.categoria_id, dados.valor_limite
    db.commit()
    db.refresh(o)
    return para_saida(o, *_mes(None))


@router.delete("/{orcamento_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(orcamento_id: int, db: Session = Depends(get_db),
            usuario: models.Usuario = Depends(usuario_autenticado)):
    db.delete(_buscar(db, usuario, orcamento_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
