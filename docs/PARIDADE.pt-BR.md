[English](PARIDADE.md) · **Português (Brasil)**

# Contrato de paridade do Skydiver for Windows

**Estado inicial • em validação.** A nova base pode evoluir em paralelo. A troca da instalação de uso diário só é recomendada depois de provar os mesmos resultados, proteções e condições de recuperação no Windows. Não perder recursos que o cliente Windows já conquistou, inclusive a leitura independente.

## Fontes e limites

- O material de produto fornecido em português, de 14/12/2026, orienta os cenários da experiência abaixo. Identificação do HTML por SHA-256 `c1048e9c7ba278de3651e37d013a5588ea438542df8a80e2072d4d6bc9597399`. O arquivo, as mídias, os scripts e os dados de navegação permanecem fora do projeto. A descrição de um produto não comprova implementação ou desempenho aqui.
- [Inventário do cliente](CASOS-WINDOWS.md) com um item para cada declaração identificada. Os nomes são pistas de comportamento. Confirmar também precondições, parâmetros e asserções antes de considerar um teste portado. Nenhuma caixa é fechada só pela semelhança do nome.
- A conferência por caminhos encontrou os 102 arquivos do motor, 19 do núcleo cliente e 40 de 41 do cliente Windows sob os mesmos caminhos. O arquivo de definição do MSI foi renomeado e adaptado. Há 187 de 190 arquivos do conjunto Python. Presença não garante conteúdo idêntico ou funcionamento. São comparações com a base integrada, sem incorporar PRs em aberto.
- Três módulos de teste de scripts descontinuados tinham 22 funções. Somam-se duas verificações de publicação por gerenciador de pacotes. Preservar suas garantias nos critérios de distribuição abaixo. Dois testes do MSI foram adaptados à CI e ainda falta testar o fluxo de publicação. Não contabilizar esses itens como aprovados.

## Cenários de aceite

Cada cenário deve ter um teste determinístico com componentes simulados. Quando envolver hardware ou interface, registrar também um ensaio em Windows com perfil descartável. Ações de entrada real exigem autorização expressa. Usar apenas conteúdo sintético, sem enviar, excluir ou pagar de verdade.

| ID | Fluxo e estado atual | Prova mínima de conclusão |
| --- | --- | --- |
| P01 | Primeira abertura, bandeja e atalho. Há bandeja e inicialização local. | Iniciar pelo menu, bandeja e atalho configurável. Resolver colisão, informar microfone e tela e permitir cancelar. Reiniciar com as opções corretas. |
| P02 | Texto e voz. A bandeja processa um pedido por vez. | Ditar, corrigir pelo teclado e continuar falando na mesma sessão. Preservar tarefa e contexto. Mostrar transcrição parcial e final sem duplicar comandos. |
| P03 | Visão e áudio contínuos. Captura e envio de áudio discreto existem. | Ver a janela autorizada enquanto fala e age. Testar fila limitada, descarte de quadros antigos, mudança de DPI, segundo monitor, desconexão e retomada sem repetir uma ação. Indicar quando cada sensor está ligado. |
| P04 | Resposta durante o pedido. Pendente de prova. | Atualizar intenção ou guia enquanto a fala continua. Permitir correção antes de agir. Nunca executar efeito sensível a partir de hipótese parcial. |
| P05 | Navegação. Existem execução, UI Automation e modos de operação. | Em aplicativo de teste abrir, localizar, clicar, digitar, rolar, usar atalhos e alternar janela. Conferir alvo e resultado após cada etapa. Esperar tela lenta e interromper se o alvo sumir. Simulação e guia não injetam entrada. Segundo plano não rouba foco. |
| P06 | Ensino visual. Há desenho e sobreposição. | Em um editor de teste, ensinar a adicionar uma máscara, circular o controle e numerar passos. Ajustar cores, contraste e duração. Mover ou apagar marca ao mudar a janela. Não recapturar a própria camada. |
| P07 | Intervenção. Há Esc duplo e arbitragem de entrada. | Parar pelo botão, mesmo atalho de início ou Esc duplo. Movimento humano assume prioridade. Esvaziar a fila e soltar teclas e botões, inclusive durante confirmação ou reconexão. Recomeço só por intenção explícita. |
| P08 | Segurança. Há autenticação e cartão de confirmação. | Recusar sessão sem credencial, destino fora do loopback e consentimento inválido. Antes de enviar, apagar ou pagar, mostrar ação, destino e efeito. Negar por padrão em expiração, troca de alvo ou cancelamento. Testar conteúdo da página tentando dar ordens. |
| P09 | Privacidade de ponta a ponta. Auditoria pendente. | Captura limitada à seleção, exclusão de campos protegidos e bloqueio de telas sensíveis. Sem persistir mídia por padrão. Inspecionar temporários, histórico, logs e relatórios após queda. Informar destino externo e retenção antes de enviar. Não prometer retenção zero de terceiros. |
| P10 | Velocidade e custo. Há [ensaio simulado](../BENCHMARKS.md). | Controlar separadamente ritmo do ponteiro e perfil de processamento. Mostrar uso e custo quando conhecidos, permitir limite e parar a transmissão ao encerrar. Medir p50/p95 de fala, retorno, quadro até ação, cancelamento e conclusão em ao menos 30 repetições por cenário, junto com acerto e custo. |
| P11 | Companheiro, histórico, tarefas e rotinas. Suporte parcial no protocolo. | Acompanhar, alternar e concluir tarefas, inserir resposta com revisão, editar e limpar memória, criar e cancelar rotina. Recuperar a sessão sem duplicar efeitos nem compartilhar dados entre usuários. |
| P12 | Leitura e acessibilidade. L1 implementada. | [Validar L1](superpowers/plans/leitura-inteligente/VALIDACAO.pt-BR.md), NVDA, 200%, alto contraste, inglês, perda da saída de áudio e 30 minutos. Manter leitura offline sem depender do assistente. Resposta falada do assistente e leitor de documentos são fluxos distintos. |
| P13 | Distribuição. MSI independente, leitor ainda separado. | Em VM limpa instalar, atualizar, falhar e reverter sem perder a última versão funcional. Recusar pacote ausente, arquivo extra, subpasta inesperada, arquitetura incorreta, hash divergente e assinatura não confiável. Verificar manifesto, origem, atalhos, disponibilidade do leitor, desinstalação, credenciais e migração repetível. Publicar somente o que a CI verificou. |

## Protocolo que precisa ser demonstrado

A direção importa. [Contrato Rust](../clients/protocol/src/lib.rs) e [schema](../protocol/freefall-protocol.v1.json) definem 19 nomes de saída e 15 de entrada. Constante declarada não comprova fluxo funcional.

| Direção | Comportamento observado ou pendência |
| --- | --- |
| Cliente → motor | Há referências a `session.create`, `input.text.append`, `input.audio.end`, `computer.command.results`, `computer.input.nack`, `confirm.reply`, `client.state`, `media.frame.meta`, `ax.result` e `ax.elements`. Verificar emissão e efeito ponta a ponta. |
| Cliente → motor | Comprovar ou implementar `live.start`, `live.stop`, `task.activate`, `task.dismiss`, `task.finish`, `memory.set`, `routines.set`, `answer.insert` e `draw.event`. |
| Motor → cliente | Decodificação específica de `session.created`, `computer.label.updated`, `computer.commands`, `confirm.request`, `say`, `error`, `ax.query` e `task.updated`. O [executor](../clients/core/src/runner.rs) trata estados terminais da tarefa. Receber texto não comprova síntese de voz. |
| Motor → cliente | O decodificador genérico perde o conteúdo de `computer.safety.started`, `computer.safety.finished`, `ink.draw`, `clock.report`, `live.state`, `live.transcript` e `live.activity`. A [sessão](../clients/core/src/session.rs) ignora a variante genérica. Desenho via comando é outro caminho. |

A lista atual de capacidades traz `ax.query`, `ax.elements` e `draw`. Testar e habilitar `live`, `voice.out`, `draw.visible` e `routines` somente com suporte real. Tratar mensagens desconhecidas sem executar efeitos.

## Ordem para o agente executor

1. Conferir a [base](../README.pt-BR.md), o [plano Windows](WINDOWS.pt-BR.md), as branches e os PRs. Executar as duas suítes. Classificar cada exclusão por plataforma, recurso, dependência ou autorização. Repetir os quatro ensaios de desktop relatados anteriormente em ambiente autorizado, sem contabilizá-los antecipadamente.
2. Em PR separado, criar testes de contrato dos 34 eventos. Começar por estado, transcrição e atividade em sessão simulada, incluindo mensagens inválidas, encerramento e reconexão. Propagar dados tipados até o estado de interface. Preservar a recusa por padrão. Nenhuma captura real nesta etapa.
3. Fechar os controles de P07–P09 antes de ampliar a autonomia. Validar P01–P06 e P10–P12 por fluxos completos. Trabalhar o leitor em paralelo somente em arquivos independentes. Consolidar P13 após comprovar os binários.
4. Para cada entrega registrar IDs W e P, pré-condição, teste, resultado esperado e obtido, versão, SHA, ambiente, evidência sem dados pessoais, regressão e reversão. Se algum caso não tiver equivalente, explicar a diferença e obter decisão antes de encerrar. Manter todas as funcionalidades já aprovadas.
