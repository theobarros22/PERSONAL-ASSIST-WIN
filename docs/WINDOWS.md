**English** · [Português (Brasil)](WINDOWS.pt-BR.md)

# Windows work plan

The deliverable is a Windows x64 application. The completion criterion is usage on a PC with evidence that it works. Use only `main` from this repository and the PRs of this project as the source of work.

The [parity contract](PARIDADE.md) defines the replacement criteria and the PR order. Also see the [case inventory](CASOS-WINDOWS.md).

See the [vision, voice, and routines trials](VISAO-E-ROTINAS.md) to reproduce the gaps and choose the next PR.

## What the first version preserves

| Area | Where to check | How to detect regression |
| --- | --- | --- |
| Local brain, protocol, and session protection | `src/freefall`, `clients/core/src/transport.rs`, `protocol` | Fake client on loopback. Reject missing or incorrect credentials before events. |
| Voice and tray | `clients/windows/src/win/tray.rs`, `win/creds.rs` | Test with a disposable profile and demo provider. Confirm startup, reconnection, and termination of the right process. |
| Consent, pause, and cancellation | `clients/windows/src/consent_ui.rs`, `win/overlay` | Simulate approve, deny, expire, cancel, and connection loss. A refusal prevents the action. |
| Local reading | `clients/windows/src/reader` | Repeat [V01 to V06](superpowers/plans/leitura-inteligente/VALIDACAO.md) with test text. The reader must work without a brain or network. |
| Packaging | `clients/windows/packaging`, `scripts/windows_lock.py` | Build, install, check the menu, and remove only on a disposable machine. Verify name, directory, links, and product identifier. |

## Execution order

1. **Freeze the baseline**. Record the SHA and the Python, Rust, and MSI results. Check the skipped cases in `tests/conftest.py` and desktop tests that return early. Verify simulated mode before any real action.
2. **Prove the Windows experience**. Validate L1 with NVDA, 200% scaling, high contrast, English voice, device loss, and 30-minute continuous reading. Record each case separately. Only then move on to selection reading triggered by explicit user action.
3. **Validate integration**. Verify that the tray opens the right brain and uses the session credential. Test cancellation and the confirmation card with simulations. Do not enable real input without authorization. In its own PR, study binding the token to the owning process and prove isolation between profiles.
4. **Prepare distribution**. Include the reader in the installer in a separate PR, validate shortcuts, and detect PATH collisions. Plan a reversible migration of settings, credentials, and technical identifiers. Only enable update distribution after validating our own signing and access to the release channel. The repository is private, the updater does not send credentials, and the list of verification keys starts empty.
5. **Expand per validated flow**. Close protocol, accessibility, and security gaps one at a time. Prioritize studying pages and documents, on-demand OCR, and reading resumption. Separate literal reading, translation, and explanation. The user chooses what may leave the device.

## Limits and rollback

The new MSI identity separates product, installation folder, shortcuts, and components. Some technical names, port 8765, protocol identifiers, and per-user storage are still shareable. Repository separation does not isolate data at runtime. Do not install side by side in the daily-use profile. Use a VM or disposable profile, one instance at a time and without real keys.

The version in use remains untouched. If a test fails, terminate only the processes started in the disposable environment and discard that environment. To undo an integrated change, use a revert PR. Preserve settings, the working binary, and user history.

## Record per delivery

Report SHA, Windows edition, Python/Rust version, command, success, failure, and exclusion counts, manual evidence, limitation, and next step. Do not include tokens, audio, personal text, or user captures.
