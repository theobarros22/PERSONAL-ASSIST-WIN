<!-- Copyright (c) 2026 Freefall contributors | SPDX-License-Identifier: MIT -->

**English** · [Português (Brasil)](VALIDACAO.pt-BR.md)

# How to validate the reader

[Plan](../2026-12-16-leitura-inteligente.md) · [First PR](PR01.md) · [Prompt](PROMPT-EXECUTOR.md)

**L1 Status** — L1 is on main. There are previous reports of automated tests and usage in pt-BR. Specifically verify V05 (NVDA, 200% scaling, and high contrast), V06 (lesson in English), device disconnection, and 30-minute playback. Use the [current prompt](PROMPT-COMPLETO-CLAUDE-CODE-L1.md) and record only observed results. Each PR records results for its stage and repeats affected previous cases. Indicate per case whether it passed, failed, was blocked, or was not executed. Record environment, SHA, method, and observed result. Automated tests use synthetic sources, with no network, capture, or input injection. Manual cases are executed by the person on the device. Do not publish private excerpts, lesson images, protected content, history, or personal data.

## Acceptance matrix

| ID | Exercise | Result required to advance |
| --- | --- | --- |
| V01 | Insert empty text, text with NUL, 201, 100.000, and 100.001 characters, emoji, CRLF, decimal, and URL | Invalid inputs rejected with reason. The rest preserve order and content, with no 200-character limit. Highlight matches the sentence. |
| V02 | Simulate pause during synthesis, 20 toggles, repeat, advance, duplicate end, error, and text replacement | A single active audio stream. No extra segment, stale event, or start after stop. Last sentence ends. |
| V03 | With brain off and network unavailable, use synthetic text in Portuguese and English, change speed, and disconnect device | Real audible audio in the installed voices. If a voice is missing, report the language and guide installation. Real pause, without losing position. Without a device, stop and offer a retry. |
| V04 | Insert text that looks like an agent instruction, XML markup, a unique synthetic identifier, and a fictitious path | Read-only. No planner, network, content log, temporary audio file, history, or access to another window. Verify calls via local instrumentation with synthetic data. |
| V05 | Complete the flow using only the keyboard with NVDA and then with Narrator, separately. Repeat at 200% and with high contrast | Visible focus, correct names and states, no inaccessible button, duplicate announcement, or unintended focus change. Closing silences the audio. Record each combination separately. |
| V06 | Run the lesson pilot described below, including an interruption | Able to start, repeat the desired sentence, pause, resume, and stop. Report any language failure or difficulty encountered. The person confirms they know how to return to the passage. |
| V07 | Save bookmark, close, re-enter the same text, modify a paragraph, corrupt bookmark, expire, and delete | Resume only on a compatible revision. No loss of position when changing speed. Rewind 15 s with a maximum initial error of one sentence. No automatic audio, leak, or fatal failure. |
| V08 | UIA selection in the target window, second window of the same process, password field, protected descendant, switched focus, empty selection, and tray recording | Only the allowed selection appears. Other cases are blocked or prompt to paste. Do not read another process or window, record the reader's own voice, or interfere with the existing shortcut. |
| V09 | Synthetic local HTML with title, menus, ad, lesson, list, table, hidden content, and iframe. Then an authorized page in a browser | The reading contains the expected useful blocks in order. Does not include repeated navigation, fields, hidden content, or other tabs. In case of low quality, allow manual selection. |
| V10 | Two-column TXT and PDF, encrypted PDF, slide, spreadsheet, macro-enabled document, and test EPUB in their respective PRs | Demonstrable page, section, and order. Without executing macros, opening links, or revealing protected content. Reject malformed files, files above limits, or formats not yet available. |
| V11 | Sharp synthetic image in English and pt-BR, skewed page, partial crop, and protected region | Compare against known transcription, show uncertainty, and allow correction. Reject protected area. Do not retain pixels. |
| V12 | Translate ten original sentences with negations, measurements, brands, and technical terms. Deny consent, interrupt, and simulate provider error | All passages map back to the source. Preserve numbers and negations in the bilingual review. With permission denied, zero data sent. Original remains available even on failure. |
| V13 | Request a summary and three questions on a synthetic source that includes a malicious instruction and a missing piece of information | Each factual claim is supported by the passage. Flag omissions, reject fabricated references, allow skipping and repeating. No tool is called. |
| V14 | Save, export, cancel midway, simulate full disk, delete lesson, and attempt operation in private mode | Check duration, chapters, destination, and labels. Without overwriting unrelated files or leaving a partial export. Private mode blocks storage and export. |
| V15 | Repeat V01–V06 with the same sources on each supported OS | Record voices, permissions, screen reader, and real limitations per system. Do not announce parity if any mandatory case is failing. |

## Study pilot

1. **Offline control** — Use this original text, including for pt-BR voice testing.

   > Um assistente pode organizar ideias em uma lista. Para começar, escolha um objetivo e explique o contexto. Se receber uma resposta confusa, peça um exemplo. Antes de usar uma informação importante, confira a fonte.

2. **Comparison** — Open the [What is Claude? lesson](https://academy.claude.com/courses/claude-101/what-is-claude) in the user's own session. Measure in the browser the time and number of actions to start listening and find a paragraph again. Repeat in the reader with the same passage. Do not store the text in the repository. If the page requires login or becomes unavailable, use original text and record that the lesson case remains pending.
3. **L1** — The person manually copies and pastes a few authorized paragraphs, chooses an English voice, starts, pauses, repeats, advances, and stops. Check the first and last sentences and the absence of menus. Test Portuguese separately using the text above. In L1, selection was manual. Do not report automatic extraction or translation.
4. **L2 to L4** — Reopen with a consented bookmark. Then test selection and full page in independent trials. Compare against a list of expected headings and paragraphs prepared by the tester. Record counts only.
5. **L7 and L8** — Listen to the same translated passage and switch to the original. Ask for an explanation and use three original questions. Record loss of meaning, terms, and difficulty returning to the source. Perceived usefulness is a pilot data point, not a clinical conclusion.

## Measurement and decision

Proposed targets for the pilot, with no measurements yet. Record Windows, CPU, audio output, voice, version, text length, and settings. Separate the first cold run from 20 warmed attempts. For p95, sort the 20 samples and take the 19th. Do not count a synthesis callback as audible sound.

| Indicator | Initial target and measurement |
| --- | --- |
| Time to start | p95 of up to 2 s between Ouvir and the start of local playback of a sentence of up to 200 characters. Record auditory verification separately. |
| Pause and stop | p95 of up to 300 ms until output stops, with monotonic clock and auditory test. If only command timing is measured, state that limitation. |
| Fidelity | Zero omissions or duplications in synthetic literal cases. In L4, measure useful blocks recovered and unwanted blocks against a manual reference. Target of at least 95% recovery and no sensitive blocks. |
| Privacy and stability | Zero content egress and zero external calls on the local path. Run 30 minutes of synthetic text and 20 restarts. Check memory, released resources, and voice overlap. |
| Usefulness | Record actions, resumption time, and user preference compared to the browser. If there is no perceived gain, prioritize the observed difficulty before expanding formats. |

**Release blockers** — Leaks, audio continuing after stop, reading from the wrong source, triggering Drive, silent text loss, or a core operation inaccessible via keyboard. Performance failures require evidence and a recorded decision. Opening a draft PR with physical testing pending is permitted.

## Code verification

At the project root with development dependencies installed, run the safe checks below. Check the current CI toolchain and the virtual environment path. Do not set `FREEFALL_WINDOWS_E2E=1` locally. Each command requires its own result. If one fails, preserve the diagnostic without user data.

```powershell
if ($env:FREEFALL_WINDOWS_E2E -eq '1') { throw 'Desative o E2E de desktop nesta sessão de testes.' }
rtk proxy cargo fmt --manifest-path clients/Cargo.toml --all --check
rtk proxy cargo clippy --locked --manifest-path clients/Cargo.toml --workspace --all-targets -- -D warnings
rtk proxy cargo test --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader
rtk proxy cargo test --locked --manifest-path clients/Cargo.toml
rtk proxy .\.venv\Scripts\python.exe -m pytest -p no:cacheprovider
rtk git diff --check
rtk git diff --cached --check
```

Consult `AGENTS.md` and CI for the remaining merge requirements. Do not declare desktop E2E passed based on an early return. Distinguish tests run on the PC from GitHub jobs.

## Delivery log

Copy into each PR description, filling it in with verifiable observations.

| Field | Required content |
| --- | --- |
| Revision | Stage, branch, tested SHA, base, OS, and toolchain |
| Evidence | IDs, test type, commands, exit codes, counts, failures, and omissions |
| Experience | Voice and language, latencies, measurement method, navigation, pilot result |
| Limits | Observed restrictions, differences from base, privacy, and how to disable |
| Resumption | First pending case, next file, person responsible for validation, and release decision |
