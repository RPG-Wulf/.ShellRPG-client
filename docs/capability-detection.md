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

## Geprüfter Umfang für Native und Pangae 0.11.0

| System | Shells | Art der Prüfung |
| --- | --- | --- |
| Linux | Bash, sh, Zsh, Dash, BusyBox ash, Fish, tcsh, PowerShell 7 | Echte Shells auf Linux. Zusätzlich beide originalen Shell-Color-Profile in isolierten Bash- und PowerShell-Sitzungen. |
| Windows 11 | Windows PowerShell 5.1 | Windows-Konsole über OpenSSH mit Python 3.14.7 und Shell-Color. Beide RGB-Vorschauen, Q, Enter, Prompt, Alias und Verzeichnis geprüft. |
| NetBSD 11.0 | sh, ksh, csh, Bash | NetBSD-Rechner mit Python 3.14.7 |
| FreeBSD 14.5 | sh, csh, Bash, Dash, Zsh, ksh93, mksh, Fish | Virtuelle Maschine mit Python 3.11.18 |
| OpenBSD 8.0 | sh, csh, ksh, Bash, Dash, Zsh, ksh93, Fish | Virtuelle Maschine mit Python 3.14.7 |
| DragonFly BSD 6.4.2 | sh, csh, Bash, Dash, Zsh, ksh93, mksh, Fish | Virtuelle Maschine mit Python 3.11.17 |

Für jeden Eintrag wurden beide portablen Clients gestartet. Native ließ den
Spielprompt weg. Bei Pangae erschien er. Die virtuellen Systeme hatten keine
Netzwerkkarte. Sie prüften die lokale Darstellung und die Sitzungsdatei.
Unter Windows erreichten beide Programme zusätzlich den öffentlichen
Atlas-Status. Für Spielzüge und die PowerShell-Pipeline diente eine
Testfigur mit simulierten Antworten. Die Windows-Sitzung wurde über zwei
Prozesse mit DPAPI geprüft. Das persönliche Desktopprofil blieb unverändert.

Unter BSD erst nach Rückkehr in den normalen Eingabemodus eine weitere Zeile
lesen und dann die Terminalattribute vergleichen. Das berücksichtigt unter
anderem das vorübergehende [PENDIN](https://man.netbsd.org/termios.4).
Windows nutzt [VT-Ausgabe](https://learn.microsoft.com/en-us/windows/console/console-virtual-terminal-sequences)
und [msvcrt](https://docs.python.org/3/library/msvcrt.html).

## Offlineprüfung

Starte im Quellverzeichnis `python3 -IB tools/check_terminal.py` oder unter
Windows `py -3 -IB .\tools\check_terminal.py`. Das Programm prüft zunächst
beide Archive gegen die mitgelieferten Prüfsummen. Eine temporäre Native-Sitzung
prüft Speicherung, erneutes Lesen, Schutz vor gleichzeitigem Überschreiben und
Abmeldung. Das Spielkonto bleibt unberührt. Für diese Prüfungen ohne Darstellung
genügt `--session-only`.

- Unter Linux und BSD startet die Vorschau in einem eigenen Pseudoterminal.
  Mit `--shell sh --shell bash` lassen sich mehrere installierte Shells
  auswählen. Standard ist `sh`. Die Prüfung verlangt eine echte Änderung
  derselben Bildzeile, den richtigen Prompt, den voreingestellten Farbwert
  und die unveränderte Eingabe nach der Vorschau.
- Unter Windows vergleicht das Programm die Konsolenmodi automatisch. Prüfe
  die beiden Vorschauen im interaktiven Fenster zusätzlich mit eigenen Augen.
  Eine umgeleitete Ausgabe eignet sich dafür nicht.
- Für separate VM-Tests möglichst vom unveränderten Herstellerabbild starten.
  Programme und Testdaten auf einem zweiten Medium bereitstellen.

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
