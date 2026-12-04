# Segurança, escopo e privacidade

## Princípios

1. Autorização antes de ação.
2. Menor privilégio.
3. Escopo explícito e verificável.
4. Coleta mínima.
5. Origem dos dados preservada.
6. Logs e evidências rastreáveis.
7. Nenhum envio externo por padrão.

## Escopos

Usar um arquivo local não versionado, por exemplo `config/authorized-scopes.yaml`, com ativos, CIDRs, domínios, janela de execução, finalidade, responsável e validade. O repositório contém apenas `authorized-scopes.example.yaml`, com endereços fictícios.

Antes de qualquer scan ativo:
- confirmar que o alvo pertence ao escopo local;
- confirmar a janela de autorização;
- aplicar rate limit;
- registrar o motivo e o identificador do caso;
- permitir cancelamento imediato.

## Modos

- `read_only`: coleta local sem modificação intencional.
- `passive`: análise de dados já capturados ou observação sem interação ativa.
- `authorized_active`: requer alvo presente no escopo e autorização explícita.
- `lab_only`: somente rede/container intencionalmente vulnerável isolado.
- `manual_approval`: gravação, recuperação, stress test, atualização ou mudança operacional; exige confirmação por pessoa.
- `blocked`: não disponível no produto.

## Mídias e recuperação

- Nunca escrever na mídia original.
- Identificar e confirmar origem/destino antes de imaging ou recuperação.
- Priorizar imagem forense e trabalhar sobre cópia.
- Verificar espaço, destino e hashes.
- Não executar badblocks, format, fsck corretivo ou escrita de teste automaticamente.

## Cliente e LGPD

- Coletar apenas o necessário para o serviço solicitado.
- Registrar finalidade, autorização, responsável e prazo de retenção.
- Não copiar arquivos pessoais por padrão.
- Não enviar dados de clientes para IA, nuvem, telemetria ou GitHub.
- Remover identificadores de exemplos e screenshots.
- Documentar descarte seguro ao final do prazo aplicável.

## Rede e laboratório

- Serviços administrativos apenas em localhost ou rede Tailscale.
- Não publicar portas de ferramentas de diagnóstico na internet.
- Separar laboratório vulnerável da rede de clientes.
- Não reutilizar credenciais entre nós.
- Preferir chaves SSH e tokens individuais, guardados fora do Git.

## Política de comandos

- `shell=False`, argumentos em array e allowlist.
- Sem `os.system`, `shell=True`, pipes ou interpolação de shell.
- Timeout, limite de saída e limites de recursos.
- Executar como usuário comum; privilégios elevados apenas em operação específica e aprovada.
- Não aceitar flags livres vindas do agente.
