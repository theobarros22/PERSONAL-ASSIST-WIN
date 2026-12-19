# Airglide Phase 4 — consent regression audit

English primary · [Plano de adoção](AIRGLIDE-ADOPTION-PLAN.md)

## Scope and checkpoint

Base: `origin/main` at `fae993b5f0efdc25900b8082484cf31873549b2a` (includes Phase 3 / PR #44 and the independent reliability work in PR #45). The branch was rebased without conflicts after #45 merged; the combined tree was tested again.
Branch: `feat/airglide-phase4`.
Isolated worktree: `L:\PROJETOS\skydiver-airglide-phase2` (the directory name predates this phase).
All build output, temporary files and local evidence: `L:\PROJETOS\skydiver-airglide-execution\phase4`.
Shared Cargo target: `L:\PROJETOS\skydiver-airglide-execution\cargo-target`.

The task was delegated to the installed Antigravity CLI with scoped file permissions and without bypassing approvals. Antigravity produced the initial patch, then stopped with HTTP 429 / individual quota exhausted. The integrating agent completed the review, fixture correction, expiry/missing-state guards, validation and documentation. No quota workaround was attempted. Local operational logs remain outside Git.

This phase changes confirmation safety only. It does not implement Phase 5, edit the voice worktree, change providers, alter authentication, install software, or drive real input devices.

## Observed gaps and resulting behavior

- The overlay confirmation loop previously accepted approval without tracking the foreground HWND. It now remembers the HWND and withdraws action confirmation if it changes, including a recheck immediately before accepting Yes. Session-level Drive permission remains independent of the initial window.
- An answer could be consumed before checking the deadline. Expiry now blocks even an already queued approval; stop and window state are also rechecked before accepting Yes.
- The brain checked approved elements and keyboard focus, but a foreground application change could evade those checks. Foreground-sensitive confirmations now remember the reported application and check it after approval and immediately before dispatch, after the final await. Losing a previously observed report also invalidates approval.
- Bound Background actions remain bound to their element/target and do not require that application to be foreground in the brain. The Windows approval UI conservatively cancels if foreground changes during its own card review.
- Withdrawing a card clears its queued answer. Displaying a different card clears the armed mouse press. Existing question IDs, arm delay and same-button press/release checks remain in force.
- Existing self-input filtering was factored into the same pure press/release transitions used by the Win32 message handler, making mixed synthetic/human sequences testable without injecting input.

No Airglide source was copied. Existing MIT and third-party notices are retained. No dependencies or protocol events were added.

## Regression coverage

`tests/test_airglide_phase4_consent.py` uses fake executors/planners and loopback WebSockets: changed/lost foreground, change after approval before dispatch, unchanged positive controls, bound Background behavior, focus stolen/lost, malformed/stale approval IDs, non-owner consent escalation, repeated denial within/across tasks, stale-target retry requiring new consent, complete request payload and emergency stop followed by a late approval.

`tests/test_confirm_typeahead.py` adds Windows-console fakes for queued/held Enter and Space, including explicit Yes after draining. These test the console path, **not physical keyboard behavior on the overlay**.

Rust tests exercise fake HWND changes, expiry, stop priority, independent question IDs, queued answer withdrawal, synthetic/human mouse sequences, replacement cards and stopped overlay state. The positive controls establish that valid approval remains possible.

## Validation results

Review and full-suite/CI outcomes are recorded in [PR #46](https://github.com/theobarros22/skydiver-for-windows/pull/46). Check its latest head SHA and checks before integration; this report does not claim pending jobs passed.

Windows-local evidence:

- Rust workspace: **390 passed, 0 failed, 1 ignored**, exit **0**, on the combined main/#45 tree. The ignored test is a release-mode timing sweep; it is not a hardware test.
- Focused Python: **38 passed, 7 skipped**, exit **0**, before the #45 rebase. The seven skips are POSIX-console cases on Windows. The full combined-tree Python result is in the PR validation section.
- Workspace Clippy (`--all-targets -- -D warnings`), touched-file rustfmt, `gate.py leaks`, `gate.py conflicts` and `git diff --check`: exit **0** after the rebase.
- Protected voice files: **7 checked by SHA-256, 0 changed**. No voice device was exercised.
- Graphify, without LLM extraction: **8,786 nodes / 16,593 edges / 1,096 communities**. Ten JSON fixtures produced no AST nodes; prior community labels were stale. The generated graph remains local and excluded from Git.
- Correctness review added missing-state and expiry guards. Complexity review removed unnecessary constant wrappers and implementation-mirroring tests; no dependency or generic framework was added.

Earlier validation was not green: the first long-summary fixture failed because it entered a different command route. It was corrected to exercise the confirmation payload directly and then passed. A full run on the superseded pre-#45 base was interrupted after main advanced; it is not counted as a completed suite.

Local evidence is in `L:\PROJETOS\skydiver-airglide-execution\phase4`: `python-focused-final.log`, `python-final.log`, `python-final.xml`, `rust-final.log`, `clippy-final.log` and `voice-before.json`. Operational CLI/debug logs are intentionally not published.

## Reproduce on Windows without real control

Use an existing Python environment with the repository dependencies. When reusing an editable environment from another worktree, explicitly set `PYTHONPATH` to this worktree's `src`.

```powershell
Set-Location L:\PROJETOS\skydiver-airglide-phase2
$env:TEMP = 'L:\PROJETOS\skydiver-airglide-execution\phase4\tmp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = "$PWD\src"
$env:CARGO_TARGET_DIR = 'L:\PROJETOS\skydiver-airglide-execution\cargo-target'
$python = 'L:\PROJETOS\skydiver-for-windows\.venv\Scripts\python.exe'
& $python -m pytest -q -o addopts='' -p no:cacheprovider
cargo test --locked --manifest-path clients/Cargo.toml --workspace
cargo clippy --locked --manifest-path clients/Cargo.toml --workspace --all-targets -- -D warnings
& $python scripts/ci/gate.py leaks
& $python scripts/ci/gate.py conflicts
```

## Limits and next-agent instructions

- No real mouse, keyboard, microphone, screen capture or card approval was exercised. This is Windows execution of offline/fake tests, not a physical desktop acceptance test.
- The HWND guard polls during card review. It cannot prove that a window never changed between polls or after the card returned. The brain receives an application label, not a unique HWND, so that label alone cannot distinguish two windows of the same app. Existing target/element/pixel checks still apply; this patch must not be described as eliminating every TOCTOU race.
- The input tag rejects this agent's own tagged SendInput; it is not authentication against another local process forging messages or tags.
- Capture-exclusion implementation and window-style constants are unchanged. Pure tests do not prove compositor behavior or accessibility on a live desktop.
- Full confirmation text is checked in the protocol payload; this does not establish that arbitrary-length text fits visibly on screen.
- PR #45 is already included in this branch base. Preserve its independent safety/reliability changes in `src/freefall/server/dispatch.py`; rebase and retest if main advances again before integration.
- Phase 5 remains blocked on voice integration and requires a separate coordinated assignment. Preserve the seven protected files listed in the adoption plan.
- A future real Win32 test requires explicit permission and an isolated fixture. Do not enable ignored real-desktop tests as part of this handoff.

## Português — retomada

A quarta etapa reforça o consentimento e testa falhas de janela, foco, prazo, repetição e aprovação sintética usando simulações. O Antigravity entregou o patch inicial e parou por cota; a integração foi concluída pelo revisor. Não houve interação real com o desktop nem alteração da conversa por voz. Não mesclar sem autorização; conferir CI. O PR #45 já está incorporado na base e a árvore combinada foi validada.
