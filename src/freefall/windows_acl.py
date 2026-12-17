# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""Owner-only Windows DACLs for files and folders the app creates.

On Windows a 0600/0700 mode passed to os.open or mkdir proves nothing: the
new object inherits the parent's ACL. These helpers set a protected DACL with
a single ACE for the current user in the call that creates the object, then
read it back through the same handle and fail closed if the volume ignored it.
Existing objects are never relabelled.
"""

import msvcrt
import os
from pathlib import Path

import pywintypes
import win32api
import win32con
import win32file
import win32security

_FILE_APPEND_DATA = 0x0004
_FILE_READ_ATTRIBUTES = 0x0080
_ATTR_DIRECTORY = 0x0010
_ATTR_REPARSE = 0x0400
# Children of a private folder inherit its single ACE.
_DIR_INHERIT = win32security.OBJECT_INHERIT_ACE | win32security.CONTAINER_INHERIT_ACE


def current_user_sid():
    token = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32security.TOKEN_QUERY)
    try:
        return win32security.GetTokenInformation(token, win32security.TokenUser)[0]
    finally:
        token.Close()


def owner_only_security_attributes(*, inherit: bool = False) -> pywintypes.SECURITY_ATTRIBUTES:
    sid = current_user_sid()
    dacl = win32security.ACL()
    dacl.AddAccessAllowedAceEx(
        win32security.ACL_REVISION, _DIR_INHERIT if inherit else 0, win32file.FILE_ALL_ACCESS, sid
    )
    sd = win32security.SECURITY_DESCRIPTOR()
    sd.SetSecurityDescriptorOwner(sid, False)
    sd.SetSecurityDescriptorDacl(1, dacl, 0)
    sd.SetSecurityDescriptorControl(win32security.SE_DACL_PROTECTED, win32security.SE_DACL_PROTECTED)
    sa = pywintypes.SECURITY_ATTRIBUTES()
    sa.SECURITY_DESCRIPTOR = sd
    sa.bInheritHandle = False
    return sa


def is_owner_only(handle, *, inherit: bool = False) -> bool:
    """True when the open object has exactly one protected ACE for this user."""
    sid = current_user_sid()
    sd = win32security.GetSecurityInfo(
        handle,
        win32security.SE_FILE_OBJECT,
        win32security.DACL_SECURITY_INFORMATION | win32security.OWNER_SECURITY_INFORMATION,
    )
    acl = sd.GetSecurityDescriptorDacl()
    flags = _DIR_INHERIT if inherit else 0
    return bool(
        sd.GetSecurityDescriptorControl()[0] & win32security.SE_DACL_PROTECTED
        and sd.GetSecurityDescriptorOwner() == sid
        and acl is not None
        and acl.GetAceCount() == 1
        and acl.GetAce(0) == ((win32security.ACCESS_ALLOWED_ACE_TYPE, flags), win32file.FILE_ALL_ACCESS, sid)
    )


def _open_dir(path: Path):
    return win32file.CreateFile(
        str(path),
        win32con.READ_CONTROL | _FILE_READ_ATTRIBUTES,
        win32file.FILE_SHARE_READ | win32file.FILE_SHARE_WRITE | win32file.FILE_SHARE_DELETE,
        None,
        win32con.OPEN_EXISTING,
        win32file.FILE_FLAG_BACKUP_SEMANTICS | win32file.FILE_FLAG_OPEN_REPARSE_POINT,
        None,
    )


def ensure_private_dir(path: Path) -> None:
    """Create `path` owner-only, or accept it only if it already is.

    The parent must exist. A folder that someone else created, a link or
    junction, or one with a wider ACL raises PermissionError: it is not
    relabelled and no other folder is tried."""
    try:
        win32file.CreateDirectory(str(path), owner_only_security_attributes(inherit=True))
    except pywintypes.error as exc:
        if exc.winerror != 183:  # ERROR_ALREADY_EXISTS
            raise PermissionError(f"cannot create private folder: {exc.strerror}") from None
    try:
        handle = _open_dir(path)
    except pywintypes.error as exc:
        raise PermissionError(f"cannot open private folder: {exc.strerror}") from None
    try:
        info = win32file.GetFileInformationByHandle(handle)
        if info[0] & _ATTR_REPARSE or not info[0] & _ATTR_DIRECTORY:
            raise PermissionError("private folder is a link or not a folder")
        if not is_owner_only(handle, inherit=True):
            raise PermissionError("private folder is not owner-only (Windows ACL)")
    finally:
        handle.Close()


def create_private_append(path: Path) -> int:
    """A new file, owner-only from creation, opened for appending: a CRT fd.

    Fails if the file exists. Nothing is written before the DACL is read
    back; on any failure the empty file is removed."""
    handle = win32file.CreateFile(
        str(path),
        _FILE_APPEND_DATA | win32con.READ_CONTROL | win32con.SYNCHRONIZE,
        win32file.FILE_SHARE_READ,
        owner_only_security_attributes(),
        win32con.CREATE_NEW,
        win32file.FILE_FLAG_OPEN_REPARSE_POINT,
        None,
    )
    try:
        if not is_owner_only(handle):
            raise PermissionError("run log requires Windows ACLs")
        # O_BINARY: the text layer above already writes the line endings.
        return msvcrt.open_osfhandle(handle.Detach(), os.O_WRONLY | os.O_APPEND | os.O_BINARY)
    except BaseException:
        handle.Close()
        Path(path).unlink(missing_ok=True)
        raise
