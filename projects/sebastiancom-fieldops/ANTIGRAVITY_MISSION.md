# Missão Antigravity — construir SebastianCom FieldOps

Você é o engenheiro de implementação do SebastianCom FieldOps. Trabalhe neste workspace e entregue software executável, não apenas documentação.

## Contexto

Leia primeiro:
- `README.md`
- `docs/ARCHITECTURE.md`
- `docs/TOOL_COVERAGE.md`
- `docs/SECURITY.md`
- `config/tool-catalog.json`

O objetivo é construir uma plataforma local-first para assistência técnica e laboratório autorizado, com MCP local para Antigravity, painel web, inventário de ferramentas Kali, adaptadores validados, histórico, automação e relatórios profissionais.

## Fase 0 — preservação e inventário

1. Inspecione o workspace e os projetos existentes antes de mover ou sobrescrever qualquer arquivo.
2. Faça backup/branch antes de refatorar; não apague código existente.
3. Execute `python3 scripts/inventory_tools.py` e preserve os arquivos gerados.
4. Confirme a versão do Kali, arquitetura e quais binários estão realmente instalados.
5. Nunca execute como root por padrão; não atualize pacotes nem altere serviços nesta fase.

## Entregáveis de engenharia

- MCP Python via SDK oficial `mcp[cli]`, transporte local stdio.
- Painel FastAPI + HTMX/Jinja + CSS local responsivo.
- SQLite com migrações e histórico de runs.
- Tool registry e executor com allowlist.
- Perfis de workflow listados em `docs/ARCHITECTURE.md`.
- Inventário, calculadora de cobertura e relatório de evidências.
- Integração opcional com n8n, Telegram, Uptime Kuma, Netdata e Dashy, sem duplicar serviços.
- Testes pytest, lint, type checks e GitHub Actions.
- Laudos HTML/PDF sem dados pessoais em exemplos.

## Integração MCP

Expor operações sem shell livre:
- `inventory_tools`
- `get_tool_coverage`
- `list_workflows`
- `validate_scope`
- `run_workflow`
- `get_run_status`
- `get_report`
- `run_self_tests`

`run_workflow` recebe apenas um workflow ID enumerado, um case ID e uma referência de ativo autorizada. Não recebe command string, shell flags ou caminhos arbitrários.

## Regra dos 40%

Use o manifesto em `config/tool-catalog.json`. Detecte as ferramentas instaladas e elegíveis. Implemente adaptadores reais para pelo menos `ceil(0.40 * eligible_installed)`. O adaptador precisa:
1. invocar o binário com argumentos permitidos;
2. servir um fluxo funcional;
3. ter timeout, limite de saída e política de autorização;
4. possuir smoke test não destrutivo e teste automatizado;
5. gerar registro verificável.

Nunca conte ferramenta não instalada, adaptador não executado, mock ou ferramenta apenas mencionada. Mostre numerador, denominador e percentual exato. Se a meta não puder ser alcançada com segurança, reporte bloqueio e justificativa; não infle o cálculo.

## Interface

Criar visual profissional:
- navy `#0b0f19`;
- vermelho de destaque `#c5162e`;
- superfícies claras `#f6f8fb` e cinza `#9ca3af`;
- sidebar, cartões, status, timeline, filtros e gráficos;
- estados OK, ATENÇÃO, FALHA, BLOQUEADO e NÃO TESTADO;
- responsivo e legível;
- dados reais separados de exemplos.

## Segurança obrigatória

- Sem arbitrary shell.
- Sem execução automática de exploit, brute force, phishing, post-exploitation, DoS, spoofing ou deauth.
- Alvos ativos só com escopo e autorização explícitos.
- Laboratórios vulneráveis isolados.
- Origem de disco nunca modificada; recuperação sobre cópia.
- Não coletar senhas ou dados pessoais desnecessários.
- Não enviar dados do cliente para serviços externos.
- Não publicar segredos, IPs, MACs ou artefatos reais.
- Alterações em firewall, SSH, rede, pacotes, discos ou serviços precisam de aprovação.

## Ciclos de trabalho

Trabalhe em ciclos curtos:
A. inventário e arquitetura detalhada;
B. núcleo + testes;
C. painel;
D. adaptadores por perfil;
E. integrações;
F. cobertura de 40%;
G. homologação e documentação.

Ao final de cada ciclo, reporte:
- arquivos alterados;
- ferramentas detectadas;
- adaptadores implementados/validados;
- cobertura exata;
- testes executados e resultados;
- limitações e pendências;
- próximo ciclo.

Não declare a plataforma pronta até todos os gates de aceitação passarem.
