# Review-Backlog

Zurückgestellt bis Zähler und Kontaktformular als Dienst auf dem Server laufen
(Stufe „Backend“, siehe dotfiles `docs/dienste/machart.md`):

- **Herkunft prüfen:** `Origin` muss `https://machar.at` sein, bei
  `/kontakt` zusätzlich `Content-Type: application/json`. Dafür Referrer-Policy
  `same-origin` statt `no-referrer` (sonst schicken Browser `Origin: null`).
- **Ratenbremse im nginx** je Quelle (`limit_req`, nur im RAM), Body-Größe und
  Timeouts im Proxy, `error_log … crit` (niedrigere Stufen enthalten IPs).
- **Begrenzte Nebenläufigkeit** im Server (Semaphore), Dienst mit eigenem User,
  Socket-Aktivierung, `StateDirectory`, DB 0600.
- **Statistik zwischenspeichern** (5–60 min), damit einzelne Zählungen nicht
  als Sprung sichtbar werden und die DB nicht bei jedem Abruf gefragt wird.
- **Fehlerzähler ohne IP** (ungültige Zählungen, Tageslimit erreicht) für den
  Betreiber.
- Datenschutzhinweis: kurzzeitige IP-Verarbeitung im RAM für die Ratenbremse
  erwähnen.

## Entscheidungen für den Dienst (2026-12-17)

- **Bot-Schutz: Cloudflare Turnstile wie example.com** (Wahl des Betreibers). Folgen:
  Betreiber schaltet machar.at (früher machart.example.org) im Turnstile-Widget frei; CSP um
  `https://challenges.cloudflare.com` (script-src, frame-src) erweitern;
  Datenschutztext: „lädt für das Formular ein Skript von Cloudflare,
  Cloudflare sieht dabei die IP-Adresse“; Turnstile-Ausfall darf keine
  Nachricht kosten (Muster `verify_turnstile` in ein anderer Kontaktdienst).
- **Push über ntfy** wie example.com, erst speichern, dann pushen, Fehler ins
  Journal.
- **Reihenfolge:** erst statisch live, dann der Dienst (Zähler + Kontakt) mit
  eigenem User, Setup-Funktion, Prüfskript und eigenen Fidibus-Runden.
