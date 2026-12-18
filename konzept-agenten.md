# Machart für Agenten und Schnittstellen (Entwurf, Vikunja 1364)

Stand 2026-12-18. Ziel: Jeder KI-Agent und jede automatische Schnittstelle soll
ein Werk mit einer Machart-Angabe versehen können, so leichtgewichtig wie
möglich: ohne Konto, ohne Schlüssel, ohne Installation, ohne dass wir dabei
etwas über das Werk oder die Person erfahren.

## Ausgangslage: Die Angabe ist schon ein Code

Eine Angabe passt in einen kurzen Code, und die Erklärseite liest ihn aus dem
Teil hinter `#` (den der Browser nie an den Server schickt):

    https://machar.at/zeige.html#v3-c0333-k1-p1

| Teil | Bedeutung |
|---|---|
| `v3` | Version des Schemas |
| `c` + 4 Ziffern | Stufe je Bereich in der Reihenfolge Idee, Recherche, Inhalt, Schliff: `0` selbst, `1` mit KI besprochen, `2` gemeinsam mit KI, `3` von KI |
| `k` + Hex | Unterpunkte als Bits: 1 Text, 2 Bilder, 4 Code, 8 Ton (gehören zu Inhalt), 16 Übersetzung (gehört zu Schliff); nur gültig, wenn der Bereich nicht 0 ist |
| `p` + 0/1 | Eigene Sicht: `1` „gibt meine eigene Sicht wieder“, `0` „nicht von mir durchgesehen“ |
| `-f0`…`-f5` (optional) | hebt ein Feld der Erklärseite hervor |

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
3. **Die eigene Sicht gehört dem Menschen.** Ein Agent darf `p1` („gibt meine
   eigene Sicht wieder“) nur setzen, wenn ein Mensch es ausdrücklich bestätigt
   hat. Ohne Bestätigung ist `p0` Pflicht. Das steht in der Spezifikation, in
   der Werkzeugbeschreibung des MCP-Servers und in jedem Beispiel.
4. **Ehrlich zählen oder gar nicht.** Siehe „Zählen“ unten.
5. **Kein neuer Code ohne Not.** Jede Stufe baut auf dem Schema auf; der
   Server bleibt Python-Standardbibliothek.

## Stufen

### Stufe 0: Spezifikation zum Lesen (kein Server)

- `https://machar.at/spec.html` (HTML) und `https://machar.at/llms.txt` (Klartext
  nach llmstxt.org): Schema wie oben, Satzbausteine in allen acht Sprachen,
  Beispiele, Regel zu `p`. Für Agenten, die Webseiten lesen können.
- `https://machar.at/schema/v3.json`: JSON-Schema der Angabe
  (`{idea, research, content, polish, details[], own_view}`) mit der
  Abbildung auf den Code.
- **Anweisungsblock zum Einfügen** (für jedes Chat-Werkzeug, Systemprompt,
  Custom Instructions, CLAUDE.md, AGENTS.md):

  > Wenn du an einem Werk mitarbeitest, das veröffentlicht wird, schlage am
  > Ende eine Machart-Angabe vor. Schätze je Bereich (Idee, Recherche, Inhalt,
  > Schliff) die Stufe 0–3 ein und baue den Link
  > `https://machar.at/zeige.html#v3-c<I><R><N><S>-k<Hex>-p0` nach
  > https://machar.at/llms.txt. Setze p1 nur, wenn ich bestätige, dass das
  > Werk meine eigene Sicht wiedergibt. Gib Link und Satz aus.

Aufwand: eine statische Seite, eine Textdatei, eine JSON-Datei. Ausrollen mit
`deploy.sh`. Keine Last, kein Risiko.

### Stufe 1: Plakette ohne JavaScript

    https://machar.at/p/v3-c0333-k1-p1.svg          (Sprache aus Accept-Language, sonst en)
    https://machar.at/p/v3-c0333-k1-p1.svg?lang=de
    https://machar.at/p/v3-c0333-k1-p1.png?lang=de  (für E-Mail, PDF, Office)

Damit funktioniert die Plakette überall, wo man ein Bild per URL einbindet:

    [![Machart: Recherche, Inhalt, Schliff von KI](https://machar.at/p/v3-c0333-k1-p0.svg)](https://machar.at/zeige.html#v3-c0333-k1-p0)

- Der Code steht hier im **Pfad**, nicht hinter `#`: Ein Bild-Abruf kann den
  Hash nicht mitschicken. Der Server sieht also die Angabe (nicht das Werk).
  Das muss auf `rechtliches.html`.
- Erzeugung: `badge()` aus `app.js` nach Python übertragen (SVG ist Text).
  Textbreiten kennt der Server nicht wie der Browser; die Beschriftungen
  bekommen `textLength`, damit sie sicher passen.
- PNG ohne Bibliotheken ist mit der Standardbibliothek mühsam. Alternative:
  alle Kombinationen als PNG vorab bauen (4⁴ × 32 Unterpunkte × 2 × 8 Sprachen
  ≈ 130 000 Dateien, zu viel) oder **PNG erst in Stufe 1b** mit `rsvg-convert`
  (Paket `librsvg`) im Dienst, Ergebnis im nginx-Cache.
- Nebeneffekt: dasselbe Bild taugt als Vorschaubild (`og:image`) für geteilte
  Links (Vikunja 1361).
- `Cache-Control: public, max-age=31536000, immutable`: Ein Code ändert sich nie.

### Stufe 2: JSON zum Abholen

Für Skripte, CI-Pipelines und Agenten, die lieber eine fertige Antwort nehmen
als das Schema zu lernen:

    GET https://machar.at/api/v3?idee=0&recherche=3&inhalt=3&schliff=3&unterpunkte=text&eigene_sicht=0&lang=de

    {
      "code": "v3-c0333-k1-p0",
      "link": "https://machar.at/zeige.html#v3-c0333-k1-p0",
      "bild": "https://machar.at/p/v3-c0333-k1-p0.svg?lang=de",
      "satz": "Recherche: von KI; Inhalt: von KI (Text); Schliff: von KI; Idee: selbst. Nicht von mir durchgesehen.",
      "markdown": "[![…](…svg)](…link)",
      "html": "<a href=\"…\"><img src=\"…\" width=\"404\" height=\"62\" alt=\"…\"></a>",
      "meta": "<meta name=\"machart\" content=\"v3-c0333-k1-p0\">"
    }

- Auch umgekehrt: `GET /api/v3/v3-c0333-k1-p0?lang=en` erklärt einen Code
  (für Leser, Crawler, Browser-Erweiterungen).
- Parameter akzeptieren Ziffern oder Wörter (`von-ki`, `gemeinsam`, `by-ai`).
- CORS `*`, nur GET, keine Cookies. Fehlerhafte Eingabe: 400 mit klarer
  Meldung, die sagt, was erlaubt ist (Agenten lernen aus Fehlern).
- Rein rechnerisch, kein DB-Zugriff (außer dem optionalen Zählen).

### Stufe 3: MCP-Server

Ein entfernter MCP-Server unter `https://machar.at/mcp` (Streamable HTTP,
JSON-RPC über POST, ohne Anmeldung). Einbinden heißt: URL in Claude, ChatGPT,
Cursor usw. eintragen, nichts installieren.

- Werkzeug `machart_angabe` mit den Feldern aus dem JSON-Schema; Rückgabe wie
  Stufe 2. Die Beschreibung des Werkzeugs enthält die Regel zu `eigene_sicht`
  („nur true, wenn der Mensch es bestätigt hat“) und kurze Hinweise, wie man
  die Stufen einschätzt.
- Werkzeug `machart_erklaeren(code, lang)` für den Rückweg.
- Ressource `machart://spec` mit dem Text aus Stufe 0.
- Umsetzung: ein dünner Aufsatz auf Stufe 2 im selben Dienst. MCP über HTTP ist
  JSON-RPC; `initialize`, `tools/list`, `tools/call` reichen. Kein SDK nötig.
- Alternative ohne eigenen Endpunkt: **Skill/Prompt-Paket** (SKILL.md für
  Claude, eine Anleitung für GPTs) mit dem Anweisungsblock aus Stufe 0. Läuft
  ganz ohne unseren Server.

### Stufe 4: Angabe maschinenlesbar im Werk

Damit nicht nur Menschen die Angabe finden, sondern auch Programme (Crawler,
Bibliotheken, Redaktionssysteme):

| Wo | Form |
|---|---|
| HTML-Seite | `<meta name="machart" content="v3-c0333-k1-p0">` und `<link rel="machart" href="https://machar.at/zeige.html#v3-…">` |
| Git-Commit | Trailer `Machart: v3-c0333-k1-p0` (wie `Co-authored-by`) |
| Markdown/README | Bild-Link aus Stufe 1 |
| Dateien (Bilder, PDF) | XMP-Feld bzw. PDF-Metadaten `machart` (später; C2PA beobachten) |
| HTTP-Antwort | Kopf `Machart: v3-…` (für APIs, die KI-Text ausliefern) |

Das kostet uns nichts außer Dokumentation auf der Spezifikationsseite.

## Zählen

Heute zählt die Seite anonym, welche Angabe kopiert wurde (Summen je Woche).
Für Schnittstellen gibt es drei Möglichkeiten:

1. **Gar nicht zählen.** Einfach, aber die Statistik zeigt dann nur Menschen am
   Generator.
2. **Mit eigener Ausgabeart zählen** (`out` = `api`, `svg`, `mcp`), genauso
   anonym wie heute. Ein Bild, das auf einer viel besuchten Seite eingebunden
   ist, würde dann bei jedem Seitenaufruf zählen: falsch. Also nur `api` und
   `mcp` zählen, Bildabrufe nie.
3. Zählen per Opt-in-Parameter (`?zaehlen=1`).

Vorschlag: **2, ohne Bildabrufe.** Ein API- oder MCP-Aufruf entspricht einem
Kopieren am Generator.

## Last und Missbrauch

- Alles ist reine Rechnung auf wenigen Byte Eingabe. nginx-Cache vor `/p/` und
  `/api/` (Schlüssel = URL), lange `max-age`; der Dienst sieht jede Angabe nur
  einmal je Sprache.
- Eigene `limit_req`-Zone für `/api/` und `/mcp` (großzügiger als `/zaehle`),
  IPv6 je /64 wie gehabt.
- Bilder sind in der Zahl begrenzt (endlich viele Codes × 8 Sprachen), ein
  Angreifer kann den Cache nicht unbegrenzt füllen.

## Empfehlung

1. **Jetzt:** Stufe 0 (Spezifikation, llms.txt, JSON-Schema, Anweisungsblock)
   und Stufe 4 als Dokumentation. Kein Server-Code, sofort nützlich.
2. **Danach:** Stufe 1 (SVG) zusammen mit dem Vorschaubild aus 1361, dann
   Stufe 2 (JSON). Beide teilen sich die Python-Fassung von `badge()` und
   `sentence()`.
3. **Zuletzt:** Stufe 3 (MCP) als dünner Aufsatz; vorher prüfen, ob das
   Skill-Paket aus Stufe 0 schon reicht.

## Entschieden (2026-12-18)

- **Umfang jetzt:** Stufe 0 und 4. Gebaut: `web/llms.txt`, `web/schema/v3.json`,
  `web/spec.html`, alle drei aus `werkzeuge/spec-bauen.mjs` (liest die Wörter
  aus `app.js` und prüft gegen dessen `sentence()`/`encode()`). Verlinkt im
  Fuß des Generators.
- **Zählen:** später API- und MCP-Aufrufe wie ein Kopieren (eigene Ausgabeart),
  Bildabrufe nie.
- **Name im Werk:** `machart` (Meta-Name, Git-Trailer, HTTP-Kopf).

## Offene Fragen (für Betreiber)

- Pfade: `/spec`, `/api/v3`, `/p/…`, `/mcp` so, oder lieber alles unter
  `/api/`?
- PNG gleich mit (Paket `librsvg` auf sol) oder erst SVG?
- Soll der MCP-Server eigene Hinweise geben, wie man die Stufen einschätzt
  (der Agent beurteilt seine eigene Mitarbeit), oder nur das Schema?
