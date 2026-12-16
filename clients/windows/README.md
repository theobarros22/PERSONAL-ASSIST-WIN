# Personal Assist Win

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

Esc twice may not reach Personal Assist Win while a window running as administrator
has focus: Windows does not pass input meant for an elevated window to a
non-elevated process's hooks. Click a normal window first, or close the
terminal running `freefall-windows`. The client says so before the first frame.

## Consent: drive mode and confirmations

An on-screen overlay asks before the agent uses your real mouse and keyboard.
It is one click-through, topmost window that never takes focus and is left
out of screen capture, so the brain never sees it. It shows the agent's own
pointer with a small tag ("Clicking", "Typing", "Needs your OK", "Done") and,
when a question is waiting, a card with **Approve** and **Deny**.

- `--mode drive` asks once, before anything is shared: "Let Personal Assist Win use your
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

## Leitura Inteligente: `freefall-reader` (L1)

Um leitor local, separado do cliente: cole um texto, escolha uma voz
instalada e ouça frase por frase, com a frase atual destacada.

```powershell
cargo build --release --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader
.\clients\target\release\freefall-reader.exe          # abre a janela
.\clients\target\release\freefall-reader.exe --vozes  # lista as vozes instaladas
.\clients\target\release\freefall-reader.exe --medir  # mede tempos, sem som
```

- **Uso.** Cole o texto no campo *Texto da aula*, escolha *Idioma*, *Voz* e
  *Velocidade* (0,75x, 1,0x, 1,25x, 1,5x) e pressione **Ouvir**. **Pausar /
  Continuar** mantém a posição, **Repetir frase** recomeça a frase atual,
  **Próxima** avança, **Parar** (ou Esc) interrompe e volta ao início. Mudar
  voz ou velocidade durante a leitura recomeça a frase atual com a nova
  escolha. Fechar a janela silencia o áudio e libera o player.
- **Teclado e leitores de tela.** Só controles padrão do Windows. Tab segue
  texto, idioma, voz, velocidade e os cinco botões; Alt mais a letra
  sublinhada vai direto ao controle. O destaque é a seleção do campo (cor do
  sistema, segue o alto contraste), repetido em *Frase atual* e em
  "Frase X de Y" (texto, não só cor), e nunca muda o foco. A linha de estado
  é uma live region educada: ações e erros são anunciados uma vez; o avanço
  automático de frase, não. Ciente de DPI por monitor (200%).
- **Voz.** `Windows.Media.SpeechSynthesis` gera a frase atual em memória e
  `Windows.Media.Playback.MediaPlayer` toca. Só uma frase por vez, numa
  thread de áudio própria, com um player por frase; cada ordem tem um número
  de geração e eventos de gerações antigas são descartados. A velocidade é o
  `SpeakingRate` do sintetizador (a API aceita 0,5 a 6,0). As vozes são as
  OneCore instaladas no Windows (Configurações > Hora e idioma > Fala); as
  vozes "naturais" do Narrador não aparecem nesta API. Sem voz pt-BR, a
  janela avisa como instalar; nada é baixado ou ativado sozinho. Escolher
  uma voz brasileira para um texto em inglês muda a pronúncia, não traduz.
- **Texto.** Até 100.000 caracteres Unicode (não bytes). Acima disso, ou com
  caractere NUL, a janela explica e não lê nada: não há corte silencioso. A
  segmentação separa parágrafos e frases e preserva números decimais
  (2.5, 3,50), URLs, abreviações (Dr., Sra., pág.) e siglas (U.S.A.); frases
  com mais de 500 caracteres são divididas numa pausa ou num espaço. O
  limite de 200 caracteres da árvore de acessibilidade não se aplica aqui.
- **Privacidade.** Sem rede, sem chave, sem brain, sem token. O texto é lido
  literalmente (sem SSML), fica só na memória deste processo e não vai para
  log, disco, área de transferência ou outro programa. O leitor não lê a área
  de transferência por conta própria, não captura a tela, não simula teclado
  ou mouse e não registra atalhos globais.
- **Código.** `src/bin/reader.rs` (entrada), `src/reader/mod.rs` (texto,
  estados e testes, compila em qualquer SO), `src/reader/voice.rs` (voz) e
  `src/reader/window.rs` (janela). `build.rs` embute, só neste binário, o
  manifesto dos Common Controls 6 (visual atual dos controles).
  `cargo test --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader`
  roda os testes da lógica em qualquer SO, offline.

## Testes e instalação

Consulte os [comandos do projeto](../../README.md) e o [plano Windows](../../docs/WINDOWS.md). O teste de desktop exige ambiente dedicado e autorização. A CI usa o cliente simulado para o protocolo e uma máquina descartável para validar o MSI.

O instalador em `packaging/build-msi.ps1` empacota o cliente e o brain com CPython 3.13 e dependências verificadas. O atalho do menu Iniciar abre o lançador em modo de simulação. O leitor L1 é compilado separadamente. Não execute dois brains na mesma porta.
