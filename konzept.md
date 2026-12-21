# Machart

**Name:** „Wie ist das gemacht?“ – das beantwortet die Plakette. Auf Deutsch
selbsterklärend, in anderen Sprachen ein Eigenname. (Zwischendurch hieß das
Projekt „KI-Hinweis“ und „Faser“.)

**Konzeptskizze vom 2026-12-17, nicht der heutige Stand.** Manches kam anders oder gar
nicht (Unterschrift über Fäden, dunkle Plakette, Abschalten der Zählung, Hinweis auf
Art. 50). Was gilt, steht in der Erklärung (`web/spec.html`) und in `web/llms.txt`.
Grundlage: `recherche.md`.
Schwesterprojekt von Fäden (`../faeden`), aber eine eigene App.

## 1. In drei Sätzen

Wer etwas veröffentlicht, beantwortet vier kurze Fragen dazu, wie KI beteiligt
war, und bekommt einen Satz, eine kleine Plakette und einen QR-Code. Alles
entsteht im Browser, ohne Konto; der QR-Code trägt die Angaben selbst. Ein
kleiner Zähler hält fest, welche Angaben gemacht werden, ohne Personenbezug. Wer Fäden nutzt, kann den Hinweis unterschreiben: Dann sieht man,
welcher Mensch dafür einsteht, nicht aber, ob es stimmt.

## 2. Ziele und Nicht-Ziele

**Ziele**

- **Ohne Aufwand:** eine Seite, keine Schritte, kein Erzeugen-Knopf. Die
  Auswahl ist vorbelegt (häufigster Fall), der Hinweis ändert sich live, ein
  Klick kopiert ihn. Die letzte Auswahl merkt sich der Browser.
- In unter einer Minute ein Hinweis, den man ohne Vorwissen versteht.
- Deutsch und Englisch von Anfang an.
- Der häufigste Fall bekommt eine eigene Stufe: selbst gemacht, KI hat
  geholfen.
- Eine statische Seite, frei lizenziert, keine Analyse-Skripte von Dritten;
  dazu nur der eigene Zähler (7).
- Für Bilder die passenden IPTC-Begriffe dazu, damit sich die Angabe in
  Metadaten übernehmen lässt.

**Nicht-Ziele**

- **Kein Nachweis.** Die Angabe ist eine Selbstauskunft; die Prüfseite sagt das
  selbst. Keine KI-Erkennung.
- Keine Rechtsberatung. Ein Satz verweist darauf, wann Art. 50 der
  KI-Verordnung greift (Deepfakes, Texte zu öffentlichen Themen ohne
  menschliche Prüfung).
- Kein Ersatz für C2PA in Mediendateien.

## 3. Die Fragen

**Stand Prototyp (ersetzt die Liste unten):** vier Bereiche mit je vier Stufen.
Bereiche: Idee (Thema, Konzept, Aufbau) · Recherche (Fakten, Quellen,
Vorlagen) · Inhalt (Text, Bild, Code oder Ton selbst) · Schliff
(Korrektur, Stil, Übersetzung); sie entsprechen dem Kern der
CRediT-Rollen. Stufen: selbst · mit KI besprochen · gemeinsam mit KI · von KI.
Unterpunkte nur für das, was die Plakette nicht zeigt: beim Inhalt Text,
Bilder, Code, Ton (bei gemischten Inhalten), beim Schliff Übersetzung
(sonst sähe eine KI-Übersetzung aus wie Korrektur). Die Plakette zeigt sie
nicht; sie stehen im Satz in Klammern am Bereich („Inhalt (Text), Schliff: von
KI“). Der Satz ist Textfassung und Alternativtext: gleiche Stufen zusammen, die
meiste KI zuerst, „selbst“ am Ende, alle vier gleich als „Alles von KI (…)“.
Dazu **spricht für mich**: „Spricht das Werk für dich?“ (bis 2026-12-18 „eigene Sicht“),
im Feld rechts als Symbol: Person = „meins“, Roboter = „ungeprüft“
(Alternative Gehirn / Gehirn mit Schaltkreis, umschaltbar über `PAIR` in
`app.js`; Icons von Lucide, ISC-Lizenz; Recherche und Vergleich in
`web/archiv/mensch-ki-symbole.html`, `symbolpaar.html`), also so, wie die KI es geliefert hat (Varianten in
`web/archiv/kopf-varianten.html`), ohne Voreinstellung; kopieren erst nach der Wahl.
Bei „alles selbst“ (a0000) entfällt die Frage: ohne KI gibt es nichts ungeprüft zu
übernehmen, es gilt immer m1. Ersetzt das
frühere Häkchen „verbürgt“, das wie ein Prüfsiegel wirkte (Fable-Review). Sechs Felder
(„KI“, vier Bereiche, „spricht für mich“), in jeder Sprache 404 × 62 Pixel; das Feld „KI“
ist schmaler (58) und zeigt wie die anderen Felder oben ein Symbol, hier die Skala als
vier Kästchen von leer (0) bis voll (3), die Enden als Ziffer im Kästchen, und darunter
fett das Kürzel als Beschriftung (seit 2026-12-18); es ist schwarz, alles darin invertiert, damit man es
als Legende liest und nicht als Angabe (seit 2026-12-21). Das Feld „meins/ungeprüft“ breiter (74), damit das fette Wort nicht am
Strich klebt; zu lange Wörter werden gestaucht.

**Logo:** ein Etikett wie im T-Shirt (dort steht, woraus etwas gemacht ist), darauf
der Roboter aus der Plakette, je Aufruf in einer der vier Bereichsfarben; genau vier
Logos (`logo()` in `app.js`). Wo eines fest sein muss (`favicon.svg`, Tab ohne
JavaScript), ist es das rote. Seit 2026-12-18.

**Plakette:** Profil-Leiste im Rahmen, links „KI“, dann vier Formen mit
Namen. Form und Farbe = Bereich (Idee Quadrat rot, Recherche Dreieck gelb,
Inhalt Raute grün, Schliff Kreis blau: die Paare aus Form und Farbe nach Kandinsky,
die Bereiche seit 2026-12-18 im Regenbogen von Rot nach Blau); Stufe = Füllstand von unten (leer, ⅓, ⅔, voll)
plus Zahl 0–3, lesbar ohne Farbe und ohne Legende (Fable-Review: reine
Farbstärken waren ohne Vergleich nicht ablesbar). Tooltip je Feld; im
Einbettcode ist jedes Feld ein Link mit Screenreader-Ansage, der zur
Legendenzeile führt. Frühere Entwürfe: `web/archiv/`.

Erste Fassung (überholt):

Angelehnt an IBM (Stufen) und STM (Tätigkeiten), in einfache Wörter gebracht.

1. **Wie viel?** Fünf Stufen, auf der Plakette als Füllstand:
   - Ohne KI
   - Mit KI-Hilfe (selbst gemacht, KI hat an einzelnen Stellen geholfen)
   - Gemeinsam
   - Überwiegend KI
   - Ganz KI
2. **Wobei?** Mehrfachwahl: Ideen · Recherche · Gliederung · Entwurf ·
   Umformulieren · Korrektur · Übersetzung · Bild · Code · Ton.
3. **Geprüft?** „Ich habe alles gelesen bzw. angesehen und stehe dafür ein“
   oder „nicht vollständig geprüft“.
4. **Womit?** Optional, Freitext (Werkzeug oder Modell).

Beispielsatz: *„Mit KI-Hilfe: Korrektur und Übersetzung. Von mir geprüft.“*

## 4. Ausgaben

- **Satz** in Deutsch oder Englisch, zum Kopieren.
- **Plakette** als SVG und PNG, hell und dunkel, klein genug für eine Fußzeile.
- **QR-Code bzw. Link** auf die Seite des Projekts; die Angaben stehen im
  Teil nach `#`, den Browser nicht an den Server schicken. Die Seite zeigt die
  ausführliche Fassung, auch offline nachbaubar.
- **Für Bilder:** der passende `digitalSourceType` (etwa „Ganz KI“ →
  `trainedAlgorithmicMedia`).

## 5. Verbindung zu Fäden: zwei Apps, die sich einbinden

- **Unterschreiben.** Machart übergibt den fertigen Hinweis per Teilen
  an die Fäden-App. Fäden unterschreibt ihn mit dem Kontext-Schlüssel eines
  gebundenen Kontos (Fäden 9.2) und gibt den Link mit Signatur zurück.
- **Prüfen.** Wer den Link mit Fäden öffnet, sieht zusätzlich: „Unterschrieben
  von @fuchs, die Ben und Clara getroffen haben.“ Ohne Fäden sieht man nur
  „unterschrieben von @fuchs“.
- **An den Inhalt binden**, optional: Der Hinweis kann einen Hash des Inhalts
  oder die Adresse tragen, damit er sich nicht auf Fremdes kleben lässt. Bei
  Text, der später bearbeitet wird, bricht das; deshalb nur auf Wunsch.
- **Ehrliche Grenze:** Die Signatur sagt „ein getroffener Mensch steht dafür
  ein“, nicht „ein Mensch hat das gemacht“. Das ist dieselbe Gefahr wie in
  Fäden 5: Das Zeichen wird als mehr gelesen, als es ist. Die Prüfseite muss
  das in einem Satz sagen.
- Fäden ändert sich dafür nicht: Unterschreiben fremder Inhalte mit dem
  Kontext-Schlüssel ist eine Kontobindung im Kleinen; ob das in Fäden darf,
  entscheidet die Fäden-Spezifikation. Frühestens ab Fäden Stufe 1.

## 6. Stufen

- **Stufe 0:** die Seiten unter `web/` mit Zähler: drei Fragen, Satz,
  Plakette, Link/QR, Prüfansicht, Statistik.
  Kurzer Test mit fünf Menschen: Verstehen Fremde die Plakette ohne Erklärung?
- **Stufe 1:** Unterschrift über Fäden, sobald Fäden Konten bindet.

## 7. Statistik

Zweck: Berichte („wofür nutzen Menschen KI, wie viel geben sie an“) und die
Seite an dem ausrichten, was Menschen wirklich wählen.

- **Wann:** nur beim Kopieren, also wenn ein Hinweis tatsächlich benutzt wird.
  Aufrufe der Seite zählen nicht.
- **Was:** Anteil, Tätigkeiten, geprüft, Sprache, was kopiert wurde (Satz,
  Kurzform, Link, Markdown, Git-Trailer, Plakette, QR, in eine eigene Datei geschrieben samt Dateiart; Einbettcode und SVG-Datei zählen als Plakette). Nie der Freitext „Womit?“.
- **Wie gespeichert:** Summen je Kalenderwoche, keine Einzeleinträge, keine
  IP-Adresse, kein Cookie. Kombinationen erscheinen öffentlich erst ab fünf
  Nennungen.
- **Öffentlich:** Die Seite zeigt die Summen selbst („Was andere angeben“),
  `/stats.json` und `/wochen.json` liefern sie für Berichte.
- **Grenze:** Ohne IP-Adressen lässt sich nicht verhindern, dass jemand den
  Zähler mit Unsinn füttert. Die Zahlen sind ein Stimmungsbild.
- **Rechtlich:** Weil nichts auf dem Gerät gelesen oder gespeichert wird, um
  zu zählen, und keine personenbezogenen Daten anfallen, braucht es
  vermutlich keine Einwilligung **(ungeprüft)**. Der Reverse-Proxy darf für
  `/zaehle` kein Zugriffslog schreiben, sonst liegen dort doch IP-Adressen.
- **Für die Gestaltung** später denkbar: welche Auswahl vor dem Kopieren
  geändert wurde (Hinweis auf eine schlechte Vorbelegung). Vorerst nicht, weil
  jeder weitere Wert die Zählung persönlicher macht.

Umsetzung: `server/server.py` (Python-Standardbibliothek, SQLite), der auch
das Kontaktformular annimmt. In `web/app.js` oben `CFG` setzen.

## 7a. Seiten und Gestaltung (Stand Prototyp)

- **Erklärungsseite** `zeige.html#v1-…`: Ziel von Link und QR-Code. Nur Plakette und
  eine Tabelle in der Sprache des Lesers, die Angabe und Legende vereint (je Bereich
  alle vier Stufen, die gewählte gerahmt, die übrigen blass; Unterpunkte am Zeilenkopf;
  letzte Zeile „spricht für mich?“); Klick auf ein Feld hebt die Zeile hervor. Die Angabe steht im Link hinter `#`, der Server erfährt nichts.
  Hängt an der Domain: fällt sie weg, führen gedruckte QR-Codes ins Leere.
- **Seiten:** Generator (`index.html`), Statistik (`statistik.html`), Kontakt
  (`kontakt.html`), Rechtliches mit Lizenz, Agenten, Datenschutz und Impressum
  (`rechtliches.html`), Erklärung (`spec.html`, seit 2026-12-21 im Menü: erst was
  Machart ist, dann die Technik) und dieselben Regeln für Agenten (`llms.txt`).
  `plaketten.html` mit den Entwürfen ist seit 2026-12-18 weg (leitet auf / um).
- **Gestaltung:** schwarz-weiß, Systemschrift, Hell/Dunkel nach System.
- **Sprachen:** Deutsch, Englisch, Französisch, Italienisch, Spanisch,
  Portugiesisch, Niederländisch, Polnisch; eine Auswahl für Oberfläche und
  Hinweis. Wer einen Link öffnet, liest die Angabe in seiner eigenen Sprache.
  Alles außer de/en sollten Muttersprachler gegenlesen.
- **Keine Dritten** (außer Cloudflare Turnstile im Kontaktformular): keine Google Fonts (übertragen die IP-Adresse an
  Google), QR-Bibliothek liegt bei (`web/vendor/`, MIT-Lizenz).
- **Kontaktformular:** Name und E-Mail freiwillig, keine IP-Adresse,
  Löschung nach 90 Tagen, Bot-Falle und Mindestzeit, höchstens 200 am Tag.

## 8. Offen

- Fünf Stufen oder vier (IBM unterscheidet „ganz“ und „überwiegend“ menschlich;
  für Laien ist „Ohne KI“ / „Mit KI-Hilfe“ vermutlich klarer).
- Eigene Plakette oder die EU-Icons für „ganz“ und „teilweise“ mitverwenden.
- Ein Kurzcode wie bei IBM für Fußnoten, oder reicht der Satz?
