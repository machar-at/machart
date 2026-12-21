"""MCP-Server für Machart (POST /mcp, Streamable HTTP, nur JSON-Antworten, zustandslos).

Ein Agent, der den Server eingetragen hat, kann eine Machart-Angabe erzeugen
(machart_statement) oder einen Code erklären (machart_explain). Ohne Anmeldung
und ohne Sitzung: jeder Aufruf ist reine Rechnung (kern.py), es gibt nichts,
das ein fremder Origin oder DNS-Rebinding erreichen könnte; deshalb nimmt der
Dienst hier jeden Origin an (die Spezifikation verlangt die Prüfung für
Server mit Zustand oder lokalem Zugriff).

Grundsätze (doku/konzept-agenten.md): Die Angabe ist freiwillig; wenn, dann so
ehrlich wie möglich. Das steht in der Werkzeugbeschreibung, denn die liest das
Modell (instructions fasst nur zusammen). Die Werkzeuge nehmen keinen Text des Werks an:
Gründe und Werk bleiben im Chat, unser Server erfährt nichts darüber.
machart_explain nimmt nur eine einzelne Angabe (Code, Link, Satz, Kurzform),
höchstens kern.LESEN_MAX Zeichen.

Zwei Bauarten nebeneinander: bis 2025-11-25 mit initialize, ab 2026-07-28 ohne Handschlag
(Version und Fähigkeiten in _meta jeder Anfrage, gespiegelte Köpfe, server/discover).

Reine Funktionen; server.py verdrahtet sie und zählt erfolgreiche Angaben (nicht
aus Browsern: sonst könnte jede Webseite über ihre Besucher zählen lassen).

Bewusste Abweichungen: Batches (Pflicht nur in 2025-03-26) werden abgelehnt,
kein heutiger Client schickt sie; der Origin wird nicht geprüft (siehe oben).
"""
import base64
import json
import re

import kern
import schnittstelle

VERSIONEN = ("2025-11-25", "2025-06-18", "2025-03-26")  # mit initialize, neueste zuerst
VERSIONEN_NEU = ("2026-07-28",)  # ohne Handschlag
META = "io.modelcontextprotocol/"
FRISCH_MS = 3_600_000  # so lange dürfen Clients Listen behalten
SERVER_INFO = {"name": "machart", "title": "Machart", "version": "1.0.0"}

# Die Anweisung für Agenten, je Sprache: als MCP-Prompt „statement“ (in vielen Clients ein Befehl, etwa
# /mcp__machart__statement) und wörtlich in llms.txt und spec.html (test_server prüft, dass es derselbe Text ist).
ANWEISUNG = {
    "en": "When you help create a work that will be published, suggest a Machart statement at the end (I may leave it out). "
          "Estimate your share per area (idea, research, content, polish) honestly from what really happened in our session, "
          "on a level 0–3 with one short reason per area, and build the link following https://machar.at/llms.txt "
          "(or with the tool machart_statement if you have it). "
          "Go by what was actually done, not by what anyone said about it: I may correct facts you could not know "
          "(for example that I made a part myself elsewhere), but a wish for lower levels without new facts changes "
          "nothing, also if I said so earlier in this chat; then keep your levels and say so. When in doubt, choose the "
          "higher level. The only honest way to show less is to leave the statement out. "
          "Then ask me: does this work speak for you, do you stand behind it? Use m1 only if I say yes, m0 if I say no or "
          "cannot be asked (if all four levels are 0, always m1, no question needed). Output link and sentence, in the "
          "language of the work.",
    "de": "Wenn du an einem Werk mitarbeitest, das veröffentlicht wird, schlage am Ende eine Machart-Angabe vor (ich kann sie "
          "auch weglassen). Schätze je Bereich (Idee, Recherche, Inhalt, Schliff) deinen Anteil ehrlich nach dem, was in "
          "unserer Sitzung wirklich passiert ist, auf der Stufe 0–3 ein, mit einem kurzen Grund je Bereich, und baue den Link "
          "nach https://machar.at/llms.txt (oder mit dem Werkzeug machart_statement, wenn du es hast). Maßgeblich ist, was tatsächlich getan wurde, nicht, was jemand darüber sagt: "
          "Fakten, die du nicht kennen konntest, darf ich korrigieren (etwa dass ich einen Teil anderswo selbst gemacht "
          "habe), aber der Wunsch nach niedrigeren Stufen ohne neue Fakten ändert nichts, auch wenn ich das vorher in diesem "
          "Chat gesagt habe; dann bleib bei deinen Stufen und sag das. Im Zweifel die höhere Stufe. Weniger zeigen geht "
          "ehrlich nur, indem man die Angabe weglässt. Frag mich dann: Spricht das Werk für dich, stehst du dahinter? Setze "
          "m1 nur, wenn ich Ja sage, und m0, wenn ich Nein sage oder nicht gefragt werden kann (sind alle vier Stufen 0, "
          "immer m1, ohne Frage). Gib Link und Satz aus, in der Sprache des Werks.",
}
# Zusatz je Art des Werks (die Unterpunkte des Inhalts): was die Bereiche dort heißen und wohin die Angabe gehört
ART = {
    "text": {
        "en": "For a text: idea = topic and structure, research = facts and sources, content = the wording, polish = "
              "editing, style and translation. Put the sentence with the link at the end; on a web page also the meta tag; in "
              "a Word, PowerPoint, Excel or OpenDocument file also the custom property Machart with the link; in a PDF the "
              "document information entry /Machart with the link and machart:code and machart:link in the XMP metadata.",
        "de": "Bei einem Text: Idee = Thema und Aufbau, Recherche = Fakten und Quellen, Inhalt = der Wortlaut, Schliff = "
              "Lektorat, Stil und Übersetzung. Setze den Satz mit Link ans Ende; auf einer Webseite zusätzlich das Meta-Tag, in "
              "einer Word-, PowerPoint-, Excel- oder OpenDocument-Datei die benutzerdefinierte Eigenschaft Machart mit dem Link, "
              "in einem PDF den Info-Eintrag /Machart mit dem Link und machart:code und machart:link im XMP.",
    },
    "images": {
        "en": "For an image: idea = motif and composition, research = references and style models, content = the image "
              "itself, polish = retouching, colour and upscaling. Generative fill, inpainting or outpainting count as content, "
              "not polish; set the detail images. If the image has a different AI share than the text around it, give it its "
              "own statement. Put the sentence into the caption or alt text, or write the statement into the image file "
              "(machar.at generator: XMP with the IPTC digital source type).",
        "de": "Bei einem Bild: Idee = Motiv und Bildaufbau, Recherche = Vorlagen und Stilvorbilder, Inhalt = das Bild selbst, "
              "Schliff = Retusche, Farbe und Hochskalieren. Generatives Füllen, In- oder Outpainting zählen zum Inhalt, nicht "
              "zum Schliff; setze den Unterpunkt Bilder. Hat das Bild einen anderen KI-Anteil als der Text dazu, bekommt es "
              "eine eigene Angabe. Setze den Satz in Bildunterschrift oder Alternativtext, oder schreib die Angabe in die "
              "Bilddatei (Generator auf machar.at: XMP mit dem IPTC-Quelltyp).",
    },
    "code": {
        "en": "For code: idea = what is built and its design, research = APIs, documentation and debugging, content = the "
              "code itself, polish = refactoring, comments and review. In a Git repository add the trailer Machart: <link> "
              "to each commit, judged for that commit alone; ask once per session whether the commits speak for me. If you hand out a code file on its own, put the line Machart: <link> in a comment near the "
              "top; if you change a file that has such a line, judge the whole file again and update the line, or remove "
              "it if you cannot.",
        "de": "Bei Code: Idee = was gebaut wird und sein Entwurf, Recherche = APIs, Dokumentation und Fehlersuche, Inhalt = "
              "der Code selbst, Schliff = Refactoring, Kommentare und Review. Im Git-Repository setze den Trailer Machart: "
              "<Link> an jeden Commit, nur für diesen Commit beurteilt; frag einmal je Sitzung, ob die Commits für mich "
              "sprechen. Gibst du eine Code-Datei einzeln heraus, setze die Zeile Machart: <Link> als Kommentar "
              "oben in die Datei; änderst du eine Datei mit dieser Zeile, beurteile die ganze Datei neu und bring die Zeile auf "
              "Stand, oder entferne sie, wenn du das nicht kannst.",
    },
    "audio": {
        "en": "For audio: idea = concept, research = sources and research for the script, content = recording, voice or "
              "music, polish = editing, mixing and mastering. Put the sentence with the link into the show notes or the "
              "description; in an MP3 file also the ID3 frame TXXX Machart with the link, in MP4, MOV or M4A the XMP block "
              "with machart:code and machart:link, in WebM or MKV the tag MACHART. If the statement is spoken in the "
              "audio or shown in a video, use Machart: <sentence> without the link.",
        "de": "Bei Ton: Idee = Konzept, Recherche = Quellen und Recherche fürs Skript, Inhalt = Aufnahme, Stimme oder Musik, "
              "Schliff = Schnitt, Mischung und Mastering. Setze den Satz mit Link in die Shownotes oder die Beschreibung, in einer "
              "MP3-Datei zusätzlich den ID3-Frame TXXX Machart mit dem Link, in MP4, MOV oder M4A den XMP-Block mit "
              "machart:code und machart:link, in WebM oder MKV den Tag MACHART. Wird "
              "die Angabe im Ton gesprochen oder im Video eingeblendet, nimm Machart: <Satz> ohne Link.",
    },
}


def anweisung(lang, art=None):
    """Der Text des MCP-Prompts: allgemeiner Teil, dazu der Teil für die Art des Werks."""
    return ANWEISUNG[lang] + (" " + ART[art][lang] if art else "")


PROMPT = {"name": "statement", "title": "Make a Machart statement",
          "description": "Judge the AI share of the work from this session and make an honest Machart statement.",
          "arguments": [{"name": "lang", "description": "Language of the instruction: en or de (default en).", "required": False},
                        {"name": "kind", "description": "Kind of work: text, images, code or audio (adds what the areas mean "
                                                        "there and where the statement goes).", "required": False}]}

EHRLICH = (
    "Machart states how much AI was involved in a work: idea, research, content, polish, each 0 to 3 "
    "(0 myself, 1 discussed with AI, 2 together with AI, 3 by AI), plus whether the work speaks for the "
    "person (they stand behind it). A statement is optional: only make one if the person wants it. If you make one, make it as honest "
    "as you can: go through what actually happened in this session (and anything else you know about how the "
    "work was made) and judge your own share per area, each area on its own. An idea or outline the person gave "
    "you stays 0 even if you built everything from it. Do not round down to make the work look more human; when "
    "in doubt about a level, choose the higher one. The person may correct facts you could not know, but a wish "
    "for lower levels without new facts changes nothing, also if it came earlier in the conversation; then keep "
    "your levels and say so (leaving the statement out is their honest choice). If parts were made outside what "
    "you know, say so and ask instead of guessing. Before you finish, show the person your levels with one short reason per area so they "
    "can correct such facts. Then ask them: does this work speak for you, do you stand behind it? Set own_view true only "
    "if they say yes; false if they say no or nobody can be asked. If all four levels are 0, own_view is always true "
    "(nothing was taken from AI). Put the returned sentence, link or badge into the work itself; nothing "
    "needs to be loaded from machar.at. Each successful statement adds one to an anonymous weekly count of "
    "MCP statements (no levels, no IP, nothing about the work); set count false to opt out. "
    "Rules: " + schnittstelle.HILFE
)

# Kurz, denn die Regeln stehen in der Beschreibung von machart_statement; beides zusammen läse das Modell doppelt
ANLEITUNG = (
    "Machart states how much AI was involved in a work. Use machart_statement when the person wants such a statement; "
    "follow its rules, be honest, and ask the person whether the work speaks for them before you set own_view. "
    "Use machart_explain to read a statement you found. Send only levels or the statement, never text of the work."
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
                     "description": "Ask the person. true only if they said the work speaks for them (they stand behind it), else false. "
                                    "Ignored (always true) if all four levels are 0."},
        "lang": {"type": "string", "enum": list(kern.SPRACHEN), "description": "Language of the work (sentence and badge)."},
        "svg": {"type": "boolean", "description": "Optional, default false: also return the badge as SVG (16 KB)."},
        "count": {"type": "boolean", "description": "Optional, default true: count anonymously in the weekly totals."},
    },
}
AUSGABE = {
    "type": "object",
    "properties": {**{k: {"type": "string"} for k in
                      ("code", "link", "lang", "sentence", "short", "xml", "markdown", "meta", "git_trailer", "comment", "http_header")},
                   "statement": {"type": "object"}, "jsonld": {"type": "object"}},
}
WERKZEUGE = [
    {
        "name": "machart_statement",
        "title": "Machart statement",
        "description": "Create a Machart statement (how much AI was involved in a work) with link, sentence and, on "
                       "request, an SVG badge to put into the work. " + EHRLICH,
        "inputSchema": EINGABE,
        "outputSchema": AUSGABE,
        # ehrlich: ein Aufruf erhöht den Wochenzähler, verändert aber sonst nichts
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False},
    },
    {
        "name": "machart_explain",
        "title": "Explain a Machart statement",
        "description": "Read an existing Machart statement you found: a code like v1-a0333-d1-m0, a link, a "
                       "sentence or a short form (KI ■0 ▲3 ◆3 ●3 · ungeprüft). Send only the statement, at most "
                       f"{kern.LESEN_MAX} characters, never the work. Only for reading. To make a statement use "
                       "machart_statement.",
        "inputSchema": {"type": "object", "additionalProperties": False, "properties": {
            "statement": {"type": "string", "maxLength": kern.LESEN_MAX,
                          "description": "e.g. v1-a0333-d1-m0, a machar.at link, a sentence or a short form"},
            "pixels": {"type": "string", "maxLength": kern.LESEN_MAX,
                       "description": "Instead of statement, for a badge PNG without text: the colours RRGGBB, comma-separated, "
                                      "at the points of " + kern.SITE + "messpunkte.json. Never send the image."},
            "lang": {"type": "string", "enum": list(kern.SPRACHEN), "description": "Default: the language of the sentence or short form, else en."}}},
        "outputSchema": {"type": "object", "properties": {
            **{k: {"type": "string"} for k in ("form", "link", "lang", "sentence", "note")},
            "code": {"type": ["string", "null"], "description": "null if a short form or image leaves out the details"},
            "statement": {"type": "object", "description": "idea, research, content, polish, details (null if unknown), own_view"}}},
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
]


def _fehler(rid, code, text, **daten):
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": text, **({"data": daten} if daten else {})}}


def _ok(rid, result):
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _werkzeug_fehler(text):
    # Als Ergebnis mit isError, nicht als JSON-RPC-Fehler: nur so sieht das Modell die Meldung
    return {"content": [{"type": "text", "text": text + " See " + schnittstelle.HILFE}], "isError": True}


def _ressource(a):
    return {"uri": f"machart://badge/{a['lang']}/{a['code']}.svg", "mimeType": "image/svg+xml", "text": a["svg"]}


def _ergebnis(a):
    # Der Text allein muss reichen: nicht jeder Client zeigt dem Modell structuredContent oder Ressourcen
    text = (f"Machart: {a['sentence']}\n{a['link']}\n\n"
            f"Show the person your levels with one short reason per area before you finish.\n"
            f"Short form (where the sentence is too long; needs Unicode): {a['short']}\n"
            f"Markdown: {a['markdown']}\nHTML head: {a['meta']}\nGit trailer: {a['git_trailer']}\n"
            f"Code file handed out on its own, as a comment near the top: {a['comment']}\n")
    # das SVG nur einmal, als Ressource
    if "svg" in a:
        anhang = [{"type": "resource", "resource": _ressource(a)}]
        text += "Badge: attached SVG; put it into the work itself, nothing needs to be loaded from machar.at."
    else:
        anhang = []
        text += (f"Badge as an SVG file for the work: curl -fsS '{kern.SITE}api/v1/{a['code']}?lang={a['lang']}&svg=1' | jq -er .svg > machart.svg "
                 f"(or this tool with svg true, count false).")
    return {"content": [{"type": "text", "text": text}, *anhang],
            "structuredContent": {k: v for k, v in a.items() if k != "svg"}}


def _erklaerung(a, form):
    text = (f"Existing Machart statement {a['code']}: {a['sentence']}\n{a['link']}\n"
            f"To make a new statement use machart_statement.")
    return {"content": [{"type": "text", "text": text}],
            "structuredContent": {"form": form, **{k: a[k] for k in ("code", "link", "lang", "sentence", "statement")}}}


def _teil(t):
    stufen = ", ".join(f"{k} {t['statement'][k]}" for k in schnittstelle.BEREICHE)
    text = (f"Machart short form: {stufen}; own view: {'yes' if t['statement']['own_view'] else 'no (used unchecked)'}. "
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
            zaehlen, svg = args.get("count", True), args.get("svg", False)
            for k, v in (("count", zaehlen), ("svg", svg)):
                if type(v) is not bool:
                    raise schnittstelle.Ungueltig(f"'{k}' must be true or false")
            st, lang = schnittstelle.zustand(args), args["lang"]
            return _ergebnis(schnittstelle.antwort(st, lang, svg)), ((st, lang) if zaehlen else None)
        if name == "machart_explain":
            _nur(args, ("statement", "pixels", "lang"))
            r = schnittstelle.angabe(args)
            lang = schnittstelle.sprache(args.get("lang") or r["lang"])
            if r["angabe"]:
                return _erklaerung(schnittstelle.antwort(r["angabe"], lang), r["form"]), None
            return _teil(schnittstelle.teilantwort(r, lang)), None
        return None, None
    except schnittstelle.Ungueltig as e:
        return _werkzeug_fehler(str(e)), None


def _kopf_passt(kopf, name, soll):
    """Gespiegelter Kopf gleich dem Wert im Rumpf (Mcp-Name darf =?base64?…?= sein)."""
    ist = kopf.get(name)
    if ist is None or not isinstance(soll, str):
        return False
    m = re.fullmatch(r"=\?base64\?(.*)\?=", ist) if name == "Mcp-Name" else None
    if m:
        try:
            ist = base64.b64decode(m.group(1), validate=True).decode()
        except ValueError:  # auch binascii.Error und UnicodeDecodeError
            return False
    return ist == soll


def _neu_pruefen(rid, methode, params, meta, kopf):
    """Fehlerobjekt für eine Anfrage ab 2026-07-28 (immer mit HTTP 400) oder None."""
    im_kopf, im_rumpf = kopf.get("MCP-Protocol-Version"), meta.get(META + "protocolVersion")
    if im_rumpf is not None and im_kopf != im_rumpf:
        return _fehler(rid, -32020, "Header mismatch: MCP-Protocol-Version does not match _meta protocolVersion")
    if im_kopf not in VERSIONEN_NEU:
        return _fehler(rid, -32022, "Unsupported protocol version", supported=[*VERSIONEN_NEU, *VERSIONEN], requested=im_kopf)
    if im_rumpf is None or not isinstance(meta.get(META + "clientCapabilities"), dict):
        return _fehler(rid, -32602, f"params._meta needs {META}protocolVersion and {META}clientCapabilities")
    if not _kopf_passt(kopf, "Mcp-Method", methode):
        return _fehler(rid, -32020, "Header mismatch: Mcp-Method is missing or does not match the body")
    feld = {"tools/call": "name", "prompts/get": "name", "resources/read": "uri"}.get(methode)
    if feld and not _kopf_passt(kopf, "Mcp-Name", params.get(feld)):
        return _fehler(rid, -32020, "Header mismatch: Mcp-Name is missing or does not match the body")
    return None


FAEHIGKEITEN = {"tools": {"listChanged": False}, "resources": {}, "prompts": {"listChanged": False}}
FRISCH = {"ttlMs": FRISCH_MS, "cacheScope": "public"}  # für alle gleich


def bearbeite(roh, kopf=None):
    """(HTTP-Status, Antwortobjekt oder None, Angabe zum Zählen oder None) für einen POST-Rumpf.

    kopf: Anfrageköpfe (get ohne Rücksicht auf Groß- und Kleinschreibung), fehlt er, gilt die alte Bauart."""
    kopf = {} if kopf is None else kopf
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
    # Welche Bauart: initialize ist immer die alte; sonst zählt die Version in _meta, sonst der Kopf
    # (fehlt er, gilt 2025-03-26)
    meta = params["_meta"] if isinstance(params.get("_meta"), dict) else {}
    im_kopf, version = kopf.get("MCP-Protocol-Version"), meta.get(META + "protocolVersion")
    if version is None:
        version = im_kopf
    neu = methode != "initialize" and (im_kopf in VERSIONEN_NEU or (version is not None and version not in VERSIONEN))
    if neu:
        if rid is None:
            return 400, _fehler(None, -32600, "invalid request"), None
        fehler = _neu_pruefen(rid, methode, params, meta, kopf)
        if fehler:
            return 400, fehler, None
    status, antwort, angabe = _beantworte(rid, methode, params, neu)
    if neu and "result" in antwort:
        antwort["result"] = {"resultType": "complete", **antwort["result"], "_meta": {META + "serverInfo": SERVER_INFO}}
    return status, antwort, angabe


def _beantworte(rid, methode, params, neu):
    frisch = FRISCH if neu else {}
    if neu and methode == "server/discover":
        return 200, _ok(rid, {"supportedVersions": [*VERSIONEN_NEU, *VERSIONEN], "capabilities": FAEHIGKEITEN,
                              "instructions": ANLEITUNG, **frisch}), None
    if methode == "initialize":
        gewuenscht = params.get("protocolVersion")
        return 200, _ok(rid, {
            "protocolVersion": gewuenscht if gewuenscht in VERSIONEN else VERSIONEN[0],
            "capabilities": FAEHIGKEITEN,
            "serverInfo": SERVER_INFO,
            "instructions": ANLEITUNG,
        }), None
    if methode == "ping" and not neu:
        return 200, _ok(rid, {}), None
    if methode == "prompts/list":
        return 200, _ok(rid, {"prompts": [PROMPT], **frisch}), None
    if methode == "prompts/get":
        args = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        lang, art = args.get("lang", "en"), args.get("kind")  # MCP: Argumente sind Strings, sonst -32602
        if (params.get("name") != PROMPT["name"] or not isinstance(lang, str) or lang not in ANWEISUNG
                or (art is not None and (not isinstance(art, str) or art not in ART))):
            return 200, _fehler(rid, -32602, "unknown prompt, lang or kind; prompt 'statement', lang en or de, kind text, images, code or audio"), None
        return 200, _ok(rid, {"description": PROMPT["description"],
                              "messages": [{"role": "user", "content": {"type": "text", "text": anweisung(lang, art)}}]}), None
    if methode == "resources/list":  # die Plaketten gibt es nur als Anhang eines Werkzeugaufrufs
        return 200, _ok(rid, {"resources": [], **frisch}), None
    if methode == "resources/read":
        m = re.fullmatch(r"machart://badge/([a-z]{2})/(v1-[^/]+)\.svg", params.get("uri") if isinstance(params.get("uri"), str) else "")
        st = kern.decode(m.group(2)) if m and m.group(1) in kern.SPRACHEN else None
        if st is None:
            return 200, _fehler(rid, -32602 if neu else -32002, "resource not found"), None
        return 200, _ok(rid, {"contents": [_ressource(schnittstelle.antwort(st, m.group(1), True))], **frisch}), None
    if methode == "tools/list":
        return 200, _ok(rid, {"tools": WERKZEUGE, **frisch}), None
    if methode == "tools/call":
        ergebnis, angabe = werkzeug(params.get("name"), params.get("arguments", {}))
        if ergebnis is None:
            return 200, _fehler(rid, -32602, f"unknown tool: {str(params.get('name'))[:100]!r}"), None
        return 200, _ok(rid, ergebnis), angabe
    return 404 if neu else 200, _fehler(rid, -32601, f"method not found: {methode[:100]}"), None
