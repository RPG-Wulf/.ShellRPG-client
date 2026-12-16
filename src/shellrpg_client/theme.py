"""Read the public shell-color conventions, never evaluate a prompt or fetch an IP."""
from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path

from .prompt_hud import _read_regular
from .terminal_layout import display_width, fit_text_width, strip_ansi

# Public shell-colorWulf, revision 410e774, MIT. See SHELL-COLOR-LICENSE.txt.
COLORS = json.loads(files("shellrpg_client").joinpath("colors.json").read_text(encoding="utf-8"))
STYLES = ("keep", "compact", "compactip", "arrow", "brackets", "arrowip", "bracketsip")


def safe(value, encoding=None):
    text = " ".join(strip_ansi(str(value)).split())
    text = "".join(c for c in text if c.isprintable())
    codec = encoding or getattr(sys.stdout, "encoding", None) or "utf-8"
    return text.encode(codec, "replace").decode(codec, "replace")


def _read(path):
    try:
        return _read_regular(path, 8192).decode("utf-8-sig").strip()
    except (ValueError, OSError):
        return ""


def index(value, default):
    name = str(value).strip().lower()
    if name.startswith("-"):
        return default
    name = re.sub(r"[\s_-]", "", name)
    if name.isascii() and name.isdecimal() and len(name) <= 3 and int(name) < 256:
        return int(name)
    return COLORS.get(name, default)


def _ansi16(key):
    if key < 16:
        return 30 + key % 8 + (60 if key >= 8 else 0)
    if key >= 232:
        return 30 if key < 237 else 90 if key < 244 else 37 if key < 251 else 97
    key -= 16
    rgb = (key//36, key//6 % 6, key % 6)
    high = max(rgb)
    color = sum(bit for c, bit in zip(rgb, (1, 2, 4)) if c and c*2 >= high)
    return 30 + color + (60 if high > 3 else 0)


@dataclass(frozen=True)
class Theme:
    accent: int = 85
    text: int = 250
    number: int = 15
    bold: bool = True
    style: str = "plain"
    label: str = ""
    path: str = "full"
    outside: bool = False

    def paint(self, text, mode):
        if mode == "ascii":
            return text
        chunks = re.split(r"([0-9]+|[^0-9A-Za-zÀ-ž\s]+)", text)
        rendered = []
        for part in chunks:
            if not part:
                continue
            key = self.number if part.isdecimal() else self.text if part[0].isalpha() else self.accent
            if mode == "16":
                code = str(_ansi16(key))
            else:
                code = "38;5;" + str(key)
            weight = "1" if self.bold and part.isdecimal() else "22"
            rendered.append(f"\033[{weight};{code}m{part}")
        return "".join(rendered) + "\033[0m"

    def prompt(self, name, cwd, columns, mode):
        budget = max(2, columns - max(10, columns // 3))
        name = safe(name)
        location = ""
        if cwd and self.path != "none":
            location = safe(cwd.name if self.path == "leaf" else cwd)
            if self.path in ("home", "short", "homerelative"):
                try:
                    location = safe(Path("~") / cwd.relative_to(Path.home()))
                except ValueError:
                    pass
        left, right = {"brackets": ("[", "]"), "arrow": ("<", ">"),
                       "compact": ("(", ")")}.get(self.style, ("", ""))
        prefix = (self.label + " ") if self.label else ""
        if self.style in {"keep", "plain"} and location:
            name, prefix = "", "PS "
        if self.style == "windows" and location:
            name = ""
        if self.outside and name:
            plain = f"{prefix}{left}{name}{right} {location}".strip()
        else:
            body = " ".join(x for x in (name, location) if x)
            plain = f"{prefix}{left}{body}{right}".strip()
        if display_width(plain) > budget - 2:
            plain = fit_text_width(plain, max(0, budget - 2))
        return self.paint(plain + (" " if plain.endswith(">") else "> "), mode)


def load_theme(env=None, home=None):
    env = os.environ if env is None else env
    root = Path(home or Path.home()) / ".config" / "shell-color"
    xdg = Path(env.get("XDG_CONFIG_HOME") or root.parent) / "shell-color"
    windows = Path(env.get("LOCALAPPDATA") or xdg.parent) / "shell-color"

    def saved(var, leaf):
        override = env.get(var)
        if override:
            return _read(Path(override))
        for base in dict.fromkeys((xdg, root)):
            if result := _read(base / leaf):
                return result
        return ""

    config = {}
    for folder in dict.fromkeys((windows, xdg, root)):
        try:
            obj = json.loads(_read(folder / "config.json"))
            if isinstance(obj, dict):
                config = obj
                break
        except (ValueError, RecursionError):
            pass
    ps = bool(env.get("LOCALAPPDATA")) or env.get("SHELLRPG_SHELL", "").lower() in {"pwsh", "powershell"}

    def choose(key, saved_value, ps_key, fallback):
        if env.get(key):
            return env[key]
        if ps and ps_key in config:
            return config[ps_key]
        return saved_value or config.get(ps_key) or fallback

    raw = choose("SHELL_COLOR", saved("SHELL_COLOR_THEME_FILE", "color"), "Color",
                 env.get("SHELL_COLOR_DEFAULT", "mint"))
    style = str(choose("SHELL_COLOR_PS1_STYLE", saved("SHELL_COLOR_STYLE_FILE", "ps1_style"),
                       "Style", env.get("SHELL_COLOR_DEFAULT_STYLE", "windows" if ps else "plain")))
    value = style.lower().replace("-", "")
    if value in "1234567" and len(value) == 1:
        value = STYLES[int(value)-1]
    style = value.removesuffix("ip") if value in STYLES or value == "windows" else "plain"
    label = {"short": "PS", "bracketed": "[PS]", "full": "PowerShell"}.get(
        str(config.get("Label", "Short" if ps else "")).lower(), "")
    position = env.get("SHELL_COLOR_PATH_POSITION") or saved("SHELL_COLOR_PATH_POSITION_FILE", "path_position")
    default_path = "Full" if ps or style in ("plain", "keep", "windows") else "HomeRelative"
    return Theme(index(raw, 85), index(config.get("TextColor"), 250), index(config.get("NumberColor"), 15),
                 config.get("BoldNumbers", True) is True, style, label, str(config.get("Path", default_path)).lower(),
                 position == "outside")
