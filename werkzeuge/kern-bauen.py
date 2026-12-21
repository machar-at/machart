#!/usr/bin/env python3
"""Baut server/machart_daten.json aus web/app.js und prüft server/kern.py dagegen.

app.js läuft dafür in Chromium (Playwright), mit web/schrift.js (die Buchstaben
der Plakette als Pfade, werkzeuge/schrift-bauen.py): badge() gibt es nur im
Browser-Code, Python soll es nicht nachbauen. Aus echten
Plaketten werden die Bausteine geschnitten (Rahmen, Kürzelfeld, je Bereich und
Stufe ein Feld, je eigener Sicht ein Feld, Trennstriche); kern.plakette() setzt
sie nur zusammen. Danach vergleicht das Skript für ALLE kanonischen Angaben
(10 975 je Sprache) Plakette und Satz aus Python mit badge()/sentence() im
Browser, über SHA-256. Jede Abweichung bricht ab, nichts wird halb geschrieben.

Aufruf: python3 -I werkzeuge/kern-bauen.py   (nach jeder Änderung an app.js;
braucht python-playwright und /usr/bin/chromium)
"""
import functools
import hashlib
import http.server
import importlib.util
import json
import os
import re
import sys
import threading

from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(REPO, "web")
ZIEL = os.path.join(REPO, "server", "machart_daten.json")


def stopp(text):
    sys.exit("FEHLER " + text)


def felder_von(svg):
    """Die sechs Felder (<g>…</g>, nie verschachtelt) einer Plakette ohne Links."""
    g = list(re.finditer(r"<g>.*?</g>", svg, re.S))
    if len(g) != 6:
        stopp(f"Plakette hat {len(g)} statt 6 Felder -- badge() hat sich geändert, dieses Skript anpassen")
    return g


def main():
    class Still(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Still, directory=WEB)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with open(os.path.join(WEB, "app.js"), "rb") as f:
        app_sha = hashlib.sha256(f.read()).hexdigest()

    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/chromium")
        pg = b.new_page()
        fehler = []
        pg.on("pageerror", lambda e: fehler.append(str(e)))
        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/zeige.html")
        pg.wait_for_function("window.KIH && KIH.badge && KIH.T")
        if fehler:
            stopp(f"app.js meldet Fehler: {fehler}")
        T = pg.evaluate("()=>KIH.T")

        def bad(c, k, p, lang):
            return pg.evaluate("([s, l]) => KIH.badge(s, l)", [{"c": list(c), "k": k, "p": p}, lang])

        with open(os.path.join(REPO, "web", "schrift.js"), "rb") as f:
            schrift_sha = hashlib.sha256(f.read()).hexdigest()
        with open(os.path.join(REPO, "web", "bild.js"), "rb") as f:
            bild_sha = hashlib.sha256(f.read()).hexdigest()
        # Messpunkte für api/v1/explain?pixels= (aus web/bild.js, gebaut von messpunkte-bauen.py)
        messpunkte = pg.evaluate("() => MACHART_BILD.MESSPUNKTE")
        if not messpunkte:
            stopp("web/bild.js ohne Messpunkte -- erst python3 -I werkzeuge/messpunkte-bauen.py")
        daten = {"app_js_sha256": app_sha, "schrift_js_sha256": schrift_sha, "bild_js_sha256": bild_sha,
                 "messpunkte": messpunkte, "sprachen": {}}
        for lang, w in T.items():
            s0 = bad((0, 0, 0, 0), 0, 0, lang)
            g = felder_von(s0)
            vor = s0[:s0.index('aria-label="') + len('aria-label="')]
            desc_ende = s0.index("</desc>") + len("</desc>")
            f0 = g[0].group(0)
            teil = {
                "woerter": {k: w[k] for k in ("cats", "lv", "subs", "colon", "none", "all", "ok", "notOk", "ki", "resp")},
                "kopf": vor,
                "rahmen": s0[desc_ende:g[0].start()],
                "f0": f0[f0.index("</title>") + len("</title>"):-len("</g>")],
                "felder": [[felder_von(bad(tuple(v if j == i else 0 for j in range(4)), 0, 0, lang))[i + 1].group(0)
                            for v in range(4)] for i in range(4)],
                # nicht aus c0000: dort setzt clean() immer p1, das Feld für p0 gäbe es nicht
                "sicht": [felder_von(bad((1, 0, 0, 0), 0, p, lang))[5].group(0) for p in (0, 1)],
            }
            if any(g[i].end() != g[i + 1].start() for i in range(5)):
                stopp("Zwischen den Feldern steht etwas (Trennstrich?) -- kern.plakette() setzt sie lückenlos, Skript anpassen")
            if not s0.endswith(g[5].group(0) + "</svg>"):
                stopp("Plakette endet nicht mit dem Sichtfeld und </svg> -- Skript anpassen")
            daten["sprachen"][lang] = teil

        # Erst in eine Probedatei, damit ein Fehler unten nichts Halbes hinterlässt
        probe = ZIEL + ".neu"
        with open(probe, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
            f.write("\n")
        spec = importlib.util.spec_from_file_location("kern", os.path.join(REPO, "server", "kern.py"))
        kern = importlib.util.module_from_spec(spec)
        os.environ["MACHART_DATEN"] = probe
        spec.loader.exec_module(kern)

        liste = list(kern.angaben())
        geprueft = 0
        for lang in T:
            # Im Browser: SHA-256 von badge() und sentence() für dieselben Angaben in derselben Reihenfolge,
            # dazu was lesen() aus Satz und Kurzform macht (Rückrichtung, wie kern.lesen)
            browser = pg.evaluate("""async ([liste, l]) => {
                const hex = async t => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)))]
                    .map(b => b.toString(16).padStart(2, '0')).join('');
                const out = [], gelesen = t => { const r = KIH.lesen(t); return r && [r.form, r.st && KIH.encode(r.st), r.stufen, r.p, r.lang]; };
                for (const [c, k, p] of liste) { const s = {c, k, p};
                    out.push([await hex(KIH.badge(s, l)), await hex(KIH.sentence(s, l)), KIH.encode(s), KIH.short(s, l),
                              gelesen(KIH.sentence(s, l)), gelesen(KIH.short(s, l))]); }
                return out; }""", [[[list(c), k, p] for c, k, p in liste], lang])
            for (c, k, p), (b_hex, s_hex, code, kurz, aus_satz, aus_kurz) in zip(liste, browser):
                st = (c, k, p)
                if kern.encode(st) != code or kern.decode(code) != st:
                    stopp(f"Code weicht ab: {code} / {kern.encode(st)} ({lang})")
                if hashlib.sha256(kern.satz(st, lang).encode()).hexdigest() != s_hex:
                    stopp(f"Satz weicht ab: {code} {lang}: {kern.satz(st, lang)!r}")
                if kern.kurz(st, lang) != kurz:
                    stopp(f"Kurzform weicht ab: {code} {lang}: {kern.kurz(st, lang)!r} / {kurz!r}")
                if hashlib.sha256(kern.plakette(st, lang).encode()).hexdigest() != b_hex:
                    stopp(f"Plakette weicht ab: {code} {lang}")
                for t, js in ((kern.satz(st, lang), aus_satz), (kern.kurz(st, lang), aus_kurz)):
                    py = kern.lesen(t)
                    py = py and [py["form"], py["angabe"] and kern.encode(py["angabe"]), list(py["stufen"]), py["meins"], py["lang"]]
                    if js != py:
                        stopp(f"lesen weicht ab: {t!r} ({lang}): Browser {js}, Server {py}")
                geprueft += 1
        b.close()
    srv.shutdown()
    os.replace(probe, ZIEL)
    print(f"gebaut: server/machart_daten.json ({len(daten['sprachen'])} Sprachen); "
          f"Plakette, Satz, Kurzform, Code und lesen() an {geprueft} Angaben gegen den Browser geprüft")


if __name__ == "__main__":
    main()
