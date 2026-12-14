<!-- ShellRPG Comment Banner | Revisionsänderung: Start-/Windows-/Timezone-Fix -->
[Deutsch](README.md) | English

🏛️☠️🌿                                                                 🌿☠️🏛️
╔══════════════════════════════════════════════════════════════════════════════╗
║  _/\______________________________________________________________/\\_     ║
║  \_/\\                                                            /\_/     ║
║  /_/\\   U N R O L L E D   S C R O L L                            /\_\     ║
║  \_\/____________________________________________________________\/_/     ║
╚══════════════════════════════════════════════════════════════════════════════╝
# ShellRPG-client · v0.8.0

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
- pip
- a running `ShellRPG-server` is recommended
- Truecolor/ANSI optional with simpler fallback rendering

## 3. Installation

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # PowerShell
# Alternativ in CMD: .venv\Scripts\activate.bat
# Alternativ in Bash/Zsh: source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
shellrpg
```

You can also launch the client with `shellrpg-client` or `python -m shellrpg_client`.
Enter `shellrpg exit` at the game prompt or during character creation to
return to your shell. The game prompt also accepts `exit` and `quit`.
Outside the client, `shellrpg exit` returns immediately with status 0
without contacting a server. To close a running session, enter the
command in that session's own terminal window.

The dedicated browser surface is provided separately by `ShellRPG-www`.
The terminal client keeps its own local media previews; WWW image delivery is
handled separately through the web/CDN path.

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
- the same matrix health is now also surfaced as a compact `Mx:` hint in
  the live HUD line without displacing the shell prompt or the actual game
  snapshot
- the terminal client now consumes the second-based V076 public status
  fields and renders real countdowns for travel, gold cycles, combat
  reaction windows, and idle drops while the server keeps its internal `1s`
  tick and visible `5s` status pulse
- the live shell UI now uses a fixed HUD: above the prompt it reserves an
  optional activity animation plus five colored ANSI/ASCII status rows for
  activity, character, HP/MP/resources, world time, and cosmos/matrix; those
  rows refresh during idle input waits on the visible status pulse

## 4. Feedback & Contribution

Feedback should always mention the terminal profile, operating system, and executed command.
Contribution is welcome as long as shell integrity, fallback behavior, and public/private separation remain intact.
UI changes should stay understandable in both German and English where applicable.

🏛️🌿☠️══════════════════════════════════════════════════════════════☠️🌿🏛️
