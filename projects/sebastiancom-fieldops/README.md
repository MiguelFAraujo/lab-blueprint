# SebastianCom FieldOps

**Technical Intelligence & Repair Platform** — uma central local-first para diagnóstico técnico, inventário de redes autorizadas, segurança defensiva, forense, recuperação de dados e gestão de assistência técnica.

> Status: blueprint inicial / implementação em andamento. Nenhuma integração é considerada concluída até executar e validar a ferramenta na máquina Kali alvo.

## Visão

O FieldOps transforma ferramentas instaladas no Kali Linux em fluxos profissionais de atendimento. Em vez de executar comandos soltos, cada fluxo coleta evidências, registra execução e duração, gera recomendações rastreáveis e produz um relatório técnico.

## Áreas da plataforma

| Área | Entrega |
|---|---|
| Command Center | Estado dos nós, fila, execuções e alertas |
| Hardware Lab | CPU, RAM, discos, SMART, sensores e periféricos |
| Network Intelligence | Inventário, descoberta e diagnóstico de conectividade |
| Traffic Lab | Captura autorizada e análise offline de PCAP |
| Security Center | Hardening, configuração e avaliação defensiva |
| Web App Lab | Baseline de aplicações de teste e ativos autorizados |
| Digital Forensics | Hashes, metadados, imagens e evidências |
| Data Rescue | Triagem e recuperação com origem preservada |
| Service Desk | Ordens de serviço, histórico e consentimento |
| Automation Hub | Agendamentos, n8n, Telegram e fila de tarefas |
| Reports & GitHub | Laudos, testes, changelog e CI |

## Arquitetura proposta

- **Kali Everything:** estação de ferramentas e executor local.
- **Raspberry Pi 4:** plano de controle leve, banco, agendamento e painel.
- **Orange Pi Zero 2W:** executor auxiliar e monitoramento.
- **Tailscale:** comunicação privada entre nós.
- **MCP local (stdio):** interface controlada para o Antigravity.
- **FastAPI + HTMX/Jinja:** painel web local, responsivo e sem CDN obrigatório.
- **SQLite:** histórico e fila local transacional.
- **n8n / Uptime Kuma / Netdata / Dashy:** integrar serviços existentes, sem duplicá-los.

## Meta de utilização das ferramentas

A plataforma mantém um catálogo de ferramentas candidatas e verifica quais executáveis realmente existem no Kali. A meta é integrar e validar pelo menos **40% das ferramentas elegíveis detectadas**. Uma ferramenta só entra no numerador quando:
1. existe no host;
2. possui adaptador implementado e associado a um fluxo real;
3. passou por um smoke test seguro e documentado.

A presença no PATH ou uma menção na interface não conta como integração. O percentual e o denominador real só podem ser afirmados depois de executar `scripts/inventory_tools.py` no Kali do usuário.

## Design

- Tema escuro refinado, com navegação lateral e cartões de estado.
- Paleta base: navy `#0b0f19`, vermelho `#c5162e`, branco `#f6f8fb` e cinza `#9ca3af`.
- Hierarquia visual orientada a tarefas: estado, evidência, ação e resultado.
- Layout responsivo para desktop e tablet.
- Estados bem diferenciados: OK, ATENÇÃO, FALHA, BLOQUEADO e NÃO TESTADO.
- Sem dados fictícios apresentados como estado real; exemplos devem ser claramente rotulados como demonstração.

## Primeira execução

1. Abrir este diretório no Antigravity.
2. Fazer inventário do Kali sem instalar ou atualizar pacotes.
3. Executar `python3 scripts/inventory_tools.py`.
4. Revisar `data/inventory/tool-inventory.json` e `tool-coverage.csv`.
5. Implementar adaptadores por perfil, começando pelos fluxos de hardware e rede.
6. Executar testes e registrar o estado de cada ferramenta em `config/adapter-status.json`.

## Regras

- Não executar comandos arbitrários recebidos de prompts.
- Não usar shell concatenado; usar `subprocess` com arrays de argumentos e allowlist.
- Scans ativos só em escopos explicitamente autorizados.
- Recuperação de dados sempre preserva a mídia de origem.
- Operações de escrita, imagem, atualização, estresse e alterações de rede exigem aprovação explícita.
- Não coletar senhas nem conteúdo pessoal desnecessário.
- Não enviar dados de clientes para serviços externos.
- Não publicar evidências reais, endereços internos, MACs ou credenciais.
- Não executar como root por padrão.

## Estado inicial

Este branch contém blueprint, catálogo de referência e inventário de cobertura. O Antigravity deve transformar o blueprint em software funcional, mantendo a rastreabilidade e sem declarar conclusão sem evidência.
