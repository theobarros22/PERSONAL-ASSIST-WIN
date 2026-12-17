**English** · [Português (Brasil)](REGISTROS-LOCAIS.pt-BR.md)

# Local session logs

The engine can keep a JSONL log of timings per session. It stays on this PC and is **off by default** for `run` and `serve`.

## Turn it on

Use the existing switch. Either one is enough:

- `log_sessions = true` in your user config (`~/.config/freefall/config.toml`) or `FREEFALL_LOG_SESSIONS=1`;
- `--runs-dir <folder>` on `run` or `serve`.

A `freefall.toml` in the working folder can't turn logging on, move it or change retention.

## Where it goes

| How it was turned on | Folder | File name |
| --- | --- | --- |
| `--runs-dir`, `runs_dir` or `FREEFALL_RUNS_DIR` | the folder you chose, used as given | `<session>.jsonl` |
| `log_sessions` only | **Windows:** `%LOCALAPPDATA%\Freefall\runs`; elsewhere: `<data_dir>/runs` | `freefall-run-<session>.jsonl` |

The folder no longer depends on where the command started. `./runs` is not used unless you pass it.

## What is stored

Numbers, booleans and fixed labels such as `status`, `mode`, `provider` and `backend`. A command keeps its verb (`type`, `click`) only. Typed text, task requests, prompts, model replies, spoken answers, errors, paths and config strings are written as `"[redacted]"`. Frames, audio and keys were never stored.

**Replay:** `skydiver-for-windows replay` still prints turns, statuses and the timing table. Text that used to be shown (the model's reply, the run summary, the full command line) now shows as `[redacted]` or just the verb. With no argument, replay opens the latest log in your chosen `runs_dir` or the managed folder.

## Windows permissions

- The app creates `%LOCALAPPDATA%\Freefall\runs` with a protected ACL that has one entry, for your account. Every log file gets the same ACL when it is created, before anything is written. The engine reads the ACL back through the open handle.
- `%LOCALAPPDATA%\Freefall` is shared with the tray (`brain.log`) and keeps its ACL.
- In a folder you chose that already exists, the folder keeps its ACL and each new log file is still owner-only. A chosen folder that doesn't exist yet is created owner-only.
- If the protection can't be confirmed, the engine writes nothing. This covers a volume that ignores ACLs, an existing managed `runs` folder with another ACL, a link or junction, or a missing `LOCALAPPDATA`. It prints `warning: session log disabled: ...` and doesn't look for another folder. To recover, delete or fix the folder yourself. The app never changes an existing ACL.
- Mode bits such as `0600` and `0700` prove nothing on Windows. They are only used on other systems.

## Retention

New logs in the **managed folder** are removed after `runs_retention_days` (default **7**; `0` keeps them). Cleanup runs when a new managed log is opened. It only touches regular files named `freefall-run-*.jsonl` directly in that folder that have one link. These are never removed:

- logs in a folder you chose;
- logs written before this change, including any old `./runs`. Delete them by hand if you don't need them; they may contain typed text;
- other files, subfolders, symbolic links, junctions and hard-linked files.
