**English** · [Português (Brasil)](PARIDADE.pt-BR.md)

# Skydiver for Windows parity contract

**Initial state • under validation.** The new codebase can evolve in parallel. Switching the daily-use installation is only recommended after proving the same results, protections, and recovery conditions on Windows. Do not lose features that the Windows client has already achieved, including independent reading.

## Sources and limits

- The product material provided in Portuguese, dated 14/12/2026, guides the experience scenarios below. HTML identification by SHA-256 `c1048e9c7ba278de3651e37d013a5588ea438542df8a80e2072d4d6bc9597399`. The file, media, scripts, and browsing data remain outside the project. A product description does not prove implementation or performance here.
- [Client inventory](CASOS-WINDOWS.md) with one item for each identified declaration. Names are clues to behavior. Also confirm preconditions, parameters, and assertions before considering a test ported. No checkbox is closed based on name similarity alone.
- The path check found all 102 engine files, 19 client core files, and 40 of 41 Windows client files under the same paths. The MSI definition file was renamed and adapted. There are 187 of 190 files from the Python suite. Presence does not guarantee identical content or functionality. These are comparisons against the integrated codebase, without incorporating open PRs.
- Three test modules for discontinued scripts had 22 functions. Added to these are two package manager publishing checks. Preserve their guarantees in the distribution criteria below. Two MSI tests were adapted for CI, and the publishing flow still needs to be tested. Do not count these items as passed.

## Acceptance scenarios

Each scenario must have a deterministic test with simulated components. When it involves hardware or UI, also record a trial on Windows with a disposable profile. Real input actions require explicit authorization. Use only synthetic content, without actually sending, deleting, or paying.

| ID | Flow and current state | Minimum proof of completion |
| --- | --- | --- |
| P01 | First launch, tray, and shortcut. Tray and local startup exist. | Launch from the menu, tray, and configurable shortcut. Resolve collisions, report microphone and screen, and allow cancellation. Restart with the correct options. |
| P02 | Text and voice. The tray processes one request at a time. | Dictate, correct via keyboard, and keep speaking in the same session. Preserve task and context. Show partial and final transcripts without duplicating commands. |
| P03 | Continuous vision and audio. Capture and discrete audio submission exist. | See the authorized window while speaking and acting. Test bounded queue, dropping old frames, DPI change, second monitor, disconnection, and resumption without repeating an action. Indicate when each sensor is on. |
| P04 | Response during the request. Proof pending. | Update intent or guidance while speech continues. Allow correction before acting. Never execute a sensitive effect from a partial hypothesis. |
| P05 | Navigation. Execution, UI Automation, and operating modes exist. | In a test app, open, locate, click, type, scroll, use shortcuts, and switch windows. Verify target and result after each step. Wait for slow screens and abort if the target disappears. Simulation and guide do not inject input. Background does not steal focus. |
| P06 | Visual teaching. Drawing and overlay exist. | In a test editor, teach how to add a mask, circle the control, and number steps. Adjust colors, contrast, and duration. Move or erase markings when the window changes. Do not recapture its own layer. |
| P07 | Intervention. Double Esc and input arbitration exist. | Stop via the button, the same start shortcut, or double Esc. Human movement takes priority. Flush the queue and release keys and buttons, including during confirmation or reconnection. Restart only on explicit intent. |
| P08 | Security. Authentication and confirmation card exist. | Reject sessions without credentials, non-loopback destinations, and invalid consent. Before sending, deleting, or paying, show action, destination, and effect. Deny by default on expiration, target change, or cancellation. Test page content attempting to issue commands. |
| P09 | End-to-end privacy. Audit pending. | Capture limited to selection, exclusion of protected fields, and blocking of sensitive screens. Do not persist media by default. Inspect temporary files, history, logs, and reports after a crash. Inform about external destination and retention before sending. Do not promise zero third-party retention. |
| P10 | Speed and cost. A [simulated trial](../BENCHMARKS.en.md) exists. | Control pointer pace and processing profile separately. Show usage and cost when known, allow a limit, and stop streaming on exit. Measure p50/p95 for speech, response, frame-to-action, cancellation, and completion over at least 30 repetitions per scenario, alongside accuracy and cost. |
| P11 | Companion, history, tasks, and routines. Partial support in the protocol. | Track, switch, and complete tasks, insert response with review, edit and clear memory, create and cancel routines. Recover the session without duplicating effects or sharing data between users. |
| P12 | Reading and accessibility. L1 implemented. | [Validate L1](superpowers/plans/leitura-inteligente/VALIDACAO.md), NVDA, 200%, high contrast, English, loss of audio output, and 30 minutes. Keep offline reading without depending on the assistant. Spoken assistant response and document reader are distinct flows. |
| P13 | Distribution. Standalone MSI, reader still separate. | On a clean VM, install, upgrade, fail, and roll back without losing the last working version. Reject missing packages, extra files, unexpected subfolders, wrong architecture, mismatched hashes, and untrusted signatures. Verify manifest, origin, shortcuts, reader availability, uninstallation, credentials, and repeatable migration. Publish only what CI has verified. |

## Protocol that needs to be demonstrated

Direction matters. [Rust contract](../clients/protocol/src/lib.rs) and [schema](../protocol/freefall-protocol.v1.json) define 19 outbound names and 15 inbound names. A declared constant does not prove a working flow.

| Direction | Observed behavior or pending item |
| --- | --- |
| Client → engine | There are references to `session.create`, `input.text.append`, `input.audio.end`, `computer.command.results`, `computer.input.nack`, `confirm.reply`, `client.state`, `media.frame.meta`, `ax.result`, and `ax.elements`. Verify emission and end-to-end effect. |
| Client → engine | Prove or implement `live.start`, `live.stop`, `task.activate`, `task.dismiss`, `task.finish`, `memory.set`, `routines.set`, `answer.insert`, and `draw.event`. |
| Engine → client | Specific decoding for `session.created`, `computer.label.updated`, `computer.commands`, `confirm.request`, `say`, `error`, `ax.query`, and `task.updated`. The [runner](../clients/core/src/runner.rs) handles terminal task states. Receiving text does not prove speech synthesis. |
| Engine → client | The generic decoder loses the content of `computer.safety.started`, `computer.safety.finished`, `ink.draw`, `clock.report`, `live.state`, `live.transcript`, and `live.activity`. The [session](../clients/core/src/session.rs) ignores the generic variant. Drawing via command is another path. |

The current capabilities list includes `ax.query`, `ax.elements`, and `draw`. Test and enable `live`, `voice.out`, `draw.visible`, and `routines` only with real support. Handle unknown messages without executing effects.

## Order for the executing agent

1. Check the [codebase](../README.md), the [Windows plan](WINDOWS.md), the branches, and the PRs. Run both suites. Classify each exclusion by platform, feature, dependency, or authorization. Repeat the four previously reported desktop trials in an authorized environment, without counting them in advance.
2. In a separate PR, create contract tests for all 34 events. Start with state, transcript, and activity in a simulated session, including invalid messages, shutdown, and reconnection. Propagate typed data all the way to the UI state. Preserve deny-by-default. No real capture in this stage.
3. Close the P07–P09 controls before expanding autonomy. Validate P01–P06 and P10–P12 through complete flows. Work on the reader in parallel only in independent files. Consolidate P13 after verifying the binaries.
4. For each deliverable, record W and P IDs, precondition, test, expected and actual results, version, SHA, environment, evidence without personal data, regression, and rollback. If any case has no equivalent, explain the difference and obtain a decision before closing. Keep all previously approved features.
