#!/usr/bin/env python3
"""Baut web/vorschau.png (1200 × 630, Vorschaubild beim Teilen: og:image, Twitter-Card).

Groß der Slogan „know your human“, darunter „how much 🧑 / how much 🤖? (hopefully)
honest self-declarations.“ (nur englisch: wer Vorschauen holt, nennt keine Sprache), rechts daneben klein das rote Logo (logo(0) aus app.js) und
machar.at. Bewusst ohne Plakette: geteilt werden vor allem Links auf eine Angabe
(zeige.html#v1-…), und den Teil hinter # sieht kein Server; eine Beispiel-Plakette in
der Vorschau zeigte dann eine andere Angabe als die geteilte.

Gezeichnet in Chromium mit der Schrift der Seite (style.css). Emojis aus Noto Color
Emoji. Nach Änderungen an Logo, Schrift oder Text laufen lassen.

Aufruf: python3 -I werkzeuge/vorschau-bauen.py   (braucht python-playwright, /usr/bin/chromium)
"""
import functools
import http.server
import pathlib
import re
import threading

from playwright.sync_api import sync_playwright

WEB = pathlib.Path(__file__).resolve().parent.parent / "web"
SLOGAN = "know your human"
UNTERZEILE = "how much 🧑 / how much 🤖?\n(hopefully) honest self-declarations."  # \n: Frage und Antwort je eine Zeile


def main():
    class Still(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Still, directory=str(WEB))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    basis = f"http://127.0.0.1:{srv.server_address[1]}/"
    # logo() und PAL stehen in app.js nicht global: genau diese beiden Stücke im Browser ausführen
    app = (WEB / "app.js").read_text(encoding="utf-8")
    pal = re.search(r"const PAL = \[.*?\];", app, re.S).group(0)
    fn = re.search(r"function logo\(i\)\{.*?\n\}", app, re.S).group(0)
    css = (WEB / "style.css").read_text(encoding="utf-8")
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path="/usr/bin/chromium")
            seite = b.new_page(viewport={"width": 1200, "height": 630})
            seite.goto(basis + "index.html")  # gleiche Herkunft: Schrift aus style.css
            rot = seite.evaluate(f"() => {{ {pal} {fn} return logo(0); }}")
            seite.set_content(
                f"<!DOCTYPE html><html><head><meta charset=utf-8><style>{css}</style><style>"
                "html,body{margin:0;background:#fff;color:#000}"
                "body{width:1200px;height:630px;box-sizing:border-box;padding:0 110px;display:flex;flex-direction:column;justify-content:center}"
                ".t{font-weight:700;font-size:124px;line-height:1;letter-spacing:-.025em}"
                ".z{display:flex;align-items:center;justify-content:space-between;margin-top:34px}"
                ".u{font-size:38px;line-height:1.35;color:#222}"
                ".u .e{font-family:'Noto Color Emoji'}"
                ".f{display:flex;align-items:center;gap:12px;font-weight:700;font-size:28px}"
                ".f svg{width:44px;height:44px;display:block}"
                f"</style></head><body><div class=t>{SLOGAN}</div>"
                # Logo rechtsbündig, vertikal mittig zur zweizeiligen Unterzeile: spart eine eigene Zeile
                f"<div class=z><div class=u>{''.join(f'<span class=e>{z}</span>' if ord(z) >= 0x1F000 else '<br>' if z == chr(10) else z for z in UNTERZEILE)}</div>"
                f"<div class=f>{rot}<span>machar.at</span></div></div></body></html>")
            seite.evaluate("document.fonts.ready.then(() => true)")  # Seiten- und Emoji-Schrift geladen
            seite.screenshot(path=str(WEB / "vorschau.png"))
            b.close()
    finally:
        srv.shutdown()
    print("gebaut: web/vorschau.png")


if __name__ == "__main__":
    main()
