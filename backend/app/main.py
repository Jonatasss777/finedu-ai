from fastapi import FastAPI, Depends, HTTPException, status, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import Optional

from . import models, schemas, auth_utils
from .database import engine, get_db, Base

# Cria as tabelas no banco (SQLite por padrão) se ainda não existirem.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="FinEdu AI - API de Autenticação",
    description="Sprint III - Sistema de registro e login (e-mail/senha, sem OAuth de terceiros).",
    version="1.0.0",
)

# Libera o acesso do front-end (protótipo HTML / React) rodando em outra porta/origem.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # em produção, restrinja ao domínio real do front-end
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def raiz():
    return {"mensagem": "FinEdu AI API está no ar.", "docs": "/docs"}


@app.post(
    "/api/auth/register",
    response_model=schemas.TokenOut,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": schemas.ErrorOut}},
    tags=["Autenticação"],
)
def registrar(dados: schemas.UsuarioCreate, db: Session = Depends(get_db)):
    """Cria uma nova conta de usuário. Retorna erro 400 se o e-mail já estiver cadastrado."""
    existente = db.query(models.Usuario).filter(models.Usuario.email == dados.email.lower()).first()
    if existente:
        raise HTTPException(status_code=400, detail="Este e-mail já está cadastrado.")

    novo_usuario = models.Usuario(
        nome=dados.nome.strip(),
        email=dados.email.lower(),
        senha_hash=auth_utils.hash_senha(dados.senha),
        telefone=dados.telefone,
        data_nascimento=dados.data_nascimento,
        perfil_investidor=dados.perfil_investidor or "Moderado",
    )
    db.add(novo_usuario)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Este e-mail já está cadastrado.")
    db.refresh(novo_usuario)

    token = auth_utils.criar_access_token(novo_usuario.id, novo_usuario.email)
    return schemas.TokenOut(access_token=token, usuario=novo_usuario)


@app.post(
    "/api/auth/login",
    response_model=schemas.TokenOut,
    responses={401: {"model": schemas.ErrorOut}},
    tags=["Autenticação"],
)
def login(dados: schemas.UsuarioLogin, db: Session = Depends(get_db)):
    """Autentica um usuário existente por e-mail e senha. Retorna erro 401 em caso de falha."""
    usuario = db.query(models.Usuario).filter(models.Usuario.email == dados.email.lower()).first()
    erro_generico = HTTPException(status_code=401, detail="E-mail ou senha incorretos.")

    if not usuario:
        raise erro_generico
    if not auth_utils.verificar_senha(dados.senha, usuario.senha_hash):
        raise erro_generico

    token = auth_utils.criar_access_token(usuario.id, usuario.email)
    return schemas.TokenOut(access_token=token, usuario=usuario)


def usuario_autenticado(
    authorization: Optional[str] = Header(None), db: Session = Depends(get_db)
) -> models.Usuario:
    """Dependência que extrai e valida o usuário a partir do header Authorization: Bearer <token>."""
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


@app.get("/api/auth/me", response_model=schemas.UsuarioOut, tags=["Autenticação"])
def meu_perfil(usuario: models.Usuario = Depends(usuario_autenticado)):
    """Retorna os dados do usuário autenticado (rota protegida, exige token válido)."""
    return usuario
