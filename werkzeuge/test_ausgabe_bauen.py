"""Tests für ausgabe-bauen.py: python3 werkzeuge/test_ausgabe_bauen.py

Namen mit Prüfsumme gibt nginx ein Jahr lang "immutable" aus: ein Fehler hier bliebe
so lange bei den Besuchern. Deshalb wird gegen das echte web/ gebaut.
"""
import gzip
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

_spec = importlib.util.spec_from_file_location("ausgabe", pathlib.Path(__file__).with_name("ausgabe-bauen.py"))
ausgabe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ausgabe)
WEB = ausgabe.WEB
GEHASHT = re.compile(r"\.[0-9a-f]{10}\.(js|css|svg)$")  # dasselbe Muster wie die map im vhost


class Echt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.aus = pathlib.Path(cls.tmp.name) / "web"
        cls.namen = ausgabe.bauen(cls.aus)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_pruefsumme_passt_zum_inhalt(self):
        self.assertTrue(self.namen)
        for alt, neu in self.namen.items():
            with self.subTest(neu=neu):
                inhalt, quelle = (self.aus / neu).read_bytes(), (WEB / alt).read_bytes()
                self.assertEqual((self.aus / alt).read_bytes(), quelle)  # ohne Prüfsumme: immer das Original
                if alt.endswith(".js") and not alt.endswith(".min.js"):
                    karte = (self.aus / (neu + ".map")).read_bytes()
                    skript, verweis = inhalt.rstrip(b"\n").rsplit(b"\n", 1)
                    self.assertEqual(verweis.decode(), "//# sourceMappingURL=" + pathlib.Path(neu).name + ".map")
                    self.assertLess(len(skript), len(quelle))
                    daten = json.loads(karte)
                    self.assertEqual(daten["sources"], [pathlib.Path(alt).name])
                    self.assertEqual(daten["sourcesContent"], [quelle.decode()])  # Original samt Kommentaren
                    # Hilfsfunktionen von esbuild (Syntax neuer als es2020) wären globale var: Kollision zwischen
                    # den Skripten, und dem Lesezeichen „Machart finden“ fehlten sie
                    self.assertNotRegex(skript, rb'^(?:"use strict";)?var \w+=(?:Object\.|\()')
                    inhalt = skript + b"\n"
                else:
                    self.assertEqual(inhalt, quelle)
                self.assertEqual(GEHASHT.search(neu).group(0)[1:11], hashlib.sha256(inhalt).hexdigest()[:10])
                self.assertTrue((self.aus / alt).is_file())  # Name ohne Prüfsumme bleibt

    def test_seiten_verweisen_nur_auf_gehashte_namen(self):
        for seite in self.aus.rglob("*.html"):
            for rel in re.findall(r'\b(?:src|href)="([^":?#]+\.(?:js|css|svg))"', seite.read_text(encoding="utf-8")):
                with self.subTest(seite=seite.name, rel=rel):
                    self.assertRegex(rel, GEHASHT)
                    ordner = self.aus if seite.parent.name == "en" else seite.parent  # nginx liefert en/ ab der Wurzel
                    self.assertTrue((ordner / rel).is_file())

    def test_englische_seiten(self):
        namen = {p.name for p in self.aus.glob("*.html")}
        self.assertEqual({p.name for p in (self.aus / "en").glob("*.html")}, namen)
        for name in namen:
            with self.subTest(name=name):
                de, en = ((o / name).read_text(encoding="utf-8") for o in (self.aus, self.aus / "en"))
                self.assertIn('<html lang="de">', de)
                self.assertIn('<html lang="en">', en)
                self.assertNotIn('<p class="lead nojs">', en)
                verweise = [set(re.findall(r'\b(?:src|href)="([^"]+)"', s)) for s in (de, en)]
                self.assertEqual(*verweise)  # dieselben Skripte, Stile und Ziele
                for endung in ("", ".gz"):  # verschiedene Zeit, also nie derselbe ETag
                    zeiten = {int((o / (name + endung)).stat().st_mtime) for o in (self.aus, self.aus / "en")}
                    self.assertEqual(len(zeiten), 2)

    def test_nur_gehashte_namen_passen_aufs_muster(self):
        # Sonst gäbe nginx eine veränderliche Datei ein Jahr lang "immutable" aus
        gehasht = {str(p.relative_to(self.aus)) for p in self.aus.rglob("*") if GEHASHT.search(p.name)}
        self.assertEqual(gehasht, set(self.namen.values()))

    def test_ohne_archiv_und_punktdateien(self):
        self.assertFalse((self.aus / "archiv").exists())
        self.assertFalse([p for p in self.aus.rglob(".*")])

    def test_gz_neben_jeder_textdatei(self):
        for datei in self.aus.rglob("*"):
            if datei.is_file() and datei.suffix in ausgabe.TEXT:
                with self.subTest(datei=datei.name):
                    gz = datei.with_name(datei.name + ".gz")
                    self.assertEqual(gzip.decompress(gz.read_bytes()), datei.read_bytes())
                    self.assertEqual(gz.stat().st_mtime, datei.stat().st_mtime)

    def test_zweimal_gleich(self):
        with tempfile.TemporaryDirectory() as t:
            zweite = pathlib.Path(t) / "web"
            ausgabe.bauen(zweite)
            for p in self.aus.rglob("*"):
                if p.is_file():
                    with self.subTest(p=p.name):
                        q = zweite / p.relative_to(self.aus)
                        self.assertEqual(p.read_bytes(), q.read_bytes())
                        self.assertEqual(p.stat().st_mtime, q.stat().st_mtime)  # ETag bleibt


class Englisch(unittest.TestCase):
    """Was der Generator der englischen Seiten nicht versteht, bricht laut ab (Kopie von web/ und werkzeuge/)."""

    def bauen(self, datei, alt, neu):
        with tempfile.TemporaryDirectory() as t:
            t = pathlib.Path(t)
            (t / "web").mkdir()
            (t / "werkzeuge").mkdir()
            for p in [*WEB.glob("*.html"), WEB / "app.js", WEB / "schrift.js", WEB / "favicon.svg"]:
                shutil.copy2(p, t / "web")
            for p in pathlib.Path(__file__).parent.glob("*.mjs"):
                shutil.copy2(p, t / "werkzeuge")
            text = (t / "web" / datei).read_text(encoding="utf-8")
            self.assertIn(alt, text)
            (t / "web" / datei).write_text(text.replace(alt, neu, 1), encoding="utf-8")
            lauf = subprocess.run(["node", str(t / "werkzeuge/texte-einsetzen.mjs"), "--englisch", str(t / "en")], capture_output=True, text=True)
            return lauf, (t / "en" / datei).read_text(encoding="utf-8") if (t / "en" / datei).exists() else ""

    def test_abbruch(self):
        for datei, alt, neu, meldung in (
                ("index.html", "</main>", "<p>Das ist neu und nicht übersetzt.</p></main>", "bleibt Deutsch"),
                ("index.html", "</main>", '<img alt="Bild für dich"></main>', "bleibt Deutsch"),
                ("kontakt.html", '<header class="band top" id="top">', '<header id="top" class="band top">', "0-mal"),
                ("index.html", "Eine Angabe, wie viel KI", "Neue Angabe, wie viel KI", "ohne englischen Text"),
                ("index.html", "</head>", '<meta name="description" content="Neu"></head>', "ohne englischen Text"),
                ("kontakt.html", '<p class="lead nojs" lang="en">', '<p class="nojs" lang="en">', "nicht in beiden")):
            with self.subTest(neu=neu):
                lauf, _ = self.bauen(datei, alt, neu)
                self.assertNotEqual(lauf.returncode, 0)
                self.assertIn(meldung, lauf.stderr)

    def test_hidden_an_anderer_stelle(self):
        lauf, en = self.bauen("rechtliches.html", 'data-lang="en" lang="en" hidden>', 'hidden data-lang="en" lang="en">')
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertRegex(en, r'<div class="legal" data-lang="en" lang="en">')
        self.assertRegex(en, r'data-lang="de" lang="de" hidden>')


class Kaputt(unittest.TestCase):
    """Eigene kleine web/-Ordner: Fehler brechen den Bau laut ab."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.web = pathlib.Path(self.tmp.name) / "quelle"
        self.web.mkdir()
        (self.web / "app.js").write_text("1")
        alt = ausgabe.WEB
        ausgabe.WEB = self.web
        self.addCleanup(setattr, ausgabe, "WEB", alt)
        # Die kleinen Ordner haben kein echtes app.js mit Wörtern: ohne englische Fassung bauen
        self.addCleanup(setattr, ausgabe, "englisch", ausgabe.englisch)
        ausgabe.englisch = lambda ziel: None

    def bauen(self, html):
        (self.web / "index.html").write_text(html)
        return ausgabe.bauen(pathlib.Path(self.tmp.name) / "aus")

    def test_fehlende_datei(self):
        with self.assertRaises(SystemExit):
            self.bauen('<script src="fehlt.js"></script>')

    def test_aus_dem_ordner_hinaus(self):
        (pathlib.Path(self.tmp.name) / "x.css").write_text("")
        with self.assertRaises(SystemExit):
            self.bauen('<link href="../x.css">')

    def test_absoluter_pfad(self):
        with self.assertRaises(SystemExit) as e:
            self.bauen('<script src="/app.js"></script>')
        self.assertIn("relative", str(e.exception.code))

    def test_fehlender_anderer_verweis(self):
        with self.assertRaises(SystemExit):
            self.bauen('<a href="weg.html">x</a>')

    def test_vom_server_ausgenommen(self):
        # stats.json/wochen.json liefert nginx aus einem eigenen Ordner: kein Abbruch; anderes Fehlendes schon
        self.bauen('<a href="stats.json">x</a><a href="wochen.json">y</a>')
        with tempfile.TemporaryDirectory() as t:
            (self.web / "index.html").write_text('<a href="statistik.json">x</a>')
            with self.assertRaises(SystemExit):
                ausgabe.bauen(pathlib.Path(t) / "aus")

    def test_base_ist_kein_verweis(self):
        # <base href="/"> (404.html) ist kein Verweis auf eine Datei; relative Verweise darunter schon
        self.bauen('<base href="/"><script src="app.js"></script>')
        with tempfile.TemporaryDirectory() as t:
            (self.web / "index.html").write_text('<base href="/"><a href="fehlt.html">x</a>')
            with self.assertRaises(SystemExit):
                ausgabe.bauen(pathlib.Path(t) / "aus")

    def test_kaputtes_skript(self):
        (self.web / "app.js").write_text("const x = ;")
        with self.assertRaises(SystemExit) as e:
            self.bauen('<script src="app.js"></script>')
        self.assertIn("esbuild app.js", str(e.exception.code))

    def test_neuer_kommentar_gleicher_name(self):
        # Nur die Source Map ändert sich (nginx: no-cache); das Skript bleibt ein Jahr im Browser
        namen, karten = set(), set()
        for i, text in enumerate(("// eins\nalert(1)", "// zwei\nalert(1)")):
            (self.web / "app.js").write_text(text)
            (self.web / "index.html").write_text('<script src="app.js"></script>')
            aus = pathlib.Path(self.tmp.name) / f"aus{i}"
            namen.add(ausgabe.bauen(aus)["app.js"])
            karten.add(next(aus.glob("*.map")).read_text())
        self.assertEqual((len(namen), len(karten)), (1, 2))

    def test_ziel_nicht_leer(self):
        aus = pathlib.Path(self.tmp.name) / "aus"
        aus.mkdir()
        (aus / "x").write_text("")
        with self.assertRaises(SystemExit):
            self.bauen('<script src="app.js"></script>')

    def test_unterordner_eigener_verweis(self):
        (self.web / "sub").mkdir()
        (self.web / "sub" / "app.js").write_text("2")
        (self.web / "sub" / "s.html").write_text('<script src="app.js"></script><script src="../app.js"></script>')
        self.bauen('<script src="app.js"></script>')
        aus = pathlib.Path(self.tmp.name) / "aus"
        s = (aus / "sub" / "s.html").read_text()
        verweise = re.findall(r'src="([^"]+)"', s)
        self.assertEqual(len(set(verweise)), 2)  # zwei verschiedene Dateien, zwei Namen
        for rel in verweise:
            self.assertTrue((aus / "sub" / rel).is_file(), rel)


if __name__ == "__main__":
    unittest.main()
