# FinEdu AI

Plataforma web de educação e controle financeiro para jovens de 18 a 30 anos, com foco em
organizar a vida financeira e mostrar, na prática, o risco das apostas frente aos investimentos.

Projeto da disciplina de **Análise e Projeto de Sistemas** (Ciência da Computação).

## Funcionalidades previstas

- Controle financeiro (receitas e despesas)
- Metas financeiras
- Simulador de investimentos
- Comparador aposta x investimento
- Conteúdo educativo e quiz
- Assistente de IA
- Perfil do usuário

## Estrutura do repositório

```
finedu-ai/
├── backend/          # API em FastAPI (autenticação com e-mail e senha, JWT, bcrypt)
├── frontend/         # Protótipo navegável em HTML (index.html)
└── docs/
    ├── prototipos/   # Telas do protótipo (login, cadastro, dashboard, financeiro, simulador, perfil)
    └── sprint2/      # Documento de Visão do Produto, Backlog e apresentação
```

## Entregas por sprint

| Sprint | Entrega | Onde está |
|--------|---------|-----------|
| I e II | Protótipos das telas | `docs/prototipos/` |
| II     | Visão do produto, personas, user stories, backlog (MoSCoW), riscos e DER | `docs/sprint2/` |
| III    | Cadastro e login por e-mail e senha, integrados ao protótipo | `backend/` e `frontend/` |

## Como rodar

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Com a API no ar, abra `frontend/index.html` no navegador. A documentação interativa da API fica em
`http://127.0.0.1:8000/docs`. Mais detalhes em [`backend/README.md`](backend/README.md).
