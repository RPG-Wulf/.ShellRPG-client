"""Small bounded GIF87a/89a player. No shell, external viewer or binary wheel required."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache
from importlib.resources import files
from io import BytesIO
from pathlib import Path
from struct import unpack

from .daylight import Painter

BUILTINS = ("valley", "harbor", "journey", "grove", "forge", "rift")
MAX_FILE = 4 * 1024 * 1024
MAX_CANVAS = 2_097_152
MAX_WORK = 32_000_000
MAX_FRAMES = 180
DARK = b"\x0a\x0e\x16"


@dataclass(frozen=True)
class Frame:
    rgb: bytes
    delay: float


@dataclass(frozen=True)
class Movie:
    original: tuple[int, int]
    width: int
    height: int
    frames: tuple[Frame, ...]
    lighting: str = ""  # Raw user GIFs retain their original colours.

    @property
    def duration(self):
        return sum(f.delay for f in self.frames)

    def at(self, elapsed):
        """Use the GIF clock even if a slow terminal skips a redraw."""
        within = elapsed % self.duration
        for index, frame in enumerate(self.frames):
            if within < frame.delay:
                return index, frame.delay - within
            within -= frame.delay
        return 0, self.frames[0].delay


def _lzw(data: bytes, size: int, length: int) -> bytes:
    if not 2 <= size <= 8:
        raise ValueError("GIF code size")
    clear = 1 << size
    end = clear + 1
    table = [bytes([i]) for i in range(clear)] + [b"", b""]
    width = size + 1
    previous = b""
    result = bytearray()
    bits = buffer = 0
    source = iter(data)
    while True:
        while bits < width:
            byte = next(source, None)
            if byte is None:
                raise ValueError("GIF missing end code")
            buffer |= byte << bits
            bits += 8
        code = buffer & ((1 << width) - 1)
        bits -= width
        buffer >>= width
        if code == clear:
            del table[end + 1:]
            width = size + 1
            previous = b""
            continue
        if code == end:
            if len(result) != length:
                raise ValueError("GIF incomplete frame")
            return bytes(result)
        if code < len(table):
            entry = table[code]
        elif code == len(table) and previous:
            entry = previous + previous[:1]
        else:
            raise ValueError("GIF invalid code")
        if len(result) + len(entry) > length:
            raise ValueError("GIF frame overflow")
        result.extend(entry)
        if previous and len(table) < 4096:
            table.append(previous + entry[:1])
            if len(table) == 1 << width and width < 12:
                width += 1
        previous = entry


def _samples(size, target):
    return [(2 * n + 1) * size // (2 * target) for n in range(target)]


def decode(data: bytes) -> Movie:
    if len(data) > MAX_FILE or data[:6] not in (b"GIF87a", b"GIF89a"):
        raise ValueError("Invalid GIF or file too large")
    stream = BytesIO(data[6:])

    def take(length):
        value = stream.read(length)
        if len(value) != length:
            raise ValueError("Truncated GIF")
        return value

    def blocks():
        chunks = bytearray()
        while size := take(1)[0]:
            chunks.extend(take(size))
        return bytes(chunks)

    def palette(flags):
        return take(3 * (2 << (flags & 7))) if flags & 128 else b""

    w, h, flags, bg, _ = unpack("<HHBBB", take(7))
    if not w or not h or w * h > MAX_CANVAS or max(w, h) > 4096:
        raise ValueError("GIF canvas size")
    global_table = palette(flags)
    background = global_table[bg*3:bg*3+3] or DARK
    # Compose at preview resolution. Disposal, offsets and interlace are still
    # resolved in source coordinates, without retaining full-size RGB frames.
    scale = min(1, 200/w, 120/h)
    width, height = max(1, round(w * scale)), max(1, round(h * scale))
    xs, ys = _samples(w, width), _samples(h, height)
    frames = []
    canvas = bytearray(background * (width * height))
    transparent, disposal, delay = None, 0, 0
    while True:
        marker = take(1)
        if marker == b";":
            break
        if marker == b"!":
            label = take(1)
            content = blocks()
            if label == b"\xf9":
                if len(content) != 4:
                    raise ValueError("GIF control block")
                control, delay, index = unpack("<BHB", content)
                disposal = (control >> 2) & 7
                transparent = index if control & 1 else None
            continue
        if marker != b",":
            raise ValueError("GIF block")
        left, top, fw, fh, info = unpack("<HHHHB", take(9))
        if not fw or not fh or left + fw > w or top + fh > h:
            raise ValueError("GIF frame bounds")
        if len(frames) >= MAX_FRAMES or (len(frames) + 1) * w * h > MAX_WORK:
            raise ValueError("GIF animation too large")
        colors = palette(info) or global_table
        if not colors:
            raise ValueError("GIF palette")
        size = take(1)[0]
        pixels = _lzw(blocks(), size, fw * fh)
        if len(colors) < 768 and max(pixels) >= len(colors) // 3:
            raise ValueError("GIF palette index")
        rows = list(range(fh))
        if info & 64:
            order = rows[::8] + rows[4::8] + rows[2::4] + rows[1::2]
            for i, row in enumerate(order):
                rows[row] = i
        clear = DARK if transparent is not None else background
        if not frames and transparent is not None:
            canvas[:] = clear * (width * height)
        previous = canvas.copy() if disposal == 3 else None
        columns = [(3 * x, sx - left) for x, sx in enumerate(xs) if left <= sx < left+fw]
        spans = []
        for y, sy in enumerate(ys):
            if not columns or not top <= sy < top+fh:
                continue
            row = rows[sy - top] * fw
            offset = 3 * y * width
            spans.append(offset + columns[0][0])
            for dx, sx in columns:
                index = pixels[row + sx]
                if index != transparent:
                    color = index * 3
                    canvas[offset+dx:offset+dx+3] = colors[color:color+3]
        frames.append(Frame(bytes(canvas), max(.04, delay / 100) if delay else .1))
        if disposal == 2:
            for start in spans:
                canvas[start:start+3*len(columns)] = clear * len(columns)
        elif previous is not None:
            canvas = previous
        transparent, disposal, delay = None, 0, 0
    if not frames:
        raise ValueError("Empty GIF")
    return Movie((w, h), width, height, tuple(frames))


def local_movie(path: Path) -> Movie:
    """Only explicit user paths reach the filesystem. Servers supply no paths."""
    if not path.is_file():
        raise ValueError("Keine reguläre GIF-Datei")
    with path.open("rb") as stream:
        return decode(stream.read(MAX_FILE + 1))


@lru_cache(maxsize=len(BUILTINS))
def bundled(name="valley"):
    if name not in BUILTINS:
        raise ValueError("Unknown scene")
    data = files("shellrpg_client").joinpath("scenes", name + ".gif").read_bytes()
    return replace(decode(data), lighting=name)


@lru_cache(maxsize=4096)
def _ink(rgb, mode, back=False):
    r, g, b = rgb
    prefix = 48 if back else 38
    if mode == "rgb":
        return f"{prefix};2;{r};{g};{b}"
    if mode == "256":
        def level(c):
            return 0 if c < 48 else 1 if c < 115 else min(5, (c - 35) // 40)
        color = 16 + 36*level(r) + 6*level(g) + level(b)
        if max(rgb) - min(rgb) < 15:
            color = 232 + min(23, round(sum(rgb) / 30))
        return f"{prefix};5;{color}"
    peak = max(rgb)
    index = sum(weight for weight, c in zip((1, 2, 4), rgb) if c > max(45, peak * .6))
    return str((40 if back else 30) + (60 if peak >= 170 else 0) + index)


def raster(movie, index, columns, rows, mode, light=None):
    """Fit the picture to a cell aspect ratio of 1:2. Leave the last column free."""
    rgb = movie.frames[index].rgb
    factor = 1 if mode == "ascii" else 2
    aspect = movie.original[0] / movie.original[1]
    height = max(1, min(rows, round(columns / (2 * aspect))))
    width = min(columns, max(1, round(height * 2 * aspect)))
    if height == 1:
        width = min(40, columns)
    xs = _samples(movie.width, width)
    ys = _samples(movie.height, height * factor)
    if height == 1 and movie.lighting in {"harbor", "valley"}:
        # A single centre scan line misses both meadow grass and wave motion.
        foreground = max(0, movie.height*5//6 - 1)
        ys = [foreground] if factor == 1 else [movie.height//4, foreground]
    painter = (Painter(movie.lighting, light, movie.width, movie.height, index, rgb, len(movie.frames))
               if movie.lighting and light is not None else None)

    def sample(x, y):
        off = 3 * (y * movie.width + x)
        color = rgb[off:off+3]
        return painter.pixel(color, x, y) if painter else color

    lines = []
    shades = " .:;=+*#%@"
    for y in range(height):
        pieces = []
        previous = None
        for x in xs:
            upper = sample(x, ys[factor*y])
            if mode == "ascii":
                r, g, b = upper
                value = (54*r + 183*g + 19*b) / 65280
                pieces.append(shades[round(math.sqrt(value) * (len(shades)-1))])
                continue
            lower = sample(x, ys[factor*y+1])
            pair = _ink(upper, mode), _ink(lower, mode, True)
            if pair != previous:
                pieces.append("\x1b[" + ";".join(pair) + "m")
                previous = pair
            pieces.append("▀")
        if mode != "ascii":
            pieces.append("\x1b[0m")
        lines.append("".join(pieces))
    return lines
