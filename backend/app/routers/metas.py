"""Metas financeiras com aportes (Sprint V)."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import usuario_autenticado

router = APIRouter(prefix="/api/metas", tags=["Metas"])


def para_saida(m: models.Meta) -> schemas.MetaOut:
    guardado = round(sum(a.valor for a in m.aportes), 2)
    return schemas.MetaOut(
        id=m.id, titulo=m.titulo, icone=m.icone, valor_alvo=m.valor_alvo, prazo=m.prazo,
        valor_guardado=guardado,
        percentual=min(100, round(guardado / m.valor_alvo * 100)) if m.valor_alvo else 0,
        falta=max(0.0, round(m.valor_alvo - guardado, 2)),
        aportes=[schemas.AporteOut.model_validate(a) for a in m.aportes],
    )


def _buscar(db: Session, usuario: models.Usuario, meta_id: int) -> models.Meta:
    m = db.query(models.Meta).filter(models.Meta.id == meta_id, models.Meta.usuario_id == usuario.id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Meta não encontrada.")
    return m


@router.get("", response_model=List[schemas.MetaOut])
def listar(db: Session = Depends(get_db), usuario: models.Usuario = Depends(usuario_autenticado)):
    metas = db.query(models.Meta).filter(models.Meta.usuario_id == usuario.id).order_by(models.Meta.id)
    return [para_saida(m) for m in metas]


@router.post("", response_model=schemas.MetaOut, status_code=status.HTTP_201_CREATED)
def criar(dados: schemas.MetaIn, db: Session = Depends(get_db),
          usuario: models.Usuario = Depends(usuario_autenticado)):
    m = models.Meta(titulo=dados.titulo.strip(), icone=dados.icone or "🎯", valor_alvo=dados.valor_alvo,
                    prazo=dados.prazo, usuario_id=usuario.id)
    db.add(m)
    db.commit()
    db.refresh(m)
    return para_saida(m)


@router.get("/{meta_id}", response_model=schemas.MetaOut)
def detalhar(meta_id: int, db: Session = Depends(get_db),
             usuario: models.Usuario = Depends(usuario_autenticado)):
    return para_saida(_buscar(db, usuario, meta_id))


@router.put("/{meta_id}", response_model=schemas.MetaOut)
def atualizar(meta_id: int, dados: schemas.MetaIn, db: Session = Depends(get_db),
              usuario: models.Usuario = Depends(usuario_autenticado)):
    m = _buscar(db, usuario, meta_id)
    m.titulo, m.icone, m.valor_alvo, m.prazo = dados.titulo.strip(), dados.icone or m.icone, dados.valor_alvo, dados.prazo
    db.commit()
    db.refresh(m)
    return para_saida(m)


@router.delete("/{meta_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(meta_id: int, db: Session = Depends(get_db),
            usuario: models.Usuario = Depends(usuario_autenticado)):
    db.delete(_buscar(db, usuario, meta_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ----- Aportes (valor guardado na meta) -----
@router.post("/{meta_id}/aportes", response_model=schemas.MetaOut, status_code=status.HTTP_201_CREATED)
def adicionar_aporte(meta_id: int, dados: schemas.AporteIn, db: Session = Depends(get_db),
                     usuario: models.Usuario = Depends(usuario_autenticado)):
    m = _buscar(db, usuario, meta_id)
    db.add(models.AporteMeta(valor=dados.valor, data=dados.data, observacao=dados.observacao, meta_id=m.id))
    db.commit()
    db.refresh(m)
    return para_saida(m)


@router.delete("/{meta_id}/aportes/{aporte_id}", response_model=schemas.MetaOut)
def excluir_aporte(meta_id: int, aporte_id: int, db: Session = Depends(get_db),
                   usuario: models.Usuario = Depends(usuario_autenticado)):
    m = _buscar(db, usuario, meta_id)
    aporte = db.query(models.AporteMeta).filter(models.AporteMeta.id == aporte_id,
                                                models.AporteMeta.meta_id == m.id).first()
    if not aporte:
        raise HTTPException(status_code=404, detail="Aporte não encontrado.")
    db.delete(aporte)
    db.commit()
    db.refresh(m)
    return para_saida(m)
