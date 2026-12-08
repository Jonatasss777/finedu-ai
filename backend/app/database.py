import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Por padrão usa SQLite (zero configuração para rodar localmente).
# Para usar PostgreSQL, defina a variável de ambiente DATABASE_URL, ex:
# postgresql://usuario:senha@localhost:5432/finedu_ai
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./finedu.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# No SQLite as chaves estrangeiras só são verificadas se ligadas em cada conexão.
if DATABASE_URL.startswith("sqlite"):
    from sqlalchemy import event

    @event.listens_for(engine, "connect")
    def _ativar_foreign_keys(conexao, _):
        cursor = conexao.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
