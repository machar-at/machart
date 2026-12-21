#!/usr/bin/env python3
"""Server für Machart: anonymer Zähler und Kontaktformular.

Zähler: nimmt POST /zaehle mit {"v":3,"c":[0-3,0-3,0-3,0-3],"k":0-31,"p":0|1,"lang":...,"out":...[,"art":...]}
an und erhöht Zähler je Kalenderwoche. Speichert keine IP-Adresse, keinen
Zeitpunkt genauer als die Woche, keinen Freitext. Die Zahlen für die
Statistikseite rechnet der Dienst nicht bei jedem Abruf: --zahlen DIR schreibt
stats.json (Summen der letzten 52 Wochen) und wochen.json (die letzten 26
Wochen; Wochen ohne Zählung stehen mit 0 darin) als statische Dateien, die
nginx ausliefert (der Dienst selbst antwortet dort 404). Beide kennen nur
abgeschlossene Wochen und ändern sich also einmal je Woche; der Timer
machart-aufraeumen schreibt sie täglich und montags gleich nach dem
Wochenwechsel, aber nur, wenn sich der Inhalt geändert hat (Last-Modified
bleibt sonst stehen, Browser bekommen 304).

Kontakt: nimmt POST /kontakt mit {"name","mail","msg","website","sec","turnstile"}
an. "website" ist eine Falle für Bots und muss leer sein, "sec" (Sekunden bis
zum Absenden) mindestens 3, "turnstile" das Token von Cloudflare Turnstile.
Gespeichert werden Tag, Name, E-Mail, Nachricht, keine IP-Adresse; erst
speichern, dann Push an ntfy. Nach 90 Tagen wird gelöscht (beim Start und
täglich). Höchstens 50 Nachrichten am Tag.
Lesen:   python3 server.py --db DATEI --nachrichten
Löschen: python3 server.py --db DATEI --loeschen ID
Zahlen:  python3 server.py --db DATEI --zahlen DIR   (mit --aufraeumen im Timer)
Abgewiesene Anfragen zählt der Dienst je Grund und Woche (keine IP, kein
Zeitpunkt), nur für den Betreiber: python3 server.py --db DATEI --fehler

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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # kern.py und schnittstelle.py liegen daneben
try:  # nur API und MCP brauchen sie; fehlen oder klemmen die Bausteine, laufen Zähler, Kontakt und Löschfrist weiter
    import schnittstelle  # noqa: E402
    import mcp  # noqa: E402
except Exception as e:  # noqa: BLE001
    schnittstelle = mcp = None
    print(f"<3>FEHLER API aus: schnittstelle/kern nicht ladbar ({e!r}) -- setup-server.sh machart", file=sys.stderr, flush=True)

OUTS = {"satz", "kurz", "link", "markdown", "trailer", "plakette", "qr", "datei"}  # mcp zählt server.mcp() selbst, nur als eigener Balken
# Dateiarten bei out=datei (Angabe in eine eigene Datei geschrieben, Vikunja 1393)
ARTEN = {"jpeg", "png", "pdf", "docx", "pptx", "xlsx", "odt", "odp", "ods", "mp3", "mp4", "mov", "m4a", "webm", "mkv"}
LANGS = {"de", "en", "fr", "it", "es", "pt", "nl", "pl"}
KEEP_DAYS = 90
MAX_PER_DAY = 50
KINDS = 5  # Unterpunkte: Text, Bilder, Code, Ton, Übersetzung
CATS = 4
MAX_BODY = {"/zaehle": 512, "/kontakt": 16384, "/mcp": 16384}
MCP_ALLOW = (("Allow", "POST, OPTIONS"),)  # GET und DELETE auf /mcp: kein Stream, keine Sitzung
# Steuerzeichen außer Tab/Zeilenumbruch, Bidi-Steuerung und -Marken, unsichtbare Zeichen,
# Zeilentrenner (täuschen die Anzeige im Terminal und in der ntfy-App) und einzelne
# Ersatzzeichen (halbe Emoji aus JSON: sqlite kann sie nicht speichern).
STEUERZEICHEN = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u061c\u200b-\u200f\u202a-\u202e\u2028\u2029\u2066-\u2069\ufeff\ud800-\udfff]")
EINZEILIG = re.compile(r"[\t\n\r]")
TURNSTILE_TIMEOUT = 5  # Sekunden; mit DB und ntfy sicher unter den 15 s, nach denen kontakt.js aufgibt
MAX_TOKEN = 2048  # Turnstile-Tokens sind höchstens 2048 Zeichen lang (Cloudflare-Doku)
MAX_THREADS = 16  # gleichzeitige Anfragen; darüber wird die Verbindung geschlossen
# Die frühere Adresse bleibt erlaubt: sie leitet nur noch um, aber während des
# Umzugs (und in noch offenen Tabs) kommen Anfragen von dort.
ORIGINS = [o.strip() for o in os.environ.get("MACHART_ORIGIN", "https://machar.at,https://machart.example.org").split(",") if o.strip()]
TURNSTILE_SECRET = os.environ.get("TURNSTILE_SECRET", "")
NTFY_URL = os.environ.get("NTFY_URL", "")
NTFY_AUTH = base64.b64encode(f"{os.environ.get('NTFY_USER', '')}:{os.environ.get('NTFY_PASSWORT', '')}".encode()).decode()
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
            and type(d.get("out")) is str and d["out"] in OUTS
            # art genau bei datei, sonst fehlt sie
            and ((type(d.get("art")) is str and d["art"] in ARTEN) if d["out"] == "datei" else "art" not in d))


def setup(db):
    db.execute("PRAGMA secure_delete = ON")  # gelöschte Nachrichten wirklich überschreiben
    # WAL: eine Zählung kostet ein fsync statt mehrerer, und Lesende (Timer, Werkzeuge)
    # warten nicht auf Schreibende. NORMAL reicht mit WAL: ein Absturz verliert höchstens
    # die letzten Zählungen, nie die Datenbank. Gelöschtes kann bis zum Checkpoint in der
    # -wal stehen: nach jedem Löschen deshalb wal_leeren().
    db.execute("PRAGMA journal_mode = WAL")
    db.execute("PRAGMA synchronous = NORMAL")
    db.execute("CREATE TABLE IF NOT EXISTS z (woche TEXT, feld TEXT, wert TEXT, n INTEGER, "
               "PRIMARY KEY (woche, feld, wert))")
    db.execute("CREATE TABLE IF NOT EXISTS nachricht (id INTEGER PRIMARY KEY, tag TEXT, name TEXT, mail TEXT, text TEXT)")
    # gemeldet: 1 = Push kam an, 0 = nachholen, 2 = Push läuft gerade (beansprucht, damit
    # Dienst und Timer dieselbe Nachricht nicht doppelt melden). Ältere gelten als gemeldet.
    spalten = [r[1] for r in db.execute("PRAGMA table_info(nachricht)")]
    if "gemeldet" not in spalten:
        db.execute("ALTER TABLE nachricht ADD COLUMN gemeldet INTEGER NOT NULL DEFAULT 1")
    if "beansprucht" not in spalten:  # Zeitpunkt (Epoch) des letzten 0 -> 2
        db.execute("ALTER TABLE nachricht ADD COLUMN beansprucht INTEGER NOT NULL DEFAULT 0")
    db.commit()


def wal_leeren(db):
    """Alles aus der -wal in die Datenbank und die -wal auf 0 Byte: gelöschte Nachrichten
    stehen danach nirgends mehr (secure_delete überschreibt sie in der Datenbank).
    False, wenn ein anderer Leser (Dienst, Timer, Werkzeug) das verhinderte: dann bleibt
    die -wal stehen, laut im Journal; der nächste Lauf versucht es wieder."""
    with lock:
        blockiert = db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0]
    if blockiert:
        fehler("wal_checkpoint(TRUNCATE) blockiert -- gelöschte Nachrichten können noch in der -wal stehen")
    return not blockiert


def fehler(text):
    # <3> = Priorität err im Journal (SyslogLevelPrefix): journalctl -p err findet es
    print(f"<3>FEHLER {text}", file=sys.stderr, flush=True)


def verify_turnstile(token):
    """True = Mensch, False = Bot, None = nicht prüfbar (wie ein anderer Kontaktdienst).

    Nicht prüfbar (Ausfall, 429, falsches Secret): die Nachricht geht ungeprüft
    durch, laut im Journal; lieber Spam in der DB als eine verlorene echte
    Nachricht. Nur eine Antwort auf das Token gilt als Bot. Ohne remoteip (bei
    siteverify freiwillig): der Dienst bekommt die IP gar nicht erst (rechtliches.html).
    """
    payload = {"secret": TURNSTILE_SECRET, "response": token}
    req = urllib.request.Request("https://challenges.cloudflare.com/turnstile/v0/siteverify",
                                 data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TURNSTILE_TIMEOUT) as resp:
            antwort = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        if e.code >= 500 or e.code == 429:
            fehler(f"Turnstile-Prüfung nicht möglich (HTTP {e.code}), Nachricht ungeprüft angenommen")
            return None
        # 4xx mit JSON-Rumpf, auch bei falschem Secret (gemessen 2026-12-18: HTTP 400,
        # "invalid-input-secret"): den Rumpf wie eine Antwort auswerten
        try:
            antwort = json.loads(e.read())
        except (OSError, ValueError):
            antwort = {"success": False, "error-codes": [f"HTTP {e.code}"]}
    except (OSError, ValueError) as e:  # Netz, Zeitlimit, kaputte Antwort: lieber ungeprüft annehmen als verlieren
        fehler(f"Turnstile-Prüfung nicht möglich ({e!r}), Nachricht ungeprüft angenommen")
        return None
    if not isinstance(antwort, dict) or type(antwort.get("success")) is not bool:
        fehler("Turnstile-Antwort ohne success, Nachricht ungeprüft angenommen")
        return None
    codes = antwort.get("error-codes") if isinstance(antwort.get("error-codes"), list) else []
    if "internal-error" in codes:  # Cloudflare: bitte erneut versuchen
        fehler("Turnstile meldet internal-error, Nachricht ungeprüft angenommen")
        return None
    # Unser Fehler, keine Antwort auf das Token: nicht jede Nachricht als Bot verwerfen
    if {"missing-input-secret", "invalid-input-secret"} & set(map(str, codes)):
        fehler(f"Turnstile: Secret ungültig {codes} -- /etc/machart.env prüfen; Nachricht ungeprüft angenommen")
        return None
    if not antwort["success"]:
        # Ohne Priorität err: eine Bot-Flut soll das Journal nicht mit Fehlern füllen
        # (gezählt wird sie als kontakt-bot); echte Störungen oben bleiben err.
        print(f"Turnstile lehnt das Token ab {codes}, als Bot gewertet", file=sys.stderr, flush=True)
        return False
    # Ein Token, das für eine andere Seite gelöst wurde, zählt nicht
    host, eigene = antwort.get("hostname"), [urllib.parse.urlsplit(o).hostname for o in ORIGINS]
    if host and host not in eigene:
        fehler(f"Turnstile-Hostname {host!r} passt nicht zu {eigene!r}, als Bot gewertet")
        return False
    return True


def push(name, mail, msg, hinweis=""):
    """Benachrichtigung über ntfy; True, wenn sie ankam. Die Nachricht ist da schon
    gespeichert (sonst steht es im hinweis); ein Fehler kostet sie nicht, der
    Aufräum-Lauf holt ungemeldete Nachrichten nach."""
    if not NTFY_URL:
        return False
    kopf = f"{hinweis}\n\n" if hinweis else ""
    text = f"{kopf}{name or '(ohne Name)'} <{mail or 'ohne E-Mail'}>\n\n{msg}"
    if len(text.encode()) > 3500:  # ab 4096 Byte macht ntfy einen Dateianhang daraus
        text = text.encode()[:3400].decode(errors="ignore") + "\n… (gekürzt, ganz in der DB)"
    req = urllib.request.Request(NTFY_URL, data=text.encode(),
                                 headers={"Title": "Machart: neue Nachricht", "Authorization": f"Basic {NTFY_AUTH}"})
    try:
        urllib.request.urlopen(req, timeout=10).close()
        return True
    except Exception as e:  # auch http.client.HTTPException: ein Push darf nie mehr kosten als sich selbst
        fehler(f"ntfy-Push fehlgeschlagen ({e!r}); Nachricht liegt in der DB, wird nachgeholt")
        return False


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
    """Nachrichten älter als KEEP_DAYS löschen (höchstens einmal am Tag, außer beim Start).
    False, wenn die -wal danach nicht geleert werden konnte (wal_leeren)."""
    global _zuletzt_geloescht
    today = today or datetime.date.today()
    with lock, db:
        # <= : eine Nachricht vom Tag X ist am Tag X+90 weg ("spätestens nach 90 Tagen")
        db.execute("DELETE FROM nachricht WHERE tag <= ?", ((today - datetime.timedelta(days=KEEP_DAYS)).isoformat(),))
    geleert = wal_leeren(db)
    _zuletzt_geloescht = today
    return geleert


def purge_daily(db):
    if _zuletzt_geloescht != datetime.date.today():
        purge(db)


def tageslimit_voll(db):
    """Schon MAX_PER_DAY Nachrichten heute? Vor Turnstile gefragt: dann geht keine Anfrage
    (mit IP) mehr an Cloudflare und kein Thread wartet bis zu TURNSTILE_TIMEOUT."""
    with lock:
        return db.execute("SELECT COUNT(*) FROM nachricht WHERE tag = ?",
                          (datetime.date.today().isoformat(),)).fetchone()[0] >= MAX_PER_DAY


def store_contact(db, c):
    """ID der gespeicherten Nachricht, False beim Tageslimit."""
    purge_daily(db)
    today = datetime.date.today().isoformat()
    with lock:
        n = db.execute("SELECT COUNT(*) FROM nachricht WHERE tag = ?", (today,)).fetchone()[0]
        if n >= MAX_PER_DAY:
            return False
        with db:  # bestätigt oder rollt zurück, nie halb offen auf der gemeinsamen Verbindung
            return db.execute("INSERT INTO nachricht (tag, name, mail, text, gemeldet, beansprucht) VALUES (?,?,?,?,2,?)",
                              (today, *c, int(time.time()))).lastrowid


def melde_stand(db, nid, ok):
    """Nach dem Push: 1 = angekommen, 0 = nachholen (und gezählt). Ein DB-Fehler hier kostet
    nichts außer einem späteren Doppel-Push; er darf die schon gesendete Antwort nicht stören."""
    try:
        with lock, db:
            db.execute("UPDATE nachricht SET gemeldet = ? WHERE id = ?", (1 if ok else 0, nid))
    except sqlite3.Error as e:
        fehler(f"Push-Stand von #{nid} nicht gespeichert: {e}")
    if not ok:
        fehler_zaehlen(db, "push-fehlgeschlagen")


# Ein Push dauert höchstens 10 s; wer länger als das hier auf 2 steht, hängt (Absturz,
# DB-Fehler beim Wegschreiben des Stands) und gilt wieder als offen.
HAENGT = 300
OFFEN = f"(gemeldet = 0 OR (gemeldet = 2 AND beansprucht < ?))"


def offen_zahl(db):
    with lock:
        return db.execute(f"SELECT COUNT(*) FROM nachricht WHERE {OFFEN}", (int(time.time()) - HAENGT,)).fetchone()[0]


def nachmelden(db):
    """Pushes nachholen, die beim Eingang scheiterten (ntfy weg). Jede Zeile wird vorher
    beansprucht (-> 2 mit Zeitpunkt): Dienst-Thread und Timer-Prozess melden sie nie beide."""
    grenze = int(time.time()) - HAENGT
    with lock:
        offen = db.execute(f"SELECT id, name, mail, text FROM nachricht WHERE {OFFEN} ORDER BY id", (grenze,)).fetchall()
    for nid, *c in offen:
        with lock, db:
            if db.execute(f"UPDATE nachricht SET gemeldet = 2, beansprucht = ? WHERE id = ? AND {OFFEN}",
                          (int(time.time()), nid, grenze)).rowcount != 1:
                continue  # hat ein anderer Lauf schon genommen
        ok = push(*c, hinweis="(nachgemeldet)")
        melde_stand(db, nid, ok)
        if not ok:
            return  # ntfy weiter weg: beim nächsten Lauf


# Unterpunkte 0–3 gehören zu Inhalt (Bereich 2), 4 zu Schliff (3); wie SUB_CAT in app.js und kern.py
# (Kopie: server.py lädt kern nur wahlweise, der Zähler muss auch ohne laufen)
SUB_BEREICH = (2, 2, 2, 2, 3)


def bump(db, d):
    # Wie clean() in app.js: Unterpunkte nur für Bereiche über 0; alles selbst ist immer p1
    # (ältere Seiten im Cache oder fremde Aufrufe könnten sonst 0000-0 doppelt in die Top 5 bringen)
    c = d["c"]
    k = sum(1 << j for j, b in enumerate(SUB_BEREICH) if d["k"] >> j & 1 and c[b])
    p = 1 if not any(c) else d["p"]
    rows = [("n", "")] + [(f"c{i}", str(v)) for i, v in enumerate(c)]
    rows += [("p", str(p)), ("lang", d["lang"]), ("out", d["out"]),
             ("kombi", "".join(map(str, c)) + f"-{p}")]
    rows += [("sub", str(i)) for i in range(KINDS) if k >> i & 1]
    if d["out"] == "datei":
        rows.append(("art", d["art"]))
    w = week()
    with lock, db:
        db.executemany("INSERT INTO z VALUES (?,?,?,1) ON CONFLICT(woche, feld, wert) DO UPDATE SET n = n + 1",
                       [(w, f, v) for f, v in rows])


_ueberlast = 0  # abgewiesene Verbindungen seit dem letzten Wegschreiben (Server.process_request)
_ueberlast_lock = threading.Lock()  # eigener, kleiner Lock: nie auf die DB warten


def ueberlast_wegschreiben(db):
    global _ueberlast
    with _ueberlast_lock:
        n, _ueberlast = _ueberlast, 0
    if n:
        try:
            with lock, db:
                db.execute("INSERT INTO z VALUES (?,'fehler','ueberlast',?) ON CONFLICT(woche, feld, wert) "
                           "DO UPDATE SET n = n + excluded.n", (week(), n))
        except sqlite3.Error as e:
            fehler(f"Überlast-Zähler ({n}) nicht gespeichert: {e}")


# Gründe für abgewiesene POSTs; gezählt je Kalenderwoche im Feld "fehler" der Tabelle z.
# stats.json gibt sie nicht aus (nur die bekannten Felder), sie sind nur für den Betreiber.
FEHLERGRUENDE = ("herkunft", "zu-gross", "kaputt", "zaehle-ungueltig", "kontakt-ungueltig",
                 "kontakt-bot", "kontakt-tageslimit", "kontakt-ohne-secret", "kontakt-db-fehler",
                 "turnstile-ungeprueft", "push-fehlgeschlagen", "ueberlast", "unerwartet", "mcp-aus")


def fehler_zaehlen(db, grund):
    try:
        with lock, db:
            db.execute("INSERT INTO z VALUES (?,'fehler',?,1) ON CONFLICT(woche, feld, wert) DO UPDATE SET n = n + 1",
                       (week(), grund))
    except sqlite3.Error as e:  # der Zähler darf die Antwort nie kosten
        fehler(f"Fehlerzähler: {e}")


def stats(db, min_kombi=5):
    """Summen der letzten 52 ABGESCHLOSSENEN Wochen. Die laufende Woche fehlt mit Absicht:
    sonst verriete der Vergleich zweier Abrufe bei wenig Betrieb die Auswahl einzelner Personen."""
    seit = week(datetime.date.today() - datetime.timedelta(weeks=52))
    # Wochen mit weniger als min_kombi Zählungen fehlen ganz: sonst ergäbe der Unterschied
    # zweier Stände über den Wochenwechsel die vollständige Auswahl einer einzelnen Person.
    with lock:
        zeilen = db.execute("SELECT feld, wert, SUM(n) FROM z WHERE woche >= ? AND woche < ? AND feld != 'fehler' "
                            "AND woche IN (SELECT woche FROM z WHERE feld = 'n' AND n >= ?) GROUP BY feld, wert",
                            (seit, week(), min_kombi)).fetchall()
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
        "out": {o: g("out", o) for o in sorted(OUTS | {"mcp"})},
        "art": {a: g("art", a) for a in sorted(ARTEN)},
        "kombi": kombi,  # nur Kombinationen mit mindestens min_kombi Nennungen
        "seit": seit,
    }


def weekly(db, wochen=26):
    """Die letzten `wochen` abgeschlossenen Kalenderwochen; Wochen ohne Zählung mit 0 (laufende Woche fehlt, siehe stats)."""
    heute = datetime.date.today()
    namen = [week(heute - datetime.timedelta(weeks=i)) for i in range(wochen, 0, -1)]
    with lock:
        gezaehlt = dict(db.execute("SELECT woche, n FROM z WHERE feld = 'n' AND woche >= ?", (namen[0],)).fetchall())
    return {w: gezaehlt.get(w, 0) for w in namen}


ZAHLEN = {"stats.json": stats, "wochen.json": weekly}


def zahlen_schreiben(db, ordner):
    """stats.json und wochen.json als statische Dateien für nginx (0640, Gruppe vom Ordner, setgid http).
    Erst in eine Teil-Datei, dann umbenennen: nginx liefert nie eine halbe Datei aus. Unveränderte
    Dateien bleiben liegen, damit Last-Modified und ETag nur mit dem Inhalt wechseln."""
    for name, fn in ZAHLEN.items():
        ziel = os.path.join(ordner, name)
        neu = json.dumps(fn(db)).encode()
        try:
            with open(ziel, "rb") as f:
                if f.read() == neu:
                    continue
        except FileNotFoundError:
            pass
        teil = ziel + ".teil"
        with open(teil, "wb") as f:
            f.write(neu)
            f.flush()
            os.fsync(f.fileno())  # nach einem Stromausfall keine leere Datei unter dem echten Namen
        os.chmod(teil, 0o640)  # UMask 0077 der Unit gäbe 0600, nginx (Gruppe http) liest mit
        os.replace(teil, ziel)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    plaetze = threading.BoundedSemaphore(MAX_THREADS)

    def process_request(self, request, client_address):
        # Zu viele gleichzeitige Anfragen: schließen statt einen Thread je Angreifer
        if not self.plaetze.acquire(blocking=False):
            # nur im Speicher: hier nimmt der Server Verbindungen an, ein Warten auf die DB
            # hielte ihn gerade bei Überlast auf. Der Stunden-Lauf schreibt die Summe weg.
            global _ueberlast
            with _ueberlast_lock:
                _ueberlast += 1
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

    def send(self, code, body=b"", ctype="application/json", koepfe=()):
        # Antwortet nur; ist der Client schon weg, fängt Server.handle_error das ohne Meldung ab.
        # Cache-Control und Access-Control-Allow-Origin setzt nginx (map im vhost), nicht der Dienst.
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in koepfe:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def abweisen(self, code, grund):
        fehler_zaehlen(self.db, grund)
        self.send(code)

    def do_HEAD(self):  # für Prüfer wie vhosts-pruefen/Uptime: wie GET, ohne Rumpf
        self.do_GET()

    def do_POST(self):
        pfad = urllib.parse.urlsplit(self.path).path
        if pfad == "/mcp":  # auch mit Query (manche Clients hängen eine an); vor der Herkunftsprüfung:
            return self.mcp()  # MCP-Clients senden keinen oder einen fremden Origin
        grenze = MAX_BODY.get(self.path)
        if grenze is None:
            return self.send(404)
        # Nur Anfragen von der eigenen Seite (Referrer-Policy same-origin liefert den Kopf)
        if self.headers.get("Origin") not in ORIGINS:
            return self.abweisen(403, "herkunft")
        laenge = self.headers.get("Content-Length")
        if laenge is None:
            return self.send(411)
        try:
            n = int(laenge)
        except ValueError:
            return self.send(400)
        if n <= 0:
            return self.abweisen(400, "kaputt")
        if n > grenze:
            return self.abweisen(413, "zu-gross")
        try:
            d = json.loads(self.rfile.read(n))
        except (ValueError, RecursionError):
            return self.abweisen(400, "kaputt")
        try:
            if self.path == "/kontakt":
                return self.kontakt(d)
            if not valid(d):
                return self.abweisen(400, "zaehle-ungueltig")
            bump(self.db, d)
            self.send(204)
        except sqlite3.Error as e:
            self.fehler(e)
            self.send(500)
        except (BrokenPipeError, ConnectionResetError):
            raise  # Client weg: handle_error schweigt dazu
        except Exception as e:  # nie eine Anfrage ohne Antwort; Typ ins Journal, keine Daten
            self.fehler(f"unerwartet: {type(e).__name__}")
            fehler_zaehlen(self.db, "unerwartet")
            self.send(500)

    def mcp(self):
        laenge = self.headers.get("Content-Length", "")
        n = int(laenge) if laenge.isdecimal() else 0
        if not 0 < n <= MAX_BODY["/mcp"]:
            return self.send(413 if n else 400)
        roh = self.rfile.read(n)
        if mcp is None:
            fehler_zaehlen(self.db, "mcp-aus")
            return self.send(503, b'{"jsonrpc":"2.0","id":null,"error":{"code":-32603,"message":"temporarily unavailable"}}')
        version = self.headers.get("MCP-Protocol-Version")  # fehlt er, gilt 2025-03-26 (Spezifikation)
        if version is not None and version not in mcp.VERSIONEN:
            return self.send(400, b'{"jsonrpc":"2.0","id":null,"error":{"code":-32600,"message":"unsupported MCP-Protocol-Version"}}')
        try:
            code, obj, angabe = mcp.bearbeite(roh)
        except Exception as e:  # nie ohne Antwort; Typ und Stelle ins Journal, keine Werte
            stelle = traceback.extract_tb(e.__traceback__)[-1]
            print(f"<3>FEHLER POST /mcp unerwartet: {type(e).__name__} in {os.path.basename(stelle.filename)}:{stelle.lineno}",
                  file=sys.stderr, flush=True)
            fehler_zaehlen(self.db, "unerwartet")
            return self.send(500, b'{"jsonrpc":"2.0","id":null,"error":{"code":-32603,"message":"internal error"}}')
        # Zählen nur ohne Browser: nginx setzt X-Machart-Browser, wenn ein Origin kam (der selbst
        # nicht ankommt). Sonst könnte jede Webseite über die Adressen ihrer Besucher zählen lassen.
        # Nur der eigene Balken (out=mcp): Agenten rufen oft mehrmals je Werk auf, die
        # Verteilungen und die Summe bleiben bei dem, was Menschen am Generator kopieren.
        if angabe and not self.headers.get("X-Machart-Browser"):
            try:
                with lock, self.db:
                    self.db.execute("INSERT INTO z VALUES (?,'out','mcp',1) ON CONFLICT(woche, feld, wert) DO UPDATE SET n = n + 1",
                                    (week(),))
            except sqlite3.Error as e:
                self.fehler(e)
        if obj is None:
            return self.send(code)
        # ASCII-Escapes: ein einzelnes Ersatzzeichen in id oder Methode bricht so nichts ab
        self.send(code, json.dumps(obj).encode(), "application/json; charset=utf-8")

    def kontakt(self, d):
        c = contact_ok(d)
        token = d.get("turnstile") if isinstance(d, dict) else None
        if not TURNSTILE_SECRET:
            fehler("Kontaktnachricht abgewiesen: TURNSTILE_SECRET fehlt")
            return self.abweisen(503, "kontakt-ohne-secret")
        if not c or type(token) is not str or not 0 < len(token) <= MAX_TOKEN:
            return self.abweisen(400, "kontakt-ungueltig")
        try:
            if tageslimit_voll(self.db):
                return self.abweisen(429, "kontakt-tageslimit")
        except sqlite3.Error as e:  # dann entscheidet store_contact unten, wie bisher
            self.fehler(e)
        geprueft = verify_turnstile(token)
        if geprueft is False:
            return self.abweisen(400, "kontakt-bot")
        if geprueft is None:
            fehler_zaehlen(self.db, "turnstile-ungeprueft")
        try:
            nid = store_contact(self.db, c)
        except sqlite3.Error as e:
            # Nicht gespeichert: wenigstens per Push retten, damit der Text nicht verloren ist
            self.fehler(f"Kontaktnachricht NICHT gespeichert: {e}")
            push(*c, hinweis="NICHT gespeichert (DB-Fehler), nur in dieser Meldung")
            fehler_zaehlen(self.db, "kontakt-db-fehler")
            return self.send(500)
        if not nid:
            return self.abweisen(429, "kontakt-tageslimit")
        try:
            self.send(204)
        finally:  # auch wenn der Client nicht mehr wartet: melden, sonst holt es nachmelden
            melde_stand(self.db, nid, push(*c))

    def do_OPTIONS(self):  # CORS-Vorabfrage für API und MCP; Allow-Origin setzt nginx
        if not self.path.startswith(("/api/v1", "/mcp")):
            return self.send(404)
        methoden = "POST, OPTIONS" if self.path.startswith("/mcp") else "GET, OPTIONS"
        self.send(204, koepfe=(("Access-Control-Allow-Methods", methoden),
                               ("Access-Control-Allow-Headers", "content-type, mcp-protocol-version, mcp-session-id"),
                               ("Access-Control-Max-Age", "86400")))

    def do_DELETE(self):  # keine Sitzungen, also nichts zu beenden
        if self.path != "/mcp":
            return self.send(404)
        self.send(405, koepfe=MCP_ALLOW)

    def do_GET(self):
        teile = urllib.parse.urlsplit(self.path)
        if teile.path == "/mcp":  # kein Server-Stream (Streamable HTTP ohne SSE)
            return self.send(405, koepfe=MCP_ALLOW)
        if teile.path == "/api/v1" or teile.path.startswith("/api/v1/"):
            try:
                if schnittstelle is None:
                    code, obj = 503, {"error": "API temporarily unavailable"}
                else:
                    code, obj = schnittstelle.api(teile.path, teile.query)  # nur Rechnung, zählt nie
            except Exception as e:  # nie ohne Antwort; Typ ins Journal, Pfad gekürzt (nicht die ganze Anfrage)
                print(f"<3>FEHLER GET {teile.path[:100]}: api unerwartet: {type(e).__name__}", file=sys.stderr, flush=True)
                code, obj = 500, {"error": "internal error"}
            # 301 auf die kanonische Form (schnittstelle.api): Ziel ist ein Pfad, den der Dienst selbst baut
            koepfe = (("Location", obj["location"]),) if code == 301 else ()
            return self.send(code, json.dumps(obj).encode(), "application/json; charset=utf-8", koepfe)
        self.send(404)  # stats.json und wochen.json liegen statisch bei nginx (--zahlen)


def sicher(s):
    """Für die Ausgabe im Terminal: Steuerzeichen sichtbar ersetzen."""
    return STEUERZEICHEN.sub("?", s or "-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, help="Probe ohne systemd-Socket")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--db", required=True, help="SQLite-Datei (Betrieb: /var/lib/machart/machart.sqlite)")
    ap.add_argument("--nachrichten", action="store_true", help="Nachrichten anzeigen und beenden")
    ap.add_argument("--loeschen", type=int, metavar="ID", help="Nachricht löschen und beenden")
    ap.add_argument("--fehler", action="store_true", help="abgewiesene Anfragen je Woche und Grund anzeigen und beenden")
    ap.add_argument("--aufraeumen", action="store_true",
                    help="alte Nachrichten löschen, fehlende Pushes nachholen und beenden (Timer)")
    ap.add_argument("--zahlen", metavar="DIR",
                    help="stats.json und wochen.json für die Statistikseite nach DIR schreiben und beenden")
    a = ap.parse_args()
    if not ORIGINS:
        sys.exit("FEHLER: MACHART_ORIGIN ist leer -- ohne Herkunftsprüfung startet der Dienst nicht")
    werkzeug = a.nachrichten or a.fehler or a.aufraeumen or a.zahlen or a.loeschen is not None
    if (a.aufraeumen or a.zahlen) and not os.path.exists(a.db):
        # Laut (Journal, Priorität err): ein vertipptes --db zeigte sonst still für immer Nullen
        fehler(f"{a.db} gibt es nicht (der Dienst lief noch nie?) -- nichts aufzuräumen"
               + ("; Zahlen mit 0 geschrieben" if a.zahlen else ""))
        if a.zahlen:  # die Statistikseite soll trotzdem Nullen zeigen statt 404
            leer = sqlite3.connect(":memory:")
            setup(leer)
            zahlen_schreiben(leer, a.zahlen)
        return
    try:
        # Werkzeuge nur an einer vorhandenen DB: ein vertipptes --db legte sonst still eine leere an
        H.db = sqlite3.connect(f"file:{a.db}?mode=rw" if werkzeug else a.db, uri=werkzeug,
                               check_same_thread=False, timeout=10)
    except sqlite3.OperationalError as e:
        sys.exit(f"FEHLER: {a.db} nicht zu öffnen ({e})")
    setup(H.db)
    wal_ok = purge(H.db)
    if a.nachrichten:
        zeilen = H.db.execute("SELECT id, tag, name, mail, text, gemeldet = 1 FROM nachricht ORDER BY id").fetchall()
        for i, tag, name, mail, text, ok in zeilen:
            print(f"#{i}  {tag}  {sicher(name)}  {sicher(mail)}{'' if ok else '  (noch nicht gemeldet)'}\n{sicher(text)}\n")
        if not zeilen:
            print("Keine Nachrichten.")
        return
    if a.fehler:
        zeilen = H.db.execute("SELECT woche, wert, n FROM z WHERE feld = 'fehler' ORDER BY woche DESC, wert").fetchall()
        for woche, grund, n in zeilen:
            print(f"{woche}  {grund:<20} {n}")
        if not zeilen:
            print("Keine abgewiesenen Anfragen gezählt.")
        print(f"Nicht gemeldete Nachrichten: {offen_zahl(H.db)}")
        return
    if a.aufraeumen or a.zahlen:
        # Erst das Wichtige (Löschfrist lief oben schon, dann fehlende Pushes), dann die Zahlen;
        # scheitern die, bleiben Pushes nicht liegen, und der Lauf endet trotzdem mit Fehler (OnFailure).
        if a.aufraeumen:
            nachmelden(H.db)
        meldungen = []
        if a.zahlen:
            try:
                zahlen_schreiben(H.db, a.zahlen)
            except (OSError, sqlite3.Error) as e:
                meldungen.append(f"Zahlen nach {a.zahlen} nicht geschrieben ({e!r})")
        if a.aufraeumen and not wal_ok:
            meldungen.append("-wal nach dem Löschen nicht geleert (Leser blockierte), nächster Lauf versucht es wieder")
        if a.aufraeumen and (offen := offen_zahl(H.db)):
            meldungen.append(f"{offen} Nachricht(en) weiter nicht gemeldet (ntfy?) -- ssh server ... --nachrichten")
        if meldungen:
            sys.exit("FEHLER: " + "; ".join(meldungen))
        return
    if a.loeschen is not None:
        with H.db:
            weg = H.db.execute("DELETE FROM nachricht WHERE id = ?", (a.loeschen,)).rowcount
        if not weg:
            sys.exit(f"Keine Nachricht #{a.loeschen} gefunden")
        if not wal_leeren(H.db):
            sys.exit("FEHLER: gelöscht, aber die -wal ist noch nicht geleert (Dienst liest gerade?) -- gleich noch einmal --loeschen oder --aufraeumen")
        return
    if not (NTFY_URL and os.environ.get("NTFY_USER") and os.environ.get("NTFY_PASSWORT")):
        fehler("NTFY_URL/NTFY_USER/NTFY_PASSWORT fehlen (/etc/machart.env) -- keine Pushes, Nachrichten nur in der DB")

    # Satztabelle für /api/v1/explain gleich im Hintergrund bauen (dauert Sekunden), nicht beim ersten Aufrufer
    if schnittstelle is not None:
        threading.Thread(target=schnittstelle.kern.saetze, daemon=True).start()

    # Löschfrist und fehlende Pushes auch ohne neue Nachrichten (der Timer
    # machart-aufraeumen deckt die Zeit ab, in der der Dienst gar nicht läuft)
    def aufraeumen():
        while True:
            time.sleep(3600)
            try:
                purge_daily(H.db)
                nachmelden(H.db)
                ueberlast_wegschreiben(H.db)
            except Exception as e:  # der Thread darf nie sterben, sonst fehlen Frist und Nachmelden bis zum Neustart
                fehler(f"Aufräumen: {e!r}")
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
