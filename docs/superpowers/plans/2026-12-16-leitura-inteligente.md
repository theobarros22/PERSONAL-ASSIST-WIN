<!-- Copyright (c) 2026 Freefall contributors | SPDX-License-Identifier: MIT -->

**English** · [Português (Brasil)](2026-12-16-leitura-inteligente.pt-BR.md)

# Leitura Inteligente • Skydiver for Windows Implementation Plan

**Goal** — Allow a person to listen to a lesson, step away from the screen, return to the right passage, and review what they learned. The first target is Windows with local voice in Brazilian Portuguese and English. The experience must work entirely via keyboard and coexist with a screen reader.

**Proposed architecture** — The Rust client keeps text, queue, position, and playback on the device. The user chooses the source. Literal reading works with the brain turned off. Translation, explanation, and review enter as separate transformations, with their own consent.

**Status** — L1 implemented. The acceptance matrix records the remaining trials on Windows. The subsequent stages are proposals.

## Product decision

The value test is simple. A person must be able to listen to the [What is Claude? lesson](https://academy.claude.com/courses/claude-101/what-is-claude), repeat the paragraph they missed, and continue the next day. First, we measure this flow against the browser's read-aloud feature, using the same passage and speed. We only expand scope when there is a concrete difficulty to solve.

| I want to… | Expected behavior | First delivery |
| --- | --- | --- |
| Listen to the text without missing parts | Preview, voice by language, sentences in order, pause, and repeat | L1 |
| Resume after a distraction | Optional history, previous title, rewind 15 s, and sentence focus | L2 |
| Listen to the selection or a clean page | Selection before full page, without menus or ads during continuous reading | L3–L4 |
| Study a document or an image | Native extraction first, authorized local OCR when needed | L5–L6 |
| Understand English in Portuguese | Aligned original and translation tracks, with immediate return to the source | L7 |
| Review by audio | Explanation, summary, and referenced questions, with pauses to answer | L8 |
| Take the lesson for another occasion | Local library, chapters, and on-demand export | L9 |

**Deliberate cuts.** No promise to read every application. DRM, protected pages, textless canvas, applications without accessibility, and complex documents require explicit handling. Video without a transcript is out of scope. Do not answer exams, fill out forms, mark a course as completed, auto-scroll pages, or simulate activity. The reader complements the system's assistive technology.

## Repository evidence and boundaries

All paths below are relative to the root at the reference revision. Check again before editing.

| Verified evidence | Decision |
| --- | --- |
| `clients/windows/Cargo.toml` declares the client, reader, and fixture and pins `windows = 0.62.2`. `clients/Cargo.toml` uses Rust 2024 | Keep the reader binary in the current package, with logic testable on any OS and adapters gated by `cfg(windows)`. Do not create a second workspace or server. |
| `clients/windows/src/win/tray.rs:1–4,360,464` implements Ctrl+Space and the menu. `clients/core/src/audio.rs:1–8` and `src/freefall/audio/local_speech.py:5–7` handle input and transcription | Preserve the recording shortcut. The reader needs its own synthesis and audio output. |
| `clients/windows/src/reader/voice.rs` implements local synthesis and playback | Prove queue interruption and prevent simultaneous speech. |
| `clients/windows/src/uia.rs:80–90,134–149` limits values to 200 characters and handles passwords. `clients/windows/src/win/ax.rs` collects data for automation | Reuse the protection policy. Create a read-only path for long text. Never raise the agent limit or narrate the entire tree. |
| `clients/windows/src/lib.rs` and `win/capture.rs` separate screen and window | Validate window cropping, with synthetic data, before L3 and L6. |
| `clients/core/src/transport.rs` requires loopback and Bearer | Do not open a brain session for local reading. |
| `AGENTS.md` and `.github/workflows/ci.yml` define offline tests, pinned versions, CI, and security rules | Maintain these requirements and the [MIT license](../../../LICENSE). Preserve existing notices. Include the MIT notice and identifier in new files. |

## User flow and accessibility

1. Open **Leitura**, choose **Colar**, **Ler seleção**, **Página**, **Arquivo**, or **Região** depending on the version. Show only available options. The initial paste is done by the user in a standard text field.
2. Show source, language, starting section, size, and data destination before playing. The user confirms the passage and selects the voice. Text in English remains in English until translation is requested.
3. Offer a compact panel and an expanded window with sentences, structure, and progress. Track the sentence only inside the reader. Keep the original window intact.
4. Allow instant stopping, replaying, moving by section, or pausing after a configurable block of 2, 5, or 10 minutes. Continuous is the default. Avoid cutting off mid-sentence.
5. Upon returning, offer **Retomar**, **Repetir o último parágrafo**, and **Recomeçar** if a valid bookmark exists. Never auto-play when opening the computer.

Sketch of the expanded window in the study stage. L1 implements only the subset from the [initial guide](leitura-inteligente/PR01.md).

```text
Leitura                           [Recolher] [Fechar]
Aula 1   •   Seção 2 de 4         [Escolher fonte]
[Original] [Tradução] [Explicação]      Voz • pt-BR
Frase 7 de 24                     02:10 de 07:30
┌───────────────────────────────────────────────────┐
│ The reader keeps the current passage highlighted. │
└───────────────────────────────────────────────────┘
[Voltar 15 s] [Pausar] [Repetir] [Próxima] [Parar]
[Velocidade 1,0×] [Marcar] [Foco] [Revisar seção]
Processamento local              [Apagar esta aula]
```

- Native controls with accessible name, role, state, visible focus, and predictable Tab order. Space and Enter act on the focused button. Esc stops reading in the window. Do not intercept keys in the editor, the system, or the screen reader. Additional shortcuts must be configurable.
- Respect 200% scaling, high contrast, and reduced motion preference. Current sentence with a text indicator in addition to color. Never move keyboard focus on every sentence. Allow turning off auto-scrolling.
- With NVDA and Narrator, announce actions and errors once. Do not echo every automatic advance or mix the assistant's speech with the reader's. Offer **Onde estou?** to hear the title, section, position, and mode.
- Headings are navigable targets. Announce lists with counts, links by name, images by alt text, and tables by header and cell. Spell out acronyms and read full URLs only by choice. Preserve notes, formulas, and code as accessible on demand. Report gaps instead of inventing descriptions.
- Optional voice after L3, limited to known local commands such as “pausar leitura”, “repita a frase”, and “próxima seção”. Use the existing recording flow via explicit action, pause speech while recording, discard ambiguous commands, and prevent the reader's own audio from triggering an action. No always-on listening or forwarding to Drive.

## Proposed internal contracts

```text
Explicitly chosen source → local preview → ordered blocks → sentences
                                                │
                              original or authorized derived track
                                                ↓
                           synthesize one sentence → play → advance
                                                ↓
                           in-memory position → optional bookmark
```

Create only the types used in the current stage. These fields guide the internal design and are not protocol events.

| Object | Data and invariants |
| --- | --- |
| Document | Random in-memory identifier, source type, revision, confirmed language, and blocks. URLs stripped of parameters or fragments only when indispensable and authorized. |
| Block | Stable ID within the revision, order, type, language, section, and source anchor such as page, node, or range. Immutable original text. Store mapping from the cleaned version to the source. |
| Sentence | Block ID, ordinal, and valid UTF-8 byte range. Convert to UTF-16 only at the Windows boundary. Never use the UTF-8 index directly in the native control. |
| Track | Original, translation, explanation, summary, or questions. Derivation points to source IDs and may group multiple sentences. Switching tracks preserves the anchor or asks for an explicit choice. |
| Playback | Session generation, track, index, actual audio position, speed, voice, and state. One active output at a time. Unknown duration remains blank until measured or is labeled as an estimate. |
| L2 Bookmark | Format version, local identifier associated with the content, revision, anchor, track, and timestamp. No body or audio by default. Without an exact match, ask for a new selection. |
| Failure | Local category and recoverable action. Examples include missing voice, blocked document, unavailable language, disconnected audio, and revoked permission. Never expose the passage in errors. |

**Concurrency.** `Vazio → Pronto → Preparando → Tocando ⇄ Pausado → Concluído`. Stopping returns to Pronto at the start. Failure transitions to Erro and keeps the last valid anchor for retry. Pausing during synthesis holds the result without starting audio. Only a valid playback-end event advances. Switching documents, repeating, skipping, stopping, and closing invalidate the previous generation before releasing media. Discard delayed callbacks, including errors. Locking the computer and losing the device pause without auto-resuming. Prepare at most one sentence ahead only if measurements justify it.

**Privacy.** No clipboard monitor, session scraping, cookies, browser history, global capture, or execution of instructions contained in the text. The reader invokes no tools, injects no input, and has no Drive capability. Protected fields or fields of unknown nature fail closed. Manual pasting is user-chosen content, with no guarantee of detecting secrets. Warn about the risk of reading in a shared environment. In private mode, forbid remote outputs, persistence, and export. If the privacy state is unknown, allow only ephemeral local reading.

## Deliverables in order

Each checkbox represents a reviewable delivery, with tests first, a small PR, and recorded evidence. Future interfaces are proposals, subject to feasibility testing. Only start a new stage after meeting the previous stage's criteria or recording a decision to separate it.

### Phase 1 • Universal reader

- [ ] **L1 — Local reader by paste.** Follow [PR01](leitura-inteligente/PR01.md). Explicitly launched Windows binary, manual text, local voice for the chosen language, basic controls, and sentence highlighting. Approve with V01–V06. Show what was actually heard in the pilot, without exposing the content.
- [ ] **L2 — Resume and focus.** Add `clients/windows/src/reader/progress.rs` and `reader/timeline.rs`. Test first closing and reopening with the same input, modified document, corrupted data, and speed changes. Save only by choice, in the user profile, with Windows protection, atomic writes, and an option to delete everything. Re-present the same text to resume without storing a copy. Store at most 30 bookmarks for 30 days as an adjustable initial policy. Use actual per-sentence durations to rewind 15 seconds, including crossing boundaries. If timings are missing, offer “frase anterior”. Deliver a mini player, focus blocks, and manual bookmarking. Approve with V07.
- [ ] **L3 — Selection in applications and tray.** In `clients/windows/src/win/reader_selection.rs`, query [UI Automation GetSelection](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomationtextpattern-getselection) in a bounded task, handling empty or multiple selections. Request the selection before changing focus, via an explicit configurable command. Pin window identity, process, and creation time, validate origin and ancestors before accessing text, and revalidate upon completion. When in doubt, offer pasting. No synthetic Ctrl+C. Integrate `src/tray.rs`, `src/win/tray.rs`, `src/lib.rs`, and Windows packaging only now. Reuse the same window code in the client, without two players. Test disabling, recording, and reading without interference. Approve V08.

### Phase 2 • Pages, documents, and vision

- [ ] **L4 — Full page in the browser.** Measure first the structured text exposed by the browser via accessibility. If ordering or coverage is insufficient, propose an extension in `clients/reader-extension/` in its own PR, with a security review. Active tab only, user gesture, temporary permission, validated origin, size-limited messages, and local integration restricted to the authorized extension. No public HTTP port. Prefer `main`, `article`, headings, and lists. Remove scripts, forms, hidden elements, and repeated navigation. Show a preview and allow correcting the selection. No autonomous URL fetching, private iframe, or next page. Approve V09.
- [ ] **L5 — Files.** Start in `clients/windows/src/reader/import/` with UTF-8 TXT and text-based PDF. In separate PRs, DOCX, PPTX, XLSX, and DRM-free EPUB. Email first via selection. Use only chosen files, restricted temporary folders, and an isolated parser when handling complex content. Before adding libraries, review license, maintenance, limits, and footprint. Block macros, external links, external entities, executable formulas, and extraction outside the directory. For spreadsheets ask for sheet and range, for slides preserve order and optional notes, for PDFs mark pages and validate columns. Initial limits of 25 MiB, 200 pages per batch, and 100 MiB uncompressed. Above that, ask for a range or refuse, without silently truncating. Approve V10.
- [ ] **L6 — OCR and images.** Add `clients/windows/src/win/reader_ocr.rs` after local verification of available languages. Use a chosen image, a textless page, or an explicitly confirmed crop of the authorized window. Do not fall back to OCR on a blocked field, protection, or permission failure. Verify the preview, correct rotation, order lines, and flag uncertain text. Without a reliable confidence indicator, ask for visual review or assistance before using it as a faithful source. Release pixels after extraction. Approve V11.

### Phase 3 • Assisted study

- [ ] **L7 — Translation to pt-BR.** In `clients/windows/src/reader/tracks.rs`, map passages by IDs. Validate first with a fake provider and our own bilingual texts. Evaluate local translation quality and licensing before choosing an engine. Only offer an external service after specific consent for that action, showing the passage, provider, estimated cost or unknown-cost notice, and an option to cancel. Minimal text only. Reuse credential management and rules from `src/freefall/providers/` if integrating with the brain. Require a reviewed proposal for authenticated transport, limits, and compatibility before any transmission. Preserve numbers, acronyms, and technical terms, toggle original/translation, identify failures, and allow repeating a block. Approve V12.
- [ ] **L8 — Tutor and review.** In `clients/windows/src/reader/study.rs`, create separate actions to simplify, summarize, give examples, and ask questions. Each answer references valid blocks and may say “não encontrei no trecho”. Validate references, check fidelity manually, reject out-of-format outputs, and label transformed audio. Start with three questions per section, wait for an answer or skip, explain using the source. Learner answers only leave the device with separate authorization. No tools, course automation, or automatic generation of answers to real assessments. Approve V13.

### Phase 4 • Library and Windows distribution

- [ ] **L9 — Library and export.** In `clients/windows/src/reader/library.rs`, store content only when choosing “Salvar aula”, with per-item and full deletion. Separate copy, bookmark, and exported files. Show chapters, measured duration, source, and track type. Validate usage rights and destination, export WAV first, MP3 after testing encoder and licenses. Offer an audiobook by chapters and a podcast identified as an adaptation. Do not redistribute materials. Cancellation removes only the temporary file created by the operation. Approve V14.
- [ ] **L10 — Windows distribution.** Rehearse installation, upgrade, removal, and accessibility on a clean machine, with synthetic data.

## Rollout, cost, and resumption

The pilot requires an installed voice and does not depend on a paid API. Measure latency, memory, and quality before considering dependencies. For external features, present per-action cost and spending limit before enabling. No remote telemetry. No provider deadline or cost is contracted.

Through L2, the binary is accessed manually, outside the installer. In L3, make it available in preferences, initially turned off. Disabling must stop audio, invalidate tasks, release shortcuts, and remove the tray entry without touching credentials or bookmarks. Saved data requires separate, explicit deletion. Revert the module's PR if there is a regression in the regular client. Do not alter handshake, consent, or computer control to accommodate the reader.

**Resumption** — L1 already exists. Follow the [validation prompt](leitura-inteligente/PROMPT-COMPLETO-CLAUDE-CODE-L1.md) and record the results in the [matrix](leitura-inteligente/VALIDACAO.md).
