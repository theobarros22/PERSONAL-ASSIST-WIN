**English** · [Português (Brasil)](VISAO-E-ROTINAS.pt-BR.md)

# Vision, voice, and routines on Windows

Baseline observed on 16/12/2026 · `2112113` · [Parity contract](PARIDADE.md) · [Windows cases](CASOS-WINDOWS.md)

**V1 implemented in Live.** After an action, [check](../src/freefall/live/agent.py#L633) needs an image received more than 150 ms after the command returns. If none qualifies within the 1.2 s wait, it reports an inconclusive result without calling the verifier or repeating the action. In the offline probe, expect `check.1.model_received = []` and no answer for 1.0 s, then `check.2.model_received = [2]` and `yes` for 2.3 s. The table records the original baseline.

**Frame origin.** With `capture.origin`, the client sends `generation` and `reused` alongside the sequence. A fresh read may have identical pixels. If any window in a composite comes from cache, the generation stays the same and the image cannot confirm an action. The engine waits for matching metadata before releasing pixels and discounts known capture-to-send time. Older clients remain compatible without proof of origin. OS buffering, transport delays and switching away and back between observations remain limitations.

**V2 window guard.** For private sessions the Windows AX query re-enumerates visible windows of the bound process and maps the visible parts to pixels of the last crop. Empty or invalid lists revoke that resolution. The guard holds frames until valid confirmation. After 2 s the run is permanently blocked even without new frames. Expect true, false, true in the probe. The extra guard is installed by the private benchmark in `bench_live.py`. Native capture still enforces the mask. Enumeration may change between queries. A real minimization with no new query or frame remains unverified.

**A2 in the Live resolver.** The [accessibility tier](../src/freefall/live/resolve.py) now compares Windows UI Automation roles (`button`, `field`) as well as macOS `AX*` roles, folds case and accents, and understands Portuguese role words and ordinals (`campo`, `botão`, `segundo`, `último`). An element whose whole name is what the user said wins, ignoring only filler words ("aperte o botão Voltar" → "Voltar") and shortcut hints ("Negrito (Ctrl+B)"). The resolver refuses, and neither the chooser nor the grounder may guess, when two enabled elements share the name, when the only match is disabled, or when only a longer command label matches ("Salvar como" for "Salvar", "Enviar cópia" for "Enviar"). The Live model receives the reason and is told to ask the user. On the 96 labelled requests of the 32 real Windows 11 trees in [`real_ui_trees.json`](../benchmarks/fixtures/real_ui_trees.json), first-action accuracy of this tier went from 59.4% (33 wrong clicks) to 95.8% (3 wrong clicks, 1 refusal of an expected click): `PYTHONPATH=src python benchmarks/resolver_first_action.py`. A list column header now wins over the cells of its own column that repeat its name (one button, two or more cells with the same automation id right below it, inside its width): "click Tamanho" in Explorer clicks the header instead of refusing a tie, raising the score to 96.9% (0 refusals of an expected click, wrong clicks unchanged at 3). Any other tie is still refused. The remaining wrong clicks are deliberate: a field is a valid target for this tier (the dataset counts it as non-clickable for the instant click) and an automation id ("File" on the "Arquivo" menu) still matches. Offline and synthetic: no capture, model or input. Revalidating window and element before the next step is unchanged.

The measurements are local and synthetic. The probe does not capture the desktop, contact providers or inject input.

## Repeat before changing the product

With the environment from [README](../README.md) ready, run from the root in PowerShell. The first tool describes the current behavior, including defects. Exit 0 means the diagnosis finished. The second also requires equality between the pixels produced by the two paths.

```powershell
$env:PYTHONPATH = "$PWD\src"
$env:FREEFALL_WINDOWS_E2E = "0"
& .\.venv\Scripts\python.exe scripts\probe_windows.py
if ($LASTEXITCODE) { throw "Falha no ensaio Python" }
New-Item -ItemType Directory -Force .scratch | Out-Null
rustc --edition=2021 -O -A dead_code scripts\ensaio_video.rs -o .scratch\ensaio_video.exe
if ($LASTEXITCODE) { throw "Falha na compilação" }
& .\.scratch\ensaio_video.exe
if ($LASTEXITCODE) { throw "Falha no ensaio de pixels" }
```

### Findings and expected results

| Case | Observed result in [probe_windows.py](../scripts/probe_windows.py) | Acceptance criterion |
| --- | --- | --- |
| V1 · [Visual verification](../src/freefall/live/agent.py#L633) | Action at 2,0 s. After a simulated wait with no new image, the evaluator received the 1,0 s frame. The positive control received the 2,3 s one. The mock evaluator always answers yes. | In the first case, zero evaluations and an inconclusive result. In the second, evaluate only the subsequent frame. Cover command recognition delay, target switch, and interruption. |
| V2 · [Authorized window](../src/freefall/privacy.py#L105) | Same synthetic 128 × 80 JPEG. The filter allowed it, received an empty window list, and allowed it again. After relearning the region it also allowed it. | Expect true, false, true. Invalidate only the affected geometry, hold until confirmation, and block after the deadline. Test other dimensions, minimization, and restoration. The trial isolates the filter used in [bench_live.py](../src/freefall/bench_live.py#L504). It does not demonstrate real exposure in native capture. |
| A1 · [Live batch](../src/freefall/live/agent.py#L567) | For 12 and 13 requests, the mock dispatcher received 12 and both returned success. | Validate the entire batch before the first action. Accept 12, reject 13 with zero dispatches and an explicit error. Test multiline text, list, cancellation, and redelivery. Check drawing separately. |
| A2 · [Portuguese label](../src/freefall/live/resolve.py#L155) | Only “Salvar como” exists. Both “Salvar” and “Salvar como” returned that button. | Accept the exact target. Ask for clarification on substitution, tie, or disabled control. Test “Enviar” and “Enviar cópia”, letter case, accents, list order, and overlaid panel. The next step needs to revalidate the window and element. |
| R1 · [Routine](../src/freefall/server/routines.py#L73) | The last step with authorization and `skipped=True` ended in `done`, just like the normal control. The dispatcher response was simulated. | Interrupt, preserve the last confirmed point, and do not count the skipped step. Repeat with an interruption between two steps and verify zero subsequent sends. |
| W1 · [Local path](../src/freefall/open_links.py#L29) | Link validation rejected an absolute path with a drive letter. | Separate drive paths from URL schemes in classification and validation. Preserve destination restrictions, require confirmation for sensitive effects, and test both slashes, drive-relative paths, and an unknown protocol. |

## Screen video · P03, P06, P09, and P10

[Rust prototype](../scripts/ensaio_video.rs) versus [current resizing](../clients/windows/src/frame.rs#L133). Deterministic BGRA pixels, optimized compilation, two warm-up rounds, and 30 samples per method in alternating order. Input copy excluded from the timer. Byte-by-byte comparison at 2 × 2, 38 × 14, and 3840 × 2160. Identical outputs across all measured pairs.

| 3840 × 2160 → 1920 × 1080 | Median | p95 |
| --- | ---: | ---: |
| Current resizing | 45,6176 ms | 103,3344 ms |
| Per-channel integer average in 2 × 2 blocks | 9,1092 ms | 25,5538 ms |

In the repeat run with the files on this branch, the median went from 52,1542 to 11,7577 ms and p95 from 128,3666 to 30,5899 ms. Both rounds indicate a 4,4 to 5 times gain **in the downscaling step alone**. Other tests were running in parallel during the first round. Capture, JPEG, transmission, the model, and the application response were outside the measurement. Repeat on an idle machine and measure end to end. Preserve the general path for odd dimensions, different scales, or small images. Test transparency and edges. The [client](../clients/core/src/runner.rs) has its own update cadence. This measurement does not allow inferring FPS.

**Two different decisions on the same pixels.** At 1920 × 1080, 100 ms after a black screen, the [change filter](../src/freefall/capture/gate.py#L43) ignored 32 and 64 px white squares (0,1259 and 0,5040) and accepted the 128 px one (2,0144). Live's `diff_box` function located **all three**. Neither indicated a change on the static control. Test progress text, cursor, JPEG noise, and dark theme before changing the global threshold. Reuse the local calculation where appropriate.

### Proposed implementation queue

Each row is an independent PR or a short series. V1 is complete within the limits above. A1 is complete: `act` and `draw` refuse a batch over 12 lines as a whole, with zero dispatches and an explicit error. W1 classification is complete: a drive letter (`C:\x`, `C:/x`, `D:file`) is a local path, not a URL scheme, in Python and in the Rust brain; the Windows client still has no launcher for apps, folders or files. Row 2, pump failures: when the audio, frame or event task of [LiveAgent](../src/freefall/live/agent.py) ends on its own (a provider socket error, an event stream that stops without `closed`), Live ends once, with `live.state` `on: false` and the reason in `error` and `last_error`, the running tool calls are cancelled and a tool call that arrives afterwards never runs. Before, Live stayed on, deaf, blind or unable to act, with no error recorded. Separating silence from an unavailable transcription is still open. Do not mix tray client or L1 reader changes with these trials.

| Order | Change | Test that decides delivery |
| --- | --- | --- |
| 1 · P03/P09 | V1 and then V2. Separate a newly captured image from a cached image in [capture.rs](../clients/windows/src/win/capture.rs). Propagate capture source and generation through to verification. | An old frame resent with a new sequence remains ineligible. A static screen with healthy capture does not trigger a failure. When losing the window, suspend the session and report the reason. |
| 2 · P07/P08 | A1, A2, and R1 in isolated changes. Handle failures in the audio, video, and event tasks in [LiveAgent](../src/freefall/live/agent.py#L277). | Simulate a failure in each task, normal shutdown, and concurrent cancellation. One transition to off, empty queue, and no late actions. Separate silence from transcription unavailability. |
| 3 · P03/P10 | Integrate exact downscaling by two after proving equality. Then measure per-cycle reuse of each window's image and of the JPEG buffer. | Verify window identity, keep gaps between regions black, compare bytes and p95. Confirm memory consumption and time between acquisition and response. |
| 4 · P05/P10 | Measure 16 versus 64 **coordinate mappings** in [session.rs](../clients/core/src/session.rs#L60). Store metadata with generation and expiration, without storing additional images. | Slow response after 17 and 65 frames. A change in monitor, DPI, window, focus, or process invalidates the target. Require a new observation before acting. Raising the limit alone increases the risk of using stale geometry. |
| 5 · P06/P11 | Teach by demonstration. Record only authorized events, convert targets into editable labels and parameters, show a preview in Portuguese, and ask for confirmation to save. | Example in a mock editor — open export, choose a profile, and track progress. Exclude secrets and protected fields before persisting. No raw gesture when there is no stable target. Allow deleting and canceling. |
| 6 · P11 | Resume routines by plan version, target, and mode. Record a pending state before sending. Advance after confirmation and verify the effect before completing. Scheduling is deferred for later. | Crash before/after sending and after confirmation. If the response is lost, require human review. Never repeat an uncertain export or send. Without an authorized session, when the PC is locked, or if the routine changed, do not execute. |
| 7 · P05/P12 | W1 and structured page reading. Use Windows accessibility first. Optional integration with an isolated browser only with consent, in initial read-only mode. | Read a test lesson with correct headings and order, ignore protected fields, stop when switching tabs. No automatic opening of the personal browser. Preserve offline L1. |
| 8 · P02/P10 | Optional fallback provider only before the first output and for transient failures. Revalidate sharing authorization, destination, and budget. | Simulate unavailability, partial response, and authentication error. Only the first situation may switch providers. Display measured, estimated, and unknown costs separately. |

**Already in the codebase.** Monitor geometry updates on every cycle, waiting for a new element table, deduplication by call identifier, row-based composition, and write blocking for notes. Preserve these. For deduplication, repeat the same identifier during and after a call, then emit the same content with another identifier. Expect one effect in the first group and a new effect only for the new intent.

**How to measure progress.** Count success from the independent final state of the mock application. Record separately commands issued, confirmed, skipped, duplicate effects, time to first success, p50/p95, and cost per truly completed task. Run at least 30 pairs under comparable load. A fast execution on the wrong target counts as an error.

<a id="prompt-para-o-agente-executor"></a>

## Prompt for the executor agent

> Validate V2 in an authorized fixture window, including minimization, restoration, multiple displays and scaling changes. Check whether a final query arrives when capture stops. Do not inject input. Record limitations before expanding coverage.
