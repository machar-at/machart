"""Kern von Machart ohne Browser: Code lesen und bauen, Satz und Plakette.

Plakette und Wörter kommen aus server/machart_daten.json, das
werkzeuge/kern-bauen.py aus web/app.js erzeugt (in Chromium, nur dort gibt es
die echte Textmessung). Hier wird nur zusammengesetzt. Dasselbe Skript prüft
für alle 10 975 Angaben je Sprache, dass plakette() und satz() Byte für Byte
dem entsprechen, was badge() und sentence() im Browser liefern.

Nur Python-Standardbibliothek.
"""
import hashlib
import json
import os
import re

SITE = "https://machar.at/"
# MACHART_DATEN nur für kern-bauen.py (prüft eine Probedatei, bevor sie die echte ersetzt)
DATEN_PFAD = os.environ.get("MACHART_DATEN") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "machart_daten.json")
SUB_CAT = (2, 2, 2, 2, 3)  # wie in app.js: Unterpunkte 0–3 gehören zu Inhalt, 4 zu Schliff
CODE = re.compile(r"^#?v1-a([0-3]{4})-d([0-9a-fA-F]{1,2})-m([01])$")  # a areas, d details, m mine

with open(DATEN_PFAD, encoding="utf-8") as f:
    DATEN = json.load(f)
SPRACHEN = tuple(DATEN["sprachen"])


def esc(s):
    """Wie esc() in app.js."""
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def clean(c, k, p):
    """Wie clean() in app.js: Bits eines Bereichs auf 0 fallen weg."""
    maske = sum(1 << j for j, cat in enumerate(SUB_CAT) if c[cat])
    # Alles selbst: nichts von KI übernommen, also immer p1 (wie clean() in app.js)
    return tuple(c), k & maske, 1 if not any(c) else p


def decode(code):
    """Angabe aus dem Code (großzügig: Großbuchstaben, Leerraum, überzählige Bits) oder None."""
    m = CODE.match((code or "").strip().lower())
    if not m:
        return None
    return clean([int(x) for x in m.group(1)], int(m.group(2), 16) & 31, int(m.group(3)))


def encode(st):
    c, k, p = st
    return f"v1-a{''.join(map(str, c))}-d{k:x}-m{p}"


def link(st):
    return f"{SITE}zeige.html#{encode(st)}"


def _subs(st, i, w):
    return [w["subs"][j] for j, cat in enumerate(SUB_CAT) if cat == i and st[1] >> j & 1]


def satz(st, lang):
    """Wie sentence() in app.js."""
    w = DATEN["sprachen"][lang]["woerter"]
    c, _, p = st
    own = " " + (w["ok"] if p else w["notOk"])
    if not any(c):
        return w["none"] + own
    klammer = lambda subs: " (" + ", ".join(subs) + ")" if subs else ""
    if len(set(c)) == 1:  # alle vier gleich: „Alles von KI (Text, Übersetzung).“
        return w["all"] + " " + w["lv"][c[0]] + klammer([x for i in range(4) for x in _subs(st, i, w)]) + "." + own
    # gleiche Stufen zusammen, die meiste KI zuerst, Unterpunkte am Bereich
    teile = []
    for v in (3, 2, 1, 0):
        bereiche = [w["cats"][i] + klammer(_subs(st, i, w)) for i in range(4) if c[i] == v]
        if bereiche:
            teile.append(", ".join(bereiche) + w["colon"] + w["lv"][v])
    return "; ".join(teile) + "." + own


KURZ = "■▲◆●"  # wie SHORT in app.js: Quadrat Idee, Dreieck Recherche, Raute Inhalt, Kreis Schliff


def kurz(st, lang):
    """Wie short() in app.js: „KI ■0 ▲3 ◆3 ●3 · ungeprüft“."""
    w = DATEN["sprachen"][lang]["woerter"]
    c, _, p = st
    return w["ki"] + " " + " ".join(f + str(v) for f, v in zip(KURZ, c)) + " · " + w["resp"][p]


def plakette(st, lang):
    """Die Plakette als SVG-Text, wie badge(st, lang) ohne Links."""
    b = DATEN["sprachen"][lang]
    alles = esc(satz(st, lang))  # der Satz nennt die Unterpunkte schon, desc wiederholt sie nicht
    c, _, p = st
    return (b["kopf"] + alles + '">'
            + "<title>" + alles + "</title><desc>" + alles + "</desc>"
            + b["rahmen"] + "<g><title>" + alles + "</title>" + b["f0"] + "</g>" + b["linie1"]
            + "".join(b["felder"][i][v] for i, v in enumerate(c))
            + b["linie5"] + b["sicht"][p] + "</svg>")


def app_js_passt(app_js_pfad):
    """True, wenn die Bausteine zum aktuellen app.js und zu schrift.js daneben gehören
    (die Plakette hängt an beiden; sonst kern-bauen.py laufen lassen)."""
    def pruefsumme(pfad):
        with open(pfad, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    schrift = os.path.join(os.path.dirname(app_js_pfad), "schrift.js")
    return (pruefsumme(app_js_pfad) == DATEN["app_js_sha256"]
            and os.path.exists(schrift) and pruefsumme(schrift) == DATEN.get("schrift_js_sha256"))
