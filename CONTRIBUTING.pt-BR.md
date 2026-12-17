[English](CONTRIBUTING.md) · **Português (Brasil)**

# Como contribuir com o Skydiver for Windows

Quer que o leitor seja mais fácil de usar ou que o assistente reconheça quando uma tarefa realmente terminou? Uma observação reproduzível ajuda tanto quanto uma alteração de código. Aceitamos contribuições em inglês e português do Brasil. Testamos no Windows x64.

## Escolha uma primeira tarefa

| Se você quer… | Faça um teste pequeno | Compartilhe |
| --- | --- | --- |
| Testar sem programar, com o leitor instalado ou uma cópia de teste | Use o [trecho de exemplo](README.pt-BR.md#experimente-a-leitura). Pause na segunda frase e peça para repeti-la. | Em que frase a fala voltou, se o destaque acompanhou a fala (quando aplicável) e se houve perda de foco. |
| Melhorar acessibilidade | Experimente o leitor de tela NVDA, a escala de 200% ou o alto contraste no [teste de acessibilidade V05](docs/superpowers/plans/leitura-inteligente/VALIDACAO.pt-BR.md). | Versão do Windows, configuração, ordem do foco, anúncio esperado e anúncio ouvido. |
| Melhorar a documentação | Siga a [preparação](README.pt-BR.md#preparar-um-ambiente-de-desenvolvimento) em uma pasta nova no disco de dados. | Primeiro passo ambíguo, como o interpretou e uma redação que teria ajudado. |
| Escrever testes | Escolha um caso ainda aberto no [inventário Windows](docs/CASOS-WINDOWS.md). Procure testes equivalentes e combine o escopo antes de começar. | Identificador, estímulo, resultado esperado, reprodução com dados fictícios e teste que detecta uma regressão. |

Antes de começar, confira [discussões em issues](https://github.com/theobarros22/skydiver-for-windows/issues) e [PRs abertos](https://github.com/theobarros22/skydiver-for-windows/pulls). Se alguém já estiver no caso, ofereça uma reprodução independente. Para sugerir uma melhoria, descreva a dificuldade e como saberemos que foi resolvida.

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

1. Leia as [regras](AGENTS.pt-BR.md) e os [critérios de paridade](docs/PARIDADE.pt-BR.md). Preserve as licenças e os nomes técnicos necessários para compatibilidade. A L1 já existe.
2. [Prepare o ambiente](README.pt-BR.md#preparar-um-ambiente-de-desenvolvimento). Verifique o remoto e o estado local. Se houver trabalho em andamento, preserve os arquivos e use outra cópia no disco de dados.
3. Parta de `origin/main` atualizada. Escolha uma branch descritiva e mantenha uma mudança por PR.

```powershell
git remote -v
git status --short --branch
git fetch origin main
git switch -c docs/primeira-leitura origin/main
```

4. Para correções, reproduza o problema antes da mudança e acrescente um teste. Use dados sintéticos, provedores simulados e entrada real desligada. Não controle o mouse ou teclado nem instale sobre o ambiente de uso diário.
5. Rode os [testes Python e Rust](README.pt-BR.md#testar-sem-controlar-o-computador) e `git diff --check`. Revise os arquivos com `git diff --cached` após selecionar as mudanças. Não envie binários, caches ou saídas locais.
6. Envie apenas sua branch e abra um PR para `main`. Informe o que mudou, como repetir, o que passou, falhou ou foi ignorado e o que ainda precisa de hardware. Confira a CI. Aguarde revisão e autorização para integrar.

Um teste simulado comprova o comportamento no cenário criado. Para fechar um caso de uso real, registre também a evidência exigida no [plano Windows](docs/WINDOWS.pt-BR.md).

## Mantenha os dois idiomas úteis

Atualize a página em inglês e a versão em português do Brasil juntas. Preserve links, comandos, nomes reais dos controles e identificadores de teste. Use o seletor de idioma no topo para conferir as duas versões.

## Sugestão de teste para um futuro fluxo de documentos

Monte uma planilha de despesas fictícias com uma data ausente, uma data impossível, um valor em branco e uma possível duplicata. Registre o resultado esperado antes do teste. Preserve o original e trabalhe em uma cópia. Sinalize as dúvidas, deixe valores sem data fora dos meses e mantenha possíveis duplicatas para revisão. Reabra a cópia salva e confira por um método independente a contagem de linhas, as fórmulas, os totais e o gráfico, se solicitado. Mude um valor de teste para verificar o recálculo das fórmulas. Registre os palpites silenciosos e as falsas declarações de conclusão separadamente da velocidade.

Este é um teste proposto. Ele dispensa controle da área de trabalho e acesso a arquivos pessoais.
