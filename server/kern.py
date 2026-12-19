"""Kern von Machart ohne Browser: Code lesen und bauen, Satz und Plakette.

Plakette und Wörter kommen aus server/machart_daten.json, das
werkzeuge/kern-bauen.py aus web/app.js erzeugt (in Chromium, nur dort gibt es
die echte Textmessung). Hier wird nur zusammengesetzt. Dasselbe Skript prüft
für alle 10 975 Angaben je Sprache, dass plakette() und satz() Byte für Byte
dem entsprechen, was badge() und sentence() im Browser liefern.

Nur Python-Standardbibliothek.
"""
import functools
import hashlib
import json
import os
import re
import threading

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


# --- Rückrichtung: eine Angabe in irgendeiner Form lesen (Vikunja 1395) -------------------------
LESEN_MAX = 400  # eine Angabe ist kurz; mehr nimmt der Server nicht (kein Text des Werks)
CODE_IM_TEXT = re.compile(r"(?<![0-9a-z])v1-a[0-3]{4}-d[0-9a-f]{1,2}-m[01](?![0-9a-z])", re.I)


def angaben():
    """Alle kanonischen Angaben (10 975) in fester Reihenfolge: Bits nur für Bereiche über 0,
    alles selbst nur mit p1. Bewusst ohne clean(): kern-bauen.py prüft decode()/clean() daran."""
    for n in range(256):
        c = (n >> 6 & 3, n >> 4 & 3, n >> 2 & 3, n & 3)
        maske = sum(1 << j for j, cat in enumerate(SUB_CAT) if c[cat])
        for k in range(32):
            if k & ~maske:
                continue
            for p in ((1,) if not any(c) else (0, 1)):
                yield c, k, p


def _rein(t):
    """Leerraum vereinheitlichen: Kopieren macht aus dem geschützten Leerzeichen (fr „ :“) oft ein normales."""
    return " ".join(t.split()).replace("\u2019", "'")  # auch ’ und ' gleich (fr „l’IA“)


_saetze_bauen = threading.Lock()


@functools.cache
def _saetze():
    return {_rein(satz(st, lang)): (st, lang) for lang in SPRACHEN for st in angaben()}


def saetze():
    """Satz → (Angabe, Sprache) für alle Angaben in allen Sprachen; einmal gebaut (Sekunden, ~35 MB).
    Die Sperre hält gleichzeitige erste Anfragen davon ab, die Tabelle mehrfach zu bauen;
    server.py baut sie beim Start im Hintergrund."""
    with _saetze_bauen:
        return _saetze()


def lesen(text):
    """Eine Angabe aus Code, Link (Markdown, Meta-Tag, Trailer …), Satz oder Kurzform.

    Gibt {"form", "angabe" oder None, "stufen", "meins", "lang" oder None} zurück, None wenn
    nichts erkannt ist. Die Kurzform nennt keine Unterpunkte: dann ist "angabe" None (Code
    unbekannt), "stufen" und "meins" stehen fest."""
    m = CODE_IM_TEXT.search(text)
    if m:
        st = decode(m.group(0))
        return {"form": "code", "angabe": st, "stufen": st[0], "meins": st[2], "lang": None}
    rein = _rein(text)
    if rein.lower().startswith("machart:"):
        rein = rein[len("machart:"):].strip()
    treffer = saetze().get(rein)
    if treffer:
        st, lang = treffer
        return {"form": "sentence", "angabe": st, "stufen": st[0], "meins": st[2], "lang": lang}
    for lang in SPRACHEN:
        w = DATEN["sprachen"][lang]["woerter"]
        muster = (re.escape(w["ki"]) + "".join(f" {re.escape(f)}([0-3])" for f in KURZ)
                  + " · (" + "|".join(re.escape(r) for r in w["resp"]) + r")(?!\w)")  # Satzzeichen danach erlaubt, nur kein angehängtes Wort
        m = re.search(muster, rein)
        if m:
            stufen = tuple(int(m.group(i)) for i in range(1, 5))
            meins = 1 if not any(stufen) else w["resp"].index(m.group(5))
            # Unterpunkte gibt es nur bei Inhalt und Schliff: sind beide 0, steht der Code fest
            angabe = clean(stufen, 0, meins) if not (stufen[2] or stufen[3]) else None
            return {"form": "short", "angabe": angabe, "stufen": stufen, "meins": meins, "lang": lang}
    return None


def app_js_passt(app_js_pfad):
    """True, wenn die Bausteine zum aktuellen app.js und zu schrift.js daneben gehören
    (die Plakette hängt an beiden; sonst kern-bauen.py laufen lassen)."""
    def pruefsumme(pfad):
        with open(pfad, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    schrift = os.path.join(os.path.dirname(app_js_pfad), "schrift.js")
    return (pruefsumme(app_js_pfad) == DATEN["app_js_sha256"]
            and os.path.exists(schrift) and pruefsumme(schrift) == DATEN.get("schrift_js_sha256"))
