**English** · [Português (Brasil)](CODEX-WINDOWS.pt-BR.md)

# ChatGPT sign-in through Codex on Windows

## Decision

Enable the existing opt-in provider. The [Windows catalog already lists ChatGPT plan](../clients/windows/src/providers.rs#L79). The [engine already speaks JSON-RPC over stdio](../src/freefall/providers/chatgpt.py) to the user's Codex CLI, restricts tools and leaves credentials with the CLI. [ownership_issue](../src/freefall/providers/chatgpt.py#L152) relies on getuid and rejects Windows even before checking an explicit path. Discovery also looks for codex without .exe and the child environment needs a Windows review.

On 2026-12-16 the development PC reported ChatGPT sign-in with Codex CLI 0.160.1. In an empty directory, initialize → initialized → account/read with refreshToken=false returned type chatgpt. Windows reported a valid Authenticode signature from OpenAI OpCo, LLC on this binary. In the engine, ownership_issue was active and find_codex returned no candidate. The probe did not start a conversation, use inference or test voice. Plan limits apply. Sign-in does not automatically grant access to other API services.

## Work order

1. Validate the executable on Windows. Initially accept only a locally installed codex.exe at a verified absolute path. Consider %LOCALAPPDATA%/Programs/OpenAI/Codex/bin. Verify Authenticode and the authorized publisher under an explicit policy. Check owner and effective permissions of the file and directories against replacement by other users, including deletion through the parent. Verify the final target and reject unverified links or redirection. Fail closed. Avoid scripts, shell and working-directory lookup. Scope this change to Codex and review shared consumers in accounts.py.
2. Test a minimal child environment including profile discovery, SystemRoot, temp folders and trusted PATH. Keep API keys out. Distinguish missing CLI, unsupported version, signed out, wrong account type, quota exhaustion and timeout. Offer the official codex login flow on request. Never read auth.json or log the full account reply. Never silently switch to a paid provider.
3. In Guide, try fixture text first and then an authorized synthetic window. Preserve consent and tool restrictions. Block real input, shell and arbitrary file access. Discard replies after cancellation, target change or timeout. Close the process on exit.
4. Then benchmark local Portuguese transcription, L1 reading and local commands. Skip screen uploads for deterministic commands. For visual requests show what leaves the PC. Compare 30 pairs per scenario, p50/p95, accuracy and duplicate effects. Reject any action on a wrong target.

## Executor prompt

> Branch from origin/main as feat/windows-codex-trust. Read AGENTS.md, README.md and this guide. Deliver steps 1 and 2 first with trust, environment and account tests in tests/test_chatgpt_provider.py. Cover fake binaries, replaceable directories, PATH shadowing, signed out, errors and cancellation. Use a fake CLI in tests and a status-only local probe if signed in. Run the Windows README test block. Preserve tray, reader, real-control settings and other integrations. Open a PR with results and outstanding checks. Leave merge to the reviewer and steps 3 and 4 to separate PRs.

## References

- [Codex authentication](https://developers.openai.com/codex/auth/) · [App Server](https://developers.openai.com/codex/app-server/)
- [WinVerifyTrust](https://learn.microsoft.com/en-us/windows/win32/api/wintrust/nf-wintrust-winverifytrust) · [Windows file security](https://learn.microsoft.com/en-us/windows/win32/fileio/file-security-and-access-rights)
- [OpenSky · account/read](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/codex.js#L137) · [thread/start](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/codex.js#L231) · [Windows UI Automation](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/app/controls/windows.js#L372) · [Whisper](https://github.com/saadkamal/opensky/blob/e21370cffec58ee97a521790e34610ee16c8f688/docs/fast-voice.md#L29)
