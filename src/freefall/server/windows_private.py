# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""Windows process identity and atomic publication of local endpoints."""

import ctypes
import os
import secrets
from ctypes import wintypes
from pathlib import Path

import pywintypes
import win32api
import win32con
import win32file
import win32security


def process_created() -> int:
    """Keep all FILETIME ticks, including the fraction lost by datetime."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    times = [wintypes.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(wintypes.HANDLE(-1), *(ctypes.byref(t) for t in times)):
        raise ctypes.WinError(ctypes.get_last_error())
    return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime


def _build_owner_only_security_attributes() -> pywintypes.SECURITY_ATTRIBUTES:
    token = win32security.OpenProcessToken(
        win32api.GetCurrentProcess(),
        win32security.TOKEN_QUERY,
    )
    try:
        owner_sid = win32security.GetTokenInformation(
            token, win32security.TokenUser
        )[0]
    finally:
        token.Close()

    dacl = win32security.ACL()
    dacl.AddAccessAllowedAce(
        win32security.ACL_REVISION,
        win32file.FILE_ALL_ACCESS,
        owner_sid,
    )

    sd = win32security.SECURITY_DESCRIPTOR()
    sd.SetSecurityDescriptorOwner(owner_sid, False)
    sd.SetSecurityDescriptorDacl(1, dacl, 0)
    sd.SetSecurityDescriptorControl(
        win32security.SE_DACL_PROTECTED,
        win32security.SE_DACL_PROTECTED,
    )

    sa = pywintypes.SECURITY_ATTRIBUTES()
    sa.SECURITY_DESCRIPTOR = sd
    sa.bInheritHandle = False
    return sa


def publish_private(path: Path, data: str) -> None:
    """Create with a protected DACL, write through that handle, then replace."""
    tmp = path.with_name(f".{path.name}.{secrets.token_hex(16)}.tmp")
    security = _build_owner_only_security_attributes()
    handle = win32file.CreateFile(
        str(tmp),
        win32con.GENERIC_WRITE | win32con.READ_CONTROL,
        0,
        security,
        win32con.CREATE_NEW,
        win32file.FILE_FLAG_OPEN_REPARSE_POINT,
        None,
    )
    try:
        try:
            # Fail closed even on a volume that ignores security attributes.
            sd = win32security.GetSecurityInfo(
                handle,
                win32security.SE_FILE_OBJECT,
                win32security.DACL_SECURITY_INFORMATION | win32security.OWNER_SECURITY_INFORMATION,
            )
            acl = sd.GetSecurityDescriptorDacl()
            sid = security.SECURITY_DESCRIPTOR.GetSecurityDescriptorOwner()
            if (
                not sd.GetSecurityDescriptorControl()[0] & win32security.SE_DACL_PROTECTED
                or sd.GetSecurityDescriptorOwner() != sid
                or acl is None
                or acl.GetAceCount() != 1
                or acl.GetAce(0) != ((win32security.ACCESS_ALLOWED_ACE_TYPE, 0), win32file.FILE_ALL_ACCESS, sid)
            ):
                raise PermissionError("private endpoint requires Windows ACLs")
            payload = data.encode("ascii")
            if win32file.WriteFile(handle, payload) != (0, len(payload)):
                raise OSError("incomplete endpoint write")
        finally:
            handle.Close()
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
