# FinEdu AI — API

API em FastAPI + SQLAlchemy + JWT + bcrypt.

- **Sprint III:** registro e login por **e-mail e senha** (sem OAuth de terceiros).
- **Sprint IV:** CRUDs relacionados de Categorias e Transações.
- **Sprint V:** controle financeiro mensal (dashboard), metas com aportes e simulador de investimentos.
  Modelo de dados e regras em [`docs/sprint4-5/modelo-de-dados.md`](../docs/sprint4-5/modelo-de-dados.md).
- **Sprint VI:** orçamento mensal por categoria e Assistente de IA local com Ollama.
  Detalhes em [`docs/sprint6/README.md`](../docs/sprint6/README.md).

## Como rodar localmente

```bash
# Requer Python 3.10 ou mais novo
# 1. Criar e ativar o ambiente virtual
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Instalar as dependências
pip install -r requirements.txt

# 3. Subir o servidor
uvicorn app.main:app --reload --port 8000
```

A API sobe em `http://127.0.0.1:8000`. A documentação interativa (Swagger) fica em
`http://127.0.0.1:8000/docs` — dá pra testar todos os endpoints direto pelo navegador.

Por padrão o banco é **SQLite** (`finedu.db`, criado automaticamente na primeira execução).
Para usar PostgreSQL, defina a variável de ambiente `DATABASE_URL` antes de subir o servidor:

```bash
export DATABASE_URL="postgresql://usuario:senha@localhost:5432/finedu_ai"
```

## Endpoints de autenticação

| Método | Rota                | Descrição                                      | Sucesso | Erros |
|--------|---------------------|-------------------------------------------------|---------|-------|
| POST   | `/api/auth/register`| Cria uma nova conta (nome, e-mail, senha...)     | `201`   | `400` e-mail já cadastrado / `422` dados inválidos |
| POST   | `/api/auth/login`   | Autentica com e-mail e senha, retorna um token   | `200`   | `401` e-mail ou senha incorretos |
| GET    | `/api/auth/me`      | Retorna o usuário autenticado (rota protegida)   | `200`   | `401` sem token ou token inválido/expirado |
| POST   | `/api/auth/demo`    | Cria uma conta de demonstração com dados de exemplo | `200` | — |
| PUT    | `/api/auth/me`      | Atualiza nome, telefone, data de nascimento e perfil de investidor | `200` | `401` / `422` |
| PUT    | `/api/auth/senha`   | Troca a senha (confere a senha atual)            | `204`   | `400` senha atual incorreta / `401` |

As rotas de `/api/categorias`, `/api/transacoes`, `/api/metas`, `/api/simulacoes`, `/api/dashboard`, `/api/orcamentos` e `/api/assistente`
exigem o token e estão documentadas no Swagger (`/docs`) e no documento de modelo de dados.

> Se você já tinha um `finedu.db` da Sprint III, as tabelas novas são criadas sozinhas ao subir a API.
> Usuários antigos começam sem categorias; é só criar pela tela ou apagar o `finedu.db` para recomeçar.

A senha nunca é armazenada em texto puro: é transformada em hash com **bcrypt** antes de ir para
o banco (campo `senha_hash`, conforme o DER do projeto). O login compara o hash, nunca a senha crua.
Ao autenticar com sucesso, a API devolve um **JWT** que expira em 24h; as rotas protegidas exigem
esse token no header `Authorization: Bearer <token>`.

## Testando pelo terminal

```bash
# Registro
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"nome":"Jonatas Andrade","email":"jonatas@email.com","senha":"senha123"}'

# Login com sucesso
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"jonatas@email.com","senha":"senha123"}'

# Login com erro (senha errada)
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"jonatas@email.com","senha":"errada"}'
```

## Integração com o front-end (protótipo FinEdu AI)

O arquivo `../frontend/index.html` consome esta API: Cadastro, Login, Painel, Financeiro,
Metas e Simulador fazem `fetch` para `http://127.0.0.1:8000/api/...`
e exibem mensagens de erro reais (e-mail duplicado, senha incorreta) em vez de simular
tudo em JavaScript. Basta abrir o HTML no navegador com o backend rodando.

## Estrutura de pastas

Os comandos acima devem ser rodados de dentro da pasta `backend/`.

```
backend/
├── app/
│   ├── main.py          # app FastAPI + rotas de autenticação (register, login, me, demo)
│   ├── deps.py          # dependência que valida o token (usuário autenticado)
│   ├── seed.py          # categorias padrão e dados da conta demo
│   ├── routers/         # categorias, transacoes, metas, simulacoes, dashboard, orcamentos, assistente
│   ├── models.py        # entidades do banco (SQLAlchemy)
│   ├── schemas.py       # validação de entrada/saída (Pydantic)
│   ├── auth_utils.py    # hash de senha (bcrypt) e geração/validação de JWT
│   └── database.py      # conexão com o banco (SQLite por padrão)
├── requirements.txt
└── README.md
```
