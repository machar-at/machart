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

# Originale sichern, bevor Http sie durch Attrappen ersetzt (Klassen laufen alphabetisch)
ECHT_VERIFY, ECHT_PUSH = server.verify_turnstile, server.push
VORWOCHE = lambda: server.week(datetime.date.today() - datetime.timedelta(weeks=1))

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
        server._stats_cache.clear()
        server.H.db.execute("UPDATE z SET woche = ? WHERE feld = 'fehler'", (VORWOCHE(),))
        with urllib.request.urlopen(self.url + "/stats.json") as r:
            self.assertNotIn("fehler", r.read().decode())
        server.H.db.execute("UPDATE z SET woche = ? WHERE feld = 'fehler' AND woche = ?", (server.week(), VORWOCHE()))

    def stats_n(self):
        with urllib.request.urlopen(self.url + "/stats.json") as r:
            return json.load(r)["n"]

    def test_stats_zwischenspeicher(self):
        vorher = self.stats_n()
        server.H.db.execute("INSERT INTO z VALUES (?, 'n', '', 7) ON CONFLICT(woche, feld, wert) DO UPDATE SET n = n + 7", (VORWOCHE(),))
        self.assertEqual(self.stats_n(), vorher)  # Zwischenspeicher hält
        server._stats_cache.clear()
        self.assertEqual(self.stats_n(), vorher + 7)

    def test_head(self):
        req = urllib.request.Request(self.url + "/stats.json", method="HEAD")
        with urllib.request.urlopen(req) as r:
            self.assertEqual((r.status, r.read()), (200, b""))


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
