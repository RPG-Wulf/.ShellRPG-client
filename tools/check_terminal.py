"""Exercise both published Atlas zipapps offline, without using a player's session."""

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FLAGS = {
    "bash": ["--noprofile", "--norc"],
    "zsh": ["-f"],
    "fish": ["--no-config"],
    "csh": ["-f"],
    "tcsh": ["-f"],
}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def artifacts(root):
    version = (root / "VERSION").read_text(encoding="ascii").strip().removeprefix("v")
    require(re.fullmatch(r"[0-9]+(?:[.][0-9]+){2}", version), "Invalid version")
    folder = root / "portable"
    digests = (folder / "SHA256SUMS").read_text(encoding="ascii").splitlines()
    apps = {}
    for edition in ("native", "pangae"):
        app = folder / f"shellrpg-{edition}-{version}.pyz"
        digest = hashlib.sha256(app.read_bytes()).hexdigest()
        require(f"{digest}  {app.name}" in digests, f"Checksum mismatch for {app.name}")
        apps[edition] = app
    return apps


# Use two isolated interpreters so an in-memory cache cannot satisfy the test.
SESSION = """
import os, sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,sys.argv[1])
from shellrpg_client import native_session as store
data = SimpleNamespace(nick="Testfigur", token="A"*43)
saved = SimpleNamespace()
if sys.argv[2] == "save":
    assert not store.load(saved)
    store.save(data)
    path = store.location()
    assert path.parent.parent == Path.cwd()
    if os.name == "nt":
        assert b"Testfigur" not in path.read_bytes() and b"A"*43 not in path.read_bytes()
    else:
        assert path.stat().st_mode & 0o777 == 0o600
else:
    assert store.load(saved) and saved == data
    try:
        store.save(data)
    except store.SessionError:
        pass
    else:
        raise RuntimeError("Login unexpectedly replaced a session")
    store.clear()
    assert not store.load(saved)
"""


def check_session(app, directory, env):
    for step in ("save", "restore"):
        subprocess.run(
            [sys.executable, "-ISB", "-c", SESSION, str(app), step],
            env=env,
            cwd=directory,
            check=True,
            timeout=60,
            stdin=subprocess.DEVNULL,
        )
    print("OK Native session across two processes, collision, logout", flush=True)


def check_render(raw, edition):
    plain = re.sub(rb"\x1b\[[0-9;?]*[a-zA-Z]", b"", raw)
    require(
        b"24 Frames" in plain and b"Berlin" in plain and b"Test beendet" in plain,
        "Incomplete preview",
    )
    require((b"Pangae" in plain) == (edition == "pangae"), "Wrong prompt")
    require(b"38;5;39m" in raw, "Shell-Color accent missing")
    # Match the same animated row at two times. Repainting an identical
    # frame or changing only the clock must not count as motion.
    first = {}
    for row, pixels in re.findall(rb"\x1b\[([0-9]+)A\x1b\[2K([^\r\n]+)", raw):
        if "▀".encode() in pixels and first.setdefault(row, pixels) != pixels:
            return
    raise RuntimeError("No animation in the scene")


def check_pty(shell, edition, app, directory, env):
    import fcntl
    import pty
    import select
    import signal
    import struct
    import termios

    binary = shutil.which(shell)
    require(binary, f"Shell unavailable: {shell}")
    # No paths, user text or external arguments are spliced into the command.
    command = "./python -X utf8 -ISB ./preview.pyz --gif-test --tageslauf --seconds 2 --gif-rows 10"
    args = [
        str(Path(binary).absolute()),
        *FLAGS.get(Path(shell).name, []),
        "-c",
        command,
    ]
    shutil.copyfile(app, directory / "preview.pyz")
    master, slave = pty.openpty()
    try:
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        before = termios.tcgetattr(slave)
        raw = bytearray()
        with subprocess.Popen(
            args,
            stdin=slave,
            stdout=slave,
            stderr=slave,
            env=env,
            cwd=directory,
            start_new_session=True,
        ) as proc:
            try:
                end = time.monotonic() + 75
                while True:
                    require(
                        time.monotonic() < end and len(raw) < 4000000,
                        "Preview limit reached",
                    )
                    if select.select([master], [], [], 0.1)[0]:
                        raw.extend(os.read(master, 65536))
                    elif proc.poll() is not None:
                        break
                require(proc.returncode == 0, f"{shell} failed with {proc.returncode}")
            finally:
                if proc.poll() is None:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
        check_render(bytes(raw), edition)
        os.write(master, b"after\n")
        require(
            select.select([slave], [], [], 2)[0] and os.read(slave, 64) == b"after\n",
            "Next input was lost",
        )
        require(termios.tcgetattr(slave) == before, "Terminal attributes changed")
    finally:
        os.close(master)
        os.close(slave)
    print(f"OK {shell} {edition} animation, prompt, stty, next input", flush=True)


def windows_modes():
    import ctypes
    from ctypes import wintypes

    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.GetStdHandle.argtypes = [wintypes.DWORD]
    api.GetStdHandle.restype = wintypes.HANDLE
    api.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    modes = []
    for stream in (-10, -11):
        value = wintypes.DWORD()
        require(
            api.GetConsoleMode(api.GetStdHandle(stream), ctypes.byref(value)),
            "Use an interactive Windows console",
        )
        modes.append(value.value)
    return modes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--shell", action="append", help="POSIX shell to test (repeatable, default sh)"
    )
    parser.add_argument(
        "--session-only", action="store_true", help="Skip terminal previews"
    )
    args = parser.parse_args()
    if args.shell and (os.name == "nt" or args.session_only):
        parser.error("--shell requires POSIX and enabled previews")
    apps = artifacts(REPO)
    with tempfile.TemporaryDirectory(prefix="shellrpg-qa-") as temp:
        directory = Path(temp).resolve()
        env = {
            key: os.environ[key]
            for key in (
                "PATH",
                "SystemRoot",
                "SYSTEMROOT",
                "WINDIR",
                "COMSPEC",
                "LD_LIBRARY_PATH",
            )
            if key in os.environ
        }
        for key in (
            "HOME",
            "USERPROFILE",
            "LOCALAPPDATA",
            "XDG_RUNTIME_DIR",
            "TMPDIR",
            "TMP",
            "TEMP",
        ):
            env[key] = str(directory)
        env.update(
            TERM="xterm-256color",
            LC_ALL="en_US.UTF-8",
            SHELL_COLOR="skyblue",
            SHELL_COLOR_PS1_STYLE="compact",
        )
        check_session(apps["native"], directory, env)
        if args.session_only:
            return
        if os.name == "nt":
            for edition, app in apps.items():
                before = windows_modes()
                subprocess.run(
                    [
                        sys.executable,
                        "-ISB",
                        str(app),
                        "--gif-test",
                        "--tageslauf",
                        "--seconds",
                        "3",
                        "--gif-rows",
                        "10",
                    ],
                    check=True,
                    env=env,
                    cwd=directory,
                    timeout=60,
                )
                require(windows_modes() == before, "Windows console modes changed")
                print(
                    f"OK {edition} console modes. Check animation and prompt visually."
                )
        else:
            (directory / "python").symlink_to(sys.executable)
            for shell in args.shell or ["sh"]:
                for edition, app in apps.items():
                    check_pty(shell, edition, app, directory, env)


if __name__ == "__main__":
    main()
