"""CRUD de Categorias (Sprint IV)."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import usuario_autenticado

router = APIRouter(prefix="/api/categorias", tags=["Categorias"])


def _para_saida(c: models.Categoria) -> schemas.CategoriaOut:
    return schemas.CategoriaOut(id=c.id, nome=c.nome, tipo=c.tipo, icone=c.icone,
                                total_transacoes=len(c.transacoes))


def buscar_categoria(db: Session, usuario: models.Usuario, categoria_id: int) -> models.Categoria:
    cat = db.query(models.Categoria).filter(
        models.Categoria.id == categoria_id, models.Categoria.usuario_id == usuario.id
    ).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Categoria não encontrada.")
    return cat


@router.get("", response_model=List[schemas.CategoriaOut])
def listar(tipo: Optional[schemas.TipoTransacao] = None, db: Session = Depends(get_db),
           usuario: models.Usuario = Depends(usuario_autenticado)):
    q = db.query(models.Categoria).filter(models.Categoria.usuario_id == usuario.id)
    if tipo:
        q = q.filter(models.Categoria.tipo == tipo)
    return [_para_saida(c) for c in q.order_by(models.Categoria.tipo, models.Categoria.nome)]


@router.post("", response_model=schemas.CategoriaOut, status_code=status.HTTP_201_CREATED)
def criar(dados: schemas.CategoriaIn, db: Session = Depends(get_db),
          usuario: models.Usuario = Depends(usuario_autenticado)):
    existe = db.query(models.Categoria).filter(
        models.Categoria.usuario_id == usuario.id, models.Categoria.tipo == dados.tipo,
        models.Categoria.nome.ilike(dados.nome.strip())
    ).first()
    if existe:
        raise HTTPException(status_code=400, detail="Você já tem uma categoria com esse nome.")
    cat = models.Categoria(nome=dados.nome.strip(), tipo=dados.tipo, icone=dados.icone or "🏷️",
                           usuario_id=usuario.id)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return _para_saida(cat)


@router.get("/{categoria_id}", response_model=schemas.CategoriaOut)
def detalhar(categoria_id: int, db: Session = Depends(get_db),
             usuario: models.Usuario = Depends(usuario_autenticado)):
    return _para_saida(buscar_categoria(db, usuario, categoria_id))


@router.put("/{categoria_id}", response_model=schemas.CategoriaOut)
def atualizar(categoria_id: int, dados: schemas.CategoriaIn, db: Session = Depends(get_db),
              usuario: models.Usuario = Depends(usuario_autenticado)):
    cat = buscar_categoria(db, usuario, categoria_id)
    if dados.tipo != cat.tipo and cat.transacoes:
        raise HTTPException(status_code=400,
                            detail="Não é possível mudar o tipo de uma categoria que já tem transações.")
    if dados.tipo != "despesa" and cat.orcamento:
        raise HTTPException(status_code=400,
                            detail="Esta categoria tem um orçamento. Exclua o orçamento antes de mudar o tipo.")
    cat.nome, cat.tipo, cat.icone = dados.nome.strip(), dados.tipo, dados.icone or cat.icone
    db.commit()
    db.refresh(cat)
    return _para_saida(cat)


@router.delete("/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(categoria_id: int, db: Session = Depends(get_db),
            usuario: models.Usuario = Depends(usuario_autenticado)):
    cat = buscar_categoria(db, usuario, categoria_id)
    if cat.transacoes:
        raise HTTPException(status_code=400,
                            detail="Esta categoria tem transações. Exclua ou mova as transações antes.")
    db.delete(cat)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
