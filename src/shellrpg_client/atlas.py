"""Terminal consumer of the public, account-scoped Pangae HTTP interface."""
from __future__ import annotations

import getpass
import json
import sys
import threading
import warnings
from dataclasses import replace
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .daylight import atlas_lighting
from .gif import MAX_FILE, decode
from .playback import Display
from .theme import safe
from .version import VERSION

BASE = "https://shellrpg.spinnenhain.org"
ERRORS = (OSError, ValueError, HTTPException, KeyError, TypeError)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Atlas:
    def __init__(self):
        self.http = build_opener(NoRedirect())
        self.token = ""
        self.nick = ""

    def request(self, route, body=None, *, scene=None):
        headers = {"User-Agent": f"ShellRPG-Atlas/{VERSION} (terminal)",
                   "Accept": "image/gif" if scene else "application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        request = Request(BASE+"/api/"+route, data, headers)
        with self.http.open(request, timeout=70 if route == "command" else 7) as reply:
            limit = MAX_FILE if scene else 2 * 1024 * 1024
            raw = reply.read(limit+1)
            if len(raw) > limit:
                raise ValueError("Antwort zu groß")
            if scene:
                if reply.headers.get("X-Scene-Id") != scene:
                    raise ValueError("Szene hat gewechselt")
                return decode(raw)
            result = json.loads(raw)
            if not isinstance(result, dict) or result.get("ok") is not True:
                raise ValueError("Unvollständige Spielantwort")
            return result

    def state(self):
        return self.request("state?"+urlencode({"nick": self.nick}))["character"]

    def movie(self, key):
        return self.request("scene.gif?"+urlencode({"nick": self.nick, "v": key}), scene=key)

    def command(self, value):
        return self.request("command", {"nick": self.nick, "command": value})

    def login(self):
        print(f"Bestehendes Spielkonto · {BASE}/")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            email = getpass.getpass("E-Mail > ").strip()
            password = getpass.getpass("Passwort > ")
            result = self.request("accounts/login", {"email": email, "password": password})
        token = result["session"]
        if not isinstance(token, str) or not token or not token.isprintable():
            raise ValueError("Sitzung fehlt")
        self.token = token
        slots = [slot["nick"] for slot in result["account"]["characters"]]
        if not slots:
            print(f"Lege zuerst unter {BASE}/ eine Figur an.")
            return False
        for number, name in enumerate(slots, 1):
            print(number, safe(name))
        number = int(input("Figur [1] > ").strip() or "1") if len(slots) > 1 else 1
        if not 1 <= number <= len(slots):
            raise ValueError("Ungültige Auswahl")
        self.nick = slots[number-1]
        return True

    def logout(self):
        try:
            if self.token:
                self.request("accounts/logout", {})
        except ERRORS:
            print("Abmeldung konnte nicht bestätigt werden.", file=sys.stderr)
        finally:
            self.token = ""


def scene_id(profile):
    return (profile.get("activity_scene") or {}).get("id")


class LiveScene:
    """Network and decoding stay off the keyboard path. Never redraw from a worker."""
    def __init__(self, client, display, profile):
        self.client = client
        self.display = display
        self.profile = profile
        self.clip = None
        self.lock = threading.Lock()
        self.wake = threading.Event()
        self.stop = threading.Event()
        self.serial = 0
        self.warning = ""
        self.worker = threading.Thread(target=self._refresh, name="atlas-scenes", daemon=True)

    def publish(self, profile):
        with self.lock:
            self.serial += 1
            if scene_id(self.profile) != scene_id(profile):
                self.clip = None
            self.profile = profile
            self.warning = ""
            self.wake.set()

    def refresh_once(self):
        with self.lock:
            serial, profile, clip = self.serial, self.profile, self.clip
        fresh = self.client.state()
        if not isinstance(fresh, dict):
            raise ValueError("Keine aktive Figur")
        if scene_id(profile) != scene_id(fresh):
            clip = None
        with self.lock:
            if serial != self.serial or self.stop.is_set():
                return
            self.profile, self.clip = fresh, clip
            self.warning = ""
        key = scene_id(fresh)
        if key and clip is None and self.display.mode != "off":
            try:
                clip = self.client.movie(key)
            except HTTPError as exc:
                exc.close()
                if exc.code != 409:
                    raise
                # One re-read handles a world tick between JSON and the GIF.
                fresh = self.client.state()
                key = scene_id(fresh)
                clip = self.client.movie(key) if key else None
            if clip:
                clip = replace(clip, lighting=atlas_lighting(fresh["activity_scene"]))
            with self.lock:
                if serial == self.serial and not self.stop.is_set():
                    self.profile, self.clip = fresh, clip

    def _refresh(self):
        while not self.stop.is_set():
            self.wake.clear()
            try:
                self.refresh_once()
            except ERRORS:
                with self.lock:
                    self.warning = "Letzter Stand · erneuter Abruf folgt"
            if not self.stop.is_set():
                self.wake.wait(4)

    def view(self):
        with self.lock:
            profile, clip, warning = self.profile, self.clip, self.warning
        scene = profile.get("activity_scene") or {}
        label = " · ".join(filter(None, (profile.get("action_status"), scene.get("terrain_name"),
                                        profile.get("waystory"))))
        if clip is None and self.display.mode != "off" and scene.get("id"):
            label = "Lade Szene · " + label
        return self.client.nick, self.display.facts(profile), clip, warning or label

    def __enter__(self):
        self.worker.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        self.wake.set()
        self.worker.join(timeout=1)


def play(mode, rows, *, prompt=None):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Anmeldung benötigt ein interaktives Terminal.", file=sys.stderr)
        return 2
    client = Atlas()
    display = Display(mode, rows)
    try:
        if not client.login():
            return 1
        print("kino · Bildgröße wechseln     hilfe · Befehle     ende · abmelden")
        with LiveScene(client, display, client.state()) as live:
            def view():
                name, facts, clip, label = live.view()
                if prompt:
                    facts[0] = safe(name) + " · " + facts[0]
                    name = prompt
                return name, facts, clip, label

            while True:
                text = display.read(view)
                local = text.casefold().lstrip("!")
                if local in {"ende", "exit", "quit", "shellrpg exit"}:
                    return 0
                if local in {"kino", "watch"}:
                    display.toggle()
                    continue
                if not text:
                    continue
                try:
                    result = client.command("help" if local == "hilfe" else text)
                except HTTPError as error:
                    error.close()
                    if error.code in (401, 403):
                        raise
                    print(f"Befehl abgelehnt (HTTP {error.code}).")
                    continue
                except ERRORS:
                    print("Antwort fehlt. Bitte zuerst mit status prüfen. Der Befehl wird nicht wiederholt.")
                    continue
                for line in str(result.get("response", "")).splitlines():
                    print(safe(line))
                if isinstance(result.get("character"), dict):
                    live.publish(result["character"])
                else:
                    live.wake.set()
    except getpass.GetPassWarning:
        print("Die Konsole erlaubt keine verdeckte Eingabe.", file=sys.stderr)
    except HTTPError as error:
        error.close()
        print(f"Atlas · HTTP {error.code}. Anmeldung und Figur prüfen.", file=sys.stderr)
    except ERRORS:
        print("Atlas nicht erreichbar oder Spielantwort unvollständig.", file=sys.stderr)
    finally:
        client.logout()
    return 1
