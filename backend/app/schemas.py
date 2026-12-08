from pydantic import BaseModel, EmailStr, Field
from typing import Optional


class UsuarioCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=6, max_length=72)
    telefone: Optional[str] = None
    data_nascimento: Optional[str] = None
    perfil_investidor: Optional[str] = "Moderado"


class UsuarioLogin(BaseModel):
    email: EmailStr
    senha: str


class UsuarioOut(BaseModel):
    id: int
    nome: str
    email: EmailStr
    telefone: Optional[str] = None
    data_nascimento: Optional[str] = None
    perfil_investidor: Optional[str] = None

    class Config:
        from_attributes = True


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioOut


class ErrorOut(BaseModel):
    detail: str
