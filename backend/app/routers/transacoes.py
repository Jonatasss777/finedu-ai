"""CRUD de Transações (Sprint IV). Cada transação pertence a uma categoria do usuário."""
from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import extract
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import usuario_autenticado
from .categorias import buscar_categoria

router = APIRouter(prefix="/api/transacoes", tags=["Transações"])


def para_saida(t: models.Transacao) -> schemas.TransacaoOut:
    return schemas.TransacaoOut(id=t.id, descricao=t.descricao, valor=t.valor, tipo=t.tipo, data=t.data,
                                categoria_id=t.categoria_id, categoria_nome=t.categoria.nome,
                                categoria_icone=t.categoria.icone)


def _buscar(db: Session, usuario: models.Usuario, transacao_id: int) -> models.Transacao:
    t = db.query(models.Transacao).filter(
        models.Transacao.id == transacao_id, models.Transacao.usuario_id == usuario.id
    ).first()
    if not t:
        raise HTTPException(status_code=404, detail="Transação não encontrada.")
    return t


@router.get("", response_model=List[schemas.TransacaoOut])
def listar(
    tipo: Optional[schemas.TipoTransacao] = None,
    mes: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$", description="Filtra por mês, formato AAAA-MM"),
    categoria_id: Optional[int] = None,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(usuario_autenticado),
):
    q = db.query(models.Transacao).filter(models.Transacao.usuario_id == usuario.id)
    if tipo:
        q = q.filter(models.Transacao.tipo == tipo)
    if categoria_id:
        q = q.filter(models.Transacao.categoria_id == categoria_id)
    if mes:
        ano, m = map(int, mes.split("-"))
        q = q.filter(extract("year", models.Transacao.data) == ano, extract("month", models.Transacao.data) == m)
    return [para_saida(t) for t in q.order_by(models.Transacao.data.desc(), models.Transacao.id.desc())]


@router.post("", response_model=schemas.TransacaoOut, status_code=status.HTTP_201_CREATED)
def criar(dados: schemas.TransacaoIn, db: Session = Depends(get_db),
          usuario: models.Usuario = Depends(usuario_autenticado)):
    cat = buscar_categoria(db, usuario, dados.categoria_id)
    t = models.Transacao(descricao=dados.descricao.strip(), valor=dados.valor, data=dados.data,
                         tipo=cat.tipo, categoria_id=cat.id, usuario_id=usuario.id)
    db.add(t)
    db.commit()
    db.refresh(t)
    return para_saida(t)


@router.get("/{transacao_id}", response_model=schemas.TransacaoOut)
def detalhar(transacao_id: int, db: Session = Depends(get_db),
             usuario: models.Usuario = Depends(usuario_autenticado)):
    return para_saida(_buscar(db, usuario, transacao_id))


@router.put("/{transacao_id}", response_model=schemas.TransacaoOut)
def atualizar(transacao_id: int, dados: schemas.TransacaoIn, db: Session = Depends(get_db),
              usuario: models.Usuario = Depends(usuario_autenticado)):
    t = _buscar(db, usuario, transacao_id)
    cat = buscar_categoria(db, usuario, dados.categoria_id)
    t.descricao, t.valor, t.data = dados.descricao.strip(), dados.valor, dados.data
    t.categoria_id, t.tipo = cat.id, cat.tipo  # o tipo vem sempre da categoria
    db.commit()
    db.refresh(t)
    return para_saida(t)


@router.delete("/{transacao_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(transacao_id: int, db: Session = Depends(get_db),
            usuario: models.Usuario = Depends(usuario_autenticado)):
    db.delete(_buscar(db, usuario, transacao_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
