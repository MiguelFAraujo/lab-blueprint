# Arquitetura — SebastianCom FieldOps

## Estado implementado versus arquitetura-alvo

A arquitetura abaixo descreve o destino da plataforma. O MVP entregue neste branch implementa inventário/cobertura, SQLite, dashboard local somente leitura e um servidor MCP com três workflows predefinidos. Integrações com Raspberry Pi, Orange Pi, Tailscale, n8n, Uptime Kuma, Netdata e Dashy ainda precisam ser instaladas/configuradas e verificadas no laboratório real.

## 1. Visão lógica

```mermaid
flowchart TB
  AG[Antigravity Agent] <-->|MCP stdio| MCP[FieldOps MCP Server]
  MCP --> REG[Tool Registry / Allowlist]
  REG --> K[Kali Executor]
  K --> TOOLS[Tool adapters]
  K --> DB[(SQLite)]
  K --> REP[HTML / PDF reports]
  K <-->|Tailscale / SSH restrito| RPI[Raspberry Pi Control Plane]
  K <-->|Tailscale / SSH restrito| OP[Orange Pi Worker]
  RPI --> DB
  RPI --> UI[FieldOps Dashboard]
  N8N[n8n] --> API[Internal API]
  API --> QUEUE[Task Queue]
  QUEUE --> K
  U[Uptime Kuma / Netdata] --> UI
  D[Dashy] --> UI
```

## 2. Componentes

### FieldOps MCP Server
Servidor local `stdio` para Antigravity. Expõe operações sem shell livre:
- `inventory_tools`
- `get_tool_coverage`
- `list_workflows`
- `validate_scope`
- `run_workflow`
- `get_run_status`
- `get_report`
- `run_self_tests`

O servidor recebe nomes de perfis e IDs de caso; nunca recebe uma linha de shell arbitrária.

### Tool Registry
Cada adaptador descreve:
- ID e binário;
- finalidade e categoria;
- nível de risco;
- perfis que o utilizam;
- parâmetros permitidos;
- timeout e limite de saída;
- requisitos de privilégio;
- política de autorização;
- smoke test e evidência.

### Executor
- Invoca binários via `subprocess.run([...], shell=False)`.
- Usa allowlist, timeout, limite de stdout/stderr e diretório de trabalho temporário.
- Normaliza exit code, duração, stdout, stderr e versão.
- Bloqueia flags e parâmetros fora do perfil.
- Nunca executa como root por padrão.
- Não permite comandos compostos, pipes ou redirecionamentos fornecidos pelo usuário.

### API e painel
FastAPI, HTMX/Jinja e assets locais. O painel mostra dados vindos do banco, não valores inventados. Serviços acessíveis apenas por localhost/Tailscale com autenticação.

### Persistência
SQLite para primeira versão:
- `devices`
- `cases`
- `runs`
- `tool_executions`
- `findings`
- `evidence`
- `authorizations`
- `scheduled_jobs`
- `audit_events`

Dados de clientes devem ser minimizados, com política de retenção e descarte.

## 3. Perfis operacionais

1. `hardware_quick`: inventário e sensores sem stress test.
2. `storage_health`: identificação, SMART e capacidade em modo somente leitura.
3. `network_inventory`: descoberta somente em CIDR autorizado.
4. `network_quality`: DNS, rota, latência e perda.
5. `pcap_analysis`: análise offline de PCAP autorizado.
6. `linux_hardening`: auditoria local e recomendações.
7. `web_baseline`: TLS e checagens passivas em domínio autorizado.
8. `web_lab_active`: testes ativos exclusivamente em alvo do laboratório isolado.
9. `forensic_triage`: hash, metadados e análise de cópia/imagem.
10. `data_rescue`: operações de recuperação somente após aprovação.
11. `firmware_review`: análise estática de firmware/arquivos.
12. `source_quality`: lint, testes, segredos e dependências do código.

## 4. Distribuição dos nós

| Nó | Responsabilidade | Limite |
|---|---|---|
| Kali | Ferramentas, desenvolvimento e execução local | Não assumir controle do cliente sem autorização |
| Raspberry Pi | Painel, banco, scheduler e API | Preservar recursos limitados; sem cargas pesadas |
| Orange Pi | Worker, monitoramento e tarefas auxiliares | Fila limitada e recursos monitorados |
| Tailscale | Transporte privado | Não expor serviços publicamente |

## 5. Observabilidade

Toda execução gera:
- `run_id` único;
- nome do perfil e ferramentas chamadas;
- timestamp UTC e horário local de exibição;
- duração por ferramenta e total;
- status de cada passo;
- versão do binário;
- código de saída;
- hash dos artefatos quando aplicável;
- autorização e escopo vinculados;
- erro e ação de recuperação.

## 6. Resiliência

- Fila durável com estados queued/running/succeeded/failed/cancelled.
- Lock contra execução duplicada.
- Timeouts e retentativas apenas para operações idempotentes.
- Resultado local em caso de indisponibilidade do Raspberry.
- Backups testados e restauração documentada.
