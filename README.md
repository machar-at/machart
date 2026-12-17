# Machart

Eine Plakette, die angibt, wie KI an einem Werk beteiligt war: vier Bereiche
(Idee, Recherche, Inhalt, Schliff) mit je vier Stufen, dazu die eigene Sicht.
Live: https://machart.example.org

| Ordner/Datei | Inhalt |
|---|---|
| `web/` | die Seite (statisch, ohne Dritte; `app.js` mit Übersetzungen in acht Sprachen) |
| `server/` | Zähler und Kontaktformular (noch nicht in Betrieb), `test_server.py` |
| `deploy.sh` | schiebt `web/` nach machart.example.org (Server-Setup: dotfiles, `setup-server.sh machart`) |
| `konzept.md`, `recherche.md` | Konzept und Recherche zu bestehenden Ansätzen |
| `REVIEW-BACKLOG.md` | was für den Server-Dienst noch aussteht |

Tests: `python3 server/test_server.py`. Schwesterprojekt: Fäden.
