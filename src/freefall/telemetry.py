# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""Local-only JSONL log of timings and events. Nothing ever leaves the machine.

Off unless asked for: `log_sessions = true` (user config or
FREEFALL_LOG_SESSIONS=1) or `--runs-dir` turns it on for `run` and `serve`.
One file per session. Each line is a JSON object with `t` (session seconds),
`type` and fields. Frames are not stored, only their sizes and timestamps.

Records are redacted before they are written (`redact`): numbers, booleans and
a short list of fixed labels stay; typed text, prompts, model replies, said
lines, errors and paths become "[redacted]", and a command keeps only its
verb. Without an explicit `runs_dir` the log goes to an app-managed folder
(`managed_runs_dir`): on Windows %LOCALAPPDATA%\\Freefall\\runs with an
owner-only ACL; if that protection cannot be confirmed nothing is written.
Logs older than `runs_retention_days` are removed from that folder only.
"""

from __future__ import annotations

import json
import os
import re
import stat
import sys
import time
import uuid
from codecs import BOM_UTF8
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from .clock import SessionClock
from .config import DEFAULT_RUNS_DIR

REDACTED = "[redacted]"
# String values kept as written: fixed labels chosen by the code, never text
# from the user, the screen or a model.
PUBLIC_STRINGS = frozenset(
    {
        "backend",
        "decider",
        "instant",
        "kind",
        "mode",
        "provider",
        "result",
        "status",
        "task_id",
        "version",
        "via",
    }
)
# A command line ("type hunter2", "click 'Pay now'") keeps its verb only.
VERB_KEYS = frozenset({"command", "line"})
_VERB = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,31}")

# App-managed logs: only files with this name in the managed folder are ever
# removed by retention. Logs in a folder the user chose are never removed.
MANAGED_PREFIX = "freefall-run-"
_MANAGED_NAME = re.compile(re.escape(MANAGED_PREFIX) + r"[A-Za-z0-9_-]{1,80}\.jsonl")
DAY_S = 86400.0


def redact(value: Any, key: str = "") -> Any:
    """What of an event field may be stored (see the module docstring)."""
    if value is None or isinstance(value, bool | int | float):
        return value
    if isinstance(value, dict):
        return {str(k): redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [redact(v, key) for v in value]
    if isinstance(value, str):
        if key in PUBLIC_STRINGS:
            return value
        if key in VERB_KEYS:
            m = _VERB.match(value.strip())
            return m.group(0) if m else REDACTED
        return REDACTED if value else value
    return REDACTED


def managed_runs_dir(data_dir: str | Path) -> Path:
    """The app's own runs folder, independent of the working directory."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA", "")
        if not base or not Path(base).is_absolute():
            raise PermissionError("LOCALAPPDATA is not set to an absolute path")
        return Path(base) / "Freefall" / "runs"
    return Path(data_dir).expanduser() / "runs"


def prune_managed_runs(folder: str | Path, max_age_s: float, now: float | None = None) -> list[Path]:
    """Remove this app's own logs older than `max_age_s` from `folder`.

    Only regular, single-link files named freefall-run-*.jsonl directly in
    `folder`. Other files, subfolders, links and older logs are kept."""
    removed: list[Path] = []
    if max_age_s <= 0:
        return removed
    cutoff = (time.time() if now is None else now) - max_age_s
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return removed
    for entry in entries:
        if not _MANAGED_NAME.fullmatch(entry.name):
            continue
        try:
            # os.lstat, not entry.stat(): on Windows DirEntry leaves st_nlink at 0.
            st = os.lstat(entry.path)
        except OSError:
            continue
        reparse = getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        if not stat.S_ISREG(st.st_mode) or reparse or st.st_nlink != 1 or st.st_mtime >= cutoff:
            continue
        try:
            os.unlink(entry.path)
        except OSError:
            continue
        removed.append(Path(entry.path))
    return removed


def _warn(message: str) -> None:
    print(f"warning: {message}", file=sys.stderr, flush=True)


class Telemetry:
    def __init__(
        self,
        runs_dir: str | Path | None,
        clock: SessionClock,
        session_id: str | None = None,
        enabled: bool = True,
        *,
        redact: bool = True,
        managed: bool = False,
        retention_s: float = 0.0,
        now: Callable[[], float] = time.time,
        warn: Callable[[str], None] = _warn,
    ):
        self.clock = clock
        self.session_id = session_id or time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
        self.redact = redact
        self.managed = managed
        self.enabled = False
        self.path: Path | None = None
        self._fh = None
        if not enabled or runs_dir is None:
            return
        d = Path(runs_dir)
        name = f"{MANAGED_PREFIX}{self.session_id}.jsonl" if managed else f"{self.session_id}.jsonl"
        try:
            if sys.platform == "win32":
                fd = self._open_windows(d, name, managed)
            else:
                # A new runs dir and every log are owner-only. An existing
                # dir keeps the mode its owner gave it.
                d.mkdir(mode=0o700, parents=True, exist_ok=True)
                fd = os.open(d / name, os.O_CREAT | os.O_EXCL | os.O_APPEND | os.O_WRONLY, 0o600)
        except OSError as exc:
            # Fail closed: no log, and no other folder is tried.
            warn(f"session log disabled: {exc}")
            return
        if managed:
            prune_managed_runs(d, retention_s, now())
        self.path = d / name
        self._fh = os.fdopen(fd, "a", encoding="utf-8")
        self.enabled = True

    @staticmethod
    def _open_windows(d: Path, name: str, managed: bool) -> int:
        import pywintypes

        from .windows_acl import create_private_append, ensure_private_dir

        try:
            # The tray shares the parent. Verify managed directories even
            # when they exist, but preserve a chosen existing folder's ACL.
            if managed or not d.is_dir():
                d.parent.mkdir(parents=True, exist_ok=True)
                ensure_private_dir(d)
            return create_private_append(d / name)
        except pywintypes.error as exc:
            # pywin32 errors do not inherit OSError. Disable only logging.
            raise OSError(f"Windows log protection failed (code {exc.winerror})") from None

    def event(self, type_: str, **fields: Any) -> None:
        if not self._fh:
            return
        if self.redact:
            fields = redact(fields)
        rec = {"t": round(self.clock.now(), 4), "type": type_, **fields}
        self._fh.write(json.dumps(rec, default=str) + "\n")
        self._fh.flush()

    def close(self) -> None:
        if self._fh:
            self._fh.close()
            self._fh = None


def session_telemetry(
    cfg: Any, clock: SessionClock, session_id: str | None = None, *, enabled: bool | None = None
) -> Telemetry:
    """The session log `cfg` asks for: off unless `log_sessions`; in the
    chosen `runs_dir`, else the app-managed folder with retention."""
    on = bool(getattr(cfg, "log_sessions", False)) if enabled is None else enabled
    if not on:
        return Telemetry(None, clock, session_id, enabled=False)
    days = float(getattr(cfg, "runs_retention_days", 0) or 0)
    if runs_dir_chosen(cfg):
        return Telemetry(cfg.runs_dir, clock, session_id)
    try:
        folder = managed_runs_dir(cfg.data_dir)
    except OSError as exc:
        _warn(f"session log disabled: {exc}")
        return Telemetry(None, clock, session_id, enabled=False)
    return Telemetry(folder, clock, session_id, managed=True, retention_s=days * DAY_S)


def runs_dir_chosen(cfg: Any) -> bool:
    """Did the user pick runs_dir (flag, environment, config)? The default
    "runs" was relative to whatever folder the program started in."""
    return bool(getattr(cfg, "runs_dir_explicit", False)) or cfg.runs_dir != DEFAULT_RUNS_DIR


class RunRecordError(ValueError):
    def __init__(self, line: int, message: str, *, unterminated: bool = False) -> None:
        super().__init__(f"line {line}: {message}")
        self.unterminated = unterminated


def iter_run(path: str | Path) -> Iterator[dict[str, Any]]:
    """Read events in order, identifying a possibly interrupted final write."""
    with Path(path).open("rb") as fh:
        for lineno, row in enumerate(fh, 1):
            # Windows PowerShell may prepend a BOM to the file, never to each record.
            if lineno == 1:
                row = row.removeprefix(BOM_UTF8)
            if not row.strip():
                continue
            unterminated = not row.endswith(b"\n")
            # Decode each record separately so a partial UTF-8 sequence at EOF
            # does not prevent earlier records from being read.
            try:
                line = row.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise RunRecordError(
                    lineno,
                    "invalid UTF-8",
                    unterminated=unterminated and exc.reason == "unexpected end of data",
                ) from None
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                raise RunRecordError(lineno, "invalid JSON record", unterminated=unterminated) from None
            if not isinstance(record, dict) or not isinstance(record.get("type"), str):
                raise RunRecordError(lineno, "expected an event object with a string type")
            yield record


def read_run(path: str | Path) -> list[dict[str, Any]]:
    return list(iter_run(path))
