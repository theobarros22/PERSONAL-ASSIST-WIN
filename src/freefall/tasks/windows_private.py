# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""Keep the SQLite database and its transient journals in a private directory."""

import ctypes
import sqlite3
from contextlib import closing
from ctypes import wintypes
from pathlib import Path

import pywintypes
import win32api
import win32con
import win32file
import win32security as sec

from ..windows_acl import current_user_sid, ensure_private_dir, is_owner_only, owner_only_security_attributes


def _check_file(path: Path, *, journal: bool) -> None:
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
        if acl is None or acl.GetAceCount() != 1:
            raise PermissionError("task database is not private")
        (kind, flags), mask, user = acl.GetAce(0)
        owner = sd.GetSecurityDescriptorOwner()
        if owner != sid:
            # SQLite creates transient files with the token default owner on elevated Windows.
            if not journal or flags != sec.INHERITED_ACE or owner != sec.CreateWellKnownSid(sec.WinBuiltinAdministratorsSid):
                raise PermissionError("unexpected file owner")
            token = sec.OpenProcessToken(win32api.GetCurrentProcess(), sec.TOKEN_QUERY)
            try:
                if owner != sec.GetTokenInformation(token, sec.TokenOwner):
                    raise PermissionError("unexpected journal owner")
            finally:
                token.Close()
        if (kind, mask, user) != (sec.ACCESS_ALLOWED_ACE_TYPE, win32file.FILE_ALL_ACCESS, sid):
            raise PermissionError("unsafe task database permissions")
    finally:
        handle.Close()


def _exists(path: Path) -> bool:
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def _rename(handle, dest: Path) -> None:
    # FILE_RENAME_INFO uses a byte count, including both halves of surrogate pairs.
    name = str(dest.absolute()).encode("utf-16-le")

    class RenameInfo(ctypes.Structure):
        _fields_ = [
            ("replace", wintypes.BOOLEAN),
            ("root", wintypes.HANDLE),
            ("length", wintypes.DWORD),
            ("name", wintypes.WCHAR * (len(name) // 2 + 1)),
        ]

    info = RenameInfo(False, None, len(name))
    ctypes.memmove(ctypes.addressof(info) + RenameInfo.name.offset, name, len(name))
    rename = ctypes.WinDLL("kernel32", use_last_error=True).SetFileInformationByHandle
    rename.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    rename.restype = wintypes.BOOL
    if not rename(int(handle), 3, ctypes.byref(info), ctypes.sizeof(info)):  # FileRenameInfo
        raise ctypes.WinError(ctypes.get_last_error())


def _validate(handle) -> None:
    size = win32file.GetFileSize(handle)
    if not 100 <= size <= 128 * 1024 * 1024:
        raise ValueError("unsupported history size")
    _, image = win32file.ReadFile(handle, size)
    if len(image) != size or not image.startswith(b"SQLite format 3\x00"):
        raise ValueError("invalid SQLite header")
    # deserialize cannot open WAL mode. Only the in-memory validation copy changes.
    if image[18:20] == b"\x02\x02":
        image = image[:18] + b"\x01\x01" + image[20:]
    with closing(sqlite3.connect(":memory:")) as db:
        db.deserialize(image)
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("damaged history")
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
        if db.execute("SELECT 1 FROM sqlite_schema WHERE type IN ('trigger','view')").fetchone():
            raise ValueError("unexpected schema objects")
        if not {"tasks", "notes", "history"} <= tables:
            raise ValueError("unexpected database")
        for query in (
            "SELECT id,title,status,created,updated FROM tasks LIMIT 0",
            "SELECT id,task_id,text,created FROM notes LIMIT 0",
            "SELECT id,task_id,session,kind,text,created FROM history LIMIT 0",
        ):
            db.execute(query)


_SIDECARS = ("-journal", "-wal", "-shm")


def _migrate(path: Path, dest: Path) -> None:
    handle = win32file.CreateFile(
        str(path), win32con.GENERIC_READ | win32con.WRITE_DAC | win32con.DELETE,
        0, None, win32con.OPEN_EXISTING, win32file.FILE_FLAG_OPEN_REPARSE_POINT, None,
    )
    try:
        info = win32file.GetFileInformationByHandle(handle)
        if info[0] & (win32con.FILE_ATTRIBUTE_DIRECTORY | win32con.FILE_ATTRIBUTE_REPARSE_POINT) or info[7] != 1:
            raise ValueError("unsafe source")
        owner = sec.GetSecurityInfo(handle, sec.SE_FILE_OBJECT, sec.OWNER_SECURITY_INFORMATION)
        if owner.GetSecurityDescriptorOwner() != current_user_sid():
            raise ValueError("unexpected owner")
        if any(_exists(Path(str(path) + suffix)) for suffix in _SIDECARS):
            raise ValueError("pending recovery")
        _validate(handle)
        ensure_private_dir(dest.parent)
        if any(_exists(Path(str(dest) + suffix)) for suffix in ("", *_SIDECARS)):
            raise ValueError("destination in use")
        dacl = owner_only_security_attributes().SECURITY_DESCRIPTOR.GetSecurityDescriptorDacl()
        sec.SetSecurityInfo(
            handle, sec.SE_FILE_OBJECT, sec.DACL_SECURITY_INFORMATION | sec.PROTECTED_DACL_SECURITY_INFORMATION,
            None, None, dacl, None,
        )
        if not is_owner_only(handle):
            raise ValueError("unverified permissions")
        _rename(handle, dest)
    finally:
        handle.Close()


def private_db(path: Path) -> Path:
    if not path.name or ":" in path.name or path.name.endswith((" ", ".")):
        raise ValueError("invalid database name")
    folder = path.parent / (path.name + ".private")
    try:
        if _exists(path):
            _migrate(path, folder / path.name)
        elif any(_exists(Path(str(path) + suffix)) for suffix in _SIDECARS):
            raise ValueError("orphaned recovery files")
    except (OSError, pywintypes.error, sqlite3.Error, ValueError) as exc:
        message = "Cannot complete offline migration. Close task clients and check history files."
        raise PermissionError(message) from exc
    ensure_private_dir(folder)
    try:
        dest = folder / path.name
        for suffix in _SIDECARS:
            _check_file(folder / (path.name + suffix), journal=True)
        if not _exists(dest):
            win32file.CreateFile(
                str(dest), win32con.GENERIC_WRITE, 0, owner_only_security_attributes(),
                win32con.CREATE_NEW, win32file.FILE_FLAG_OPEN_REPARSE_POINT, None,
            ).Close()
        _check_file(dest, journal=False)
    except pywintypes.error as exc:
        raise PermissionError("cannot verify task database security") from exc
    return folder / path.name
