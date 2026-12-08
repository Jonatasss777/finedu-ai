# FinEdu AI — API de Autenticação (Sprint III)

Sistema de registro e login por **e-mail e senha** (sem OAuth de terceiros, conforme exigido),
construído com FastAPI + SQLAlchemy + JWT + bcrypt.

## Como rodar localmente

```bash
# 1. Criar e ativar o ambiente virtual
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Instalar as dependências
pip install -r requirements.txt

# 3. Subir o servidor
uvicorn app.main:app --reload --port 8000
```

A API sobe em `http://127.0.0.1:8000`. A documentação interativa (Swagger) fica em
`http://127.0.0.1:8000/docs` — dá pra testar os três endpoints direto pelo navegador.

Por padrão o banco é **SQLite** (`finedu.db`, criado automaticamente na primeira execução).
Para usar PostgreSQL, defina a variável de ambiente `DATABASE_URL` antes de subir o servidor:

```bash
export DATABASE_URL="postgresql://usuario:senha@localhost:5432/finedu_ai"
```

## Endpoints

| Método | Rota                | Descrição                                      | Sucesso | Erros |
|--------|---------------------|-------------------------------------------------|---------|-------|
| POST   | `/api/auth/register`| Cria uma nova conta (nome, e-mail, senha...)     | `201`   | `400` e-mail já cadastrado / `422` dados inválidos |
| POST   | `/api/auth/login`   | Autentica com e-mail e senha, retorna um token   | `200`   | `401` e-mail ou senha incorretos |
| GET    | `/api/auth/me`      | Retorna o usuário autenticado (rota protegida)   | `200`   | `401` sem token ou token inválido/expirado |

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

O arquivo `../frontend/index.html` já está adaptado para consumir esta API:
as telas de **Cadastro** e **Login** fazem `fetch` para `http://127.0.0.1:8000/api/auth/...`
e exibem mensagens de erro reais (e-mail duplicado, senha incorreta) em vez de simular
tudo em JavaScript. Basta abrir o HTML no navegador com o backend rodando.

## Estrutura de pastas

Os comandos acima devem ser rodados de dentro da pasta `backend/`.

```
backend/
├── app/
│   ├── main.py          # rotas da API (register, login, me)
│   ├── models.py        # entidade Usuario (SQLAlchemy)
│   ├── schemas.py       # validação de entrada/saída (Pydantic)
│   ├── auth_utils.py    # hash de senha (bcrypt) e geração/validação de JWT
│   └── database.py      # conexão com o banco (SQLite por padrão)
├── requirements.txt
└── README.md
```
