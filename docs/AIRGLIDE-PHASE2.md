# Airglide Phase 2 — Portuguese browser shortcuts

## Scope and implementation

Based on main `d01d6a22a3f4c006a9564042b09d1edd3b6eea67`.
The only production change extends four existing expressions in `instant.py`:
`guia` is accepted alongside `aba` for new/next/previous tab, and a bare
`guia` is rejected as an application name. Existing command generation,
browser checks, session safety gate and refusal limit are reused unchanged.
No dependencies, shell execution, protocol changes or voice changes.

This is a synthetic, reproducible routing gap, not a field usage study.
Four new positive session cases avoid one planner invocation each. Five
negative session cases retain planner routing. All four positive cases
verify gate invocation and the expected keyboard command through fake clients.
Exact-label clicking remains disabled by default.

## Independent agent and review

Antigravity successfully read the repository using an independent embedded
server (`--no-server`) and scoped read/write permissions. This avoids the
previous blocked execution path; the exact original cause is unconfirmed.
It wrote the patch and tests, then reached its 300-second print deadline.
The integrator reviewed and tested the delivered files independently.
No unrestricted permission flag or global configuration change was used.

Correctness review: the changes reuse anchored grammar and existing guards;
negations, compound requests and unsupported browser contexts are tested.
Ponytail review: no new abstraction or dependency to remove. Graphify updated
locally without LLM; generated output is excluded from Git.

## Reproducible evidence on Windows

- Baseline module from `git show HEAD:src/freefall/instant.py`, loaded only
  in memory before pytest: **16 failed, 21 passed** in the 37 new tests.
  Failures include all nine positive phrase variants, two bare-guide
  false positives and five session cases. No worktree checkout was changed.
- Patched commands + Phase 1/2 tests: **306 passed, 4 skipped** (5.36 s).
- Browser-only, shortcuts, exact-label, gate and refusal regression block:
  **407 passed** (36.71 s).
- Original 76-case session benchmark: **76/76**, 38 fake provider calls,
  zero unexpected local routes, zero gate bypasses on both versions.
- Baseline routing microseconds: cold P50 25.0 / P95 74.7; warm 22.1 / 38.8.
  Patched: cold 11.2 / 42.4; warm 9.7 / 16.6. Cold n=760, warm n=2280.
  Runs were sequential on a busy PC, not randomized: these timings do not
  establish a speedup. The reliable improvement is eliminated planner calls
  for the four newly supported synthetic session requests.
- Full Python suite started before the patch was written: **3930 passed,
  78 skipped**, exit 0 (595.27 s). It validates the unchanged base environment,
  not a complete post-patch run; post-patch coverage is the two focused blocks
  above, including all 37 new tests. CI must validate the full patched tree.
- Rust workspace on the final tree: **372 passed, 1 ignored**, exit 0.
  The ignored test is an existing timing-sensitive test; no Rust was changed.
- Seven dirty/untracked voice files in the original worktree retained identical
  SHA-256 hashes. All project outputs, temporary files and builds stayed on L:.

## Run focused validation

In an isolated checkout, set `PYTHONPATH` to that checkout's `src`, point
`TEMP`, `TMP` and `CARGO_TARGET_DIR` to L:, and keep
`FREEFALL_WINDOWS_E2E=0`. Use the existing project Python environment:

```powershell
python -B -m pytest -o addopts= -q -p no:cacheprovider tests/test_airglide_phase2.py tests/test_airglide_phase1_bench.py tests/test_instant.py tests/test_instant_pt.py
python -B -m pytest -o addopts= -q -p no:cacheprovider tests/test_instant_browser_only.py tests/test_instant_shortcuts.py tests/test_instant_exact_label.py tests/test_gate_fast_path.py tests/test_gate_bypasses.py tests/test_refused_turns_stop.py tests/test_refused_retry_asks_again.py
python -B tests/test_airglide_phase1_bench.py --out L:\validation\airglide-phase2.json --fail-on-error
# From clients/:
cargo test --workspace --quiet
```

## Boundaries and next agent

No physical control, live provider, microphone or capture was exercised.
No installation was changed. Voice conversation work remains in its own
worktree. Do not interpret this PR as hardware acceptance or deployment.
Phases 3 and later remain separate tasks under AIRGLIDE-ADOPTION-PLAN.md.
Do not merge this Phase 2 PR without explicit authorization.

## Resumo em português

A etapa 2 acrescenta o sinônimo brasileiro “guia” aos atalhos existentes e
impede abrir “guia” como se fosse um aplicativo. A implementação mantém as
barreiras de segurança e não altera a conversa por voz. Os testes novos
reproduzem falhas na base e passam com o patch, sem controlar dispositivos.
