# IDT FieldOps — Inteligência do Topo

Plataforma local-first de diagnóstico, automação, segurança defensiva e operações técnicas da **Inteligência do Topo (IDT)**, integrando a unidade de assistência técnica **SebastianCom**.

## Abrir a interface

[Abrir demonstração no navegador](https://miguelfaraujo.github.io/lab-blueprint/fieldops/) · [Instalação operacional](docs/BUILD_AND_RUN.md)

A demonstração permite navegar pelas telas com dados fictícios. Para guardar uma cópia no Kali ou em outro desktop Linux e abri-la mesmo offline:

```bash
curl -fL https://miguelfaraujo.github.io/lab-blueprint/fieldops/index.html -o idt-fieldops.html && xdg-open idt-fieldops.html
```

Para atualizar a demonstração a partir desta pasta, execute `python3 scripts/build_preview.py > preview/index.html`.

## Padronização de Áreas (IDT Technical Operations)
- **IDT Command Center**: visão geral, KPIs separados (`Instaladas`, `CALLABLE+`, `Funcionais Validadas`, `Gate 40%`), OS abertas e nós verificados.
- **IDT Network & Diag**: execução dos 9 workflows somente leitura vinculados a uma OS.
- **IDT Service Desk** & **Equipamentos**: abertura, acompanhamento e encerramento de OS (com minimização de dados) e integração com **IDT-OS**.
- **IDT Automation Center**: agendamentos persistentes (`interval`/`daily`/`weekly`), janela de operação, pausa/retomada e fila sem duplicatas.
- **IDT Tools & Integrations**: cobertura real por estado (`VALIDATED`, `CALLABLE`, `DETECTED`, `BLOCKED`, `NOT_TESTED`).
- **Infraestrutura & Conectores Ecossistema**: saúde de Kali, Tailscale, SBCs, IDT-OS, IDT Atendimento e n8n.
- **IDT Reports & Audit**: laudos técnicos HTML e trilha de auditoria imutável.

## Operação via CLI (`scripts/fieldops_cli.py`)
```bash
cd projects/sebastiancom-fieldops
.venv/bin/python scripts/fieldops_cli.py status
.venv/bin/python scripts/fieldops_cli.py workflows
.venv/bin/python scripts/fieldops_cli.py run hardware_quick
.venv/bin/python scripts/fieldops_cli.py infra
```

## Painel Web & Controle de Acesso
```bash
# Modo local-first (loopback)
.venv/bin/python scripts/fieldops_dashboard.py

# Modo autenticado (exige token ao acessar via Tailscale/rede privada)
FIELDOPS_ACCESS_TOKEN="seu-token-forte" .venv/bin/python scripts/fieldops_dashboard.py --host 0.0.0.0 --port 8787
```

## Suíte completa de testes
```bash
.venv/bin/python scripts/run_full_suite.py
```
