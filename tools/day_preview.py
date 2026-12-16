"""Capture the RGB terminal renderer for the README. Requires ImageMagick 7."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))

from shellrpg_client.daylight import light_at, preview_second
from shellrpg_client.gif import bundled, raster


def terminal_pixels(lines):
    # Each foreground/background pair represents two vertical pixels.
    runs = re.compile(r"\x1b\[38;2;(\d+);(\d+);(\d+);48;2;(\d+);(\d+);(\d+)m(▀+)")
    data = bytearray()
    for line in lines:
        top, bottom = bytearray(), bytearray()
        for r, g, b, u, v, w, cells in runs.findall(line):
            top.extend(bytes(map(int, (r, g, b))) * len(cells))
            bottom.extend(bytes(map(int, (u, v, w))) * len(cells))
        if len(top) != 96*3:
            raise ValueError("RGB row width changed")
        data.extend(top)
        data.extend(bottom)
    return b"P6\n96 48\n255\n" + data


def main():
    movie = bundled()
    with tempfile.TemporaryDirectory() as work:
        for i in range(160):
            light = light_at(preview_second(i/160))
            index, _ = movie.at(i*.15)
            raw = terminal_pixels(raster(movie, index, 96, 24, "rgb", light))
            subprocess.run(["magick", "ppm:-", "-scale", "400%", "-gravity", "north",
                            "-background", "#0c1120", "-extent", "384x226", "-gravity", "south",
                            "-font", "Liberation-Sans", "-pointsize", "16", "-fill", "#f7e3b2",
                            "-annotate", "+0+8", light.label, f"{work}/{i:03}.png"],
                           input=raw, check=True)
        subprocess.run(["magick", "-delay", "15", "-loop", "0", *sorted(Path(work).glob("*.png")),
                        "-colors", "112", "-layers", "Optimize", ROOT/"docs"/"berlin.gif"], check=True)


if __name__ == "__main__":
    main()
