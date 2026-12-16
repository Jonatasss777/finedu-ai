import secrets
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from . import models, schemas, auth_utils, seed
from .database import engine, get_db, Base
from .deps import usuario_autenticado
from .routers import categorias, transacoes, metas, simulacoes, dashboard, orcamentos, assistente

# Cria as tabelas no banco (SQLite por padrão) se ainda não existirem.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="FinEdu AI - API",
    description="Sprint III: autenticação (e-mail/senha). Sprint IV: CRUDs de Categorias e Transações. "
                "Sprint V: Controle financeiro mensal, Metas com aportes e Simulador de investimentos. "
                "Sprint VI: Orçamento mensal por categoria e Assistente de IA local (Ollama).",
    version="3.0.0",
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
        db.flush()
        seed.criar_categorias_padrao(db, novo_usuario)  # todo usuário começa com categorias prontas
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


@app.post("/api/auth/demo", response_model=schemas.TokenOut, tags=["Autenticação"])
def entrar_demo(db: Session = Depends(get_db)):
    """Cria uma conta de demonstração já preenchida com 6 meses de dados (usada pelo botão 'Entrar como visitante')."""
    usuario = models.Usuario(nome="Visitante FinEdu", email=f"demo-{secrets.token_hex(4)}@finedu.ai",
                             senha_hash=auth_utils.hash_senha(secrets.token_urlsafe(16)),
                             perfil_investidor="Moderado")
    db.add(usuario)
    db.flush()
    seed.popular_conta_demo(db, usuario)
    db.commit()
    db.refresh(usuario)
    token = auth_utils.criar_access_token(usuario.id, usuario.email)
    return schemas.TokenOut(access_token=token, usuario=usuario)


@app.get("/api/auth/me", response_model=schemas.UsuarioOut, tags=["Autenticação"])
def meu_perfil(usuario: models.Usuario = Depends(usuario_autenticado)):
    """Retorna os dados do usuário autenticado (rota protegida, exige token válido)."""
    return usuario


@app.put("/api/auth/me", response_model=schemas.UsuarioOut, tags=["Autenticação"])
def atualizar_perfil(dados: schemas.UsuarioUpdate, db: Session = Depends(get_db),
                     usuario: models.Usuario = Depends(usuario_autenticado)):
    """Atualiza nome, telefone, data de nascimento e perfil de investidor (tela Perfil)."""
    usuario.nome = dados.nome.strip()
    usuario.telefone = (dados.telefone or "").strip() or None
    usuario.data_nascimento = (dados.data_nascimento or "").strip() or None
    usuario.perfil_investidor = dados.perfil_investidor
    db.commit()
    db.refresh(usuario)
    return usuario


@app.put("/api/auth/senha", status_code=status.HTTP_204_NO_CONTENT,
         responses={400: {"model": schemas.ErrorOut}}, tags=["Autenticação"])
def trocar_senha(dados: schemas.TrocaSenha, db: Session = Depends(get_db),
                 usuario: models.Usuario = Depends(usuario_autenticado)):
    """Troca a senha: confere a senha atual e grava o hash bcrypt da nova."""
    if not auth_utils.verificar_senha(dados.senha_atual, usuario.senha_hash):
        raise HTTPException(status_code=400, detail="A senha atual está incorreta.")
    usuario.senha_hash = auth_utils.hash_senha(dados.nova_senha)
    db.commit()


# Rotas das Sprints IV e V
app.include_router(categorias.router)
app.include_router(transacoes.router)
app.include_router(metas.router)
app.include_router(simulacoes.router)
app.include_router(dashboard.router)

# Rotas da Sprint VI
app.include_router(orcamentos.router)
app.include_router(assistente.router)
