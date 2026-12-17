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
