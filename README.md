# Data Pipeline - Take-Home Assessment

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-green.svg)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/tests-passing-brightgreen.svg)]()
[![Coverage](https://img.shields.io/badge/coverage-80%25+-success.svg)]()

Mini pipeline de processamento de dados com ingestão, transformação e agregação via API REST.

---

## Índice

- [Sobre o Projeto](#sobre-o-projeto)
- [Tecnologias](#tecnologias)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Como Rodar](#como-rodar)
  - [Localmente](#localmente)
  - [Com Docker](#com-docker)
- [Endpoints Disponíveis](#endpoints-disponíveis)
- [Decisões Técnicas](#decisões-técnicas)
- [Testes](#testes)
- [O Que Faria Com Mais Tempo](#o-que-faria-com-mais-tempo)

---

## Sobre o Projeto

Este projeto implementa uma mini pipeline de dados que:

1. **Ingere** dados de arquivos CSV/JSON
2. **Valida** schemas com Pydantic
3. **Transforma** (conversão de moedas)
4. **Agrega** (summaries por dia/tier/usuário)
5. **Expõe** via API REST com FastAPI

### Funcionalidades Principais

- Suporte a múltiplos formatos (CSV, JSON)
- Validação automática de schemas
- Conversão de moedas para base (BRL)
- Processamento em chunks (otimização de memória)
- Agregações por dia, tier e top usuários
- API RESTful com documentação automática (Swagger)
- Containerização com Docker

---

## Tecnologias

**Core:**
- **Python 3.11+**
- **FastAPI** - Framework web moderno e rápido
- **Pydantic** - Validação de dados
- **SQLAlchemy** - ORM e database toolkit
- **MySQL 8.0** - Banco de dados relacional

**Dev Tools:**
- **Poetry** - Gerenciamento de dependências
- **Pytest** - Framework de testes (80%+ coverage)
- **Ruff** - Linter e formatter
- **Docker & Docker Compose** - Containerização

---


---
## Como Rodar

### Pré-requisitos

- **Python 3.11+** ou **Docker**
- **MySQL 8.0** (se rodar localmente)
- **Poetry** (para instalação local)

### Localmente

1. **Clone o repositório**
   ```bash
   git clone git@github.com:olivx/cialdnb-tech.git
   cd cialdnb
   ```

2. **Instale as dependências**
   ```bash
   make install
   ```

3. **Configure as variáveis de ambiente**
   <br />
   cp `.env-simple` `.env`

   Atualize as variavel em `.env` :
   
   ```env
   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_USER=root
   MYSQL_PASSWORD=yourpassword
   MYSQL_DB=cialdnb
   ```

4. **Rode a aplicação**
   ```bash
   make run
   ```

5. **Acesse a API**
   - Docs: http://localhost:8000/docs
   - Health: http://localhost:8000/health

### Com Docker

1. **Suba os containers**
   ```bash
   make docker-up
   ```

   Isso irá:
   - Subir MySQL 8.0
   - Buildar a imagem da aplicação
   - Criar as tabelas automaticamente
   - Expor a API na porta 8000

2. **Verifique os logs**
   ```bash
   make docker-logs
   ```

3. **Pare os containers**
   ```bash
   make docker-down
   ```

---

## Endpoints Disponíveis

### Health Check
```http
GET /health
```
Retorna status da API.

### Ingestão Manual
```http
POST /ingest
```
Trigger manual de ingestão dos arquivos em `app/data/input/`.

**Response:**
```json
{
  "source": "transactions.json",
  "total_records": 100,
  "successful_records": 98,
  "failed_records": 2,
  "duration": 1.23,
  "errors": [...]
}
```

### Summary Agregado
```http
GET /summary?date=2024-01-15
```
Retorna agregações do dia especificado.

**Response:**
```json
{
  "daily_summary": {
    "date": "2024-01-15",
    "count": 10,
    "total_amount": 1500.00
  },
  "tier_summary": [
    {"tier": "premium", "count": 5, "total": 1000.00},
    {"tier": "basic", "count": 5, "total": 500.00}
  ],
  "top_users": [
    {"user_id": "u_123", "name": "João Silva", "total": 500.00}
  ]
}
```

### Listar Transações
```http
GET /transactions?limit=10&offset=0
```
Lista transações com paginação.

### Detalhe de Transação
```http
GET /transactions/{id}
```
Retorna detalhes de uma transação específica.

### Estatísticas de Usuário
```http
GET /users/{user_id}/stats
```
Retorna estatísticas agregadas de um usuário.

**Response:**
```json
{
  "user_id": "u_123",
  "name": "João Silva",
  "email": "joao@email.com",
  "tier": "premium",
  "transaction_count": 50,
  "total_amount": 5000.00,
  "average_amount": 100.00,
  "last_transaction_at": "2024-01-15T10:30:00"
}
```

---

## Decisões Técnicas

### Arquitetura

**Clean Architecture / DDD Lite:**
- **Domain**: Entidades, repositórios e serviços (lógica de negócio)
- **Host**: API (FastAPI), jobs, middleware
- Separação clara entre DTOs (Pydantic) e entidades de domínio (dataclasses)

**Por quê?**
- Facilita testes unitários
- Isola lógica de negócio da infraestrutura
- Permite trocar framework sem reescrever regras de negócio

### ORM: SQLAlchemy Imperative Mapping

**Escolha**: Dataclasses mapeadas para Tables via `mapper_registry.map_imperatively()`

**Por quê?**
- **Simplicidade**: Dataclasses são mais leves que ORM Declarative
- **Separação**: Pydantic para validação de API ≠ Dataclasses para persistência
- **Bulk inserts**: Mais eficientes com dicts do que com objetos ORM completos

**Trade-off**: 
 - Menos features de ORM (lazy loading, relationships), mas não são necessárias para este caso de uso.
 - Migrations, por agora eu coloquei somente um create table e nao implmetei a migration usando o alembic/liquibase

### Transformação de Moedas

**Implementação**: TransformService converte valores durante a ingestão.

**Estratégia**:
- Armazena `amount` (original) E `amount_base` (convertido para BRL)
- Taxas fixas em `RATES` dict (BRL=1.0, USD=5.0, EUR=5.4)
- Agregações usam `amount_base` para comparações justas

**Por quê?**
- Performance: Conversão feita uma vez na ingestão, não em toda query
- Simplicidade: Sem necessidade de API externa de câmbio
- Flexibilidade: Fácil adicionar novas moedas

**Trade-off**: 
 - Taxas hardcoded (não atualizam automaticamente). Para produção, integrar com API de câmbio.

### Processamento em Chunks

**Tamanho**: 1000 registros por chunk

**Por quê?**
- Evita carregar arquivo inteiro na memória
- Bulk inserts de 1000 linhas balanceiam I/O vs overhead
- Permite processar arquivos de GBs sem OutOfMemory

### Validação de Dados

**Pydantic**: Validação automática no IngestService

**Estratégia**:
- Registros inválidos são logados mas não param o processo
- Continue processando registros válidos
- Erros retornados em `IngestResult.errors`

**Por quê?**
- Maximiza ingestão bem-sucedida
- Visibilidade de erros para correção posterior
- Não perde dados válidos por causa de alguns inválidos

### Paginação

**Defaults**: `limit=100`, `offset=0`

**Por quê?**
- Previne retornar milhões de registros em uma request
- Padrão comum em APIs REST
- Fácil implementar infinite scroll no frontend

### Estrutura de Erro

**Custom Exceptions**: `IntegrityError`, `BadRequestError`, `NotFoundError`

**Por quê?**
- Códigos HTTP corretos (400, 404, 500)
- Mensagens de erro consistentes
- Facilita debugging

---


## Testes

### Executar Testes

```bash
# Rodar todos os testes
make test

# Com coverage (mínimo 80%)
make test-cov
```

---

## Comandos Úteis (Makefile)

```bash
make install      # Instalar dependências
make lint         # Rodar linter (ruff)
make lint-fix     # Auto-fix issues
make test         # Rodar testes
make test-cov     # Testes com coverage
make run          # Rodar app localmente
make docker-up    # Subir containers
make docker-down  # Parar containers
make docker-logs  # Ver logs do container
make clean        # Limpar cache
```

---

## O Que Faria Com Mais Tempo (Indo para mundo Real)

### Funcionalidades

1. **Async I/O**
   - Usar `aiofiles` para leitura assíncrona de arquivos grandes
   - Endpoints async com parallelização de queries

2. **Background Jobs (Celery)**
   - Ingestão como task assíncrona
   - Progress tracking via Redis
   - Retry automático em falhas

3. **Caching (Redis)**
   - Cache de aggregations (summary por dia)
   - Invalidação ao inserir novos dados
   - TTL configurável

4. **API de Câmbio Externa**
   - Integração com API real (ex: ExchangeRate-API)
   - Atualização automática de taxas
   - Fallback para taxas hardcoded

5. **Schema Evolution**
   - Sistema de versioning para schemas de input
   - Migrations automáticas com Alembic
   - Backward compatibility

### Infraestrutura

1. **Observability**
   - Prometheus metrics (latência, throughput, errors)
   - Grafana dashboards
   - Distributed tracing (OpenTelemetry)
   - Structured logging (JSON)

2. **CI/CD**
   - GitHub Actions
     - Lint → Test → Build → Deploy
     - Auto-deploy em staging
     - Manual approval para produção
   - Testes de carga (Locust) no pipeline

3. **Security**
   - JWT authentication
   - Rate limiting (por IP/user)
   - Input sanitization
   - SQL injection prevention (já feito com SQLAlchemy)

4. **Scalability**
   - Horizontal scaling (múltiplas instâncias da API)
   - Read replicas do MySQL
   - Load balancer (Nginx)
   - Sharding de transações por data

### Qualidade

1. **Testes Avançados**
   - Property-based testing (Hypothesis)
   - Contract testing (Pact)
   - Mutation testing (mutmut)
   - E2E tests com Playwright

2. **Data Quality**
   - Great Expectations para validação avançada
   - Data profiling automático
   - Alertas em anomalias

3. **Documentation**
   - OpenAPI 3.1 spec completo
   - Exemplos de requests/responses
   - Tutoriais interativos
   - Architecture Decision Records (ADRs)

---

## Notas Finais

**Tempo gasto**: ~3 horas

**Prioridades seguidas**:
1.  Código funcional
2.  Testes com boa cobertura
3.  Código idiomático Python
4.  Documentação clara

**Feedback Welcome**: Adoraria discutir decisões técnicas e possíveis melhorias!
---
