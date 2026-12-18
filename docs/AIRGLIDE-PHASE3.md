# Airglide Phase 3 — Safe recovery delta

## Scope and concrete gaps addressed

Baseline: `origin/main` `5f24819` on isolated worktree branch `feat/airglide-phase3`.
Only `src/freefall/brain/loop.py`, `src/freefall/server/dispatch.py`, `tests/test_airglide_phase3_recovery.py`, `tests/test_background_recovery.py`, `tests/test_refused_retry_asks_again.py`, `tests/test_routine_replay_asks_again.py`, and this document were changed. Existing state machines, `SafetyGate`, `StreamGuard`, `REFUSED_TURNS_LIMIT = 3`, `RECOVERY_HINTS`, MIT notices, protocol schema, and voice/reader subsystems remain intact.

Auditing `loop.py` and `dispatch.py` against the Phase 3 safety contract identified four concrete gaps:

1. **Unbounded `stale_target` retries, missing fresh-observation gate on client recoveries, and uninterruptible frame wait (`dispatch.py`)**: `SessionBrain._dispatch` handled `error == "stale_target"` without checking or incrementing `_recoveries < MAX_RECOVERIES`, accepted reused heartbeat frames (`reused=True`) as long as `seq > old`, allowed `RECOVERY_HINTS` client refusals to retry on the old frame without a fresh observation, and blocked in `s.ring.wait_for(..., 5)` without checking/interrupting on `killswitch.stopped` / `s.stopping` or clamping to the run deadline.
2. **Target / focus change on unapproved actions before dispatch (`dispatch.py`)**: `_target_matches` skipped `pixel_target` checks whenever `pixel_approved` was not set, and `stale()` skipped pixel checks for `dt <= 1.5s`; similarly, `_focus_moved_since_approval` returned `False` whenever `focus_approved` was not set. An action initially allowed on a safe control (e.g., clicking `Next` or pressing `Return` in `Search`) could execute directly onto a newly swapped risky control (`Pay now`, `Send`, `Delete`) within `1.5s` without re-evaluation or consent.
3. **Uncertain outcome after confirmed non-idempotent action (with or without `done`) & dispatch timeout (`loop.py`, `dispatch.py`)**:
   - After a user-confirmed non-typing mutating action (send / pay / delete) ran (`ok=True`), a settle timeout (`no visible screen change`) — both in turns with `done` and in turns without `done` when `step_done` does not verify completion — or a low `step_done` score looped into another planner turn, inviting duplicate side effects.
   - Timeout after dispatch (`no acknowledgement` / `timeout` / `command_timeout`) stopped via `"command failed or denied"` without marking `timing.extra["outcome"] = "unknown"` or naming the uncertain post-dispatch outcome.
4. **Stop priority and deadline during post-interrupt idle wait (`loop.py`)**: In `Brain._run`, if `killswitch.stopped` triggered or `max_seconds` expired during the `user_idle` wait after an interrupt, the loop cleared `interrupted` and launched another planner turn before noticing the stop/deadline.

## Outcome table

| Outcome | Trigger / signal | Fresh observation required? | Retry / next-turn policy | Side-effect & safety invariant |
| --- | --- | --- | --- | --- |
| **Success** | Gate allows (or user confirms); client acks `ok=True`; `StreamGuard` deduplicates stream chunks | Normal settle (`_settle`) before next turn / `step_done` | Resets `_recoveries = 0` on mutating success; advances or ends `done` | Single dispatch; no duplicate side effects |
| **Cancellation** | `killswitch.trigger`, `computer.input.nack` (Esc x2 / takeover), `Session.stop`, `STOPPED_BEFORE_SEND` | Next task waits for fresh frame (`Session.fresh_after`) | Immediate stop; aborts any in-progress `_wait_fresh_frame` wait and never starts a new turn after `user_idle` | Stop priority over retries, frame waits, prompts, and pending dispatches; held input released |
| **Refusal** | `confirm.reply approved=False`, `SafetyGate` hard deny, Drive/unknown client refusal, or 3 consecutive brain-refused turns | N/A (terminal) | Terminal stop (`stopped` on deny/decline; `stuck` at `REFUSED_TURNS_LIMIT = 3`); never replays refused action | Zero replay after refusal; distinct newly planned safe recovery action after pre-post/brain refusal remains allowed |
| **Timeout (unknown outcome)** | `s.request` returns `None` (`no acknowledgement`), client `timeout` / `command_timeout`, or settle timeout / low `step_done` after a user-confirmed non-typing action (with or without `done`); run deadline `max_seconds` | N/A (fail closed) | Marks `timing.extra["outcome"] = "unknown"` and stops (`stopped` on dispatch timeout; `unverified` on uncertain confirmed action unless `early_done` verifies completion; `timeout` on deadline) | Timeout after dispatch is **UNKNOWN**, never "nothing happened"; never auto-repeats send/pay/delete |
| **Target change** | `stale_target` from `_target_matches` (element or pixel target changed, including unapproved click onto risky target), `_focus_moved_since_approval` (including focus shift to risky target), `stale()`, or client `stale_target` | **Yes**: `_wait_fresh_frame` requires `f.seq > frame.seq`, `not f.meta.get("reused")`, and newer `captured` when present; clamped to run deadline and interruptible by stop | Shares `MAX_RECOVERIES` (2) budget; replans on fresh frame + fresh table with fresh `SafetyGate` evaluation and fresh consent | Zero execution on stale target; bounded retries; consent never carries across target changes |
| **Retryable failure** | Explicit pre-post client refusal in `RECOVERY_HINTS` (`no_target_app`, `open_not_found`, `off_target_app`, `element_disabled`, `off_target_element`, `background_focus`) in `background`/`dry-run` only | **Yes**: `_wait_fresh_frame` requires a genuinely fresh (non-reused) frame before feeding back and planning the next turn | Bounded to `MAX_RECOVERIES` (2) shared with `stale_target`; never recovered in `drive` mode; repeat guard blocks 3rd identical attempt | Only pre-post refusals where client posted nothing; newly planned safe alternative action is distinct from refused-action replay |

## Rationale for minimal patch

- Reuses existing `_recoveries` / `MAX_RECOVERIES`, `SafetyGate.floor`, `_target_matches`, `_focus_moved_since_approval`, `REFUSED_TURNS_LIMIT`, `StreamGuard`, and `KillSwitch` without replacing the state machine or introducing new abstractions.
- Preserves existing recovery semantics tested in `tests/test_background_recovery.py`, `tests/test_refused_retry_asks_again.py`, `tests/test_refused_turns_stop.py`, `tests/test_stop_before_send.py`, `tests/test_stream_repeats.py`, `tests/test_server.py`, and `tests/test_windows_p08_untrusted_content.py`.
- All new tests in `tests/test_airglide_phase3_recovery.py` use fake providers, fake deciders, and loopback WebSockets with no physical input, screen capture, microphone, or external network access.

## Local validation checkpoint

Implementation: Antigravity CLI, followed by integrator review and three correction rounds. Validation on this Windows PC:

| Check | Actual result |
| --- | --- |
| Focused safety/recovery block | **211 passed in 57.11s**, exit 0 (final review, includes routines) |
| New tests against baseline `5f24819` | **26 failed, 8 passed in 50.54s**, exit 1. Of the failures, 25 exercise behavior and one only checks a newly introduced helper absent from baseline; these are test cases, not 26 distinct bugs. |
| Rust workspace, locked | **372 passed, 0 failed, 1 ignored**, exit 0; no Rust source was changed |
| Leak / conflict gates | Both passed |
| Windows dependency lock | 36 exact Windows pins checked |
| Full Python suite at initial implementation `5e93292` | **1 failed, 4000 passed, 78 skipped in 691.16s**, exit 1. Routine-recording fixture did not emit any changed screenshot after confirmed Send. |
| Final routine/recovery regression block | **74 passed in 26.44s**, exit 0, after correcting that synthetic frame and adding the paired no-change/no-routine/no-repeat case. |
| Ruff | Not available in the existing environment; not claimed as passed |

The initial focused run found two broken new fixtures (startup-frame interception and instant-command routing); both were corrected without changing production behavior to satisfy them. Review also added coverage for confirmed actions without `done`, reused frames and stop during an active frame wait.

Private raw logs remain under `L:\PROJETOS\skydiver-airglide-execution\phase3`; no personal logs are committed. Existing voice work is in a different worktree and is not included in this PR; SHA-256 comparison confirmed all seven protected files unchanged.

Run from `L:\PROJETOS\skydiver-airglide-phase2` with `TEMP`, `TMP`, and `CARGO_TARGET_DIR` on `L:` and `FREEFALL_WINDOWS_E2E=0`:

```powershell
$env:FREEFALL_WINDOWS_E2E = "0"
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "$PWD\src"

# 1. Focused Phase 3 recovery + existing recovery/safety regression block
python -B -m pytest -o addopts= -q -p no:cacheprovider `
  tests/test_airglide_phase3_recovery.py `
  tests/test_background_recovery.py `
  tests/test_stream_repeats.py `
  tests/test_stop_before_send.py `
  tests/test_refused_retry_asks_again.py `
  tests/test_refused_turns_stop.py `
  tests/test_cli_stops_on_refusal.py `
  tests/test_planner_repeats.py `
  tests/test_server.py `
  tests/test_elements.py `
  tests/test_gate_focus_holds.py `
  tests/test_gate_bypasses.py `
  tests/test_windows_p08_untrusted_content.py `
  tests/test_settle_race.py `
  tests/test_routines.py

# 2. Full Python suite (per README/AGENTS)
python -B -m pytest -q -p no:cacheprovider

# 3. Offline locked Rust workspace tests (per README/AGENTS)
cargo test --locked --manifest-path clients/Cargo.toml --workspace
```

To verify baseline regression prior to the patch, load `loop.py` and `dispatch.py` from `5f24819` (without modifying the worktree checkout) and run `tests/test_airglide_phase3_recovery.py`: the gap tests for unbounded `stale_target`, unapproved pixel/focus target swap, confirmed-action settle/low-`step_done` retry, unknown post-dispatch timeout outcome, and stop/deadline during interrupt/stale-wait are designed to fail on `5f24819` and pass with this patch.

## Limitations

- Tests exercise the Python brain/dispatcher/session layers with fake backends and loopback WebSockets only; real Win32 input injection, screen capture, microphone, and live model providers were not invoked.
- Client-side `stale_target` emission and Windows consent overlay keyboard/focus guards remain on the Rust side and belong to Phase 4.
- Brain-side refusals (e.g., global shortcuts in Background mode or over-long `type` lines in Windows Drive) never reach the client or OS; they preserve the existing `REFUSED_TURNS_LIMIT = 3` and `MAX_RECOVERIES` caps without waiting for a new client frame, while every permitted client recovery (`stale_target` and `RECOVERY_HINTS`) now requires a genuinely fresh (non-reused) observation via `_wait_fresh_frame`.
- `tests/test_background_recovery.py` and `tests/test_refused_retry_asks_again.py` were updated solely so their fake clients emit a fresh frame after permitted pre-post refusals (`no_target_app`, `open_not_found`, `background_focus`, `element_disabled`); no assertions were weakened.
- Confirmed single-line typing without a line break (e.g., typing into a password field in `tests/test_routines.py`) stays outside `_settle()`'s no-change halt so `step_done` can still verify completion; confirmed clicks, presses, shortcuts, and multiline typing halt as `unverified` on no-change unless `early_done` verifies completion.

## Phase 4 handoff

- Do not merge Phase 3 without integrator test validation, review, and explicit authorization.
- Phase 4 (`docs/AIRGLIDE-ADOPTION-PLAN.md` — consent regression audit) should audit `clients/windows/src/consent_ui.rs`, `clients/windows/src/win/overlay/pill.rs`, and `tests/test_confirm_typeahead.py` for target/window change between review and execution, held Enter/Space before card open, stolen focus, synthetic self-approval, and repeated denied actions, starting with unit/fake tests and keeping voice files untouched.

## Integration checkpoint

- Branch: `feat/airglide-phase3`, based on `5f248193ddb345888826a7a4cf2cd1e7ef5c984b`.
- PR #41 also edits `brain/loop.py`, for provider retries **before** any command is dispatched. It is not included here. Rebase and re-run recovery/model tests if #41 lands first; do not resolve overlapping retry logic by blindly choosing one side.
- Keep microphone, tray, talk-window, reader and packaging code outside this change. Do not merge without explicit authorization.
- The local worktree name still ends in `phase2`; the branch and scope are Phase 3.

### Final review regression: multiple actions in one turn

A confirmed send/pay/delete followed by safe single-line typing previously overwrote the last-confirmed marker. The pending confirmed command now survives later safe mutations until settle/turn completion. Plain confirmed single-line typing alone retains the existing routines behavior. All three new cases failed on initial Phase 3 commit `5e93292` (**3 failed, 34 deselected in 3.36s**) and pass in the final focused block above.

The full-suite process ran at `5e93292` and found the routine-recording fixture failure above. The final production delta passed the 211-case focused block; the subsequent fixture-only correction and paired regression passed the 74-case block. The full suite was not rerun locally after those changes; no all-green full-suite claim is made. Windows/MSI CI on the final head remains a required integration gate. The PR remains draft pending that result. No real hardware control was used.

### Routine recording fixture review

The recording success scenario now emits an actual changed synthetic JPEG after the confirmed Send, retaining every original assertion that approvals are not stored and denied replay posts nothing. A paired unchanged-screen test asserts `unverified`, no saved routine, one planner call and one Send. Production safety was not weakened to satisfy the old fixture.
