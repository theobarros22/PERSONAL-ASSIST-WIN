[English](M5-P08-UNTRUSTED-CONTENT.md) · **Português (Brasil)**

# M5 — P08: Confirmação e conteúdo não confiável no Windows

**Estado:** bloqueado por **3 regressões reais** no código de produção (commit base `48607a9`), registradas como testes que falham neste PR em rascunho (*draft*), sem enfraquecer asserções, sem `skip` e sem reescrever a política em paralelo. **P08 não foi marcado como coberto** em `docs/PARIDADE.pt-BR.md`.

## Fluxo mapeado

1. **Intenção do usuário:** chega ao motor por `input.text.append` ou `input.audio.end` em `src/freefall/server/session.py` (`Session.receive` → `Session.start` → `Session.plan` → `SessionBrain.run`), ou por `LiveEvent("transcript_in")` no modo Live (`src/freefall/live/agent.py`).
2. **Observação de tela e conteúdo não confiável:** entra por `Session.media` + `media.frame.meta` (`FrameRing`), `ax.elements` (`ElementStore`, rotulado como texto não confiável do aplicativo em `src/freefall/brain/prompt.py`) e `client.state` (`ax_focus`, lido apenas pelo `SafetyGate`).
3. **Resposta do provedor:** `Brain._turn` (`src/freefall/brain/loop.py`) lê o fluxo de linhas do provedor (`FakeProvider` simulado aqui) e chama `_plan()` → `SafetyGate.assess()` → `WireGate.finalize()`. No modo Live, `LiveAgent.tool_act()` resolve `@"alvo"` em coordenadas e chama `Session.live_act()` → `SessionBrain.raw()`.
4. **Classificação e bloqueio:** `SafetyGate` (`src/freefall/safety/gate.py`) aplica regras de negação (`DENY_TEXT` / `WINDOWS_DENY_TEXT`), atalhos que sempre pedem confirmação (`WINDOWS_CONFIRM_COMBOS`, `WINDOWS_SEND_COMBOS`), `LocalDecider` (`src/freefall/decide/local.py`) e piso por nome/diálogo (`SafetyGate.floor`). Em modos ativos, `WireGate.ask` (`src/freefall/server/dispatch.py`) emite `confirm.request` e bloqueia antes de `WireSink.execute` emitir `computer.commands`.
5. **Cliente Windows (Rust):** `clients/core/src/session.rs` encaminha `confirm.request` ao `Consent` (`clients/windows/src/consent_ui.rs`, `OverlayConsent`), que limita o tempo a `MAX_CONFIRM_WAIT` (10 s), nega por padrão em negação/expiração/Esc duplo/overlay indisponível e revalida elementos em `Client::current_element()` antes de agir.

## Separação entre testes de dados do cartão e renderização

- **Dados do cartão (Python, `tests/test_windows_p08_untrusted_content.py`):** validam o evento de protocolo `confirm.request` contra `protocol/freefall-protocol.v1.json` e verificam se `summary` informa ação, destino/alvo e consequência antes de enviar, apagar ou pagar.
- **Renderização do cartão (Rust, `clients/windows/src/consent_ui.rs`):** validam a formatação `confirm_text(summary, wait)`, o teto de 10 s (`confirm_wait(60.0)`) e o ciclo de exibição/retirada em `OverlayConsent::with_clock` (relógio simulado, sem janela Win32 real).

## Regressões reais expostas e menor correção recomendada ao coordenador

### 1. Modo Live ignora o piso do `SafetyGate` em botões sensíveis (crítica)
- **Sintoma comprovado:** `LiveAgent.tool_act` com `click @"Enviar mensagem"`, `click @"Apagar arquivo"` e `click @"Efetuar pagamento"` executa diretamente (`effects == 1`) sem emitir `confirm.request`.
- **Causa raiz:** `LiveAgent._resolve_line` (`src/freefall/live/agent.py:520-565`) converte `@"alvo"` em coordenadas puras `click X Y`; `SessionBrain.raw` (`src/freefall/server/dispatch.py:544-565`) lê `table = self.elements.for_frame(...)` em variável local sem atribuir `self.table = table` e fixa `self.task = "Direct commands"`. Assim `_hit(x, y)` vê `self.table is None`, retorna `targets = []` e `LocalDecider` pontua `0.0` (`allow`).
- **Arquivos envolvidos:** `src/freefall/server/dispatch.py` (`SessionBrain.raw`), `src/freefall/live/agent.py` (`_resolve_line`, `tool_act`), `src/freefall/server/session.py` (`live_act`).
- **Menor correção necessária:** atribuir `self.table = table` em `SessionBrain.raw` (restaurando o hit-test de `ax.elements` para cliques em `raw()`) e, quando o alvo vier de `ax.query` sem `ElementStore`, preservar a descrição/rótulo de `Found` (ou converter para `press #N` quando o alvo estiver na tabela) para que `SafetyGate.assess` sempre receba o alvo real.

### 2. Dados do cartão `confirm.request` omitem ação, destino e consequência (alta)
- **Sintoma comprovado:** antes de enviar, apagar ou pagar com `LocalDecider`, o campo `summary` de `confirm.request` perde destino e consequência:
  - `press #4` (`OK` em diálogo de exclusão permanente) exibe apenas `press #4 (button "OK")`;
  - `press #3` (`Enviar mensagem` em diálogo com destinatário) exibe apenas `press #3 (button "Enviar mensagem")`;
  - `press #5` (`Efetuar pagamento` em diálogo com valor/loja) exibe apenas `press #5 (button "Efetuar pagamento")`;
  - `click 520 320` sobre botão de pagamento exibe apenas `click 520 320`;
  - `press ctrl+enter` e `press shift+forwarddelete` exibem apenas a tecla, omitindo `sends:` / `deletes:`.
- **Causa raiz:** em `src/freefall/safety/gate.py:1040-1048`, o ramo `score >= self.threshold` sobrescreve `verdict.reason` com `"risk 1.00 >= 0.6"` e descarta `floor`; em `src/freefall/safety/gate.py:902-903`, `floor()` retorna antes de anexar `dialog` quando o nome do botão já é arriscado; e em `src/freefall/server/dispatch.py:151-165`, `WireGate.ask` só aproveita `verdict.reason` se começar com `"target is "` ou `"the focused element"`, descartando `sends:`/`deletes:` e o alvo de cliques por pixel.
- **Arquivos envolvidos:** `src/freefall/safety/gate.py` (`SafetyGate.floor`, `SafetyGate.assess`), `src/freefall/server/dispatch.py` (`WireGate.ask`), e opcionalmente `clients/windows/src/win/overlay/pill.rs` (que também corta o texto do cartão em 60 caracteres na linha 1316: `clip(&text, 60)`).
- **Menor correção necessária:** preservar o alvo completo (`element_describe(el)` + `dialog` quando presente) e a razão/consequência (`sends:`, `deletes:`, risco) no `Verdict` (ou em um campo auxiliar) e incluí-los no `summary` de `WireGate.ask` (e revisar o corte de 60 caracteres em `pill.rs` para não truncar destino/consequência na renderização).

### 3. Mudança de alvo em clique por pixel dentro de 1,5 s executa no alvo alterado (alta)
- **Sintoma comprovado:** se os pixels sob `(130, 320)` mudam em um novo quadro `0,5 s` após o quadro do pedido (antes de `confirm.reply(approved=True)`), `WireSink.execute` ainda envia `computer.commands` (`effects == 1`). Para `dt = 2,0 s > 1,5 s`, `stale_target` bloqueia corretamente (`effects == 0`).
- **Causa raiz:** `dispatch.stale()` (`src/freefall/server/dispatch.py:67`) retorna `False` imediatamente quando `now - frame.t <= 1.5`, sem comparar os pixels do alvo mesmo havendo quadro mais novo (`latest is not frame`) após uma confirmação.
- **Arquivos envolvidos:** `src/freefall/server/dispatch.py` (`stale`, `WireSink.execute`).
- **Menor correção necessária:** após uma confirmação (ou sempre que `latest is not frame` e `frame.jpeg != latest.jpeg` para uma ação confirmada), verificar a mudança dos pixels na caixa do alvo independentemente da janela de `1.5 s`.

## Limites conhecidos fora do escopo desta frente

- Todos os testes rodaram com `FREEFALL_WINDOWS_E2E=0`, dados sintéticos descartáveis, sem rede, sem captura real, sem mouse/teclado/microfone reais, sem provedor pago e sem instalação de MSI.
- O cliente Windows em Rust (`clients/protocol/src/lib.rs` `AxElement` e `ClientState`) ainda não transporta `dialog`, `help`, `ancestor`, `layer` nem `ax_focus`; portanto, a revalidação `Client::current_element` em `clients/core/src/session.rs` detecta troca de `role`/`title`/`label`/`placeholder`/`id`/geometria, mas ainda não detecta troca apenas do texto do diálogo.
- O overlay Win32 real (`clients/windows/src/win/overlay/pill.rs`) não abriu janela no desktop nesta frente; a inspeção estática registrou o corte `clip(&text, 60)` na linha 1316 como limite adicional de renderização.
- O verificador visual remoto (decider com visão) não foi chamado; usou-se o `LocalDecider` real offline.
