# Instruções para o Candidato

## Informações Gerais

Obrigado por participar do nosso processo! Este desafio nos ajuda a entender como você resolve problemas reais de engenharia.

### Tempo
- **Estimativa:** ~3 horas
- **Prazo de entrega:** 5 dias corridos
- Não esperamos que você gaste mais que o estimado

### O que valorizamos
- **Código Python idiomático** - Pythonic > clever
- **Decisões de design claras** - Documente seus trade-offs
- **Testes** - Cobertura dos casos principais
- **Código que funciona** > código perfeito incompleto

### Entrega
1. Crie um repositório **privado** no GitHub
2. Adicione `[GITHUB_USERS]` como colaboradores
3. Inclua um `README.md` com:
- Como rodar o projeto
- Decisões técnicas e trade-offs
- O que você faria com mais tempo
4. Envie o link para `[EMAIL]`

### Dúvidas
- Email: `[EMAIL]` (resposta em até 24h úteis)
- Assunções razoáveis são bem-vindas (documente-as)

---

# O Desafio

## Contexto

Você vai construir uma **mini pipeline de processamento de dados** exposta via API.

Imagine um cenário onde recebemos dados de múltiplas fontes (arquivos CSV/JSON) e precisamos:
1. Ingerir os dados
2. Transformar/limpar
3. Agregar
4. Expor via API

---

## Requisitos

### Parte 1: Ingestão de Dados (1h)

Crie um módulo que:

1. Leia arquivos de dados de um diretório (`/data/input/`)
2. Suporte **CSV** e **JSON**
3. Valide o schema dos dados
4. Trate erros graciosamente (arquivo corrompido, campo faltando, etc.)

**Dados de exemplo** (crie você mesmo para testar):

*transactions.json*
```json
[
  {
    "id": "tx_001", 
    "user_id": "u_123", 
    "amount": 150.00, 
    "currency": "BRL", 
    "timestamp": "2024-01-15T10:30:00Z", 
    "status": "completed"
  },
  {
    "id": "tx_002", 
    "user_id": "u_456", 
    "amount": 75.50, 
    "currency": "BRL", 
    "timestamp": "2024-01-15T11:45:00Z", 
    "status": "pending"
  }
]
```

*users.csv*
```csv
user_id,name,email,created_at,tier
u_123,João Silva,joao@email.com,2023-06-01,premium
u_456,Maria Santos,maria@email.com,2023-08-15,basic
```

---

### Parte 2: Transformação e Agregação (1h)

Crie um módulo de transformação que:

1. **Enriqueça** transações com dados do usuário
2. **Converta** valores para uma moeda base (pode usar rate fixo)
3. **Agregue** dados por período:
- Total de transações por dia
- Valor total por tier de usuário
- Top 5 usuários por volume

**Output esperado** (estrutura sugerida):
```python
{
  "daily_summary": [{
    "date": "2024-01-15", 
    "count": 10, 
    "total_amount": 1500.00
  }],
  "by_tier": {
    "premium": {
      "count": 5, 
      "total": 1000.00
    },
    "basic": {
      "count": 5, 
      "total": 500.00
    }
  },
  "top_users": [{
    "user_id": "u_123", 
    "name": "João Silva", 
    "total": 500.00
  }]
}
```

---

### Parte 3: API com FastAPI (1h)

Exponha os dados via API REST:

```
GET /health # Health check
POST /ingest # Trigger ingestão manual
GET /summary # Retorna agregações
GET /summary?date=2024-01-15 # Filtro por data
GET /transactions # Lista transações (paginado)
GET /transactions/{id} # Detalhe de uma transação
GET /users/{user_id}/stats # Stats de um usuário específico
```

**Requisitos da API:**
- Validação de input com Pydantic
- Tratamento de erros apropriado
- Documentação automática (Swagger)

---

## Requisitos Técnicos

### Obrigatório
- [ ] Python 3.10+
- [ ] FastAPI
- [ ] Pydantic para validação
- [ ] Testes (pytest) - mínimo: casos principais
- [ ] README com instruções

### Livre escolha (justifique)
- Storage: in-memory, SQLite, ou outro
- Estrutura de pastas
- Libs auxiliares

### Bônus (não obrigatório)
- [ ] Docker/docker-compose
- [ ] Async onde faz sentido
- [ ] Logging estruturado
- [ ] Type hints completos
- [ ] CI com GitHub Actions

---

## O que NÃO queremos

- Over-engineering (não precisa de Kafka, Celery, etc.)
- Código copiado sem entendimento
- Projeto incompleto com features extras

---

## Dicas

1. **Comece pelo core** - Ingestão e transformação funcionando > API bonita
2. **Testes primeiro** - Ajudam a pensar nos edge cases
3. **Git history** - Commits atômicos mostram seu processo
4. **README importa** - Decisões documentadas valem muito