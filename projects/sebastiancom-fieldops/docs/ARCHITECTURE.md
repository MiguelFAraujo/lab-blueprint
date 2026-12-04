# Arquitetura — SebastianCom FieldOps 2.0

## Estado implementado

O **FieldOps 2.0** evolui o MVP inicial para uma plataforma operacional modular local-first organizada em `src/fieldops/` e `scripts/`:

- `src/fieldops/db.py`: SQLite com migrações versionadas (`schema_migrations` v1–v4), preservando `runs` e `adapter_runs`, e adicionando `devices`, `service_orders`, `scheduled_jobs`, `task_queue`, `audit_events`, `infra_checks` e `app_settings`.
- `src/fieldops/service_desk.py`: cadastro de equipamentos, ciclo completo de Ordens de Serviço (`aberta` → `em_diagnostico` → `aguardando_aprovacao` → `em_execucao` → `concluida` → `entregue`) e minimização de dados (bloqueio de CPF).
- `src/fieldops/scheduler.py`: Automation Hub persistente com recorrência (`interval`, `daily`, `weekly`), janela de operação (`HH:MM`), pausa/retomada, fila com deduplicação por `workflow_id`, controle de concorrência e registro de falhas.
- `src/fieldops/infra.py`: verificações reais não-destrutivas sob demanda para estação Kali, Tailscale e nós/serviços externos configurados via variáveis de ambiente (sem fabricar nós online).
- `src/fieldops/reports.py`: geração de laudos técnicos HTML a partir de execuções e OS reais.
- `src/fieldops/audit.py`: trilha de auditoria imutável para criação, atualização, execução, agendamento, cancelamento e encerramento.
- `src/fieldops/web.py` + `src/fieldops/ui.py`: API REST local (`127.0.0.1:8787`) e interface web com 11 áreas de navegação, tema escuro/claro persistido, pesquisa global e zero botões decorativos.
- `scripts/fieldops_core.py` + `scripts/adapters.py` + `scripts/validate_adapters.py`: 9 workflows read-only e 46 adaptadores funcionais validados com parsers estruturados (`41,82%`), separados dos 13 adaptadores `CALLABLE`.
- `scripts/fieldops_mcp.py`: servidor MCP `stdio` sem shell livre, expondo ferramentas de inventário, diagnósticos, Service Desk, equipamentos, automação, relatórios, infraestrutura e auditoria.

## Fluxos integrados

1. **Atendimento**: Equipamento → Ordem de Serviço → Diagnóstico vinculado → Laudo HTML → Histórico & Auditoria → Encerramento.
2. **Automação**: Agendamento persistente → Janela operacional → Fila deduplicada → Workflow autorizado → Registro SQLite & Auditoria.
