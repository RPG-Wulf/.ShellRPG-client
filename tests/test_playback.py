from __future__ import annotations

import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
from urllib.error import HTTPError

import pytest

from shellrpg_client import app, atlas, console, gif
from shellrpg_client.playback import Display, scene_key
from shellrpg_client.terminal_layout import display_width, strip_ansi
from shellrpg_client.theme import load_theme, safe


@pytest.mark.parametrize("name", ["valley", "harbor", "journey", "grove", "forge", "rift"])
def test_real_animated_fixtures(name):
    m = gif.bundled(name)
    assert m.original == (192, 96)
    assert len(m.frames) == len({f.rgb for f in m.frames}) == 24
    assert m.duration == pytest.approx(2.88)
    assert m.at(.13)[0] == 1
    assert m.at(m.duration + .26)[0] == 2
    for mode in ("rgb", "256", "16", "ascii"):
        frames = [gif.raster(m, i, 51, 9, mode) for i in range(len(m.frames))]
        assert len({tuple(lines) for lines in frames}) > 15
        assert all(display_width(line) <= 51 for lines in frames for line in lines)
        if mode == "ascii":
            assert all("\x1b" not in line for lines in frames for line in lines)
        else:
            assert all(line.endswith("\x1b[0m") for lines in frames for line in lines)
    assert len({gif.raster(m, i, 43, 1, "ascii")[0] for i in range(len(m.frames))}) > 4


def _tiny(dispose):
    # Two pixels. Red background, then a green patch and a transparent pixel.
    def patch(x, code, control):
        gce = b"!\xf9\x04" + bytes([control, 12, 0, 0, 0])
        return (gce + b"," + struct.pack("<HHHHB", x, 0, 1, 1, 0)
                + bytes([2, 2, 4 | (code << 3) | 64, 1, 0]))
    return (b"GIF89a" + struct.pack("<HHBBB", 2, 1, 129, 0, 0)
            + bytes.fromhex("000000 ff0000 00ff00 0000ff")
            + patch(0, 1, 4) + patch(0, 2, dispose << 2) + patch(1, 0, 1) + b";")


@pytest.mark.parametrize("method, expected", [(1, "00ff00"), (2, "000000"), (3, "ff0000")])
def test_offsets_disposal_and_transparency(method, expected):
    m = gif.decode(_tiny(method))
    assert m.frames[0].rgb[:3].hex() == "ff0000"
    assert m.frames[1].rgb[:3].hex() == "00ff00"
    assert m.frames[2].rgb.hex() == expected + "000000"


@pytest.mark.parametrize("payload", [
    b"not-gif", b"GIF89a", b"GIF87a" + b"\xff"*7, b"GIF89a"+b"\x00"*80,
    _tiny(1)[:-1], _tiny(1)[:39], _tiny(1).replace(b"\x02\x02L", b"\xff\x02L"),
    _tiny(1)[:25]+_tiny(1)[25:-1]*61+b";",
])
def test_decode_rejects_malformed_or_oversize(payload):
    with pytest.raises(ValueError):
        gif.decode(payload)


def test_editor_handles_movement_history_and_wide_input():
    typed = console.Editor(["erkunden", "hilfe"])
    for key in ["up", "up", "down", "down", "秋", "ü", "z", "left", "delete", "home", "x", "\b", "end"]:
        typed.push(key)
    assert typed.visible(2) == ("ü", 0)
    assert typed.push("\r") == "秋ü"
    typed.push("\x15")
    with pytest.raises(EOFError):
        typed.push("\x04")
    with pytest.raises(KeyboardInterrupt):
        typed.push("\x03")


def test_windows_extended_keys_and_unicode():
    class Fake:
        values = iter(["\xe0", "K", "\0", "S", "ü", "\ud83c", "\udf0d"])

        def kbhit(self):
            return True

        def getwch(self):
            return next(self.values)
    reader = console.WindowsKeys(Fake())
    assert [reader.read(.1) for _ in range(4)] == ["left", "delete", "ü", "🌍"]


def test_windows_vt_restored_on_interrupt(monkeypatch):
    restored = []
    with monkeypatch.context() as m:
        m.setattr(console, "_enable_windows", lambda: lambda: restored.append(True))
        m.setattr(console, "os", type("Win", (), dict(name="nt", getenv=staticmethod(os.getenv), environ=os.environ)))
        m.setattr(sys, "stdin", type("Input", (), {"isatty": lambda x: True})())
        m.setattr(sys, "stdout", type("Output", (), {"isatty": lambda x: True, "encoding": "utf-8"})())
        m.setenv("TERM", "xterm")
        with pytest.raises(KeyboardInterrupt), console.terminal():
            raise KeyboardInterrupt
    assert restored == [True]


def test_shell_color_files_overrides_and_no_command_execution(tmp_path):
    root = tmp_path / ".config" / "shell-color"
    root.mkdir(parents=True)
    (root / "color").write_text("mint\n")
    (root / "ps1_style").write_text("arrow-ip")
    (root / "path_position").write_text("outside")
    theme = load_theme({}, tmp_path)
    assert theme.accent == 85 and theme.style == "arrow" and theme.outside
    assert strip_ansi(theme.prompt("Mina", None, 90, "256")) == "<Mina> "
    override = {"SHELL_COLOR": "140", "SHELL_COLOR_PS1_STYLE": "brackets"}
    assert load_theme(override, tmp_path).accent == 140
    override["SHELL_COLOR"] = "$(touch invalid)\n\x1b[2J"
    assert load_theme(override, tmp_path).accent == 85
    assert "\x1b" not in safe("test\x1b[2J\x1b]0;title\x07")
    assert "\n" not in theme.prompt("X\nY", None, 80, "ascii")


def test_powershell_utf8_bom_and_colors(tmp_path):
    root = tmp_path/"shell-color"
    root.mkdir()
    raw = {"Color": 39, "TextColor": 102, "NumberColor": 13, "BoldNumbers": False,
           "Path": "Leaf", "Style": "Brackets", "Label": "Bracketed", "IpAddress": "private"}
    (root/"config.json").write_text(json.dumps(raw), encoding="utf-8-sig")
    theme = load_theme({"LOCALAPPDATA": str(tmp_path)}, tmp_path)
    prompt = theme.prompt("A2", Path("parent")/"leaf", 80, "256")
    assert "private" not in prompt
    assert strip_ansi(prompt) == "[PS] [A2 leaf]> "
    assert all(f"38;5;{n}m" in prompt for n in (39, 102, 13))
    assert "\x1b[1;" not in prompt


@pytest.mark.parametrize("setting,expected", [("Leaf", "leaf"), ("HomeRelative", str(Path("~")/"leaf")),
                                               ("Full", str(Path.home()/"leaf"))])
def test_shell_color_path_in_home(tmp_path, setting, expected):
    folder = tmp_path/"shell-color"
    folder.mkdir()
    config = {"Path": setting, "Label": "None", "Style": "Brackets"}
    (folder/"config.json").write_text(json.dumps(config), encoding="utf-8")
    theme = load_theme({"LOCALAPPDATA": str(tmp_path)}, tmp_path)
    assert theme.prompt("A2", Path.home()/"leaf", 512, "ascii") == f"[A2 {expected}]> "


def test_no_color_does_not_silence_animation(monkeypatch):
    monkeypatch.setenv("NO_COLOR", "")
    assert console.choose_mode("rgb", True, "utf-8") == "ascii"
    assert console.choose_mode("256", False, "utf-8") == "off"
    monkeypatch.delenv("NO_COLOR")
    assert console.choose_mode("auto", True, "ascii") == "ascii"


def test_game_layout_and_no_global_io(monkeypatch):
    monkeypatch.setattr("shellrpg_client.playback.updatewulf_line", lambda: "")
    hud = Display("256", 1)
    rows = hud.facts({"hp": 8, "level": 9, "xp": 220, "gold": 6, "mana": 1,
                      "journal": ["ignored", "older", {"phase": "Ende", "text": "latest"}]})
    assert rows[0] == "HP 8  Mana 1  Gold 6  Lvl 9  XP 220"
    assert rows[1:] == ["older", "Ende  latest"]
    assert scene_key({"media_terminal_file": "../../test.gif"}) == "valley"
    assert scene_key({"active_action": "walk"}) == "journey"
    assert scene_key({"activity_type": "gather"}) == "grove"
    hud.toggle()
    assert hud.rows > 1
    hud.toggle()
    assert hud.rows == 1


def test_noninteractive_demo(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(app, "discover", lambda *_: pytest.fail("demo must be offline"))
    bad = tmp_path/"invalid.gif"
    bad.write_bytes(b"bad")
    assert app.main(["--gif-test", str(bad)]) == 2
    assert app.main(["--gif-test"]) == 0
    text = capsys.readouterr().out
    assert "\x1b" not in text and "24 Frames" in text
    assert app.main(["spielen"]) == 2


class Service:
    nick = "Edda"

    def __init__(self):
        self.key = "first"

    def state(self):
        return {"activity_scene": {"id": self.key}}

    def movie(self, key):
        if key == "first":
            self.key = "second"
            raise HTTPError("https://example.invalid", 409, "stale", {}, io.BytesIO())
        return gif.bundled("harbor")


def test_scene_conflict_reloads_once_and_new_snapshot_discards_old_result():
    api = Service()
    scene = atlas.LiveScene(api, Display("ascii", 1), api.state())
    scene.refresh_once()
    assert atlas.scene_id(scene.profile) == "second" and scene.clip
    scene.publish({"activity_scene": {"id": "third"}})
    assert scene.clip is None

    def slow(key):
        scene.publish({"activity_scene": {"id": "fourth"}})
        return gif.bundled("grove")

    api.movie = slow
    scene.refresh_once()
    assert atlas.scene_id(scene.profile) == "fourth" and scene.clip is None


def test_new_account_uses_regional_homepage_and_direct_api(monkeypatch, capsys):
    client = atlas.Atlas()
    calls = []

    def send(request, timeout):
        calls.append((request.get_method(), request.full_url))
        return io.BytesIO(json.dumps({"ok": True, "session": "local-session",
                                    "account": {"characters": []}}).encode())

    monkeypatch.setattr(atlas.getpass, "getpass", lambda prompt: "local-input")
    monkeypatch.setattr(client.http, "open", send)
    assert client.login() is False
    client.logout()
    assert calls == [
        ("POST", "https://shellrpg.spinnenhain.org/api/accounts/login"),
        ("POST", "https://shellrpg.spinnenhain.org/api/accounts/logout"),
    ]
    text = capsys.readouterr().out
    assert "Lege zuerst unter https://shellrpg.spinnenhain.org/ eine Figur an." in text
    assert "/idleQuest" not in text and "local-session" not in text and "local-input" not in text
    assert client.token == ""


def test_account_requests_never_redirect_and_logout_forgets_session(monkeypatch):
    client = atlas.Atlas()
    client.token = "ephemeral"
    assert atlas.NoRedirect().redirect_request() is None

    def offline(*args):
        raise OSError
    monkeypatch.setattr(client, "request", offline)
    client.logout()
    assert not client.token


@pytest.mark.skipif(os.name != "posix", reason="Uses a real POSIX pseudoterminal")
def test_pty_frames_input_and_terminal_restoration():
    import pty
    import select
    import termios

    master, slave = pty.openpty()
    before = termios.tcgetattr(slave)
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]/"src"),
               TERM="xterm-256color", PYTHONIOENCODING="utf-8", NO_COLOR="1")
    try:
        proc = subprocess.Popen([sys.executable, "-B", "-m", "shellrpg_client", "--gif-test", "--seconds", "8"],
                                stdin=slave, stdout=slave, stderr=slave, env=env)
        data = bytearray()
        sent = False
        deadline = time.monotonic()+7
        while proc.poll() is None and time.monotonic() < deadline:
            if select.select([master], [], [], .12)[0]:
                data.extend(os.read(master, 8192))
            if data.count(b"\x1b[2K") > 48 and not sent:
                os.write(master, b"q")
                sent = True
        if proc.poll() is None:
            proc.kill()
        assert proc.wait() == 0 and sent
        assert b"38;" not in data and b"24 Frames" in data
        # NetBSD sets PENDIN on returning to canonical input. Exercise
        # the next line, then compare the complete terminal state.
        restored = termios.tcgetattr(slave)
        if restored != before:
            pending = before.copy()
            pending[3] |= getattr(termios, "PENDIN", 0)
            assert restored == pending
        os.write(master, b"after\n")
        assert select.select([slave], [], [], 1)[0]
        assert os.read(slave, 100) == b"after\n"
        assert termios.tcgetattr(slave) == before
    finally:
        os.close(master)
        os.close(slave)
