[English](CODEX-WINDOWS.md) · **Português (Brasil)**

# Login pelo Codex no Windows

## Como usar

Com o ambiente do [README](../README.pt-BR.md) ativo, confira a conta sem abrir o navegador.

```powershell
skydiver-for-windows codex-login --status
```

Se o resultado for `Signed out`, execute `skydiver-for-windows codex-login` e conclua o login no navegador em até três minutos. Verifique o status de novo. O código 0 indica que o CLI informou login via ChatGPT. O código 1 indica que o aplicativo não confirmou esse estado. Se o CLI usa uma chave de API, troque de conta diretamente no Codex. O aplicativo não substitui a credencial.

Selecione **ChatGPT plan** na bandeja. A opção já existia. O comando acima usa a sessão do perfil padrão do Windows, sem exigir uma chave de API. O provedor confere o tipo de conta pelo protocolo antes de iniciar uma conversa. O plano tem limites e outros serviços, inclusive os de voz, podem ter requisitos próprios.

### Como o aplicativo escolhe o Codex

O [módulo Windows](../src/freefall/providers/windows_codex.py) procura primeiro a instalação em `%LOCALAPPDATA%\Programs\OpenAI\Codex\bin` e depois o pacote registrado para o usuário. O caminho absoluto definido em `FREEFALL_CODEX_BIN` substitui a busca. Se ele for recusado, a busca termina. O aplicativo não procura no PATH, não executa scripts e não copia credenciais. Não afrouxe as permissões para resolver uma recusa.

A política exige um arquivo local, assinatura Authenticode válida da OpenAI e permissões restritas. Para o pacote, a raiz registrada pelo Windows é o limite da verificação de diretórios. Perfis personalizados via `CODEX_HOME` ficam de fora. A assinatura usa o cache de revogação do Windows. Versões, editores ou permissões diferentes podem levar à recusa.

### Validação no Windows

Em 16/12/2026, a instalação por usuário tinha permissão de escrita adicional e foi recusada. A cópia registrada `0.178.0-alpha.5` passou. O comando retornou 0 na sessão existente e 1 com um diretório de estado vazio injetado somente no teste. O provedor `chatgpt:default` concluiu `initialize`, `account/read` e `mcpServerStatus/list` e encerrou o processo. O login interativo foi simulado. Não houve chamada ao modelo, envio de tela, acionamento de teclado ou mouse nem instalação da nova versão.

## Diagnóstico anterior à implementação

Habilitar o provedor existente por escolha do usuário. O catálogo [já oferece ChatGPT plan](../clients/windows/src/providers.rs#L79). O motor [já usa JSON-RPC sobre stdio](../src/freefall/providers/chatgpt.py) com o Codex do usuário, restringe ferramentas e mantém credenciais no CLI. O bloqueio fica em ownership_issue. A proteção depende de getuid e rejeita o Windows antes até de verificar um caminho explícito. A descoberta também procura codex sem a extensão .exe e o ambiente filho precisa de revisão para Windows.

Em 16/12/2026, no PC de desenvolvimento, Codex CLI 0.160.1 indicou login por ChatGPT. Em diretório vazio, initialize → initialized → account/read com refreshToken=false retornou tipo chatgpt. O Windows indicou assinatura Authenticode válida de OpenAI OpCo, LLC neste executável. No motor, ownership_issue estava ativo e find_codex não encontrou candidato. Esse ensaio não abriu uma conversa, não usou o modelo nem testou voz. A conta segue os limites do plano. O login não concede acesso automático a outros serviços de API.

## Ordem do trabalho

1. Validar o executável no Windows. Aceitar inicialmente apenas codex.exe local, instalado pelo usuário, com caminho absoluto verificado. Considerar a instalação em %LOCALAPPDATA%/Programs/OpenAI/Codex/bin. Verificar assinatura Authenticode e editor autorizado segundo uma política explícita. Conferir proprietário e permissões efetivas do arquivo e pastas contra troca por outros usuários, inclusive exclusão pelo diretório pai. Verificar destino final e rejeitar links ou redirecionamentos sem garantia. Recusar em caso de dúvida. Não delegar a execução a scripts, shell ou pasta de trabalho. Limitar essa mudança ao Codex e revisar os demais consumidores de accounts.py.
2. Testar o ambiente mínimo do processo filho no Windows, inclusive localização do perfil, SystemRoot, temporários e PATH confiável. Manter chaves de API fora do processo. Detectar CLI ausente, versão incompatível, login ausente, tipo de conta diferente, plano sem cota e tempo esgotado. Oferecer codex login pelo fluxo oficial se o usuário solicitar. Não ler auth.json nem registrar a resposta completa. Não cobrar por outro provedor automaticamente.
3. Em Guia, aceitar primeiro texto de teste e depois uma janela sintética autorizada. Exigir consentimento e as restrições de ferramentas existentes. Impedir entrada real, uso de shell ou acesso arbitrário a arquivos. Descartar respostas após cancelamento, troca de alvo ou expiração. Fechar o processo ao encerrar.
4. Só depois medir transcrição local em português, leitura L1 e comandos locais. Evitar enviar captura para comandos determinísticos. Para pedidos visuais, mostrar o que sai da máquina. Comparar 30 pares por cenário, p50/p95, acerto e efeitos duplicados. Nenhuma ação no alvo errado é aceitável.

## Missão original das etapas 1 e 2 (implementadas)

> Parta de origin/main em feat/windows-codex-trust. Leia AGENTS.md, README.md e este guia. Entregue primeiro os passos 1 e 2 com testes de confiança, ambiente e contas em tests/test_chatgpt_provider.py. Cubra falsos executáveis, pasta substituível, PATH adulterado, conta desconectada, erro e cancelamento. Use um CLI simulado na suíte e uma consulta local somente de estado se houver login. Rode o bloco Windows do README. Mantenha a bandeja, o leitor, o controle real e as outras integrações intactos. Abra PR com resultados e pendências, sem merge. Deixe os passos 3 e 4 em PRs próprios.

## Referências

- [Codex authentication](https://developers.openai.com/codex/auth/) · [App Server](https://developers.openai.com/codex/app-server/)
- [WinVerifyTrust](https://learn.microsoft.com/en-us/windows/win32/api/wintrust/nf-wintrust-winverifytrust) · [Windows file security](https://learn.microsoft.com/en-us/windows/win32/fileio/file-security-and-access-rights)
- [OpenSky · account/read](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/codex.js#L137) · [thread/start](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/codex.js#L231) · [Windows UI Automation](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/controls/windows.js#L372) · [Whisper](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/docs/fast-voice.md#L29)
