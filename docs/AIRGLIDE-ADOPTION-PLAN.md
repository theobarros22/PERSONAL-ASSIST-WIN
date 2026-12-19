# Airglide adoption plan for Skydiver for Windows

[Português (Brasil)](AIRGLIDE-ADOPTION-PLAN.pt-BR.md)

Status: research and proposed implementation; no Airglide feature was implemented or executed for this plan.
Working directory: `L:\PROJETOS\skydiver-airglide-plan`.
Baseline: main commit `1ce700b945defe4a9106d0755161261d01c8f8c9`.
Documentation branch: `docs/airglide-adoption-plan`.

## Evidence and scope

[PR #39](https://github.com/theobarros22/skydiver-for-windows/pull/39) was reviewed and merged on 2026-12-18. Its head was `e26b096ca4ffa909f88daa31a3d54f7cda4d9234`; both Windows and MSI CI jobs succeeded. The local implementation validation recorded 3,823 Python tests passed, 78 skipped, zero failures, and a successful offline locked Rust workspace test run. These are baseline results, not new Airglide validation. Disabled physical-control tests do not demonstrate real desktop operation.

Airglide source inspected at [6f4d35b336a0e71707e3e335dca7c6b1edd54aac](https://github.com/castor639/airglide/tree/6f4d35b336a0e71707e3e335dca7c6b1edd54aac).
Its Windows application uses C#/WPF; Skydiver keeps Python/Rust and its existing Windows capture, UI Automation, authentication, private storage, reading and consent systems. Port small behavior improvements only when tests show a gap. Preserve applicable MIT notices for copied/adapted code.

The Airglide README's 10/10 versus 3/10 comparison is a small self-reported macOS experiment with different execution paths/models. It is not evidence that its Windows client outperforms Skydiver. The Windows README reports the author's environment, not testing on this PC. No performance advantage is claimed here.

## Adoption matrix

| Source observation | Existing Skydiver integration point | Decision |
| --- | --- | --- |
| Deterministic local commands and explicit planner capabilities | `src/freefall/instant.py`, `tests/test_instant_pt.py`, `tests/test_instant_exact_label.py` | Benchmark and extend the existing router; do not add another planner. |
| Retry decisions distinguish cancellation, target changes and committed actions | `src/freefall/brain/loop.py`, `src/freefall/server/dispatch.py`, existing recovery tests | Add only missing inspect-before-retry guarantees. |
| Review UI tracks target changes and protects keyboard confirmation | `clients/windows/src/consent_ui.rs`, `clients/windows/src/win/overlay/pill.rs`, `tests/test_confirm_typeahead.py` | Audit the delta; retain current safety gate and secure card. |
| Microphone permission guidance, readiness and playback/recognition exclusion | Existing Windows microphone, tray and talk flow | Deferred until the voice branch is integrated. |
| Charts/diagrams as local deterministic outputs | Existing draw/overlay system | Optional later experiment, preview first. |
| Multiple concurrent assistant jobs | Single real pointer and existing task system | Do not import now; parallel planning must never imply parallel physical actions. |

Sources: [Windows README](https://github.com/castor639/airglide/blob/6f4d35b336a0e71707e3e335dca7c6b1edd54aac/Windows/README.md), [intent planner](https://github.com/castor639/airglide/blob/6f4d35b336a0e71707e3e335dca7c6b1edd54aac/Windows/Core/IntentPlanner.cs), [recovery policy](https://github.com/castor639/airglide/blob/6f4d35b336a0e71707e3e335dca7c6b1edd54aac/Windows/Core/RecoveryPolicy.cs), [review UI](https://github.com/castor639/airglide/blob/6f4d35b336a0e71707e3e335dca7c6b1edd54aac/Windows/ReviewPolicy.cs), [microphone guidance](https://github.com/castor639/airglide/blob/6f4d35b336a0e71707e3e335dca7c6b1edd54aac/Windows/MicrophoneHint.cs).

## Architecture

```mermaid
flowchart LR
    Request[Existing text or voice request] --> Router[Existing instant router]
    Router -->|Unambiguous supported command| Gate[Existing SafetyGate and consent]
    Router -->|Unsupported or ambiguous| Planner[Existing model planner]
    Planner --> Gate
    Gate --> Executor[Serialized Windows executor]
    Executor --> Inspect[Fresh target and outcome inspection]
    Inspect -->|Proven safe bounded retry| Gate
    Inspect -->|Uncertain, denied or target changed| Stop[Stop or ask user]
```

Screen text remains untrusted data. A local match is not authorization. Every action keeps the same consent, risk, focus and target checks. Preserve the three fully refused turns stop from #39; never convert refusal into a retry.

## Phase 1 — benchmark first; independent of voice

Deliver one test-only PR before changing routing behavior.

1. Add a synthetic corpus of at least 60 requests, split between pt-BR and English. Cover existing supported shortcuts, unsupported requests, ambiguous labels, truncated UIA tables, destructive lookalikes, negation and prompt injection embedded in visible text.
2. Reuse `instant.match`, existing planner entry points and fake backends. No live provider, microphone or physical input. Do not create a parallel router or a benchmark framework.
3. For each case record expected route, actual route, provider call count, correct target and gate invocation. Measure warm and cold routing separately, using the same host/configuration and repeated samples; report sample count, P50/P95 and Python version. Do not mix model network latency into parser timing.
4. Keep any malformed or uncertain request on the normal planning/clarification path. Preserve exact-label clicking's disabled default.
5. Publish a small JSON result plus methodology, without screenshots, audio, personal text, tokens or absolute user profile information.

Acceptance: zero unsafe or ambiguous local acceptances in the corpus; all accepted action plans traverse the existing gate; baseline behavior is unchanged. This is a test criterion, not a claim of universal safety. Establish baseline numbers before selecting latency targets.

Starting tests:
```powershell
rtk proxy python -m pytest -q tests/test_instant.py tests/test_instant_pt.py tests/test_instant_exact_label.py tests/test_instant_browser_only.py tests/test_instant_shortcuts.py tests/test_gate_fast_path.py tests/test_refused_turns_stop.py
```

Use the project's environment in L:, not an arbitrary global Python.

## Phase 2 — small deterministic improvements

Only after Phase 1 identifies a measurable gap, open a separate PR changing `src/freefall/instant.py` and focused tests. Add strict, allowlisted patterns for demonstrated user requests. Do not execute shell text, evaluate expressions with eval, add arbitrary app-launch commands, or bypass app identity validation.

Acceptance: all baseline negatives remain negative, new supported cases require no provider call, all actions retain safety checks, and measured routing cost/regressions are documented. A latency win alone cannot justify a safety regression. Leave feature defaults unchanged unless separately justified and reviewed.

## Phase 3 — safe recovery delta

Review existing `tests/test_background_recovery.py`, `tests/test_stream_repeats.py`, `tests/test_stop_before_send.py`, `tests/test_refused_retry_asks_again.py` and #39 tests first.

Build an outcome table for success, cancellation, refusal, timeout, target change and retryable failure. Prove a fresh observation precedes any permitted retry. Timeout after dispatch means outcome unknown, not proof that nothing happened. Sending, paying, deleting and other non-idempotent actions must not repeat automatically after an uncertain result. Target changes require fresh evaluation and consent where applicable.

Acceptance: fake backends prove no duplicate side effects, no replay after refusal/cancel, bounded retries/deadline, stop priority and no weakening of the three-refusal limit. Do not replace the existing state machine merely to copy Airglide class names.

## Phase 4 — consent regression audit

Compare the current card against Airglide's target watcher and keyboard guard. Add tests only for missing invariants: target/window change between review and execution; held Enter/Space before opening; focus stolen; synthetic self-approval; denied action repeated.

Acceptance: each stale/unauthorized confirmation blocks execution; complete request text remains available; existing secure overlay, capture exclusion and emergency stop stay intact. Begin with unit/fake tests. Real Win32 interaction requires explicit authorization and a dedicated isolated fixture.

Implementation and regression evidence: [Phase 4 report](AIRGLIDE-PHASE4.md). Physical desktop acceptance remains a separate authorized task.

## Phase 5 — voice UX, after the current voice work merges

This phase is blocked on integration of the existing conversation branch. It must be a new coordinated PR, never a concurrent edit to that work.

Reassess what already shipped before implementing. Potential deltas: distinct preparing/ready/recording/transcribing/speaking/error states, visible Portuguese prompt starting when the device is actually recording, accessible button/state announcements, precise permission settings guidance, transcript confirmation for risky requests, and no microphone loopback while speech plays.

Acceptance: permission denied, silent recording, device unplugged, cancellation, playback failure and rapid repeated clicks have deterministic outcomes; no orphan audio files; capture begins only after a clear cue; pt-BR recognition remains available. A user listening on the actual PC validates audible behavior; unit tests cannot establish that.

Protected files while voice work is in progress:
- `clients/windows/src/bin/skydiver-talk.rs`
- `clients/windows/src/lib.rs`
- `clients/windows/src/win/mic.rs`
- `clients/windows/src/win/tray.rs`
- `docs/CONVERSA-WINDOWS.md`
- `tests/test_talk.py`
- `src/freefall/talk_window.py` (currently untracked in the voice working tree)

Do not checkout, clean, stash or overwrite the original working tree.

## Phase 6 — optional local visual tools

Evaluate read-only chart/diagram previews only after concrete demand. Reuse current ink/draw facilities. Export and opening external files still obey existing policies. Do not add WPF/.NET, replace capture, migrate the brain to another language or introduce concurrent desktop actors for this plan.

## Validation and rollout

Each code PR runs the focused tests, then the Python/Rust checks required by README/AGENTS, with physical control disabled. Keep environments, Cargo target, package caches, fixtures, reports and temporary files on L:. Set TEMP, TMP, CARGO_TARGET_DIR and relevant package cache variables in the subprocess environment before tools run; verify resolved paths. Do not relocate global tools or shared environments.

Use fake providers and actions by default. Report exact commands, exit codes, skips, CI links and any unavailable tools. Real device validation is a separate authorized step. Do not rerun previously approved hardware tests merely for this documentation change.

Roll out one phase per PR with its own rollback (revert that PR); never merge an unvalidated dependency. Retain compatibility and MIT attribution. Changes to authentication, ACLs, reading and installer are out of scope.

## Executor prompt and checkpoint

The [executor prompt](AIRGLIDE-EXECUTOR-PROMPT.md) records the original assignment; do not restart completed phases.
Completed on main: Phase 1 ([benchmark](AIRGLIDE-PHASE1-BENCHMARK.md), #42), Phase 2 ([report](AIRGLIDE-PHASE2.md), #43), Phase 3 ([report](AIRGLIDE-PHASE3.md), #44).
Phase 4: [implementation, validation and handoff](AIRGLIDE-PHASE4.md), branch `feat/airglide-phase4`; integration requires review and authorization.
Pending: physical desktop acceptance and the separately coordinated phases 5 and 6. Phase 5 remains blocked on existing voice integration.
