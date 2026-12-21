# Checkliste Machart UI

Nur die Punkte anwenden, die die Änderung berührt. Ungeprüftes getrennt
aufführen. Nach der Checkliste von No Slop UI 0.8.3 (MIT), angepasst.

## Passt zum Produkt

- [ ] Nutzt vorhandene Klassen und Muster; das Wiedererkennbare (Schwarz-Weiß, invertiert = gewählt, gelber Fokus, Plakettenfarben) ist erhalten.
- [ ] Vorher und nachher aus demselben Ausgangszustand verglichen (Angabe, Sprache, Schema, Breite, Scroll-Lage); bewusste Abweichungen benannt.
- [ ] Eine früher getroffene Entscheidung überlebt die Änderung, geprüft in einem zweiten Zustand.
- [ ] Der erste Bildschirm ist der Generator selbst, kein Vorspann.
- [ ] Nichts Erfundenes: keine Beispielzahlen, Fülldiagramme, Badges.
- [ ] Hält mit echten Daten: leere Statistik, lange Wörter (de, pl, nl), alle vier Stufen in allen Bereichen.

## Layout

- [ ] 320 px ohne waagerechtes Scrollen; Umbruch bei 820 px und 600 px sauber.
- [ ] Kopf am Handy: oben Logo, Farbschema und Sprache, darunter das Menü.
- [ ] Keine neuen Rahmen um Gruppen ohne eigene Bedeutung.
- [ ] Gleiche Zeilen sind bündig: Stufenfelder gleich breit, Zahlen rechtsbündig in `tabular-nums`, Grundlinien in Flucht.

## Bedienelemente

- [ ] Hauptaktion und Rückweg ausprobiert: Auswahl ändern, kopieren (jedes Format), Link öffnen, zurück.
- [ ] Jeder Treffer mindestens 44 px; mit Tastatur erreichbar, Reihenfolge sinnvoll.
- [ ] Fokus überall als gelber Saum sichtbar, auch an Plakettenfeldern und umbrochenen Links; nirgends invertiert.
- [ ] Gewählt ist invertiert und ändert die Breite nicht (kein Fettdruck beim Wählen).
- [ ] Felder mit sichtbarem Label darüber; Fehler- und Erfolgsmeldungen per `role=status`, Platz dafür ist reserviert (kein Springen).

## Aussehen

- [ ] Keine Radien, Schatten, Verläufe, Glows; keine neue Farbe außerhalb von Plakette und Logo.
- [ ] Hell, dunkel und automatisch geprüft (Knopf im Kopf und Systemeinstellung); Text, Rahmen und Fokus in beiden sichtbar.
- [ ] Plakette sieht in beiden Schemata und als PNG/SVG gleich aus; Messpunkte passen noch (`deploy.sh` prüft `--schnell`).

## Bewegung

- [ ] Keine Übergänge, Animationen oder Transforms dazugekommen.

## Texte

- [ ] Neuer Text steht in `T`, in allen acht Sprachen; `spec-bauen.mjs` gelaufen; ohne JavaScript steht der deutsche Text.
- [ ] Überschrift nennt Aufgabe oder Ergebnis; keine Werbesprache, keine Eyebrows.
- [ ] Keine Mittelpunkte oder Gedankenstriche als Trenner; Französisch mit geschütztem Leerzeichen.
- [ ] Nötige Hinweise, Feldnamen, zugängliche Namen (Plaketten-Links beginnen mit dem sichtbaren Wort) sind erhalten.
- [ ] Knopftexte nennen die Handlung und passen am Handy in jeder Sprache.

## Werkzeuge gelaufen

- [ ] `kern-bauen.py` nach `app.js`-Änderung
- [ ] `barrierefrei-pruefen.py` (Exit 0)
- [ ] `tests/e2e-zeige.py`, falls `zeige.html`, Plakette oder Farbschema-Knopf berührt
- [ ] dotfiles `skripte/machart-pruefen.py`

## Urteil

- **PASST**, wenn die Aufgabe funktioniert und die zutreffenden Punkte belegt sind.
- **ÜBERARBEITEN**, wenn ein Punkt scheitert oder eine wichtige Handlung ungeprüft ist; kleinste Änderung oder fehlenden Test nennen.
- **NACHFRAGEN** nur, wenn eine Produktentscheidung weder aus Konzept noch aus Code folgt; bis dahin das Bestehende erhalten.
