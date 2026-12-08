from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from .database import Base


class Usuario(Base):
    """
    Entidade 'usuarios' conforme o DER do FinEdu AI
    (ver Documento de Visão do Produto, seção 7 - Modelagem do Banco de Dados).
    """
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    senha_hash = Column(String(255), nullable=False)
    telefone = Column(String(20), nullable=True)
    data_nascimento = Column(String(10), nullable=True)  # formato DD/MM/AAAA
    perfil_investidor = Column(String(20), default="Moderado")
    criado_em = Column(DateTime(timezone=True), server_default=func.now())
