# Plano de aproveitamento do Airglide no Skydiver

[English — plano completo](AIRGLIDE-ADOPTION-PLAN.md)

## Situação comprovada

O [PR #39](https://github.com/theobarros22/skydiver-for-windows/pull/39) foi revisado e mesclado em 18/12/2026, no commit `1ce700b945defe4a9106d0755161261d01c8f8c9`. Windows e MSI passaram na CI. A validação local anterior registrou 3.823 testes Python aprovados, 78 ignorados, nenhuma falha, e testes Rust offline/locked concluídos com sucesso. Isso valida a mudança do #39, não as propostas do Airglide.

A pesquisa usa o [Airglide no commit 6f4d35b](https://github.com/castor639/airglide/tree/6f4d35b336a0e71707e3e335dca7c6b1edd54aac). Não instalamos nem executamos esse aplicativo. Sua comparação de 10/10 contra 3/10 é um experimento próprio no macOS, com configurações diferentes; não comprova vantagem no Windows nem sobre nosso produto.

Tudo fica em L:. O plano completo em inglês contém arquitetura, arquivos, fontes fixadas, critérios de aceite e limites por fase. Esta é a versão de orientação em português.

## Ordem de execução

| Etapa | Trabalho | Critério de aceite |
| --- | --- | --- |
| 1 | Benchmark com pelo menos 60 comandos sintéticos pt-BR/en, positivos, negativos, ambíguos e adversariais. Usar o roteador existente e ações falsas. | Nenhuma aceitação local insegura no corpus; chamadas de modelo e passagem pelo gate contabilizadas; P50/P95 com metodologia, sem números inventados. |
| 2 | Melhorar padrões determinísticos somente nos casos em que a etapa 1 demonstrar ganho. | Nenhuma regressão dos negativos, sem bypass do gate e sem ativar clique por rótulo por padrão. |
| 3 | Recuperação com observação nova antes de repetir. | Sem efeitos duplicados; timeout após envio é resultado desconhecido; enviar, pagar ou apagar não se repete automaticamente. Cancelamento e recusa encerram o fluxo. |
| 4 | Auditar diferenças do cartão de confirmação: alvo, foco, tecla já pressionada e autoaprovação. | Confirmação obsoleta ou indevida nunca executa; preservar cartão e gate atuais. Começar por testes isolados. |
| 5 | Melhorias de prontidão do microfone, avisos claros e exclusão entre captura/reprodução. | Só após integrar a conversa por voz atual; estados acessíveis em português, teste de silêncio/permissão/cancelamento/falha de reprodução e validação auditiva autorizada. |
| 6 | Prévia local opcional de gráficos e diagramas. | Somente com demanda comprovada; reutilizar desenho/overlay existente. |

Não importar o aplicativo WPF, substituir Python/Rust, trocar o sistema de captura, duplicar o planejador, mexer no leitor ou permitir ações físicas paralelas. Código adaptado mantém os avisos e atribuições MIT aplicáveis.

## Preservação da conversa por voz

Não tocar nos arquivos em andamento: `skydiver-talk.rs`, `clients/windows/src/lib.rs`, `win/mic.rs`, `win/tray.rs`, `docs/CONVERSA-WINDOWS.md`, `tests/test_talk.py` e `src/freefall/talk_window.py`. O plano completo lista os caminhos exatos. Não executar checkout/reset/clean/stash na árvore original.

O limite de três turnos inteiramente recusados, integrado pelo #39, continua obrigatório. Comando reconhecido localmente não equivale a autorização. Texto da tela continua sendo entrada não confiável.

## Como começar e validar

Use o [prompt pronto do executor](AIRGLIDE-EXECUTOR-PROMPT.md). A primeira entrega é somente benchmark/testes, sem mudar o comportamento do produto.

Ambientes, builds, relatórios e temporários ficam em L:. Testes usam provedores e executores falsos. Seguir README/AGENTS para suíte Python e Rust, informar comandos reais, códigos de saída, ignorados e CI. Testes físicos precisam de autorização explícita. Não repetir testes de hardware já aprovados por causa desta documentação.

Cada fase terá PR próprio e reversão pelo revert desse PR. Este documento é um plano; não afirma implementação, desempenho medido ou aprovação de testes físicos das novas propostas.
