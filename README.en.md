<!-- ShellRPG Comment Banner | Revisionsänderung: Start-/Windows-/Timezone-Fix -->
[Deutsch](README.md) | English

🏛️☠️🌿                                                                 🌿☠️🏛️
╔══════════════════════════════════════════════════════════════════════════════╗
║  _/\______________________________________________________________/\\_     ║
║  \_/\\                                                            /\_/     ║
║  /_/\\   U N R O L L E D   S C R O L L                            /\_\     ║
║  \_\/____________________________________________________________\/_/     ║
╚══════════════════════════════════════════════════════════════════════════════╝
# ShellRPG-client · v0.11.0

## Play at your own shell prompt or in Pangae

Create an account and character in the [Atlas](https://shellrpg.spinnenhain.org/).
Both downloads run on Linux, BSD and Windows with Python 3.11 or later. They read
Shell-Color settings and leave your profile, prompt, aliases and key bindings
alone. The same [checksums](portable/SHA256SUMS) apply on every platform.

| Client | Input | Animation |
| --- | --- | --- |
| [Native](portable/shellrpg-native-0.11.0.pyz) | One move per call at your usual prompt. | `rpg kino` shows your current scene for eight seconds. |
| [Pangae](portable/shellrpg-pangae-0.11.0.pyz) | Dedicated `Pangae` game prompt. All input stays in the game. | Continuous scene with stats and two log lines. Type `kino` to resize. |

**Portable on Linux and BSD**

```sh
python3 shellrpg-native-0.11.0.pyz login
python3 shellrpg-native-0.11.0.pyz erkunden
python3 shellrpg-native-0.11.0.pyz logout
python3 shellrpg-pangae-0.11.0.pyz
```

**Portable on Windows PowerShell**

```powershell
py -3 .\shellrpg-native-0.11.0.pyz login
py -3 .\shellrpg-native-0.11.0.pyz status
py -3 .\shellrpg-native-0.11.0.pyz logout
py -3 .\shellrpg-pangae-0.11.0.pyz
```

**After installation** use `rpg` as a shortcut for `shellrpg-native`.

```sh
rpg login
pwd
rpg erkunden
rpg kino
rpg status
rpg logout
```

Your shell handles `pwd`, `cd`, pipes and your own commands as usual. Prefix a
game action with `rpg` or `shellrpg-native`. For free text or special characters,
run `rpg input` first and type the game text on the next line. This keeps it
out of shell expansion and history. Enter credentials only at the hidden
prompts. Native shares a character and session across calls by the same OS
user. Run `rpg logout` before closing the terminal to end that session.
[Session details](docs/terminal-layout.md).

Run `shellrpg-pangae` for the separate game view. Enter `erkunden`, `hilfe` or
`ende` directly. This session stays in memory. Both clients accept
`--gif-test` to preview a scene offline and `--gif-mode off` for plain text.
The combined client also supports `shellrpg-client native` and
`shellrpg-client pangae`.

## Check both clients offline

From a source checkout, [the test tool](tools/check_terminal.py) compares both
downloads with `portable/SHA256SUMS`. It saves a synthetic session in a temporary
directory and reads it back in a second process. No game account or shell
profile changes are needed.

```sh
python3 -IB tools/check_terminal.py --shell sh --shell bash
```

```powershell
py -3 -IB .\tools\check_terminal.py
```

On Linux and BSD, repeat `--shell` for each installed shell you want to test.
The default is `sh`. In Windows PowerShell, watch both previews. Only Pangae
should display the game prompt. The tool compares console modes before and
after each run. Use `--session-only` to skip the previews.
[Coverage and limitations](docs/capability-detection.md).

## Try animated GIFs

Download [shellrpg-client.pyz](portable/shellrpg-client.pyz) and optionally its
[SHA-256 checksum](portable/SHA256SUMS). Open a terminal in the download folder.
The offline preview needs Python 3.11 or later. It runs without a server,
account, additional modules or changes to your shell profile.

**Windows PowerShell**

```powershell
py -3 .\shellrpg-client.pyz --gif-test
```

**Linux and BSD**

```sh
python3 shellrpg-client.pyz --gif-test
```

**Installed client**

```sh
shellrpg-client --gif-test
shellrpg-client --gif-test --day-cycle
shellrpg-client --gif-test forge --seconds 15
shellrpg-client play
```

- The valley preview plays for eight seconds. **Q** and **Enter** stop it early.
  Try `harbor`, `journey`, `grove`, `forge`, `rift` or the path to your own GIF.
  The preview reports the frame count and identifies still images.
- Replace `--gif-test` with `play` to connect to the [Atlas](https://shellrpg.spinnenhain.org/).
  The site selects your language. If your account has no characters, create one there and run `play` again. The terminal signs in directly at `/api/accounts/login`.
  Create an account and a character in the browser first. Both email and
  password are hidden during login. The `play` session stays in memory. Running
  without a subcommand opens Classic with server selection and local shell commands.
- Character stats, the two latest messages and an animated scene appear above
  the input line. Type `kino` to switch between the strip and a large view.
  Use `--gif-rows 1` through `--gif-rows 24` to set the initial height.
  `shellrpg exit` closes either session. Atlas also accepts `hilfe` and `ende`.
- Color depth is automatic. Try `--gif-mode ascii` or `--gif-mode off` for older
  terminals. `NO_COLOR` keeps motion in monochrome. A redirected preview only
  checks the file.
- The client reads colors and prompt styles from
  [Shell-color](https://github.com/n-e-o-w-u-l-f/shell-colorWulf/tree/410e7740806363408ebffdf36d127d22817ec4b5).
  The 267 color names are included under the [MIT license](src/shellrpg_client/SHELL-COLOR-LICENSE.txt).
  [Compatibility and tests](docs/capability-detection.md) ·
  [Keyboard and display](docs/terminal-layout.md)

## Berlin daylight

![A full day in the valley from midnight to midnight](docs/berlin.gif)

The client renders light during playback using the current time in
`Europe/Berlin`. The character’s location and activity determine the scene.
The default preview and unknown Classic locations show a valley. Light ripples
across the water at the coast. Atlas keeps your character’s own scene. No sky
is projected indoors or underground.

| Berlin time | Scene |
| --- | --- |
| 00:00 | Dark night with stars and a crescent moon |
| 06:00 | Dawn and a lighter horizon |
| 09:00 | Pale blue morning sky |
| 12:00 | Bright overhead sun |
| 15:00 | Sunshine with the first gold along the horizon |
| 18:00 | Low sun and the last reds of sunset |
| 21:00 | Bright blue night fading to darkness at midnight |

Light changes gradually. `--gif-test --day-cycle` shows a day in 24 seconds.
`--gif-test --time 06:00` fixes the lighting for the preview. Both options
apply only to the built-in previews. External GIFs keep their original colors
and the game clock stays unchanged.

## 1. Description

**Artifact role:** Public terminal client for ShellRPG with shell input, status line, event log, map view, and media fallbacks.

**Purpose:** This artifact is meant for direct interaction in Bash, Zsh, PowerShell, or compatible terminals. It sends commands to the server and renders the response in a shell-friendly interface.

**Connected artifacts:**
- `ShellRPG-server` is the authoritative data source.
- `ShellRPG-www` is the graphical sibling client for the same server state.
- `ShellRPG-wiki` explains commands, systems, and terminology for players.

**Governance:** `CLIENT-PUBLIC`

## Maintenance Note

- For relevant content, contract, feature, or editorial changes touching this
  endpoint, update `README.md`, `README.en.md`, and `VERSION` together.

## 2. Dependencies

- Python 3.11 or newer
- pip for installation from source, optional `pip install ".[interfaces]"` for network interface enumeration via psutil
- a running `ShellRPG-server` is recommended
- Truecolor/ANSI optional with simpler fallback rendering

## 3. Installation

**PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\shellrpg-client.exe --gif-test
```

**Linux / BSD**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/shellrpg-client --gif-test
```

You can also launch the client with `shellrpg-client` or `python -m shellrpg_client`.
Enter `shellrpg exit` at the game prompt or during character creation to
return to your shell. The game prompt also accepts `exit` and `quit`.
Outside the client, `shellrpg exit` returns immediately with status 0
without contacting a server. To close a running session, enter the
command in that session's own terminal window.

The dedicated browser surface is provided separately by `ShellRPG-www`.
Classic selects a bundled GIF for the current activity. Atlas serves the selected character’s own scene.

Current canon preparation:
- future UI text must distinguish monster, hive, wildlife, nature, and demons
  more clearly
- equipment rendering is being prepared for six ring slots per character
- the same server-side `social catalog` contract now also carries grouped
  combat and attribute glossaries with role families, magic schools,
  stealth/support archetypes, and a second attribute ring; the terminal
  client can now show that path locally through `catalog`, `catalog combat`,
  `catalog attributes`, or `social catalog`
- when the server delivers redacted tile world hints, the map view now shows
  a `Milieu: ...` line below the map instead of inventing a separate
  client-only terminology path
- the same map contract can now also surface a redacted urban hint from
  `urban_suspicion_line`; the terminal client stays bound to the
  server-provided public contract instead of inventing local suspicion logic
- the same contract can now also surface a redacted urban diagnosis from the
  persisted urban suspicion pool; tile hint and diagnosis stay bound to the
  same server-side registry refs
- the terminal client now also ships a local `matrix` command tree for
  `/api/matrix/health` and `/api/matrix/status`, so the same severity,
  conflict, hotspot, and peer diagnostics can be inspected in a shell-
  friendly view
- the same matrix path can now also filter character conflicts locally
  (`matrix conflicts <filter>`) and drill down by character name,
  `conflict_id`, or `field_conflict_id` (`matrix inspect <...>`)
- the drilldown shows preferred, fallback, and merged previews, merge
  mode, winner side, and prioritized delta reasons directly inside the
  terminal output instead of only rendering the short conflict list
- In Classic, the matrix commands provide detailed diagnostics. The compact display stays active as you type.

## 4. Feedback & Contribution

Feedback should always mention the terminal profile, operating system, and executed command.
Contribution is welcome as long as shell integrity, fallback behavior, and public/private separation remain intact.
UI changes should stay understandable in both German and English where applicable.

🏛️🌿☠️══════════════════════════════════════════════════════════════☠️🌿🏛️
