"""Berlin civil time and live terminal lighting, independent of the host time zone."""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from importlib.resources import files
from io import BytesIO
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ZONE = "Europe/Berlin"


@lru_cache(maxsize=1)
def berlin_zone():
    try:
        return ZoneInfo(ZONE)
    except ZoneInfoNotFoundError:
        # Windows and minimal systems may have no IANA database.
        data = files("shellrpg_client").joinpath("Berlin.tzif").read_bytes()
        return ZoneInfo.from_file(BytesIO(data), key=ZONE)


def berlin_seconds(instant=None):
    if instant is not None and instant.utcoffset() is None:
        raise ValueError("An aware timestamp is required")
    zone = berlin_zone()
    now = datetime.now(zone) if instant is None else instant.astimezone(zone)
    return 3600 * now.hour + 60 * now.minute + now.second


def parse_time(value):
    h, sep, m = value.partition(":")
    if (not sep or len(h) != 2 or len(m) != 2 or not (h+m).isascii()
            or not (h+m).isdecimal() or int(h) > 23 or int(m) > 59):
        raise ValueError("HH:MM")
    return int(h) * 3600 + int(m) * 60


# Hour, name, zenith, horizon, foreground multiplier, light colour, star intensity.
KEYS = (
    (0, "Mitternacht", (4, 7, 23), (25, 36, 67), (.22, .26, .46), (152, 179, 212), .74),
    (6, "Morgengrauen", (46, 61, 110), (247, 158, 118), (.65, .56, .64), (255, 193, 128), .18),
    (9, "Morgen", (81, 170, 239), (204, 239, 251), (1.04, 1.07, 1.05), (255, 242, 188), 0),
    (12, "Mittag", (48, 155, 243), (221, 248, 255), (1.39, 1.32, 1.16), (255, 255, 245), 0),
    (15, "Nachmittag", (69, 132, 206), (255, 183, 96), (1.31, 1.09, .83), (255, 240, 158), 0),
    (18, "Früher Abend", (57, 48, 108), (239, 85, 49), (.96, .55, .50), (255, 136, 56), .07),
    (21, "Abend", (19, 40, 100), (93, 127, 180), (.47, .62, .99), (216, 242, 255), .91),
)
DAY = 86400


def preview_second(progress):
    """Pause briefly on every keyframe, including the return to midnight."""
    elapsed = max(0., min(1., progress)) * (24+len(KEYS)+1)
    for i, key in enumerate(KEYS):
        start = key[0]
        end = KEYS[i+1][0] if i+1 < len(KEYS) else 24
        if elapsed < end+i+1:
            return round(max(start, elapsed-i-1)*3600) % DAY
    return 0


def mix(a, b, t):
    return tuple(round(x+(y-x)*t) for x, y in zip(a, b))


@dataclass(frozen=True)
class Light:
    second: int
    phase: str
    sky: tuple
    horizon: tuple
    gain: tuple
    source: tuple
    stars: float
    x: float
    y: float
    sun: bool
    strength: float

    @property
    def label(self):
        return f"Berlin {self.second//3600:02}:{self.second//60%60:02} · {self.phase}"


@lru_cache(maxsize=4)
def light_at(second):
    second %= DAY
    hour = second / 3600
    i = next(i for i in reversed(range(len(KEYS))) if KEYS[i][0] <= hour)
    a, b = KEYS[i], KEYS[(i+1) % len(KEYS)]
    t = (hour-a[0]) / ((b[0] or 24)-a[0])
    t = t*t*(3-2*t)
    gain = tuple(x+(y-x)*t for x, y in zip(a[4], b[4]))
    phase = a[1] if i or hour < 1 else "Nacht"
    sun = 5.5 <= hour < 18.75
    if sun:
        arc = (hour-5.5)/13.25
        height = .54 - .42*math.sin(math.pi*arc)
        strength = min(1., (hour-5.5)*1.5, (18.75-hour)*1.45)
    else:
        arc = ((hour-18.75) % 24) / 10.75
        height = .54 - .40*math.sin(math.pi*arc)
        strength = min(1., arc*8, (1-arc)*8)
    return Light(second, phase, mix(a[2], b[2], t), mix(a[3], b[3], t), gain,
                 mix(a[5], b[5], t), a[6]+(b[6]-a[6])*t,
                 .27+.48*arc, height, sun, strength)


def atlas_lighting(scene):
    tile = scene.get("tile") or {}
    if (tile.get("layer", "surface") != "surface"
            or scene.get("action") == "tavern"
            or scene.get("terrain") in {"cave", "mine", "tunnel", "cavern", "deep_forge", "bedrock"}):
        return "interior"
    return "atlas-" + str(scene.get("light", "day"))


class Painter:
    """Shade only the terminal samples. Preserve the GIF, its poses and timings."""

    def __init__(self, kind, light, width, height, frame, rgb, count):
        self.kind, self.light = kind, light
        self.width, self.height = width, height
        self.atlas = kind.startswith("atlas-")
        self.indoor = kind in {"forge", "rift", "interior"}
        # The Atlas already varies exposure. Avoid darkening night frames twice.
        exposure = {"atlas-dawn": .88, "atlas-night": .54, "atlas-dusk": .77}.get(kind, 1)
        gain = tuple(.77 + .23*g if self.indoor else g/exposure for g in light.gain)
        self.lookup = tuple(bytes(min(255, round(i*g)) for i in range(256)) for g in gain)
        self.twinkle = frame*math.tau/count
        self.exposure = exposure
        if self.atlas:
            # Distinguish the flat gradient behind open terrain from painted
            # light filtering through trees. Do not cut holes in a canopy.
            start = 3 * width * (height//5)
            scan = rgb[start:start+3*width]
            self.flat = len({scan[i:i+3] for i in range(0, len(scan), 3)}) <= 9
        self.rows = {}

    def sky(self, x, y, nx, ny):
        light = self.light
        if y not in self.rows:
            self.rows[y] = mix(light.sky, light.horizon, min(1., ny*1.94)**1.55)
        color = self.rows[y]
        # Fixed star field, with small changes in intensity and no scrolling.
        seed = (x*1973+y*9277+x*y*193) % 997
        if light.stars and seed < 32 and ny < .43:
            shimmer = .64 + .28*math.sin(self.twinkle + seed)
            color = mix(color, (224, 240, 255), light.stars*shimmer)
        dx, dy = (nx-light.x)*2, ny-light.y
        square = dx*dx + dy*dy
        if square < .32:
            # Warm halo at dusk, white glare at culmination, cool crescent at night.
            halo = (.60 + .35*max(0., light.gain[0]-1)) if light.sun else .27
            glow = halo*light.strength*math.exp(-square/(.044 if light.sun else .021))
            color = mix(color, light.source, glow)
            radius = .072 if light.sun else .057
            if square < radius**2 and (light.sun or (dx-.028)**2+(dy+.019)**2 > .051**2):
                color = mix(color, light.source, light.strength)
        return color

    def pixel(self, rgb, x, y):
        r, g, b = rgb
        light = self.light
        nx, ny = (x+.5)/self.width, (y+.5)/self.height
        red, green, blue = self.lookup
        graded = red[r], green[g], blue[b]
        if self.atlas:
            # The personal scene has a caption above and below the artwork.
            if ny < .14 or ny >= .9:
                return rgb
            ny = (ny-.14)/.55
        if not self.indoor and ny < .67:
            if not self.atlas:
                # The bundled outdoor animations use a blue sky plane.
                if b-r > 66 and g-r > 43 and b > 163:
                    return self.sky(x, y, nx, ny)
            elif self.flat and ny < .55:
                # A continuous sky, including its previously baked-in disc.
                is_disc = .74 < nx < .86 and r > 179 and g > 173 and b > 104
                if ny < .39 or is_disc or (b >= r and g > r):
                    return self.sky(x, y, nx, ny)
            elif not self.flat and ny < .58:
                # Clouds and highlights pick up the sky, dark foliage stays opaque.
                luminosity = (r+2*g+b) / (4*self.exposure)
                mask = max(0., min(1., (luminosity-77)/96))
                fade = min(1., (.58-ny)*4)
                sky = self.sky(x, y, nx, ny)
                return mix(graded, sky, mask*fade*.91)
        if self.kind == "harbor" and ny > .68 and b > 110 and g > 105:
            glint = math.exp(-((nx-light.x)*10)**2)
            ripple = .54+.39*math.sin(self.twinkle+ny*92)
            return mix(graded, light.source, .08+.84*light.strength*glint*ripple)
        if not self.atlas and r > 231 and g > 135 and b < 195:
            # Lit windows, sparks and lanterns remain luminous after dark.
            return rgb
        return graded
