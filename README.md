# Machart

Eine Plakette, die angibt, wie KI an einem Werk beteiligt war: vier Bereiche
(Idee, Recherche, Inhalt, Schliff) mit je vier Stufen, dazu, ob der Inhalt für einen spricht.
Live: https://machar.at (bis 2026-12-18 machart.example.org, leitet dauerhaft um)

| Ordner/Datei | Inhalt |
|---|---|
| `web/` | die Seite (statisch, ohne Dritte; `app.js` mit Übersetzungen in acht Sprachen); `zeige.html` erklärt eine Angabe (`#<code>` oder `#lesen=<Satz/Kurzform>`) und bietet das Lesezeichen „Machart finden“ (`finder()` in `zeige.js`) |
| `werkzeuge/spec-bauen.mjs` | baut `web/llms.txt`, `web/schema/v1.json`, `web/spec.html` (Menü „Erklärung“: was Machart ist, dann die Technik; Text und Aufbau in `werkzeuge/erklaerseite.mjs`) aus den Wörtern in `app.js`; nach jeder Änderung an `T` laufen lassen; setzt danach die festen Texte ein (`texte-einsetzen.mjs`) |
| `server/` | Zähler, Kontaktformular, JSON-API und MCP (`server.py`, `kern.py`, `schnittstelle.py`, `mcp.py`), `test_server.py` |
| `werkzeuge/schrift-bauen.py` | baut `web/schrift.js`: die Buchstaben der Plakette als Pfade aus Atkinson Hyperlegible Next (`werkzeuge/schrift/`, OFL), nur die Zeichen, die die Plakette braucht, mit Kerning; nach jeder Änderung an den Wörtern der Plakette in `T` (`ki`, `cats`, `resp`), danach `kern-bauen.py` |
| `werkzeuge/messpunkte-bauen.py` | sucht in Chromium die Messpunkte, mit denen `web/bild.js` (`pixelLesen`) eine unveränderte PNG-Datei der Plakette zurückliest, prüft sie an allen Angaben in allen Sprachen und schreibt sie in `web/bild.js` und öffentlich in `web/messpunkte.json` (für `api/v1/explain?pixels=`, gegen `kern.pixel_lesen` geprüft); danach `kern-bauen.py` (der Server liest die Punkte aus `machart_daten.json`) und dotfiles `setup-server.sh machart`; nach Änderungen am Aussehen der Plakette, an der Schrift oder an `pngBlob`; `deploy.sh` prüft per `--schnell`, ob sie noch passen |
| `werkzeuge/kern-bauen.py` | baut `server/machart_daten.json` aus `web/app.js` (nach jeder Änderung an `app.js`) |
| `werkzeuge/texte-einsetzen.mjs` | schreibt die deutschen Texte, Kopf mit Menü und Seitentitel aus `app.js` fest in `web/*.html` (lesbar ohne JavaScript); nach jeder Änderung an `T` (spec-bauen.mjs ruft es selbst auf); `deploy.sh` prüft das; Lader gemeinsam mit spec-bauen in `app-laden.mjs` |
| `werkzeuge/ausgabe-bauen.py` | baut die Ausgabe für `deploy.sh`: Namen mit Prüfsumme, Skripte verkleinert (`esbuild`) mit Source Map (Original samt Kommentaren, nur für die Entwicklertools), `.gz`, ohne `archiv/`; dazu in `en/` die englische Fassung aller Seiten (`texte-einsetzen.mjs --englisch`), die nginx unter derselben Adresse an alle Browser liefert, die nicht Deutsch wollen; `test_ausgabe_bauen.py` |
| `werkzeuge/vorschau-bauen.py` | baut `web/vorschau.png` (Vorschaubild beim Teilen: „know your human“, rotes Logo, machar.at; bewusst ohne Plakette) in Chromium; nach Änderungen an Logo, Schrift oder Text |
| `werkzeuge/barrierefrei-pruefen.py` | prüft die gebaute Seite auf Barrierefreiheit: axe-core (WCAG 2.2 AA) auf allen Seiten hell/dunkel, de/en, dazu Titel, h1, `lang`, 320 px, sichtbarer Fokus, Namen der Plaketten-Links, die Seiten ohne JavaScript, die 404-Seite und ob mit JavaScript ein fester deutscher Text stehen bleibt; axe-core per `npm pack axe-core` holen |
| `werkzeuge/test_sql.py` | führt `web/schema/v1-{postgresql,sqlite,mysql}.sql` an echten Datenbanken aus (SQLite, PostgreSQL und MariaDB als Wegwerf-Instanz über einen Unix-Socket): berechneter Code = `kern.encode` für alle Angaben, Ungültiges wird abgewiesen |
| `werkzeuge/test_xml.py` | prüft XML und JSON-LD aus `api/v1` für alle Angaben in allen Sprachen gegen `web/schema/v1.xsd` und gegen die Angabe; braucht python-lxml |
| `deploy.sh` | baut die Ausgabe und schiebt sie nach machar.at (Server-Setup: dotfiles, `setup-server.sh machart`) |
| `konzept.md`, `recherche.md` | Konzept und Recherche zu bestehenden Ansätzen |
| `REVIEW-BACKLOG.md` | was für den Server-Dienst noch aussteht |

Tests: `python3 server/test_server.py`, `python3 werkzeuge/test_ausgabe_bauen.py`. Schwesterprojekt: Fäden.

## Lizenz

- **Code** (`web/*.js`, `web/*.html`, `web/style.css`, `server/`, Skripte):
  [GNU AGPL-3.0](LICENSE). Wer ihn ändert und als Dienst betreibt, muss die
  Änderungen offenlegen.
- **Plakette und Vokabular** (Gestaltung, Bereiche, Stufen, Symbole, Texte der
  Seite) und die **Spezifikation** (`web/llms.txt`, `web/spec.html`, `web/schema/`
  mit JSON-Schema, XML-Schema und SQL, `web/messpunkte.json`): [CC BY 4.0](LICENSE-CC-BY-4.0). Frei nutzbar und nachbaubar mit
  Namensnennung: „Machart (machar.at)“.
- **Fremde Teile** behalten ihre Lizenz: QR-Bibliothek von Kazuhiko Arase (MIT,
  `web/vendor/LICENSE`), Symbole von Lucide (ISC, `web/vendor/LICENSE-lucide`),
  Buchstaben der Plakette aus Atkinson Hyperlegible Next (SIL OFL 1.1,
  `web/vendor/LICENSE-atkinson-hyperlegible-next`).
- Der Name „Machart“ ist nicht mitlizenziert.
