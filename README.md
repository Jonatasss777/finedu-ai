# FinEdu AI

Plataforma web de educação e controle financeiro para jovens de 18 a 30 anos, com foco em
organizar a vida financeira e mostrar, na prática, o risco das apostas frente aos investimentos.

Projeto da disciplina de **Análise e Projeto de Sistemas** (Ciência da Computação).

## Funcionalidades

- Controle financeiro (receitas e despesas)
- Metas financeiras
- Simulador de investimentos
- Comparador aposta x investimento
- Conteúdo educativo e quiz
- Assistente de IA local (Ollama)
- Orçamento mensal por categoria
- Perfil do usuário

## Estrutura do repositório

```
finedu-ai/
├── backend/          # API em FastAPI + SQLAlchemy (auth, CRUDs e regras de negócio)
├── frontend/         # Interface web em HTML/JS (index.html + Chart.js local em vendor/)
└── docs/
    ├── prototipos/   # Telas do protótipo (login, cadastro, dashboard, financeiro, simulador, perfil)
    ├── sprint2/      # Documento de Visão do Produto, Backlog e apresentação
    ├── sprint4-5/    # Modelo de dados (DER) e funcionalidades das Sprints IV e V
    └── sprint6/      # IA local (Ollama) e orçamento mensal
```

## Entregas por sprint

| Sprint | Entrega | Onde está |
|--------|---------|-----------|
| I e II | Protótipos das telas | `docs/prototipos/` |
| II     | Visão do produto, personas, user stories, backlog (MoSCoW), riscos e DER | `docs/sprint2/` |
| III    | Cadastro e login por e-mail e senha, integrados ao protótipo | `backend/` e `frontend/` |
| IV     | CRUDs relacionados de Categorias e Transações (front + back + banco) | `backend/app/routers/`, tela Financeiro |
| V      | Modelo relacional completo e 3 funcionalidades de negócio: controle financeiro mensal, metas com aportes e simulador com histórico | [`docs/sprint4-5/modelo-de-dados.md`](docs/sprint4-5/modelo-de-dados.md) |
| VI     | Assistente de IA rodando localmente com Ollama e orçamento mensal por categoria com alertas | [`docs/sprint6/README.md`](docs/sprint6/README.md) |

## Como rodar

Requer **Python 3.10+**.

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Com a API no ar, abra `frontend/index.html` no navegador. O botão **Entrar como visitante** cria uma conta
de demonstração já com 6 meses de transações, metas e uma simulação, bom para apresentar. A documentação interativa da API fica em
`http://127.0.0.1:8000/docs`. Mais detalhes em [`backend/README.md`](backend/README.md).

Para o **Assistente** funcionar, instale o [Ollama](https://ollama.com/download) e rode `ollama pull qwen2.5:3b`
(passo a passo em [`docs/sprint6/README.md`](docs/sprint6/README.md)). O resto do sistema funciona sem ele.
