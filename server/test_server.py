"""Tests für server.py: python3 server/test_server.py"""
import datetime
import json
import os
import sqlite3
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import importlib.util
_spec = importlib.util.spec_from_file_location("server", os.path.join(os.path.dirname(os.path.abspath(__file__)), "server.py"))
server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(server)

GUT = {"v": 3, "c": [1, 0, 0, 3], "k": 16, "p": 1, "lang": "de", "out": "plakette"}


class Validierung(unittest.TestCase):
    def test_gueltig(self):
        self.assertTrue(server.valid(GUT))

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
        self.db.execute("UPDATE z SET woche = ?", (server.week(datetime.date.today() - datetime.timedelta(weeks=1)),))
        st = server.stats(self.db)
        self.assertEqual(st["n"], 6)
        self.assertEqual(st["c"][0], [0, 6, 0, 0])
        self.assertEqual(st["c"][3], [0, 0, 0, 6])
        self.assertEqual(st["k"], [0, 0, 0, 0, 6])
        self.assertEqual(st["kombi"], [["1003-1", 6]])

    def test_kombi_erst_ab_fuenf(self):
        for _ in range(4):
            server.bump(self.db, GUT)
        self.db.execute("UPDATE z SET woche = ?", (server.week(datetime.date.today() - datetime.timedelta(weeks=1)),))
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

    def test_kontakt_tageslimit(self):
        for _ in range(server.MAX_PER_DAY):
            self.assertTrue(server.store_contact(self.db, ("", "", "x")))
        self.assertFalse(server.store_contact(self.db, ("", "", "x")))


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

    def post(self, pfad, daten, origin=server.ORIGIN):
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

    def test_wochen_luecken_mit_null(self):
        with urllib.request.urlopen(self.url + "/wochen.json") as r:
            w = json.load(r)
        self.assertEqual(len(w), 26)
        self.assertNotIn(server.week(), w)  # laufende Woche fehlt
        self.assertEqual(list(w), sorted(w))
        self.assertTrue(all(type(v) is int for v in w.values()))

    def test_stats(self):
        with urllib.request.urlopen(self.url + "/stats.json") as r:
            self.assertEqual(r.status, 200)
            self.assertIn("n", json.load(r))

    def test_kontakt(self):
        nachricht = {"name": "", "mail": "", "msg": "Hallo", "website": "", "sec": 4}
        self.assertEqual(self.post("/kontakt", {**nachricht, "turnstile": "mensch"}), 204)
        self.assertEqual(self.post("/kontakt", {**nachricht, "turnstile": "ausfall"}), 204)  # Cloudflare weg: trotzdem annehmen
        self.assertEqual(self.post("/kontakt", {**nachricht, "turnstile": "bot"}), 400)
        self.assertEqual(self.post("/kontakt", nachricht), 400)  # ohne Token
        self.assertEqual(self.post("/kontakt", {"msg": "Bot", "website": "x", "sec": 4, "turnstile": "mensch"}), 400)
        self.assertEqual(len([c for c in self.gepusht if c[2] == "Hallo"]), 2)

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

    def test_stats_zwischenspeicher(self):
        with urllib.request.urlopen(self.url + "/stats.json") as r:
            vorher = json.load(r)["n"]
        self.post("/zaehle", GUT)
        with urllib.request.urlopen(self.url + "/stats.json") as r:
            self.assertEqual(json.load(r)["n"], vorher)  # erst nach STATS_CACHE neu


if __name__ == "__main__":
    unittest.main()
