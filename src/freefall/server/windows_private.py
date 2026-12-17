# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""Windows process identity and atomic publication of local endpoints."""

import ctypes
import os
import secrets
import socket
import struct
from ctypes import wintypes
from pathlib import Path

import pywintypes
import win32api
import win32con
import win32file
import win32security

from ..windows_acl import owner_only_security_attributes

_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_SYNCHRONIZE = 0x00100000
_WAIT_TIMEOUT = 0x00000102
_ERROR_INSUFFICIENT_BUFFER = 122
_AF_INET = 2
_TCP_TABLE_OWNER_PID_CONNECTIONS = 4
_MIB_TCP_STATE_ESTAB = 5


def _process_created_handle(handle: int) -> int | None:
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetProcessTimes.argtypes = (
        wintypes.HANDLE,
        ctypes.POINTER(wintypes.FILETIME),
        ctypes.POINTER(wintypes.FILETIME),
        ctypes.POINTER(wintypes.FILETIME),
        ctypes.POINTER(wintypes.FILETIME),
    )
    kernel.GetProcessTimes.restype = wintypes.BOOL
    times = [wintypes.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(wintypes.HANDLE(handle), *(ctypes.byref(t) for t in times)):
        return None
    return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime


def process_created() -> int:
    """Keep all FILETIME ticks, including the fraction lost by datetime."""
    created = _process_created_handle(-1)
    if created is None:
        raise ctypes.WinError(ctypes.get_last_error())
    return created


def _same_user_handle(handle: int) -> bool:
    try:
        my_tok = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32security.TOKEN_QUERY)
        try:
            my_sid = win32security.GetTokenInformation(my_tok, win32security.TokenUser)[0]
        finally:
            my_tok.Close()
        peer_tok = win32security.OpenProcessToken(handle, win32security.TOKEN_QUERY)
        try:
            peer_sid = win32security.GetTokenInformation(peer_tok, win32security.TokenUser)[0]
        finally:
            peer_tok.Close()
        return my_sid == peer_sid
    except pywintypes.error:
        return False


def _reverse_tcp_pid(buf: bytes, server_port: int, client_port: int) -> int | None:
    if len(buf) < 4:
        return None
    (count,) = struct.unpack_from("<I", buf, 0)
    if 4 + count * 24 > len(buf):
        return None
    loopback = struct.unpack("=I", socket.inet_aton("127.0.0.1"))[0]
    found: int | None = None
    for i in range(count):
        state, laddr, lport, raddr, rport, pid = struct.unpack_from("<IIIIII", buf, 4 + i * 24)
        if (
            state == _MIB_TCP_STATE_ESTAB
            and laddr == loopback
            and socket.ntohs(lport & 0xFFFF) == server_port
            and raddr == loopback
            and socket.ntohs(rport & 0xFFFF) == client_port
        ):
            if pid == 0 or found is not None:
                return None
            found = pid
    return found


def _socket_owner_pid(server_port: int, client_port: int) -> int | None:
    iphlpapi = ctypes.WinDLL("iphlpapi", use_last_error=True)
    iphlpapi.GetExtendedTcpTable.argtypes = (
        ctypes.c_void_p,
        ctypes.POINTER(wintypes.DWORD),
        wintypes.BOOL,
        wintypes.ULONG,
        wintypes.DWORD,
        wintypes.ULONG,
    )
    iphlpapi.GetExtendedTcpTable.restype = wintypes.DWORD
    size = wintypes.DWORD(4096)
    for _ in range(5):
        if not (4 <= size.value <= 16 * 1024 * 1024):
            return None
        buf = ctypes.create_string_buffer(size.value)
        rc = iphlpapi.GetExtendedTcpTable(
            buf,
            ctypes.byref(size),
            False,
            _AF_INET,
            _TCP_TABLE_OWNER_PID_CONNECTIONS,
            0,
        )
        if rc == _ERROR_INSUFFICIENT_BUFFER:
            continue
        if rc != 0:
            return None
        return _reverse_tcp_pid(buf.raw[: size.value], server_port, client_port)
    return None


def verify_loopback_peer(sock, expected_pid: int, expected_created: int) -> bool:
    """Verify the connected loopback TCP socket belongs to the live same-user
    process identified by (expected_pid, expected_created)."""
    if (
        sock is None
        or not isinstance(expected_pid, int)
        or isinstance(expected_pid, bool)
        or not isinstance(expected_created, int)
        or isinstance(expected_created, bool)
        or expected_pid <= 0
        or expected_created <= 0
    ):
        return False
    try:
        local_ip, local_port = sock.getsockname()[:2]
        remote_ip, remote_port = sock.getpeername()[:2]
    except OSError:
        return False
    if local_ip != "127.0.0.1" or remote_ip != "127.0.0.1" or local_port == remote_port:
        return False
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.restype = wintypes.BOOL
    handle = kernel.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION | _SYNCHRONIZE, False, expected_pid)
    if not handle:
        return False
    try:
        if _process_created_handle(handle) != expected_created:
            return False
        if not _same_user_handle(handle):
            return False
        if _socket_owner_pid(remote_port, local_port) != expected_pid:
            return False
        return kernel.WaitForSingleObject(handle, 0) == _WAIT_TIMEOUT
    finally:
        kernel.CloseHandle(handle)


def _build_owner_only_security_attributes() -> pywintypes.SECURITY_ATTRIBUTES:
    return owner_only_security_attributes()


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
