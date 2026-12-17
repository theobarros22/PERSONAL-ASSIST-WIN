<p align="center">
  <img src="docs/identidade/skydiver-capa-pt-br.jpg" alt="Skydiver for Windows (x64). Sua voz, sua tela, no seu ritmo." width="100%">
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>Português (Brasil)</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-x64-0EA5E9?style=for-the-badge&logo=windows&logoColor=white" alt="Windows x64">
  <img src="https://img.shields.io/badge/Cliente-Rust%201.98-F97316?style=for-the-badge&logo=rust&logoColor=white" alt="Rust">
  <img src="https://img.shields.io/badge/Motor-Python%203.13-38BDF8?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <a href="LICENSE"><img src="https://img.shields.io/badge/Licen%C3%A7a-MIT-4EF2D2?style=for-the-badge" alt="Licença MIT"></a>
  <a href="CONTRIBUTING.pt-BR.md"><img src="https://img.shields.io/badge/Contribui%C3%A7%C3%B5es-Bem--vindas-FBBF24?style=for-the-badge" alt="Contribuições bem-vindas"></a>
</p>

# <img src="docs/identidade/skydiver-for-windows.svg" alt="" width="34" align="absmiddle"> Skydiver for Windows

**Ouça um texto offline enquanto estuda, faça uma pergunta por voz ou receba orientação visual em qualquer janela do Windows — sempre com permissão explícita e parada imediata em `Esc × 2`.** Use o Leitor Inteligente de forma independente ou abra o assistente completo pela bandeja do sistema.

[4 Modos](#o-que-você-pode-fazer) · [Experimentar a leitura](#experimente-a-leitura) · [Como funciona](#como-o-assistente-funciona) · [Testar sem controlar o computador](#testar-sem-controlar-o-computador) · [Ver o plano](docs/WINDOWS.pt-BR.md) · [Contribuir](CONTRIBUTING.pt-BR.md)

> **Windows x64 · Em desenvolvimento ativo.** Mantenha sua instalação de uso diário separada.

## O que você pode fazer

<p align="center">
  <img src="docs/identidade/skydiver-demo-modes-pt-br.jpg" alt="Quatro modos do skydiver-for-windows: Leitor Inteligente (Offline), Assistente de Voz na Bandeja, Modo Guide (Overlay na Tela) e Modo Drive com Permissão." width="100%">
</p>

Para testar voz, tela e controle, comece pelo [guia de configuração da bandeja e do provedor](clients/windows/README.pt-BR.md). O modo de orientação (`guide`) serve para pedir instruções. O modo Drive permite agir com sua autorização. Se manter um atalho pressionado for difícil, o cliente de linha de comando aceita pedidos escritos com `--text`. Para ouvir um texto, basta o leitor.

| Recurso | Experimente | O que vale saber |
| --- | --- | --- |
| <img src="docs/identidade/leitura.svg" alt="" width="32"> **Leitura** | Cole um texto, escolha uma voz e acompanhe a frase destacada. | O leitor usa vozes instaladas no Windows. Funciona **100% offline**, sem conta ou chave de API. |
| <img src="docs/identidade/voz.svg" alt="" width="32"> **Voz** | Com a bandeja configurada, segure **Ctrl + Espaço**, fale e solte para enviar. | Áudio enviado em memória (sem WAV temporário em disco). Requer microfone e transcrição configurados. |
| <img src="docs/identidade/tela.svg" alt="" width="32"> **Tela (Guide)** | No modo de orientação, pergunte onde fica um comando em uma janela de teste. | Destaca elementos visuais sem assumir seu mouse. Confira o que será compartilhado e use conteúdo fictício. |
| <img src="docs/identidade/controle.svg" alt="" width="32"> **Controle (Drive)** | Ao receber um cartão de permissão, confira o resumo e decida se quer prosseguir. | O modo Drive pede autorização explícita antes de agir. Pressione **Esc duas vezes** para parar na hora. |

## Experimente a leitura

O leitor ainda não tem um download publicado no GitHub. Se você participa dos testes e não programa, peça à equipe uma cópia de teste e a identificação da versão. Com a cópia em mãos, abra `freefall-reader.exe`.

Se está começando pelo código, [prepare o ambiente](#preparar-um-ambiente-de-desenvolvimento) e [compile os executáveis](#compilar-o-leitor-e-o-assistente). A primeira versão do leitor (L1) é um executável separado do instalador do assistente (MSI).

1. Cole o trecho abaixo e escolha uma voz em português do Brasil. Se não houver uma, procure **Adicionar vozes** em **Configurações → Hora e idioma → Fala** no Windows.
2. Pressione **Ouvir**. Escute a sequência das frases. Se usar o destaque visual, confira se ele acompanha a fala.
3. Experimente **Pausar**, **Continuar** e **Repetir frase**. Use **Parar** para encerrar.

> Hoje vou estudar em blocos curtos. Primeiro, escuto uma ideia. Depois, faço uma pausa e explico o que entendi com minhas palavras.

A primeira versão lê **texto colado**. A extração automática de páginas e documentos está no [plano da Leitura Inteligente](docs/superpowers/plans/2026-12-16-leitura-inteligente.pt-BR.md). Ainda precisamos validar a experiência com NVDA, escala de 200%, alto contraste, voz em inglês e sessões de 30 minutos.

## Como o assistente funciona

<p align="center">
  <img src="docs/identidade/skydiver-infographic-architecture-pt-br.jpg" alt="Como o skydiver-for-windows funciona: 01 Voz ou Texto, 02 Cliente Windows Rust, 03 Motor Python e Travas, 04 Permissão e Esc x 2." width="100%">
</p>

O [cliente Windows em Rust](clients/windows/README.pt-BR.md) cuida da bandeja, do microfone, da árvore nativa UI Automation, da captura em Modo Privado e dos cartões de permissão. Ele conversa pelo [canal de sessão local](protocol/README.pt-BR.md) com o motor Python no mesmo PC, que interpreta o pedido, passa pelas travas de segurança contra prompt injection e devolve orientações ou ações controladas ao cliente.

**Privacidade.** A conexão local entre cliente e motor não garante que todo o processamento aconteça no PC. Conforme o modo e o provedor, áudio, texto ou imagens podem sair da máquina. Antes de usar o assistente, confira o provedor e as janelas que podem ser vistas. Para ouvir um texto sem esse fluxo, abra apenas o leitor. Os registros locais de sessão vêm desligados e, quando ligados, omitem o texto; veja [registros locais](docs/REGISTROS-LOCAIS.pt-BR.md).

<details>
<summary><strong>Explorar guias visuais detalhados: Modo Privado · Defesa contra Prompt Injection · Leitor Offline · Trilhas para Colaboradores</strong></summary>

> **Os títulos dos slides são resumos, não garantias.** O Modo Privado captura só as janelas do aplicativo que você escolheu, e essa imagem ainda vai para o provedor de modelo configurado. A trava de segurança pergunta antes de ações de risco e confere de novo, depois da sua aprovação, se o foco continua no mesmo elemento. Ela não consegue fazer essa conferência quando não há aplicativo-alvo, quando o foco está em um campo de senha ou quando o Windows não informa o foco. Leia cada cartão antes de aprovar.

<p align="center">
  <img src="docs/identidade/x-thread/slide-01-private-mode-pt-br.jpg" alt="Modo Privado: captura só as janelas do aplicativo que você escolheu" width="100%">
</p>
<p align="center">
  <img src="docs/identidade/x-thread/slide-02-prompt-injection-pt-br.jpg" alt="Ações de risco esperam a sua aprovação: trava contra prompt injection e permissão humana" width="100%">
</p>
<p align="center">
  <img src="docs/identidade/x-thread/slide-03-offline-reader-pt-br.jpg" alt="Estude e Ouça Sem Depender da Nuvem — Leitor Inteligente Offline" width="100%">
</p>
<p align="center">
  <img src="docs/identidade/x-thread/slide-04-contributors-pt-br.jpg" alt="Rust + Python · CI Real no Windows — Feito para Colaboradores" width="100%">
</p>

</details>

## Ajude a construir

Uma boa primeira contribuição pode ser testar se o leitor permite retomar uma aula sem perder a frase, explicar onde a instalação travou ou escrever um teste que reproduza uma falha. O [guia de contribuição](CONTRIBUTING.pt-BR.md) traz exemplos e um modelo de relato.

| Para conhecer | Abra |
| --- | --- |
| O que já existe e como comprovar | [Contrato de paridade](docs/PARIDADE.pt-BR.md) · [Inventário de 478 casos](docs/CASOS-WINDOWS.md) |
| Verificação de tela após a V1 | [Visão, voz e rotinas](docs/VISAO-E-ROTINAS.pt-BR.md) · [Próxima tarefa de captura](docs/VISAO-E-ROTINAS.pt-BR.md#prompt-para-o-agente-executor) |
| Como testar a leitura | [Roteiro de acessibilidade](docs/superpowers/plans/leitura-inteligente/VALIDACAO.pt-BR.md) · [Missão de validação L1](docs/superpowers/plans/leitura-inteligente/PROMPT-COMPLETO-CLAUDE-CODE-L1.pt-BR.md) |
| Como trabalhar na base | [Regras do projeto](AGENTS.pt-BR.md) · [Medições do fluxo simulado](BENCHMARKS.pt-BR.md) · [CI em Windows](.github/workflows/ci.yml) |
| Como usar os símbolos do projeto | [Identidade visual e ícones](docs/identidade/README.pt-BR.md) |

## Preparar um ambiente de desenvolvimento

Use PowerShell, Git, Python 3.13 x64, Rust 1.98.1 MSVC com as ferramentas de compilação C++ e Windows SDK. Execute no disco de projetos, em uma pasta nova.

Se já tem um clone, mantenha a pasta e execute `git remote set-url origin https://github.com/theobarros22/skydiver-for-windows.git` para atualizar o remoto. A instalação do pacote Python oferece o comando `skydiver-for-windows` e mantém o comando anterior `personal-assist-win`. O MSI preserva a pasta de instalação por compatibilidade.

```powershell
git clone https://github.com/theobarros22/skydiver-for-windows.git
Set-Location skydiver-for-windows
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe scripts/windows_lock.py check-lock --target windows
```

## Testar sem controlar o computador

```powershell
$env:FREEFALL_WINDOWS_E2E = "0"
$env:FREEFALL_PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
$env:PYTHONUTF8 = "1"
& $env:FREEFALL_PYTHON -m pytest -q -p no:cacheprovider
cargo test --locked --manifest-path clients/Cargo.toml --workspace
```

O teste de desktop permanece desativado. Alguns testes usam um modelo falso, outros simulam interfaces. Confira os casos ignorados antes de informar cobertura.

### Diagnóstico sem microfone, captura ou rede

Com o ambiente pronto, veja como o motor reage a uma tela simulada. O comando não envia entradas ao Windows.

```powershell
$env:PYTHONPATH = "$PWD\src"
$env:FREEFALL_WINDOWS_E2E = "0"
& .\.venv\Scripts\python.exe scripts\probe_windows.py
```

O resultado é um JSON. Compare o campo `check` com o [caso V1](docs/VISAO-E-ROTINAS.pt-BR.md). O código de saída zero indica que o diagnóstico terminou, inclusive quando ele reproduz uma falha.

## Compilar o leitor e o assistente

```powershell
cargo build --release --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader --bin freefall-windows
.\clients\target\release\freefall-reader.exe --vozes
```

Com o diretório de saída padrão, abra `clients\target\release\freefall-reader.exe`, cole um texto de teste, escolha uma voz instalada e inicie a leitura. Para usar a bandeja, consulte o [guia do cliente](clients/windows/README.pt-BR.md). Use um ambiente de teste separado. O assistente pode enviar conteúdo a provedores conforme o modo escolhido.

O MSI instala o cliente e o motor. O leitor L1 é um executável separado. Os nomes internos de alguns binários, módulos, chaves e variáveis permanecem por compatibilidade. A marca do produto, a distribuição e o desenvolvimento são deste repositório.

## Licença e créditos

O Skydiver for Windows é criado por [Theo Barros](https://github.com/theobarros22) e foi construído a partir do [Freefall](https://github.com/walidboulanouar/freefall), de Walid Boulanouar e colaboradores. É um projeto separado, não uma versão oficial do Freefall.

Você pode usar, modificar e redistribuir o código, inclusive comercialmente. Mantenha as linhas de copyright e o texto MIT do arquivo [LICENSE](LICENSE) em toda cópia ou parte substancial. Se publicar algo baseado neste projeto, pedimos também (como cortesia, não como condição da licença) um link para este repositório e para o Freefall.

[Licença MIT](LICENSE) · [Avisos de terceiros](clients/windows/THIRD_PARTY.pt-BR.md)
