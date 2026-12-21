"""Tests für server.py: python3 server/test_server.py"""
import datetime
import base64
import html
import itertools
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer

import importlib.util
_spec = importlib.util.spec_from_file_location("server", os.path.join(os.path.dirname(os.path.abspath(__file__)), "server.py"))
server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(server)
schnittstelle, mcp, kern = server.schnittstelle, server.mcp, server.schnittstelle.kern

# Originale sichern, bevor Http sie durch Attrappen ersetzt (Klassen laufen alphabetisch)
ECHT_VERIFY, ECHT_PUSH = server.verify_turnstile, server.push
VORWOCHE = lambda: server.week(datetime.date.today() - datetime.timedelta(weeks=1))

GUT = {"v": 3, "c": [1, 0, 0, 3], "k": 16, "p": 1, "lang": "de", "out": "plakette"}


class Validierung(unittest.TestCase):
    def test_gueltig(self):
        self.assertTrue(server.valid(GUT))

    def test_ausgaben(self):
        # mcp zählt nur server.mcp(), nie /zaehle; datei hieß bild, bevor es Dokumente gab (nie ausgeliefert, daher abgewiesen)
        for out in ["satz", "kurz", "link", "markdown", "trailer", "plakette", "qr"]:
            with self.subTest(out=out):
                self.assertTrue(server.valid({**GUT, "out": out}))
        for out in ["mcp", "bild"]:
            self.assertFalse(server.valid({**GUT, "out": out}))

    def test_datei_mit_art(self):
        # Angabe in eine eigene Datei geschrieben (Vikunja 1393): art genau bei datei
        for art in ["jpeg", "png", "pdf", "docx", "pptx", "xlsx", "odt", "odp", "ods", "mp3", "mp4", "mov", "m4a", "webm", "mkv"]:
            with self.subTest(art=art):
                self.assertTrue(server.valid({**GUT, "out": "datei", "art": art}))
        for falsch in [{"out": "datei"}, {"out": "datei", "art": "exe"}, {"out": "datei", "art": 1},
                       {"out": "datei", "art": None}, {"out": "satz", "art": "pdf"}]:
            with self.subTest(falsch=falsch):
                self.assertFalse(server.valid({**GUT, **falsch}))

    def test_ungueltig(self):
        for aenderung in [{"v": 2}, {"c": [1, 0, 0]}, {"c": [1, 0, 0, 4]}, {"c": [1, 0, 0, True]},
                          {"k": 32}, {"k": -1}, {"p": 2}, {"p": None}, {"lang": "xx"}, {"out": "x"}]:
            with self.subTest(aenderung=aenderung):
                self.assertFalse(server.valid({**GUT, **aenderung}))

    def test_steuerzeichen_raus(self):
        name, mail, msg = server.contact_ok({"name": "A\u202eB\nC", "mail": "", "msg": "x\x1b[31my\nz", "website": "", "sec": 5})
        self.assertEqual((name, msg), ("ABC", "x[31my\nz"))

    def test_kein_dict(self):
        for wert in [None, [], "x", 3]:
            self.assertFalse(server.valid(wert))

    def test_kontakt(self):
        ok = {"name": "A", "mail": "a@b.de", "msg": "Hallo", "website": "", "sec": 5}
        self.assertEqual(server.contact_ok(ok), ("A", "a@b.de", "Hallo"))
        for aenderung in [{"website": "x"}, {"sec": 1}, {"sec": "5"}, {"msg": ""}, {"msg": "x" * 3001},
                          {"mail": "kein-at"}, {"mail": "a @b.de"}, {"name": "n" * 101}, {"sec": True}, {"msg": ["x"]}, {"name": {"a": 1}}]:
            with self.subTest(aenderung=aenderung):
                self.assertIsNone(server.contact_ok({**ok, **aenderung}))


class Speicher(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        server.setup(self.db)

    def test_zaehlen_und_summen(self):
        for _ in range(6):
            server.bump(self.db, GUT)
        self.assertEqual(server.stats(self.db)["n"], 0)  # laufende Woche erst nach ihrem Ende
        self.db.execute("UPDATE z SET woche = ?", (VORWOCHE(),))
        st = server.stats(self.db)
        self.assertEqual(st["n"], 6)
        self.assertEqual(st["c"][0], [0, 6, 0, 0])
        self.assertEqual(st["c"][3], [0, 0, 0, 6])
        self.assertEqual(st["k"], [0, 0, 0, 0, 6])
        self.assertEqual(st["kombi"], [["1003-1", 6]])

    def test_kombi_erst_ab_fuenf(self):
        for _ in range(4):
            server.bump(self.db, GUT)
        self.db.execute("UPDATE z SET woche = ?", (VORWOCHE(),))
        self.assertEqual(server.stats(self.db)["kombi"], [])

    def test_kontakt_loescht_alte(self):
        alt = (datetime.date.today() - datetime.timedelta(days=server.KEEP_DAYS + 1)).isoformat()
        self.db.execute("INSERT INTO nachricht (tag, name, mail, text) VALUES (?,?,?,?)", (alt, "", "", "alt"))
        server._zuletzt_geloescht = None
        self.assertTrue(server.store_contact(self.db, ("", "", "neu")))
        texte = [t for (t,) in self.db.execute("SELECT text FROM nachricht")]
        self.assertEqual(texte, ["neu"])

    def test_taeglich_loeschen_ohne_neue_nachricht(self):
        alt = (datetime.date.today() - datetime.timedelta(days=server.KEEP_DAYS + 1)).isoformat()
        self.db.execute("INSERT INTO nachricht (tag, name, mail, text) VALUES (?,?,?,?)", (alt, "", "", "alt"))
        server._zuletzt_geloescht = datetime.date.today() - datetime.timedelta(days=1)
        server.purge_daily(self.db)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM nachricht").fetchone()[0], 0)

    def test_frist_genau_neunzig_tage(self):
        heute = datetime.date.today()
        for tage, text in ((server.KEEP_DAYS, "weg"), (server.KEEP_DAYS - 1, "bleibt")):
            self.db.execute("INSERT INTO nachricht (tag, name, mail, text) VALUES (?,?,?,?)",
                            ((heute - datetime.timedelta(days=tage)).isoformat(), "", "", text))
        server.purge(self.db, heute)
        self.assertEqual([t for (t,) in self.db.execute("SELECT text FROM nachricht")], ["bleibt"])

    def test_kleine_wochen_fehlen_in_stats(self):
        for _ in range(4):
            server.bump(self.db, GUT)
        self.db.execute("UPDATE z SET woche = ?", (VORWOCHE(),))
        st = server.stats(self.db)
        self.assertEqual((st["n"], st["c"][0]), (0, [0, 0, 0, 0]))  # 4 < 5: Woche fehlt ganz

    def test_halbes_emoji_wird_gespeichert(self):
        c = server.contact_ok({"name": "A\ud83d", "mail": "", "msg": "x\udc00y", "website": "", "sec": 5})
        self.assertEqual(c, ("A", "", "xy"))
        self.assertTrue(server.store_contact(self.db, c))

    def test_unsichtbare_und_bidi_zeichen_raus(self):
        c = server.contact_ok({"name": "A\u200fB\u200b\ufeff", "mail": "", "msg": "x\u2028y\u061c", "website": "", "sec": 5})
        self.assertEqual(c, ("AB", "", "xy"))

    def test_kontakt_tageslimit(self):
        for _ in range(server.MAX_PER_DAY):
            self.assertTrue(server.store_contact(self.db, ("", "", "x")))
        self.assertFalse(server.store_contact(self.db, ("", "", "x")))


class Zaehler(unittest.TestCase):
    def test_bump_wie_clean(self):
        # Alles selbst zählt als p1, Unterpunkte nur für Bereiche über 0 (wie clean() in app.js)
        db = sqlite3.connect(":memory:")
        server.setup(db)
        server.bump(db, {"v": 3, "c": [0, 0, 0, 0], "k": 31, "p": 0, "lang": "de", "out": "satz"})
        felder = dict(((f, w), n) for f, w, n in db.execute("SELECT feld, wert, n FROM z"))
        self.assertEqual(felder.get(("kombi", "0000-1")), 1)
        self.assertNotIn(("kombi", "0000-0"), felder)
        self.assertFalse([w for f, w in felder if f == "sub"])
        server.bump(db, {"v": 3, "c": [0, 0, 2, 0], "k": 17, "p": 0, "lang": "de", "out": "satz"})
        subs = {w for (f, w), n in dict(((f, w), n) for f, w, n in db.execute("SELECT feld, wert, n FROM z")).items() if f == "sub"}
        self.assertEqual(subs, {"0"})  # Text ja, Übersetzung nicht (Schliff ist 0)

    def test_art_gezaehlt(self):
        db = sqlite3.connect(":memory:")
        server.setup(db)
        server.bump(db, {**GUT, "out": "datei", "art": "pdf"})
        server.bump(db, {**GUT, "out": "satz"})
        felder = dict(((f, w), n) for f, w, n in db.execute("SELECT feld, wert, n FROM z"))
        self.assertEqual((felder.get(("out", "datei")), felder.get(("art", "pdf"))), (1, 1))
        self.assertEqual(sum(n for (f, _), n in felder.items() if f == "art"), 1)  # satz zählt keine Art
        self.assertEqual(set(server.stats(db)["art"]), server.ARTEN)  # stats.json: immer alle Arten, mit 0


class Http(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.TURNSTILE_SECRET = "test"
        cls.gepusht = []
        server.verify_turnstile = lambda token, ip="": {"mensch": True, "bot": False, "ausfall": None}[token]
        server.push = lambda *c: cls.gepusht.append(c)
        server.H.db = sqlite3.connect(":memory:", check_same_thread=False)
        server.setup(server.H.db)
        cls.httpd = server.Server(("127.0.0.1", 0), server.H)
        cls.url = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def post(self, pfad, daten, origin=server.ORIGINS[0]):
        body = daten if isinstance(daten, bytes) else json.dumps(daten).encode()
        req = urllib.request.Request(self.url + pfad, data=body, method="POST", headers={"Origin": origin} if origin else {})
        try:
            return urllib.request.urlopen(req).status
        except urllib.error.HTTPError as e:
            return e.code

    def test_zaehle(self):
        self.assertEqual(self.post("/zaehle", GUT), 204)
        self.assertEqual(self.post("/zaehle", {**GUT, "p": 7}), 400)
        self.assertEqual(self.post("/zaehle", b"kaputt"), 400)
        self.assertEqual(self.post("/zaehle", b"x" * 1000), 413)
        self.assertEqual(self.post("/zaehle", {**GUT, "lang": []}), 400)
        self.assertEqual(self.post("/zaehle", {**GUT, "c": [True, 0, 0, 0]}), 400)
        self.assertEqual(self.post("/zaehle", {**GUT, "p": 1.0}), 400)
        self.assertEqual(self.post("/anderswo", GUT), 404)

    def zahlen(self):
        """stats.json und wochen.json, wie sie der Timer für nginx schreibt."""
        with tempfile.TemporaryDirectory() as ordner:
            server.zahlen_schreiben(server.H.db, ordner)
            self.assertEqual(sorted(os.listdir(ordner)), ["stats.json", "wochen.json"])  # keine Teil-Dateien übrig
            for name in os.listdir(ordner):
                self.assertEqual(os.stat(os.path.join(ordner, name)).st_mode & 0o777, 0o640)  # nginx liest über die Gruppe
            with open(os.path.join(ordner, "stats.json")) as f, open(os.path.join(ordner, "wochen.json")) as g:
                return json.load(f), json.load(g)

    def test_wochen_luecken_mit_null(self):
        w = self.zahlen()[1]
        self.assertEqual(len(w), 26)
        self.assertNotIn(server.week(), w)  # laufende Woche fehlt
        self.assertEqual(list(w), sorted(w))
        self.assertTrue(all(type(v) is int for v in w.values()))

    def test_stats(self):
        self.assertIn("n", self.zahlen()[0])

    def test_zahlen_nicht_mehr_vom_dienst(self):
        for pfad in ("/stats.json", "/wochen.json"):
            with self.subTest(pfad=pfad), self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(self.url + pfad)
            self.assertEqual(e.exception.code, 404)

    def test_kontakt(self):
        nachricht = {"name": "", "mail": "", "msg": "Hallo", "website": "", "sec": 4}
        self.assertEqual(self.post("/kontakt", {**nachricht, "turnstile": "mensch"}), 204)
        self.assertEqual(self.post("/kontakt", {**nachricht, "turnstile": "ausfall"}), 204)  # Cloudflare weg: trotzdem annehmen
        self.assertEqual(self.post("/kontakt", {**nachricht, "turnstile": "bot"}), 400)
        self.assertEqual(self.post("/kontakt", nachricht), 400)  # ohne Token
        self.assertEqual(self.post("/kontakt", {"msg": "Bot", "website": "x", "sec": 4, "turnstile": "mensch"}), 400)
        self.assertEqual(len([c for c in self.gepusht if c[2] == "Hallo"]), 2)

    def test_tageslimit_vor_turnstile(self):
        # Ist das Limit voll, fragt der Dienst Cloudflare gar nicht erst (keine IP nach außen, kein wartender Thread)
        heute = datetime.date.today().isoformat()
        server.H.db.executemany("INSERT INTO nachricht (tag, name, mail, text) VALUES (?, '', '', 'voll')",
                                [(heute,)] * server.MAX_PER_DAY)
        gefragt, alt = [], server.verify_turnstile
        server.verify_turnstile = lambda *a: gefragt.append(a) or True
        try:
            self.assertEqual(self.post("/kontakt", {"msg": "Hallo", "website": "", "sec": 4, "turnstile": "mensch"}), 429)
        finally:
            server.verify_turnstile = alt
            server.H.db.execute("DELETE FROM nachricht WHERE text = 'voll'")
        self.assertEqual(gefragt, [])

    def test_kontakt_halbes_emoji(self):
        roh = b'{"name": "", "mail": "", "msg": "Hallo \\ud83d", "website": "", "sec": 4, "turnstile": "mensch"}'
        self.assertEqual(self.post("/kontakt", roh), 204)

    def test_ohne_secret_503(self):
        server.TURNSTILE_SECRET = ""
        try:
            self.assertEqual(self.post("/kontakt", {"msg": "Hallo", "website": "", "sec": 4, "turnstile": "mensch"}), 503)
            self.assertEqual(self.post("/zaehle", GUT), 204)  # Zähler läuft weiter
        finally:
            server.TURNSTILE_SECRET = "test"

    def test_herkunft(self):
        self.assertEqual(self.post("/zaehle", GUT, origin=None), 403)
        self.assertEqual(self.post("/zaehle", GUT, origin="https://fremd.example"), 403)
        self.assertEqual(self.post("/zaehle", GUT, origin="null"), 403)
        # Neue Domain und die frühere Adresse (leitet um, Umzug 2026-12-18)
        self.assertEqual(self.post("/zaehle", GUT, origin="https://machar.at"), 204)
        self.assertEqual(self.post("/zaehle", GUT, origin="https://machart.example.org"), 204)

    def fehlerzahl(self, grund):
        z = server.H.db.execute("SELECT n FROM z WHERE feld = 'fehler' AND woche = ? AND wert = ?", (server.week(), grund)).fetchone()
        return z[0] if z else 0

    def test_fehler_gezaehlt_nicht_veroeffentlicht(self):
        vorher = {g: self.fehlerzahl(g) for g in server.FEHLERGRUENDE}
        self.post("/zaehle", GUT, origin="https://fremd.example")
        self.post("/zaehle", {**GUT, "p": 7})
        self.post("/zaehle", b"kaputt")
        self.post("/zaehle", b"x" * 1000)
        self.post("/kontakt", {"msg": "Hallo", "website": "", "sec": 4, "turnstile": "bot"})
        self.post("/kontakt", {"msg": "", "website": "", "sec": 4, "turnstile": "mensch"})
        for grund in ("herkunft", "zaehle-ungueltig", "kaputt", "zu-gross", "kontakt-bot", "kontakt-ungueltig"):
            with self.subTest(grund=grund):
                self.assertEqual(self.fehlerzahl(grund), vorher[grund] + 1)
        # Öffentlich bleibt nichts davon: stats.json kennt kein Feld "fehler", wochen.json zählt nur "n"
        server.H.db.execute("UPDATE z SET woche = ? WHERE feld = 'fehler'", (VORWOCHE(),))
        self.assertNotIn("fehler", json.dumps(self.zahlen()))
        server.H.db.execute("UPDATE z SET woche = ? WHERE feld = 'fehler' AND woche = ?", (server.week(), VORWOCHE()))

    def test_zahlen_neu_geschrieben(self):
        vorher = self.zahlen()[0]["n"]
        server.H.db.execute("INSERT INTO z VALUES (?, 'n', '', 7) ON CONFLICT(woche, feld, wert) DO UPDATE SET n = n + 7", (VORWOCHE(),))
        self.assertEqual(self.zahlen()[0]["n"], vorher + 7)

    def test_head(self):
        req = urllib.request.Request(self.url + "/api/v1/v1-a0333-d1-m0?lang=en", method="HEAD")
        with urllib.request.urlopen(req) as r:
            self.assertEqual((r.status, r.read()), (200, b""))

    def test_api_ohne_cache_control(self):
        # Cache-Control setzt nginx (map je Status); schickte der Dienst eigenen, befolgte proxy_cache ihn
        with urllib.request.urlopen(self.url + "/api/v1/v1-a0333-d1-m0?lang=en") as r:
            self.assertIsNone(r.headers.get("Cache-Control"))

    def test_zahlen_nur_bei_aenderung(self):
        with tempfile.TemporaryDirectory() as ordner:
            server.zahlen_schreiben(server.H.db, ordner)
            pfad = os.path.join(ordner, "stats.json")
            os.utime(pfad, (1000, 1000))
            server.zahlen_schreiben(server.H.db, ordner)
            self.assertEqual(os.stat(pfad).st_mtime, 1000)  # gleicher Inhalt: Last-Modified bleibt
            server.H.db.execute("INSERT INTO z VALUES (?, 'n', '', 1) ON CONFLICT(woche, feld, wert) DO UPDATE SET n = n + 1", (VORWOCHE(),))
            server.zahlen_schreiben(server.H.db, ordner)
            self.assertNotEqual(os.stat(pfad).st_mtime, 1000)  # neuer Inhalt: ersetzt
            self.assertEqual(sorted(os.listdir(ordner)), ["stats.json", "wochen.json"])


class Wal(unittest.TestCase):
    """Gelöschte Nachrichten dürfen nicht in der -wal liegen bleiben (Versprechen: weg nach 90 Tagen)."""

    def test_geloescht_nirgends_mehr(self):
        with tempfile.TemporaryDirectory() as t:
            pfad = os.path.join(t, "m.sqlite")
            db = sqlite3.connect(pfad, check_same_thread=False)
            server.setup(db)
            self.assertEqual(db.execute("PRAGMA journal_mode").fetchone()[0], "wal")
            alt = (datetime.date.today() - datetime.timedelta(days=server.KEEP_DAYS + 1)).isoformat()
            with db:
                db.execute("INSERT INTO nachricht (tag, name, mail, text) VALUES (?, '', '', 'GEHEIMNIS-123')", (alt,))
            server.purge(db)
            self.assertEqual(os.path.getsize(pfad + "-wal"), 0)
            for name in os.listdir(t):
                with open(os.path.join(t, name), "rb") as f:
                    self.assertNotIn(b"GEHEIMNIS-123", f.read(), name)
            db.close()

    def test_blockierter_checkpoint_laut(self):
        # Ein zweiter Leser mitten in einer Lese-Transaktion hält die -wal fest: das darf nicht still bleiben
        with tempfile.TemporaryDirectory() as t:
            pfad = os.path.join(t, "m.sqlite")
            db = sqlite3.connect(pfad, check_same_thread=False, timeout=0.1)
            server.setup(db)
            with db:
                db.execute("INSERT INTO nachricht (tag, name, mail, text) VALUES ('2000-01-01', '', '', 'x')")
            leser = sqlite3.connect(pfad, timeout=0.1, isolation_level=None)
            leser.execute("BEGIN")
            leser.execute("SELECT COUNT(*) FROM nachricht").fetchone()
            with db:
                db.execute("DELETE FROM nachricht")
            self.assertFalse(server.wal_leeren(db))
            leser.execute("COMMIT")
            self.assertTrue(server.wal_leeren(db))
            leser.close()
            db.close()


class Werkzeuge(unittest.TestCase):
    """server.py als Timer (--aufraeumen, --zahlen) über die Kommandozeile."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.aus = os.path.join(self.tmp.name, "aus")
        os.mkdir(self.aus)

    def lauf(self, *args):
        return subprocess.run([sys.executable, "-I", server.__file__, *args], capture_output=True, text=True,
                              env={"PATH": os.environ.get("PATH", "")})

    def test_ohne_db_nullen_und_keine_db(self):
        db = os.path.join(self.tmp.name, "fehlt.sqlite")
        r = self.lauf("--db", db, "--zahlen", self.aus)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("<3>FEHLER", r.stderr)  # laut: ein vertipptes --db fiele sonst nicht auf
        self.assertFalse(os.path.exists(db))
        with open(os.path.join(self.aus, "stats.json")) as f:
            self.assertEqual(json.load(f)["n"], 0)
        with open(os.path.join(self.aus, "wochen.json")) as f:
            w = json.load(f)
        self.assertEqual((len(w), set(w.values())), (26, {0}))

    def neue_db(self):
        db = os.path.join(self.tmp.name, "m.sqlite")
        con = sqlite3.connect(db)
        server.setup(con)
        con.execute("INSERT INTO z VALUES (?, 'n', '', 9)", (VORWOCHE(),))
        alt = (datetime.date.today() - datetime.timedelta(days=91)).isoformat()
        con.execute("INSERT INTO nachricht (tag, name, mail, text) VALUES (?, '', '', 'alt')", (alt,))
        con.commit()
        con.close()
        return db

    def test_aufraeumen_und_zahlen(self):
        db = self.neue_db()
        r = self.lauf("--db", db, "--aufraeumen", "--zahlen", self.aus)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(self.aus, "stats.json")) as f:
            self.assertEqual(json.load(f)["n"], 9)
        con = sqlite3.connect(db)
        self.assertEqual(con.execute("SELECT COUNT(*) FROM nachricht").fetchone()[0], 0)  # Löschfrist lief
        con.close()

    def test_zahlen_scheitern_pushes_trotzdem(self):
        db = self.neue_db()
        con = sqlite3.connect(db)
        con.execute("INSERT INTO nachricht (tag, name, mail, text, gemeldet) VALUES (?, '', '', 'offen', 0)",
                    (datetime.date.today().isoformat(),))
        con.commit()
        con.close()
        gemeldet, alt_push, alt_db, alt_argv = [], server.push, server.H.db, sys.argv
        server.push = lambda *c, **k: gemeldet.append(c) or True
        sys.argv = ["server.py", "--db", db, "--aufraeumen", "--zahlen", os.path.join(self.tmp.name, "gibtsnicht")]
        try:
            with self.assertRaises(SystemExit) as e:
                server.main()
        finally:
            server.H.db.close()
            server.push, server.H.db, sys.argv = alt_push, alt_db, alt_argv
        self.assertIn("Zahlen", str(e.exception.code))  # Lauf endet mit Fehler (OnFailure) ...
        self.assertEqual([c[2] for c in gemeldet], ["offen"])  # ... aber der Push wurde vorher nachgeholt


class Api(unittest.TestCase):
    """GET /api/v1 (schnittstelle.py) über HTTP, gegen kern.py."""

    @classmethod
    def setUpClass(cls):
        server.H.db = sqlite3.connect(":memory:", check_same_thread=False)
        server.setup(server.H.db)
        cls.httpd = server.Server(("127.0.0.1", 0), server.H)
        cls.url = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def get(self, pfad, methode="GET"):
        try:
            with urllib.request.urlopen(urllib.request.Request(self.url + pfad, method=methode)) as r:
                return r.status, json.loads(r.read() or b"null"), r.headers
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"null"), e.headers

    def test_aus_feldern(self):
        # folgt der 301 auf /api/v1/<code>?lang=de
        code, a, kopf = self.get("/api/v1?idea=0&research=3&content=3&polish=3&details=text&own_view=false&lang=de")
        self.assertEqual(code, 200)
        self.assertEqual(a["code"], "v1-a0333-d1-m0")
        self.assertEqual(a["link"], "https://machar.at/zeige.html#v1-a0333-d1-m0")
        self.assertEqual(a["sentence"], "Recherche, Inhalt (Text), Schliff: von KI; Idee: selbst. Ungeprüft übernommen.")
        self.assertNotIn("svg", a)  # 16 KB nur auf Wunsch
        code, mit, _ = self.get("/api/v1?idea=0&research=3&content=3&polish=3&details=text&own_view=false&lang=de&svg=1")
        self.assertEqual((code, mit), (200, {**a, "svg": server.schnittstelle.kern.plakette(((0, 3, 3, 3), 1, 0), "de")}))
        self.assertEqual(self.get("/api/v1/v1-a0333-d1-m0?lang=de&svg=ja")[0], 400)
        self.assertEqual(a["statement"], {"idea": 0, "research": 3, "content": 3, "polish": 3, "details": ["text"], "own_view": False})
        self.assertNotIn("machar.at/p/", json.dumps(a))  # nichts zum Nachladen
        self.assertIn("charset=utf-8", kopf["Content-Type"])

    def test_aus_code_grosszuegig(self):
        code, a, _ = self.get("/api/v1/V1-a0303-dFF-m1?lang=en")  # groß, überzählige Bits (folgt der 301)
        self.assertEqual((code, a["code"]), (200, "v1-a0303-d10-m1"))

    def test_alles_selbst_immer_p1(self):
        # Ohne KI gibt es nichts ungeprüft zu übernehmen: c0000 gilt immer als „spricht für mich“
        self.assertEqual(server.schnittstelle.kern.decode("v1-a0000-d0-m0")[2], 1)
        code, a, _ = self.get("/api/v1?idea=0&research=0&content=0&polish=0&own_view=false&lang=de")
        self.assertEqual((code, a["code"], a["sentence"]), (200, "v1-a0000-d0-m1", "Ohne KI erstellt. Spricht für mich."))

    def test_nicht_kanonisch_301(self):
        # Jede Angabe nur unter einer URL: sonst rechnete und speicherte nginx jede Schreibweise einzeln
        class Halt(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        oeffner = urllib.request.build_opener(Halt)
        for pfad, ziel in [("/api/v1/V1-A0303-D10-M1?lang=en", "/api/v1/v1-a0303-d10-m1?lang=en"),
                           ("/api/v1/%20v1-a0303-d10-m1?lang=de", "/api/v1/v1-a0303-d10-m1?lang=de"),
                           ("/api/v1/v1%2Da0303-d10-m1?lang=de", "/api/v1/v1-a0303-d10-m1?lang=de"),
                           ("/api/v1/v1-a0333-d01-m1?lang=de", "/api/v1/v1-a0333-d1-m1?lang=de"),
                           ("/api/v1/v1-a0303-d10-m1", "/api/v1/v1-a0303-d10-m1?lang=en"),
                           ("/api/v1/v1-a0303-d10-m1?lang=", "/api/v1/v1-a0303-d10-m1?lang=en"),
                           ("/api/v1/v1-a0303-d10-m1?lang=en&", "/api/v1/v1-a0303-d10-m1?lang=en"),
                           ("/api/v1/v1-a0303-d10-m1?svg=1&lang=en", "/api/v1/v1-a0303-d10-m1?lang=en&svg=1"),
                           ("/api/v1/v1-a0303-d10-m1?lang=en&svg=0", "/api/v1/v1-a0303-d10-m1?lang=en"),
                           ("/api/v1/explain?statement=v1-a0303-d10-m1&svg=1", "/api/v1/v1-a0303-d10-m1?lang=en&svg=1"),
                           ("/api/v1/V1-A0333-D31-M0?lang=en", "/api/v1/v1-a0333-d11-m0?lang=en"),  # Beispiel in llms.txt
                           ("/api/v1/v1-a0303-d10-m1?lang=e%6E", "/api/v1/v1-a0303-d10-m1?lang=en"),
                           # Angabe aus Feldern: jede Reihenfolge und Schreibweise auf dieselbe URL
                           ("/api/v1?idea=0&research=3&content=3&polish=3&details=text&own_view=false&lang=de",
                            "/api/v1/v1-a0333-d1-m0?lang=de"),
                           ("/api/v1?own_view=FALSE&polish=3&content=3&research=3&idea=0&details=,text,&lang=de",
                            "/api/v1/v1-a0333-d1-m0?lang=de"),
                           ("/api/v1?idea=0&research=0&content=0&polish=0&own_view=1", "/api/v1/v1-a0000-d0-m1?lang=en")]:
            with self.subTest(pfad=pfad), self.assertRaises(urllib.error.HTTPError) as e:
                oeffner.open(self.url + pfad)
            self.assertEqual((e.exception.code, e.exception.headers["Location"]), (301, ziel))
            self.assertEqual(json.loads(e.exception.read())["location"], ziel)
        code, a, _ = self.get("/api/v1/v1-a0303-d10-m1?lang=en")
        self.assertEqual(code, 200)  # kanonisch: kein Umweg
        self.assertEqual(a["sentence"], "Research, Polish (translation): by AI; Idea, Content: myself. Speaks for me.")

    def test_explain_jede_form(self):
        # Eine Angabe in jeder Form führt zur kanonischen URL ihres Codes (Satz: in seiner Sprache)
        code = "v1-a0333-d1-m0"
        for text, ziel in [(code, f"/api/v1/{code}?lang=en"),
                           (f"https://machar.at/zeige.html?f=2#{code}", f"/api/v1/{code}?lang=en"),
                           (f"[Machart: x](https://machar.at/zeige.html#{code})", f"/api/v1/{code}?lang=en"),
                           (f'<meta name="machart" content="{code}">', f"/api/v1/{code}?lang=en"),
                           (f"# Machart: https://machar.at/zeige.html#{code}", f"/api/v1/{code}?lang=en"),  # Kommentarzeile
                           (f"Machart: {code.upper()}", f"/api/v1/{code}?lang=en"),
                           ("Recherche, Inhalt (Text), Schliff: von KI; Idee: selbst. Ungeprüft übernommen.", f"/api/v1/{code}?lang=de"),
                           ("  Machart:   Recherche, Inhalt (Text), Schliff: von KI;\n Idee: selbst. Ungeprüft übernommen. ", f"/api/v1/{code}?lang=de")]:
            with self.subTest(text=text):
                status, a = server.schnittstelle.api("/api/v1/explain", urllib.parse.urlencode({"statement": text}))
                self.assertEqual((status, a.get("location")), (301, ziel))
        for text in ["KI ■0 ▲3 ◆3 ●3 · ungeprüft.", "(KI ■0 ▲3 ◆3 ●3 · ungeprüft)"]:  # Satzzeichen danach
            with self.subTest(text=text):
                self.assertEqual(server.schnittstelle.api("/api/v1/explain", urllib.parse.urlencode({"statement": text}))[0], 200)
        self.assertEqual(server.schnittstelle.api("/api/v1/explain", urllib.parse.urlencode(
            {"statement": "Finition : discuté avec l'IA; Idée, Recherche, Contenu : moi-même. Parle pour moi."}))[1].get("location"),
            "/api/v1/v1-a0001-d0-m1?lang=fr")  # gerader Apostroph, normale Leerzeichen
        # zwei verschiedene Angaben: nicht still die erste nehmen; dieselbe zweimal (Markdown) geht
        for text, soll in [("v1-a0333-d1-m0 v1-a3333-d1-m0", 400), ("AI ■0 ▲3 ◆3 ●3 · unchecked AI ■3 ▲0 ◆1 ●1 · unchecked", 400), ("v1-a0333-d1-m0 V1-A0333-D01-M0", 301)]:
            self.assertEqual(server.schnittstelle.api("/api/v1/explain", urllib.parse.urlencode({"statement": text}))[0], soll)
        status, a = server.schnittstelle.api("/api/v1/explain", urllib.parse.urlencode({"statement": "AI ■0 ▲3 ◆3 ●3 · unchecked", "lang": "de"}))
        self.assertEqual((status, a["code"], a["statement"], a["lang"]),
                         (200, None, {"idea": 0, "research": 3, "content": 3, "polish": 3, "details": None, "own_view": False}, "de"))

    def farben(self, c, p):
        """Farben an den Punkten von web/messpunkte.json, wie sie eine unveränderte PNG-Datei hätte."""
        M = server.schnittstelle.kern.DATEN["messpunkte"]
        weiss = [255, 255, 255]
        aus = [k[2:] for k in M["kontrolle"]]
        for b, v in zip(M["bereiche"], c):
            aus += [b["farbe"] if v >= ab else weiss for ab in (1, 2, 3)]
        aus.append(M["meins"]["meins"] if p else M["meins"]["ungeprueft"])
        return ",".join(bytes(f).hex() for f in aus)

    def test_explain_pixel(self):
        # Nur die Farben an den Messpunkten, nie das Bild (Vikunja 1396)
        api = lambda q: server.schnittstelle.api("/api/v1/explain", urllib.parse.urlencode(q))
        status, a = api({"pixels": self.farben((1, 2, 3, 0), 0), "lang": "de"})
        self.assertEqual((status, a["form"], a["code"], a["statement"], a["lang"]),
                         (200, "pixels", None, {"idea": 1, "research": 2, "content": 3, "polish": 0, "details": None, "own_view": False}, "de"))
        self.assertIn("badge image", a["note"])
        status, a = api({"pixels": self.farben((3, 3, 0, 0), 1)})  # Inhalt und Schliff 0: Code steht fest
        self.assertEqual((status, a.get("location")), (301, "/api/v1/v1-a3300-d0-m1?lang=en"))
        falsch = self.farben((1, 2, 3, 0), 0).split(",")
        falsch[0] = "808080"  # ein Kontrollpunkt grau: kein unverändertes Bild
        for q, teil in [({"pixels": ",".join(falsch)}, "not an unchanged"), ({"pixels": "ffffff,000000"}, "not an unchanged"),
                        ({"pixels": "xyz"}, "RRGGBB"), ({"pixels": ""}, "RRGGBB"),
                        ({"pixels": self.farben((1, 2, 3, 0), 0), "statement": "x"}, "not both")]:
            with self.subTest(q=q):
                status, a = api(q)
                self.assertEqual(status, 400)
                self.assertIn(teil, a["error"])
        r, _ = server.mcp.werkzeug("machart_explain", {"pixels": self.farben((0, 3, 3, 3), 0)})
        self.assertEqual((r["structuredContent"]["form"], r["structuredContent"]["statement"]["polish"]), ("pixels", 3))

    def test_explain_nur_eine_angabe(self):
        # Kein Text des Werks: zu lang, unbekannt, ohne statement, fremde Parameter
        for query, teil in [({"statement": "x" * 401}, "longer than 400"),
                            ({"statement": "Ein Absatz ohne Angabe."}, "not a Machart statement"),
                            ({"statement": "KI ■0 ▲3 ◆3 ●3 · vielleicht"}, "not a Machart statement"),
                            ({}, "'statement' is required"),
                            ({"statement": "v1-a0333-d1-m0", "text": "x"}, "unknown parameter")]:
            with self.subTest(query=query):
                status, a = server.schnittstelle.api("/api/v1/explain", urllib.parse.urlencode(query))
                self.assertEqual(status, 400)
                self.assertIn(teil, a["error"])
        r, _ = server.mcp.werkzeug("machart_explain", {"statement": "y" * 401})
        self.assertTrue(r["isError"])

    def test_ungueltig_erklaert(self):
        for pfad, teil in [("/api/v1/v1-a0303-d10-m1-f2?lang=de", "not a Machart code"),  # Feld gehört nicht zum Code
                           ("/api/v1?idea=4&research=0&content=0&polish=0&own_view=false", "'idea'"),
                           ("/api/v1?idea=0&research=0&content=0&polish=0", "own_view"),
                           ("/api/v1?idea=0&research=0&content=0&polish=0&own_view=false&lang=xx", "'lang'"),
                           ("/api/v1?idea=0&research=0&content=0&polish=0&own_view=false&details=video", "'details'"),
                           ("/api/v1?idea=0&idea=1&research=0&content=0&polish=0&own_view=false", "twice"),
                           ("/api/v1?idea=0&research=0&content=0&polish=0&own_view=false&titel=x", "unknown parameter"),
                           ("/api/v1?idea=%C2%B2&research=0&content=0&polish=0&own_view=false", "'idea'"),
                           ("/api/v1?idea=" + "1" * 5000 + "&research=0&content=0&polish=0&own_view=false", "'idea'"),
                           ("/api/v1?idea=0&research=0&content=3&polish=0&own_view=false&details=text,text", "twice"),
                           ("/api/v1/kaputt", "not a Machart code"),
                           ("/api/v1/v1-a0000-d0-m0?idea=1", "unknown parameter")]:
            with self.subTest(pfad=pfad):
                code, a, _ = self.get(pfad)
                self.assertEqual(code, 400)
                self.assertIn(teil, a["error"])
                self.assertEqual(a["help"], "https://machar.at/llms.txt")

    def test_zaehlt_nie(self):
        vorher = server.H.db.execute("SELECT COUNT(*) FROM z").fetchone()[0]
        self.get("/api/v1/v1-a0333-d1-m0")
        self.get("/api/v1?idea=9")
        self.assertEqual(server.H.db.execute("SELECT COUNT(*) FROM z").fetchone()[0], vorher)

    def test_options_und_head(self):
        req = urllib.request.Request(self.url + "/api/v1", method="OPTIONS")
        with urllib.request.urlopen(req) as r:
            self.assertEqual(r.status, 204)
            self.assertEqual(r.headers["Access-Control-Allow-Methods"], "GET, OPTIONS")
        with urllib.request.urlopen(urllib.request.Request(self.url + "/mcp", method="OPTIONS")) as r:
            self.assertEqual(r.headers["Access-Control-Allow-Methods"], "POST, OPTIONS")
            for k in ("content-type", "mcp-protocol-version", "mcp-method", "mcp-name"):  # sonst sperrt CORS neue Browser-Clients aus
                self.assertIn(k, r.headers["Access-Control-Allow-Headers"])
        with urllib.request.urlopen(urllib.request.Request(self.url + "/api/v1/v1-a0000-d0-m1?lang=en", method="HEAD")) as r:
            self.assertEqual((r.status, r.read()), (200, b""))


class DreiWege(unittest.TestCase):
    """llms.txt, JSON-API und MCP liefern bei gleichen Eingaben dasselbe.

    Was ein Agent nach llms.txt selbst baut (Code, Link, Satz, Markdown, Meta-Tag,
    Trailer), steht als Regel und Wörter in web/llms.txt; der Test liest sie dort
    und vergleicht für jede Eingabe mit API und MCP. So fällt auf, wenn Anleitung
    und Schnittstellen auseinanderlaufen."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "llms.txt"), encoding="utf-8") as f:
            cls.llms = f.read()
        # Wörter je Sprache aus der Liste „- de: areas "…", …; p0 "…"“
        zk = r'"(?:[^"\\]|\\.)*"'
        cls.woerter = {lang: {k: [json.loads(x) for x in re.findall(zk, v)]
                              for k, v in re.findall(rf"(areas|levels 0–3|details|separator|all zero|all|short m1|short m0|m1|m0|label) ((?:{zk}(?:, )?)+)", zeile)}
                       for lang, zeile in re.findall(r"^- ([a-z]{2}): (areas .*)$", cls.llms, re.M)}
        # Unterpunkte: „1 text, 2 images, 4 code, 8 audio refine content; 16 translation refines polish“
        m = re.search(r": ((?:\d+ \w+(?:, )?)+) refine content; (\d+) (\w+) refines polish", cls.llms)
        inhalt = re.findall(r"(\d+) (\w+)", m.group(1))
        cls.bits = [(int(b), 2) for b, _ in inhalt] + [(int(m.group(2)), 3)]  # (Bit, Bereich)
        cls.bitnamen = [n for _, n in inhalt] + [m.group(3)]
        cls.vorlagen = {
            "link": re.search(r"^Link: `([^`]*<code>)`", cls.llms, re.M).group(1),
            "meta": re.search(r'`(<meta name="machart" content="<code>">)`', cls.llms).group(1),
            "markdown": re.search(r"^- Markdown[^`]*`([^`]*)`", cls.llms, re.M).group(1),
            "git_trailer": re.search(r"^- Git commit: trailer line `([^`]*)`", cls.llms, re.M).group(1),
            "http_header": re.search(r"response header `([^`]*)`", cls.llms).group(1),
        }
        cls.kurzvorlage = re.search(r"^Where the sentence is too long[^`]*`([^`]*)`", cls.llms, re.M).group(1)

    def test_llms_gelesen(self):
        # Fängt ab, dass der Test still weniger prüft, weil llms.txt anders formuliert ist
        self.assertEqual(sorted(self.woerter), sorted(kern.SPRACHEN))
        for lang, w in self.woerter.items():
            self.assertEqual([len(w[k]) for k in ("areas", "levels 0–3", "details", "separator", "all", "all zero", "m1", "m0",
                                                  "label", "short m1", "short m0")],
                             [4, 4, 5, 1, 1, 1, 1, 1, 1, 1, 1], lang)
        # Kurzform: Aufbau und Formen in der Reihenfolge der Bereiche
        self.assertEqual(self.kurzvorlage, "<label> ■<idea> ▲<research> ◆<content> ●<polish> · <short m1 or short m0>")
        self.assertEqual(self.bits, [(1, 2), (2, 2), (4, 2), (8, 2), (16, 3)])
        self.assertEqual(self.bitnamen, list(schnittstelle.DETAILS))

    def kurz_nach_llms(self, c, p, lang):
        """Kurzform nach der Vorlage in llms.txt."""
        w = self.woerter[lang]
        t = self.kurzvorlage.replace("<label>", w["label"][0]).replace("<short m1 or short m0>", w["short m1" if p else "short m0"][0])
        for bereich, v in zip(("idea", "research", "content", "polish"), c):
            t = t.replace(f"<{bereich}>", str(v))
        return t

    def nach_llms(self, c, details, own_view, lang):
        """Code und Satz, wie ein Agent sie nach llms.txt baut."""
        w = self.woerter[lang]
        sub = [j for j in details if c[self.bits[j][1]]]  # Unterpunkte eines Bereichs mit Stufe 0 weglassen
        k = sum(self.bits[j][0] for j in sub)
        p = 1 if not any(c) else int(own_view)
        code = f"v1-a{''.join(map(str, c))}-d{k:x}-m{p}"
        von = lambda i: [w["details"][j] for j in sub if self.bits[j][1] == i]
        klammer = lambda d: f" ({', '.join(d)})" if d else ""
        eigen = " " + (w["m1"] if p else w["m0"])[0]
        if not any(c):
            return code, w["all zero"][0] + eigen
        if len(set(c)) == 1:
            return code, f"{w['all'][0]} {w['levels 0–3'][c[0]]}{klammer([w['details'][j] for j in sub])}." + eigen
        gruppen = []
        for v in (3, 2, 1, 0):
            if v in c:
                bereiche = ", ".join(w["areas"][i] + klammer(von(i)) for i in range(4) if c[i] == v)
                gruppen.append(bereiche + w["separator"][0] + w["levels 0–3"][v])
        return code, "; ".join(gruppen) + "." + eigen

    def test_jede_angabe(self):
        namen = schnittstelle.DETAILS
        for c, maske, own_view in itertools.product(itertools.product(range(4), repeat=4), range(32), (False, True)):
            # Jede Eingabe einmal, die Sprache reihum über alle drei Teile: so sieht jede Sprache jede
            # Stufenkombination und jede Kombination aus Unterpunkten und own_view (alle Sprachen gegen
            # den Browser prüft schon kern-bauen.py, hier geht es um die drei Wege)
            lang = kern.SPRACHEN[(sum(v << 2 * i for i, v in enumerate(c)) + 2 * maske + own_view) % len(kern.SPRACHEN)]
            details = [j for j in range(5) if maske >> j & 1]
            detailnamen = [namen[j] for j in details]
            wo = (c, detailnamen, own_view, lang)
            code, satz = self.nach_llms(c, details, own_view, lang)
            soll = {"code": code, "sentence": satz, "short": self.kurz_nach_llms(c, int(code[-1]), lang),
                    **{k: v.replace("<link>", self.vorlagen["link"]).replace("<code>", code).replace("<sentence>", satz) for k, v in self.vorlagen.items()}}
            felder = dict(zip(schnittstelle.BEREICHE, map(str, c)), details=",".join(detailnamen),
                          own_view=str(own_view).lower(), lang=lang)
            status, um = schnittstelle.api("/api/v1", urllib.parse.urlencode(felder))
            self.assertEqual((status, um["location"]), (301, f"/api/v1/{code}?lang={lang}"), wo)
            status, a = schnittstelle.api(f"/api/v1/{code}", f"lang={lang}")
            self.assertEqual(status, 200, wo)
            self.assertEqual({k: a[k] for k in soll}, soll, wo)
            args = dict(zip(schnittstelle.BEREICHE, c), details=detailnamen, own_view=own_view, lang=lang, count=False)
            erg, gezaehlt = mcp.werkzeug("machart_statement", args)
            self.assertIsNone(gezaehlt)
            self.assertEqual(erg["structuredContent"], a, wo)
            for k in ("sentence", "short", "link", "markdown", "meta", "git_trailer"):
                self.assertIn(a[k], erg["content"][0]["text"], (wo, k))
            self.assertEqual(len(erg["content"]), 1, wo)  # ohne Wunsch keine Plakette
            erk, _ = mcp.werkzeug("machart_explain", {"statement": code, "lang": lang})
            self.assertEqual(erk["structuredContent"], {"form": "code", **{k: a[k] for k in ("code", "link", "lang", "sentence", "statement")}}, wo)
            # Rückrichtung: der Satz nach llms.txt führt zum selben Code (Sprache aus dem Satz),
            # die Kurzform zu denselben Stufen und derselben Sicht (Unterpunkte kennt sie nicht)
            status, um = schnittstelle.api("/api/v1/explain", urllib.parse.urlencode({"statement": "Machart: " + satz}))
            self.assertEqual((status, um.get("location")), (301, f"/api/v1/{code}?lang={lang}"), wo)
            s = mcp.werkzeug("machart_explain", {"statement": satz})[0]["structuredContent"]
            self.assertEqual((s["form"], s["code"], s["lang"]), ("sentence", code, lang), wo)
            status, t = schnittstelle.api("/api/v1/explain", urllib.parse.urlencode({"statement": a["short"] + " x"}))
            s = mcp.werkzeug("machart_explain", {"statement": a["short"]})[0]["structuredContent"]
            if c[2] or c[3]:  # Unterpunkte möglich: die Kurzform kennt sie nicht
                self.assertEqual((status, t["form"], t["code"], t["lang"], t["statement"]),
                                 (200, "short", None, lang, {**a["statement"], "details": None}), wo)
                self.assertEqual(s, t, wo)
            else:  # Inhalt und Schliff 0: keine Unterpunkte möglich, der Code steht fest
                self.assertEqual((status, t.get("location")), (301, f"/api/v1/{code}?lang={lang}"), wo)
                self.assertEqual((s["form"], s["code"]), ("short", code), wo)

    def test_strukturierte_beispiele_aus_llms(self):
        # JSON-LD und XML in llms.txt sind genau das, was api/v1 liefert (v1-a0333-d1-m0, en)
        jl = re.search(r"```json\n(.*?)\n```", self.llms, re.S)
        xml = re.search(r"```xml\n(.*?)\n```", self.llms, re.S)
        status, a = schnittstelle.api("/api/v1/v1-a0333-d1-m0", "lang=en")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(jl.group(1)), a["jsonld"])
        self.assertEqual(xml.group(1), a["xml"])

    def test_beispiele_aus_llms(self):
        beispiele = re.findall(r"^- [^\n]*: `(v1-[^`]+)`\n  (\S+)\n  de: (.*)\n  en: (.*)$", self.llms, re.M)
        self.assertEqual(len(beispiele), len(re.findall(r"^- [^\n]*: `v1-", self.llms, re.M)))  # keins still übersprungen
        self.assertGreaterEqual(len(beispiele), 5)
        for code, link, de, en in beispiele:
            for lang, satz in (("de", de), ("en", en)):
                status, a = schnittstelle.api(f"/api/v1/{code}", f"lang={lang}")
                self.assertEqual((status, a["code"], a["link"], a["sentence"]), (200, code, link, satz))
                erk, _ = mcp.werkzeug("machart_explain", {"statement": code, "lang": lang})
                self.assertEqual(erk["structuredContent"]["sentence"], satz)
                erk, _ = mcp.werkzeug("machart_explain", {"statement": satz})
                self.assertEqual(erk["structuredContent"]["code"], code)


class Mcp(unittest.TestCase):
    """POST /mcp (mcp.py) über HTTP: Protokoll, Werkzeuge, Zählen."""

    @classmethod
    def setUpClass(cls):
        server.H.db = sqlite3.connect(":memory:", check_same_thread=False)
        server.setup(server.H.db)
        cls.httpd = server.Server(("127.0.0.1", 0), server.H)
        cls.url = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def rpc(self, obj, methode="POST", origin="https://claude.ai"):
        body = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        req = urllib.request.Request(self.url + "/mcp", data=body if methode == "POST" else None, method=methode,
                                     headers={"Content-Type": "application/json", "Origin": origin})
        try:
            with urllib.request.urlopen(req) as r:
                roh = r.read()
                return r.status, json.loads(roh) if roh else None
        except urllib.error.HTTPError as e:
            roh = e.read()
            return e.code, json.loads(roh) if roh else None

    def ruf(self, name, args, rid=7):
        return self.rpc({"jsonrpc": "2.0", "id": rid, "method": "tools/call", "params": {"name": name, "arguments": args}})

    def test_initialize_version_und_ehrlichkeit(self):
        for gewuenscht, soll in [("2025-06-18", "2025-06-18"), ("2024-01-01", server.mcp.VERSIONEN[0])]:
            code, a = self.rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                "params": {"protocolVersion": gewuenscht, "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}})
            self.assertEqual((code, a["result"]["protocolVersion"]), (200, soll))
        self.assertIn("ask the person whether the work speaks for them", a["result"]["instructions"])
        regeln = server.mcp.WERKZEUGE[0]["description"]
        self.assertIn("as honest as you can", regeln)
        self.assertIn("Set own_view true only if they say yes", regeln)
        self.assertLess(len(regeln), 2048)  # ältere Claude-Code-Fassungen schneiden dort ab

    def test_benachrichtigung_202(self):
        self.assertEqual(self.rpc({"jsonrpc": "2.0", "method": "notifications/initialized"}), (202, None))

    def test_werkzeuge(self):
        code, a = self.rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        namen = [t["name"] for t in a["result"]["tools"]]
        self.assertEqual(namen, ["machart_statement", "machart_explain"])
        self.assertIn("own_view", a["result"]["tools"][0]["inputSchema"]["required"])
        # erstellen zählt mit, also nicht „nur lesend“; erklären ändert nichts
        self.assertEqual([t["annotations"]["readOnlyHint"] for t in a["result"]["tools"]], [False, True])

    def test_ausgabe_passt_zum_schema(self):
        # Jedes gelieferte Feld steht im outputSchema und hat den angegebenen Typ
        typ = {"string": str, "object": dict, "boolean": bool, "null": type(None)}
        felder = {"idea": 0, "research": 3, "content": 3, "polish": 3, "own_view": False, "lang": "de"}
        for i, (name, args) in enumerate([("machart_statement", felder), ("machart_statement", {**felder, "svg": True}),
                                          ("machart_explain", {"statement": "v1-a0333-d1-m0"}),
                                          ("machart_explain", {"statement": "AI ■0 ▲3 ◆3 ●3 · unchecked"})]):
            with self.subTest(i=i):
                schema = next(w for w in server.mcp.WERKZEUGE if w["name"] == name)["outputSchema"]["properties"]
                for k, v in server.mcp.werkzeug(name, args)[0]["structuredContent"].items():
                    t = schema[k]["type"]
                    self.assertIsInstance(v, tuple(typ[x] for x in (t if isinstance(t, list) else [t])), k)

    def neu(self, methode, params=None, kopf=None, version="2026-07-28", meta=None, rid=1):
        """Anfrage nach 2026-07-28: Version und Fähigkeiten in _meta, gespiegelte Köpfe."""
        p = "io.modelcontextprotocol/"
        params = {**(params or {}), "_meta": {p + "protocolVersion": version, p + "clientCapabilities": {}} if meta is None else meta}
        koepfe = {"MCP-Protocol-Version": version, "Mcp-Method": methode, "Content-Type": "application/json"}
        if "name" in params or "uri" in params:
            koepfe["Mcp-Name"] = params.get("name") or params["uri"]
        koepfe = {k: v for k, v in {**koepfe, **(kopf or {})}.items() if v is not None}
        req = urllib.request.Request(self.url + "/mcp", method="POST", headers=koepfe,
                                     data=json.dumps({"jsonrpc": "2.0", "id": rid, "method": methode, "params": params}).encode())
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_neue_version(self):
        code, a = self.neu("server/discover")
        self.assertEqual((code, a["result"]["supportedVersions"][0]), (200, "2026-07-28"))
        self.assertIn("2025-11-25", a["result"]["supportedVersions"])
        uri = "machart://badge/de/v1-a0030-d1-m0.svg"
        for methode, params, frisch in [("server/discover", {}, True), ("tools/list", {}, True), ("prompts/list", {}, True),
                                        ("resources/list", {}, True), ("resources/read", {"uri": uri}, True),
                                        ("prompts/get", {"name": "statement"}, False),
                                        ("tools/call", {"name": "machart_explain", "arguments": {"statement": "v1-a0333-d1-m0"}}, False)]:
            with self.subTest(methode=methode):
                code, a = self.neu(methode, params)
                self.assertEqual((code, a["result"]["resultType"]), (200, "complete"))
                self.assertEqual(a["result"]["_meta"]["io.modelcontextprotocol/serverInfo"]["name"], "machart")
                self.assertEqual("ttlMs" in a["result"] and "cacheScope" in a["result"], frisch)
        self.assertEqual(self.neu("resources/list", kopf={"Mcp-Name": "egal"})[0], 200)  # dort nicht verlangt
        code, a = self.neu("initialize", {"protocolVersion": "2026-07-28"})  # initialize ist immer die alte Bauart
        self.assertEqual((code, a["result"]["protocolVersion"]), (200, "2025-11-25"))
        code, a = self.neu("resources/read", {"uri": uri}, {"Mcp-Name": "=?base64?" + base64.b64encode(uri.encode()).decode() + "?="})
        self.assertEqual(code, 200)

    def test_neue_version_fehler(self):
        p = "io.modelcontextprotocol/"
        lese = {"name": "machart_explain", "arguments": {}}
        for was, soll in [(self.neu("ping"), (404, -32601)), (self.neu("gibtsnicht"), (404, -32601)),
                          (self.neu("tools/list", version="2099-01-01"), (400, -32022)),
                          (self.neu("tools/list", kopf={"MCP-Protocol-Version": None}), (400, -32020)),
                          (self.neu("tools/list", kopf={"MCP-Protocol-Version": "2025-11-25"}), (400, -32020)),
                          (self.neu("tools/list", kopf={"MCP-Protocol-Version": "2026-07-28"}, version="2025-11-25"), (400, -32020)),
                          (self.neu("tools/list", kopf={"Mcp-Method": None}), (400, -32020)),
                          (self.neu("tools/list", kopf={"Mcp-Method": "tools/call"}), (400, -32020)),
                          (self.neu("tools/call", lese, {"Mcp-Name": None}), (400, -32020)),
                          (self.neu("tools/call", lese, {"Mcp-Name": "machart_statement"}), (400, -32020)),
                          (self.neu("tools/call", lese, {"Mcp-Name": "=?base64?%%?="}), (400, -32020)),
                          (self.neu("tools/list", meta={}), (400, -32602)),
                          (self.neu("tools/list", meta={p + "protocolVersion": "2026-07-28"}), (400, -32602)),
                          (self.neu("tools/list", meta={p + "protocolVersion": ["x"]}), (400, -32020)),
                          (self.neu("tools/list", rid=None), (400, -32600)),
                          (self.neu("resources/read", {"uri": "machart://x"}), (200, -32602))]:
            with self.subTest(soll=soll, was=was):
                self.assertEqual((was[0], was[1]["error"]["code"]), soll)
        a = self.neu("tools/list", version="2099-01-01")[1]["error"]["data"]
        self.assertEqual((a["requested"], a["supported"][0]), ("2099-01-01", "2026-07-28"))

    def test_angabe_und_zaehlen(self):
        n = lambda feld, wert: (server.H.db.execute("SELECT SUM(n) FROM z WHERE feld = ? AND wert = ?", (feld, wert)).fetchone()[0] or 0)
        vorher, kombi = n("out", "mcp"), n("kombi", "0333-0")
        code, a = self.ruf("machart_statement", {"idea": 0, "research": 3, "content": 3, "polish": 3, "details": ["text"],
                                                  "own_view": False, "lang": "de", "svg": True})
        self.assertIn("Markdown: [Machart:", a["result"]["content"][0]["text"])  # Text reicht auch ohne structuredContent
        r = a["result"]
        self.assertEqual((code, r["structuredContent"]["code"]), (200, "v1-a0333-d1-m0"))
        self.assertFalse(r.get("isError"))
        self.assertEqual(r["content"][1]["resource"]["mimeType"], "image/svg+xml")
        self.assertNotIn("svg", r["structuredContent"])  # nur einmal
        self.assertEqual((n("out", "mcp"), n("kombi", "0333-0")), (vorher + 1, kombi))  # eigener Balken, nicht in kombi
        code, a = self.ruf("machart_statement", {"idea": 0, "research": 3, "content": 3, "polish": 3, "own_view": False, "lang": "de", "count": False})
        self.assertIn("api/v1/v1-a0333-d0-m0?lang=de&svg=1' | jq -er .svg", a["result"]["content"][0]["text"])  # Weg zur Plakette
        self.assertEqual(n("out", "mcp"), vorher + 1)  # count false zählt nicht

    def test_ungueltig_als_werkzeugfehler(self):
        L = {"lang": "de"}
        for args, teil in [({"idea": 0, "research": 0, "content": 0, "polish": 0, **L}, "own_view"),
                           ({"idea": 5, "research": 0, "content": 0, "polish": 0, "own_view": True, **L}, "'idea'"),
                           ({"idea": 0, "research": 0, "content": 0, "polish": 0, "own_view": True, "werk": "x", **L}, "unknown argument"),
                           ({"idea": 0, "research": 0, "content": 0, "polish": 0, "own_view": "ja", **L}, "own_view"),
                           ({"idea": 0, "research": 0, "content": 0, "polish": 0, "own_view": True}, "'lang' is required"),
                           ({"idea": 0, "research": 0, "content": 0, "polish": 0, "own_view": True, "count": "nein", **L}, "'count'"),
                           ({"idea": 0, "research": 0, "content": 0, "polish": 0, "own_view": True, "svg": "ja", **L}, "'svg'")]:
            with self.subTest(args=args):
                code, a = self.ruf("machart_statement", args)
                self.assertEqual(code, 200)
                self.assertTrue(a["result"]["isError"])
                self.assertIn(teil, a["result"]["content"][0]["text"])

    def test_prompt_statement(self):
        # MCP-Prompt „statement“: allgemeiner Teil plus Teil je Art; derselbe Wortlaut steht in llms.txt und spec.html
        code, a = self.rpc({"jsonrpc": "2.0", "id": 1, "method": "prompts/list"})
        self.assertEqual([p["name"] for p in a["result"]["prompts"]], ["statement"])
        for lang in ("en", "de"):
            for art in (None, *server.mcp.ART):
                args = {"lang": lang, **({"kind": art} if art else {})}
                code, a = self.rpc({"jsonrpc": "2.0", "id": 2, "method": "prompts/get", "params": {"name": "statement", "arguments": args}})
                text = a["result"]["messages"][0]["content"]["text"]
                self.assertEqual(text, server.mcp.anweisung(lang, art))
        for args in ({"lang": "fr"}, {"kind": "video"}, {"lang": ["en"]}, {"kind": 0}, {"kind": {"x": 1}}, {"lang": ""}):
            code, a = self.rpc({"jsonrpc": "2.0", "id": 3, "method": "prompts/get", "params": {"name": "statement", "arguments": args}})
            self.assertEqual(a["error"]["code"], -32602)
        web = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web")
        llms = open(os.path.join(web, "llms.txt"), encoding="utf-8").read()
        spec = open(os.path.join(web, "spec.html"), encoding="utf-8").read()
        esc = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
        self.assertIn(server.mcp.ANWEISUNG["en"], llms)
        for t in server.mcp.ART.values():
            self.assertIn(t["en"], llms)
        for lang in ("en", "de"):
            self.assertIn(esc(server.mcp.ANWEISUNG[lang]), spec)
            for t in server.mcp.ART.values():
                self.assertIn(esc(t[lang]), spec)

    def test_erklaerseite_beispiele(self):
        # Was die Erklärseite als JSON, XML und Zahl zeigt, ist dieselbe Angabe, wie sie die API liefert
        web = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web")
        spec = open(os.path.join(web, "spec.html"), encoding="utf-8").read()
        bloecke = [html.unescape(b) for b in re.findall(r'<pre translate="no">(.*?)</pre>', spec, re.S)]
        a = server.mcp.schnittstelle.antwort(server.mcp.kern.decode("v1-a0123-d1-m1"), "en")
        self.assertIn(a["statement"], [json.loads(b) for b in bloecke if b.startswith("{")])
        jsonld = next(json.loads(b) for b in bloecke if '"@context"' in b and b.startswith("{"))
        self.assertEqual(jsonld["identifier"], a["jsonld"]["identifier"])
        self.assertIn(a["xml"], [re.sub(r">\s+<", "><", b) for b in bloecke])
        self.assertIn("v1-a0123-d1-m1 = %d" % (0 << 12 | 1 << 10 | 2 << 8 | 3 << 6 | 1 << 1 | 1), spec)

    def test_erklaeren(self):
        code, a = self.ruf("machart_explain", {"statement": "v1-a0003-d10-m1", "lang": "en"})
        self.assertNotIn("svg", a["result"]["structuredContent"])  # nur lesen, keine fertige Plakette
        self.assertEqual(a["result"]["structuredContent"]["sentence"],
                         "Polish (translation): by AI; Idea, Research, Content: myself. Speaks for me.")

    def test_protokollfehler(self):
        self.assertEqual(self.ruf("gibtsnicht", {})[1]["error"]["code"], -32602)
        self.assertEqual(self.rpc({"jsonrpc": "2.0", "id": 3, "method": "completion/complete"})[1]["error"]["code"], -32601)
        self.assertEqual(self.rpc([{"jsonrpc": "2.0", "id": 4, "method": "ping"}])[0], 400)
        self.assertEqual(self.rpc(b"{kaputt")[1]["error"]["code"], -32700)
        self.assertEqual(self.rpc({"jsonrpc": "2.0", "id": 5, "method": "ping"}, origin="https://irgendwo.example"), (200, {"jsonrpc": "2.0", "id": 5, "result": {}}))
        self.assertEqual(self.rpc(None, methode="GET")[0], 405)
        self.assertEqual(self.rpc(None, methode="DELETE")[0], 405)
        # halbes Unicode-Zeichen in id und Methode: Antwort statt Abbruch
        self.assertEqual(self.rpc(b'{"jsonrpc":"2.0","id":"\\ud800","method":"\\ud800"}')[1]["error"]["code"], -32601)

    def test_versionskopf_und_browser(self):
        def mit(kopf, wert):
            req = urllib.request.Request(self.url + "/mcp", data=json.dumps({"jsonrpc": "2.0", "id": 9, "method": "ping"}).encode(),
                                         method="POST", headers={"Content-Type": "application/json", kopf: wert})
            try:
                with urllib.request.urlopen(req) as r:
                    return r.status
            except urllib.error.HTTPError as e:
                return e.code
        self.assertEqual(mit("MCP-Protocol-Version", "2025-06-18"), 200)
        self.assertEqual(mit("MCP-Protocol-Version", "1999-01-01"), 400)
        n = lambda: server.H.db.execute("SELECT COALESCE(SUM(n),0) FROM z WHERE feld='out' AND wert='mcp'").fetchone()[0]
        vorher = n()
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "machart_statement", "arguments":
               {"idea": 0, "research": 0, "content": 3, "polish": 0, "own_view": False, "lang": "en"}}}).encode()
        with urllib.request.urlopen(urllib.request.Request(self.url + "/mcp", data=body, method="POST",
                                                           headers={"X-Machart-Browser": "1"})) as r:
            self.assertEqual(r.status, 200)
        self.assertEqual(n(), vorher)  # aus einem Browser: rechnet, zählt nicht

    def test_ressource_lesen(self):
        code, a = self.rpc({"jsonrpc": "2.0", "id": 8, "method": "resources/read", "params": {"uri": "machart://badge/de/v1-a0030-d1-m0.svg"}})
        self.assertEqual(a["result"]["contents"][0]["text"], server.schnittstelle.kern.plakette(((0, 0, 3, 0), 1, 0), "de"))
        code, a = self.rpc({"jsonrpc": "2.0", "id": 8, "method": "resources/read", "params": {"uri": "machart://badge/xx/v1-a0030-d1-m0.svg"}})
        self.assertEqual(a["error"]["code"], -32002)


class Turnstile(unittest.TestCase):
    """verify_turnstile und push gegen eine Attrappe statt Cloudflare/ntfy."""

    def setUp(self):
        self.urlopen = urllib.request.urlopen
        self.gesendet = []

    def tearDown(self):
        urllib.request.urlopen = self.urlopen

    def antwort(self, wert):
        class A:
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def read(s): return wert if isinstance(wert, bytes) else json.dumps(wert).encode()
            def close(s): pass
        def falsch(req, timeout=None):
            self.gesendet.append(req.data)
            if isinstance(wert, Exception):
                raise wert
            return A()
        urllib.request.urlopen = falsch

    def test_faelle(self):
        import io
        fehler = lambda code, rumpf=b"": urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(rumpf))
        faelle = [({"success": True, "hostname": "machar.at"}, True),
                  ({"success": True, "hostname": "machart.example.org"}, True),
                  ({"success": True}, True),
                  ({"success": True, "hostname": "fremd.example"}, False),
                  ({"success": False}, False),
                  ({"success": False, "error-codes": ["internal-error"]}, None),
                  ({"success": False, "error-codes": ["invalid-input-secret"]}, None),  # unser Fehler, kein Bot
                  ({"success": False, "error-codes": ["timeout-or-duplicate"]}, False),
                  (fehler(400), False), (fehler(429), None), (fehler(503), None), ([], None),
                  # so antwortet Cloudflare wirklich bei falschem/fehlendem Secret (gemessen 2026-12-18)
                  (fehler(400, b'{"error-codes":["invalid-input-secret"],"success":false}'), None),
                  (fehler(400, b'{"error-codes":["missing-input-secret"],"success":false}'), None),
                  (fehler(400, b'{"error-codes":["invalid-input-response"],"success":false}'), False),
                  (urllib.error.URLError("weg"), None), (b"kaputt", None), ({}, None)]
        for wert, soll in faelle:
            with self.subTest(wert=wert):
                self.antwort(wert)
                self.assertIs(ECHT_VERIFY("tok"), soll)

    def test_ip_geht_nicht_an_cloudflare(self):
        # Auch wenn ein X-Real-IP-Kopf ankäme (nginx setzt ihn nicht mehr): siteverify bekommt nur Secret und Token
        self.antwort({"success": True, "hostname": "machar.at"})
        self.assertTrue(ECHT_VERIFY("token"))
        self.assertEqual(set(json.loads(self.gesendet[0])), {"secret", "response"})

    def test_nachmelden(self):
        db = sqlite3.connect(":memory:", check_same_thread=False)
        server.setup(db)
        nid = server.store_contact(db, ("A", "", "Hallo"))
        offen = lambda: db.execute("SELECT COUNT(*) FROM nachricht WHERE gemeldet = 0").fetchone()[0]
        self.assertEqual(offen(), 0)  # Push des Eingangs läuft noch (2): nicht nachmelden
        server.nachmelden(db)
        self.assertEqual(self.gesendet, [])
        db.execute("UPDATE nachricht SET beansprucht = ?", (int(server.time.time()) - server.HAENGT - 1,))
        self.assertEqual(server.offen_zahl(db), 1)  # hängt länger als HAENGT: gilt wieder als offen
        server.melde_stand(db, nid, False)  # Push beim Eingang gescheitert
        alt, alt_push = server.NTFY_URL, server.push
        server.push = ECHT_PUSH
        server.NTFY_URL = "http://ntfy.invalid/machart"
        try:
            self.antwort(urllib.error.URLError("weg"))
            server.nachmelden(db)
            self.assertEqual(offen(), 1)  # ntfy weg: bleibt offen
            self.antwort({})
            server.nachmelden(db)
            self.assertEqual(offen(), 0)
            self.assertIn(b"nachgemeldet", self.gesendet[-1])
        finally:
            server.NTFY_URL, server.push = alt, alt_push
        self.assertTrue(nid)

    def test_push_gekuerzt(self):
        alt = server.NTFY_URL
        server.NTFY_URL = "http://ntfy.invalid/machart"
        try:
            self.antwort({})
            ECHT_PUSH("A", "a@b.de", "ä" * 3000)
            text = self.gesendet[0].decode()  # muss gültiges UTF-8 bleiben
            self.assertLessEqual(len(self.gesendet[0]), 3500)
            self.assertIn("gekürzt", text)
        finally:
            server.NTFY_URL = alt


if __name__ == "__main__":
    unittest.main()
