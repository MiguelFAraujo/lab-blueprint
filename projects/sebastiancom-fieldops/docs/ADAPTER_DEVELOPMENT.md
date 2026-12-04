# Guia de desenvolvimento de adaptadores

## Objetivo

Integrar ferramentas do Kali em operações práticas e verificáveis sem transformar FieldOps em um shell remoto genérico.

## Contrato mínimo de um adaptador

Cada adaptador precisa ter:
- ID estável igual ao ID no catálogo;
- binário confirmado por `shutil.which`;
- categoria e descrição;
- workflow que o utiliza;
- modo de execução (read_only, passive, authorized_active, lab_only ou manual_approval);
- construtor de argumentos fixos e validados;
- timeout e limite de saída;
- normalizador de stdout/stderr/exit code;
- smoke test seguro;
- teste unitário;
- referência da execução real que comprovou o adaptador.

## Estados

| Estado | Conta na cobertura? |
|---|---:|
| not_implemented | Não |
| implemented | Não |
| smoke_test_failed | Não |
| blocked | Não |
| validated | Sim, desde que todos os campos de evidência existam |

## Fluxo de validação

1. Confirmar que o binário está instalado e pertence ao catálogo.
2. Definir parâmetros fixos, sem aceitar linha de comando livre.
3. Garantir que a execução é somente leitura ou está dentro de escopo autorizado.
4. Executar smoke test com timeout.
5. Verificar que o resultado é interpretável e seguro.
6. Testar normalização com fixture.
7. Registrar versão, data, workflow, exit code, duração e evidência.
8. Só então marcar o adaptador como validado.

## Exemplos de grupos prioritários

### Hardware e sistema
`lscpu`, `free`, `lsblk`, `df`, `findmnt`, `lspci`, `lsusb`, `lshw`, `inxi`, `sensors`, `smartctl`, `nvme`, `ethtool`.

### Rede e conectividade
`ip`, `ss`, `dig`, `host`, `whois`, `traceroute`, `tracepath`, `mtr`, `fping`. Ferramentas que enviam probes precisam de alvo limitado e escopo explícito.

### PCAP e evidências
`capinfos`, `tshark`, `tcpdump`, `file`, `sha256sum`, `exiftool`, `strings`. A análise de captura deve usar arquivo autorizado fornecido pelo caso; nunca capturar conteúdo de cliente por padrão.

### DevSecOps
`ruff`, `pytest`, `shellcheck`, `bandit`, `semgrep`, `gitleaks`, `trivy`, `syft`, `grype`, `hadolint`, `pip-audit`. Sempre executar contra diretório explicitamente selecionado do próprio projeto.

## O que não automatizar

Não disponibilizar por automação geral: brute force, credential stuffing, phishing, exploração de alvos externos, persistência, evasão, pós-exploração, DoS, spoofing, deauthentication ou exfiltração. Se uma ferramenta tiver múltiplas capacidades, integrar apenas o subconjunto seguro e documentado.
