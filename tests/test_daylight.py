"""The renderer follows Berlin civil time without modifying the gameplay clock."""
from datetime import datetime, timezone
from dataclasses import replace
from zoneinfo import ZoneInfoNotFoundError

import pytest

from shellrpg_client import app, console, daylight as sky, gif, playback


@pytest.mark.parametrize("fallback", [False, True])
def test_zone_and_clock_change(monkeypatch, fallback):
    sky.berlin_zone.cache_clear()
    if fallback:
        class MissingDatabase:
            from_file = staticmethod(sky.ZoneInfo.from_file)

            def __init__(self, _name):
                raise ZoneInfoNotFoundError()

        monkeypatch.setattr(sky, "ZoneInfo", MissingDatabase)
    try:
        assert sky.berlin_zone().key == "Europe/Berlin"
        for utc, local in [
            ("2026-01-03T23:00", "00:00"), ("2026-07-07T04:00", "06:00"),
            ("2026-03-29T00:59", "01:59"), ("2026-03-29T01:00", "03:00"),
            ("2026-10-25T00:59", "02:59"), ("2026-10-25T01:00", "02:00"),
        ]:
            instant = datetime.fromisoformat(utc).replace(tzinfo=timezone.utc)
            assert sky.berlin_seconds(instant) == sky.parse_time(local)
        with pytest.raises(ValueError):
            sky.berlin_seconds(datetime(2026, 1, 1))
    finally:
        sky.berlin_zone.cache_clear()


def test_keyframes_and_midnight_are_continuous():
    moments = [sky.light_at(h*3600) for h in (0, 6, 9, 12, 15, 18, 21, 24)]
    assert [light.phase for light in moments] == [
        "Mitternacht", "Morgengrauen", "Morgen", "Mittag",
        "Nachmittag", "Früher Abend", "Abend", "Mitternacht",
    ]
    night, dawn, morning, noon, afternoon, dusk, evening, midnight = moments
    assert night == midnight
    assert sky.light_at(86399).sky == night.sky
    assert sky.light_at(86399).x == pytest.approx(night.x, abs=.0001)
    assert sum(night.gain) < sum(dawn.gain) < sum(morning.gain) < sum(noon.gain)
    assert sum(night.sky) < sum(evening.sky) < sum(morning.sky)
    assert morning.sky[2] > morning.sky[1] > morning.sky[0]
    assert afternoon.horizon[0] > afternoon.horizon[2] and afternoon.sun
    assert dusk.horizon[0] > 2*dusk.horizon[1]
    assert dawn.y > morning.y > noon.y < afternoon.y < dusk.y
    assert not evening.sun and evening.stars > .5 and night.stars
    for hour, *_ in sky.KEYS:
        t = 3600*hour
        assert sky.light_at(t-1).horizon == sky.light_at(t).horizon


@pytest.mark.parametrize("mode", ["rgb", "256", "16", "ascii"])
def test_real_pixels_not_just_labels_and_cached_frame_changes(mode):
    strip = console.Screen(mode)
    clip = gif.bundled()
    assert clip.lighting == "valley"
    frames = [tuple(strip.picture(clip, 4., 86, 18, sky.light_at(h*3600))[0])
              for h in (0, 6, 9, 12, 15, 18, 21, 24)]
    assert len(set(frames)) == 7
    assert frames[0] == frames[-1]
    assert strip.started == 4.
    for hour in (0, 12, 21):
        for name in ("valley", "harbor"):
            m = gif.bundled(name)
            lines = {gif.raster(m, i, 80, 1, mode, sky.light_at(hour*3600))[0] for i in range(24)}
            assert len(lines) > 4


def test_location_and_indoor_scenes():
    assert playback.scene_key({}) == "valley"
    assert playback.scene_key({"media_terminal_file": "hafen.gif"}) == "harbor"
    assert playback.scene_key({"activity_type": "gather"}) == "grove"
    assert sky.atlas_lighting({"tile": {"layer": "underground"}}) == "interior"
    assert sky.atlas_lighting({"action": "tavern"}) == "interior"
    assert sky.atlas_lighting({"terrain": "mine"}) == "interior"
    assert sky.atlas_lighting({"terrain": "grassland", "light": "dawn"}) == "atlas-dawn"
    m = gif.bundled()
    night = sky.light_at(0)
    noon = sky.light_at(43200)
    original = replace(m, lighting="")
    assert gif.raster(original, 1, 60, 16, "rgb", night) == gif.raster(original, 1, 60, 16, "rgb", noon)
    inside = sky.Painter("interior", noon, m.width, m.height, 0, m.frames[0].rgb, 24)
    assert inside.pixel((52, 130, 212), 10, 12) == inside.pixel((52, 130, 212), 95, 12)
    outdoor = replace(m, lighting="atlas-day")
    dark = gif.raster(outdoor, 1, 80, 16, "rgb", night)
    bright = gif.raster(outdoor, 1, 80, 16, "rgb", noon)
    assert dark[0] == bright[0] and dark[-1] == bright[-1] and dark != bright


def test_preview_stops_on_requested_hours_and_returns_to_midnight():
    samples = [sky.preview_second(i/330) for i in range(331)]
    assert samples[0] == samples[-1] == 0
    for hour, *_ in sky.KEYS:
        assert samples.count(hour*3600) >= 9
    assert max(samples) > 23*3600


@pytest.mark.parametrize("bad", ["24:00", "2:03", "00:60", "23-47", "abc", "-1:40"])
def test_preview_time_validation(bad):
    with pytest.raises(ValueError):
        sky.parse_time(bad)


def test_preview_time_never_overrides_game_clock(capsys):
    assert app.main(["--gif-test", "--zeit", "00:00", "--gif-mode", "off"]) == 0
    output = capsys.readouterr().out
    assert "Berlin 00:00 · Mitternacht" in output
    assert max(map(len, output.splitlines()[:2])) < 80
    for options in (["spielen", "--zeit", "12:00"], ["--tageslauf"], ["--gif-test", "file.gif", "--tageslauf"]):
        with pytest.raises(SystemExit) as exc:
            app.main(options)
        assert exc.value.code == 2
