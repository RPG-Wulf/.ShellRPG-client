# Terminalanzeige

## Wem gehört die Eingabe?

Der native Aufruf läuft für genau eine Aktion. Nur die Argumente hinter
`rpg` oder die einzelne direkt gelesene Zeile bei `rpg eingabe` kommen als
Spielzug infrage. Die Shell bleibt für ihre eigenen Befehle, Verlauf, Aliase
und Arbeitsverzeichnis zuständig. Sie wertet Sonderzeichen in der Befehlszeile
wie üblich **vor** dem Programmstart aus. Nutze für Freitext `rpg eingabe`.
Ein einzelnes `exit` beendet die Shell. Für das Spiel nutze `rpg logout`.

- `rpg` startet die verdeckte Anmeldung oder zeigt bei vorhandener Sitzung den Status.
- `rpg status` gibt Werte, Meldungen und Tätigkeit aus. Umleiten ist möglich.
- `rpg --seconds 12 --gif-rows 10 kino` spielt kurz die persönliche Szene.
  **Q** oder **Enter** kehrt sofort zur Shell zurück. Im Textmodus siehst du den Status.
- `shellrpg-pangae` öffnet einen eigenen Spielprompt. Die Figur steht in der
  Statuszeile. Es gibt keinen lokalen Befehlsinterpreter. Mit `ende` verlässt
  du die Spielansicht. Eine parallel laufende Native-Sitzung bleibt bestehen.

## Native-Sitzung

Die verdeckte Anmeldung speichert für weitere Aufrufe eine Sitzungskennung
und den Figurennamen. Das Passwort wird nicht gespeichert. Behandle die
Sitzungsdatei wie einen Schlüssel. Bei gemeinsam genutzten Rechnern verwende
ein eigenes Betriebssystemkonto oder spiele direkt in Pangae. Das Schließen
eines Fensters meldet Native nicht ab. Verwende dafür `rpg logout`.
Bei einer unterbrochenen Verbindung kann die Sitzung am Server weiterbestehen.

- Linux und BSD verwenden `$XDG_RUNTIME_DIR/shellrpg-native/atlas.session`.
  Fehlt die Variable, gilt `~/.shellrpg-native/atlas.session`. Die Datei
  enthält die Sitzungskennung im Klartext. Das private Verzeichnis gehört
  dir und hat Modus `0700`, die Datei erhält `0600`.
- Windows verwendet `%LOCALAPPDATA%\ShellRPG-Native\atlas.session` und
  verschlüsselt die Sitzungsdaten mit der Windows-Datenschutz-API für dein
  Benutzerkonto. Bei einem Fehler bricht das Speichern ab.

Siehe [XDG-Laufzeitverzeichnis](https://specifications.freedesktop.org/basedir/latest/)
und [Windows CryptProtectData](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata).

## Laufende Spielansicht

Im Spiel belegen die fünf Bereiche im Normalfall je eine Zeile.

1. HP, Mana, Gold, Level und XP. Ein Strich kennzeichnet fehlende Werte. Ein aktueller UpdateWulf-Hinweis kann folgen.
2. Vorletzte Meldung der Figur.
3. Neueste Meldung der Figur.
4. GIF-Streifen, Berliner Uhrzeit, Lichtphase und Aktionshinweis, soweit Platz ist.
5. Spielprompt und Eingabepuffer.

`kino` vergrößert den Streifen standardmäßig auf 16 Zeilen und schaltet zurück.
Die Vorschau startet mit 18 Zeilen. Fenstergröße und `--gif-rows` begrenzen die
Höhe. Der Client schreibt nur in den Bereich über der Eingabe. Pfeile links und
rechts, Pos1, Ende, Rücktaste und Entf bearbeiten die Zeile. Mit den Pfeilen
hoch und runter holst du bis zu 40 Eingaben der laufenden Sitzung zurück.
Anmeldedaten gehören ausschließlich in die verdeckte Abfrage beim Start.

Classic wählt nach Aktivität eine der sechs mitgelieferten Schleifen. Im Atlas
aktualisiert ein Hintergrundabruf die Figur und holt bei einem Szenenwechsel
das zugehörige GIF. Eine veraltete Antwort darf die neue Szene nicht ersetzen.
Bleibt die Antwort auf einen Spielbefehl aus, prüfe zuerst mit `status`, was
geschehen ist. Der Client wiederholt Befehle nicht automatisch.
