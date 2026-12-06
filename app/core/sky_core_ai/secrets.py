"""Local OpenAI pilot key in the current Windows user's Credential Manager.

Run this module with ``set`` from a local terminal. The key is entered through
getpass, never through command-line arguments, a Git file, or an environment
variable. Only the Windows account that saved the credential can read it.
"""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import getpass
import os
import sys


TARGET = "FieldFactor/SKY_CORE_AI/OpenAI"
_PREFIX = "FieldFactor/SKY_CORE_AI/"
_CRED_TYPE_GENERIC = 1
_CRED_PERSIST_LOCAL_MACHINE = 2
_ERROR_NOT_FOUND = 1168


class SecretUnavailable(RuntimeError):
    """The pilot key has not been stored for this Windows account."""


class _FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD),
                ("dwHighDateTime", wintypes.DWORD)]


class _CREDENTIALW(ctypes.Structure):
    _fields_ = [
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", _FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    ]


def _api():
    if os.name != "nt":
        raise OSError("Windows Credential Manager is required for this pilot")
    api = ctypes.WinDLL("advapi32", use_last_error=True)
    api.CredWriteW.argtypes = (ctypes.POINTER(_CREDENTIALW), wintypes.DWORD)
    api.CredWriteW.restype = wintypes.BOOL
    api.CredReadW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD,
                              wintypes.DWORD, ctypes.POINTER(ctypes.POINTER(_CREDENTIALW)))
    api.CredReadW.restype = wintypes.BOOL
    api.CredDeleteW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD)
    api.CredDeleteW.restype = wintypes.BOOL
    api.CredFree.argtypes = (ctypes.c_void_p,)
    api.CredFree.restype = None
    return api


def _target(target: str) -> str:
    if not isinstance(target, str) or not target.startswith(_PREFIX) or not target[len(_PREFIX):]:
        raise ValueError("credential target must be inside the FieldFactor pilot namespace")
    if "\n" in target or "\r" in target or len(target) > 200:
        raise ValueError("invalid credential target")
    return target


def _failure(action: str) -> OSError:
    # Include only the Windows error code; never include a key or credential blob.
    return OSError(f"Windows Credential Manager {action} failed (code {ctypes.get_last_error()})")


def set_api_key(secret: str, *, target: str = TARGET) -> None:
    """Store a key for the current Windows account; no disk or stdout copy."""
    target = _target(target)
    if not isinstance(secret, str) or not secret or secret != secret.strip() or "\n" in secret:
        raise ValueError("key is empty or has surrounding whitespace/newlines")
    raw = secret.encode("utf-8")
    if len(raw) > 512:
        raise ValueError("key is unexpectedly long")
    blob = (ctypes.c_ubyte * len(raw)).from_buffer_copy(raw)
    cred = _CREDENTIALW()
    cred.Type = _CRED_TYPE_GENERIC
    cred.TargetName = target
    cred.CredentialBlobSize = len(raw)
    cred.CredentialBlob = ctypes.cast(blob, ctypes.POINTER(ctypes.c_ubyte))
    cred.Persist = _CRED_PERSIST_LOCAL_MACHINE
    try:
        if not _api().CredWriteW(ctypes.byref(cred), 0):
            raise _failure("write")
    finally:
        ctypes.memset(blob, 0, len(raw))


def get_api_key(*, target: str = TARGET) -> str:
    """Read the pilot key for an in-process API client; never log its value."""
    target = _target(target)
    api = _api()
    ptr = ctypes.POINTER(_CREDENTIALW)()
    if not api.CredReadW(target, _CRED_TYPE_GENERIC, 0, ctypes.byref(ptr)):
        if ctypes.get_last_error() == _ERROR_NOT_FOUND:
            raise SecretUnavailable("pilot API key is not stored for this Windows account")
        raise _failure("read")
    try:
        cred = ptr.contents
        if cred.CredentialBlobSize == 0 or cred.CredentialBlobSize > 512:
            raise OSError("pilot key credential has invalid size")
        return ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize).decode("utf-8")
    finally:
        api.CredFree(ctypes.cast(ptr, ctypes.c_void_p))


def has_api_key(*, target: str = TARGET) -> bool:
    try:
        get_api_key(target=target)
    except SecretUnavailable:
        return False
    return True


def delete_api_key(*, target: str = TARGET) -> bool:
    """Delete only a credential inside this pilot's namespace."""
    target = _target(target)
    if not _api().CredDeleteW(target, _CRED_TYPE_GENERIC, 0):
        if ctypes.get_last_error() == _ERROR_NOT_FOUND:
            return False
        raise _failure("delete")
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Local FieldFactor SKY CORE AI API-key store")
    parser.add_argument("command", choices=("set", "status", "delete"))
    args = parser.parse_args(argv)
    if args.command == "set":
        if not sys.stdin.isatty():
            raise RuntimeError("enter the key only in an interactive local terminal")
        first = getpass.getpass("OpenAI project API key (hidden): ")
        second = getpass.getpass("Repeat key (hidden): ")
        if first != second:
            raise ValueError("keys did not match; nothing was stored")
        set_api_key(first)
        print("Pilot key stored in Windows Credential Manager for this account.")
    elif args.command == "status":
        print("Pilot key stored." if has_api_key() else "Pilot key not stored.")
    else:
        confirmation = input("Type DELETE to remove the pilot key: ")
        if confirmation != "DELETE":
            print("No change.")
            return 1
        print("Pilot key deleted." if delete_api_key() else "Pilot key was not stored.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
