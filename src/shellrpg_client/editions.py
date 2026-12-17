"""Atlas launchers. Neither launcher interprets shell syntax."""
from __future__ import annotations

import argparse
from dataclasses import replace
import getpass
import sys
from urllib.error import HTTPError

from . import atlas, native_session
from .console import live_input, terminal
from .daylight import atlas_lighting
from .playback import Display, add_arguments, demo, validate_options
from .theme import load_theme, safe
from .version import RELEASE_VERSION


def _options(edition, argv):
    native = edition == "native"
    description = ("Ein Spielzug pro Aufruf. Der eigene Shell-Prompt bleibt aktiv." if native else
                   "Interaktiver Atlas mit Pangae-Prompt. Alle Eingaben gehören zum Spiel.")
    parser = argparse.ArgumentParser(prog="shellrpg-" + edition, description=description,
                                     allow_abbrev=False)
    parser.add_argument("--version", action="version", version=f"ShellRPG {edition} {RELEASE_VERSION}")
    add_arguments(parser)
    if native:
        parser.add_argument("move", nargs=argparse.REMAINDER, metavar="SPIELZUG",
                            help="login, status, eingabe, kino, logout oder ein Spielbefehl wie erkunden")
        parser.epilog = "rpg eingabe liest eine Zeile direkt aus dem Terminal. Spielkonto vorher im Browser anlegen."
    args = parser.parse_args(argv)
    move = getattr(args, "move", [])
    if move[:1] == ["--"]:
        move = move[1:]
    if move and args.gif_test is not None:
        parser.error("Die Vorschau lässt sich nicht mit einem Spielzug verbinden.")
    args.action = " ".join(move).strip()
    if args.gif_rows is None and native and args.action.casefold() in {"kino", "watch"}:
        args.gif_rows = 16
    validate_options(parser, args)
    return args


def _print_state(client, profile, display):
    theme = load_theme()
    scene = profile.get("activity_scene") or {}
    label = " · ".join(filter(None, (profile.get("action_status"), scene.get("terrain_name"))))
    for line in (client.nick, *display.facts(profile), label):
        if line:
            text = safe(line)
            print(text if display.mode == "off" else theme.paint(text, display.mode))


def _movie(client, display, profile, seconds):
    if display.mode == "off" or not atlas.scene_id(profile):
        _print_state(client, profile, display)
        return
    try:
        clip = client.movie(atlas.scene_id(profile))
    except HTTPError as exc:
        exc.close()
        if exc.code != 409:
            raise
        profile = client.state()
        if not atlas.scene_id(profile):
            _print_state(client, profile, display)
            return
        clip = client.movie(atlas.scene_id(profile))
    clip = replace(clip, lighting=atlas_lighting(profile["activity_scene"]))
    facts = display.facts(profile)
    print(safe(client.nick) + " · Enter oder Q beendet die Szene.")
    live_input(lambda: (None, facts, clip, profile.get("action_status") or ""),
               load_theme(), display.mode, display.rows, timeout=seconds, preview=True)


def _interactive():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise native_session.SessionError("Dafür ist ein interaktives Terminal erforderlich.")


def _native(args, mode):
    client = atlas.Atlas()
    display = Display(mode, args.gif_rows)
    move = args.action
    verb = move.casefold()
    signing_out = verb in {"logout", "ende", "exit", "quit"}
    if verb.startswith(("login ", "login\t", "logout ", "logout\t")):
        print("Login und Logout ohne Argumente aufrufen.", file=sys.stderr)
        return 2
    try:
        active = native_session.load(client)
        if signing_out:
            if active:
                native_session.clear()
                client.logout()
            print("Lokal abgemeldet.")
            return 0
        if verb == "login" or (not move and not active):
            if active:
                print("Bereits angemeldet als " + safe(client.nick) + ". Wechsel mit rpg logout.")
                return 0
            _interactive()
            saved = False
            try:
                if not client.login():
                    return 1
                profile = client.state()
                native_session.save(client)
                saved = True
            finally:
                if not saved:
                    client.logout()
            _print_state(client, profile, display)
            print("rpg erkunden · rpg kino · rpg eingabe · rpg logout")
            return 0
        if not active:
            print("Zuerst rpg login ausführen.", file=sys.stderr)
            return 1
        if verb in {"kino", "watch"}:
            _movie(client, display, client.state(), args.seconds)
            return 0
        if not move or verb == "status":
            _print_state(client, client.state(), display)
            return 0
        if verb in {"eingabe", "input"}:
            _interactive()
            move = input("Spielzug > ").strip()
        if not move or len(move) > 512 or not move.isprintable():
            print("Bitte genau einen Spielzug mit höchstens 512 Zeichen eingeben.", file=sys.stderr)
            return 2
        # A failed command is never retried, including when a response was lost.
        result = client.command("help" if move.casefold() == "hilfe" else move)
        for line in str(result.get("response", "")).splitlines():
            print(safe(line))
        if isinstance(result.get("character"), dict):
            _print_state(client, result["character"], display)
        return 0
    except native_session.SessionError as exc:
        if signing_out:
            try:
                native_session.clear()
            except (OSError, native_session.SessionError):
                print("Sitzungsdatei bitte prüfen. Abmeldung nicht bestätigt.", file=sys.stderr)
            else:
                print("Lokale Sitzung entfernt. Abmeldung am Server nicht bestätigt.", file=sys.stderr)
        else:
            print(str(exc), file=sys.stderr)
    except getpass.GetPassWarning:
        print("Verdeckte Eingabe nicht möglich.", file=sys.stderr)
    except HTTPError as exc:
        exc.close()
        if exc.code in (401, 403):
            print("Anmeldung oder Figur prüfen. rpg logout und rpg login verwenden.", file=sys.stderr)
        else:
            print(f"Atlas · HTTP {exc.code}. Kein automatischer zweiter Versuch.", file=sys.stderr)
    except BrokenPipeError:
        return 1
    except atlas.ERRORS:
        print("Sitzung oder Antwort nicht lesbar. Vor dem nächsten Spielzug rpg status prüfen.", file=sys.stderr)
    return 1


def _run(edition, argv):
    args = _options(edition, argv)
    try:
        with terminal(args.gif_mode) as mode:
            if args.gif_test is not None:
                return demo(args, mode, prompt=None if edition == "native" else "Pangae")
            if edition == "pangae":
                return atlas.play(mode, args.gif_rows, prompt="Pangae")
            return _native(args, mode)
    except (KeyboardInterrupt, EOFError):
        print()
        return 130
    except BrokenPipeError:
        return 1


def native(argv=None):
    return _run("native", argv)


def pangae(argv=None):
    return _run("pangae", argv)
