# Arquitetura do Ecossistema & Mapa de Responsabilidades (ADR-006)

## 1. Decisão Arquitetural: Ecossistema Modular Integrado
Em vez de duplicar CRM, WhatsApp ou sistema de Ordens de Serviço dentro do FieldOps, adotamos separação clara de fontes oficiais:

| Sistema | Fonte Oficial de Dados | Papel |
|---|---|---|
| **IDT-OS (`idt-mapos-web`)** | Clientes, Ordens de Serviço, Produtos, Serviços, Cobranças | Origem oficial das OS comerciais |
| **IDT Atendimento** | Conversas WhatsApp, triagem, handoff bot/humano, agendamentos | Canal único de mensageria |
| **SebastianCom FieldOps** | Execução técnica, diagnósticos Kali, evidências, laudos HTML, auditoria | Motor técnico e painel privado |
| **n8n** | Orquestração de fluxos externos e notificações | Barramento de automações externas |
| **Uptime Kuma / Netdata / Dashy** | Disponibilidade, telemetria de host e catálogo de atalhos | Observabilidade |
| **Tailscale** | Rede privada cifrada entre Kali, Lab e SBCs | Transporte privado |
| **Inteligência do Topo (Site)** | Captação pública, Estúdio, portfólio e prévia comercial FieldOps | Vitrine pública (sem painel privado) |

## 2. Decisão sobre Inteligência do Topo v2 (Go + Next.js + Postgres + Redis)
- A base `inteligencia-do-topo-v2` permanece como referência futura de Design System e componentes compartilhados.
- **Decisão**: não migrar o FieldOps para Go/Next.js/Postgres/Redis agora, pois o núcleo Python + SQLite local-first já atende 100% do laboratório offline com zero dependências de banco externo e integração direta com os binários Kali e SDK MCP.

## 3. Identificadores Correlacionáveis
- `customer_id`: referência do cliente no IDT-OS
- `os_id`: ID da Ordem de Serviço no IDT-OS (ou `os_number` local)
- `device_id`: identificador do equipamento analisado
- `conversation_ref`: referência minimizada de atendimento no IDT Atendimento (sem conteúdo de chat)
- `run_id`: UUID único de execução no FieldOps
- `workflow_id`: perfil autorizado executado
- `evidence_id`: referência do artefato gerado (`reports/<run_id>.json|html`)
- `event_id`: registro na trilha de auditoria imutável (`audit_events`)
