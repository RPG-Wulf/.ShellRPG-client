<!-- ShellRPG Comment Banner | Revisionsänderung: Start-/Windows-/Timezone-Fix -->
Deutsch | [English](README.en.md)

🏛️☠️🌿                                                                 🌿☠️🏛️
╔══════════════════════════════════════════════════════════════════════════════╗
║  _/\______________________________________________________________/\\_     ║
║  \_/\\                                                            /\_/     ║
║  /_/\\   A U F G E R O L L T E   S C H R I F T R O L L E         /\_\     ║
║  \_\/____________________________________________________________\/_/     ║
╚══════════════════════════════════════════════════════════════════════════════╝
# ShellRPG-client · v0.11.0

## Mit der eigenen Shell oder mit Spielprompt spielen

Lege Konto und Figur im [Atlas](https://shellrpg.spinnenhain.org/) an. Beide
Dateien laufen unter Linux, BSD und Windows mit Python ab 3.11. Sie lesen
Shell-Color und lassen Shell-Profil, Prompt, Aliase und Tastenbelegung in Ruhe.
Die [Prüfsummen](portable/SHA256SUMS) gelten auf allen drei Plattformen.

| Client | Eingabe | Animation |
| --- | --- | --- |
| [Native](portable/shellrpg-native-0.11.0.pyz) | Ein Spielzug pro Aufruf am gewohnten Prompt. | `rpg kino` zeigt deine Szene für acht Sekunden. |
| [Pangae](portable/shellrpg-pangae-0.11.0.pyz) | Eigener Spielprompt mit `Pangae`. Alle Eingaben bleiben im Spiel. | Fortlaufende Szene mit Status und zwei Logzeilen. `kino` wechselt die Größe. |

**Ohne Installation unter Linux und BSD**

```sh
python3 shellrpg-native-0.11.0.pyz login
python3 shellrpg-native-0.11.0.pyz erkunden
python3 shellrpg-native-0.11.0.pyz logout
python3 shellrpg-pangae-0.11.0.pyz
```

**Ohne Installation unter Windows PowerShell**

```powershell
py -3 .\shellrpg-native-0.11.0.pyz login
py -3 .\shellrpg-native-0.11.0.pyz status
py -3 .\shellrpg-native-0.11.0.pyz logout
py -3 .\shellrpg-pangae-0.11.0.pyz
```

**Nach der Installation** ist `rpg` die Kurzform von `shellrpg-native`.

```sh
rpg login
pwd
rpg erkunden
rpg kino
rpg status
rpg logout
```

Die Shell führt `pwd`, `cd`, Pipes und eigene Befehle wie gewohnt aus. Nur
Aufrufe mit `rpg` oder `shellrpg-native` gehen ans Spiel. Schreibe bei Freitext
oder Sonderzeichen zuerst `rpg eingabe` und dann die Spielzeile. So erhält die
Shell diese Zeile weder zur Auswertung noch für die Befehlshistorie. Gib
Anmeldedaten nur in den verdeckten Abfragen ein. Native merkt sich Figur und
Sitzung für weitere Aufrufe desselben Betriebssystembenutzers. Beende sie mit
`rpg logout`, auch vor dem Schließen des Fensters. [Details zur Sitzung](docs/terminal-layout.md).

Starte die separate Spielansicht mit `shellrpg-pangae`. Gib dort direkt
`erkunden`, `hilfe` oder `ende` ein. Die Sitzung bleibt im Arbeitsspeicher.
Beide Varianten verstehen `--gif-test` für die lokale Vorschau und
`--gif-mode off` für reinen Text. Der kombinierte Client bietet dieselben
Einstiege mit `shellrpg-client native` und `shellrpg-client pangae`.

## Beide Clients offline prüfen

Im Quellverzeichnis prüft [das Testprogramm](tools/check_terminal.py) beide
Downloads gegen `portable/SHA256SUMS`. Es speichert eine erfundene Sitzung
in einem temporären Verzeichnis und liest sie in einem zweiten Prozess.
Die Prüfung benötigt kein Spielkonto und ändert deine Shell-Profile nicht.

```sh
python3 -IB tools/check_terminal.py --shell sh --shell bash
```

```powershell
py -3 -IB .\tools\check_terminal.py
```

Unter Linux und BSD kannst du `--shell` für jede installierte Shell angeben.
Ohne Angabe prüft das Programm `sh`. In Windows PowerShell siehst du beide
Vorschauen. Nur Pangae zeigt den Spielprompt. Die Konsoleneinstellungen
werden vor und nach jedem Lauf verglichen. Mit `--session-only` entfallen
die Vorschauen. [Geprüfte Systeme und Grenzen](docs/capability-detection.md).

## GIF direkt testen

Lade [shellrpg-client.pyz](portable/shellrpg-client.pyz) und bei Bedarf die
[SHA-256-Prüfsumme](portable/SHA256SUMS) herunter. Öffne ein Terminal im
Downloadordner. Python ab 3.11 genügt. Die Vorschau läuft lokal ohne Konto,
Server, Zusatzmodule oder Profiländerungen.

**Windows PowerShell**

```powershell
py -3 .\shellrpg-client.pyz --gif-test
```

**Linux und BSD**

```sh
python3 shellrpg-client.pyz --gif-test
```

**Installierter Client**

```sh
shellrpg-client --gif-test
shellrpg-client --gif-test --tageslauf
shellrpg-client --gif-test forge --seconds 15
shellrpg-client spielen
```

- Die Vorschau des Tals läuft acht Sekunden. Mit **Q** oder **Enter** endet die Vorschau früher.
  Weitere Szenen sind `harbor`, `journey`, `grove`, `forge` und `rift`. Ein Pfad zu einem
  eigenen GIF ist ebenfalls möglich. Bei einem Standbild siehst du die Diagnose.
- Ersetze `--gif-test` durch `spielen` für den [Atlas](https://shellrpg.spinnenhain.org/).
  Die Seite wählt deine Sprache. Falls dein Konto noch keine Figur hat, erstelle sie dort und starte `spielen` erneut. Das Terminal meldet dich direkt unter `/api/accounts/login` an.
  Konto und Figur vorab im Browser anlegen. E-Mail und Passwort werden verdeckt
  eingegeben. Bei `spielen` bleibt die Sitzung im Arbeitsspeicher. Ohne Unterbefehl
  startet Classic mit der bisherigen Serverauswahl und lokalen Shell-Befehlen.
- Über der Eingabe stehen Charakterwerte, die letzten zwei Meldungen und die
  laufende Szene. `kino` wechselt zwischen schmalem Streifen und großem Bild.
  `--gif-rows 1` bis `--gif-rows 24` bestimmt die Höhe. `shellrpg exit` beendet
  beide Spielmodi. Im Atlas funktionieren auch `hilfe` und `ende`.
- Die Ausgabe wählt selbst die Farbtiefe. Für alte Terminals gibt es
  `--gif-mode ascii` und `--gif-mode off`. `NO_COLOR` erhält die Bewegung in
  Schwarz-Weiß. Bei Umleitung prüft der Test nur die Datei.
- [Shell-color](https://github.com/n-e-o-w-u-l-f/shell-colorWulf/tree/410e7740806363408ebffdf36d127d22817ec4b5)
  liefert Farben und Promptstil. Die 267 Farbnamen sind unter der
  [MIT-Lizenz](src/shellrpg_client/SHELL-COLOR-LICENSE.txt) enthalten.
  [Kompatibilität und Testumfang](docs/capability-detection.md) ·
  [Tastatur und Anzeige](docs/terminal-layout.md)

## Berliner Tageslicht

![Das Tal in einem Berliner Tag von Mitternacht bis Mitternacht](docs/berlin.gif)

Der Client berechnet das Licht während der Wiedergabe aus der aktuellen
Zeit in `Europe/Berlin`. Der Standort und die Aktion der Figur bestimmen das
Motiv. Die Vorschau und unbekannte Classic-Orte zeigen ein Tal. An der Küste
bewegen sich Lichtreflexe auf dem Wasser. Im Atlas bleibt die persönliche
Szene erhalten. Unter Tage und in Innenräumen erscheint kein künstlicher Himmel.

| Berliner Zeit | Szene |
| --- | --- |
| 00:00 | Dunkle Nacht mit Sternen und Mondsichel |
| 06:00 | Morgengrauen mit einem helleren Horizont |
| 09:00 | Hellblauer Morgenhimmel |
| 12:00 | Helle Mittagssonne hoch über dem Tal |
| 15:00 | Helle Sonne und erste Goldtöne am Horizont |
| 18:00 | Tief stehende Sonne und rotes Abendlicht |
| 21:00 | Helle, blaue Nacht, die bis Mitternacht dunkler wird |

Die Farben gehen fließend ineinander über. `--gif-test --tageslauf` zeigt den
Tag in 24 Sekunden. `--gif-test --zeit 06:00` hält nur die Beleuchtung der
Vorschau fest. Beide Optionen gelten ausschließlich für die eingebauten
Vorschauen. Eigene GIFs behalten ihre Farben. Die Spieluhr bleibt unverändert.

## 1. Beschreibung

**Artefaktrolle:** Öffentlicher Terminal-Client für ShellRPG mit Shell-Eingabe, Statuszeile, Ereignislog, Kartenansicht und Medien-Fallbacks.

**Zweck:** Dieses Artefakt ist für die direkte Interaktion in Bash, Zsh, PowerShell oder kompatiblen Terminals gedacht. Es sendet Befehle an den Server und rendert den Rückkanal in einer shellfreundlichen Oberfläche.

**Verknüpfte Artefakte:**
- `ShellRPG-server` ist die autoritative Datenquelle.
- `ShellRPG-www` ist der grafische Schwester-Client für denselben Serverzustand.
- `ShellRPG-wiki` erklärt Befehle, Systeme und Begriffe für Nutzerinnen und Nutzer.

**Governance:** `CLIENT-PUBLIC`

## Pflegehinweis

- Bei relevanten Content-, Contract-, Feature- oder Redaktionsänderungen an
  diesem Endpunkt `README.md`, `README.en.md` und `VERSION` gemeinsam
  aktualisieren.

## 2. Abhängigkeiten

- Python 3.11 oder neuer
- pip für die Installation aus dem Quellcode, optional `pip install ".[interfaces]"` für die Netzwerkschnittstellen über psutil
- laufender `ShellRPG-server` empfohlen
- Truecolor/ANSI optional, mit Fallback auf einfachere Darstellung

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

Der Client ist auch über `shellrpg-client` und `python -m shellrpg_client` erreichbar.
Gib im Spielprompt oder in der Charaktererstellung `shellrpg exit` ein, um zur
Betriebssystem-Shell zurückzukehren. Im Spiel funktionieren auch `exit` und
`quit`. Außerhalb des Clients kehrt `shellrpg exit` ohne Serververbindung
sofort mit Status 0 zurück. Zum Beenden einer laufenden Sitzung gib den
Befehl in deren eigenem Terminalfenster ein.

Der dedizierte Browserzugang läuft getrennt über `ShellRPG-www`.
Classic nutzt die sechs mitgelieferten GIFs passend zur Aktivität. Der Atlas liefert die persönliche Szene der gewählten Figur.

Aktuelle Kanonvorbereitung:
- kuenftige UI-Texte muessen Monster, Hive, Wildlife, Natur und Daemonen klar
  unterscheiden
- die Ausruestungsdarstellung wird auf sechs Ringslots pro Charakter
  vorbereitet
- derselbe serverseitige `social_catalog`-Vertrag traegt jetzt auch ein
  gruppiertes Kampf- und Attributglossar mit Rollenfamilien,
  Magieschulen, Stealth-/Support-Archetypen und einem zweiten
  Attributring; der Terminal-Client kann diesen Pfad jetzt lokal ueber
  `catalog`, `catalog combat`, `catalog attributes` oder `social catalog`
  anzeigen
- wenn der Server redigierte Tile-Welthinweise liefert, zeigt die
  Kartenansicht jetzt unter der Karte ein `Milieu: ...`, statt dafuer einen
  separaten Client-Sonderpfad mit eigener Begriffswahrheit aufzubauen
- derselbe Kartenpfad kann jetzt auch einen redigierten `Stadthinweis: ...`
  aus `urban_suspicion_line` zeigen; die Terminaldarstellung bleibt dabei an
  den serverseitigen Public-Vertrag gebunden
- derselbe Kartenpfad kann jetzt auch eine redigierte
  `Stadtdiagnose: ...` aus dem persistierten urbanen Verdachtspool zeigen;
  Tile-Hinweis und Diagnose bleiben dabei an dieselben serverseitigen
  Registry-Refs gebunden
- der Terminal-Client besitzt jetzt zusaetzlich einen lokalen
  `matrix`-Befehlsbaum fuer `/api/matrix/health` und `/api/matrix/status`
  und kann damit dieselben Severity-, Konflikt-, Hotspot- und Peer-
  Diagnosedaten wie das WWW in shellfreundlicher Form anzeigen
- derselbe Matrixpfad kann Character-Konflikte jetzt lokal auch filtern
  (`matrix conflicts <filter>`) und gezielt per Charactername,
  `conflict_id` oder `field_conflict_id` drilldownen
  (`matrix inspect <...>`)
- der Drilldown zeigt Preferred-, Fallback- und Gemerged-Preview, Merge-
  Modus, Gewinnerseite sowie priorisierte Delta-Gruende direkt in der
  Terminalausgabe, statt nur die Kurzliste der Konflikte zu rendern
- Im Classic-Modus sind die ausführlichen Diagnosen weiter über die Matrixbefehle verfügbar. Die kompakte Anzeige bleibt beim Tippen aktiv.

## 4. Feedback & Contribution

Feedback sollte immer das Terminalprofil, das Betriebssystem und den ausgeführten Befehl mit angeben.
Contribution ist willkommen, solange die Shell-Integrität, Fallback-Kette und Public/Private-Trennung gewahrt bleiben.
UI-Änderungen müssen möglichst in Deutsch und Englisch nachvollziehbar bleiben.

🏛️🌿☠️══════════════════════════════════════════════════════════════☠️🌿🏛️
