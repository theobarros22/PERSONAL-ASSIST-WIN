# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

import sys
from contextlib import closing
from pathlib import Path

import pytest

from freefall.tasks import TaskStore

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows DACL")


def assert_private(path):
    import win32file
    import win32security as sec

    from freefall.windows_acl import current_user_sid

    sd = sec.GetFileSecurity(str(path), sec.DACL_SECURITY_INFORMATION)
    acl = sd.GetSecurityDescriptorDacl()
    assert acl.GetAceCount() == 1
    (kind, _), mask, sid = acl.GetAce(0)
    assert (kind, mask, sid) == (sec.ACCESS_ALLOWED_ACE_TYPE, win32file.FILE_ALL_ACCESS, current_user_sid())


@pytest.mark.parametrize("mode, suffixes", [("delete", ["-journal"]), ("wal", ["-wal", "-shm"])])
def test_task_files_private_during_transaction(tmp_path, mode, suffixes):
    path = tmp_path / "tasks.sqlite"
    with closing(TaskStore(path)) as store:
        db = Path(store.db.execute("PRAGMA database_list").fetchone()[2])
        assert_private(db)
        assert store.db.execute(f"PRAGMA journal_mode={mode}").fetchone()[0] == mode
        store.add("Revisão")
        store.db.execute("UPDATE tasks SET title='temporary'")
        for suffix in suffixes:
            assert_private(Path(str(db) + suffix))
        store.db.rollback()
        with closing(TaskStore(path)) as second:
            assert second.active().title == "Revisão"
    with closing(TaskStore(path)) as reopened:
        assert reopened.active().title == "Revisão"


@pytest.mark.parametrize("suffix", ["", "-wal", "-shm", "-journal"])
def test_legacy_files_untouched(tmp_path, suffix):
    path = tmp_path / "tasks.sqlite"
    old = tmp_path / (path.name + suffix)
    old.write_bytes(b"existing")
    with pytest.raises(PermissionError):
        TaskStore(path)
    assert old.read_bytes() == b"existing"
    assert list(tmp_path.iterdir()) == [old]


def test_untrusted_directory_rejected(tmp_path):
    folder = tmp_path / "tasks.sqlite.private"
    folder.mkdir()
    with pytest.raises(PermissionError):
        TaskStore(tmp_path / "tasks.sqlite")
    assert not list(folder.iterdir())


def test_hardlinked_database_rejected(tmp_path):
    path = tmp_path / "tasks.sqlite"
    with closing(TaskStore(path)) as store:
        db = Path(store.db.execute("PRAGMA database_list").fetchone()[2])
    (tmp_path / "other").hardlink_to(db)
    with pytest.raises(PermissionError):
        TaskStore(path)


def test_existing_public_sidecar_rejected(tmp_path):
    path = tmp_path / "tasks.sqlite"
    with closing(TaskStore(path)) as store:
        db = Path(store.db.execute("PRAGMA database_list").fetchone()[2])
    journal = tmp_path / "other"
    journal.write_bytes(b"existing")
    dest = Path(str(db) + "-journal")
    journal.replace(dest)
    with pytest.raises(PermissionError):
        TaskStore(path)
    assert dest.read_bytes() == b"existing"


def test_cli_reports_migration_without_touching_history(tmp_path, monkeypatch, capsys):
    from freefall import cli
    from test_voice_local import _fake_capture

    _fake_capture(monkeypatch)
    cfg = cli.Config(provider="fake:scripted", decider="fake", data_dir=str(tmp_path), runs_dir=str(tmp_path / "runs"))
    monkeypatch.setattr(cli, "load_config", lambda *_: cfg)
    path = tmp_path / "tasks.sqlite"
    path.write_bytes(b"existing")
    assert cli.main(["run", "--text", "example", "--no-tap"]) == 2
    assert "offline migration" in capsys.readouterr().err
    assert path.read_bytes() == b"existing"


def legacy(path, mode="delete"):
    import sqlite3

    import win32con
    import win32file

    from freefall.tasks import SCHEMA
    from freefall.windows_acl import current_user_sid

    # Model a history owned by an ordinary user even on elevated CI runners.
    import pywintypes
    import win32security as sec

    sa = pywintypes.SECURITY_ATTRIBUTES()
    sd = sec.SECURITY_DESCRIPTOR()
    sd.SetSecurityDescriptorOwner(current_user_sid(), False)
    sa.SECURITY_DESCRIPTOR = sd
    win32file.CreateFile(
        str(path), win32con.GENERIC_WRITE, 0, sa,
        win32con.CREATE_NEW, 0, None,
    ).Close()

    with closing(sqlite3.connect(path)) as db:
        db.execute(f"PRAGMA journal_mode={mode}")
        db.executescript(SCHEMA)
        db.execute("INSERT INTO tasks VALUES (17, 'Revisão', 'active', 1, 2)")
        db.execute("INSERT INTO notes VALUES (31, 17, 'ação', 3)")
        db.execute("INSERT INTO history VALUES (51, 17, 'session', 'note', 'ok', 4)")
        db.commit()
        return list(db.iterdump())


@pytest.mark.parametrize("mode", ["delete", "wal"])
def test_migrate_once_preserves_every_row(tmp_path, mode):
    path = tmp_path / "tasks.sqlite"
    expected = legacy(path, mode)
    with closing(TaskStore(path)) as store:
        assert not path.exists()
        assert list(store.db.iterdump()) == expected
        assert store.db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert_private(Path(store.db.execute("PRAGMA database_list").fetchone()[2]))
        assert store.add("Next").id == 18
    with closing(TaskStore(path)) as store:
        assert store.notes(17) == ["ação"]
        assert len(store.list()) == 2


def test_retry_after_rename_failure(tmp_path, monkeypatch):
    from freefall.tasks import windows_private

    path = tmp_path / "tasks.sqlite"
    expected = legacy(path)
    before = path.read_bytes()

    def fail(*args):
        raise PermissionError("simulated interruption")

    with monkeypatch.context() as patch:
        patch.setattr(windows_private, "_rename", fail)
        with pytest.raises(PermissionError):
            TaskStore(path)
    assert path.read_bytes() == before
    assert_private(path)
    with closing(TaskStore(path)) as store:
        assert list(store.db.iterdump()) == expected


@pytest.mark.parametrize("case", ["busy", "conflict", "link", "recovery"])
def test_migration_refuses_unsafe_source(tmp_path, case):
    path = tmp_path / "tasks.sqlite"
    if case == "conflict":
        with closing(TaskStore(path)) as store:
            store.add("Other")
            dest = Path(store.db.execute("PRAGMA database_list").fetchone()[2])
        other = dest.read_bytes()
    legacy(path)
    before = path.read_bytes()
    if case == "link":
        (tmp_path / "link").hardlink_to(path)
    if case == "recovery":
        (tmp_path / "tasks.sqlite-wal").write_bytes(b"recovery")
    if case == "busy":
        with path.open("rb"), pytest.raises(PermissionError):
            TaskStore(path)
    else:
        with pytest.raises(PermissionError):
            TaskStore(path)
    assert path.read_bytes() == before
    if case == "conflict":
        assert dest.read_bytes() == other


def test_racing_destination_never_overwritten(tmp_path, monkeypatch):
    from freefall.tasks import windows_private

    path = tmp_path / "tasks.sqlite"
    legacy(path)
    before = path.read_bytes()
    rename = windows_private._rename

    def race(handle, dest):
        dest.write_bytes(b"other")
        rename(handle, dest)

    monkeypatch.setattr(windows_private, "_rename", race)
    with pytest.raises(PermissionError):
        TaskStore(path)
    assert path.read_bytes() == before
    assert (tmp_path / "tasks.sqlite.private" / path.name).read_bytes() == b"other"


@pytest.mark.parametrize("case", ["unrelated", "truncated", "trigger"])
def test_migration_rejects_invalid_schema_or_damage(tmp_path, case):
    import sqlite3

    path = tmp_path / "tasks.sqlite"
    if case == "unrelated":
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE other (id INTEGER)")
    else:
        legacy(path)
        if case == "truncated":
            path.write_bytes(path.read_bytes()[:512])
        else:
            with closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TRIGGER unexpected AFTER INSERT ON notes BEGIN DELETE FROM history; END")
    before = path.read_bytes()
    with pytest.raises(PermissionError):
        TaskStore(path)
    assert path.read_bytes() == before
    assert not (tmp_path / "tasks.sqlite.private").exists()
