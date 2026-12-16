from pydantic import BaseModel, EmailStr, Field
from typing import Literal, Optional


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


class UsuarioUpdate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    telefone: Optional[str] = Field(default=None, max_length=20)
    data_nascimento: Optional[str] = Field(default=None, max_length=10)
    perfil_investidor: Literal["Conservador", "Moderado", "Arrojado"] = "Moderado"


class TrocaSenha(BaseModel):
    senha_atual: str
    nova_senha: str = Field(min_length=6, max_length=72)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioOut


class ErrorOut(BaseModel):
    detail: str


# ---------------- Sprint IV / V ----------------
from datetime import date as Data
from typing import Literal, List

TipoTransacao = Literal["receita", "despesa", "investimento"]


class CategoriaIn(BaseModel):
    nome: str = Field(min_length=2, max_length=60)
    tipo: TipoTransacao
    icone: Optional[str] = Field(default="🏷️", max_length=8)


class CategoriaOut(CategoriaIn):
    id: int
    total_transacoes: int = 0

    class Config:
        from_attributes = True


class TransacaoIn(BaseModel):
    descricao: str = Field(min_length=1, max_length=120)
    valor: float = Field(gt=0)
    data: Data
    categoria_id: int


class TransacaoOut(BaseModel):
    id: int
    descricao: str
    valor: float
    tipo: TipoTransacao
    data: Data
    categoria_id: int
    categoria_nome: str
    categoria_icone: Optional[str] = None


class MetaIn(BaseModel):
    titulo: str = Field(min_length=2, max_length=100)
    icone: Optional[str] = Field(default="🎯", max_length=8)
    valor_alvo: float = Field(gt=0)
    prazo: Optional[Data] = None


class AporteIn(BaseModel):
    valor: float = Field(gt=0)
    data: Data
    observacao: Optional[str] = Field(default=None, max_length=120)


class AporteOut(AporteIn):
    id: int
    meta_id: int

    class Config:
        from_attributes = True


class MetaOut(MetaIn):
    id: int
    valor_guardado: float
    percentual: int
    falta: float
    aportes: List[AporteOut] = []


class SimulacaoIn(BaseModel):
    tipo_investimento: str = Field(min_length=2, max_length=60)
    valor_mensal: float = Field(gt=0)
    anos: int = Field(ge=1, le=50)
    taxa_mensal: float = Field(ge=0, le=0.1)


class SimulacaoOut(SimulacaoIn):
    id: int
    total_investido: float
    total_final: float
    rendimento: float

    class Config:
        from_attributes = True


# ---------------- Sprint VI ----------------
StatusOrcamento = Literal["ok", "atencao", "estourado"]


class OrcamentoIn(BaseModel):
    categoria_id: int
    valor_limite: float = Field(gt=0)


class OrcamentoOut(OrcamentoIn):
    id: int
    categoria_nome: str
    categoria_icone: Optional[str] = None
    mes: str
    gasto: float
    restante: float
    percentual: int
    status: StatusOrcamento


class MensagemChat(BaseModel):
    papel: Literal["user", "assistant"]
    texto: str = Field(max_length=4000)


class PerguntaAssistente(BaseModel):
    mensagem: str = Field(min_length=1, max_length=1000)
    historico: List[MensagemChat] = Field(default_factory=list, max_length=20)


class RespostaAssistente(BaseModel):
    resposta: str
    modelo: str
    segundos: float
