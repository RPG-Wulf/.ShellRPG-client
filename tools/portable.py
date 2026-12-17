"""Build a reproducible zip application with only Python standard library tools."""
from pathlib import Path
import zipfile

repo = Path(__file__).resolve().parents[1]
src = repo/"src"/"shellrpg_client"
version = (repo/"VERSION").read_text(encoding="ascii").strip().removeprefix("v")
out = repo/"dist"
out.mkdir(exist_ok=True)
payload = {}
for pattern in ("**/*.py", "scenes/*.gif", "Berlin.tzif", "colors.json", "SHELL-COLOR-LICENSE.txt"):
    for path in sorted(src.glob(pattern)):
        if path.is_symlink():
            raise ValueError(path.name)
        data = path.read_bytes()
        if path.suffix not in {".gif", ".tzif"}:
            data = data.replace(b"\r\n", b"\n")
        payload[path.relative_to(src.parent).as_posix()] = data
if sum(name.endswith(".gif") for name in payload) != 6 or "shellrpg_client/Berlin.tzif" not in payload:
    raise ValueError("Missing scenes or Berlin time zone")
# The two Atlas apps have fixed entrypoints, independent of the filename.
# Leave Classic's local command interpreter out of both standalone builds.
atlas_files = {"__init__.py", "atlas.py", "console.py", "daylight.py", "editions.py", "gif.py",
               "native_session.py", "playback.py", "prompt_hud.py", "terminal_layout.py", "theme.py", "version.py"}
for edition in ("client", "pangae", "native"):
    classic = edition == "client"
    entry = "app import main" if classic else f"editions import {edition} as main"
    archive_name = "shellrpg-client.pyz" if classic else f"shellrpg-{edition}-{version}.pyz"
    target = out/archive_name
    payload["__main__.py"] = f"from shellrpg_client.{entry}\nraise SystemExit(main())\n".encode()
    with target.open("wb") as stream:
        stream.write(b"#!/usr/bin/env python3\n")
        with zipfile.ZipFile(stream, "w") as archive:
            for name, body in sorted(payload.items()):
                if not classic and name.endswith(".py") and name != "__main__.py" and name.split("/", 1)[1] not in atlas_files:
                    continue
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, body)
    target.chmod(0o755)
    print(target)
