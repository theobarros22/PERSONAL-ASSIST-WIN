[English](CODEX-WINDOWS.md) · **Português (Brasil)**

# Login pelo Codex no Windows

## Decisão

Habilitar o provedor existente por escolha do usuário. O catálogo [já oferece ChatGPT plan](../clients/windows/src/providers.rs#L79). O motor [já usa JSON-RPC sobre stdio](../src/freefall/providers/chatgpt.py) com o Codex do usuário, restringe ferramentas e mantém credenciais no CLI. O bloqueio fica em [ownership_issue](../src/freefall/providers/chatgpt.py#L152). A proteção depende de getuid e rejeita o Windows antes até de verificar um caminho explícito. A descoberta também procura codex sem a extensão .exe e o ambiente filho precisa de revisão para Windows.

Em 16/12/2026, no PC de desenvolvimento, Codex CLI 0.160.1 indicou login por ChatGPT. Em diretório vazio, initialize → initialized → account/read com refreshToken=false retornou tipo chatgpt. O Windows indicou assinatura Authenticode válida de OpenAI OpCo, LLC neste executável. No motor, ownership_issue estava ativo e find_codex não encontrou candidato. Esse ensaio não abriu uma conversa, não usou o modelo nem testou voz. A conta segue os limites do plano. O login não concede acesso automático a outros serviços de API.

## Ordem do trabalho

1. Validar o executável no Windows. Aceitar inicialmente apenas codex.exe local, instalado pelo usuário, com caminho absoluto verificado. Considerar a instalação em %LOCALAPPDATA%/Programs/OpenAI/Codex/bin. Verificar assinatura Authenticode e editor autorizado segundo uma política explícita. Conferir proprietário e permissões efetivas do arquivo e pastas contra troca por outros usuários, inclusive exclusão pelo diretório pai. Verificar destino final e rejeitar links ou redirecionamentos sem garantia. Recusar em caso de dúvida. Não delegar a execução a scripts, shell ou pasta de trabalho. Limitar essa mudança ao Codex e revisar os demais consumidores de accounts.py.
2. Testar o ambiente mínimo do processo filho no Windows, inclusive localização do perfil, SystemRoot, temporários e PATH confiável. Manter chaves de API fora do processo. Detectar CLI ausente, versão incompatível, login ausente, tipo de conta diferente, plano sem cota e tempo esgotado. Oferecer codex login pelo fluxo oficial se o usuário solicitar. Não ler auth.json nem registrar a resposta completa. Não cobrar por outro provedor automaticamente.
3. Em Guia, aceitar primeiro texto de teste e depois uma janela sintética autorizada. Exigir consentimento e as restrições de ferramentas existentes. Impedir entrada real, uso de shell ou acesso arbitrário a arquivos. Descartar respostas após cancelamento, troca de alvo ou expiração. Fechar o processo ao encerrar.
4. Só depois medir transcrição local em português, leitura L1 e comandos locais. Evitar enviar captura para comandos determinísticos. Para pedidos visuais, mostrar o que sai da máquina. Comparar 30 pares por cenário, p50/p95, acerto e efeitos duplicados. Nenhuma ação no alvo errado é aceitável.

## Prompt do executor

> Parta de origin/main em feat/windows-codex-trust. Leia AGENTS.md, README.md e este guia. Entregue primeiro os passos 1 e 2 com testes de confiança, ambiente e contas em tests/test_chatgpt_provider.py. Cubra falsos executáveis, pasta substituível, PATH adulterado, conta desconectada, erro e cancelamento. Use um CLI simulado na suíte e uma consulta local somente de estado se houver login. Rode o bloco Windows do README. Mantenha a bandeja, o leitor, o controle real e as outras integrações intactos. Abra PR com resultados e pendências, sem merge. Deixe os passos 3 e 4 em PRs próprios.

## Referências

- [Codex authentication](https://developers.openai.com/codex/auth/) · [App Server](https://developers.openai.com/codex/app-server/)
- [WinVerifyTrust](https://learn.microsoft.com/en-us/windows/win32/api/wintrust/nf-wintrust-winverifytrust) · [Windows file security](https://learn.microsoft.com/en-us/windows/win32/fileio/file-security-and-access-rights)
- [OpenSky · account/read](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/codex.js#L137) · [thread/start](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/codex.js#L231) · [Windows UI Automation](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/controls/windows.js#L372) · [Whisper](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/docs/fast-voice.md#L29)
