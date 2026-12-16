# FinEdu AI — Sprint VI: IA local e Orçamento mensal

**Objetivos da sprint**

1. Implementar uma funcionalidade de IA com **modelos locais**, sem uso de serviços online.
2. Implementar uma funcionalidade de negócio além das entregues na N1 (Sprints I a V).

| Funcionalidade | O que faz | Onde está |
|---|---|---|
| **Assistente FinEdu (IA local)** | Chat de educação financeira que roda um modelo de linguagem aberto **no próprio computador** com o [Ollama](https://ollama.com). Responde dúvidas (CDI, juros compostos, reserva de emergência...) e analisa os gastos, orçamentos e metas do usuário. Nenhum dado sai da máquina. | `backend/app/routers/assistente.py`, tela **Assistente** |
| **Orçamento mensal por categoria** | O usuário define um limite de gasto mensal por categoria de despesa e acompanha gasto, quanto ainda pode gastar e o status (dentro do limite, atenção a partir de 80%, estourou). Os alertas aparecem no Painel. | `backend/app/routers/orcamentos.py`, tela **Orçamentos** e card no **Painel** |

## 1. Assistente FinEdu com IA local (Ollama)

### Como funciona

```
Navegador ──POST /api/assistente/chat/stream──▶ FastAPI ──POST /api/chat──▶ Ollama (localhost:11434)
                                           │                              │
                              monta o contexto do usuário        roda o modelo qwen2.5:3b
                              (saldo, gastos, orçamentos, metas)  na CPU/GPU da máquina
```

1. O front-end envia a pergunta e as últimas mensagens da conversa.
2. A API monta um *prompt de sistema* com as regras do assistente (português, linguagem simples,
   desencorajar apostas, não recomendar produto específico) e um **resumo dos dados do usuário no mês**.
3. A API chama o Ollama em `http://localhost:11434/api/chat` (só rede local) e devolve a resposta,
   o nome do modelo e o tempo que levou.
4. Se o Ollama estiver desligado ou o modelo não estiver baixado, a API responde `503` com a instrução
   de como resolver, e a tela mostra o aviso.

O modelo padrão é o **Qwen 2.5 3B** (≈ 2 GB, licença aberta, bom em português e roda em notebook sem GPU).
Dá para trocar por qualquer modelo do Ollama com a variável `OLLAMA_MODEL` (ex.: `llama3.2:3b`, `gemma3:4b`).

### Instalação (uma vez)

```bash
# Linux
curl -fsSL https://ollama.com/install.sh | sh
# Windows / macOS: baixe o instalador em https://ollama.com/download

ollama pull qwen2.5:3b      # baixa o modelo (só precisa de internet nesta etapa)
ollama serve                # se ainda não estiver rodando como serviço
```

Depois disso o assistente funciona **com a internet desligada**.

### Endpoints

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/assistente/status` | Diz se o Ollama está no ar e se o modelo já foi baixado |
| POST | `/api/assistente/chat` | `{ "mensagem": "...", "historico": [{"papel":"user","texto":"..."}] }` → `{ "resposta", "modelo", "segundos" }` |
| POST | `/api/assistente/chat/stream` | Mesmo corpo; devolve a resposta aos poucos (texto puro), usado pela tela para mostrar o texto enquanto o modelo gera |

Quando o status confirma que o modelo está instalado, a API já carrega o modelo na memória em segundo plano
(`keep_alive` de 30 minutos), para a primeira pergunta não demorar tanto.

Variáveis de ambiente: `OLLAMA_URL` (padrão `http://localhost:11434`), `OLLAMA_MODEL` (padrão `qwen2.5:3b`),
`OLLAMA_TIMEOUT` (padrão 180 s).

## 2. Orçamento mensal por categoria

### Regras de negócio

- Só categorias do tipo **despesa** podem ter orçamento.
- Cada categoria tem **no máximo um** orçamento (restrição `UNIQUE(usuario_id, categoria_id)`).
- O limite vale para todos os meses; o gasto é a soma das despesas da categoria no mês consultado.
- Status: **ok** abaixo de 80%; **atenção** de 80% até 100%; **estourado** acima do limite.
- O Painel mostra só os orçamentos em atenção ou estourados do mês atual.
- Excluir uma categoria (sem transações) exclui o orçamento dela junto.

### Nova tabela

```mermaid
erDiagram
    usuarios ||--o{ orcamentos : "define"
    categorias ||--o| orcamentos : "tem limite"

    orcamentos {
        int id PK
        float valor_limite
        int categoria_id FK
        int usuario_id FK
        datetime criado_em
    }
```

### Endpoints

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/orcamentos?mes=AAAA-MM` | Lista os orçamentos com gasto, restante, percentual e status do mês |
| POST | `/api/orcamentos` | `{ "categoria_id", "valor_limite" }` |
| PUT | `/api/orcamentos/{id}` | Altera categoria ou limite |
| DELETE | `/api/orcamentos/{id}` | Exclui |
| GET | `/api/dashboard` | Ganhou o campo `alertas_orcamento` |

A conta de visitante já vem com 4 orçamentos de exemplo (Alimentação, Transporte, Lazer e Moradia),
com pelo menos um estourado e um em atenção para a demonstração.
