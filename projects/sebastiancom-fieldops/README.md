# SebastianCom FieldOps

**Technical Intelligence & Repair Platform** — uma central local-first para diagnóstico técnico, inventário de redes autorizadas, segurança defensiva, forense, recuperação de dados e gestão de assistência técnica.

<sub>Versão inicial · implementação em andamento · dashboard e MCP locais</sub>

## O produto

O FieldOps transforma ferramentas do Kali Linux em fluxos profissionais de atendimento. Cada execução tem identificador, início, duração, resultado e relatório local. O painel mostra apenas dados reais coletados; quando não existe coleta, apresenta estado vazio em vez de números fictícios.

## Command Center

![FieldOps overview](docs/fieldops-overview.svg)

## Áreas da plataforma

| Área | Entrega |
|---|---|
| Command Center | Estado local, fila, execuções e indicadores |
| Hardware Lab | CPU, RAM, discos, SMART, sensores e periféricos |
| Network Intelligence | Inventário e diagnóstico de conectividade |
| Traffic Lab | Análise offline de PCAP autorizado |
| Security Center | Hardening, configuração e avaliação defensiva |
| Web App Lab | Avaliações de aplicações próprias e laboratórios |
| Digital Forensics | Hashes, metadados, imagens e evidências |
| Data Rescue | Triagem e recuperação com origem preservada |
| Service Desk | Ordens de serviço e histórico |
| Automation Hub | Agendamentos, n8n e Telegram |
| Reports & GitHub | Laudos, testes, documentação e CI |

## O que já existe neste branch

- Catálogo candidato de **147 executáveis** para conferir no host.
- Inventário dinâmico e cálculo de meta de 40%.
- Núcleo inicial com três fluxos predefinidos, somente leitura.
- Histórico local em SQLite e relatórios JSON por execução.
- Dashboard local com indicadores reais e histórico.
- Servidor MCP local via stdio com operações enumeradas.
- Políticas de segurança, arquitetura e execução para Antigravity.
- Testes unitários iniciais para gate, workflow e rejeição de comandos arbitrários.

Isso é uma base funcional inicial, não a plataforma final. A cobertura real ainda precisa ser medida no Kali alvo e crescer por adaptadores validados.

## Meta de integração de ferramentas — 40%

A lista de 147 nomes é um catálogo candidato, não uma afirmação de que todos estão instalados. O inventário detecta os binários disponíveis no Kali.

`cobertura = adaptadores_validados / ferramentas_elegiveis_instaladas * 100`

`meta = ceil(ferramentas_elegiveis_instaladas * 0.40)`

Uma ferramenta só conta no numerador quando está instalada, tem adaptador implementado ligado a um workflow real, passou smoke test não destrutivo e possui referência de evidência. Menção no catálogo, presença no PATH ou mock não contam como integração.

## Arquitetura

- **Kali Everything:** estação de ferramentas e executor local.
- **Raspberry Pi 4:** plano de controle leve, agendamento e centralização.
- **Orange Pi Zero 2W:** executor auxiliar e monitoramento.
- **Tailscale:** comunicação privada entre nós.
- **MCP stdio:** interface enumerada para Antigravity.
- **Python + SQLite:** execução, persistência e histórico.
- **Dashboard HTTP local:** painel read-only em loopback.
- **n8n / Uptime Kuma / Netdata / Dashy:** integrar serviços existentes, sem duplicá-los.

## Instalação e execução

Consulte [docs/BUILD_AND_RUN.md](docs/BUILD_AND_RUN.md).

Resumo:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "mcp[cli]" pytest

# Inventário e cobertura atuais
python scripts/fieldops_core.py

# Dashboard somente leitura
python scripts/fieldops_dashboard.py

# Testes
python -m pytest -q
```

Dashboard: `http://127.0.0.1:8787`.

## MCP no Antigravity

Copie `.agents/mcp_config.example.json` para `.agents/mcp_config.json`, substitua os caminhos de exemplo por caminhos absolutos e recarregue os servidores MCP no Antigravity. Os detalhes estão em [BUILD_AND_RUN.md](docs/BUILD_AND_RUN.md).

O servidor expõe inventário, gate de cobertura, lista de workflows fixos, execução de três diagnósticos somente leitura e histórico. Não há ferramenta de shell arbitrário.

## Visual

- Navy `#0b0f19`, vermelho `#c5162e`, branco `#f6f8fb), cinza `#9ca3af`.
- Interface responsiva, hierarquia visual orientada a evidência e estados explícitos.
- Sem telemetria externa ou CDN obrigatório no dashboard.
- Exemplos e dados fictícios devem ser identificados claramente.

## Segurança e privacidade

- Menor privilégio; não executar como root por padrão.
- Sem comandos arbitrários: allowlist, argumentos fixos e `shell=False`.
- Perfis ativos exigem escopo autorizado; os iniciais são locais e somente leitura.
- Não executar brute force, exploração, phishing, pós-exploração, DoS, spoofing ou deauth.
- Nunca escrever na mídia de origem durante recuperação.
- Não coletar senhas ou conteúdo pessoal desnecessário.
- Não enviar dados de clientes para serviços externos.
- Não versionar relatórios reais, PCAPs, imagens de disco, IPs internos, MACs ou credenciais.
- Alterações em serviços, rede, pacotes e discos exigem aprovação.

## Estado

Este branch é uma entrega inicial de blueprint + MVP local. O próximo marco é executar inventário no Kali real, validar testes no host e expandir adaptadores até passar o gate de 40% com evidência.
