# Executor assignment — Airglide Phase 1 / Missão do executor

Responda em português do Brasil. Implemente somente a primeira etapa do plano; não refaça a conversa por voz.

## Links

- Repository: https://github.com/theobarros22/skydiver-for-windows
- Full plan: [AIRGLIDE-ADOPTION-PLAN.md](AIRGLIDE-ADOPTION-PLAN.md)
- Português: [AIRGLIDE-ADOPTION-PLAN.pt-BR.md](AIRGLIDE-ADOPTION-PLAN.pt-BR.md)
- Confirmed baseline: https://github.com/theobarros22/skydiver-for-windows/pull/39
- Reference source, pinned: https://github.com/castor639/airglide/tree/6f4d35b336a0e71707e3e335dca7c6b1edd54aac

## Missão

Criar corpus e benchmark de regressão dos comandos locais existentes, sem alterar roteamento nem padrões do produto. Pelo menos 60 casos sintéticos divididos entre português e inglês, incluindo negativos, ambiguidade, alvos truncados, negação, pedidos destrutivos semelhantes a comandos seguros e injeção em texto de tela.

Registrar rota esperada/obtida, chamadas ao provedor, passagem pelo gate e alvo. Medir roteamento frio/quente com amostras repetidas, P50/P95 e configuração reproduzível. Zero chamadas reais a provedores e zero controle físico. Não inventar ganho nem tratar benchmark sintético como prova universal.

## Preparação

1. Leia AGENTS.md, README.md, docs/PARIDADE.md e docs/WINDOWS.md. Confira origin, branch, SHA e git status. Preserve mudanças existentes.
2. Use uma nova branch a partir do origin/main atual e um worktree próprio, por exemplo L:\PROJETOS\skydiver-airglide-bench. Não reutilize a árvore da conversa por voz nem a branch de documentação.
3. Leia graphify-out/GRAPH_REPORT.md e use Graphify para localizar o roteador antes de buscas amplas. Se não houver grafo, siga a regra local de atualização sem LLM; mantenha saídas fora do git.
4. Aplique RTK e Ponytail conforme instruções locais. Antes de codificar, justifique por que o corpus não pode reutilizar os testes existentes.
5. Use ambiente e caches em L:. Configure TEMP, TMP, CARGO_TARGET_DIR e caches pertinentes no processo; verifique os caminhos. Não instalar projetos/dependências em C:, nem modificar configurações globais.

## Pontos de partida

- src/freefall/instant.py
- tests/test_instant.py
- tests/test_instant_pt.py
- tests/test_instant_exact_label.py
- tests/test_instant_browser_only.py
- tests/test_instant_shortcuts.py
- tests/test_gate_fast_path.py
- tests/test_refused_turns_stop.py

Leia os testes antes de criar novas estruturas. Prefira fixture simples e parametrização. Não acrescente framework ou dependência sem necessidade comprovada.

## Limites

Não alterar os sete arquivos de voz listados no plano, inclusive talk_window.py não versionado na árvore original. Não alterar autenticação, ACLs, instalador, leitor, gate, defaults ou limite das três recusas. Clique direto por rótulo continua desativado por padrão. Não importar histórico de outro repositório. Preservar MIT e atribuições aplicáveis.

## Entrega e aceite

- Corpus, runner mínimo e metodologia, com relatório JSON sanitizado.
- Nenhuma mudança de comportamento do produto.
- Nenhuma aceitação local insegura/ambígua no corpus e nenhuma execução fora do gate.
- Rodar testes novos e existentes pertinentes; depois os checks Python/Rust exigidos por README/AGENTS com controle físico desligado.
- Informar comando, código de saída, contagens reais, skips e limitações. Verificar CI Windows/MSI.
- Revisar o diff com Ponytail e conferir ausência de segredos, áudio, capturas pessoais ou logs privados.
- Abrir PR próprio com o relatório e checkpoint. Não fazer merge sem autorização.
- Não começar etapa 2 antes da análise dos números da etapa 1.

Checkpoint atual: PR #39 integrado em 1ce700b945defe4a9106d0755161261d01c8f8c9; plano pronto; nenhuma melhoria Airglide implementada. Atualize a base para a main atual ao iniciar e registre seu SHA.
