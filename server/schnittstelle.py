"""Schnittstellen für Programme und Agenten: JSON-API (GET /api/v1) und MCP (POST /mcp).

Reine Funktionen ohne HTTP und ohne Datenbank; server.py verdrahtet sie. Die
API rechnet nur und zählt nie (GET wird von Crawlern und Link-Vorschauen
abgerufen). Schlüssel englisch wie web/schema/v1.json. Konzept:
konzept-agenten.md. Fehlermeldungen sind englisch und sagen, was erlaubt
ist: Agenten lernen aus ihnen.
"""
import urllib.parse

import kern

BEREICHE = ("idea", "research", "content", "polish")
DETAILS = ("text", "images", "code", "audio", "translation")  # Bits 1, 2, 4, 8, 16
HILFE = kern.SITE + "llms.txt"
KEIN_CODE = "not a Machart code; expected v1-a<4 digits 0-3>-d<hex>-m<0|1>"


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


def antwort(st, lang):
    """Alles, was man zum Einbinden braucht; nichts davon lädt etwas von machar.at nach."""
    code, link, satz = kern.encode(st), kern.link(st), kern.satz(st, lang)
    svg = kern.plakette(st, lang)
    return {
        "code": code,
        "link": link,
        "lang": lang,
        "sentence": satz,
        "short": kern.kurz(st, lang),
        "statement": {**dict(zip(BEREICHE, st[0])),
                      "details": [d for j, d in enumerate(DETAILS) if st[1] >> j & 1], "own_view": bool(st[2])},
        "svg": svg,
        "markdown": f"[Machart: {satz}]({link})",
        "html": f'<a href="{kern.esc(link)}">{svg}</a>',
        "meta": f'<meta name="machart" content="{code}">',
        "git_trailer": f"Machart: {code}",
        "http_header": f"Machart: {code}",
        "note": "Put the svg into the work itself (file or inline); do not load anything from machar.at.",
    }


def umleitung(code, lang):
    return 301, {"location": f"/api/v1/{code}?lang={lang}", "help": HILFE}


def api(pfad, query):
    """(Status, Objekt) für GET /api/v1?… und GET /api/v1/<code>.

    Bei /api/v1/<code> großzügig (Großbuchstaben, überzählige Bits, Leerraum,
    %-Kodierung, Sprache weggelassen), aber gerechnet wird nur die kanonische URL
    /api/v1/<code>?lang=xx (Sprache immer ausgeschrieben, wie in llms.txt): alles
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
            erlaubt = set(BEREICHE) | {"details", "own_view", "lang"}
            fremd = sorted(set(q) - erlaubt)
            if fremd:
                raise Ungueltig(f"unknown parameter: {', '.join(fremd)}; allowed: {', '.join(sorted(erlaubt))}")
            return umleitung(kern.encode(zustand(q)), sprache(q.get("lang")))
        if pfad.startswith("/api/v1/"):
            fremd = sorted(set(q) - {"lang"})
            if fremd:
                raise Ungueltig(f"unknown parameter: {', '.join(fremd)}; allowed: lang")
            roh = pfad[len("/api/v1/"):]
            st = kern.decode(urllib.parse.unquote(roh))
            if st is None:
                raise Ungueltig(KEIN_CODE)
            code, lang = kern.encode(st), sprache(q.get("lang"))
            if roh != code or query != f"lang={lang}":  # roh: wie nginx die URL sieht
                return umleitung(code, lang)
            return 200, antwort(st, lang)
        return 404, {"error": "not found", "help": HILFE}
    except Ungueltig as e:
        return 400, {"error": str(e), "help": HILFE}
