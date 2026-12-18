#!/usr/bin/env python3
"""Server für Machart: anonymer Zähler und Kontaktformular.

Zähler: nimmt POST /zaehle mit {"v":3,"c":[0-3,0-3,0-3,0-3],"k":0-31,"p":0|1,"lang":...,"out":...}
an und erhöht Zähler je Kalenderwoche. Speichert keine IP-Adresse, keinen
Zeitpunkt genauer als die Woche, keinen Freitext. GET /stats.json gibt die
Summen der letzten 52 Wochen aus, GET /wochen.json die letzten 26 Wochen
(Wochen ohne Zählung mit 0).

Kontakt: nimmt POST /kontakt mit {"name","mail","msg","website","sec","turnstile"}
an. "website" ist eine Falle für Bots und muss leer sein, "sec" (Sekunden bis
zum Absenden) mindestens 3, "turnstile" das Token von Cloudflare Turnstile.
Gespeichert werden Tag, Name, E-Mail, Nachricht, keine IP-Adresse; erst
speichern, dann Push an ntfy. Nach 90 Tagen wird gelöscht (beim Start und
täglich). Höchstens 50 Nachrichten am Tag.
Lesen:   python3 server.py --db DATEI --nachrichten
Löschen: python3 server.py --db DATEI --loeschen ID

Betrieb: am Socket aus machart.socket (systemd, LISTEN_FDS); ohne den nur mit
ausdrücklichem --port (Probe). Fehlt TURNSTILE_SECRET, antwortet /kontakt 503. Zugänge aus der Umgebung (EnvironmentFile):
TURNSTILE_SECRET, NTFY_URL, NTFY_USER, NTFY_PASSWORT; MACHART_ORIGIN (Vorgabe
https://machar.at und die frühere Adresse https://machart.example.org, durch Komma
getrennt) muss im Origin-Kopf jedes POST stehen.
Nur Python-Standardbibliothek. Fehler gehen ohne IP-Adressen nach stderr.
"""
import argparse
import base64
import datetime
import json
import os
import re
import socket
import sqlite3
import sys
import threading
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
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
MAX_TOKEN = 2048  # Turnstile-Tokens sind höchstens 2048 Zeichen lang (Cloudflare-Doku)
MAX_THREADS = 16  # gleichzeitige Anfragen; darüber wird die Verbindung geschlossen
STATS_CACHE = 600  # Sekunden: einzelne Zählungen sollen nicht als Sprung sichtbar sein
# Die frühere Adresse bleibt erlaubt: sie leitet nur noch um, aber während des
# Umzugs (und in noch offenen Tabs) kommen Anfragen von dort.
ORIGINS = [o.strip() for o in os.environ.get("MACHART_ORIGIN", "https://machar.at,https://machart.example.org").split(",") if o.strip()]
TURNSTILE_SECRET = os.environ.get("TURNSTILE_SECRET", "")
NTFY_URL = os.environ.get("NTFY_URL", "")
NTFY_AUTH = base64.b64encode(f"{os.environ.get('NTFY_USER', '')}:{os.environ.get('NTFY_PASSWORT', '')}".encode()).decode()
lock = threading.Lock()
_zuletzt_geloescht = None
_stats_cache = {}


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


def fehler(text):
    print(f"FEHLER {text}", file=sys.stderr, flush=True)


def verify_turnstile(token, remoteip=""):
    """True = Mensch, False = Bot, None = Cloudflare nicht erreichbar (wie ein anderer Kontaktdienst).

    Bei einem Ausfall geht die Nachricht ungeprüft durch: lieber Spam in der DB
    als eine verlorene echte Nachricht. Nur ein 4xx ist eine Antwort auf das
    Token und gilt als Bot. remoteip geht nur an Cloudflare, nie in Logs oder DB.
    """
    payload = {"secret": TURNSTILE_SECRET, "response": token}
    if remoteip:
        payload["remoteip"] = remoteip
    req = urllib.request.Request("https://challenges.cloudflare.com/turnstile/v0/siteverify",
                                 data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            antwort = json.loads(resp.read())
        if "internal-error" in antwort.get("error-codes", []):  # Cloudflare: bitte erneut versuchen
            fehler("Turnstile meldet internal-error, Nachricht ungeprüft angenommen")
            return None
        # Ein Token, das für eine andere Seite gelöst wurde, zählt nicht
        host, eigene = antwort.get("hostname"), [urllib.parse.urlsplit(o).hostname for o in ORIGINS]
        if antwort["success"] and host and host not in eigene:
            fehler(f"Turnstile-Hostname {host!r} passt nicht zu {eigene!r}, als Bot gewertet")
            return False
        return bool(antwort["success"])
    except urllib.error.HTTPError as e:
        if e.code < 500:
            fehler(f"Turnstile lehnt ab (HTTP {e.code}), als Bot gewertet")
            return False
        fehler(f"Turnstile-Prüfung nicht möglich (HTTP {e.code}), Nachricht ungeprüft angenommen")
        return None
    except Exception as e:  # Netz, Zeitlimit, kaputte Antwort: lieber ungeprüft annehmen als verlieren
        fehler(f"Turnstile-Prüfung nicht möglich ({e!r}), Nachricht ungeprüft angenommen")
        return None


def push(name, mail, msg):
    """Benachrichtigung über ntfy. Die Nachricht ist da schon gespeichert; ein Fehler kostet sie nicht."""
    if not NTFY_URL:
        return
    text = f"{name or '(ohne Name)'} <{mail or 'ohne E-Mail'}>\n\n{msg}"
    if len(text.encode()) > 3500:  # ab 4096 Byte macht ntfy einen Dateianhang daraus
        text = text.encode()[:3400].decode(errors="ignore") + "\n… (gekürzt, ganz in der DB)"
    req = urllib.request.Request(NTFY_URL, data=text.encode(),
                                 headers={"Title": "Machart: neue Nachricht", "Authorization": f"Basic {NTFY_AUTH}"})
    try:
        urllib.request.urlopen(req, timeout=10).close()
    except Exception as e:
        fehler(f"ntfy-Push fehlgeschlagen ({e!r}); Nachricht liegt in der DB")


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


def cached_json(name, fn, db):
    """fn(db) als JSON, höchstens alle STATS_CACHE Sekunden neu berechnet."""
    jetzt = time.monotonic()
    with lock:
        alt = _stats_cache.get(name)
    if alt and jetzt - alt[0] < STATS_CACHE:
        return alt[1]
    body = json.dumps(fn(db)).encode()
    with lock:
        _stats_cache[name] = (jetzt, body)
    return body


def stats(db, min_kombi=5):
    """Summen der letzten 52 ABGESCHLOSSENEN Wochen. Die laufende Woche fehlt mit Absicht:
    sonst verriete der Vergleich zweier Abrufe bei wenig Betrieb die Auswahl einzelner Personen."""
    seit = week(datetime.date.today() - datetime.timedelta(weeks=52))
    with lock:
        zeilen = db.execute("SELECT feld, wert, SUM(n) FROM z WHERE woche >= ? AND woche < ? GROUP BY feld, wert",
                            (seit, week())).fetchall()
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
    """Die letzten `wochen` abgeschlossenen Kalenderwochen, ohne Zählung mit 0 (laufende Woche fehlt, siehe stats)."""
    heute = datetime.date.today()
    namen = [week(heute - datetime.timedelta(weeks=i)) for i in range(wochen, 0, -1)]
    with lock:
        gezaehlt = dict(db.execute("SELECT woche, n FROM z WHERE feld = 'n' AND woche >= ?", (namen[0],)).fetchall())
    return {w: gezaehlt.get(w, 0) for w in namen}


class Server(ThreadingHTTPServer):
    daemon_threads = True
    plaetze = threading.BoundedSemaphore(MAX_THREADS)

    def process_request(self, request, client_address):
        # Zu viele gleichzeitige Anfragen: schließen statt einen Thread je Angreifer
        if not self.plaetze.acquire(blocking=False):
            return self.shutdown_request(request)
        try:
            super().process_request(request, client_address)
        except Exception:
            self.plaetze.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.plaetze.release()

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
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self):  # für Prüfer wie vhosts-pruefen/Uptime: wie GET, ohne Rumpf
        self.do_GET()

    def do_POST(self):
        grenze = MAX_BODY.get(self.path)
        if grenze is None:
            return self.send(404)
        # Nur Anfragen von der eigenen Seite (Referrer-Policy same-origin liefert den Kopf)
        if ORIGINS and self.headers.get("Origin") not in ORIGINS:
            return self.send(403)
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
                token = d.get("turnstile") if isinstance(d, dict) else None
                if not TURNSTILE_SECRET:
                    fehler("Kontaktnachricht abgewiesen: TURNSTILE_SECRET fehlt")
                    return self.send(503)
                if not c or type(token) is not str or not 0 < len(token) <= MAX_TOKEN:
                    return self.send(400)
                if verify_turnstile(token, self.headers.get("X-Real-IP", "")) is False:
                    return self.send(400)
                if not store_contact(self.db, c):
                    return self.send(429)
                self.send(204)
                return push(*c)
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
                return self.send(200, cached_json("stats", stats, self.db))
            if self.path == "/wochen.json":
                return self.send(200, cached_json("wochen", weekly, self.db))
        except sqlite3.Error as e:
            self.fehler(e)
            return self.send(500)
        self.send(404)


def sicher(s):
    """Für die Ausgabe im Terminal: Steuerzeichen sichtbar ersetzen."""
    return STEUERZEICHEN.sub("?", s or "-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, help="Probe ohne systemd-Socket")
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
    if os.environ.get("LISTEN_FDS") == "1" and os.environ.get("LISTEN_PID") == str(os.getpid()):
        # Socket aus machart.socket (fd 3). Ohne Turnstile-Secret läuft der Zähler,
        # Kontaktnachrichten werden laut abgewiesen (503 + Journal), nie still verworfen.
        if not TURNSTILE_SECRET:
            fehler("TURNSTILE_SECRET fehlt (/etc/machart.env) -- Kontaktformular abgeschaltet, Zähler läuft")
        srv = Server(("", 0), H, bind_and_activate=False)
        srv.socket.close()
        srv.socket = socket.socket(fileno=3)
        print(f"machart am Socket aus machart.socket (DB {a.db})", flush=True)
    elif a.port:
        srv = Server((a.host, a.port), H)
        print(f"machart auf http://{a.host}:{a.port} (Probe, DB {a.db})", flush=True)
    else:
        sys.exit("FEHLER: kein Socket aus machart.socket und kein --port (Probe) -- Start verweigert")
    srv.serve_forever()


if __name__ == "__main__":
    main()
