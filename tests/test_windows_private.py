# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

import asyncio
import json
import os
import secrets
import sys
from pathlib import Path

import pytest

from freefall import server
from freefall.config import Config

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows endpoint DACLs")
if sys.platform == "win32":
    import win32api
    import win32file
    import win32security

    from freefall.server import windows_private


def _current_user_sid():
    token = win32security.OpenProcessToken(
        win32api.GetCurrentProcess(),
        win32security.TOKEN_QUERY,
    )
    try:
        return win32security.GetTokenInformation(token, win32security.TokenUser)[0]
    finally:
        token.Close()


def _assert_protected_owner_only_acl(path: Path) -> None:
    expected_sid = _current_user_sid()
    sd = win32security.GetFileSecurity(
        str(path),
        win32security.OWNER_SECURITY_INFORMATION
        | win32security.DACL_SECURITY_INFORMATION,
    )

    control, _revision = sd.GetSecurityDescriptorControl()
    assert control & win32security.SE_DACL_PROTECTED, "DACL must be protected from inheritance"
    assert sd.GetSecurityDescriptorOwner() == expected_sid

    dacl = sd.GetSecurityDescriptorDacl()
    assert dacl is not None
    assert dacl.GetAceCount() == 1, "DACL must contain exactly one owner-only ACE"

    (ace_type, ace_flags), access_mask, ace_sid = dacl.GetAce(0)
    assert ace_type == win32security.ACCESS_ALLOWED_ACE_TYPE
    assert (ace_flags & win32security.INHERITED_ACE) == 0
    assert ace_sid == expected_sid
    assert (access_mask & win32file.FILE_ALL_ACCESS) == win32file.FILE_ALL_ACCESS


def test_session_and_control_are_private_and_removed(tmp_path):
    async def run():
        hub = server.Hub(Config(), owner_token=secrets.token_hex(32))
        async with server.session_listener(hub, "127.0.0.1", 0, tmp_path) as listener:
            port = listener.sockets[0].getsockname()[1]
            token = tmp_path / f"session-{port}.token"
            control = tmp_path / f"control-{port}.json"
            control.write_text("prior")
            async with await server._start_windows_control(hub, control):
                for file in (token, token.with_suffix(".peer"), control):
                    _assert_protected_owner_only_acl(file)
                raw = token.with_suffix(".peer").read_text()
                peer = json.loads(raw)
                assert peer["pid"] == os.getpid() and peer["created"] == windows_private.process_created()
                assert len(peer["owner"]) == 64 and hub._owner_token not in raw
        assert not list(tmp_path.iterdir())

    asyncio.run(run())


@pytest.mark.parametrize("failure", ["CreateFile", "WriteFile", "replace"])
def test_publish_failure_keeps_previous_file_and_cleans_temp(tmp_path, monkeypatch, failure):
    path = tmp_path / "control.json"
    windows_private.publish_private(path, "prior")

    def fail(*args):
        raise PermissionError("simulated failure")

    with monkeypatch.context() as patch:
        patch.setattr(os if failure == "replace" else win32file, failure, fail)
        with pytest.raises(PermissionError):
            windows_private.publish_private(path, "replacement")
    assert list(tmp_path.iterdir()) == [path]
    assert path.read_text() == "prior"
    _assert_protected_owner_only_acl(path)


def test_insecure_file_rejected_before_write(tmp_path, monkeypatch):
    import pywintypes

    def unexpected_write(*args):
        pytest.fail("write attempted without protected DACL")

    monkeypatch.setattr(windows_private, "_build_owner_only_security_attributes", pywintypes.SECURITY_ATTRIBUTES)
    monkeypatch.setattr(win32file, "WriteFile", unexpected_write)
    with pytest.raises(PermissionError):
        windows_private.publish_private(tmp_path / "control.json", "sample")
    assert not list(tmp_path.iterdir())


def test_session_publication_failure_removes_peer(tmp_path, monkeypatch):
    publish = server._publish_private

    def fail_token(path, data):
        if path.suffix == ".token":
            raise PermissionError("simulated failure")
        publish(path, data)

    monkeypatch.setattr(server, "_publish_private", fail_token)

    async def run():
        async with server.session_listener(server.Hub(Config()), "127.0.0.1", 0, tmp_path):
            pytest.fail("listener started after a publication failure")

    with pytest.raises(PermissionError):
        asyncio.run(run())
    assert not list(tmp_path.iterdir())
