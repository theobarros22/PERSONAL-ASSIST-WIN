<p align="center">
  <img src="docs/identidade/skydiver-cover-en.jpg" alt="Skydiver for Windows (x64). Your voice, your screen, your pace." width="100%">
</p>

<p align="center">
  <strong>English</strong> · <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-x64-0EA5E9?style=for-the-badge&logo=windows&logoColor=white" alt="Windows x64">
  <img src="https://img.shields.io/badge/Client-Rust%201.98-F97316?style=for-the-badge&logo=rust&logoColor=white" alt="Rust">
  <img src="https://img.shields.io/badge/Engine-Python%203.13-38BDF8?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-4EF2D2?style=for-the-badge" alt="MIT License"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/Contributors-Welcome-FBBF24?style=for-the-badge" alt="Contributors Welcome"></a>
</p>

# <img src="docs/identidade/skydiver-for-windows.svg" alt="" width="34" align="absmiddle"> Skydiver for Windows

**Listen to a lesson offline, ask a question by voice, or get guided help inside any Windows app — always with explicit permission and an `Esc × 2` instant stop.** Open the standalone Intelligent Reader on its own, or run the full voice & screen assistant from the Windows system tray.

[4 Modes](#what-can-i-do) · [Try the reader](#try-the-reader) · [How it works](#how-it-works) · [Test without desktop control](#test-without-controlling-the-desktop) · [Roadmap](docs/WINDOWS.md) · [Contribute](CONTRIBUTING.md)

> **Windows x64 · Active Development.** Keep this build separate from your everyday installation.

## What can I do?

<p align="center">
  <img src="docs/identidade/skydiver-demo-modes.jpg" alt="Four Modes of skydiver-for-windows: Intelligent Reader (Offline), Voice Tray Assistant, Guide Mode (Screen Overlay), and Drive Mode + Safety Consent." width="100%">
</p>

| Feature | Try it | Good to know |
| --- | --- | --- |
| <img src="docs/identidade/leitura.svg" alt="" width="32"> **Read aloud** | Paste a passage, choose a voice and follow the highlighted sentence. | The reader uses installed Windows voices. It works **100% offline** without an account or API key. |
| <img src="docs/identidade/voz.svg" alt="" width="32"> **Voice** | With the tray app configured, hold **Ctrl + Space**, speak and release to send. | Audio is piped in memory (no temp WAV files). Requires a microphone and transcription provider. |
| <img src="docs/identidade/tela.svg" alt="" width="32"> **Screen (Guide)** | In Guide mode, ask where to find a command in a test window. | Highlights UI targets with an overlay without taking over your mouse. Use sample content when experimenting. |
| <img src="docs/identidade/controle.svg" alt="" width="32"> **Control (Drive)** | Read each permission card before deciding whether to proceed. | Drive asks explicit permission before acting on mouse/keyboard. Press **Esc twice** anytime for an instant stop. |

For voice, screen guidance and control, start with the [tray and provider setup guide](clients/windows/README.md). Use `guide` to ask for directions. Drive can act with your permission. If holding down a shortcut is difficult, the command-line client also accepts written requests via `--text`.

## Try the reader

There is no reader download on GitHub yet. If you're testing without a development environment, ask the team for a test build and its revision. Open `freefall-reader.exe`.

Building from source? [Set up your environment](#set-up-a-development-environment) and [build both apps](#build-the-reader-and-assistant). The first reader version (L1) is separate from the assistant installer (MSI). These instructions use the current Portuguese button labels.

1. Paste the passage below and select an English voice. If you need one, look for **Add voices** in **Settings → Time & language → Speech**.
2. Select **Ouvir** (Listen). Listen to the sequence of sentences. If you use highlighting, check that it follows the voice.
3. Try **Pausar** (Pause), **Continuar** (Resume) and **Repetir frase** (Repeat sentence). Select **Parar** (Stop) to finish.

> Today I'll study in short blocks. First, I'll listen to one idea. Then I'll pause and explain it in my own words.

The current reader works with **pasted text**. Automatic extraction from web pages and documents is on the [Intelligent Reading roadmap](docs/superpowers/plans/2026-12-16-leitura-inteligente.md). We still need to validate NVDA, 200% scaling, high contrast, English narration and 30-minute sessions.

## How it works

<p align="center">
  <img src="docs/identidade/skydiver-infographic-architecture.jpg" alt="How skydiver-for-windows Works: 01 Voice or Text, 02 Rust Windows Client, 03 Python Engine & Gate, 04 Consent & Esc x 2." width="100%">
</p>

The [Rust client](clients/windows/README.md) handles the system tray, microphone, native UI Automation, Private Mode window capture, and permission prompts. It communicates with the Python engine on the same PC through a [local session](protocol/README.md). The engine interprets requests, runs safety gates against prompt injection, and returns guidance or gated actions to the client.

**Privacy.** Depending on the mode and provider, audio, text or screen images may leave your PC. Check the provider and which windows are visible before using the assistant. To listen to a passage without using this pipeline, open the standalone reader. Local session logs are off by default and redacted when on; see [local session logs](docs/REGISTROS-LOCAIS.md).

<details>
<summary><strong>Explore visual deep dives: Private Mode · Prompt-Injection Defense · Offline Reader · Contributor Tracks</strong></summary>

> **Slide headlines are summaries, not guarantees.** Private Mode captures only the windows of the app you chose, and that image still goes to the model provider you configured. The safety gate asks before risky actions and checks again that the same element has focus after you approve. It cannot make that check when there is no target app, when focus is in a password field, or when Windows reports no focus. Read each card before you approve.

<p align="center">
  <img src="docs/identidade/x-thread/slide-01-private-mode-en.jpg" alt="Private Mode: capture only the windows of the app you chose" width="100%">
</p>
<p align="center">
  <img src="docs/identidade/x-thread/slide-02-prompt-injection-en.jpg" alt="Risky actions wait for your approval: prompt-injection gate and human consent" width="100%">
</p>
<p align="center">
  <img src="docs/identidade/x-thread/slide-03-offline-reader-en.jpg" alt="Study & Listen Without the Cloud — Intelligent Reader Offline" width="100%">
</p>
<p align="center">
  <img src="docs/identidade/x-thread/slide-04-contributors-en.jpg" alt="Rust + Python · Real Windows CI — Built for Contributors" width="100%">
</p>

</details>

## Help shape the project

Try resuming a lesson without losing your place, describe where setup became confusing or write a test that reproduces a bug. The [contribution guide](CONTRIBUTING.md) includes first tasks and a report template.

| I want to understand… | Start here |
| --- | --- |
| What works and how to prove it | [Parity criteria](docs/PARIDADE.md) · [Inventory of 478 cases](docs/CASOS-WINDOWS.md) |
| Screen verification after V1 | [Vision, voice and routines](docs/VISAO-E-ROTINAS.md) · [Next capture task](docs/VISAO-E-ROTINAS.md#prompt-for-the-executor-agent) |
| How to test the reader | [Accessibility checks](docs/superpowers/plans/leitura-inteligente/VALIDACAO.md) · [L1 validation prompt](docs/superpowers/plans/leitura-inteligente/PROMPT-COMPLETO-CLAUDE-CODE-L1.md) |
| How to work on this codebase | [Project rules](AGENTS.md) · [Simulated benchmarks](BENCHMARKS.en.md) · [Windows CI](.github/workflows/ci.yml) |
| How to use the project artwork | [Visual identity and icons](docs/identidade/README.md) |

## Set up a development environment

Use PowerShell, Git, Python 3.13 x64, Rust 1.98.1 MSVC, the C++ build tools and the Windows SDK. Work in a new directory on a data drive.

Existing clones can keep their folder. Run `git remote set-url origin https://github.com/theobarros22/skydiver-for-windows.git` to update the remote. The command `skydiver-for-windows` is available after installing the Python package. The previous `personal-assist-win` command remains available. The MSI keeps its existing installation folder for compatibility.

```powershell
git clone https://github.com/theobarros22/skydiver-for-windows.git
Set-Location skydiver-for-windows
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe scripts/windows_lock.py check-lock --target windows
```

## Test without controlling the desktop

```powershell
$env:FREEFALL_WINDOWS_E2E = "0"
$env:FREEFALL_PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
$env:PYTHONUTF8 = "1"
& $env:FREEFALL_PYTHON -m pytest -q -p no:cacheprovider
cargo test --locked --manifest-path clients/Cargo.toml --workspace
```

Real desktop input stays disabled. Some tests use a fake model or simulate application interfaces. Review all skipped cases before reporting coverage.

### Offline diagnostic

Try the engine on a simulated screen without a microphone, capture, network or input injection.

```powershell
$env:PYTHONPATH = "$PWD\src"
$env:FREEFALL_WINDOWS_E2E = "0"
& .\.venv\Scripts\python.exe scripts\probe_windows.py
```

Compare the JSON field `check` with [case V1](docs/VISAO-E-ROTINAS.md). Exit code zero means the diagnostic completed. It can still reproduce a bug.

## Build the reader and assistant

```powershell
cargo build --release --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader --bin freefall-windows
.\clients\target\release\freefall-reader.exe --vozes
```

With the default output directory, open `clients\target\release\freefall-reader.exe` and [try the sample](#try-the-reader). To use the system tray, follow the [client guide](clients/windows/README.md) in an isolated test environment. The MSI installs the client and engine. Some internal names remain for compatibility.

## License and credits

Skydiver for Windows is created by [Theo Barros](https://github.com/theobarros22) and builds on [Freefall](https://github.com/walidboulanouar/freefall), by Walid Boulanouar and contributors. It is a separate project, not an official Freefall release.

You can use, change and redistribute the code, including commercially. Keep the copyright lines and the MIT text from [LICENSE](LICENSE) in every copy or substantial portion. If you publish something based on this project, we also ask (as a courtesy, not a license condition) that you link back to this repository and to Freefall.

[MIT license](LICENSE) · [Third-party notices](clients/windows/THIRD_PARTY.md)
