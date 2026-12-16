# Terminalanzeige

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
