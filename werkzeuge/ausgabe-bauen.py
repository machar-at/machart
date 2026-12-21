#!/usr/bin/env python3
"""Baut aus web/ den Ordner, den deploy.sh ausrollt: so wenig Arbeit für den Server wie möglich.

- Jede .js-, .css- und .svg-Datei, auf die eine Seite per src/href verweist,
  gibt es zusätzlich unter einem Namen mit Prüfsumme (app.3fa2c1d94b.js). Die
  Seiten verweisen nur auf diese Namen; nginx gibt sie mit "immutable" für ein
  Jahr aus, Browser fragen sie so lange nicht nach. Die Namen ohne Prüfsumme
  bleiben (no-cache) für alle, die sie direkt abrufen (machart-pruefen.py
  --live, Agenten, alte Links).
- Die Skripte unter diesen Namen sind verkleinert (esbuild). Daneben liegt je eine
  Source Map mit dem Original samt Kommentaren (app.3fa2c1d94b.js.map); Browser holen
  sie nur, wenn die Entwicklertools offen sind. Unter dem Namen ohne Prüfsumme bleibt
  das Original (die Prüfskripte vergleichen es mit den Bausteinen der API).
- Jede Textdatei (.html .js .css .svg .txt .json .sql .xsd .map) liegt daneben
  gzip-komprimiert (.gz) für gzip_static: nginx komprimiert dann nicht bei
  jedem Abruf neu.
- en/ enthält dieselben Seiten auf Englisch (texte-einsetzen.mjs --englisch). nginx
  liefert sie unter derselben Adresse an alle, deren Browser nicht Deutsch will; ihre
  Verweise gelten deshalb ab der Wurzel, nicht ab en/.
- archiv/ (alte Entwürfe) und Punktdateien gehen nicht mit hinaus.
- Jeder lokale Verweis einer Seite (src/href) muss auf eine Datei der Ausgabe
  zeigen, sonst bricht der Bau ab.

Die Zeitstempel bleiben die der Quelle (bei umgeschriebenen Seiten die
jüngste Quelle), damit ETag und Last-Modified nur wechseln, wenn sich wirklich
etwas geändert hat. Zweimal gebaut ergibt Byte für Byte dieselbe Ausgabe.

Aufruf: python3 -I werkzeuge/ausgabe-bauen.py ZIEL   (ZIEL muss leer sein oder fehlen)
"""
import gzip
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

WEB = pathlib.Path(__file__).resolve().parent.parent / "web"
WEG = {"archiv"}
TEXT = {".html", ".js", ".css", ".svg", ".txt", ".json", ".sql", ".xsd", ".map"}
# Relative Verweise auf Dateien, die einen Namen mit Prüfsumme bekommen
VERWEIS = re.compile(r'(\b(?:src|href)=")([^":?#]+\.(?:js|css|svg))(")')
# Alle lokalen Verweise (ohne Schema, ohne reinen Anker), nur auf Vorhandensein geprüft
LOKAL = re.compile(r'\b(?:src|href)="(?![a-z][a-z0-9+.-]*:)([^"#?]+)[^"]*"')
# Liefert nginx aus einem eigenen Ordner (Zahlen der Statistik, schreibt der Timer): nicht in der Ausgabe
VOM_SERVER = {"stats.json", "wochen.json"}
PRUEFSUMME = 10  # Hex-Zeichen; nginx erkennt die Namen am Muster .[0-9a-f]{10}.(js|css|svg)


def gehasht(pfad, inhalt):
    h = hashlib.sha256(inhalt).hexdigest()[:PRUEFSUMME]
    return pfad.with_name(f"{pfad.stem}.{h}{pfad.suffix}")


def verkleinert(pfad):
    """(Skript, Source Map) aus esbuild. Jede Warnung bricht ab: lieber kein Bau als ein kaputtes Skript."""
    with tempfile.TemporaryDirectory() as t:
        aus = pathlib.Path(t) / pfad.name
        # es2020: esbuild soll beim Kürzen keine neuere Schreibweise einführen, als ältere Browser können
        lauf = subprocess.run(["esbuild", str(pfad), "--minify", "--target=es2020", "--charset=utf8", "--sourcemap=external",
                               "--log-level=warning", f"--outfile={aus}"], capture_output=True, text=True)
        if lauf.returncode or lauf.stderr.strip():
            sys.exit(f"FEHLER: esbuild {pfad.name}: {lauf.stderr.strip()}")
        karte = json.loads(aus.with_name(aus.name + ".map").read_text(encoding="utf-8"))
        karte["sources"] = [pfad.name]  # sonst stünde der Pfad des Bauordners darin
        return aus.read_bytes(), json.dumps(karte, ensure_ascii=False, separators=(",", ":")).encode()


def ablegen(quelle):
    """Legt quelle unter ihrem Namen mit Prüfsumme ab (Skripte verkleinert, mit Source Map) und gibt ihn zurück."""
    if quelle.suffix != ".js" or quelle.name.endswith(".min.js"):
        ziel = gehasht(quelle, quelle.read_bytes())
        shutil.copy2(quelle, ziel)
        return ziel
    skript, karte = verkleinert(quelle)
    ziel = gehasht(quelle, skript)  # ohne die Map: ein neuer Kommentar soll niemanden neu laden lassen (die Map ist no-cache)
    map_datei = ziel.with_name(ziel.name + ".map")
    map_datei.write_bytes(karte)
    ziel.write_bytes(skript.rstrip(b"\n") + f"\n//# sourceMappingURL={map_datei.name}\n".encode())
    for datei in (ziel, map_datei):
        shutil.copystat(quelle, datei)
    return ziel


def englisch(ziel):
    """en/ mit den englischen Seiten; Zeitstempel wie die jüngste Quelle (Seite, Wörter, Werkzeug)."""
    werkzeug = pathlib.Path(__file__).with_name("texte-einsetzen.mjs")
    subprocess.run(["node", str(werkzeug), "--englisch", str(ziel / "en")], check=True)
    for seite in (ziel / "en").glob("*.html"):
        zeit = max(p.stat().st_mtime for p in (WEB / seite.name, WEB / "app.js", werkzeug))
        os.utime(seite, (zeit, zeit))


def quelle_von(ziel, ordner, seite, rel):
    """Die Datei, auf die rel in seite zeigt; Abbruch, wenn es sie nicht gibt oder sie ausserhalb liegt."""
    if rel.startswith("/"):
        sys.exit(f"FEHLER: {seite.name} verweist mit / am Anfang auf {rel}: nur relative Verweise")
    quelle = (ordner / rel).resolve()
    if not quelle.is_file() or ziel.resolve() not in quelle.parents:
        sys.exit(f"FEHLER: {seite.name} verweist auf {rel}, das es in der Ausgabe nicht gibt")
    return quelle


def bauen(ziel):
    ziel = pathlib.Path(ziel)
    if ziel.exists() and (not ziel.is_dir() or any(ziel.iterdir())):
        sys.exit(f"FEHLER: {ziel} ist kein leerer Ordner")
    shutil.copytree(WEB, ziel, dirs_exist_ok=True,
                    ignore=lambda d, namen: [n for n in namen if n.startswith(".") or (pathlib.Path(d) == WEB and n in WEG)])
    englisch(ziel)
    namen = {}  # Quelle (absolut) -> Datei mit Prüfsumme (absolut)

    def ersetzen(ordner, seite, m, juengste):
        quelle = quelle_von(ziel, ordner, seite, m.group(2))
        if quelle not in namen:
            namen[quelle] = ablegen(quelle)
        juengste.append(quelle.stat().st_mtime)
        return m.group(1) + os.path.relpath(namen[quelle], ordner) + m.group(3)

    for seite in sorted(ziel.rglob("*.html")):
        juengste = [seite.stat().st_mtime]
        ordner = ziel if seite.parent == ziel / "en" else seite.parent  # wo die Adresse der Seite liegt
        text = VERWEIS.sub(lambda m: ersetzen(ordner, seite, m, juengste), seite.read_text(encoding="utf-8"))
        for rel in LOKAL.findall(re.sub(r"<base\b[^>]*>", "", text)):  # <base href="/"> (404.html) ist kein Verweis
            if rel not in VOM_SERVER:
                quelle_von(ziel, ordner, seite, rel)
        seite.write_text(text, encoding="utf-8")
        # Eine Sekunde Versatz: der ETag von nginx ist Zeit und Größe, und beide Sprachen teilen sich die Adresse
        zeit = max(juengste) + (seite.parent == ziel / "en")
        os.utime(seite, (zeit, zeit))
    for datei in sorted(ziel.rglob("*")):
        if datei.is_file() and datei.suffix in TEXT:
            gz = datei.with_name(datei.name + ".gz")
            # mtime=0 im gzip-Kopf: gleiche Eingabe, gleiche Bytes (rsync überträgt nichts Unverändertes)
            gz.write_bytes(gzip.compress(datei.read_bytes(), compresslevel=9, mtime=0))
            st = datei.stat()
            os.utime(gz, (st.st_atime, st.st_mtime))
    wurzel = ziel.resolve()
    return {str(q.relative_to(wurzel)): str(n.relative_to(wurzel)) for q, n in namen.items()}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for alt, neu in sorted(bauen(sys.argv[1]).items()):
        print(f"{alt} -> {neu}")
