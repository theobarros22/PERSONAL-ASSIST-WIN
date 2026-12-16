[English](AGENTS.md) · **Português (Brasil)**

# PERSONAL-ASSIST-WIN

Esta é a base de desenvolvimento do Personal Assist Win. Responda em português do Brasil e trabalhe exclusivamente para Windows. Comece pelo [contrato de paridade](docs/PARIDADE.pt-BR.md). Siga o [plano de trabalho](docs/WINDOWS.pt-BR.md) e o [guia de preparação](README.pt-BR.md).

1. Confirme que o único remoto de trabalho é `https://github.com/theobarros22/PERSONAL-ASSIST-WIN.git` ou o equivalente SSH. Confira a branch, o SHA, os PRs e as mudanças locais. Não importe outro histórico.
2. Crie uma branch por tarefa a partir de `origin/main`. Preserve os arquivos de outros agentes. Faça PR com escopo pequeno e testes. Não faça push direto na main nem merge sem autorização.
3. Preserve avisos MIT, licenças de terceiros, protocolo, nomes técnicos necessários à compatibilidade e os recursos existentes. Não faça substituições globais de nomes.
4. Use um disco de dados para código, ambientes, cache e builds. Não envie logs pessoais, segredos ou binários. Mantenha os testes de controle real desligados. Não controle mouse ou teclado nem instale sobre o ambiente do usuário sem autorização específica.
5. Rode os testes Python e Rust do README. Confira a CI e documente falhas, casos ignorados e o que não foi ensaiado em hardware.
6. Para a Leitura Inteligente, a L1 já existe. [Comece por esta missão](docs/superpowers/plans/leitura-inteligente/PROMPT-COMPLETO-CLAUDE-CODE-L1.pt-BR.md). Não recrie o leitor.

Se o acesso ao repositório privado falhar, informe o bloqueio. Não troque de repositório para contorná-lo.
