# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""Keep the SQLite database and its transient journals in a private directory."""

from pathlib import Path

import pywintypes
import win32con
import win32file
import win32security as sec

from ..windows_acl import current_user_sid, ensure_private_dir


def _check_file(path: Path) -> None:
    try:
        handle = win32file.CreateFile(
            str(path),
            win32con.READ_CONTROL | 0x0080,  # FILE_READ_ATTRIBUTES
            win32file.FILE_SHARE_READ | win32file.FILE_SHARE_WRITE | win32file.FILE_SHARE_DELETE,
            None,
            win32con.OPEN_EXISTING,
            win32file.FILE_FLAG_OPEN_REPARSE_POINT,
            None,
        )
    except pywintypes.error as exc:
        if exc.winerror == 2:  # SQLite creates and deletes journals concurrently.
            return
        raise
    try:
        info = win32file.GetFileInformationByHandle(handle)
        if info[0] & (win32con.FILE_ATTRIBUTE_REPARSE_POINT | win32con.FILE_ATTRIBUTE_DIRECTORY) or info[7] != 1:
            raise PermissionError("unsafe task database file or link")
        sd = sec.GetSecurityInfo(
            handle, sec.SE_FILE_OBJECT, sec.OWNER_SECURITY_INFORMATION | sec.DACL_SECURITY_INFORMATION
        )
        acl = sd.GetSecurityDescriptorDacl()
        sid = current_user_sid()
        if sd.GetSecurityDescriptorOwner() != sid or acl is None or acl.GetAceCount() != 1:
            raise PermissionError("task database is not private")
        (kind, _), mask, user = acl.GetAce(0)
        if (kind, mask, user) != (sec.ACCESS_ALLOWED_ACE_TYPE, win32file.FILE_ALL_ACCESS, sid):
            raise PermissionError("unsafe task database permissions")
    finally:
        handle.Close()


def private_db(path: Path) -> Path:
    if not path.name or ":" in path.name or path.name.endswith((" ", ".")):
        raise ValueError("invalid database name")
    # Never silently replace an existing history or separate it from crash recovery data.
    for suffix in ("", "-journal", "-wal", "-shm"):
        try:
            path.with_name(path.name + suffix).lstat()
        except FileNotFoundError:
            continue
        raise PermissionError("Existing task history requires offline migration to a private folder")
    folder = path.parent / (path.name + ".private")
    ensure_private_dir(folder)
    try:
        for suffix in ("", "-journal", "-wal", "-shm"):
            _check_file(folder / (path.name + suffix))
    except pywintypes.error as exc:
        raise PermissionError("cannot verify task database security") from exc
    return folder / path.name
