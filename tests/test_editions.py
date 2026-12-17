"""Clients sharing the Atlas protocol, with separate terminal ownership."""
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

from shellrpg_client import app, atlas, editions, native_session
from shellrpg_client.version import VERSION


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    folder = tmp_path / "runtime"
    folder.mkdir(mode=0o700)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(folder))
    monkeypatch.setenv("LOCALAPPDATA", str(folder))
    monkeypatch.setenv("PS1", "my-shell>")
    monkeypatch.setattr(editions, "_interactive", lambda: None)
    monkeypatch.setattr(editions, "load_theme", lambda: None)
    monkeypatch.setattr(atlas.getpass, "getpass", lambda prompt: "mock-input")
    calls = []

    def request(self, route, body=None, **kw):
        calls.append((route, body))
        if route == "accounts/login":
            return {"session": "X"*43, "account": {"characters": [{"nick": "Irma Ost"}]}}
        assert self.token == "X"*43
        if route == "accounts/logout":
            return {"ok": True}
        assert self.nick == "Irma Ost"
        return {"character": {"hp": 91, "mana": 8, "level": 1, "xp": 2, "gold": 3,
                              "journal": ["Alter Eintrag", "Neuer Eintrag"], "action_status": "Am Kai"},
                "response": "Fund \x1b[2J\nzehn Silber"}

    monkeypatch.setattr(atlas.Atlas, "request", request)
    return calls


def run(*words):
    return editions.native(["--gif-mode", "off", *words])


def test_native_session_and_one_action_at_a_time(isolated, capsys):
    before = os.getcwd()
    assert run("login") == 0
    file = native_session.location()
    assert file and file.is_file()
    assert b"mock-input" not in file.read_bytes()
    if os.name == "posix":
        assert file.stat().st_mode & 0o777 == 0o600
        assert file.parent.stat().st_mode & 0o777 == 0o700
    else:
        assert b"X"*43 not in file.read_bytes()
    assert run("status") == 0
    assert run("werft", "bau", "ship-race-human-kutter") == 0
    assert run("kino") == 0
    assert run("ende") == 0
    assert not file.exists()
    assert os.environ["PS1"] == "my-shell>" and os.getcwd() == before
    output = capsys.readouterr().out
    for part in ("Irma Ost", "HP 91", "Alter Eintrag", "Neuer Eintrag", "Am Kai", "Fund", "zehn Silber"):
        assert part in output
    for part in ("Pangae>", "mock-input", "X"*43, "\x1b"):
        assert part not in output
    assert [cmd["command"] for route, cmd in isolated if route == "command"] == ["werft bau ship-race-human-kutter"]
    assert isolated[-1][0] == "accounts/logout"


def test_native_raw_line_does_not_invoke_a_shell(isolated, monkeypatch, tmp_path):
    assert run() == 0
    marker = tmp_path / "unexpected"
    line = f"orakel $(touch {marker}) | echo ; cd /"
    monkeypatch.setattr("builtins.input", lambda prompt: line)
    assert run("eingabe") == 0
    assert isolated[-1] == ("command", {"nick": "Irma Ost", "command": line})
    assert not marker.exists()
    assert run("logout") == 0


def test_multiline_and_credential_arguments_never_sent(isolated):
    assert run("login", "not-a-password") == 2
    assert run("erkunden") == 1
    assert isolated == []
    assert run("login") == 0
    assert run("erkunden\nwerft") == 2
    assert run("x"*513) == 2
    assert all(route != "command" for route, body in isolated)


def test_native_failure_never_replays_move(isolated, monkeypatch):
    assert run("login") == 0
    attempted = []

    def lost(self, value):
        attempted.append(value)
        raise TimeoutError

    monkeypatch.setattr(atlas.Atlas, "command", lost)
    assert run("erkunden") == 1
    assert attempted == ["erkunden"]
    assert run("status") == 0


def test_other_login_never_overwrites_session(isolated):
    assert run("login") == 0
    other = atlas.Atlas()
    other.token, other.nick = "A"*43, "Una"
    with pytest.raises(native_session.SessionError):
        native_session.save(other)
    assert native_session.load(other) and other.nick == "Irma Ost"
    assert run("logout") == run("logout") == 0


def test_aborted_registration_invalidates_session(isolated, monkeypatch):
    def no_slot(self):
        self.token = "X"*43
        return False

    monkeypatch.setattr(atlas.Atlas, "login", no_slot)
    assert run("login") == 1
    assert isolated == [("accounts/logout", {})]
    assert not native_session.load(atlas.Atlas())


@pytest.mark.skipif(os.name != "posix", reason="POSIX permissions")
def test_unsafe_permissions_symlinks_and_corrupt_state(isolated, tmp_path):
    assert run("login") == 0
    path = native_session.location()
    path.chmod(0o644)
    assert run("status") == 1
    path.unlink()
    innocent = tmp_path / "other"
    innocent.write_text("unchanged")
    path.symlink_to(innocent)
    assert run("status") == 1
    assert run("logout") == 1
    assert innocent.read_text() == "unchanged"
    assert not path.is_symlink()
    path.write_text("incomplete")
    path.chmod(0o600)
    assert run("status") == 1
    path.parent.chmod(0o755)
    assert run("logout") == 1
    assert path.exists()


def test_independent_pangae_session(monkeypatch, isolated):
    assert run("login") == 0
    prior = native_session.location().read_bytes()
    seen = []

    def read(self, view):
        name, facts, _, _ = view()
        seen.append((name, facts[0]))
        return "cd /" if len(seen) == 1 else "ende"

    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(atlas.Display, "read", read)
    monkeypatch.setattr(atlas.LiveScene, "__enter__", lambda self: self)
    monkeypatch.setattr(atlas.LiveScene, "__exit__", lambda *args: None)
    cwd = os.getcwd()
    assert editions.pangae(["--gif-mode", "off"]) == 0
    assert os.getcwd() == cwd
    assert len(seen) == 2 and all(n == "Pangae" and "Irma Ost" in line for n, line in seen)
    assert ("command", {"nick": "Irma Ost", "command": "cd /"}) in isolated
    assert native_session.location().read_bytes() == prior


@pytest.mark.parametrize("edition", ["native", "pangae"])
def test_profileless_gif_and_launchers(edition, tmp_path):
    root = Path(__file__).resolve().parents[1]
    archive = root / "portable" / f"shellrpg-{edition}-{VERSION}.pyz"
    with zipfile.ZipFile(archive) as z:
        assert "shellrpg_client/app.py" not in z.namelist()
        assert z.read("__main__.py").startswith(f"from shellrpg_client.editions import {edition} as main".encode())
    env = dict(os.environ, HOME=str(tmp_path), XDG_RUNTIME_DIR=str(tmp_path), LOCALAPPDATA=str(tmp_path))
    result = subprocess.run([sys.executable, "-ISB", str(archive), "--gif-test"], env=env,
                            capture_output=True, timeout=12, check=True)
    assert b"24 Frames" in result.stdout and b"\x1b" not in result.stdout
    assert not list(tmp_path.iterdir())


def test_launch_from_legacy_entry_point(monkeypatch):
    monkeypatch.setattr(editions, "native", lambda args: 13 if args == ["status"] else 7)
    monkeypatch.setattr(editions, "pangae", lambda args: 17 if not args else 7)
    assert app.main(["native", "status"]) == 13
    assert app.main(["pangae"]) == 17
