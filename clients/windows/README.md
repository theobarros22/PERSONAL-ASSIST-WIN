**English** · [Português (Brasil)](README.pt-BR.md)

# Skydiver for Windows

The Windows client: the shared Rust core (`../core`) plus real Windows
backends. One binary, `freefall-windows`, talks to the brain over the loopback
WebSocket.

```
freefall-windows [--brain ws://127.0.0.1:8765/v1/session]
                 [--text "..." | --voice-file request.wav | --listen SECONDS]
                 [--mode dry-run|background|guide|drive] [--private APP] [--seconds N]
freefall-windows --fake ...      # fake backends, any OS: nothing captured or touched
```

**Tray app (push to talk).** `freefall-windows --tray [--mode MODE]
[--brain URL]` puts an icon in the notification area. Hold **Ctrl+Space**,
say what you want and let go: the recording runs as one request, in its own
`freefall-windows --voice-file` process (the same command line as above,
with its capture disclosure, consent overlay and Esc twice), and the reply,
or the reason it failed, comes back as a notification. A tap under 300 ms is
ignored and one request runs at a time. Right-click the icon to pick the
mode (Background by default) or quit. If nothing answers at a
loopback brain URL, the tray starts the brain once, with `FREEFALL_PYTHON`,
the installer's `brain\python\python.exe`, or a checkout's
`.venv\Scripts\python.exe`, logs it to `%LOCALAPPDATA%\Freefall\brain.log`,
and stops it on Quit. The brain runs in a Windows job tied to the tray, so it
also stops when the tray is ended any other way (a crash, Task Manager).

**Local connection security.** Update and restart the client and brain together.
The tray only uses the brain it starts. If the port is busy, close your other
instance or choose a free port and restart the tray. A standalone CLI can still
use a compatible, manually started brain. Before sending credentials, the
client checks the connected process, its start time and Windows user against
the local session identity. Tray requests also check the launch fingerprint.
The brain creates session, identity and control files with an owner-only ACL.
Existing files on unused ports are left unchanged. This protects the boundary
between accounts. Software running as you or as an administrator remains trusted.

**Model and API keys.** The tray's **Model** menu offers these providers (OpenAI by default; Anthropic, Gemini, OpenRouter,
DeepSeek, Local with Ollama, the ChatGPT plan, Demo). Picking one is saved
and restarts the brain the tray started with `--provider` and only the keys
that brain needs: the provider's, plus the OpenAI key, which the brain uses
for speech to text. `--tray --provider NAME` pins one for a single run.
Keys live in Windows Credential Manager, per user and on this PC only
(`Freefall:OPENAI_API_KEY` and so on): **Set ... key** in the menu, or
`freefall-windows --set-key openai`, asks for the key in a console with
echo off. The key is never accepted on the command line. `--keys` lists
which keys are saved (never their values) and `--delete-key PROVIDER`
removes one. A key already set in the environment is used when none is
saved.

**Voice.** `--listen 15` opens the default microphone, records your request
for up to 15 seconds (Enter sends sooner) and closes it again; the client
says when the microphone is on and off. `--voice-file` sends a WAV file
instead (any rate, mono or stereo, 8 to 32 bit PCM or float). Either way the
audio goes to the brain: PCM16 24 kHz
mono, then `input.audio.end`; the brain transcribes it with its `--stt`
setting and plans from what you said. No speech, or no speech-to-text key,
ends the run with the brain's reason instead of waiting. The microphone is
read before the brain is contacted and before any frame is shared. Windows
must allow desktop apps to use the microphone (Settings > Privacy & security
> Microphone).

Dry-run is the default. Full screen is the default capture scope; `--private
APP` (the executable name, e.g. `notepad`) binds the session to the topmost
running instance of that app (pid plus process creation time). The client
prints what it shares before the first frame, and Windows draws its yellow
capture border around it while the run lasts. Esc twice stops everything.

Command results and replies go to stdout. The exit status is 0 when the task
is done, when you stopped it with Esc twice, or when there was no `--text`
(a connection check); 1 when the brain stopped the task, `--seconds` ran out
first or the run failed (no brain, for one), with the reason on stderr; 2 for bad arguments, including a blank
`--text`.

If every build script fails on Windows with `LNK1104: cannot open file
...build_script_build-*.exe`, the checkout path is too long: files under
`clients\target` add about 130 characters, and the linker cannot open paths
over 260. Clone to a shorter path, or point Cargo at a short folder for the
session:

```powershell
$env:CARGO_TARGET_DIR = "C:\ft"
```

## What each part does

| Part | Windows API | Decisions (tested on any OS) |
|---|---|---|
| Process identity, window list | `OpenProcess` + `GetProcessTimes` (exited processes refused), `EnumWindows`, `IsWindowVisible`, `IsIconic`, `DWMWA_CLOAKED`, `DWMWA_EXTENDED_FRAME_BOUNDS` | `winlist.rs` |
| Capture, full screen | Windows.Graphics.Capture monitor item, D3D11 staging readback, WIC JPEG | `frame.rs` (crop, downscale to 1920 wide) |
| Capture, Private mode | one capture item per top-level window of the target, composited on black; no window or a failed window capture means no frame; `Frame.owner` is the target | `frame.rs` (composite), `winlist.rs` (paint order) |
| Accessibility | `IUIAutomation`, `ElementFromHandleBuildCache` on the target's windows, one cache request (control view, subtree) | `uia.rs` (`to_ax`, rect mapping, re-locating an element) |
| Secure fields | `IsPassword` cached; the value is never in the cache request and is read afterwards for plain fields only, never for a password field or under one; a password field is never acted on by element | `uia.rs` (`reads_value`, `plan_act`) |
| Act, background | `InvokePattern`, `TogglePattern`, `SelectionItemPattern`, `ExpandCollapsePattern`, `ValuePattern.SetValue`, `SetFocus`; raw lines as messages posted to the target's own windows (`WindowFromPoint` checked against the target; keys go to the target thread's focus window, or, when Windows reports none because the app is in the background, its caret window, active window, then topmost window). The pointer never moves. Shortcuts with modifiers need drive mode. | `uia.rs` (`plan_act`), `background.rs`, `winlist.rs` (`first_window`) |
| Act, drive | `SendInput`, every record tagged `EVENT_TAG` in `dwExtraInfo`; typed text goes one character per call with a 15 ms pause (one burst lost and repeated characters in Windows 11 Notepad), shorter for lines over 801 characters so all pauses of a line stay within 12 s (6 ms at the 2,000-character cap); before each character after the first, a user key or button press, a scroll, lost hooks, a held modifier or another window in front stops the line and lets go of held keys; refused while the user holds left or right Shift, Ctrl, Alt or Win (keys the agent holds itself are left out); in Private mode every point and press must be on the target's window and keys go out only while it is in front; punctuation through `VkKeyScanExW` on the foreground layout | `keys.rs` (`drive`, `pace_typing`, `modifier_guard`, `require_on_target`) |
| Held keys and buttons | what the agent holds (`hold control`, `hold mouse`) is tracked and let go of on Esc twice, takeover, `release all`, a `SendInput` that Windows cuts short (including a character left half typed) and exit; `computer.input.nack` lists what was released | core `plan::Held`, `Input::release_all`; `keys.rs` |
| Microphone (`--listen`) | WASAPI shared mode on the default capture device, `AUTOCONVERTPCM` to PCM16 24 kHz mono, open only while one request is recorded | core `audio.rs` (WAV reading, mixing, resampling, the brain's 120 s cap) |
| Esc twice, takeover | `WH_KEYBOARD_LL` and `WH_MOUSE_LL` on their own thread, never swallowing input; the session polls them between brain messages and before every command; if the hook loop fails (`GetMessageW` returns -1) the session stops as if Esc was pressed twice | `hooks.rs`, core `safety.rs`, `session.rs` (`poll_user`) |

Esc twice stops the session in every mode. Takeover (user input interrupting
the agent) applies while commands run or the agent holds a key or button,
and not in background or guide mode: the rest of the
batch never runs and held keys are let go.

Esc twice may not reach Skydiver for Windows while a window running as administrator
has focus: Windows does not pass input meant for an elevated window to a
non-elevated process's hooks. Click a normal window first, or close the
terminal running `freefall-windows`. The client says so before the first frame.

## Consent: drive mode and confirmations

An on-screen overlay asks before the agent uses your real mouse and keyboard.
It is one click-through, topmost window that never takes focus and is left
out of screen capture, so the brain never sees it. It shows the agent's own
pointer with a small tag ("Clicking", "Typing", "Needs your OK", "Done") and,
when a question is waiting, a card with **Approve** and **Deny**.

- `--mode drive` asks once, before anything is shared: "Let Skydiver for Windows use your
  mouse and keyboard until this run ends?" No answer in 30 seconds, Deny or
  Esc twice ends the run with nothing shared and nothing touched.
- Each risky step the brain flags (`confirm.request`: sending, deleting,
  paying, signing in) shows its summary on the card. The wait is the brain's
  countdown, at most 10 seconds. Anything but Approve is no.
- While a question is up, moving the mouse to the card and clicking it is the
  answer, not a takeover; Esc twice still stops everything.

The overlay is `src/win/overlay` (drawing vendored from
[carbongotfound/reach](https://github.com/carbongotfound/reach), MIT, see
[THIRD_PARTY.md](THIRD_PARTY.md)); what it decides is `src/consent_ui.rs`,
tested on any OS. The drive fixes above passed `tests/e2e_windows.rs` on a
real Windows 11 desktop (2026-12-16). The overlay itself has not been run on
a real desktop yet: it compiles for Windows and its decisions are tested
with fakes.

The session sends `platform: "windows"` in `session.create`, so the brain plans
ctrl shortcuts (`cmd` is the Windows key there), the safety gate confirms
Shift+Delete and checks other combos for risk, and typed text goes through
the Windows shell deny rules.

Coordinates: the client is per-monitor DPI aware (v2), so global points are
physical pixels and every display reports scale 1. Full-screen capture uses
the primary monitor (display 1). At startup, `--private APP` picks the monitor
showing the largest part of the app's topmost visible window. It stays on
that monitor for the session. If you move the app to another monitor, start
a new session there.

## Intelligent Reading with `freefall-reader` (L1)

A standalone local reader. Paste text, pick an installed voice and listen one sentence at a time. The current sentence is highlighted.

```powershell
cargo build --release --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader
.\clients\target\release\freefall-reader.exe          # open the window
.\clients\target\release\freefall-reader.exe --vozes  # list installed voices
.\clients\target\release\freefall-reader.exe --medir  # measure timings with audio muted
```

- **Controls.** Paste text into *Texto da aula*. Choose *Idioma* (language), *Voz* (voice) and *Velocidade* (speed, 0.75×, 1×, 1.25× or 1.5×). Press **Ouvir** to listen. **Pausar / Continuar** keeps your place, **Repetir frase** restarts the current sentence, **Próxima** advances and **Parar** or Esc stops and resets to the beginning. Changing voice or speed restarts the current sentence. Closing the window stops audio and releases the player.
- **Keyboard and screen readers.** Standard Windows controls follow tab order from text to language, voice, speed and the five buttons. Alt plus the underlined letter jumps to a control. The selection uses system colors and follows high contrast. *Frase atual* and “Frase X de Y” convey progress without relying on color or moving focus. The polite live region announces actions and errors once, skipping automatic sentence changes. The window is per-monitor DPI aware.
- **Speech.** `Windows.Media.SpeechSynthesis` synthesizes each sentence in memory. `Windows.Media.Playback.MediaPlayer` plays one sentence at a time on a dedicated audio thread with a fresh player per sentence. Generation numbers discard stale events. The synthesizer's `SpeakingRate` accepts 0.5 to 6.0. Voices come from Windows OneCore (Settings → Time & language → Speech). Narrator natural voices are unavailable through this API. If there is no pt-BR voice, the window explains installation without downloading or activating one. Changing voices changes pronunciation. It does not translate the text.
- **Text.** The reader accepts up to 100,000 Unicode characters. Longer input or a NUL character triggers an explanation and blocks playback. Sentence segmentation preserves decimals (2.5, 3,50), URLs, abbreviations (Dr., Sra., pág.) and initials (U.S.A.). Sentences longer than 500 characters split at a pause or space. The accessibility tree's 200-character limit does not apply.
- **Privacy.** No network, API key, engine or token is needed. Text is read literally without SSML, stays in process memory and is never written to logs, disk, the clipboard or other apps. The reader does not poll the clipboard, capture the screen, simulate input or register global shortcuts.
- **Code.** See `src/bin/reader.rs` for the entry point, `src/reader/mod.rs` for text, state and tests, `src/reader/voice.rs` for speech and `src/reader/window.rs` for the window. Only this binary receives the Common Controls 6 manifest from `build.rs`. Run offline logic tests with `cargo test --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader`.

## Tests and installation

Read the [project commands](../../README.md) and [Windows plan](../../docs/WINDOWS.md). Desktop testing requires an isolated environment and authorization. CI uses a simulated client for the protocol and a disposable machine for MSI validation.

The installer in `packaging/build-msi.ps1` bundles the client and engine with CPython 3.13 and verified dependencies. The Start menu shortcut opens the launcher in simulation mode. Build L1 separately. Never run two engines on the same port.
