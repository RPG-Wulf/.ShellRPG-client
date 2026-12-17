"""Regression checks for the offline release probe."""

import hashlib
import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

PROBE = Path(__file__).resolve().parents[1] / "tools/check_terminal.py"
checks = runpy.run_path(str(PROBE))


def test_repeated_frame_with_changing_clock_is_not_motion():
    header = b"24 Frames, Berlin, Test beendet\x1b[38;5;39m"
    start = b"\r\x1b[4A\x1b[2K"
    row = start + b"\x1b[38;5;123m" + "▀".encode() * 48 + b"\r"
    raw = header + row * 30 + b"\r\x1b[1A\x1b[2KBerlin 02:00\r"
    with pytest.raises(RuntimeError, match="No animation"):
        checks["check_render"](raw, "native")
    changed = raw + row.replace(b"123m", b"124m")
    checks["check_render"](changed, "native")
    checks["check_render"](changed + b"[Pangae]>", "pangae")
    with pytest.raises(RuntimeError, match="Wrong prompt"):
        checks["check_render"](changed + b"[Pangae]>", "native")
    with pytest.raises(RuntimeError, match="Wrong prompt"):
        checks["check_render"](changed, "pangae")


def test_probe_rejects_a_modified_download(tmp_path):
    (tmp_path / "VERSION").write_text("v1.2.3\n", encoding="ascii")
    folder = tmp_path / "portable"
    folder.mkdir()
    lines = []
    for edition in ("native", "pangae"):
        app = folder / f"shellrpg-{edition}-1.2.3.pyz"
        app.write_bytes(edition.encode())
        lines.append(f"{hashlib.sha256(app.read_bytes()).hexdigest()}  {app.name}\n")
    (folder / "SHA256SUMS").write_text("".join(lines), encoding="ascii")
    originals = checks["artifacts"](tmp_path)
    originals["native"].write_bytes(b"partial")
    with pytest.raises(RuntimeError, match="Checksum mismatch"):
        checks["artifacts"](tmp_path)


def test_temporary_session_does_not_open_the_callers_session(tmp_path, monkeypatch):
    folder = tmp_path / "runtime"
    folder.mkdir(mode=0o700)
    for key in ("XDG_RUNTIME_DIR", "LOCALAPPDATA", "HOME", "USERPROFILE"):
        monkeypatch.setenv(key, str(folder))
    sentinel = (
        folder
        / ("ShellRPG-Native" if os.name == "nt" else "shellrpg-native")
        / "atlas.session"
    )
    sentinel.parent.mkdir(mode=0o700)
    sentinel.write_bytes(b"leave this intact")
    result = subprocess.run(
        [sys.executable, "-IB", str(PROBE), "--session-only"],
        capture_output=True,
        check=True,
        timeout=60,
        cwd=tmp_path,
    )
    assert b"OK Native session" in result.stdout
    assert sentinel.read_bytes() == b"leave this intact"
