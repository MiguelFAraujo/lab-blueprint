# Cobertura de ferramentas — meta mínima de 40%

## Definição que vale para o projeto

A cobertura é calculada sobre **ferramentas elegíveis instaladas e detectadas no Kali**, não sobre o número total de nomes exibidos no menu. O manifesto contém candidatos da plataforma; o inventário local confirma disponibilidade real.

`coverage = validated_adapters / eligible_installed_tools * 100`

`target = ceil(eligible_installed_tools * 0.40)`

Uma ferramenta só conta como validada quando:
- o binário foi localizado no host;
- existe adaptador que a invoca com parâmetros fixos e permitidos;
- está ligada a pelo menos um fluxo útil;
- executou um smoke test não destrutivo;
- a execução foi registrada com duração, exit code e evidência;
- existe teste automatizado para a normalização do resultado.

Uma ferramenta apenas instalada, listada, importada ou citada no README não conta.

## Escopo seguro

A plataforma prioriza diagnóstico de hardware, inventário, análise passiva de tráfego, hardening, checagens de configuração, forense, recuperação supervisionada e avaliação de aplicações próprias.

Não automatizar contra sistemas de clientes: quebra de senhas, credential stuffing, exploração, pós-exploração, persistência, evasão, DoS, spoofing, deauth, phishing ou coleta de credenciais. Ferramentas que possam produzir tráfego ativo precisam de escopo autorizado e limite de taxa; ferramentas de laboratório só podem atuar na rede isolada de testes.

## Perfis candidatos e grupos de ferramentas

A lista de binários está em `config/tool-catalog.json`. Ela inclui candidatos das categorias:
- descoberta e diagnóstico de rede;
- captura e análise offline de pacotes;
- baseline web/TLS;
- forense e recuperação;
- hardware e armazenamento;
- hardening e análise antimalware;
- inspeção wireless passiva;
- firmware e engenharia reversa estática;
- qualidade e segurança de código;
- evidências e relatórios.

## Gate de aceitação

- O denominador deve ser gerado pelo Kali real.
- A meta será `ceil(0.40 * eligible_installed)`.
- Se 100 ferramentas elegíveis estiverem instaladas, pelo menos 40 devem ter adaptadores validados.
- Se 135 estiverem instaladas, pelo menos 54 devem estar validadas.
- Se uma ferramenta não for instalada, ela não entra no denominador local.
- Itens incompatíveis com arquitetura, GUI-only ou sem operação segura devem aparecer em relatório separado, com justificativa; não podem ser ocultados para inflar o resultado.
- O relatório deve mostrar numerador, denominador, percentual, ferramentas ausentes, não integradas, bloqueadas e validadas.

## Evidências

Cada adaptador deve salvar:
- versão do binário;
- comando lógico (sem segredos);
- parâmetros efetivamente usados;
- timestamp e duração;
- exit code;
- resumo normalizado;
- hash do artefato, quando houver;
- resultado do smoke test.

Nunca registrar tokens, senhas, payloads sensíveis, PCAPs de clientes ou conteúdo pessoal em relatórios públicos.
