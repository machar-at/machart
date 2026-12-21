# Machart für Agenten und Schnittstellen (Entwurf, Vikunja 1364)

Stand 2026-12-18. Ziel: Jeder KI-Agent und jede automatische Schnittstelle soll
ein Werk mit einer Machart-Angabe versehen können, so leichtgewichtig wie
möglich: ohne Konto, ohne Schlüssel, ohne Installation, ohne dass wir dabei
etwas über das Werk oder die Person erfahren.

## Ausgangslage: Die Angabe ist schon ein Code

Eine Angabe passt in einen kurzen Code, und die Erklärseite liest ihn aus dem
Teil hinter `#` (den der Browser nie an den Server schickt):

    https://machar.at/zeige.html#v1-a0333-d1-m1

| Teil | Bedeutung |
|---|---|
| `v1` | Version des Schemas |
| `a` + 4 Ziffern (areas) | Stufe je Bereich in der Reihenfolge Idee, Recherche, Inhalt, Schliff: `0` selbst, `1` mit KI besprochen, `2` gemeinsam mit KI, `3` von KI |
| `d` + Hex (details) | Unterpunkte als Bits: 1 Text, 2 Bilder, 4 Code, 8 Ton (gehören zu Inhalt), 16 Übersetzung (gehört zu Schliff); nur gültig, wenn der Bereich nicht 0 ist |
| `m` + 0/1 (mine) | Spricht für mich: `1` „spricht für mich“ (ich stehe dahinter), `0` „ungeprüft übernommen“ (seit 2026-12-18; Feld heißt `own_view`) |

Daraus folgt der wichtigste Satz dieses Konzepts: **Die leichteste Einbindung
braucht gar keinen Dienst.** Ein Agent, der das Schema kennt, baut den Link
selbst. Alles Weitere sind Bequemlichkeiten für Umgebungen, die kein
JavaScript haben (Markdown, E-Mail, PDF) oder lieber eine fertige Antwort
abholen.

## Grundsätze

1. **Zustandslos und deterministisch.** Gleicher Code, gleiche Ausgabe. Nichts
   wird gespeichert, kein Konto, kein Schlüssel. Antworten sind ewig
   zwischenspeicherbar.
2. **Wir erfahren nichts über das Werk.** Keine Titel, keine URLs des Werks,
   keine Texte als Eingabe. Nur die Angabe selbst.
3. **„Spricht für mich“ gehört dem Menschen.** Ein Agent darf `m1` („spricht für
   mich“) nur setzen, wenn ein Mensch es ausdrücklich bestätigt
   hat. Ohne Bestätigung ist `m0` Pflicht. Das steht in der Spezifikation, in
   der Werkzeugbeschreibung des MCP-Servers und in jedem Beispiel.
4. **Ehrlich zählen oder gar nicht.** Siehe „Zählen“ unten.
5. **Freiwillig, aber ehrlich** (Betreiber, 2026-12-18). Niemand muss eine Angabe
   machen. Wer eine macht, soll so ehrlich wie möglich sein: Der Agent schätzt
   aus dem, was in der Sitzung wirklich passiert ist, je Bereich seinen Anteil,
   rundet nicht nach unten, um das Werk menschlicher wirken zu lassen, fragt
   nach, was außerhalb seines Wissens entstand, und zeigt dem Menschen seine
   Stufen mit einem kurzen Grund je Bereich, bevor die Angabe fertig ist.
6. **So wenig Externes wie möglich** (Betreiber, 2026-12-18). Ein Werk lädt
   nichts von machar.at: ein Link genügt, die Plakette steht als SVG im Werk
   selbst (Einbettcode, später auch per API/MCP als Text). Deshalb ist die
   Bild-URL (Stufe 1) zurückgestellt.
7. **Kein neuer Code ohne Not.** Jede Stufe baut auf dem Schema auf; der
   Server bleibt Python-Standardbibliothek.

## Stufen

### Stufe 0: Spezifikation zum Lesen (kein Server)

- `https://machar.at/spec.html` (HTML) und `https://machar.at/llms.txt` (Klartext
  nach llmstxt.org): Schema wie oben, Satzbausteine in allen acht Sprachen,
  Beispiele, Regel zu `m`. Für Agenten, die Webseiten lesen können.
- `https://machar.at/schema/v1.json`: JSON-Schema der Angabe
  (`{idea, research, content, polish, details[], own_view}`) mit der
  Abbildung auf den Code.
- **Anweisungsblock zum Einfügen** (für jedes Chat-Werkzeug, Systemprompt,
  Custom Instructions, CLAUDE.md, AGENTS.md):

  Der Wortlaut steht an einer Stelle: `ANWEISUNG` und `ART` in `server/mcp.py`
  (von dort in `llms.txt`, `spec.html` und den MCP-Prompt).

Aufwand: eine statische Seite, eine Textdatei, eine JSON-Datei. Ausrollen mit
`deploy.sh`. Keine Last, kein Risiko.

### Gemeinsamer Kern (Voraussetzung für Stufe 1 bis 3)

Plakette und Satz gibt es heute nur in `app.js`. Eine Abschrift in Python liefe
auseinander, sobald sich Design oder Wörter ändern. Deshalb:

- `badge()` bekommt feste IDs (`opt.idPrefix` statt `Math.random()` für die
  ClipPaths), damit gleiche Angabe gleiche Bytes ergibt.
- `werkzeuge/spec-bauen.mjs` erzeugt zusätzlich **Bausteine**: je Sprache die
  SVG-Schnipsel der sechs Felder (Kürzel; Bereich × Stufe; spricht für mich) und
  die Satzwörter, als eingecheckte Datei `server/machart_daten.json`.
- Seit Vikunja 1397 setzt die Plakette keine Schrift des Rechners mehr: Die
  Buchstaben sind Pfade aus Atkinson Hyperlegible Next (`web/schrift.js`, gebaut
  von `werkzeuge/schrift-bauen.py`). Breiten stehen damit fest, und die
  Plakette sieht überall gleich aus.
- `server/kern.py`: `decode`, `encode`, `kanonisch`, `satz`, `plakette` aus
  den Bausteinen (etwa 30 Zeilen). Test: für alle 10 975 kanonischen Angaben je
  Sprache (87 800) Byte für Byte gleich `badge()`/`sentence()`.
- `setup_machart` installiert `kern.py` und die Bausteine mit; ein Test prüft,
  dass die Bausteine zum aktuellen `app.js` passen.

**Schlüssel überall englisch wie im JSON-Schema:** `idea`, `research`,
`content`, `polish`, `details`, `own_view`; Ausgaben `code`, `link`,
`sentence`, `markdown`, `meta`, `svg` (nur mit `svg=1`). Werte nur Ziffern 0–3, keine
Wort-Aliase (acht Sprachen mal Synonyme wären Pflege und Mehrdeutigkeit); eine
400-Antwort erklärt, was erlaubt ist.

### Stufe 2: JSON zum Abholen (zuerst)

    GET https://machar.at/api/v1?idea=0&research=3&content=3&polish=3&details=text&own_view=false&lang=de
                                                                (301 auf /api/v1/<code>?lang=de, seit 2026-12-18)
    GET https://machar.at/api/v1/v1-a0333-d1-m0?lang=en      (einen Code erklären)

Antwort mit `code` (kanonisch), `link`, `sentence`, `markdown`, `meta` und, seit
2026-12-21 nur mit `svg=1`, **`svg` als Text**: Der empfohlene Weg ist, die Plakette als Datei im Werk
abzulegen (`machart.svg` neben die README, relativ einbinden). Dann erfährt
unser Server nie etwas über Leser, und das Werk funktioniert offline.

- Nur Rechnung, kein DB-Zugriff. **GET zählt nie** (Crawler, Link-Vorschauen
  und Agenten rufen die Beispiel-URLs aus der Doku ab).
- Pfad mit `urlsplit` zerlegen; doppelte oder unbekannte Parameter: 400 mit
  Erklärung. Großzügig beim Code (Großbuchstaben, überzählige Bits),
  Antwort immer kanonisch.
- CORS `*` (auch auf Fehlerantworten), `OPTIONS`. `Cache-Control` per map:
  200 `public, max-age=86400`, 400 zehn Minuten, sonst `no-store`; nginx hält
  die Antworten im `proxy_cache` (Schlüssel `$request_uri`, seit 2026-12-18).
  Header per `map` im vhost, nie `add_header` in einer location (verdrängt
  HSTS und CSP des server-Blocks).
- `H.send()` bekommt Inhaltstyp und Zusatzköpfe.
- Der Generator bekommt „SVG herunterladen“ (Datei aus `badge()` im Browser).

### Stufe 3: MCP-Server

Ein entfernter MCP-Server unter `https://machar.at/mcp` (Streamable HTTP, nur
POST mit JSON-Antwort, ohne Anmeldung). Einbinden heißt: URL eintragen.

- **Vor dem Bau messen**, ob `llms.txt` plus Anweisungsblock (Stufe 0) nicht
  schon reicht. Praxistest 2026-12-18: das kleinste Modell baute nach
  `llms.txt` Code und Satz richtig.
- Eigener Zweig in `do_POST` **vor** der Herkunftsprüfung (MCP-Clients senden
  keinen oder einen fremden `Origin`), eigene Größengrenze (8 KB), nicht im
  Fehlerzähler. Jeder Origin ist erlaubt: zustandslos, ohne Anmeldung, nur
  Rechnung, DNS-Rebinding hat nichts zu holen (im Code begründen).
- Protokoll: `initialize` (Version des Clients zurückgeben, wenn unterstützt,
  sonst die neueste eigene; `instructions` als kurze
  Zusammenfassung), `notifications/*` → 202, `ping`, `tools/list`,
  `tools/call`, unbekannt → `-32601`. Keine Sitzung (`Mcp-Session-Id` nicht
  ausgeben), GET und DELETE → 405, Kopf `MCP-Protocol-Version` großzügig
  annehmen. Batches ablehnen. Vor dem Bau gegen die dann aktuelle
  Spezifikation prüfen (2025-03-26, 2025-06-18, 2025-11-25 bekannt).
  **Seit 2026-12-21 zusätzlich 2026-07-28** (ohne `initialize`: Version in
  `_meta`, Köpfe `Mcp-Method`/`Mcp-Name`, `server/discover`); beide Bauarten
  nebeneinander, ältere Clients merken nichts.
- **Ehrlichkeit (Grundsatz 5) steht in der Werkzeugbeschreibung** (in
  `instructions` seit 2026-12-21 nur kurz, sonst liest das Modell alles
  doppelt), denn das liest das Modell vor jedem Aufruf: **fragen, ob das Werk
  für den Menschen spricht** (`own_view`; ohne Ja oder ohne Gegenüber false); nur
  aufrufen, wenn der Mensch eine Angabe will; Stufen aus dem tatsächlichen
  Verlauf der Sitzung; nicht nach unten runden; Unbekanntes erfragen; Stufen
  mit Grund je Bereich zeigen und Korrekturen des Menschen zu Fakten
  übernehmen, die der Agent nicht kennen konnte. Die Gründe bleiben im Chat:
  Die Werkzeuge nehmen keinen Text des Werks an, unser Server erfährt nichts über
  das Werk. `machart_explain` nimmt seit Vikunja 1395 eine einzelne gefundene
  Angabe in jeder Form (Code, Link, Satz, Kurzform), höchstens 400 Zeichen.
- Werkzeuge `machart_statement` (Eingabe = JSON-Schema, `own_view` Pflicht
  ohne Vorgabe; `outputSchema`; nicht als `readOnly` gemeldet, weil der
  Wochenzähler mitläuft, seit 2026-12-21) und
  `machart_explain`. Ungültige Eingabe als Ergebnis mit `isError: true` und
  Erklärung, nicht als JSON-RPC-Fehler: nur so sieht das Modell die Meldung.
  Die Plakette als eingebettete Ressource `image/svg+xml`, seit 2026-12-21
  nur mit `svg: true` (16 KB, die das Modell sonst jedes Mal läse; in der
  JSON-API ebenso `svg=1`).
- CORS für Browser-Clients (MCP Inspector): `OPTIONS`, erlaubte Köpfe
  `content-type, mcp-protocol-version, mcp-method, mcp-name, mcp-session-id`.
- Tests je unterstützter Version; einmal echt mit dem MCP Inspector, in
  Claude.ai (eigener Connector) und Cursor; `machart-pruefen.py --live` ruft
  `initialize` auf.

### Stufe 1: Plakette als Bild-URL (zurückgestellt, Grundsatz 6)

Nur falls je eine Plattform kein eingebettetes SVG und keine Datei erlaubt.
Dann gilt:

    https://machar.at/p/de/v1-a0333-d1-m0.svg

**Datenschutz-Risiko, deshalb zuletzt:** Eine eingebundene Bild-URL wird bei
jedem Seitenaufruf abgerufen: Leser-IP, die Angabe, die Herkunftsseite. Das
widerspricht heute wörtlich `rechtliches.html` („wer welche Plakette ansieht,
erfährt er nicht“), und wer die Grafik einbindet, gibt Leser-IPs an uns weiter
(wie bei Google Fonts, LG München I 2022). Deshalb:

- Doku empfiehlt zuerst die Datei im Werk (Stufe 2). `/p/` nur für Plattformen
  mit Bild-Proxy (GitHub, GitLab), mit Hinweis für Einbettende.
- `rechtliches.html` vorher neu fassen (de, en): was `/p/` verarbeitet, kein
  Log, Rechtsgrundlage.
- nginx entfernt für `/p/`, `/api/`, `/mcp` Referer, Cookie und
  Accept-Language, bevor die Anfrage den Dienst erreicht.
- Sprache im Pfad, Pflicht (kein `Accept-Language`: der Cache wäre wertlos
  oder jeder bekäme die Sprache des ersten Abrufers; die Plakette soll in der
  Sprache des Werks sein). Nur die kanonische Form per Regex in nginx, sonst
  301 auf die kanonische bzw. 404, ohne den Dienst zu wecken.
- nginx-Cache mit Schlüssel aus Sprache und Code (ohne Query), `max_size`;
  `Cache-Control: public, max-age=86400, stale-while-revalidate=604800`, nicht
  `immutable` (`v1` versioniert das Schema, nicht das Aussehen).
- Eigene zustandslose Unit (`DynamicUser`, `PrivateNetwork`, kein
  `StateDirectory`): Bilder zählen nie und brauchen nichts vom Kontaktdienst.
- Bremse nur auf Cache-Fehltreffer oder sehr großzügig: GitHub camo ruft aus
  wenigen IPs für alle Leser ab.
- **Kein PNG-Endpunkt** (librsvg, Schriften, fontconfig im Sandkasten,
  Tracking-Pixel in E-Mails); PNG lädt man im Generator herunter.
- **Kein `og:image` daraus**: Netzwerke zeigen kein SVG, 404×62 ist zu klein,
  und `zeige.html#…` verrät dem Crawler den Code nicht. Das Vorschaubild
  (Vikunja 1361) braucht einen eigenen Entwurf.

### Stufe 4: Angabe maschinenlesbar im Werk

Damit nicht nur Menschen die Angabe finden, sondern auch Programme (Crawler,
Bibliotheken, Redaktionssysteme):

| Wo | Form |
|---|---|
| HTML-Seite | `<meta name="machart" content="v1-a0333-d1-m0">` und `<link rel="machart" href="https://machar.at/zeige.html#v1-…">` |
| Git-Commit | Trailer `Machart: v1-a0333-d1-m0` (wie `Co-authored-by`) |
| Markdown/README | Bild-Link aus Stufe 1 |
| Dateien (Bilder, PDF) | XMP-Feld bzw. PDF-Metadaten `machart` (später; C2PA beobachten) |
| HTTP-Antwort | Kopf `Machart: v1-…` (für APIs, die KI-Text ausliefern) |

Das kostet uns nichts außer Dokumentation auf der Spezifikationsseite.

## Zählen

Entschieden: Schnittstellen zählen wie ein Kopieren, Bilder nie. Nach dem
Review genauer:

- **Nur MCP `tools/call` zählt** (als `out` = `mcp`). GET auf `/api/v1` zählt
  nie (siehe Stufe 2); falls die API zählen soll, dann nur ein ausdrückliches
  `POST /api/v1`.
- Agenten rufen das Werkzeug oft mehrmals je Werk auf (Entwurf, Korrektur),
  und ohne Origin-Prüfung kann jeder per curl zählen lassen. Die Statistik
  weist Schnittstellen deshalb getrennt aus („über Schnittstellen erstellt,
  nicht gleichbedeutend mit veröffentlicht“), und `kombi` zählt sie nicht mit.
- Neue Ausgabeart heißt: `OUTS` in `server.py`, `outs` in allen acht
  Sprachen, `statistik.js`; `lang` eines MCP-Aufrufs = Pflichtfeld oder `en`.

## Last und Missbrauch

- Alles ist reine Rechnung auf wenigen Byte Eingabe.
- `/mcp` und `/api/` bekommen eigene `limit_req`-Zonen mit deutlich höherer
  Rate (`/api/` 300/min, burst 100; `/mcp` 120/min, burst 60, weil Angaben dort
  zählen), dazu höchstens 8 Verbindungen zum Dienst für beide zusammen
  (`upstream` mit `max_conns`, seit 2026-12-18): Aufrufe aus Claude.ai oder
  ChatGPT kommen aus wenigen IPs der Anbieter, für alle Nutzer gemeinsam. Der
  Schutz liegt in der billigen Rechnung und im Zwischenspeicher für `/api/`.
- Bilder: siehe Stufe 1 (kanonische Codes, Cache ohne Query, `max_size`).
- `machart-pruefen.py` wächst mit: kein Referer an den Dienst, Cache-Schlüssel
  ohne `$args`, `Cache-Control` per map, `/mcp` ohne Origin-Pflicht; live:
  SVG-Bytes gleich dem Prüfwert, ungültiger Code 404, `initialize` 200.

## Empfehlung (nach Hex Hex 2026-12-18)

1. **Gemeinsamer Kern** (feste IDs, Bausteine, `kern.py`, Test über alle Angaben).
2. **Stufe 2** (JSON mit SVG als Text, GET zählt nie) und „SVG herunterladen“
   im Generator. Verrät nichts über Leser.
3. **Stufe 3** (MCP), nach der Messung, ob Stufe 0 nicht reicht.
4. **Stufe 1** (Bild-URL) zurückgestellt (Grundsatz 6). Kein PNG, kein `og:image`.

## Entschieden (2026-12-18)

- **Umfang jetzt:** Stufe 0 und 4. Gebaut: `web/llms.txt`, `web/schema/v1.json`,
  `web/spec.html`, alle drei aus `werkzeuge/spec-bauen.mjs` (liest die Wörter
  aus `app.js` und prüft gegen dessen `sentence()`/`encode()`). Verlinkt im
  Fuß des Generators.
- **Zählen:** später API- und MCP-Aufrufe wie ein Kopieren (eigene Ausgabeart),
  Bildabrufe nie.
- **Name im Werk:** `machart` (Meta-Name, Git-Trailer, HTTP-Kopf).

## Entschieden (Betreiber, 2026-12-18, nach Hex Hex)

- **Stufe 2 und 3 werden gebaut**, in der Reihenfolge der Empfehlung: Kern,
  JSON-Endpunkt, MCP. Stufe 1 (Bild-URL) bleibt zurückgestellt.
- **Generator bekommt „SVG herunterladen“** (Knopf „SVG-Datei“, Datei `machart-<code>.svg` fürs Werk; gebaut 2026-12-18).
