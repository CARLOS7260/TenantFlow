# TenantFlow

TenantFlow é um SaaS multi-tenant de exemplo para gestão de organizações, clientes e assinaturas, desenhado para demonstrar domínio de produto, onboarding, billing, permissões e automações assíncronas.

## O que este projeto mostra

- Multi-tenancy com organização, usuários e papéis.
- Fluxo de onboarding com criação de workspace.
- Gestão de clientes, planos, assinaturas e auditoria.
- Arquitetura com frontend, API e worker em fluxo contínuo.

## Arquitetura

A visão técnica do sistema está documentada em [docs/architecture.md](docs/architecture.md).

```mermaid
flowchart LR
  User[EndUser] --> Web[Next.js App]
  Web --> Api[FastAPI API]
  Api --> Db[(PostgreSQL)]
  Api --> Redis[(Redis Queue)]
  Redis --> Worker[Background Worker]
  Worker --> Stripe[Stripe / Billing]
  Worker --> Email[Email Provider]
  Api --> Audit[Audit Log]
  Api --> Analytics[Usage Analytics]
```

## Stack

- Frontend: Next.js, React, TypeScript
- Backend: FastAPI, SQLAlchemy, Pydantic
- Banco e fila: PostgreSQL e Redis
- Infra: Docker e Docker Compose

## Como executar

```bash
cd "D:\TenantFlow"
docker compose -f infra/docker-compose.yml up --build
```

### Acesso local

- Portal: http://localhost:3000
- API: http://localhost:8000
- Health: http://localhost:8000/health

### Acesso demo

- Email: `owner@acme-studio.dev`
- Senha: `demo1234`

## Roteiro de demo

1. Carregar o workspace demo.
2. Criar um cliente e uma assinatura.
3. Simular upgrade e renovação.
4. Conferir atividades e trilha de auditoria.

## Estrutura do repositório

- `frontend/` portal SaaS
- `backend/` API, domínio e autenticação
- `worker/` jobs assíncronos
- `infra/` Docker Compose e Dockerfiles
- `docs/` arquitetura e cenário de demo

## Links úteis

- [Arquitetura do sistema](docs/architecture.md)
- [Cenários de demo](docs/demo-scenarios.md)
