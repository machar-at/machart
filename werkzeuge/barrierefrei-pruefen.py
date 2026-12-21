#!/usr/bin/env python3
"""Prüft die Barrierefreiheit der gebauten Seite automatisch (Vikunja 1359).

1. axe-core (WCAG 2.0–2.2 A/AA und best practice) auf allen Seiten, hell und dunkel,
   Deutsch und Englisch.
2. Was axe nicht sieht: eigener Titel und eine h1 je Seite, lang folgt der Sprachwahl,
   kein waagerechtes Scrollen bei 320 px (= 400 % Zoom), jeder Tab-Stopp der
   Startseite hat einen sichtbaren Fokus, Namen der Plaketten-Links beginnen mit dem
   sichtbaren Wort des Felds (aus dem Barrierefreiheitsbaum von Chromium).

Bekannter Fehlalarm: axe zählt den SVG-<title> (Tooltip beim Überfahren) der
Plaketten-Links als sichtbaren Text und meldet label-content-name-mismatch. Der
Baum von Chromium zeigt, dass der Name den sichtbaren Text enthält (Prüfung 2);
diese Meldung wird deshalb nur für die Plaketten-Links ausgeblendet.

Ersetzt nicht den Test mit echten Screenreadern (NVDA, VoiceOver, TalkBack, Orca)
und mit Menschen, die sie täglich nutzen.

axe-core wird nicht mitgeliefert: einmal `npm pack axe-core` in einem leeren Ordner,
entpacken, Pfad zu package/axe.min.js angeben.

Aufruf: python3 -I werkzeuge/barrierefrei-pruefen.py PFAD/axe.min.js   (Exit 0 = alles gut)
"""
import functools
import http.server
import importlib.util
import json
import pathlib
import re
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright

WURZEL = pathlib.Path(__file__).resolve().parent.parent
SEITEN = ["index.html", "zeige.html#v1-a1203-d1-m1", "zeige.html?f=2#v1-a1203-d1-m1", "zeige.html#kaputt",
          "statistik.html", "kontakt.html", "rechtliches.html", "spec.html", "gibt/es/nicht/404.html"]
# Beispielzahlen für die Statistik: die gebaute Ausgabe hat keine (die schreibt der Timer auf dem Server),
# ohne sie blieben Balken, Liste und Wochen leer und ungeprüft
STATS = {"n": 40, "c": [[20, 10, 6, 4], [25, 9, 4, 2], [18, 12, 6, 4], [10, 9, 8, 13]], "k": [9, 4, 3, 1, 8],
         "p": [6, 34], "lang": {"de": 30, "en": 10}, "out": {"satz": 20, "link": 6, "plakette": 9, "qr": 3, "datei": 2, "mcp": 2}, "art": {"jpeg": 1, "pdf": 1},
         "kombi": [["1003-1", 6], ["0003-1", 5]], "seit": "2025-W51"}
WOCHEN = {f"2026-W{i:02d}": (i * 7) % 11 for i in range(25, 51)}
REGELN = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
fehler = 0


def pruefe(ok, text):
    global fehler
    print(("ok    " if ok else "FEHLER ") + text)
    fehler += not ok


def oeffne(b, url, warte=300, **optionen):
    """Neue Seite laden und kurz warten, bis die Skripte gerendert haben."""
    pg = b.new_page(**optionen)
    pg.goto(url)
    pg.wait_for_timeout(warte)
    return pg


def axe(b, basis, axe_js):
    for schema in ("light", "dark"):
        for loc in ("de-DE", "en-US"):
            ctx = b.new_context(locale=loc, color_scheme=schema, bypass_csp=True)
            for s in SEITEN:
                pg = ctx.new_page()
                pg.goto(basis + s)
                pg.wait_for_timeout(400)
                pg.add_script_tag(content=axe_js)
                funde = pg.evaluate("async (r) => (await axe.run(document, {runOnly: {type: 'tag', values: r}})).violations"
                                    ".map(v => ({id: v.id, help: v.help, ziele: v.nodes.map(n => n.target.join(' '))}))", REGELN)
                for v in funde:
                    ziele = v["ziele"]
                    if v["id"] == "label-content-name-mismatch":  # Fehlalarm, siehe oben
                        ziele = [z for z in ziele if not re.search(r'a\[href="\?f=\d#', z)]
                    pruefe(not ziele, f"axe {schema}/{loc[:2]} {s.split('#')[0]}: {v['id']} ({v['help']}) {ziele[:3]}")
                pg.close()
            ctx.close()
    pruefe(True, "axe: alle Seiten, hell/dunkel, de/en durchgelaufen")


def eigene(b, basis):
    for s in SEITEN:
        name = s.split("#")[0]
        pg = oeffne(b, basis + s, locale="de-DE")
        titel = pg.title()
        h1 = pg.locator("h1:visible").count() + pg.locator('[role="heading"][aria-level="1"]:visible').count()
        pruefe(name == "index.html" or titel.startswith("Machart · "), f"{s}: eigener Titel ({titel})")
        pruefe(h1 >= 1, f"{s}: h1 vorhanden")
        pg.close()
        pg = oeffne(b, basis + s, viewport={"width": 320, "height": 640}, locale="de-DE")
        breite = pg.evaluate("document.documentElement.scrollWidth")
        pruefe(breite <= 320, f"{name}: 320 px ohne waagerechtes Scrollen ({breite})")
        pg.close()
    pg = oeffne(b, basis + "index.html", locale="de-DE")
    pg.select_option("#langSel", "fr")
    pruefe(pg.evaluate("document.documentElement.lang") == "fr", "Sprachwahl setzt lang")
    pg.close()
    # Fokus: outline/box-shadow, bei den Plaketten-Links der Rahmen im SVG (a:focus-visible .ring)
    pg = oeffne(b, basis + "index.html", viewport={"width": 1100, "height": 900}, locale="de-DE")
    ohne = []
    for _ in range(80):
        pg.keyboard.press("Tab")
        info = pg.evaluate("""() => { const e = document.activeElement; if (!e || e === document.body) return null;
          const cs = getComputedStyle(e), hit = e.querySelector && e.querySelector('.ring');
          const sichtbar = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none'
            || (hit && getComputedStyle(hit).stroke !== 'none');
          return {t: e.tagName + '#' + e.id, sichtbar}; }""")
        if not info:
            break
        if not info["sichtbar"]:
            ohne.append(info["t"])
    pruefe(not ohne, f"Startseite: jeder Tab-Stopp mit sichtbarem Fokus {ohne[:5]}")
    pg.goto(basis + "statistik.html")
    pg.wait_for_timeout(400)
    pruefe(pg.locator("#weeksText li").count() == 26, "Statistik: Wochen auch als Liste für Screenreader")
    pg.goto(basis + "rechtliches.html")
    pg.wait_for_timeout(300)
    pg.select_option("#langSel", "fr")
    pruefe(pg.evaluate("document.querySelector('[data-lang=en]').lang") == "en", "Englischer Block bei Französisch mit lang=en")
    # Erklärseite: die Navigation markiert genau den Abschnitt, den man gerade liest (web/spec.js), auch ganz unten
    pg.goto(basis + "spec.html")
    pg.wait_for_timeout(300)
    marke = lambda: pg.evaluate("[...document.querySelectorAll('.inhalt [aria-current]')].map(a => a.getAttribute('href'))")
    soll = pg.evaluate("[...document.querySelectorAll('.text section')].map(s => '#' + s.id)")
    ist = [marke()]
    for ziel in soll[1:]:
        pg.click(f".inhalt a[href='{ziel}']")
        pg.wait_for_timeout(60)
        ist.append(marke())
    for y in ("0", "document.documentElement.scrollHeight"):  # danach von Hand ganz nach oben und unten
        pg.evaluate(f"scrollTo(0, {y})")
        pg.wait_for_timeout(60)
        ist.append(marke())
    pruefe(ist == [[z] for z in soll + [soll[0], soll[-1]]], f"Erklärseite: Navigation markiert den Abschnitt beim Scrollen {ist}")
    # „Was es ist“ in jeder Sprache, die Technik sonst englisch; genau eine Plakette, in dieser Sprache
    for sp in ("fr", "pl", "it", "es", "pt", "nl", "en", "de"):
        pg.select_option("#langSel", sp)
        sicht = pg.evaluate("""() => { const s = q => [...document.querySelectorAll(q)].filter(e => e.checkVisibility()).map(e => e.closest('[lang]').getAttribute('lang'));
          return [s('h1'), s('#about h2'), s('#about > div'), s('#about .machart-plakette'), s('#code h2'), s('.inhalt a[href="#about"] span')]; }""")
        technik = "de" if sp == "de" else "en"
        pruefe(sicht == [[sp], [sp], [sp], [sp], [technik], [sp]], f"Erklärseite auf {sp}: {sicht}")
    pg.goto(basis + SEITEN[1])
    pg.wait_for_timeout(400)
    # Die Wörter der Plakette sind Pfade (feste Schrift, werkzeuge/schrift-bauen.py), also kein Text im
    # Baum: der Name jedes Links muss mit dem Wort beginnen, das man auf dem Feld sieht (WCAG 2.5.3)
    namen = re.findall(r'link "([^"]*)"', pg.locator("#badge").aria_snapshot())
    sichtbar = pg.evaluate("() => { const l = KIH.T[document.documentElement.lang], s = KIH.decode(location.hash); return [l.ki, ...l.cats, l.resp[s.p]]; }")
    pruefe(len(namen) == 6 and all(n.lower().startswith(w.lower()) for n, w in zip(namen, sichtbar)),
           f"Plaketten-Links: Name beginnt mit dem sichtbaren Wort ({len(namen)} Links)")
    pg.close()


def uebersetzt(b, basis):
    """Mit JavaScript auf Englisch: kein fester deutscher Text bleibt stehen (texte-einsetzen.mjs schreibt
    sie ins HTML; vergäße fill() ein Element, sähe man sonst still Deutsch statt einer Lücke)."""
    ctx = b.new_context(locale="en-US")
    for s in SEITEN:
        if "404" in s:  # 404.html lädt kein app.js
            continue
        pg = ctx.new_page()
        pg.goto(basis + s)
        pg.wait_for_timeout(300)
        if not pg.evaluate("!!window.KIH"):
            pruefe(False, f"mit JS {s}: app.js geladen (window.KIH)")
            pg.close()
            continue
        pg.select_option("#langSel", "en")  # wie ein Mensch umschalten (nicht nur die Browsersprache)
        pg.wait_for_timeout(200)
        reste = pg.evaluate("""() => { const de = KIH.T.de, en = KIH.T.en;
          const r = [...document.querySelectorAll('[data-t]')].filter(e => typeof de[e.dataset.t] === 'string'
            && de[e.dataset.t] !== en[e.dataset.t] && e.textContent === de[e.dataset.t]).map(e => e.dataset.t);
          [0, 1, 2, 3].forEach(i => { const a = document.getElementById('nav' + i); if (a && a.textContent === [...de.nav, de.legalNav][i]) r.push('nav' + i); });
          if ([...de.nav, de.legalNav, de.checkHead, de.noData].some(x => document.title === 'Machart · ' + x)) r.push('title');
          return r; }""")
        pruefe(not reste, f"mit JS en {s}: nichts bleibt deutsch {reste[:5]}")
        pg.close()
    ctx.close()


def sprachfassung(b, basis):
    """Deutsch oder Englisch vom Server: vor app.js steht nur da, was der Besucher lesen will (thema.js)."""
    def vor_app(locale, gespeichert=None):
        ctx = b.new_context(locale=locale)
        if gespeichert:
            ctx.add_init_script(f"localStorage.setItem('kih-lang', '{gespeichert}')")
        ctx.route(re.compile(r"/app\.[0-9a-f]{10}\.js$"), lambda route: None)  # app.js bleibt hängen
        pg = ctx.new_page()
        pg.goto(basis, wait_until="commit")
        pg.wait_for_selector("h1", state="attached")
        ist = pg.evaluate("[document.documentElement.lang, getComputedStyle(document.body).visibility]")
        ctx.close()
        return ist
    for locale, gespeichert, soll in (("de-AT", None, ["de", "visible"]), ("en-US", None, ["en", "visible"]),
                                      ("sv-SE", None, ["en", "visible"]), ("fr-FR", None, ["en", "hidden"]),
                                      ("en-US", "de", ["en", "hidden"]), ("de-DE", "en", ["de", "hidden"]),
                                      ("fr-FR", "en", ["en", "visible"])):
        ist = vor_app(locale, gespeichert)
        pruefe(ist == soll, f"vor app.js, Browser {locale}, gewählt {gespeichert}: {soll} {ist if ist != soll else ''}")
    # Mit JavaScript lässt sich die englische Fassung ganz auf Deutsch stellen
    pg = oeffne(b, basis + "rechtliches.html", locale="en-US")
    pg.select_option("#langSel", "de")
    pruefe(pg.locator("h1").inner_text() == "Rechtliches" and pg.locator("[data-lang=de]").first.is_visible()
           and not pg.locator("[data-lang=en]").first.is_visible(), "englische Fassung auf Deutsch umgestellt")
    pg.close()


def ohne_js(b, basis, locale):
    """Ohne JavaScript (Vikunja 1365): Menü, h1, keine leeren Beschriftungen, Hinweis wo es nicht geht."""
    ctx = b.new_context(java_script_enabled=False, locale=locale)
    for s in SEITEN:
        pg = ctx.new_page()
        pg.goto(basis + s)
        name = s.split("#")[0]
        if locale.startswith("en"):
            deutsch = pg.locator("body").evaluate("""e => [...e.querySelectorAll('p,h1,h2,li,a,legend,span')].filter(x => x.checkVisibility()
              && !x.closest('table') && /\\b(und|der|die|nicht|eine|für)\\b/.test(x.innerText)).map(x => x.innerText.slice(0, 60))""")
            pruefe(pg.locator("html").get_attribute("lang") == "en" and not deutsch, f"ohne JS en {s}: nur Englisch {deutsch[:3]}")
        leer = pg.evaluate("""() => [...document.querySelectorAll('[data-t]')].filter(e => !e.hidden && !e.closest('[hidden]')
          && !e.textContent.trim()).map(e => e.dataset.t)""")
        pruefe(pg.locator(".top nav a").count() == 4 and pg.locator("h1:visible").count() >= 1 and not leer,
               f"ohne JS {s}: Menü, h1, keine leeren Texte {leer[:3]}")
        if name == "rechtliches.html":
            pruefe(pg.locator('[data-lang=en] h2').first.is_visible(), "ohne JS rechtliches.html: englischer Rechtstext sichtbar")
        # Was nur mit JavaScript geht, ist ohne wirklich weg (nicht nur ein Hinweis daneben)
        weg = {"index.html": "#f, .out", "kontakt.html": "#cf", "statistik.html": "[data-st]"}.get(name)
        if weg:
            pruefe(not any(e.is_visible() for e in pg.locator(weg).all()), f"ohne JS {name}: {weg} ausgeblendet")
        if name in ("index.html", "zeige.html", "statistik.html", "kontakt.html"):
            pruefe(pg.locator(".nojs").count() >= 1, f"ohne JS {s}: Hinweis, was JavaScript braucht")
        pg.close()
    ctx.close()


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    axe_js = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
    sys.path.insert(0, str(WURZEL / "werkzeuge"))
    spec = importlib.util.spec_from_file_location("ausgabe", WURZEL / "werkzeuge/ausgabe-bauen.py")
    ausgabe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ausgabe)
    with tempfile.TemporaryDirectory() as t:
        aus = pathlib.Path(t) / "web"
        ausgabe.bauen(aus)  # geprüft wird, was ausgerollt wird (Namen mit Prüfsumme)
        (aus / "stats.json").write_text(json.dumps(STATS))
        (aus / "wochen.json").write_text(json.dumps(WOCHEN))

        class Still(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def translate_path(self, path):
                # Wie nginx (map $machar_at_wurzel): Seiten für alle, die nicht Deutsch wollen, aus en/
                pfad = pathlib.Path(super().translate_path(path))
                if pfad == aus:
                    pfad = aus / "index.html"
                if pfad.suffix == ".html" and not self.headers.get("Accept-Language", "").lower().startswith("de"):
                    pfad = aus / "en" / pfad.relative_to(aus)
                return str(pfad)

            def send_error(self, code, message=None, explain=None):
                # Wie nginx (error_page 404 /404.html): unbekannte Pfade bekommen die eigene Seite
                if code != 404:
                    return super().send_error(code, message, explain)
                rumpf = pathlib.Path(self.translate_path("/404.html")).read_bytes()
                self.send_response(404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(rumpf)))
                self.end_headers()
                self.wfile.write(rumpf)
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Still, directory=str(aus)))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        basis = f"http://127.0.0.1:{srv.server_address[1]}/"
        try:
            with sync_playwright() as p:
                b = p.chromium.launch(executable_path="/usr/bin/chromium")
                axe(b, basis, axe_js)
                eigene(b, basis)
                ohne_js(b, basis, "de-DE")
                ohne_js(b, basis, "en-US")
                sprachfassung(b, basis)
                uebersetzt(b, basis)
                b.close()
        finally:
            srv.shutdown()
    print("\n" + (f"{fehler} FEHLER" if fehler else "alles gut"))
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
