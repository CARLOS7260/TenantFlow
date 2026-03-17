# Arquitetura

TenantFlow foi desenhado como um SaaS em camadas, com fronteira clara entre interface, domínio, persistência e automações assíncronas. A ideia é mostrar um sistema que parece produto real, mas ainda assim deixa visível a arquitetura por trás do fluxo.

## Visão geral

```mermaid
flowchart LR
  User[EndUser] --> Web[Next.js App]
  Web --> Api[FastAPI API]
  Api --> Db[(PostgreSQL)]
  Api --> Redis[(Redis Queue)]
  Redis --> Worker[Background Worker]
  Worker --> Billing[Billing / Stripe]
  Worker --> Email[Email Provider]
  Api --> Audit[Audit Log]
  Api --> Metrics[Usage Analytics]
```

## Responsabilidades

### Frontend

- Renderiza o portal SaaS e a experiência de onboarding.
- Faz autenticação, exibe o dashboard e dispara ações operacionais.
- Mantém a interação simples para simular o uso de um produto comercial.

### Backend

- Centraliza autenticação, multi-tenancy e RBAC.
- Expõe endpoints para clientes, planos, assinaturas e auditoria.
- Registra eventos de negócio e cria jobs para processamento assíncrono.

### Worker

- Consome jobs da fila Redis.
- Processa automações como renovação, notificação e sincronização de assinatura.
- Simula integrações com serviços externos como cobrança e email.

### Persistência

- PostgreSQL armazena os dados transacionais do sistema.
- Redis funciona como fila para os processos assíncronos.

## Fluxo principal

1. O usuário acessa o portal e autentica.
2. O frontend consulta a API com o token da sessão.
3. A API valida organização, permissões e regras de negócio.
4. A operação gera atividade, auditoria e, quando necessário, um job.
5. O worker consome o job e atualiza o estado final.
6. O dashboard reflete o novo cenário de forma imediata no próximo refresh.

## Casos de uso cobertos

- Onboarding de uma nova organização.
- Criação de clientes dentro do contexto da workspace.
- Criação e atualização de assinaturas.
- Simulação de renovação e expiração de trial.
- Registro de trilha de auditoria para ações sensíveis.

## Por que essa estrutura funciona bem para portfólio

- Mostra separação real entre interface, API e processamento assíncrono.
- Demonstra domínio de produto, não apenas CRUD isolado.
- Deixa claro como o sistema lida com estado, eventos e automações.
- É fácil de explicar em entrevista porque o fluxo é direto e visual.
