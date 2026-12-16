"""Rebuild original terminal loops. Build tools only: librsvg and ImageMagick 7."""
from math import cos, sin, tau
from pathlib import Path
import random
import subprocess
import tempfile

OUT = Path(__file__).resolve().parents[1] / "src/shellrpg_client/scenes"
W, H, N = 192, 96, 24
INK = "#091329"


def scene(name, frame):
    t = frame / N
    a = tau * t
    dice = random.Random(12)
    shapes = []
    put = shapes.append

    def path(d, color=INK):
        put(f'<path fill="{color}" d="{d}"/>')

    def disc(x, y, r, color):
        put(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')

    def rect(x, y, w, h, color=INK):
        put(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')

    def pine(x, y, size, color=INK):
        rect(x-1, y-size*.5, 2, size*.5, color)
        for k in range(3):
            s = size * (.12 + k*.045)
            tip = y - size * (1-k*.22)
            path(f'M{x} {tip}l{-s} {size*.46}h{2*s}Z', color)

    def tower(x, y, color=INK):
        rect(x-5, y, 10, 70, color)
        path(f'M{x-8} {y}h16l-8 -17Z', color)
        rect(x, y-23, 1, 10, color)
        path(f'M{x} {y-23}l{9+sin(a)} {1+cos(a)}l-9 3Z', "#c14937")
        for i in (-3, 1):
            rect(x+i, y+5, 2, 4, "#ffd289")

    sky, rim, sun = {
        "valley": ("#397ac6", "#9ae4fc", "#ffe6ac"),
        "harbor": ("#397ac6", "#9ae4fc", "#ffe4a0"),
        "journey": ("#397ac6", "#9ae4fc", "#ffeba6"),
        "forge": ("#170f32", "#bc4136", "#ffc053"),
        "grove": ("#397ac6", "#9ae4fc", "#fff4a8"),
        "rift": ("#110e2a", "#783d90", "#ffe1aa"),
    }[name]
    put(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 192 96">
    <defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="{sky}"/>
    <stop offset="1" stop-color="{rim}"/></linearGradient>
    <linearGradient id="sea" x2="0" y2="1"><stop stop-color="{rim}"/><stop offset="1" stop-color="{sky}"/></linearGradient>
    <radialGradient id="glow"><stop stop-color="{sun}"/><stop offset="1" stop-color="{sun}" stop-opacity="0"/></radialGradient></defs>''')
    rect(0, 0, W, 65, "url(#sky)")
    rect(0, 65, W, 31, "url(#sea)")
    # Blue sky is a replaceable plane. The terminal draws the light source.
    if name in {"rift", "forge"}:
        for i in range(76):
            disc(dice.randrange(W), dice.randrange(40), .42+.21*cos(i+a), sun)
    for k, color in enumerate(("#7d88a4", "#465571")):
        d = "".join(f"L{x} {dice.randrange(31+k*11, 58+k*6)+max(0, 15-abs(100-x)//4)}"
                    for x in range(-10, 221, 12))
        path("M-12 65"+d+"V65Z", color)
    if name == "valley":
        # A fixed viewpoint on the edge of a meadow. Only wind, sparks
        # and a few wisps over the tree line move in the foreground.
        path("M0 49Q41 44 74 61Q91 67 122 58T192 46V81H0Z", "#344965")
        for i in range(55):
            x = i * 4
            pine(x, 68, 3+abs(x-98)*.13+dice.randrange(9), "#283f52")
        for i in range(3):
            x = 81 + i*29 + 3*sin(a+i)
            put(f'<ellipse cx="{x}" cy="{56+i*3}" rx="{20+i*4}" ry="1.2" fill="#d7ddcb" opacity=".3"/>')
        rect(0, 61, W, 35, "#718852")
        path("M0 60H55L71 67H0ZM192 55L123 68H192Z", "#344f44")
        # A pale trail curls between the two low ridges.
        path("M105 61Q79 63 107 67Q155 75 108 81Q88 85 115 96H74Q63 83 105 78Q138 73 104 69Q68 63 105 61Z", "#d9b670")
        for i in range(3):
            tower(13+13*i, (41, 28, 38)[i], "#1d293f")
        path("M0 54Q40 52 88 77L54 96H0Z", "#192f37")
        path("M192 50Q155 74 123 82L140 96H192Z", "#172e39")
        for x in (2, 48, 54, 153, 162, 175, 188, 193):
            pine(x, 70, 18+dice.randrange(23)+(x-150)*.7 if x>150 else 9+dice.randrange(21))
        for i in range(155):
            x = dice.randrange(W)
            if 62 < x < 128:
                continue
            y = dice.randrange(75, 99)
            sway = 2*sin(a+.13*x+i*.2)
            path(f"M{x} {y}l{sway-1} -{dice.randrange(3,10)}L{x+1} {y}Z", "#0c212a")
            if i % 4 == 0:
                disc(x+sway, y-6, 1, "#d3944a")
        for i in range(46):
            x = dice.randrange(W)+2*sin(a+i)
            y = dice.randrange(40, 90)+1.4*cos(a+i*3)
            disc(x, y, .65+.53*sin(a+i), "#ffe199")
    elif name == "harbor":
        for i in range(3):
            tower(i*14+7, (29, 42, 37)[i])
        path("M0 54L41 49L61 65H0Z")
        rect(0, 65, W, 31, "#44779b")
        path("M192 43L167 56L151 65H192Z")
        for i in range(5):
            pine(169+i*6, 61, 14+dice.randrange(15))
        for i in range(99):
            x, y = dice.randrange(W), dice.randrange(67, 96)
            dx = x+1.5*sin(i+a)
            rect(dx, y, dice.randrange(3, 15), 1 if y < 80 else 2,
                 "#98c9d3" if i % 3 else "#303459")
        path("M0 75L30 85L38 96H0ZM192 77L162 89L156 96H192Z")
    elif name in ("journey", "grove"):
        rect(0, 64, W, 32)
        if name == "journey":
            tower(165, 34, "#1c2943")
        for i in range(32):
            x = i*7-7
            if name == "journey" and 92 < x < 175:
                continue
            pine(x, 68, 18+dice.randrange(22), "#12243a")
        for x in (4, 17, 26, 176, 190):
            pine(x, 82, 48+dice.randrange(52))
        path("M110 64 Q50 69 84 80 L127 96H57Q21 69 110 64", "#47616a")
        for i in range(34):
            x, y = dice.randrange(W), dice.randrange(23, 91)
            x += 7*sin(a+i)
            y += 6*cos(a+i)
            disc(x, y, .9+.5*cos(a+i), sun)
        if name == "journey":
            # A planted foot travels backwards during stance, then lifts to swing forward.
            put(f'<g transform="translate({224*t-16},{78-abs(2*sin(4*a))})">')
            for side in (-1, 1):
                foot = side*6*cos(4*a)
                lift = max(0, side*4*sin(4*a))
                path(f"M-2 -13L{foot-2} {-lift}h6L1 -13Z")
            path(f"M-2 -24L{-16+3*sin(a*8)} -9L-4 -11L3 -8L2 -20Z", "#bd4233")
            disc(0, -23, 4, INK)
            rect(-3, -20, 7, 11)
            rect(1, -18, 9, 2)
            rect(9, -18, 1, 7)
            disc(10, -10, 10, "url(#glow)")
            rect(8, -13, 4, 5, sun)
            put("</g>")
        else:
            for i in range(3):
                x = 95+40*cos(a+i*2)
                y = 44+17*sin(2*a+i*2)
                disc(x, y, 12, "url(#glow)")
                disc(x, y, 2.5, "#cefff5")
    elif name == "forge":
        for x in (0, 33, 149, 181):
            rect(x, 0, 11, 96)
        for x in (12, 45, 114, 160):
            rect(x, 0, 2, 16+int(x)%13)
        path("M0 0H192V10H137L128 17H56L39 10H0Z")
        rect(0, 66, 192, 30)
        disc(96, 61, 46, "url(#glow)")
        for i in range(19):
            x = 67+i*3
            top = 33+9*sin(a*3+i*2)+11*cos(i)
            path(f"M{x-5} 65L{x+4*sin(i+a*2)} {top}L{x+6} 65Z", "#ff702b")
            path(f"M{x-4} 65L{x} {(top+66)*.5}L{x+4} 65Z", "#ffe594")
        for i in range(47):
            phase = (dice.random()+t*2)%1
            disc(dice.randrange(71, 122)+phase*11*sin(i), 62-55*phase, 1.5-phase, sun)
        path("M46 59H146L128 71H110L119 86H67L76 71H60Z")
        rect(44, 58, 104, 3, "#fcb65a")
        for i in range(9):
            rect(61+i*8, 88, 5, 1+sin(a*3+i), "#ed7148")
    else:
        rect(0, 65, 192, 31, INK)
        disc(96, 46, 61+6*cos(a), "url(#glow)")
        for i in range(5):
            put(f'<ellipse cx="96" cy="72" rx="{26+i*7+3*sin(a+i)}" ry="{5+i*3}" stroke="#cda5d9" stroke-width=".8" fill="none"/>')
        for side in (-1, 1):
            for i in range(4):
                x = 96+side*(54+10*i)
                y = 52-i*11+dice.randrange(10)
                path(f"M{x} {y}l4 -6l6 9v49h-13Z")
        put(f'<g transform="translate(96 {40+6*sin(a)})">')
        points = [(24*cos(a+i*tau/4), 9*sin(a+i*tau/4)) for i in range(4)]
        for i, (x, y) in enumerate(points):
            u, v = points[(i+1)%4]
            if (y+v) >= 0:
                path(f"M{x} {y-16}L{u} {v-16}v31L{x} {y+15}Z", "#130e21" if x < u else "#060a15")
        path("M"+"L".join(f"{x} {y-16}" for x, y in points)+"Z", "#48395c")
        put("</g>")
        for i in range(16):
            disc(96+40*cos(a+i), 46+26*sin(2*a+i), 1, sun)
    put("</svg>")
    return "".join(shapes).encode()


def main():
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        for name in ("valley", "harbor", "journey", "grove", "forge", "rift"):
            for i in range(N):
                subprocess.run(["rsvg-convert", "-o", f"{temp}/{i:02}.png"],
                               input=scene(name, i), check=True)
            subprocess.run(["magick", "-delay", "12", "-loop", "0", *sorted(Path(temp).glob("*.png")),
                            "-colors", "96", "-layers", "Optimize", OUT / (name + ".gif")], check=True)


if __name__ == "__main__":
    main()
