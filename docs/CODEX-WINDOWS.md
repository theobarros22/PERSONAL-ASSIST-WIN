**English** · [Português (Brasil)](CODEX-WINDOWS.pt-BR.md)

# ChatGPT sign-in through Codex on Windows

## Sign in

Activate the environment in the [README](../README.md). Check the account without launching a browser.

```powershell
skydiver-for-windows codex-login --status
```

If the result is `Signed out`, run `skydiver-for-windows codex-login` and complete sign-in in your browser within three minutes. Check the status again. Exit code 0 means the CLI reported ChatGPT sign-in. Code 1 means the app could not confirm it. If Codex uses an API key, switch accounts in Codex first. The app preserves that credential.

Select **ChatGPT plan** in the existing tray menu. This option uses the default Windows profile's Codex session without requiring an API key. The provider checks the account type over the protocol before starting a conversation. Plan limits apply. Other services, including voice, may require separate access.

### Choosing the CLI

The [Windows module](../src/freefall/providers/windows_codex.py) checks the installation under `%LOCALAPPDATA%\Programs\OpenAI\Codex\bin` first, then the current user's registered package. An absolute `FREEFALL_CODEX_BIN` overrides discovery. A rejected override ends the search. Discovery never searches PATH, runs scripts or copies credentials. Keep restrictive permissions in place if validation fails.

The policy requires a local file, valid OpenAI Authenticode signature and restricted permissions. Directory checks for a package stop at the Windows-registered package root. Custom `CODEX_HOME` profiles are excluded. Signature verification uses the Windows revocation cache. Different versions, signers or permissions can cause rejection.

### Windows validation

On 2026-12-16 an additional write grant ruled out the per-user installation. The registered copy `0.178.0-alpha.5` passed. The command returned 0 for the existing session and 1 for an empty CLI state directory injected only in the test harness. The `chatgpt:default` provider completed `initialize`, `account/read` and `mcpServerStatus/list` and closed its child process. Interactive sign-in was simulated. No model turn, screen upload, desktop input or installation took place.

## Original diagnosis before implementation

Enable the existing opt-in provider. The [Windows catalog already lists ChatGPT plan](../clients/windows/src/providers.rs#L79). The [engine already speaks JSON-RPC over stdio](../src/freefall/providers/chatgpt.py) to the user's Codex CLI, restricts tools and leaves credentials with the CLI. ownership_issue relies on getuid and rejects Windows even before checking an explicit path. Discovery also looks for codex without .exe and the child environment needs a Windows review.

On 2026-12-16 the development PC reported ChatGPT sign-in with Codex CLI 0.160.1. In an empty directory, initialize → initialized → account/read with refreshToken=false returned type chatgpt. Windows reported a valid Authenticode signature from OpenAI OpCo, LLC on this binary. In the engine, ownership_issue was active and find_codex returned no candidate. The probe did not start a conversation, use inference or test voice. Plan limits apply. Sign-in does not automatically grant access to other API services.

## Work order

1. Validate the executable on Windows. Initially accept only a locally installed codex.exe at a verified absolute path. Consider %LOCALAPPDATA%/Programs/OpenAI/Codex/bin. Verify Authenticode and the authorized publisher under an explicit policy. Check owner and effective permissions of the file and directories against replacement by other users, including deletion through the parent. Verify the final target and reject unverified links or redirection. Fail closed. Avoid scripts, shell and working-directory lookup. Scope this change to Codex and review shared consumers in accounts.py.
2. Test a minimal child environment including profile discovery, SystemRoot, temp folders and trusted PATH. Keep API keys out. Distinguish missing CLI, unsupported version, signed out, wrong account type, quota exhaustion and timeout. Offer the official codex login flow on request. Never read auth.json or log the full account reply. Never silently switch to a paid provider.
3. In Guide, try fixture text first and then an authorized synthetic window. Preserve consent and tool restrictions. Block real input, shell and arbitrary file access. Discard replies after cancellation, target change or timeout. Close the process on exit.
4. Then benchmark local Portuguese transcription, L1 reading and local commands. Skip screen uploads for deterministic commands. For visual requests show what leaves the PC. Compare 30 pairs per scenario, p50/p95, accuracy and duplicate effects. Reject any action on a wrong target.

## Original assignment for steps 1 and 2 (implemented)

> Branch from origin/main as feat/windows-codex-trust. Read AGENTS.md, README.md and this guide. Deliver steps 1 and 2 first with trust, environment and account tests in tests/test_chatgpt_provider.py. Cover fake binaries, replaceable directories, PATH shadowing, signed out, errors and cancellation. Use a fake CLI in tests and a status-only local probe if signed in. Run the Windows README test block. Preserve tray, reader, real-control settings and other integrations. Open a PR with results and outstanding checks. Leave merge to the reviewer and steps 3 and 4 to separate PRs.

## References

- [Codex authentication](https://developers.openai.com/codex/auth/) · [App Server](https://developers.openai.com/codex/app-server/)
- [WinVerifyTrust](https://learn.microsoft.com/en-us/windows/win32/api/wintrust/nf-wintrust-winverifytrust) · [Windows file security](https://learn.microsoft.com/en-us/windows/win32/fileio/file-security-and-access-rights)
- [OpenSky · account/read](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/codex.js#L137) · [thread/start](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/codex.js#L231) · [Windows UI Automation](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/controls/windows.js#L372) · [Whisper](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/docs/fast-voice.md#L29)
