"""Short-lived Atlas login between invocations of the native shell command."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import stat
import tempfile


class SessionError(Exception):
    pass


def _private_directory(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise SessionError("Der Sitzungspfad ist kein reguläres Verzeichnis.")
    if os.name == "posix" and (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700):
        raise SessionError("Das Sitzungsverzeichnis muss dir gehören und Modus 0700 haben.")


def location(*, create=False):
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", ""))
        directory = base / "ShellRPG-Native"
    else:
        base = Path(runtime) if runtime else Path.home()
        directory = base / ("shellrpg-native" if runtime else ".shellrpg-native")
    if not base.is_absolute():
        raise SessionError("Absoluter Speicherort für die Sitzung fehlt.")
    if os.name == "posix" and runtime:
        _private_directory(base)
    if create:
        directory.mkdir(mode=0o700, exist_ok=True)
    try:
        _private_directory(directory)
    except FileNotFoundError:
        if create:
            raise
        return None
    return directory / "atlas.session"


def _dpapi(data, *, decrypt):
    """Use current-user Windows DPAPI, never the machine-wide key."""
    import ctypes as c
    from ctypes import wintypes

    class Blob(c.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", c.c_void_p)]

    crypt = c.WinDLL("crypt32", use_last_error=True)
    kernel = c.WinDLL("kernel32", use_last_error=True)
    fn = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    fn.argtypes = [c.POINTER(Blob), c.c_void_p, c.c_void_p, c.c_void_p, c.c_void_p,
                   wintypes.DWORD, c.POINTER(Blob)]
    fn.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [c.c_void_p]
    kernel.LocalFree.restype = c.c_void_p
    buf = c.create_string_buffer(data)
    source = Blob(len(data), c.addressof(buf))
    out = Blob()
    if not fn(c.byref(source), None, None, None, None, 1, c.byref(out)):  # CRYPTPROTECT_UI_FORBIDDEN
        raise SessionError("Windows konnte die Spielsitzung nicht verarbeiten.")
    try:
        return c.string_at(out.data, out.size)
    finally:
        kernel.LocalFree(out.data)


def _valid(token, nick):
    if not (isinstance(token, str) and re.fullmatch(r"[a-zA-Z0-9_-]{43}", token)
            and isinstance(nick, str) and 0 < len(nick) <= 64 and nick.isprintable()):
        raise SessionError("Ungültige Spielsitzung.")


def save(client):
    _valid(client.token, client.nick)
    path = location(create=True)
    data = json.dumps([client.token, client.nick]).encode()
    if os.name == "nt":
        data = _dpapi(data, decrypt=False)
    # Publish only a complete file. Never replace another shell's concurrent login.
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        temp = Path(tmp) / "session"
        with os.fdopen(os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o600),
                       "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        try:
            if os.name == "nt":
                temp.rename(path)  # On Windows an existing target raises FileExistsError.
            else:
                os.link(temp, path)
        except FileExistsError as exc:
            raise SessionError("Sitzung läuft bereits. Zuerst rpg logout verwenden.") from exc


def load(client):
    path = location()
    if path is None:
        return False
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise SessionError("Ungültige Sitzungsdatei.")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        actual = os.fstat(stream.fileno())
        if not os.path.samestat(info, actual) or actual.st_size > 8192:
            raise SessionError("Sitzungsdatei nicht lesbar.")
        if os.name == "posix" and (actual.st_uid != os.geteuid() or actual.st_mode & 0o077):
            raise SessionError("Die Sitzungsdatei benötigt Modus 0600 und den eigenen Benutzer.")
        data = stream.read(8193)
    try:
        if os.name == "nt":
            data = _dpapi(data, decrypt=True)
        pair = json.loads(data)
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError
        _valid(*pair)
    except (ValueError, RecursionError) as exc:
        raise SessionError("Sitzungsdatei beschädigt.") from exc
    client.token, client.nick = pair
    return True


def clear():
    path = location()
    if path is not None:
        path.unlink(missing_ok=True)
