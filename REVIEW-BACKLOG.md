# Review-Backlog

Stand 2026-12-18. Betrieb und Prüfskript: dotfiles `docs/dienste/machart.md`,
`skripte/machart-pruefen.py`. Weitere offene Aufgaben stehen in Vikunja
(Projekt „Projekte“, „Machart: …“).

## Erledigt (Stufe „Backend“)

- **Herkunft prüfen:** `Origin` muss `https://machar.at` sein (oder die
  frühere Adresse `https://machart.example.org`, die nur noch umleitet).
  Referrer-Policy `same-origin` statt `no-referrer` (sonst schicken Browser
  `Origin: null`). Erledigt 2026-12-17, zweite Adresse 2026-12-18.
- **Ratenbremse im nginx** je Quelle (`limit_req`, nur im RAM), Body-Größe und
  Timeouts im Proxy, `error_log … crit` (niedrigere Stufen enthalten IPs).
  Erledigt 2026-12-17.
- **Begrenzte Nebenläufigkeit** (Semaphore, 16), eigener User, Socket-Aktivierung,
  `StateDirectory` 0700. Erledigt 2026-12-17; **DB 0600** per `UMask=0077`
  2026-12-18.
- **Statistik statisch:** der Timer schreibt `stats.json`/`wochen.json`, nur
  abgeschlossene Wochen; der Dienst rechnet sie nicht mehr je Abruf.
  Erledigt 2026-12-17 (Zwischenspeicher), statisch seit 2026-12-18.
- **Statistikseite zeigt den Stand** („Stand: KW …“ aus `wochen.json`):
  Besucher sähen, wenn der Timer hängt. Offen (braucht Texte in acht
  Sprachen in `app.js`, dann `kern-bauen.py`); bis dahin meldet es
  `machart-pruefen.py --live`.
- **Fehlerzähler ohne IP:** abgewiesene POSTs je Woche und Grund, nur für den
  Betreiber (`server.py --fehler`), nicht in `stats.json`. Erledigt 2026-12-18.
- **Prüfskript:** dotfiles `skripte/machart-pruefen.py` (lokal, `--live`).
  Erledigt 2026-12-18.
- **Datenschutzhinweis:** kurzzeitige IP-Verarbeitung im RAM für die
  Ratenbremse steht auf `rechtliches.html` (de und en). Erledigt 2026-12-18.

## Entscheidungen für den Dienst (2026-12-17)

- **Bot-Schutz: Cloudflare Turnstile wie example.com** (Wahl des Betreibers). Das
  Widget kennt machar.at und machart.example.org; CSP erlaubt
  `https://challenges.cloudflare.com` nur auf `/kontakt.html`; Datenschutztext
  zu Cloudflare steht; ein Turnstile-Ausfall kostet keine Nachricht.
- **Push über ntfy** wie example.com, erst speichern, dann pushen, Fehler ins
  Journal.
- **Reihenfolge:** erst statisch live, dann der Dienst (Zähler + Kontakt) mit
  eigenem User, Setup-Funktion, Prüfskript und eigenen Fidibus-Runden.
