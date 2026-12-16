# Como contribuir com o Personal Assist Win

Quer que o leitor seja mais fácil de usar ou que o assistente reconheça quando uma tarefa realmente terminou? Uma observação reproduzível ajuda tanto quanto uma alteração de código. Trabalhamos em português do Brasil e testamos no Windows x64.

## Escolha uma primeira tarefa

| Se você quer… | Faça um teste pequeno | Compartilhe |
| --- | --- | --- |
| Testar sem programar, com o leitor instalado ou uma cópia de teste | Use o [trecho de exemplo](README.md#experimente-a-leitura). Pause na segunda frase e peça para repeti-la. | Em que frase a fala voltou, se o destaque acompanhou a fala (quando aplicável) e se houve perda de foco. |
| Melhorar acessibilidade | Experimente o leitor de tela NVDA, a escala de 200% ou o alto contraste no [teste de acessibilidade V05](docs/superpowers/plans/leitura-inteligente/VALIDACAO.md). | Versão do Windows, configuração, ordem do foco, anúncio esperado e anúncio ouvido. |
| Melhorar a documentação | Siga a [preparação](README.md#preparar-um-ambiente-de-desenvolvimento) em uma pasta nova no disco de dados. | Primeiro passo ambíguo, como o interpretou e uma redação que teria ajudado. |
| Escrever testes | Escolha um caso ainda aberto no [inventário Windows](docs/CASOS-WINDOWS.md). Procure testes equivalentes e combine o escopo antes de começar. | Identificador, estímulo, resultado esperado, reprodução com dados fictícios e teste que detecta uma regressão. |

Antes de começar, confira [discussões em issues](https://github.com/theobarros22/PERSONAL-ASSIST-WIN/issues) e [PRs abertos](https://github.com/theobarros22/PERSONAL-ASSIST-WIN/pulls). Se alguém já estiver no caso, ofereça uma reprodução independente. Para sugerir uma melhoria, descreva a dificuldade e como saberemos que foi resolvida.

## Relate um problema

Copie os campos abaixo para uma issue. Use frases inventadas e janelas de teste. Nunca anexe gravações de voz, capturas de trabalho, chaves, arquivos de configuração, caminhos pessoais ou logs brutos. Se identificar exposição de dados ou outra questão de segurança, comunique o responsável pelo projeto em privado.

```text
Resumo em uma frase
Versão do Windows, arquitetura e revisão do projeto
Recurso e configuração usados
Passos numerados com dados fictícios
O que deveria acontecer
O que aconteceu e quantas vezes
Impacto e alternativa encontrada, se houver
```

## Envie uma mudança

1. Leia as [regras](AGENTS.md) e os [critérios de paridade](docs/PARIDADE.md). Preserve as licenças e os nomes técnicos necessários para compatibilidade. A L1 já existe.
2. [Prepare o ambiente](README.md#preparar-um-ambiente-de-desenvolvimento). Verifique o remoto e o estado local. Se houver trabalho em andamento, preserve os arquivos e use outra cópia no disco de dados.
3. Parta de `origin/main` atualizada. Escolha uma branch descritiva e mantenha uma mudança por PR.

```powershell
git remote -v
git status --short --branch
git fetch origin main
git switch -c docs/primeira-leitura origin/main
```

4. Para correções, reproduza o problema antes da mudança e acrescente um teste. Use dados sintéticos, provedores simulados e entrada real desligada. Não controle o mouse ou teclado nem instale sobre o ambiente de uso diário.
5. Rode os [testes Python e Rust](README.md#testar-sem-controlar-o-computador) e `git diff --check`. Revise os arquivos com `git diff --cached` após selecionar as mudanças. Não envie binários, caches ou saídas locais.
6. Envie apenas sua branch e abra um PR para `main`. Informe o que mudou, como repetir, o que passou, falhou ou foi ignorado e o que ainda precisa de hardware. Confira a CI. Aguarde revisão e autorização para integrar.

Um teste simulado comprova o comportamento no cenário criado. Para fechar um caso de uso real, registre também a evidência exigida no [plano Windows](docs/WINDOWS.md).
