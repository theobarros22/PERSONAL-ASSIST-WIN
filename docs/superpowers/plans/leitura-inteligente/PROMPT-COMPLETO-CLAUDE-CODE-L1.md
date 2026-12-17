<!-- Copyright (c) 2026 Freefall contributors | SPDX-License-Identifier: MIT -->

**English** · [Português (Brasil)](PROMPT-COMPLETO-CLAUDE-CODE-L1.pt-BR.md)

# Intelligent Reading • Claude Code • Windows L1

L1 already exists in the Windows client. Use the block below to complete validation.

```text
# MISSION — VALIDATE Skydiver for Windows L1 INTELLIGENT READING

Work in Brazilian Portuguese. The reader is already on main.
Read docs/WINDOWS.md and check the existing code.

Confirm the current revision and run the L1 tests. Start with the
pending items from V05 (NVDA, 200% scaling, and high contrast) and V06
(English lesson with a compatible voice). Also verify device loss
and continuous playback for 30 minutes. Only fix reproduced
failures. Do not recreate the reader or start L2.

There is a previous report of 36 reader tests and an auditory trial in
pt-BR. Confirm the screen reader used. Separate what has already been
reported from the new measurements. Without a tester or suitable voice,
document the blocker and proceed with the remaining cases.

--------------------------------------------------
1. REPOSITORY AND MANDATORY DOCUMENTATION
--------------------------------------------------

MAIN REPOSITORY
https://github.com/theobarros22/skydiver-for-windows

WORKING BASE
origin/main of this repository. Record the SHA actually tested.

Read the documents below in full before starting.

01. COMPLETE IMPLEMENTATION PLAN
https://github.com/theobarros22/skydiver-for-windows/blob/main/docs/superpowers/plans/2026-12-16-leitura-inteligente.md

02. TECHNICAL GUIDE FOR THE FIRST IMPLEMENTATION
https://github.com/theobarros22/skydiver-for-windows/blob/main/docs/superpowers/plans/leitura-inteligente/PR01.md

03. TESTING AND VALIDATION MATRIX
https://github.com/theobarros22/skydiver-for-windows/blob/main/docs/superpowers/plans/leitura-inteligente/VALIDACAO.md

04. MISSION SUMMARY
https://github.com/theobarros22/skydiver-for-windows/blob/main/docs/superpowers/plans/leitura-inteligente/PROMPT-EXECUTOR.md

05. CONTEXT AND COORDINATION BETWEEN AGENTS
https://github.com/theobarros22/skydiver-for-windows/blob/main/docs/superpowers/plans/leitura-inteligente/AVISO-CLAUDE-CODE.md

Use the versions from main under docs/superpowers/plans/ for the
current work. PR01 is the specification of the already existing feature.
Follow the current validation instructions and record the evidence.

--------------------------------------------------
2. PRODUCT VISION
--------------------------------------------------

Skydiver for Windows is a personal artificial intelligence assistant
that operates directly on the user's computer.

We are expanding its capabilities to turn the application
into a tool for accessibility, learning, productivity,
and autonomy.

The Intelligent Reading module will allow people to listen to
content they would normally have to read.

Priority audience:

- People with ADHD.
- People with concentration difficulties.
- People with visual impairments or low vision.
- Students.
- Professionals who need to consume many documents.
- People who prefer learning through audio.

We want to provide a simple, comfortable,
accessible experience with as few distractions as possible.

--------------------------------------------------
3. REAL-WORLD CASE THAT MOTIVATED THE PROJECT
--------------------------------------------------

Use this lesson as a reference:

https://academy.claude.com/courses/claude-101/what-is-claude

The user needs to study to earn certifications, but finds it
difficult to stay focused while reading long
texts.

In the future, we want them to be able to ask:

"Leia esta página para mim."

"Traduza esta aula para português e leia."

"Repita o último parágrafo."

"Continue de onde paramos ontem."

"Explique esse trecho de maneira mais simples."

"Faça perguntas para verificar se eu entendi."

That is the complete product vision.

In this review, validate exclusively the local foundation
for text reading and playback.

--------------------------------------------------
4. CURRENT ARCHITECTURE
--------------------------------------------------

The project is based on Freefall and uses:

- Python for the brain.
- Rust for the native Windows client.
- Authenticated WebSocket for session communication.
- Windows UI Automation.
- Native Windows integrations.
- GitHub Actions for automated checks.

Preserve the existing architecture and the MIT license.

Before developing, study primarily:

- clients/windows/README.md
- clients/windows/src/bin/reader.rs
- clients/windows/src/reader/mod.rs
- clients/windows/src/reader/voice.rs
- clients/windows/src/reader/window.rs
- clients/windows/Cargo.toml
- clients/Cargo.toml
- clients/windows/src/lib.rs
- clients/windows/src/main.rs
- clients/windows/src/bin/fixture.rs
- clients/windows/src/win/tray.rs
- clients/windows/src/win/ax.rs
- clients/windows/src/uia.rs
- clients/core/src/audio.rs
- clients/core/src/transport.rs
- src/freefall/audio/local_speech.py
- AGENTS.md
- LICENSE
- .github/workflows/ci.yml

Identify what can be reused.

Do not confuse the existing speech recognition mechanism
with the speech synthesis mechanism required for reading.

--------------------------------------------------
5. ENVIRONMENT PREPARATION
--------------------------------------------------

Before editing any file:

1. Check the current state of the repository.
2. Check the open PRs.
3. Update remote references.
4. Identify the current version of main.
5. Check whether another agent has started equivalent work.
6. Preserve all existing third-party changes.
7. Use a clean, isolated checkout.
8. Create a dedicated branch from origin/main.

SUGGESTED BRANCH

test/reader-l1-windows

Work only in this repository. Do not merge PRs without authorization.

Prefer using the project drive H: or another
available data drive.

Do not create projects, builds, or dependencies on drive C:.

Follow the local instructions for AGENTS.md, Graphify, RTK, and
Ponytail when available.

--------------------------------------------------
6. FIRST STAGE — L1
--------------------------------------------------

Validate the existing Windows reader in the scenarios below.

Technical name of the executable:

freefall-reader.exe

The application must allow the user to:

- Open a reading window.
- Paste text.
- Choose an installed voice.
- Choose an available language.
- Start reading.
- Pause and resume.
- Repeat the current sentence.
- Advance to the next sentence.
- Adjust the speed.
- Completely stop playback.
- Visually follow the passage currently being read.

The reader must work:

- Without internet.
- Without an API key.
- Without needing the brain to be running.
- Without a subscription.
- Without token consumption.
- Without sending documents to third parties.
- Without permanent storage at this stage.

The first deliverable must be a functional Windows application,
with a graphical interface, usable by an everyday person.

--------------------------------------------------
7. SPEECH SYNTHESIS ENGINE
--------------------------------------------------

Prioritize native Windows technologies.

Check the APIs already used by the reader:

Windows.Media.SpeechSynthesis.SpeechSynthesizer

https://learn.microsoft.com/en-us/uwp/api/windows.media.speechsynthesis.speechsynthesizer

Windows.Media.Playback.MediaPlayer

https://learn.microsoft.com/en-us/uwp/api/windows.media.playback.mediaplayer

Use the windows-rs dependency already present in the project
when technically possible.

Evaluate the need for the features:

- Media_SpeechSynthesis
- Media_Playback
- Media_Core
- Storage_Streams

Confirm the actual availability of the APIs in a Windows
desktop executable.

If the WinRT mechanism presents proven incompatibility,
evaluate Microsoft SAPI as a local alternative.

Avoid maintaining two synthesis engines in the first version.

REQUIREMENTS

- Enumerate the voices actually available.
- Display the name and language of each voice.
- Prioritize Brazilian Portuguese when compatible.
- Support English when an installed voice is available.
- Allow manual selection.
- Allow speed changes.
- Properly stop playback.
- Avoid audio overlap.
- Release resources on close.
- Inform when a required voice is missing.

Do not replace translation with a change in pronunciation.
A Brazilian voice reading English does not constitute translation.

Do not install voices or enable external services without authorization.

--------------------------------------------------
8. TEXT PROCESSING ENGINE
--------------------------------------------------

Validate the existing component regarding:

- Safe text normalization.
- Paragraph segmentation.
- Sentence segmentation.
- Preservation of punctuation.
- Preservation of numbers and decimal places.
- Handling of abbreviations.
- Handling of Unicode characters.
- Handling of Brazilian diacritics.
- Preservation of URLs.
- Mapping between original text and spoken sentence.

The engine must accept up to 100 thousand characters in this version.

Texts above the limit must show a clear message,
without silent truncation.

Do not use the existing 200-character limit from the accessibility
tree as the reader's limit.

Do not change that existing protection.

Verify the segmentation of long passages with safe limits
and maintain the correspondence needed for visual highlighting.

--------------------------------------------------
9. PLAYBACK ENGINE
--------------------------------------------------

Check the transitions of the existing state machine:

VAZIO
PRONTO
PREPARANDO
REPRODUZINDO
PAUSADO
CONCLUÍDO
ERRO

Playback must be controlled independently of the
graphical interface.

Core requirements:

- Only one active playback at a time.
- Pause without losing position.
- Resume without duplication.
- Accurate sentence repetition.
- Accurate advancing.
- Immediate cancellation.
- Discarding delayed events.
- Handling audio device loss.
- Safe application shutdown.
- No UI freezing during synthesis.

Use generation identifiers to prevent events from
canceled playbacks from affecting a new reading.

Do not synthesize the entire document at once.

Start with the current sentence and only implement additional
preloading if measurements demonstrate a need.

--------------------------------------------------
10. GRAPHICAL INTERFACE AND USER EXPERIENCE
--------------------------------------------------

Evaluate the accessibility and clarity of the existing native window.

Prioritize ease of use and low cognitive load.

Conceptual reference:

┌───────────────────────────────────────────────────┐
│ Skydiver for Windows                Leitura Inteligente│
├───────────────────────────────────────────────────┤
│                                                   │
│ Texto da aula                                     │
│ ┌───────────────────────────────────────────────┐ │
│ │                                               │ │
│ │ Cole aqui o texto que deseja ouvir...         │ │
│ │                                               │ │
│ │ A frase atual deverá aparecer em destaque.    │ │
│ │                                               │ │
│ └───────────────────────────────────────────────┘ │
│                                                   │
│ Voz: Português Brasil       Velocidade: 1,0x      │
│                                                   │
│ Frase 03 de 24                                    │
│ ━━━━━━━━━━────────────────────────────────────    │
│                                                   │
│ [Ouvir] [Pausar] [Repetir] [Próxima] [Parar]     │
│                                                   │
│ Processamento local                               │
└───────────────────────────────────────────────────┘

The interface must offer:

- Multiline field.
- Voice selector.
- Speed control.
- Progress indicator.
- Synchronized sentence highlighting.
- Easily identifiable buttons.
- Understandable error messages.
- Resizing support.
- Full keyboard navigation.

Desired initial speeds:

0,75x
1,0x
1,25x
1,5x

Confirm the actual limits of the chosen engine.

Avoid excessive animations, unnecessary effects, and elements
that distract attention from the content.

--------------------------------------------------
11. MANDATORY ACCESSIBILITY
--------------------------------------------------

This module will serve people with different
accessibility needs.

Verify each item and record the results:

- Keyboard navigation.
- Logical Tab order.
- Clear visual focus.
- High-contrast compatibility.
- Support for 200% scaling.
- Accessible names on controls.
- Textual state indication.
- Compatibility with NVDA.
- Compatibility with Windows Narrator.

Prevent highlighting each sentence from stealing keyboard focus.

Avoid duplicate announcements by the screen reader.

Do not rely exclusively on color to convey information.

Do not register global shortcuts in this first version.

--------------------------------------------------
12. SUGGESTED CODE ORGANIZATION
--------------------------------------------------

Locate the existing implementation in this structure:

clients/windows/
├── Cargo.toml
├── README.md
└── src/
    ├── bin/
    │   └── reader.rs
    └── reader/
        ├── mod.rs
        ├── voice.rs
        └── window.rs

Responsibilities:

reader.rs
Executable entry point.

mod.rs
Text processing, states, logical control, and tests.

voice.rs
Synthesis, playback, cancellation, and audio resources.

window.rs
Graphical interface, commands, and visual highlighting.

Keep Windows-specific components guarded
by cfg(windows).

Keep pure logic testable on other systems.

Avoid creating additional structures without a proven need.

--------------------------------------------------
13. PRIVACY AND SECURITY
--------------------------------------------------

Content loaded by the user must be treated as
private information and exclusively as reading material.

The following are prohibited in this first stage:

- Automatically monitoring the clipboard.
- Capturing the screen.
- Simulating keyboard or mouse.
- Triggering Drive mode.
- Executing instructions found in the text.
- Sending documents to the AI model.
- Sending information to external APIs.
- Recording read content in logs.
- Automatically saving texts or audio.
- Creating additional HTTP or WebSocket services.
- Changing the existing authentication mechanism.

The user must paste the text manually.

Use literal text synthesis.

Do not interpret the content as commands, code, or executable
markup.

--------------------------------------------------
14. DO NOT INTERFERE WITH OTHER FRONTS
--------------------------------------------------

Fully preserve in this first implementation:

- Tray application.
- Global shortcuts.
- Microphone.
- Speech recognition.
- Session authentication.
- Credential Manager.
- Drive mode.
- Consent system.
- Screen capture.
- WebSocket protocol.
- Existing installer.

Integration with these components will be addressed in later
stages, after validation of the standalone reader.

--------------------------------------------------
15. IMPLEMENTATION METHODOLOGY
--------------------------------------------------

Carry out the work in small, verifiable increments.

STAGE A
Inspection of code, dependencies, and reference tests.

STAGE B
Compilation of the existing executable in Release mode.

STAGE C
Execution of existing automated tests.

STAGE D
Verification of segmentation and content validation.

STAGE E
Playback controller tests.

STAGE F
Validation of native Windows voices and audio output.

STAGE G
Validation of the window via keyboard and with screen readers.

STAGE H
Verification of UI integration with the playback engine.

STAGE I
Functional, accessibility, stability, and performance testing.

STAGE J
Documentation, final build, review, and PR publication.

Make small, descriptive commits.

Fix issues found before moving forward when
they compromise the next stage.

--------------------------------------------------
16. MANDATORY TESTS
--------------------------------------------------

Run cases V01 through V06 from the VALIDACAO.md document.

Include tests for:

- Empty text.
- Text with 201 characters.
- Text with 100 thousand characters.
- Text above the limit.
- Diacritics.
- Emoji.
- Acronyms.
- Abbreviations.
- Decimal numbers.
- URLs.
- Long sentences.
- Line breaks.
- Pause and resume.
- Cancellation.
- Delayed events.
- Voice switching.
- Missing audio device.
- Absence of a compatible voice.
- Closing during playback.
- Text containing potentially malicious instructions.
- Operation without internet.
- Operation with the brain turned off.

Use the test examples provided in PR01.md.

Automated tests must remain offline, use synthetic
data, and avoid interacting with real keyboard and mouse.

--------------------------------------------------
17. VERIFICATION COMMANDS
--------------------------------------------------

Before running tests in PowerShell, stop if real E2E is enabled.

if ($env:FREEFALL_WINDOWS_E2E -eq '1') { throw 'E2E de desktop ativo' }

Run at the repository root, adapting the environment according to
the current project instructions.

Formatting:

cargo fmt --manifest-path clients/Cargo.toml --all --check

Static analysis:

cargo clippy --locked --manifest-path clients/Cargo.toml --workspace --all-targets -- -D warnings

Specific tests:

cargo test --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader

General Rust tests:

cargo test --locked --manifest-path clients/Cargo.toml

Python tests:

.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider

Final build:

cargo build --release --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader

Diagnostics for the compiled executable (adjust if CARGO_TARGET_DIR
is set). --medir runs without sound and measures API timings.

.\clients\target\release\freefall-reader.exe --vozes
.\clients\target\release\freefall-reader.exe --medir

Interactive run with a tester:

cargo run --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader

Review:

git diff --check
git diff --cached --check

Do not enable FREEFALL_WINDOWS_E2E=1 on the user's computer.

Do not run tests that inject real keyboard or
mouse commands without specific authorization.

Record the true result of each command, including
failures, skipped tests, and environment limitations.

--------------------------------------------------
18. INITIAL PERFORMANCE TARGETS
--------------------------------------------------

Treat the following values as targets to be measured.

- Local playback start within 2 seconds at p95.
- Pause and stop within 300 milliseconds at p95.
- No audio overlap.
- No silent text loss.
- No external calls during local reading.
- No perceptible UI blocking.
- Stability over 30 minutes of playback.
- At least 20 start-and-stop cycles.

Present the actually measured numbers.

Differentiate audio generation time from time to actual
sound output.

Never invent test results.

--------------------------------------------------
19. USER ACCEPTANCE TEST
--------------------------------------------------

The final scenario of the first implementation must allow:

1. Opening freefall-reader.exe.
2. Opening a Claude Academy lesson.
3. Manually copying a few authorized paragraphs.
4. Pasting the content into the reader window.
5. Choosing an English voice.
6. Starting playback.
7. Following sentence highlighting.
8. Pausing.
9. Resuming.
10. Repeating a sentence.
11. Changing the speed.
12. Stopping reading.

Repeat the test with an original text in Brazilian Portuguese.

Do not publish lesson content, audio, or personal information
on GitHub.

If it is not possible to perform auditory or accessibility
tests in a physical environment, record the pending item
precisely and deliver an executable for manual validation.

--------------------------------------------------
20. SCOPE OF NEXT STAGES
--------------------------------------------------

Consider the future evolution of the project when making
architectural decisions.

L1 — Local paste-based reader.
L2 — Resume, bookmarks, and focus mode.
L3 — Reading selections in applications and tray integration.
L4 — Smart reading of web pages.
L5 — Reading documents and e-books.
L6 — OCR and text recognition in images.
L7 — Smart translation into Brazilian Portuguese.
L8 — Tutor, explanations, and content review.
L9 — Library, audiobooks, MP3, and podcasts.
L10 — Accessibility validation and distribution on Windows.

Restrict verification and any fixes to L1.

Avoid anticipating unnecessary dependencies or abstractions
for future features.

--------------------------------------------------
21. MANDATORY FINAL DELIVERABLES
--------------------------------------------------

Upon completion, deliver:

1. Working source code.
2. Windows executable compiled in Release mode.
3. Absolute path of the executable on the computer.
4. Simple instructions to launch the application.
5. List of created and modified files.
6. Report of executed tests.
7. Available performance measurements.
8. Known limitations.
9. Pending manual validation items.
10. Updated documentation.
11. Dedicated branch if there are code or documentation changes.
12. Separate PR to main if there is a diff. Do not open an empty PR.
13. Technical checkpoint for continuing stage L2.

Do not commit executables or build artifacts to Git
without a specific distribution decision.

Preserve the MIT license copyright.

Do not push directly to main.
Do not auto-merge.
Do not modify other agents' branches.

If there are changes and mandatory validations remain pending, open the PR
as a draft and explain exactly what is missing.

--------------------------------------------------
22. FINAL REPORT FORMAT
--------------------------------------------------

Present the result organized into the following sections:

- Executive summary.
- Implementation carried out.
- Adopted architecture.
- Technologies used.
- Available features.
- How to run.
- Executable path.
- Passed tests.
- Failed tests.
- Tests not executed.
- Measured performance.
- Limitations and issues found.
- Pull Request link.
- Commit hash.
- Recommended next step.

--------------------------------------------------
FINAL INSTRUCTION
--------------------------------------------------

Start now.

Examine the implementation on main and deliver evidence per case.
Test any fix and record what still depends on validation.

You have autonomy to solve technical problems
within the defined scope.

Do not stop the work simply because you encountered a
compilation, dependency, or compatibility difficulty.
Investigate the cause and look for safe alternatives.

Do not replace real results with simulations presented
as proven functionality.

The goal of this round is for me to be able to open an application
on my computer, paste a text, choose a voice, and
start listening to the reading.

Upon completing L1, deliver the results and wait for the next
assignment before starting L2.
```
