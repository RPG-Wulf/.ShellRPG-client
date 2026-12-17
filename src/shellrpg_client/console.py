"""A single foreground writer owns only the rows immediately above its input."""
from __future__ import annotations

import codecs
import os
import shutil
import sys
import time
from contextlib import contextmanager

from .daylight import berlin_seconds, light_at
from .gif import raster
from .terminal_layout import display_width, fit_text_width
from .theme import safe

ESC = "\x1b["
FORMATS = ("auto", "rgb", "256", "16", "ascii", "off")


def _enable_windows():
    import ctypes
    from ctypes import wintypes

    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.GetStdHandle.argtypes = [wintypes.DWORD]
    api.GetStdHandle.restype = wintypes.HANDLE
    api.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    api.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    handle = api.GetStdHandle(-11)
    original = wintypes.DWORD()
    if not api.GetConsoleMode(handle, ctypes.byref(original)):
        return None
    if not api.SetConsoleMode(handle, original.value | 5):
        return None
    return lambda: api.SetConsoleMode(handle, original.value)


@contextmanager
def terminal(request="auto"):
    restore = None
    tty = (sys.stdout.isatty() and sys.stdin.isatty()
           and os.getenv("TERM", "").lower() not in ("dumb", "unknown") and request != "off")
    try:
        if tty and os.name == "nt":
            try:
                restore = _enable_windows()
            except (OSError, AttributeError):
                restore = None
            tty = restore is not None
        mode = choose_mode(request, tty, sys.stdout.encoding)
        yield mode
    finally:
        if restore:
            restore()


def choose_mode(request, tty, encoding):
    if not tty or request == "off":
        return "off"
    if "NO_COLOR" in os.environ or os.getenv("CLICOLOR") == "0":
        return "ascii"
    try:
        "▀".encode(encoding or "ascii")
    except (UnicodeError, LookupError):
        return "ascii"
    if request in FORMATS[1:]:
        return request
    term = os.environ.get("TERM", "").lower()
    if (os.getenv("COLORTERM", "").lower() in ("truecolor", "24bit") or os.getenv("WT_SESSION")
            or "direct" in term or term in {"xterm-kitty", "wezterm", "foot", "alacritty"}):
        return "rgb"
    if "256" in term or os.name == "nt":
        return "256"
    return "16"


class WindowsKeys:
    def __init__(self, module):
        self.module = module

    def read(self, timeout):
        until = time.monotonic() + timeout
        while not self.module.kbhit():
            remaining = until - time.monotonic()
            if remaining <= 0:
                return ""
            time.sleep(min(.012, remaining))
        char = self.module.getwch()
        if char in ("\0", "\xe0"):
            return {"K": "left", "M": "right", "H": "up", "P": "down",
                    "G": "home", "O": "end", "S": "delete"}.get(self.module.getwch(), "")
        if "\ud800" <= char <= "\udbff":
            char = (char + self.module.getwch()).encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")
        return char


class PosixKeys:
    def __init__(self, fd):
        self.fd = fd
        self.decoder = codecs.getincrementaldecoder(sys.stdin.encoding or "utf-8")(errors="replace")
        self.sequence = ""

    def read(self, timeout):
        import select

        if not select.select([self.fd], [], [], timeout)[0]:
            return ""
        raw = os.read(self.fd, 1)
        if not raw:
            raise EOFError
        char = self.decoder.decode(raw)
        if not char:
            return ""
        if self.sequence or char == "\x1b":
            self.sequence += char
            if self.sequence in ("\x1b", ESC, "\x1bO"):
                return ""
            if len(self.sequence) < 20 and (char.isdecimal() or char in ";?"):
                return ""
            seq, self.sequence = self.sequence, ""
            return {"[D": "left", "[C": "right", "[A": "up", "[B": "down",
                    "[H": "home", "[F": "end", "OH": "home", "OF": "end",
                    "[1~": "home", "[4~": "end", "[3~": "delete"}.get(seq[1:], "")
        return char


@contextmanager
def keyboard():
    if os.name == "nt":
        import msvcrt
        yield WindowsKeys(msvcrt)
    else:
        import termios
        import tty
        fd = sys.stdin.fileno()
        original = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd, termios.TCSANOW)
            yield PosixKeys(fd)
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, original)


class Editor:
    def __init__(self, history):
        self.text = self.draft = ""
        self.pos = 0
        self.history = history
        self.current = len(history)

    def push(self, key):
        if not key:
            return
        if key in ("\r", "\n"):
            return self.text.strip()
        if key in ("\x04", "\x1a") and not self.text:
            raise EOFError
        if key == "\x03":
            raise KeyboardInterrupt
        if key in ("up", "down"):
            if self.current == len(self.history):
                self.draft = self.text
            self.current = max(0, min(len(self.history), self.current + (-1 if key == "up" else 1)))
            self.text = self.draft if self.current == len(self.history) else self.history[self.current]
            self.pos = len(self.text)
        elif key in ("left", "\x02"):
            self.pos = max(0, self.pos-1)
        elif key in ("right", "\x06"):
            self.pos = min(len(self.text), self.pos+1)
        elif key in ("home", "\x01"):
            self.pos = 0
        elif key in ("end", "\x05"):
            self.pos = len(self.text)
        elif key in ("delete", "\x04"):
            self.text = self.text[:self.pos] + self.text[self.pos+1:]
        elif key in ("\x7f", "\x08", "\x15", "\x17"):
            if self.pos:
                begin = self.pos - 1
                if key == "\x15":
                    begin = 0
                elif key == "\x17":
                    begin = self.text[:self.pos].rstrip().rfind(" ") + 1
                self.text = self.text[:begin] + self.text[self.pos:]
                self.pos = begin
        elif key == "\x0b":
            self.text = self.text[:self.pos]
        elif len(key) == 1 and key.isprintable() and len(self.text) < 512:
            self.text = self.text[:self.pos] + key + self.text[self.pos:]
            self.pos += 1

    def visible(self, room):
        left = self.text[max(0, self.pos-room):self.pos]
        while left and display_width(left) > room:
            left = left[1:]
        right = fit_text_width(self.text[self.pos:], room - display_width(left))
        return left + right, display_width(right)


class Screen:
    """Relative cursor motion avoids claiming a shell scroll region or alternate screen."""
    def __init__(self, mode):
        self.mode = mode
        self.previous = []
        self.max_rows = 0
        self.last_size = None
        self.cache = {}
        self.movie = None
        self.started = 0.0

    def picture(self, clip, now, width, rows, light=None):
        if clip is not self.movie:
            self.movie, self.started = clip, now
            self.cache.clear()
        if not clip or not rows:
            return [], .25
        index, delay = clip.at(now-self.started)
        if len(clip.frames) == 1:
            delay = .5
        key = (width, rows, index, light.second if light else None)
        if key not in self.cache:
            if len(self.cache) >= 30:
                self.cache.clear()
            self.cache[key] = raster(clip, index, width, rows, self.mode, light)
        return self.cache[key], delay

    def draw(self, lines, prompt, editor, size):
        width, height = size
        if size != self.last_size:
            self.previous = []
            self.last_size = size
        output = []
        limit = min(len(lines), max(0, height-1))
        if self.max_rows < limit:
            output.append("\n" * (limit-self.max_rows))
            self.max_rows = limit
            self.previous = []
        owned = min(self.max_rows, max(0, height-1))
        lines = [""] * (owned-limit) + lines[:limit]
        for i, line in enumerate(lines):
            if i < len(self.previous) and self.previous[i] == line:
                continue
            distance = owned-i
            output.append(f"\r{ESC}{distance}A{ESC}2K{line}\r{ESC}{distance}B")
        self.previous = lines
        prefix = fit_text_width(prompt, max(0, width-3))
        text, rewind = editor.visible(max(0, width-display_width(prefix)-2))
        # Windows consoles can report a legacy code page while getwch
        # delivers Unicode. Preserve the command even when display is lossy.
        codec = sys.stdout.encoding or "utf-8"
        visible = text.encode(codec, "replace").decode(codec, "replace")
        output.append("\r" + ESC + "2K" + prefix + visible)
        if rewind:
            output.append(f"{ESC}{rewind}D")
        sys.stdout.write("".join(output))
        sys.stdout.flush()


def live_input(view, theme, mode, rows, *, history=(), cwd=None, timeout=None, preview=False,
               preview_clock=None):
    """view() returns a short immutable view of game data. It must not issue requests."""
    if mode == "off":
        name, facts, _, label = view()
        print(*[safe(line) for line in (*facts, label)], sep="\n")
        return input(safe(name) + "> ").strip()
    editor, screen = Editor(history), Screen(mode)
    start = time.monotonic()
    until = start + timeout if timeout is not None else None
    try:
        with keyboard() as keys:
            while True:
                now = time.monotonic()
                if until is not None and now >= until:
                    return ""
                size = shutil.get_terminal_size((80, 24))
                width, height = max(1, size.columns-1), size.lines
                name, facts, clip, label = view()
                max_lines = max(0, height-1)
                lines = [theme.paint(fit_text_width(safe(line), width), mode) for line in facts[:max_lines]]
                space = max_lines - len(lines)
                row_count = min(rows, max(0, space-(rows > 1)), 24)
                light = None
                if clip and clip.lighting:
                    second = preview_clock(now-start) if preview_clock else berlin_seconds()
                    light = light_at(second)
                    label = light.label + (" · " + label if label else "")
                picture, delay = screen.picture(clip, now, min(width, 120), row_count, light)
                if len(picture) == 1:
                    room = width-display_width(picture[0])-1
                    if room > 2:
                        picture = [picture[0]+" "+fit_text_width(safe(label), room)]
                lines.extend(picture)
                if len(lines) < max_lines and len(picture) != 1:
                    lines.append(theme.paint(fit_text_width(safe(label), width), mode))
                prompt = "" if name is None else theme.prompt(name, cwd, size.columns, mode)
                screen.draw(lines, prompt, editor, size)
                wait = min(.25, max(.005, delay))
                if until is not None:
                    wait = min(wait, max(0, until-time.monotonic()))
                key = keys.read(wait)
                value = editor.push(key)
                if value is not None or (preview and key in ("q", "Q")):
                    return value or ""
    finally:
        print(("\033[0m" if mode not in ("ascii", "off") else "") + "\r", flush=True)
