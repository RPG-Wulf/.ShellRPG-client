"""Build a reproducible zip application with only Python standard library tools."""
from pathlib import Path
import zipfile

repo = Path(__file__).resolve().parents[1]
src = repo/"src"/"shellrpg_client"
out = repo/"dist"/"shellrpg-client.pyz"
out.parent.mkdir(exist_ok=True)
payload = {"__main__.py": b"from shellrpg_client.app import main\nraise SystemExit(main())\n"}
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
with out.open("wb") as stream:
    stream.write(b"#!/usr/bin/env python3\n")
    with zipfile.ZipFile(stream, "w") as archive:
        for name, body in sorted(payload.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, body)
out.chmod(0o755)
print(out)
