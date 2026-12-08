from typing import Optional
from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from . import models, auth_utils
from .database import get_db


def usuario_autenticado(
    authorization: Optional[str] = Header(None), db: Session = Depends(get_db)
) -> models.Usuario:
    """Extrai e valida o usuário a partir do header Authorization: Bearer <token>."""
    erro = HTTPException(status_code=401, detail="Não autenticado.")
    if not authorization or not authorization.startswith("Bearer "):
        raise erro
    token = authorization.removeprefix("Bearer ").strip()
    payload = auth_utils.decodificar_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Sessão inválida ou expirada.")
    usuario = db.query(models.Usuario).filter(models.Usuario.id == int(payload["sub"])).first()
    if not usuario:
        raise erro
    return usuario
