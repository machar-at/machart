#!/usr/bin/env python3
"""Server für Machart: anonymer Zähler und Kontaktformular.

Zähler: nimmt POST /zaehle mit {"v":3,"c":[0-3,0-3,0-3,0-3],"k":0-31,"p":0|1,"lang":...,"out":...}
an und erhöht Zähler je Kalenderwoche. Speichert keine IP-Adresse, keinen
Zeitpunkt genauer als die Woche, keinen Freitext. GET /stats.json gibt die
Summen der letzten 52 Wochen aus, GET /wochen.json die letzten 26 Wochen
(Wochen ohne Zählung mit 0).

Kontakt: nimmt POST /kontakt mit {"name","mail","msg","website","sec"} an.
"website" ist eine Falle für Bots und muss leer sein, "sec" (Sekunden bis zum
Absenden) mindestens 3. Gespeichert werden Tag, Name, E-Mail, Nachricht, keine
IP-Adresse; nach 90 Tagen wird gelöscht (beim Start, täglich und beim Lesen).
Höchstens 50 Nachrichten am Tag.
Lesen:   python3 server.py --db DATEI --nachrichten
Löschen: python3 server.py --db DATEI --loeschen ID

Nur Python-Standardbibliothek. Start: python3 server.py --port 8787 --db machart.sqlite
Hinter einem Reverse-Proxy betreiben, dessen Zugriffslog für diese Pfade aus ist.
Fehler gehen ohne IP-Adressen nach stderr (Journal).
"""
import argparse
import datetime
import json
import re
import sqlite3
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OUTS = {"satz", "link", "plakette", "qr"}
LANGS = {"de", "en", "fr", "it", "es", "pt", "nl", "pl"}
KEEP_DAYS = 90
MAX_PER_DAY = 50
KINDS = 5  # Unterpunkte: Text, Bilder, Code, Ton, Übersetzung
CATS = 4
MAX_BODY = {"/zaehle": 512, "/kontakt": 16384}
# Steuerzeichen außer Tab/Zeilenumbruch und Bidi-Steuerung (täuscht die Anzeige im Terminal)
STEUERZEICHEN = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")
EINZEILIG = re.compile(r"[\t\n\r]")
lock = threading.Lock()
_zuletzt_geloescht = None


def week(tag=None):
    y, w, _ = (tag or datetime.date.today()).isocalendar()
    return f"{y}-W{w:02d}"


def is_int(x, lo, hi):
    """Echte Ganzzahl im Bereich; bool und float zählen nicht."""
    return type(x) is int and lo <= x <= hi


def valid(d):
    if not isinstance(d, dict):
        return False
    c = d.get("c")
    return (d.get("v") == 3 and type(c) is list and len(c) == CATS
            and all(is_int(x, 0, 3) for x in c)
            and is_int(d.get("k"), 0, (1 << KINDS) - 1)
            and is_int(d.get("p"), 0, 1)
            and type(d.get("lang")) is str and d["lang"] in LANGS
            and type(d.get("out")) is str and d["out"] in OUTS)


def setup(db):
    db.execute("PRAGMA secure_delete = ON")  # gelöschte Nachrichten wirklich überschreiben
    db.execute("CREATE TABLE IF NOT EXISTS z (woche TEXT, feld TEXT, wert TEXT, n INTEGER, "
               "PRIMARY KEY (woche, feld, wert))")
    db.execute("CREATE TABLE IF NOT EXISTS nachricht (id INTEGER PRIMARY KEY, tag TEXT, name TEXT, mail TEXT, text TEXT)")
    db.commit()


def contact_ok(d):
    """(name, mail, msg) oder None. Steuerzeichen außer Zeilenumbruch und Tab fliegen raus."""
    if not isinstance(d, dict) or d.get("website") or not is_int(d.get("sec"), 3, 10**9):
        return None
    roh = [d.get(k) or "" for k in ("name", "mail", "msg")]
    if any(type(x) is not str for x in roh):
        return None
    name, mail, msg = (STEUERZEICHEN.sub("", x).strip() for x in roh)
    name, mail = EINZEILIG.sub("", name), EINZEILIG.sub("", mail)
    if not 0 < len(msg) <= 3000 or len(name) > 100 or len(mail) > 200:
        return None
    if mail and ("@" not in mail or " " in mail):
        return None
    return name, mail, msg


def purge(db, today=None):
    """Nachrichten älter als KEEP_DAYS löschen (höchstens einmal am Tag, außer beim Start)."""
    global _zuletzt_geloescht
    today = today or datetime.date.today()
    with lock, db:
        db.execute("DELETE FROM nachricht WHERE tag < ?", ((today - datetime.timedelta(days=KEEP_DAYS)).isoformat(),))
    _zuletzt_geloescht = today


def purge_daily(db):
    if _zuletzt_geloescht != datetime.date.today():
        purge(db)


def store_contact(db, c):
    purge_daily(db)
    today = datetime.date.today().isoformat()
    with lock:
        n = db.execute("SELECT COUNT(*) FROM nachricht WHERE tag = ?", (today,)).fetchone()[0]
        if n >= MAX_PER_DAY:
            return False
        with db:  # bestätigt oder rollt zurück, nie halb offen auf der gemeinsamen Verbindung
            db.execute("INSERT INTO nachricht (tag, name, mail, text) VALUES (?,?,?,?)", (today, *c))
    return True


def bump(db, d):
    rows = [("n", "")] + [(f"c{i}", str(v)) for i, v in enumerate(d["c"])]
    rows += [("p", str(d["p"])), ("lang", d["lang"]), ("out", d["out"]),
             ("kombi", "".join(map(str, d["c"])) + f'-{d["p"]}')]
    rows += [("sub", str(i)) for i in range(KINDS) if d["k"] >> i & 1]
    w = week()
    with lock, db:
        db.executemany("INSERT INTO z VALUES (?,?,?,1) ON CONFLICT(woche, feld, wert) DO UPDATE SET n = n + 1",
                       [(w, f, v) for f, v in rows])


def stats(db, min_kombi=5):
    seit = week(datetime.date.today() - datetime.timedelta(weeks=52))
    with lock:
        zeilen = db.execute("SELECT feld, wert, SUM(n) FROM z WHERE woche >= ? GROUP BY feld, wert", (seit,)).fetchall()
    tot = {}
    for f, v, n in zeilen:
        tot.setdefault(f, {})[v] = n
    g = lambda f, v: tot.get(f, {}).get(str(v), 0)
    kombi = sorted(([k, n] for k, n in tot.get("kombi", {}).items() if n >= min_kombi), key=lambda x: -x[1])[:20]
    return {
        "n": g("n", ""),
        "c": [[g(f"c{i}", v) for v in range(4)] for i in range(CATS)],
        "k": [g("sub", i) for i in range(KINDS)],
        "p": [g("p", 0), g("p", 1)],
        "lang": {l: g("lang", l) for l in sorted(LANGS)},
        "out": {o: g("out", o) for o in sorted(OUTS)},
        "kombi": kombi,  # nur Kombinationen mit mindestens min_kombi Nennungen
        "seit": seit,
    }


def weekly(db, wochen=26):
    """Die letzten `wochen` Kalenderwochen, ohne Zählung mit 0."""
    heute = datetime.date.today()
    namen = [week(heute - datetime.timedelta(weeks=i)) for i in range(wochen - 1, -1, -1)]
    with lock:
        gezaehlt = dict(db.execute("SELECT woche, n FROM z WHERE feld = 'n' AND woche >= ?", (namen[0],)).fetchall())
    return {w: gezaehlt.get(w, 0) for w in namen}


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        """Wie das Original, aber OHNE Client-Adresse (die stünde sonst samt IP im Journal)."""
        exc = sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError, TimeoutError)):
            return  # Client ist weg, kein Fehler des Dienstes
        print("FEHLER unbehandelt:", "".join(traceback.format_exception(exc)), file=sys.stderr, flush=True)


class H(BaseHTTPRequestHandler):
    db = None
    timeout = 10  # langsame Clients belegen keinen Thread auf Dauer

    def log_message(self, *a):  # keine Zugriffsprotokolle, also keine IP-Adressen
        pass

    def fehler(self, text):
        print(f"FEHLER {self.command} {self.path}: {text}", file=sys.stderr, flush=True)

    def send(self, code, body=b""):
        # Antwortet nur; ist der Client schon weg, fängt Server.handle_error das ohne Meldung ab.
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        grenze = MAX_BODY.get(self.path)
        if grenze is None:
            return self.send(404)
        laenge = self.headers.get("Content-Length")
        if laenge is None:
            return self.send(411)
        try:
            n = int(laenge)
        except ValueError:
            return self.send(400)
        if n <= 0:
            return self.send(400)
        if n > grenze:
            return self.send(413)
        try:
            d = json.loads(self.rfile.read(n))
        except (ValueError, RecursionError):
            return self.send(400)
        try:
            if self.path == "/kontakt":
                c = contact_ok(d)
                if not c:
                    return self.send(400)
                return self.send(204 if store_contact(self.db, c) else 429)
            if not valid(d):
                return self.send(400)
            bump(self.db, d)
            self.send(204)
        except sqlite3.Error as e:
            self.fehler(e)
            self.send(500)

    def do_GET(self):
        try:
            if self.path == "/stats.json":
                return self.send(200, json.dumps(stats(self.db)).encode())
            if self.path == "/wochen.json":
                return self.send(200, json.dumps(weekly(self.db)).encode())
        except sqlite3.Error as e:
            self.fehler(e)
            return self.send(500)
        self.send(404)


def sicher(s):
    """Für die Ausgabe im Terminal: Steuerzeichen sichtbar ersetzen."""
    return STEUERZEICHEN.sub("?", s or "-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--db", default="machart.sqlite")
    ap.add_argument("--nachrichten", action="store_true", help="Nachrichten anzeigen und beenden")
    ap.add_argument("--loeschen", type=int, metavar="ID", help="Nachricht löschen und beenden")
    a = ap.parse_args()
    H.db = sqlite3.connect(a.db, check_same_thread=False, timeout=10)
    setup(H.db)
    purge(H.db)
    if a.nachrichten:
        for i, tag, name, mail, text in H.db.execute("SELECT * FROM nachricht ORDER BY id"):
            print(f"#{i}  {tag}  {sicher(name)}  {sicher(mail)}\n{sicher(text)}\n")
        return
    if a.loeschen is not None:
        with H.db:
            weg = H.db.execute("DELETE FROM nachricht WHERE id = ?", (a.loeschen,)).rowcount
        if not weg:
            sys.exit(f"Keine Nachricht #{a.loeschen} gefunden")
        return
    # Löschfrist auch ohne neue Nachrichten und ohne Neustart einhalten
    def aufraeumen():
        while True:
            time.sleep(3600)
            try:
                purge_daily(H.db)
            except sqlite3.Error as e:
                print(f"FEHLER beim Löschen alter Nachrichten: {e}", file=sys.stderr, flush=True)
    threading.Thread(target=aufraeumen, daemon=True).start()
    Server((a.host, a.port), H).serve_forever()


if __name__ == "__main__":
    main()
