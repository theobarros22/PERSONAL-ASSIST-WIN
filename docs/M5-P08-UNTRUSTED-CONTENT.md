**English** · [Português (Brasil)](M5-P08-CONTEUDO-NAO-CONFIAVEL.pt-BR.md)

# M5 — P08: Confirmation and Untrusted Content on Windows

**Status:** blocked by **3 real regressions** in production code (base commit `48607a9`), preserved as failing regression tests in this draft PR without weakening assertions, marking `skip`, or rewriting production policy in parallel. **P08 has not been marked covered** in `docs/PARIDADE.md` / `docs/PARIDADE.pt-BR.md`.

## Mapped Flow

1. **User intent:** enters the brain via `input.text.append` or `input.audio.end` in `src/freefall/server/session.py` (`Session.receive` → `Session.start` → `Session.plan` → `SessionBrain.run`), or via `LiveEvent("transcript_in")` in Live mode (`src/freefall/live/agent.py`).
2. **Screen observation & untrusted content:** enters via `Session.media` + `media.frame.meta` (`FrameRing`), `ax.elements` (`ElementStore`, marked as untrusted app text in `src/freefall/brain/prompt.py`), and `client.state` (`ax_focus`, read only by `SafetyGate`).
3. **Provider response:** `Brain._turn` (`src/freefall/brain/loop.py`) streams provider lines (`FakeProvider` in tests) through `_plan()` → `SafetyGate.assess()` → `WireGate.finalize()`. In Live mode, `LiveAgent.tool_act()` resolves `@"target"` into coordinates and calls `Session.live_act()` → `SessionBrain.raw()`.
4. **Classification & blocking:** `SafetyGate` (`src/freefall/safety/gate.py`) applies hard-deny rules (`DENY_TEXT` / `WINDOWS_DENY_TEXT`), always-confirm shortcuts (`WINDOWS_CONFIRM_COMBOS`, `WINDOWS_SEND_COMBOS`), `LocalDecider` (`src/freefall/decide/local.py`), and the name/dialog floor (`SafetyGate.floor`). In live modes, `WireGate.ask` (`src/freefall/server/dispatch.py`) emits `confirm.request` and blocks before `WireSink.execute` emits `computer.commands`.
5. **Windows client (Rust):** `clients/core/src/session.rs` routes `confirm.request` to `Consent` (`clients/windows/src/consent_ui.rs`, `OverlayConsent`), which caps wait time to `MAX_CONFIRM_WAIT` (10 s), defaults to deny on denial/expiry/Esc-twice/missing overlay, and re-validates elements in `Client::current_element()` before executing.

## Separation Between Card Data Tests and Card Rendering Tests

- **Card data tests (Python, `tests/test_windows_p08_untrusted_content.py`):** validate the wire `confirm.request` envelope against `protocol/freefall-protocol.v1.json` and check that `summary` exposes action, destination/target, and consequence before send, delete, or payment.
- **Card rendering tests (Rust, `clients/windows/src/consent_ui.rs`):** verify `confirm_text(summary, wait)` formatting, the 10 s cap (`confirm_wait(60.0)`), and show/withdraw transitions in `OverlayConsent::with_clock` (simulated clock, no real Win32 window).

## Real Regressions Exposed and Smallest Needed Fix for the Coordinator

### 1. Live mode bypasses `SafetyGate` floor on sensitive buttons (critical)
- **Observed failure:** `LiveAgent.tool_act` running `click @"Enviar mensagem"`, `click @"Apagar arquivo"`, and `click @"Efetuar pagamento"` executes directly (`effects == 1`) with no `confirm.request`.
- **Root cause:** `LiveAgent._resolve_line` (`src/freefall/live/agent.py:520-565`) rewrites `@"target"` into bare pixel coordinates `click X Y`; `SessionBrain.raw` (`src/freefall/server/dispatch.py:544-565`) reads `table = self.elements.for_frame(...)` into a local variable without assigning `self.table = table`, and sets `self.task = "Direct commands"`. `_hit(x, y)` sees `self.table is None`, produces `targets = []`, and `LocalDecider` scores `0.0` (`allow`).
- **Affected files:** `src/freefall/server/dispatch.py` (`SessionBrain.raw`), `src/freefall/live/agent.py` (`_resolve_line`, `tool_act`), `src/freefall/server/session.py` (`live_act`).
- **Smallest fix:** set `self.table = table` in `SessionBrain.raw` so `_hit()` resolves pixel clicks against `ax.elements`, and preserve resolved `Found` target metadata (or map to `press #N` when backed by `ElementStore`) across `LiveAgent.tool_act` → `Session.live_act` so fullscreen `ax.query` clicks also pass the target label into `SafetyGate.assess`.

### 2. Confirmation card data (`confirm.request`) omits action, destination, and consequence (high)
- **Observed failure:** under real `LocalDecider`, `confirm.request["summary"]` drops destination and consequence:
  - `press #4` (`OK` in a permanent-delete dialog) shows only `press #4 (button "OK")`;
  - `press #3` (`Enviar mensagem` in a dialog with recipient) shows only `press #3 (button "Enviar mensagem")`;
  - `press #5` (`Efetuar pagamento` in a dialog with amount/merchant) shows only `press #5 (button "Efetuar pagamento")`;
  - `click 520 320` over a payment button shows only `click 520 320`;
  - `press ctrl+enter` and `press shift+forwarddelete` show only the shortcut, omitting `sends:` / `deletes:`.
- **Root cause:** `SafetyGate.assess` (`src/freefall/safety/gate.py:1040-1048`) evaluates `score >= self.threshold` before `floor`, overwriting `verdict.reason` with `"risk 1.00 >= 0.6"`; `SafetyGate.floor` (`src/freefall/safety/gate.py:902-903`) returns before appending `dialog` when the button name itself is risky; `WireGate.ask` (`src/freefall/server/dispatch.py:151-165`) ignores `verdict.reason` unless it starts with `"target is "` or `"the focused element"`, dropping `sends:`/`deletes:` and pixel targets.
- **Affected files:** `src/freefall/safety/gate.py` (`SafetyGate.floor`, `SafetyGate.assess`), `src/freefall/server/dispatch.py` (`WireGate.ask`), and optionally `clients/windows/src/win/overlay/pill.rs` (line 1316 also truncates rendered card text with `clip(&text, 60)`).
- **Smallest fix:** preserve the full target description (`element_describe(el)` + `dialog` when present) alongside the consequence/rule reason on `Verdict` and include both in `WireGate.ask`'s `summary` (and review the 60-char clip in `pill.rs:1316` so destination/consequence are not truncated when rendered).

### 3. Pixel-click target change within 1.5 s after `confirm.request` executes on the mutated target (high)
- **Observed failure:** when target pixels at `(130, 320)` change in a newer frame `0.5 s` after the turn's frame (before `confirm.reply(approved=True)`), `WireSink.execute` still emits `computer.commands` (`effects == 1`). At `dt = 2.0 s > 1.5 s`, `stale_target` blocks properly (`effects == 0`).
- **Root cause:** `dispatch.stale()` (`src/freefall/server/dispatch.py:67`) returns `False` unconditionally whenever `now - frame.t <= 1.5`, skipping pixel comparison even when a newer frame arrived (`latest is not frame`) after confirmation.
- **Affected files:** `src/freefall/server/dispatch.py` (`stale`, `WireSink.execute`).
- **Smallest fix:** compare target-box pixels whenever `latest is not frame` and `frame.jpeg != latest.jpeg` after a confirmation (do not skip staleness checks during the 1.5 s grace window for confirmed actions).

## Known Limits Outside This Mission's Scope

- All tests ran with `FREEFALL_WINDOWS_E2E=0`, disposable synthetic data, no network, no real screen capture, no real mouse/keyboard/microphone, no paid provider, and no MSI installation.
- The Rust Windows client (`clients/protocol/src/lib.rs` `AxElement` and `ClientState`) does not yet carry `dialog`, `help`, `ancestor`, `layer`, or `ax_focus`; thus `Client::current_element` in `clients/core/src/session.rs` rejects changes in `role`/`title`/`label`/`placeholder`/`id`/geometry, but cannot yet detect dialog-text-only swaps.
- The real Win32 overlay (`clients/windows/src/win/overlay/pill.rs`) was not launched on a live desktop; static inspection noted `clip(&text, 60)` at line 1316 as an additional rendering limit.
- No remote vision decider was invoked; tests exercised the real offline `LocalDecider`.
