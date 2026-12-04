# Auditoria de Segurança e Credenciais — Missão 006

**Política estrita**: nenhum valor de token, senha, chave privada ou conteúdo de `.env` é registrado neste documento. Apenas localizações, tipos e ações recomendadas.

## 1. Achados Críticos Prioritários

### A. Repositório público `MiguelFAraujo/idt-atendimento`
- **Situação verificada**: visibilidade `PUBLIC` no GitHub.
- **Risco**: exposição de detalhes operacionais, rotas internas, estrutura multi-tenant e possíveis identificadores em histórico/arquivos de backup (`app.py.bak*` locais não rastreados, mas recomenda-se revisão completa do histórico remoto).
- **Ação recomendada (requer autorização humana)**:
  1. Alterar visibilidade do repositório `idt-atendimento` para `PRIVATE` temporariamente até revisão completa.
  2. Executar varredura com `gitleaks` no histórico completo e sanitizar eventuais identificadores internos.

### B. Credenciais em código no repositório `MiguelFAraujo/inteligencia-do-topo` (`PRIVATE`)
- **Situação verificada**: encontradas atribuições com formato de credenciais (`API_KEY`, `TOKEN`, `SECRET`, `PASSWORD`) nos seguintes caminhos no Lab:
  - `tenants/_template/.env.tenant` (não rastreado no Git, mas requer validação de template sem valores reais)
  - `tenants/clients/cli-001-idt-miguel/.env.tenant`
  - `tenants/clients/cli-002-imobiliaria-marica/.env.tenant`
  - `tenants/clients/cli-002-sebastiancom/automacoes/publicar_status.sh`
  - `tenants/clients/cli-002-sebastiancom/automacoes/enviar_artes_ia_telegram.py`
  - `tenants/clients/cli-002-sebastiancom/automacoes/enviar_amostras_telegram.py`
  - `tenants/clients/cli-002-sebastiancom/automacoes/publish_stories_tenant2.py`
  - `tenants/clients/cli-002-sebastiancom/automacoes/send_auth_telegram.py`
  - `tenants/manager.py` (linhas 116, 119, 124)
- **Ação recomendada (requer autorização humana)**:
  1. Tratar eventuais tokens presentes nesses arquivos de provisionamento como comprometidos até verificação.
  2. Rotacionar as chaves envolvidas no painel de cada provedor / Telegram / API.
  3. Substituir por leitura estrita de variáveis de ambiente (`os.environ[...]`) e reescrever histórico Git apenas com aprovação explícita do operador.

## 2. Regras aplicadas no SebastianCom FieldOps
- Todas as integrações (`IDT-OS`, `IDT Atendimento`, `n8n`, `Uptime Kuma`, `Netdata`, `Dashy`, `Telegram`) leem credenciais e URLs exclusivamente de variáveis de ambiente em tempo de execução (`FIELDOPS_*`).
- Nenhuma credencial ou dado real do Lab é gravado em `config/`, `tests/` ou commits.
- Envio de mensagens WhatsApp via FieldOps permanece **desabilitado por padrão**.
- Escrita em Ordens de Serviço do IDT-OS exige `dry_run=False` explícito + autorização.
