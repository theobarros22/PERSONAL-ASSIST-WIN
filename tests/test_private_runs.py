# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""M3: session logs are opt-in, redacted, app-managed and short-lived.

Synthetic data only: a scripted planner, a fake screen, temporary folders.
"""

import json
import os
import sys
import time
from pathlib import Path

import pytest

from freefall import cli
from freefall.clock import SessionClock
from freefall.config import load_config
from freefall.providers.fake import FakeProvider
from freefall.telemetry import (
    MANAGED_PREFIX,
    REDACTED,
    Telemetry,
    managed_runs_dir,
    prune_managed_runs,
    read_run,
    redact,
    session_telemetry,
)
from test_voice_local import _fake_capture

SECRET = "hunter2-SYNTH-7731"
TASK = "pay invoice SYNTH-TASK-5521"
SCRIPT = f'type "{SECRET}"\ndone "typed {SECRET} for you"\n'


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A temporary profile: app data and LOCALAPPDATA live under tmp_path."""
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "LocalAppData"))
    (tmp_path / "LocalAppData").mkdir()
    (tmp_path / "empty.toml").write_text("", encoding="utf-8")
    for env in ("FREEFALL_RUNS_DIR", "FREEFALL_LOG_SESSIONS", "FREEFALL_RUNS_RETENTION_DAYS"):
        monkeypatch.delenv(env, raising=False)
    return tmp_path


def _managed(home: Path) -> Path:
    return managed_runs_dir(home / "data")


def _all_files(root: Path) -> list[Path]:
    return [p for p in root.rglob("*") if p.is_file()]


def _run(monkeypatch, home, *argv, **cfg_fields):
    _fake_capture(monkeypatch)
    planner = FakeProvider(script=SCRIPT)
    monkeypatch.setattr("freefall.providers.get_provider", lambda *_: planner)
    real = cli.load_config

    def config(path, overrides):
        cfg = real(home / "empty.toml" if path is None else path, overrides)
        cfg.provider, cfg.decider, cfg.data_dir, cfg.max_turns = "fake:scripted", "fake", str(home / "data"), 3
        for k, v in cfg_fields.items():
            setattr(cfg, k, v)
        return cfg

    monkeypatch.setattr(cli, "load_config", config)
    assert cli.main(["run", "--text", TASK, "--no-tap", *argv]) == 0


# ------------------------------------------------------------ CLI: opt-in only
def test_cli_run_writes_no_session_log_by_default(home, monkeypatch, capsys):
    _run(monkeypatch, home)
    assert "session log: off" in capsys.readouterr().out
    assert not (home / "work" / "runs").exists()
    assert not [p for p in _all_files(home) if p.suffix == ".jsonl"]


def test_cli_run_with_log_sessions_uses_the_managed_folder_not_the_cwd(home, monkeypatch):
    _run(monkeypatch, home, log_sessions=True)
    assert not (home / "work" / "runs").exists()
    logs = list(_managed(home).glob(f"{MANAGED_PREFIX}*.jsonl"))
    assert len(logs) == 1
    events = read_run(logs[0])
    assert [e["type"] for e in events][0] == "session"
    assert any(e["type"] == "run_done" and e["status"] == "done" for e in events)


def test_cli_run_with_an_explicit_runs_dir_keeps_that_folder(home, monkeypatch):
    chosen = home / "chosen"
    _run(monkeypatch, home, "--runs-dir", str(chosen))
    logs = list(chosen.glob("*.jsonl"))
    assert len(logs) == 1 and not logs[0].name.startswith(MANAGED_PREFIX)
    assert not _managed(home).exists()


def test_cli_run_log_holds_metrics_but_no_typed_text_prompt_or_reply(home, monkeypatch):
    _run(monkeypatch, home, log_sessions=True)
    (log,) = _managed(home).glob("*.jsonl")
    raw = log.read_text(encoding="utf-8")
    for private in (SECRET, "SYNTH-TASK", str(home), "typed "):
        assert private not in raw
    events = read_run(log)
    timings = [e for e in events if e["type"] == "timing"]
    assert [t["command"] for t in timings] == ["type", "done"]
    assert all(isinstance(v, int | float | type(None)) for t in timings for v in t["clocks"].values())
    done = next(e for e in events if e["type"] == "turn_done")
    assert done["text"] == REDACTED and isinstance(done["commands"], int)


def test_changing_directory_does_not_move_the_managed_folder(home, monkeypatch):
    first = session_telemetry(_cfg(home, log_sessions=True), SessionClock())
    other = home / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    second = session_telemetry(_cfg(home, log_sessions=True), SessionClock())
    first.close()
    second.close()
    assert first.path.parent == second.path.parent == _managed(home)
    assert not list(other.iterdir()) and not (home / "work" / "runs").exists()


def _cfg(home, **fields):
    cfg = load_config(home / "empty.toml")
    cfg.data_dir = str(home / "data")
    for k, v in fields.items():
        setattr(cfg, k, v)
    return cfg


# -------------------------------------------------------------- redaction
def test_redaction_keeps_numbers_labels_and_verbs_only():
    record = redact(
        {
            "text": "click 'Pay now'",
            "raw": f'type "{SECRET}"',
            "line": f'type "{SECRET}"',
            "command": "key cmd+v",
            "said": [SECRET],
            "answers": [{"backend": "local", "risk": 0.2, "reason": SECRET}],
            "config": {"fps": 4, "provider": "fake", "data_dir": "D:/profile-SYNTH/.freefall"},
            "error": f"HTTP 400: {SECRET}",
            "status": "done",
            "turn": 2,
            "live": False,
            "clocks": {"total": 12.5, "line": None},
        }
    )
    assert SECRET not in json.dumps(record) and "profile-SYNTH" not in json.dumps(record)
    assert record["line"] == "type" and record["command"] == "key"
    assert record["text"] == record["raw"] == record["error"] == REDACTED
    assert record["answers"] == [{"backend": "local", "risk": 0.2, "reason": REDACTED}]
    assert record["config"] == {"fps": 4, "provider": "fake", "data_dir": REDACTED}
    assert (record["status"], record["turn"], record["live"]) == ("done", 2, False)
    assert record["clocks"] == {"total": 12.5, "line": None}


@pytest.mark.parametrize("text", ["-example", ".example"])
def test_redaction_uses_the_same_verb_boundary_as_the_parser(text):
    from freefall.commands import parse_line

    cmd = parse_line("type" + text)
    assert cmd.verb == "type" and cmd.args["text"] == text
    assert redact({"command": cmd.raw, "line": cmd.raw}) == {"command": "type", "line": "type"}


def test_serve_session_log_is_redacted_and_managed(home, monkeypatch):
    import asyncio

    from test_routines import app

    async def go():
        async with app(home, monkeypatch) as client:
            await client.ask(f"type {SECRET}")
            return client.session.telemetry.path

    # test_routines.App pins runs_dir under tmp_path: an explicit choice.
    path = asyncio.run(go())
    assert path.parent == home / "logs" and SECRET not in path.read_text(encoding="utf-8")
    assert cli.main(["replay", str(path)]) == 0


def test_serve_without_runs_dir_uses_the_managed_folder(home, monkeypatch):
    from freefall.server.session import Session

    s = Session(_cfg(home, log_sessions=True), object())
    s.telemetry.event("timing", command=f"type {SECRET}", turn=0)
    s.telemetry.close()
    assert s.telemetry.path.parent == _managed(home)
    assert s.telemetry.path.name == f"{MANAGED_PREFIX}{s.id}.jsonl"
    assert SECRET not in s.telemetry.path.read_text(encoding="utf-8")


# ----------------------------------------------------------- fail closed
def test_a_protection_failure_writes_nothing_and_tries_no_other_folder(home, monkeypatch, capsys):
    import freefall.telemetry as telemetry

    def refuse(*_a, **_k):
        raise PermissionError("simulated: private log requires Windows ACLs")

    if sys.platform == "win32":
        monkeypatch.setattr(telemetry.Telemetry, "_open_windows", staticmethod(refuse))
    else:
        monkeypatch.setattr(telemetry.os, "open", refuse)
    t = session_telemetry(_cfg(home, log_sessions=True), SessionClock())
    t.event("turn_done", text=SECRET)
    t.close()
    assert t.path is None and not t.enabled
    assert "session log disabled" in capsys.readouterr().err
    assert not [p for p in _all_files(home) if p.suffix == ".jsonl"]


# ------------------------------------------------------------- retention
def _age(path: Path, mtime: float) -> None:
    os.utime(path, (mtime, mtime))


def test_retention_removes_only_old_app_managed_logs(tmp_path):
    now = 1_900_000_000.0
    day = 86400.0
    folder = tmp_path / "runs"
    folder.mkdir()
    old = folder / f"{MANAGED_PREFIX}old.jsonl"
    fresh = folder / f"{MANAGED_PREFIX}fresh.jsonl"
    legacy = folder / "20260101-000000-abcdef.jsonl"  # an older, unmanaged log
    foreign = folder / "notes.txt"
    sub = folder / f"{MANAGED_PREFIX}dir.jsonl"
    sub.mkdir()
    for p in (old, fresh, legacy, foreign):
        p.write_text("{}\n", encoding="utf-8")
    for p in (old, legacy, foreign, sub):
        _age(p, now - 30 * day)
    _age(fresh, now - 1 * day)
    outside = tmp_path / "outside.jsonl"
    outside.write_text("{}\n", encoding="utf-8")
    _age(outside, now - 30 * day)

    removed = prune_managed_runs(folder, 7 * day, now)
    assert removed == [old]
    assert all(p.exists() for p in (fresh, legacy, foreign, sub, outside))


def test_retention_keeps_links_and_hard_linked_files(tmp_path):
    now = 1_900_000_000.0
    folder = tmp_path / "runs"
    folder.mkdir()
    target = tmp_path / "kept.jsonl"
    target.write_text("{}\n", encoding="utf-8")
    _age(target, now - 90 * 86400)
    hard = folder / f"{MANAGED_PREFIX}hard.jsonl"
    try:
        os.link(target, hard)
    except OSError:
        pytest.skip("hard links unsupported here")
    links = [hard]
    try:
        soft = folder / f"{MANAGED_PREFIX}soft.jsonl"
        soft.symlink_to(target)
        links.append(soft)
    except OSError:
        pass  # Windows without the symlink privilege
    if os.utime in os.supports_follow_symlinks:
        for p in links:
            os.utime(p, (now - 90 * 86400, now - 90 * 86400), follow_symlinks=False)
    assert prune_managed_runs(folder, 7 * 86400, now) == []
    assert target.exists() and all(os.path.lexists(p) for p in links)


def test_retention_is_off_at_zero_and_never_runs_on_a_chosen_folder(home):
    now = 1_900_000_000.0
    folder = home / "chosen"
    folder.mkdir()
    old = folder / f"{MANAGED_PREFIX}old.jsonl"
    old.write_text("{}\n", encoding="utf-8")
    _age(old, now - 365 * 86400)
    assert prune_managed_runs(folder, 0, now) == []
    t = session_telemetry(_cfg(home, log_sessions=True, runs_dir=str(folder)), SessionClock())
    t.close()
    assert old.exists()


def test_a_new_managed_log_prunes_with_the_configured_retention(home):
    managed = _managed(home)
    first = session_telemetry(_cfg(home, log_sessions=True), SessionClock())
    first.close()
    fixed = time.time()
    _age(first.path, fixed - 30 * 86400)
    second = Telemetry(managed, SessionClock(), managed=True, retention_s=7 * 86400, now=lambda: fixed)
    second.close()
    assert not first.path.exists() and second.path.exists()


def test_retention_days_setting_is_validated_and_untrusted_in_cwd_config(home, monkeypatch, capsys):
    from freefall.config import ConfigError

    monkeypatch.setenv("FREEFALL_RUNS_RETENTION_DAYS", "-1")
    with pytest.raises(ConfigError, match="runs_retention_days"):
        load_config(home / "empty.toml")
    monkeypatch.delenv("FREEFALL_RUNS_RETENTION_DAYS")
    (home / "work" / "freefall.toml").write_text(
        'runs_retention_days = 0\nlog_sessions = true\nruns_dir = "repo-runs"\n', encoding="utf-8"
    )
    monkeypatch.setattr("freefall.config.CONFIG_PATHS", [Path("freefall.toml")])
    cfg = load_config()
    assert (cfg.runs_retention_days, cfg.log_sessions, cfg.runs_dir) == (7, False, "runs")
    assert "runs_retention_days" in capsys.readouterr().err


# ------------------------------------------------------------- replay
def test_replay_defaults_to_the_managed_folder(home, monkeypatch, capsys):
    monkeypatch.setattr("freefall.config.CONFIG_PATHS", [])
    monkeypatch.setenv("FREEFALL_DATA_DIR", str(home / "data"))
    t = session_telemetry(_cfg(home, log_sessions=True), SessionClock())
    t.event("run_done", status="done", summary=SECRET)
    t.close()
    assert cli.main(["replay"]) == 0
    out = capsys.readouterr().out
    assert str(t.path) in out and SECRET not in out


# ---------------------------------------------- Windows: effective ACLs
win = pytest.mark.skipif(sys.platform != "win32", reason="Windows ACLs")


def _owner_only(path: Path, *, inherit: bool) -> bool:
    import win32con
    import win32file

    from freefall.windows_acl import is_owner_only

    h = win32file.CreateFile(
        str(path),
        win32con.READ_CONTROL,
        win32file.FILE_SHARE_READ | win32file.FILE_SHARE_WRITE | win32file.FILE_SHARE_DELETE,
        None,
        win32con.OPEN_EXISTING,
        win32file.FILE_FLAG_BACKUP_SEMANTICS,
        None,
    )
    try:
        return is_owner_only(h, inherit=inherit)
    finally:
        h.Close()


@win
def test_windows_managed_folder_and_log_are_owner_only_from_creation(home):
    t = session_telemetry(_cfg(home, log_sessions=True), SessionClock())
    t.event("x", n=1)
    t.close()
    assert t.path.parent == home / "LocalAppData" / "Freefall" / "runs"
    assert _owner_only(t.path.parent, inherit=True)
    assert _owner_only(t.path, inherit=False)
    assert b"\r\r" not in t.path.read_bytes() and read_run(t.path)[0]["n"] == 1
    # The shared Freefall folder (tray's brain.log) keeps its inherited ACL.
    assert not _owner_only(t.path.parent.parent, inherit=True)


@win
def test_windows_refuses_a_preexisting_shared_runs_folder(home, capsys):
    shared = home / "LocalAppData" / "Freefall" / "runs"
    shared.mkdir(parents=True)  # inherited, wider ACL
    t = session_telemetry(_cfg(home, log_sessions=True), SessionClock())
    assert t.path is None and not list(shared.iterdir())
    assert "not owner-only" in capsys.readouterr().err
    assert not _owner_only(shared, inherit=True)  # not relabelled


@win
def test_windows_chosen_existing_folder_keeps_its_acl_but_the_log_is_private(home):
    chosen = home / "chosen"
    chosen.mkdir()
    t = session_telemetry(_cfg(home, log_sessions=True, runs_dir=str(chosen)), SessionClock())
    t.close()
    assert _owner_only(t.path, inherit=False) and not _owner_only(chosen, inherit=True)


@win
def test_windows_ignored_security_attributes_fail_closed(home, monkeypatch, capsys):
    import pywintypes

    from freefall import windows_acl

    monkeypatch.setattr(windows_acl, "owner_only_security_attributes", lambda **_: pywintypes.SECURITY_ATTRIBUTES())
    t = session_telemetry(_cfg(home, log_sessions=True, runs_dir=str(home / "chosen")), SessionClock())
    assert t.path is None
    assert "session log disabled" in capsys.readouterr().err
    assert not [p for p in _all_files(home) if p.suffix == ".jsonl"]


@win
def test_windows_without_localappdata_writes_nothing(home, monkeypatch, capsys):
    monkeypatch.delenv("LOCALAPPDATA")
    t = session_telemetry(_cfg(home, log_sessions=True), SessionClock())
    assert t.path is None and "LOCALAPPDATA" in capsys.readouterr().err


@win
def test_windows_existing_log_disables_recording_without_overwriting(tmp_path, capsys):
    existing = tmp_path / "same.jsonl"
    existing.write_bytes(b"original")
    log = Telemetry(tmp_path, SessionClock(), "same")
    log.event("ignored")
    log.close()
    assert not log.enabled and log.path is None
    assert existing.read_bytes() == b"original"
    assert "session log disabled" in capsys.readouterr().err


@win
def test_windows_denied_acl_check_disables_recording(tmp_path, monkeypatch, capsys):
    import pywintypes

    from freefall import windows_acl

    def denied(handle):
        raise pywintypes.error(5, "GetSecurityInfo", "access denied")

    monkeypatch.setattr(windows_acl, "is_owner_only", denied)
    log = Telemetry(tmp_path, SessionClock(), "denied")
    assert not log.enabled and log.path is None
    assert not list(tmp_path.iterdir())
    assert "session log disabled" in capsys.readouterr().err
