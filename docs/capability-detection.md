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

## Uhr und Vorschau

Die Animation nimmt die Bildzeiten des GIFs und die Ortszeit getrennt.
[Python zoneinfo](https://docs.python.org/3/library/zoneinfo.html) liest die
Zeitzone Europe/Berlin. Bei fehlender Systemdatenbank nutzt der Client die
mitgelieferte Datei `Berlin.tzif` aus der [IANA-Zeitzonendatenbank](https://data.iana.org/time-zones/tzdb/LICENSE)
2026f. Sommer- und Winterzeit gelten auch auf Rechnern in anderen Zeitzonen.
Bei Änderungen der Zeitregeln die mitgelieferte Datei aus einer aktuellen
tzdata-Installation erneuern, vor dem Paketbau beide Uhrwechsel testen und die
Binärdatei ohne Zeilenumwandlung übernehmen.

Ein voller Durchlauf mit `--gif-test --tageslauf` zeigt auch den Übergang von
21 Uhr bis Mitternacht. Mit `--seconds 48` dauert der Durchlauf 48 Sekunden.
Das Bild mit `--zeit 00:00` muss dieselbe Beleuchtung wie am Ende haben.
Beim Prüfen der kompakten Ansicht in ASCII und 16 Farben die tatsächliche
Bewegung des Vordergrunds während der Nacht vergleichen. Für die README
zeichnet `python3 tools/day_preview.py` die RGB-Ausgabe mit ImageMagick 7
und Liberation Sans auf.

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

Mit `python3 tools/portable.py` entstehen der kombinierte Client sowie Native
und Pangae im Verzeichnis `dist`. Vergleiche alle drei Dateien mit
`portable/SHA256SUMS`. Die beiden Atlas-Archive starten jeweils direkt und
enthalten keinen Classic-Interpreter.

Prüfe für beide Clients `--gif-test --tageslauf` in einem echten Terminal.
Bei gesetztem `NO_COLOR` ist monochrome Bewegung zu erwarten. Prüfe RGB separat
in einem farbfähigen Testprozess ohne `NO_COLOR` und ohne `CLICOLOR=0`.
Vergleiche danach Prompt und Terminalmodus vor und nach dem Aufruf. Nur die
Pangae-Vorschau darf bei diesen beiden Clients den Spielprompt anzeigen.

Die sechs mitgelieferten Schleifen lassen sich optional mit
`python3 tools/make_scenes.py`, librsvg und ImageMagick neu zeichnen.
