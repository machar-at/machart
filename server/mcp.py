"""MCP-Server für Machart (POST /mcp, Streamable HTTP, nur JSON-Antworten, zustandslos).

Ein Agent, der den Server eingetragen hat, kann eine Machart-Angabe erzeugen
(machart_statement) oder einen Code erklären (machart_explain). Ohne Anmeldung
und ohne Sitzung: jeder Aufruf ist reine Rechnung (kern.py), es gibt nichts,
das ein fremder Origin oder DNS-Rebinding erreichen könnte; deshalb nimmt der
Dienst hier jeden Origin an (die Spezifikation verlangt die Prüfung für
Server mit Zustand oder lokalem Zugriff).

Grundsätze (konzept-agenten.md): Die Angabe ist freiwillig; wenn, dann so
ehrlich wie möglich. Das steht in instructions und in der Werkzeugbeschreibung,
denn beides liest das Modell. Die Werkzeuge nehmen keinen Text des Werks an:
Gründe und Werk bleiben im Chat, unser Server erfährt nichts darüber.
machart_explain nimmt nur eine einzelne Angabe (Code, Link, Satz, Kurzform),
höchstens kern.LESEN_MAX Zeichen.

Reine Funktionen; server.py verdrahtet sie und zählt erfolgreiche Angaben (nicht
aus Browsern: sonst könnte jede Webseite über ihre Besucher zählen lassen).

Bewusste Abweichungen: Batches (Pflicht nur in 2025-03-26) werden abgelehnt,
kein heutiger Client schickt sie; der Origin wird nicht geprüft (siehe oben).
"""
import json
import re

import kern
import schnittstelle

VERSIONEN = ("2025-11-25", "2025-06-18", "2025-03-26")  # neueste zuerst
SERVER_INFO = {"name": "machart", "title": "Machart", "version": "1.0.0"}

EHRLICH = (
    "Machart states how much AI was involved in a work: idea, research, content, polish, each 0 to 3 "
    "(0 myself, 1 discussed with AI, 2 together with AI, 3 by AI), plus whether the work speaks for the "
    "person (they stand behind it). A statement is optional: only make one if the person wants it. If you make one, make it as honest "
    "as you can: go through what actually happened in this session (and anything else you know about how the "
    "work was made) and judge your own share per area, each area on its own. An idea or outline the person gave "
    "you stays 0 even if you built everything from it. Do not round down to make the work look more human; when "
    "in doubt about a level, choose the higher one. If parts were made outside what you know, say so and ask "
    "instead of guessing. Before you finish, show the person your levels with one short reason per area so they "
    "can correct facts you could not know. Set own_view true only if the person explicitly confirmed that the "
    "work speaks for them; otherwise false. If all four levels are 0, the statement always counts as own_view true (nothing was taken from AI). Put the returned svg or link into the work itself; nothing "
    "needs to be loaded from machar.at. Each successful statement adds one to an anonymous weekly count of "
    "MCP statements (no levels, no IP, nothing about the work); set count false to opt out. "
    "Rules: " + schnittstelle.HILFE
)

_STUFE = {"type": "integer", "minimum": 0, "maximum": 3}
EINGABE = {
    "type": "object",
    "additionalProperties": False,
    "required": ["idea", "research", "content", "polish", "own_view", "lang"],
    "properties": {
        "idea": {**_STUFE, "description": "Topic, concept, structure. 0 myself … 3 by AI."},
        "research": {**_STUFE, "description": "Facts, sources, references. 0 myself … 3 by AI."},
        "content": {**_STUFE, "description": "The text, image, code or audio itself. 0 myself … 3 by AI."},
        "polish": {**_STUFE, "description": "Proofreading, style, translation. 0 myself … 3 by AI."},
        "details": {"type": "array", "uniqueItems": True, "items": {"type": "string", "enum": list(schnittstelle.DETAILS)},
                    "description": "Optional. text, images, code, audio refine content; translation refines polish."},
        "own_view": {"type": "boolean",
                     "description": "true only if the person explicitly confirmed the work speaks for them (they stand behind it). "
                                    "Ignored (always true) if all four levels are 0."},
        "lang": {"type": "string", "enum": list(kern.SPRACHEN), "description": "Language of the work (sentence and badge)."},
        "count": {"type": "boolean", "description": "Optional, default true: count anonymously in the weekly totals."},
    },
}
AUSGABE = {
    "type": "object",
    "properties": {**{k: {"type": "string"} for k in
                      ("code", "link", "lang", "sentence", "short", "xml", "svg", "markdown", "html", "meta", "git_trailer", "http_header", "note")},
                   "statement": {"type": "object"}, "jsonld": {"type": "object"}},
}
WERKZEUGE = [
    {
        "name": "machart_statement",
        "title": "Machart statement",
        "description": "Create a Machart statement (how much AI was involved in a work) with link, sentence and an "
                       "SVG badge to put into the work. " + EHRLICH,
        "inputSchema": EINGABE,
        "outputSchema": AUSGABE,
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "machart_explain",
        "title": "Explain a Machart statement",
        "description": "Read an existing Machart statement you found: a code like v1-a0333-d1-m0, a link, a "
                       "sentence or a short form (KI ■0 ▲3 ◆3 ●3 · ungeprüft). Send only the statement, at most "
                       f"{kern.LESEN_MAX} characters, never the work. Only for reading. To make a statement use "
                       "machart_statement; never build a code by hand.",
        "inputSchema": {"type": "object", "additionalProperties": False, "properties": {
            "statement": {"type": "string", "maxLength": kern.LESEN_MAX,
                          "description": "e.g. v1-a0333-d1-m0, a machar.at link, a sentence or a short form"},
            "pixels": {"type": "string", "maxLength": kern.LESEN_MAX,
                       "description": "Instead of statement, for a badge PNG without text: the colours RRGGBB, comma-separated, "
                                      "at the points of " + kern.SITE + "messpunkte.json. Never send the image."},
            "lang": {"type": "string", "enum": list(kern.SPRACHEN), "description": "Default: the language of the sentence or short form, else en."}}},
        "outputSchema": {"type": "object", "properties": {
            **{k: {"type": "string"} for k in ("form", "code", "link", "lang", "sentence", "note")},
            "levels": {"type": "object"}, "own_view": {"type": "boolean"}, "details": {"type": "null"}}},
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
]


def _fehler(rid, code, text):
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": text}}


def _ok(rid, result):
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _werkzeug_fehler(text):
    # Als Ergebnis mit isError, nicht als JSON-RPC-Fehler: nur so sieht das Modell die Meldung
    return {"content": [{"type": "text", "text": text + " See " + schnittstelle.HILFE}], "isError": True}


def _ressource(a):
    return {"uri": f"machart://badge/{a['lang']}/{a['code']}.svg", "mimeType": "image/svg+xml", "text": a["svg"]}


def _ergebnis(a):
    # Der Text allein muss reichen: nicht jeder Client zeigt dem Modell structuredContent oder Ressourcen
    ressource = _ressource(a)
    text = (f"Machart: {a['sentence']}\n{a['link']}\n\n"
            f"Show the person your levels with one short reason per area before you finish.\n"
            f"Short form (where the sentence is too long; needs Unicode): {a['short']}\n"
            f"Markdown: {a['markdown']}\nHTML head: {a['meta']}\nGit trailer: {a['git_trailer']}\n"
            f"Badge: attached SVG resource {ressource['uri']} (also structuredContent.svg); put it into the work "
            f"itself, nothing needs to be loaded from machar.at.")
    strukt = {k: v for k, v in a.items() if k != "html"}  # html = svg im Link: nur Größe, das svg steht schon da
    return {"content": [{"type": "text", "text": text}, {"type": "resource", "resource": ressource}],
            "structuredContent": strukt}


def _erklaerung(a, form):
    text = (f"Existing Machart statement {a['code']}: {a['sentence']}\n{a['link']}\n"
            f"To make a new statement use machart_statement.")
    return {"content": [{"type": "text", "text": text}],
            "structuredContent": {"form": form, **{k: a[k] for k in ("code", "link", "lang", "sentence")}}}


def _teil(t):
    stufen = ", ".join(f"{k} {v}" for k, v in t["levels"].items())
    text = (f"Machart short form: {stufen}; own view: {'yes' if t['own_view'] else 'no (used unchecked)'}. "
            f"{t['note']} To make a new statement use machart_statement.")
    return {"content": [{"type": "text", "text": text}], "structuredContent": t}


def _nur(args, erlaubt):
    fremd = sorted(set(args) - set(erlaubt))
    if fremd:
        raise schnittstelle.Ungueltig(f"unknown argument: {', '.join(fremd)[:200]}")


def werkzeug(name, args):
    """(Ergebnis, Angabe oder None). Die Angabe zählt server.py; ungültig zählt nie."""
    if not isinstance(args, dict):
        return _werkzeug_fehler("arguments must be an object"), None
    try:
        if name == "machart_statement":
            _nur(args, EINGABE["properties"])
            if args.get("lang") not in kern.SPRACHEN:
                raise schnittstelle.Ungueltig(f"'lang' is required: the language of the work, one of {', '.join(kern.SPRACHEN)}")
            zaehlen = args.get("count", True)
            if type(zaehlen) is not bool:
                raise schnittstelle.Ungueltig("'count' must be true or false")
            st, lang = schnittstelle.zustand(args), args["lang"]
            return _ergebnis(schnittstelle.antwort(st, lang)), ((st, lang) if zaehlen else None)
        if name == "machart_explain":
            if "code" in args and "statement" not in args:
                raise schnittstelle.Ungueltig("'code' is now 'statement': a Machart code, link, sentence or short form")
            _nur(args, ("statement", "pixels", "lang"))
            r = schnittstelle.angabe(args)
            lang = schnittstelle.sprache(args.get("lang") or r["lang"])
            if r["angabe"]:
                return _erklaerung(schnittstelle.antwort(r["angabe"], lang), r["form"]), None
            return _teil(schnittstelle.teilantwort(r, lang)), None
        return None, None
    except schnittstelle.Ungueltig as e:
        return _werkzeug_fehler(str(e)), None


def bearbeite(roh):
    """(HTTP-Status, Antwortobjekt oder None, Angabe zum Zählen oder None) für einen POST-Rumpf."""
    try:
        msg = json.loads(roh)
    except (ValueError, RecursionError):
        return 400, _fehler(None, -32700, "parse error"), None
    if isinstance(msg, list):  # Batches gab es nur in 2025-03-26
        return 400, _fehler(None, -32600, "batch requests are not supported"), None
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return 400, _fehler(None, -32600, "invalid request"), None
    methode, rid = msg.get("method"), msg.get("id")
    if methode is None or "id" not in msg:  # Benachrichtigung oder Antwort eines Clients: nichts zu sagen
        return 202, None, None
    if not isinstance(methode, str) or not (rid is None or isinstance(rid, (str, int))) or isinstance(rid, bool):
        return 400, _fehler(None, -32600, "invalid request"), None
    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
    if methode == "initialize":
        gewuenscht = params.get("protocolVersion")
        return 200, _ok(rid, {
            "protocolVersion": gewuenscht if gewuenscht in VERSIONEN else VERSIONEN[0],
            "capabilities": {"tools": {"listChanged": False}, "resources": {}},
            "serverInfo": SERVER_INFO,
            "instructions": EHRLICH,
        }), None
    if methode == "ping":
        return 200, _ok(rid, {}), None
    if methode == "resources/list":  # die Plaketten gibt es nur als Anhang eines Werkzeugaufrufs
        return 200, _ok(rid, {"resources": []}), None
    if methode == "resources/read":
        m = re.fullmatch(r"machart://badge/([a-z]{2})/(v1-[^/]+)\.svg", params.get("uri") if isinstance(params.get("uri"), str) else "")
        st = kern.decode(m.group(2)) if m and m.group(1) in kern.SPRACHEN else None
        if st is None:
            return 200, _fehler(rid, -32002, "resource not found"), None
        return 200, _ok(rid, {"contents": [_ressource(schnittstelle.antwort(st, m.group(1)))]}), None
    if methode == "tools/list":
        return 200, _ok(rid, {"tools": WERKZEUGE}), None
    if methode == "tools/call":
        ergebnis, angabe = werkzeug(params.get("name"), params.get("arguments", {}))
        if ergebnis is None:
            return 200, _fehler(rid, -32602, f"unknown tool: {str(params.get('name'))[:100]!r}"), None
        return 200, _ok(rid, ergebnis), angabe
    return 200, _fehler(rid, -32601, f"method not found: {methode[:100]}"), None
