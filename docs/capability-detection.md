# Terminals und Kompatibilität

Der Client läuft als eigener Python-Prozess ab Version 3.11. Für die
Bildausgabe zählt das Terminal. Du brauchst weder einen externen Bildbetrachter
noch ein Shell-Plugin. Der Client dekodiert [GIF](https://www.w3.org/Graphics/GIF/spec-gif89a.txt)
direkt und zeichnet zwei vertikale Farbpunkte pro Halbblock. Die Wiedergabe
wiederholt die Szene in der vorgegebenen Bildfolge. Grenzen sind 4 MiB,
2.097.152 Pixel pro Bildfläche, 180 Bilder und 32 Millionen Pixel Decodierarbeit.

| Einstellung | Verhalten |
| --- | --- |
| `--gif-mode auto` | RGB, 256 oder 16 Farben nach Terminalhinweis. Bei fehlendem Halbblock im Zeichensatz wechselt die Anzeige auf ASCII. |
| `rgb`, `256`, `16` | Farbtiefe manuell vorgeben, etwa mit `--gif-mode 16`. |
| `ascii` | Bewegtes Zeichenbild mit Cursorsteuerung. Auch für `NO_COLOR` und `CLICOLOR=0`. |
| `off` | Textausgabe, bei der Vorschau nur Datei und Bildfolge prüfen. Ebenso bei umgeleiteter Eingabe oder Ausgabe, TERM=dumb und fehlender Windows-VT-Unterstützung. |

`SHELLRPG_GIF_MODE` und `SHELLRPG_GIF_ROWS` legen Vorgaben für die Sitzung fest.
Die Kommandozeile hat Vorrang. Der lokale Test dauert 8 Sekunden. Mit
`--seconds 20` wählst du eine andere Dauer zwischen 0,1 und 300 Sekunden.

## Shell-color

`SHELL_COLOR` und `SHELL_COLOR_PS1_STYLE` übersteuern gespeicherte Werte.
Der Client liest unter `$XDG_CONFIG_HOME/shell-color` oder
`~/.config/shell-color` die Dateien `color`, `ps1_style` und `path_position`.
Unter PowerShell liest er `shell-color/config.json` in LOCALAPPDATA, auch mit
UTF-8-BOM. Unterstützt sind unter anderem `Color`, `TextColor`, `NumberColor`,
`BoldNumbers`, `Style`, `Path` und `Label`. In PowerShell auf Unix kann
`SHELLRPG_SHELL=pwsh` die JSON-Einstellungen priorisieren. Die Spielidentität
ersetzt Systemangaben. IP-Varianten verwenden die Grundform ohne IP-Abfrage.
Es werden keine Vorlagen ausgeführt und keine Shellprofile geändert.

## Geprüfter Umfang

- Linux mit Bash, sh, zsh, dash, ash, fish, tcsh und PowerShell 7. Originale
  Shell-color-Profile in isolierten Bash- und PowerShell-Sitzungen.
- NetBSD 11 mit sh, ksh, csh und Bash. Nach dem Wechsel in den normalen
  Eingabemodus auch die nächste Zeile lesen und dann alle Terminalattribute
  vergleichen. So wird das vorübergehende [PENDIN](https://man.netbsd.org/termios.4)
  berücksichtigt.
- Windows verwendet [VT-Ausgabe](https://learn.microsoft.com/en-us/windows/console/console-virtual-terminal-sequences)
  und [msvcrt](https://docs.python.org/3/library/msvcrt.html). Konsolenmodus,
  Sondertasten und Profile wurden mit automatisierten Tests geprüft. Native
  Durchläufe unter Windows, FreeBSD, OpenBSD und DragonFly BSD stehen aus.

## Reproduktion

Mit `python3 tools/portable.py` entsteht `dist/shellrpg-client.pyz` aus dem
Quellbaum. Die Datei muss dieselbe SHA-256-Prüfsumme wie die portable Fassung
haben. Die fünf mitgelieferten Schleifen lassen sich optional mit
`python3 tools/make_scenes.py`, librsvg und ImageMagick neu zeichnen.
