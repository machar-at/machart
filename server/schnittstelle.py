"""Schnittstellen für Programme und Agenten: JSON-API (GET /api/v1) und MCP (POST /mcp).

Reine Funktionen ohne HTTP und ohne Datenbank; server.py verdrahtet sie. Die
API rechnet nur und zählt nie (GET wird von Crawlern und Link-Vorschauen
abgerufen). Schlüssel englisch wie web/schema/v1.json. Konzept:
doku/konzept-agenten.md. Fehlermeldungen sind englisch und sagen, was erlaubt
ist: Agenten lernen aus ihnen.
"""
import re
import urllib.parse

import kern

BEREICHE = ("idea", "research", "content", "polish")
DETAILS = ("text", "images", "code", "audio", "translation")  # Bits 1, 2, 4, 8, 16
HILFE = kern.SITE + "llms.txt"
XML_NS = "https://machar.at/ns/v1"
KEIN_CODE = "not a Machart code; expected v1-a<4 digits 0-3>-d<hex>-m<0|1>"
KEINE_ANGABE = ("not a Machart statement; expected a v1 code, link, sentence or short form, complete and word for word "
                "(in a URL encode # as %23)")


class Ungueltig(ValueError):
    """Eingabe passt nicht; die Meldung geht so an den Aufrufer."""


def zustand(eingabe):
    """Angabe aus einem Objekt nach dem JSON-Schema (Werte wie aus JSON oder Query-Text)."""
    c = []
    for b in BEREICHE:
        v = eingabe.get(b)
        if isinstance(v, str) and v in ("0", "1", "2", "3"):  # nicht isdigit(): „²“ und „٣“ zählen dort auch
            v = int(v)
        if type(v) is not int or not 0 <= v <= 3:
            raise Ungueltig(f"'{b}' must be 0, 1, 2 or 3 (0 myself, 1 discussed with AI, 2 together with AI, 3 by AI)")
        c.append(v)
    roh = eingabe.get("details", [])
    if isinstance(roh, str):
        roh = [d for d in roh.split(",") if d]
    if not isinstance(roh, list) or any(d not in DETAILS for d in roh):
        raise Ungueltig(f"'details' must be a list of {', '.join(DETAILS)}")
    if len(set(roh)) != len(roh):  # sonst ergäbe die Summe der Bits still einen anderen Unterpunkt
        raise Ungueltig("'details' lists an item twice")
    sicht = eingabe.get("own_view")
    if isinstance(sicht, str):
        sicht = {"true": True, "1": True, "false": False, "0": False}.get(sicht.lower())
    if type(sicht) is not bool:
        raise Ungueltig("'own_view' is required: true only if the person confirmed the work speaks for them, "
                        "otherwise false")
    k = sum(1 << DETAILS.index(d) for d in roh)  # ohne Doppelte (oben geprüft) dasselbe wie ODER
    return kern.clean(c, k, int(sicht))


def sprache(lang):
    lang = lang or "en"
    if lang not in kern.SPRACHEN:
        raise Ungueltig(f"'lang' must be one of {', '.join(kern.SPRACHEN)}")
    return lang


def antwort(st, lang, svg=False):
    """Alles, was man zum Einbinden braucht; nichts davon lädt etwas von machar.at nach.

    Das SVG (16 KB, zehnmal so viel wie alles andere) nur auf Wunsch: Agenten lesen die Antwort mit."""
    code, link, satz = kern.encode(st), kern.link(st), kern.satz(st, lang)
    details = [d for j, d in enumerate(DETAILS) if st[1] >> j & 1]
    a = {
        "code": code,
        "link": link,
        "lang": lang,
        "sentence": satz,
        "short": kern.kurz(st, lang),
        "statement": {**dict(zip(BEREICHE, st[0])), "details": details, "own_view": bool(st[2])},
        "markdown": f"[Machart: {satz}]({link})",
        "meta": f'<meta name="machart" content="{code}">',
        "git_trailer": f"Machart: {link}",
        "comment": f"Machart: {link}",  # Kommentarzeile oben in einer einzeln weitergegebenen Code-Datei
        "http_header": f"Machart: {code}",
        "jsonld": jsonld(st, lang, code, link, satz, details),
        "xml": xml(st, lang, code, link, satz, details),
    }
    if svg:
        a["svg"] = kern.plakette(st, lang)
    return a


def lesen(text):
    """Eine Angabe in irgendeiner Form (Code, Link, Satz, Kurzform) lesen, siehe kern.lesen.

    Nur eine Angabe, höchstens kern.LESEN_MAX Zeichen: Text eines Werks nimmt der Server nicht."""
    if not isinstance(text, str) or not text.strip():
        raise Ungueltig("'statement' is required: a Machart code, link, sentence or short form")
    if len(text) > kern.LESEN_MAX:
        raise Ungueltig(f"'statement' is longer than {kern.LESEN_MAX} characters; send only the statement, never the work")
    if len({kern.decode(m.group(0)) for m in kern.CODE_IM_TEXT.finditer(text)}) > 1 or text.count(kern.KURZ[0]) > 1:  # nicht still die erste nehmen
        raise Ungueltig("more than one statement; send one at a time")
    r = kern.lesen(text)
    if r is None:
        raise Ungueltig(KEINE_ANGABE)
    return r


def pixel(text):
    """Farben einer PNG-Datei der Plakette an den Punkten aus web/messpunkte.json (RRGGBB, mit Komma)."""
    if not isinstance(text, str) or len(text) > kern.LESEN_MAX or not re.fullmatch(r"[0-9a-fA-F]{6}(,[0-9a-fA-F]{6})*", text):
        raise Ungueltig("'pixels' must be the colours RRGGBB, comma-separated, at the points of " + kern.SITE + "messpunkte.json")
    r = kern.pixel_lesen([tuple(bytes.fromhex(t)) for t in text.split(",")])
    if r is None:
        raise Ungueltig("these colours are not an unchanged Machart badge PNG (808 x 124); nothing is guessed")
    stufen, p = r["stufen"], r["meins"]
    # Unterpunkte nur bei Inhalt und Schliff: sind beide 0, steht der Code fest (wie bei der Kurzform)
    return {"form": "pixels", "angabe": None if stufen[2] or stufen[3] else kern.clean(stufen, 0, p),
            "stufen": stufen, "meins": p, "lang": None}


def angabe(q):
    """Eine Angabe aus 'statement' oder aus den Farben in 'pixels', nie aus beiden (API und MCP)."""
    if "pixels" in q and "statement" in q:
        raise Ungueltig("give either 'statement' or 'pixels', not both")
    return pixel(q["pixels"]) if "pixels" in q else lesen(q.get("statement"))


def teilantwort(r, lang):
    """Antwort für eine Kurzform: Stufen und eigene Sicht stehen fest, die Unterpunkte nicht.
    Aufbau wie antwort(): Unbekanntes ist null, nicht anders benannt."""
    return {"form": r["form"], "code": None, "lang": lang,
            "statement": {**dict(zip(BEREICHE, r["stufen"])), "details": None, "own_view": bool(r["meins"])},
            "note": ("The badge image" if r["form"] == "pixels" else "A short form")
                    + " leaves out the details, so details and code are null; levels and own_view are certain."}


def jsonld(st, lang, code, link, satz, details):
    """schema.org (in <script type="application/ld+json"> oder vorhandenes JSON-LD), strukturiert: der Code
    mit Link und Satz als identifier (gilt für jedes Thing), dann in additionalProperty je Bereich die Stufe
    (0–3, Beschriftung in der Sprache), Unterpunkte und eigene Sicht; propertyID je Feld unter XML_NS.
    additionalProperty kennt schema.org nur für Product, Place u. a.: der Validator warnt, Suchmaschinen
    übergehen es (so steht es in der Spezifikation)."""
    w = kern.DATEN["sprachen"][lang]["woerter"]
    wert = lambda name, value, **mehr: {"@type": "PropertyValue", "propertyID": f"{XML_NS}#{name}", "name": "Machart " + name, "value": value, **mehr}
    return {"@context": "https://schema.org", "@type": "CreativeWork",
            "identifier": wert("statement", code, url=link, description=satz), "additionalProperty": [
        *[wert(b, v, minValue=0, maxValue=3, description=w["cats"][i] + w["colon"] + w["lv"][v])
          for i, (b, v) in enumerate(zip(BEREICHE, st[0]))],
        wert("details", details),
        wert("own_view", bool(st[2]), description=w["resp"][st[2]]),
    ]}


def xml(st, lang, code, link, satz, details):
    """Gültig nach schema/v1.xsd (Namensraum XML_NS); Unterpunkte als leere Elemente in Bit-Reihenfolge."""
    return (f'<machart xmlns="{XML_NS}" code="{code}">'
            + "".join(f"<{b}>{v}</{b}>" for b, v in zip(BEREICHE, st[0]))
            + "<details>" + "".join(f"<{d}/>" for d in details) + "</details>"
            + f"<own_view>{'true' if st[2] else 'false'}</own_view>"
            + f'<sentence lang="{lang}">{kern.esc(satz)}</sentence><link>{kern.esc(link)}</link></machart>')


def mit_svg(q):
    """svg=1: Antwort mit der Plakette als SVG."""
    v = q.get("svg", "0")
    if v not in ("0", "1"):
        raise Ungueltig("'svg' must be 0 or 1 (1: include the badge as SVG)")
    return v == "1"


def query_kanonisch(lang, svg):
    return f"lang={lang}" + ("&svg=1" if svg else "")


def umleitung(code, lang, svg):
    return 301, {"location": f"/api/v1/{code}?{query_kanonisch(lang, svg)}", "help": HILFE}


def api(pfad, query):
    """(Status, Objekt) für GET /api/v1?… und GET /api/v1/<code>.

    Bei /api/v1/<code> großzügig (Großbuchstaben, überzählige Bits, Leerraum,
    %-Kodierung, Sprache weggelassen), aber gerechnet wird nur die kanonische URL
    /api/v1/<code>?lang=xx, mit SVG /api/v1/<code>?lang=xx&svg=1 (Sprache immer ausgeschrieben, wie in llms.txt): alles
    andere bekommt 301 dorthin (Objekt mit "location"). nginx hält die URL roh als
    Schlüssel; so liegt jede Angabe je Sprache nur einmal im Zwischenspeicher.
    /api/v1?… (Angabe aus Feldern) wird nur geprüft und leitet immer per 301 auf
    dieselbe kanonische URL: Reihenfolge und Schreibweise der Felder kosten so nur
    eine kleine Umleitung, gerechnet und gespeichert wird die Antwort einmal."""
    try:
        q = urllib.parse.parse_qs(query, keep_blank_values=True)
        doppelt = [k for k, v in q.items() if len(v) > 1]
        if doppelt:
            raise Ungueltig(f"parameter given twice: {', '.join(doppelt)}")
        q = {k: v[0] for k, v in q.items()}
        if pfad == "/api/v1":
            erlaubt = set(BEREICHE) | {"details", "own_view", "lang", "svg"}
            fremd = sorted(set(q) - erlaubt)
            if fremd:
                raise Ungueltig(f"unknown parameter: {', '.join(fremd)}; allowed: {', '.join(sorted(erlaubt))}")
            return umleitung(kern.encode(zustand(q)), sprache(q.get("lang")), mit_svg(q))
        if pfad == "/api/v1/explain":
            # Eine Angabe in irgendeiner Form: mit Code (auch aus dem Satz) 301 auf dessen kanonische
            # URL, Sprache des Satzes, wenn keine gewünscht ist; die Kurzform hat keinen Code.
            # Oder die Farben einer PNG-Datei an den Messpunkten (pixels=), nie das Bild selbst.
            fremd = sorted(set(q) - {"statement", "pixels", "lang", "svg"})
            if fremd:
                raise Ungueltig(f"unknown parameter: {', '.join(fremd)}; allowed: statement or pixels, lang, svg")
            r = angabe(q)
            lang, svg = sprache(q.get("lang") or r["lang"]), mit_svg(q)
            if r["angabe"]:
                return umleitung(kern.encode(r["angabe"]), lang, svg)
            return 200, teilantwort(r, lang)
        if pfad.startswith("/api/v1/"):
            fremd = sorted(set(q) - {"lang", "svg"})
            if fremd:
                raise Ungueltig(f"unknown parameter: {', '.join(fremd)}; allowed: lang, svg")
            roh = pfad[len("/api/v1/"):]
            st = kern.decode(urllib.parse.unquote(roh))
            if st is None:
                raise Ungueltig(KEIN_CODE)
            code, lang, svg = kern.encode(st), sprache(q.get("lang")), mit_svg(q)
            if roh != code or query != query_kanonisch(lang, svg):  # roh: wie nginx die URL sieht
                return umleitung(code, lang, svg)
            return 200, antwort(st, lang, svg)
        return 404, {"error": "not found", "help": HILFE}
    except Ungueltig as e:
        return 400, {"error": str(e), "help": HILFE}
