"""Shared five-part terminal display for Classic, the public Atlas and local tests."""
from __future__ import annotations

import hashlib
import math
import os
import sys
import time
from pathlib import Path

from .console import FORMATS, live_input
from .daylight import berlin_seconds, light_at, parse_time, preview_second
from .gif import BUILTINS, bundled, local_movie
from .prompt_hud import updatewulf_line
from .theme import load_theme


def add_arguments(parser):
    parser.add_argument("--gif-test", nargs="?", const="valley", metavar="DATEI",
                        help="GIF ohne Anmeldung testen. Optional valley, harbor, journey, grove, forge, rift oder lokaler Pfad.")
    parser.add_argument("--gif-mode", choices=FORMATS, default=os.getenv("SHELLRPG_GIF_MODE", "auto"),
                        help="Terminalfarben, monochrome ASCII-Animation oder off.")
    parser.add_argument("--gif-rows", type=int, metavar="1..24", default=os.getenv("SHELLRPG_GIF_ROWS"),
                        help="Höhe der Spielszene. Mit kino lässt sie sich vergrößern.")
    clock = parser.add_mutually_exclusive_group()
    clock.add_argument("--zeit", "--time", type=parse_time, metavar="HH:MM",
                       help="Nur Vorschau. Berliner Uhrzeit für das Licht festlegen.")
    clock.add_argument("--tageslauf", "--day-cycle", action="store_true",
                       help="Nur Vorschau. Ein Tag in 24 Sekunden oder der gewählten Testdauer.")
    parser.add_argument("--seconds", type=float, help="Laufzeit des GIF-Tests in Sekunden (0.1 bis 300).")


def validate_options(parser, args):
    if args.gif_rows is None:
        args.gif_rows = 18 if args.gif_test is not None else 1
    if args.gif_mode not in FORMATS or not 1 <= args.gif_rows <= 24:
        parser.error("Ungültiger GIF-Modus oder Zeilenzahl außerhalb 1..24.")
    if (args.zeit is not None or args.tageslauf) and (args.gif_test not in BUILTINS or args.action):
        parser.error("--zeit und --tageslauf gelten nur für die mitgelieferten GIF-Vorschauen.")
    if args.seconds is None:
        args.seconds = 24 if args.tageslauf else 8
    if not math.isfinite(args.seconds) or not .1 <= args.seconds <= 300:
        parser.error("--seconds muss zwischen 0.1 und 300 liegen.")


def demo(args, mode, *, prompt="Pangae"):
    start = time.monotonic()
    name = args.gif_test
    try:
        if name in BUILTINS:
            movie = bundled(name)
        else:
            movie = local_movie(Path(name).expanduser())
    except (ValueError, OSError):
        print("GIF nicht lesbar, beschädigt oder zu groß.", file=sys.stderr)
        return 2
    unique = len({hashlib.sha256(frame.rgb).digest() for frame in movie.frames})
    state = "Animation" if unique > 1 else "Standbild"
    detail = (f"GIF {movie.original[0]}x{movie.original[1]} | {len(movie.frames)} Frames | "
              f"{unique} verschieden | {movie.duration:.2f} s | {state}")
    preview_clock = None
    if args.tageslauf:
        def preview_clock(elapsed):
            return preview_second(elapsed / args.seconds)
    elif args.zeit is not None:
        def preview_clock(elapsed):
            return args.zeit
    heading = "Original"
    if movie.lighting:
        if preview_clock:
            heading = "Vorschau " + ("Tageslauf" if args.tageslauf else light_at(args.zeit).label)
        else:
            heading = light_at(berlin_seconds()).label if mode == "off" else "Europe/Berlin"
    theme = load_theme()
    print(detail)
    print(f"{heading} | {mode} | shell-color {theme.accent} {theme.style}", flush=True)
    if mode == "off":
        print("Nur Prüfung. Für die Wiedergabe in einem interaktiven Terminal starten.")
        return 0
    facts = ["HP 86   Mana 34   Gold 172   Lvl 7   XP 840",
             "Vorher  Du hast die letzte Wegmarke erreicht.",
             "Jetzt   Die Szene läuft lokal. Enter oder Q beendet den Test."]
    label = f"{state} | {mode} | {len(movie.frames)} Frames"
    def view():
        return prompt, facts, movie, label

    rows = args.gif_rows
    live_input(view, theme, mode, rows, timeout=args.seconds, preview=True, preview_clock=preview_clock)
    print(f"Test beendet ({time.monotonic()-start:.1f} s).")
    return 0


def scene_key(status):
    """Select a trusted animation by action, never open a server-supplied path."""
    action = str(status.get("activity_type") or status.get("active_action") or "").lower()
    reaction = str(status.get("reaction_seconds_left", "0"))
    if action in {"combat", "attack", "cast", "ritual"} or (reaction.isdecimal() and reaction.strip("0")):
        return "rift"
    if action in {"walk", "travel", "explore", "go", "move"}:
        return "journey"
    if action in {"craft", "forge", "mine", "build", "smith"}:
        return "forge"
    if action in {"hunt", "gather", "farm", "harvest", "rest"}:
        return "grove"
    media = str(status.get("media_terminal_file", "")).casefold()
    if "cube" in media or "magic" in media:
        return "rift"
    if any(s in media for s in ("forest", "wald", "dschungel", "jungle")):
        return "grove"
    if any(s in media for s in ("quarry", "mine", "smith", "forge")):
        return "forge"
    if any(s in media for s in ("harbor", "harbour", "hafen", "coast", "kueste", "küste")):
        return "harbor"
    return "valley"


class Display:
    def __init__(self, mode, rows):
        self.mode = mode
        self.rows = self.normal = rows
        self.history = []
        self.updated = 0
        self.extra = ""

    def facts(self, profile):
        if time.monotonic() >= self.updated:
            self.extra = updatewulf_line()
            self.updated = time.monotonic()+5
        stats = "  ".join(f"{label} {profile.get(key, '-')}" for label, key in
                          (("HP", "hp"), ("Mana", "mana"), ("Gold", "gold"), ("Lvl", "level"), ("XP", "xp")))
        if self.extra:
            stats += "  " + self.extra
        lines = ["-", "-"]
        for entry in (profile.get("journal") or [])[-2:]:
            if isinstance(entry, dict):
                lines.append(f"{entry.get('phase', '')}  {entry.get('text', '')}")
            else:
                lines.append(str(entry))
        return [stats, *lines[-2:]]

    def read(self, view, cwd=None):
        value = live_input(view, load_theme(), self.mode, self.rows, history=self.history, cwd=cwd)
        if value and (not self.history or self.history[-1] != value):
            self.history.append(value)
            del self.history[:-40]
        return value

    def toggle(self):
        self.rows = (16 if self.normal == 1 else 1) if self.rows == self.normal else self.normal

    def classic(self, snapshot, cwd):
        from .ui import status_countdown

        def view():
            data = snapshot()
            info = data["status"]
            profile = dict(info, hp=info.get("hp_current", "-"), mana=info.get("mana_current", "-"),
                           journal=data.get("journal", []))
            if not profile["journal"]:
                profile["journal"] = [s for s in [data.get("message"), info.get("overlay_message")] if s]
            label = " | ".join(filter(None, [info.get("location_label"), status_countdown(info),
                                             info.get("activity_type") or info.get("active_action")]))
            return info.get("character_name", "Classic"), self.facts(profile), bundled(scene_key(info)), label
        return self.read(view, cwd)
