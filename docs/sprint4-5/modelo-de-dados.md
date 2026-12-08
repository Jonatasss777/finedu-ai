# FinEdu AI — Modelo de dados (Sprints IV e V)

Banco relacional (SQLite por padrão, PostgreSQL via `DATABASE_URL`), mapeado com SQLAlchemy em
[`backend/app/models.py`](../../backend/app/models.py). Todas as entidades têm pelo menos 3 campos
e se relacionam com `usuarios`; cada usuário só enxerga os próprios dados.

```mermaid
erDiagram
    usuarios ||--o{ categorias : "tem"
    usuarios ||--o{ transacoes : "lança"
    usuarios ||--o{ metas : "define"
    usuarios ||--o{ simulacoes_investimento : "salva"
    categorias ||--o{ transacoes : "classifica"
    metas ||--o{ aportes_meta : "recebe"

    usuarios {
        int id PK
        string nome
        string email UK
        string senha_hash
        string telefone
        string data_nascimento
        string perfil_investidor
        datetime criado_em
    }
    categorias {
        int id PK
        string nome
        string tipo "receita | despesa | investimento"
        string icone
        int usuario_id FK
    }
    transacoes {
        int id PK
        string descricao
        float valor
        string tipo "herdado da categoria"
        date data
        int categoria_id FK
        int usuario_id FK
        datetime criado_em
    }
    metas {
        int id PK
        string titulo
        string icone
        float valor_alvo
        date prazo
        int usuario_id FK
        datetime criado_em
    }
    aportes_meta {
        int id PK
        float valor
        date data
        string observacao
        int meta_id FK
    }
    simulacoes_investimento {
        int id PK
        string tipo_investimento
        float valor_mensal
        int anos
        float taxa_mensal
        float total_investido
        float total_final
        int usuario_id FK
        datetime criado_em
    }
```

## Regras de negócio

- Todo usuário novo recebe 9 categorias padrão (Salário, Moradia, Alimentação, Apostas, Renda fixa...).
- O `tipo` da transação vem sempre da categoria escolhida, então uma despesa nunca cai numa categoria de receita.
- Uma categoria com transações não pode ser excluída nem mudar de tipo (integridade referencial).
- O valor guardado de uma meta é a soma dos aportes; o percentual e quanto falta são calculados pela API.
- O saldo do mês é `receitas − despesas − investimentos` do mês escolhido.
- O resultado da simulação é calculado no servidor (juros compostos com aporte mensal), não confiando no front.

## Sprint IV — CRUDs relacionados

| CRUD | Rotas |
|------|-------|
| Categorias | `GET/POST /api/categorias`, `GET/PUT/DELETE /api/categorias/{id}` |
| Transações (1 categoria : N transações) | `GET/POST /api/transacoes` (filtros `tipo`, `mes`, `categoria_id`), `GET/PUT/DELETE /api/transacoes/{id}` |

## Sprint V — Funcionalidades de negócio

| Funcionalidade | O que faz | Rotas |
|----------------|-----------|-------|
| 1. Controle financeiro mensal | Painel com saldo, receitas, despesas, investido total, fluxo de 6 meses e gastos por categoria, a partir das transações | `GET /api/dashboard?mes=AAAA-MM` |
| 2. Metas financeiras com aportes | CRUD de metas e registro/remoção de aportes, com progresso calculado | `/api/metas`, `/api/metas/{id}/aportes` |
| 3. Simulador de investimentos | Simula aporte mensal com juros compostos e salva o histórico de simulações | `GET/POST /api/simulacoes`, `DELETE /api/simulacoes/{id}` |
