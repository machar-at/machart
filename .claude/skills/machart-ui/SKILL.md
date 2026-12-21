---
name: machart-ui
description: "Gestaltung und UI-Review für machar.at (web/: Seiten, style.css, Plakette, Logo). Benutzen, wenn eine sichtbare Oberfläche von Machart gebaut, geändert oder durchgesehen wird. Hält das bestehende Schwarz-Weiß-System ein und verhindert generischen KI-Look. Nicht für Server, API, MCP, Spezifikation oder reine Übersetzungsarbeit."
---
# Machart UI

Umbau von [No Slop UI](https://github.com/LeoStehlik/no-slop-ui) 0.8.3 von Leo
Stehlik (MIT, siehe `LICENSE-no-slop-ui`) für Machart. Übernommen sind
Vorgehen, Prüfdisziplin und Verbotsliste. Ersetzt sind die allgemeinen
Ersatzwerte und die Technik-Empfehlungen (shadcn, Tailwind, Inter): Machart hat
ein eigenes, festes System, das unten steht und Vorrang hat.

Gestalte für die Person, die die Seite benutzt. Bestimme zuerst, welche
Entscheidung oder Handlung der Bildschirm tragen soll, und erhalte, was schon
funktioniert. Quellen: `doku/konzept.md` (Abschnitt 2 und 7a), `web/style.css`,
die Commits zum Design (`git log --grep=Design`, `--grep=Fokus`,
`--grep=Logo`) und die Entwürfe in `web/archiv/`.

## Wann

Nur wenn die Aufgabe eine sichtbare Oberfläche von Machart betrifft: Seiten in
`web/`, `style.css`, das Aussehen von Plakette, Logo, Vorschaubild oder QR-Code.
Nicht für `server/`, API, MCP, `llms.txt`/Schema oder reine Textarbeit in `T`.

Der Skill ist eine Qualitätsschicht. Er überstimmt keine Produktanforderung,
Barrierefreiheit, Datenschutz („keine Dritten“), Lokalisierung oder die
Korrektheit der Angabe. Widerspricht eine Regel hier einer ausdrücklichen
Vorgabe von Betreiber, gilt die Vorgabe; den Zielkonflikt benennen.

## Das System von Machart (verbindlich)

**Haltung**
- Ohne Aufwand: eine Seite, keine Schritte, kein Erzeugen-Knopf. Auswahl ist
  vorbelegt (häufigster Fall), der Hinweis ändert sich live, ein Klick kopiert.
- Weglassen vor Hinzufügen. Was weder Bedienung noch Verständnis braucht,
  fliegt raus (Vorbild: Commits d389836 und cebad95, u. a. kein Menüpunkt
  „Generator“, keine doppelten Erklärtexte, keine leeren Überschriften, kein
  Nullbalken für leere Wochen).
- Die Seite ist ein Werkzeug, keine Werbung: kein Hero, keine Werbesprüche.

**Farbe**
- Die Oberfläche ist schwarz-weiß. Nur die Variablen aus `style.css`: `--bg`,
  `--ink`, `--mute`, `--rule`, `--hl` (Hervorhebung), `--off` (Blässe nicht
  gewählter Stufen), `--fokus`. Keine neuen Farben in der Oberfläche.
- Farbe gibt es nur an zwei Stellen, beide in `app.js` festgelegt:
  - **Plakette:** vier Bereiche im Regenbogen von Rot nach Blau, Paare nach
    Kandinsky: Idee Quadrat rot (`#e0002b`), Recherche Dreieck gelb/orange
    (`#f25500`), Inhalt Raute grün (`#00873a`), Schliff Kreis blau
    (`#1433ff`), je vier Stufen von Weiß bis zur vollen Farbe.
  - **Logo:** Etikett mit Roboter, je Aufruf in einer der vier Bereichsfarben;
    wo es fest sein muss (`favicon.svg`, Vorschaubild), rot.
- Hell/Dunkel folgt dem Gerät, der Knopf im Kopf (automatisch, hell, dunkel)
  geht vor; `thema.js` setzt die Wahl vor dem ersten Bild. Jede Änderung in
  beiden Schemata ansehen.

**Formen**
- Keine Radien (`border-radius:0`), keine Schatten, keine Verläufe.
- Bedienelemente (Chips, Knöpfe, Felder, Auswahl): Rahmen `1.5px solid
  var(--ink)`. Trennlinien: `1px solid var(--rule)`.
- **Gewählt heißt invertiert** (Hintergrund `--ink`, Text `--bg`). Nichts
  anderes darf invertiert aussehen, auch der Fokus nicht.
- **Fokus:** Neongelber Saum (`--fokus`, `box-shadow:0 0 0 7px`), wo ein Rand
  ist, wird auch der gelb; transparente `outline` für forced-colors. Bewusst
  ohne dunkle Außenkante, obwohl Gelb auf Weiß nur 1,1:1 hat (Entscheidung
  Betreiber 2026-12-18): nicht „reparieren“.
- Keine Bewegung: keine Übergänge, Animationen oder Hover-Transforms. Es gibt
  derzeit kein `transition` in `style.css`; das bleibt so, außer Betreiber will es.

**Schrift**
- Seite: Systemschrift (`system-ui, …`), 16 px Fließtext, Überschriften fett
  mit `clamp()`. Der Stapel mit Segoe UI/Roboto/Arial ist nur Rückfall hinter
  `system-ui` und bleibt.
- Plakette: Atkinson Hyperlegible Next als Pfade (`web/schrift.js`), nie als
  `<text>`, nie als Webfont. Keine weitere Schrift, keine Webfonts von Dritten.
- Zahlen in Tabellen und Balken mit `font-variant-numeric:tabular-nums`.

**Maße und Raster**
- Treffer mindestens 44 px hoch. Inhalt höchstens 1100 px breit (`.wrap`),
  Ränder über `.band`. Ab 820 px einspaltig, ab 600 px Handy-Kopf.
- Muss bei 320 px ohne waagerechtes Scrollen gehen (= 400 % Zoom).

**Symbole**
- Lucide (Entscheidung in `web/archiv/symbol-bibliotheken.html`), liegt mit
  Lizenz in `web/vendor/`. 16–22 px, einfarbig in `currentColor`, ohne Fläche
  dahinter.

**Keine Dritten**
- Kein CDN, keine Fonts, keine Analyse, keine Bilder von fremden Servern.
  Fremdes nur in `web/vendor/` mit Lizenzdatei. Das Werk, in das eine
  Plakette eingebettet wird, lädt nichts von machar.at.

**Texte und Sprachen**
- Jeder sichtbare Text steht in `T` in `web/app.js`, in allen acht Sprachen
  (de, en, fr, it, es, pt, nl, pl). Kein Text fest im HTML außer dem, den
  `texte-einsetzen.mjs` einsetzt.
- Die Seiten sind ohne JavaScript auf Deutsch lesbar.
- Französisch mit geschütztem Leerzeichen vor `? ; : !`.
- Überschriften benennen Aufgabe oder Ergebnis. Keine Mittelpunkte oder
  Gedankenstriche als Trenner in neuen Texten.

## Vor dem Bauen

Benachbarte Seite, `style.css` und vorhandene Klassen (`.chips`, `.seg`,
`.field`, `.bars`, `.small`, `.lead`, `.sr`) ansehen und wiederverwenden. Neue
Klassen nur, wenn keine passt. Muster, die im Archiv schon verworfen wurden
(`web/archiv/`, `git log`), nicht wieder vorschlagen.

Unklarheiten zuerst aus Konzept, Code und Git-Verlauf klären. Höchstens eine
gezielte Rückfrage, wenn die Antwort das Design ändern würde; offene Wahl
zwischen sichtbaren Varianten als gerenderte Varianten zeigen, nicht
beschreiben.

## Das Ergebnis durchsehen

- Erst streichen versuchen (Untertitel, Hüllen, wiederholte Zahlen), dann
  umschreiben. Behalten, wenn sonst eine Unterscheidung, eine nötige
  Anweisung, ein zugänglicher Name oder ein Rückweg verloren ginge.
- Vergleiche immer aus demselben Ausgangszustand: gleiche Angabe, Sprache,
  Schema, Breite, Scroll-Lage. Wer eine Vorbelegung ändert, sagt es und
  prüft auch vom neutralen Start.
- Die versprochene Handlung wirklich ausführen: Kopieren (jedes Format von
  „Kopieren als“), Link öffnen und auf `zeige.html` in anderer Sprache lesen,
  PNG/SVG zurücklesen, Kontaktformular abschicken (lokal ohne Turnstile).
- Bei jeder Folgeänderung eine frühere wichtige Entscheidung erneut prüfen,
  in einem zweiten Zustand (anderes Schema, Handybreite, andere Sprache).
- Nach `checkliste.md` arbeiten. Nur melden, was tatsächlich geprüft wurde;
  Ungeprüftes ausdrücklich nennen.

## Folgen einer Änderung (sonst bricht etwas)

| Geändert | Danach |
|---|---|
| `web/app.js` | `python3 werkzeuge/kern-bauen.py` (sonst brechen `deploy.sh` und `setup_machart` ab) |
| Texte in `T` | `node werkzeuge/spec-bauen.mjs` (setzt auch die festen Texte ein) |
| Wörter der Plakette (`ki`, `cats`, `resp`) | `werkzeuge/schrift-bauen.py`, dann `kern-bauen.py` |
| Aussehen der Plakette, Schrift, `pngBlob` | `werkzeuge/messpunkte-bauen.py`, dann `kern-bauen.py`, dotfiles `setup-server.sh machart` |
| Logo, Schrift oder Text des Vorschaubilds | `werkzeuge/vorschau-bauen.py` |
| jede sichtbare Änderung | `werkzeuge/barrierefrei-pruefen.py`; bei `zeige.html`, Plakette oder Farbschema-Knopf zusätzlich `tests/e2e-zeige.py` |

Ausrollen ist nicht Teil dieses Skills: kein `deploy.sh` ohne Auftrag.

## Verboten

Ersetzt die allgemeine Liste von No Slop UI; „Stattdessen“ ist das
Machart-Muster.

| Verboten | Stattdessen |
|---|---|
| Hero-Bereich, Werbesprüche („einfach, transparent, vertrauenswürdig“) | eine `h1`, die die Aufgabe nennt, höchstens ein `.lead` |
| Kleine Label über Überschriften (Eyebrow), Versalien mit Sperrung | nur `h1`/`h2`/`h3` |
| Kennzahl-Karten, Fülldiagramme, Badges ohne echte Daten | Balken aus `stats.json`/`wochen.json`, nur abgeschlossene Wochen |
| Karten, Kacheln, verschachtelte Rahmen | Abstand, `--rule`-Linie, `fieldset`/`legend` |
| Radius, Schatten, Glow, Glas, Verlauf, Verlaufsschrift | eckig, flach, `--ink` auf `--bg` |
| Farbe in der Oberfläche (Akzentfarbe für Knöpfe, Links, Status) | schwarz-weiß; Farbe nur in Plakette und Logo |
| Pill-Knöpfe, Umschalter mit gleitender Pille | `.seg` mit `aria-pressed`, invertiert = gewählt |
| Invertierter oder dunkler Fokus | Neongelber Saum `--fokus` |
| Hover-Bewegung, Einblend-Animationen, Federn | keine Bewegung |
| Schwebende Labels in Feldern | Label über dem Feld (`.field>span`) |
| Webfonts, CDN, fremde Symbolsätze | Systemschrift, Lucide aus `web/vendor/` |
| Text fest im HTML oder nur auf Deutsch | `T` in `app.js`, alle acht Sprachen |
| Zusätzlicher Schritt oder „Erzeugen“-Knopf | live aus der vorbelegten Auswahl |
| Neue Zählwerte, Tracking, Ereignisse | nichts; jeder weitere Wert macht die Zählung persönlicher (`doku/konzept.md` 7) |
