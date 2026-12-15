from sqlalchemy import Column, Integer, String, DateTime, Date, Float, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

# Tipos aceitos para categorias e transações.
TIPOS_TRANSACAO = ("receita", "despesa", "investimento")


class Usuario(Base):
    """Entidade 'usuarios' conforme o DER do FinEdu AI (Documento de Visão, seção 7)."""
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    senha_hash = Column(String(255), nullable=False)
    telefone = Column(String(20), nullable=True)
    data_nascimento = Column(String(10), nullable=True)  # formato DD/MM/AAAA
    perfil_investidor = Column(String(20), default="Moderado")
    criado_em = Column(DateTime(timezone=True), server_default=func.now())

    categorias = relationship("Categoria", back_populates="usuario", cascade="all, delete-orphan")
    transacoes = relationship("Transacao", back_populates="usuario", cascade="all, delete-orphan")
    metas = relationship("Meta", back_populates="usuario", cascade="all, delete-orphan")
    simulacoes = relationship("SimulacaoInvestimento", back_populates="usuario", cascade="all, delete-orphan")
    orcamentos = relationship("Orcamento", back_populates="usuario", cascade="all, delete-orphan")


class Categoria(Base):
    """Categoria de uma transação (ex.: Moradia, Salário, Renda fixa). Cada usuário tem as suas."""
    __tablename__ = "categorias"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(60), nullable=False)
    tipo = Column(String(20), nullable=False)  # receita | despesa | investimento
    icone = Column(String(8), default="🏷️")
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)

    usuario = relationship("Usuario", back_populates="categorias")
    transacoes = relationship("Transacao", back_populates="categoria")
    orcamento = relationship("Orcamento", back_populates="categoria", uselist=False, cascade="all, delete-orphan")


class Transacao(Base):
    """Receita, despesa ou investimento lançado pelo usuário, sempre ligado a uma categoria."""
    __tablename__ = "transacoes"

    id = Column(Integer, primary_key=True, index=True)
    descricao = Column(String(120), nullable=False)
    valor = Column(Float, nullable=False)
    tipo = Column(String(20), nullable=False)  # receita | despesa | investimento
    data = Column(Date, nullable=False)
    categoria_id = Column(Integer, ForeignKey("categorias.id"), nullable=False, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())

    categoria = relationship("Categoria", back_populates="transacoes")
    usuario = relationship("Usuario", back_populates="transacoes")


class Meta(Base):
    """Meta financeira (ex.: Reserva de emergência). O valor guardado é a soma dos aportes."""
    __tablename__ = "metas"

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(100), nullable=False)
    icone = Column(String(8), default="🎯")
    valor_alvo = Column(Float, nullable=False)
    prazo = Column(Date, nullable=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())

    usuario = relationship("Usuario", back_populates="metas")
    aportes = relationship("AporteMeta", back_populates="meta", cascade="all, delete-orphan",
                           order_by="AporteMeta.data.desc()")


class AporteMeta(Base):
    """Valor guardado em uma meta em uma data."""
    __tablename__ = "aportes_meta"

    id = Column(Integer, primary_key=True, index=True)
    valor = Column(Float, nullable=False)
    data = Column(Date, nullable=False)
    observacao = Column(String(120), nullable=True)
    meta_id = Column(Integer, ForeignKey("metas.id", ondelete="CASCADE"), nullable=False, index=True)

    meta = relationship("Meta", back_populates="aportes")


class SimulacaoInvestimento(Base):
    """Simulação de investimento mensal salva pelo usuário."""
    __tablename__ = "simulacoes_investimento"

    id = Column(Integer, primary_key=True, index=True)
    tipo_investimento = Column(String(60), nullable=False)
    valor_mensal = Column(Float, nullable=False)
    anos = Column(Integer, nullable=False)
    taxa_mensal = Column(Float, nullable=False)
    total_investido = Column(Float, nullable=False)
    total_final = Column(Float, nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())

    usuario = relationship("Usuario", back_populates="simulacoes")


class Orcamento(Base):
    """Sprint VI: limite de gasto mensal para uma categoria de despesa (vale para todos os meses)."""
    __tablename__ = "orcamentos"
    __table_args__ = (UniqueConstraint("usuario_id", "categoria_id", name="uq_orcamento_categoria"),)

    id = Column(Integer, primary_key=True, index=True)
    valor_limite = Column(Float, nullable=False)
    categoria_id = Column(Integer, ForeignKey("categorias.id", ondelete="CASCADE"), nullable=False, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())

    categoria = relationship("Categoria", back_populates="orcamento")
    usuario = relationship("Usuario", back_populates="orcamentos")
