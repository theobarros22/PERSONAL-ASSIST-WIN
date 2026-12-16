"""Windows-only Codex discovery. Never search PATH, the registry of shell commands or cwd."""

import ctypes as ct
import stat
import subprocess
import tempfile
from ctypes import wintypes as wt
from pathlib import Path
from uuid import UUID

import pywintypes
import win32api
import win32con
import win32file
import win32security as sec


def _package_root():
    """Use only the current user's registered OpenAI package, never a PATH hit."""
    kernel = ct.WinDLL("kernel32")
    count, length = wt.DWORD(), wt.DWORD()
    query = kernel.GetPackagesByPackageFamily
    family = "OpenAI.Codex_2p2nqsd0c76g0"
    if query(family, ct.byref(count), None, ct.byref(length), None) != 122 or count.value != 1:
        return None
    names = (wt.LPWSTR * count.value)()
    buffer = ct.create_unicode_buffer(length.value)
    if query(family, ct.byref(count), names, ct.byref(length), buffer):
        return None
    size = wt.DWORD(32768)
    root = ct.create_unicode_buffer(size.value)
    if kernel.GetPackagePathByFullName(names[0], ct.byref(size), root):
        return None
    return Path(root.value)


# Prefixes of the WinTrust structures through the last field used. The two
# structures passed to Windows (FileInfo and TrustData) must be full size.
class _FileInfo(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("path", wt.LPCWSTR), ("handle", wt.HANDLE), ("subject", ct.c_void_p)]


class _TrustData(ct.Structure):
    _fields_ = [
        ("size", wt.DWORD),
        ("policy", ct.c_void_p),
        ("sip", ct.c_void_p),
        ("ui", wt.DWORD),
        ("revocation", wt.DWORD),
        ("choice", wt.DWORD),
        ("file", ct.POINTER(_FileInfo)),
        ("action", wt.DWORD),
        ("state", wt.HANDLE),
        ("url", wt.LPWSTR),
        ("flags", wt.DWORD),
        ("context", wt.DWORD),
        ("settings", ct.c_void_p),
    ]


class _Signer(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("time", wt.FILETIME), ("count", wt.DWORD), ("certs", ct.c_void_p)]


class _Certificate(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("context", ct.c_void_p)]


def _signed_by_openai(path: Path) -> bool:
    """Read the publisher from the very chain WinVerifyTrust authenticated."""
    trust = ct.WinDLL("wintrust")
    crypt = ct.WinDLL("crypt32")
    action = ct.create_string_buffer(UUID("00aac56b-cd44-11d0-8cc2-00c04fc295ee").bytes_le)
    info = _FileInfo(ct.sizeof(_FileInfo), str(path))
    data = _TrustData(size=ct.sizeof(_TrustData), ui=2, choice=1, file=ct.pointer(info), action=1)
    # No UI, verify the chain except the root, use cached revocation data only.
    data.flags = 0x1000 | 0x80
    verify = trust.WinVerifyTrust
    verify.argtypes = (wt.HWND, ct.c_void_p, ct.POINTER(_TrustData))
    provider = trust.WTHelperProvDataFromStateData
    provider.argtypes, provider.restype = (wt.HANDLE,), ct.c_void_p
    signer = trust.WTHelperGetProvSignerFromChain
    signer.argtypes = (ct.c_void_p, wt.DWORD, wt.BOOL, wt.DWORD)
    signer.restype = ct.POINTER(_Signer)
    try:
        if verify(-1, action, ct.byref(data)) != 0 or not data.state:
            return False
        chain = provider(data.state)
        leaf = chain and signer(chain, 0, False, 0)
        if not leaf or not leaf.contents.count or not leaf.contents.certs:
            return False
        cert = _Certificate.from_address(leaf.contents.certs)
        name = ct.create_unicode_buffer(256)
        # CERT_NAME_ATTR_TYPE, szOID_ORGANIZATION_NAME
        n = crypt.CertGetNameStringW(ct.c_void_p(cert.context), 3, 0, b"2.5.4.10", name, len(name))
        return n > 1 and name.value == "OpenAI OpCo, LLC"
    finally:
        data.action = 2  # WTD_STATEACTION_CLOSE
        verify(-1, action, ct.byref(data))


def _protected(path, owners, mask):
    sd = sec.GetNamedSecurityInfo(
        str(path), sec.SE_FILE_OBJECT, sec.OWNER_SECURITY_INFORMATION | sec.DACL_SECURITY_INFORMATION
    )
    acl = sd.GetSecurityDescriptorDacl()
    if acl is None or sd.GetSecurityDescriptorOwner() not in owners:
        return False
    for i in range(acl.GetAceCount()):
        try:
            (kind, flags), rights, *fields = acl.GetAce(i)
        except NotImplementedError:
            # pywin32 doesn't decode the conditional read ACEs on Store packages.
            if not _read_only_callback(sd, i, mask):
                return False
            continue
        if flags & win32con.INHERIT_ONLY_ACE or kind == sec.ACCESS_DENIED_ACE_TYPE:
            continue
        if kind != sec.ACCESS_ALLOWED_ACE_TYPE or (rights & mask and fields[-1] not in owners):
            return False
    return True


def _read_only_callback(sd, index, mask):
    api = ct.WinDLL("advapi32")
    acl, ace = ct.c_void_p(), ct.c_void_p()
    present, default = wt.BOOL(), wt.BOOL()
    raw = bytes(memoryview(sd))
    if not api.GetSecurityDescriptorDacl(raw, ct.byref(present), ct.byref(acl), ct.byref(default)):
        return False
    if not present or not acl or not api.GetAce(acl, index, ct.byref(ace)):
        return False
    # ACCESS_ALLOWED_CALLBACK_ACE header followed by ACCESS_MASK.
    return ct.c_ubyte.from_address(ace.value).value == 9 and not wt.DWORD.from_address(ace.value + 4).value & mask


# Generic write/all, delete, change ACL/owner, delete child, write attributes/EA.
_REPLACE = 0x500D0150


def _trusted(path: Path, package: Path | None) -> bool:
    if (
        not path.is_absolute()
        or len(path.drive) != 2
        or path.name.lower() != "codex.exe"
        or ";" in str(path)
        or ":" in str(path)[2:]
        or ".." in path.parts
        or win32file.GetDriveType(path.anchor) != win32file.DRIVE_FIXED
    ):
        return False
    # Windows manages the registered package location. Its parent WindowsApps
    # normally denies directory enumeration to standard users.
    packaged = package is not None and path == package / "app/resources/codex.exe"
    owners = [
        sec.ConvertStringSidToSid(s)
        for s in (
            "S-1-5-18",
            "S-1-5-32-544",  # SYSTEM, Administrators
            "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464",  # TrustedInstaller
        )
    ]
    if not packaged:
        token = sec.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
        try:
            owners.append(sec.GetTokenInformation(token, sec.TokenUser)[0])
        finally:
            token.Close()
    nodes = [path, *path.parents]
    if packaged:
        nodes = nodes[: nodes.index(package) + 1]
    for node in reversed(nodes):
        if node.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            return False
        # Creating unrelated siblings higher up cannot replace an existing child.
        mask = _REPLACE | (0x06 if node in (path, path.parent) else 0)
        if not _protected(node, owners, mask):
            return False
    return path.is_file() and path.resolve(strict=True) == path and _signed_by_openai(path)


def find(explicit: str, home: Path) -> str | None:
    """An invalid override is final. Otherwise try the CLI and the registered package."""
    try:
        package = _package_root()
    except (OSError, ValueError, AttributeError):
        package = None
    candidates = [home / "AppData/Local/Programs/OpenAI/Codex/bin/codex.exe"]
    if package:
        candidates.append(package / "app/resources/codex.exe")
    for path in [Path(explicit)] if explicit else candidates:
        try:
            if _trusted(path, package):
                return str(path)
        except (OSError, ValueError, RuntimeError, AttributeError, pywintypes.error):
            continue
    return None


def windows_env(exe: str, env: dict[str, str]) -> dict[str, str]:
    """Keep the user's normal profile. Never forward API keys or a project PATH."""
    keep = {"USERPROFILE", "LOCALAPPDATA", "APPDATA", "USERNAME", "TEMP", "TMP", "PROGRAMDATA"}
    child = {k.upper(): v for k, v in env.items() if k.upper() in keep}
    child["SYSTEMROOT"] = child["WINDIR"] = win32api.GetWindowsDirectory()
    child["PATH"] = f"{Path(exe).parent};{win32api.GetSystemDirectory()}"
    return child


def login(exe: str, env: dict[str, str], timeout: float = 180) -> str:
    """Only for the explicit login command. The CLI owns browser interaction and tokens."""
    try:
        with tempfile.TemporaryDirectory(prefix="codex-login-") as cwd:
            proc = subprocess.Popen(
                [exe, "login"],
                env=windows_env(exe, env),
                cwd=cwd,
                shell=False,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            try:
                return "ok" if proc.wait(timeout=timeout) == 0 else "error"
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
    except subprocess.TimeoutExpired:
        return "timeout"
    except KeyboardInterrupt:
        return "cancelled"
    except OSError:
        return "error"
