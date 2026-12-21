#!/usr/bin/env python3
"""Baut die Messpunkte in web/bild.js: wo man in einer unveränderten PNG-Datei der Plakette
(808 × 124, pngBlob) Stufen und eigene Sicht abliest (pixelLesen, Vikunja 1396).

In Chromium (Playwright) wird jede Stufe jedes Bereichs in allen Sprachen gerendert, genau wie
der Generator es tut (SVG → PNG-Datei → Pixel). Gesucht werden Pixel in einheitlichen Flächen,
weit weg von Ziffern, Kanten und Schrift:
- je Bereich drei Punkte: gefüllt ab Stufe 1 (unten), ab 2 (Mitte), nur bei 3 (oben);
- ein Punkt, der bei „meins“ und „ungeprüft“ verschieden ist;
- Kontrollpunkte, die in jeder Plakette jeder Sprache dieselbe Farbe haben (Rahmen, schwarzes
  KI-Feld mit Skala, weiße Flächen); weicht einer ab, ist das Bild nicht unverändert, und es wird nicht geraten.
Danach liest pixelLesen() mit diesen Punkten ALLE Angaben in allen Sprachen zurück, und
kern.pixel_lesen() (Server, api/v1/explain?pixels=) aus den Farben an web/messpunkte.json; jede
Abweichung bricht ab, nichts wird halb geschrieben.

Aufruf: python3 -I werkzeuge/messpunkte-bauen.py   (nach jeder Änderung am Aussehen der
Plakette, an der Schrift oder an pngBlob; braucht python-playwright und /usr/bin/chromium).
Mit --pruefen nur prüfen, ob die Punkte in web/bild.js noch stimmen (Exit 1 sonst, ~1 min).
Mit --schnell nur, ob app.js, schrift.js und bild.js noch die sind, aus denen die Punkte gebaut wurden
(Prüfsummen im Block; für deploy.sh).
"""
import functools
import hashlib
import http.server
import json
import os
import re
import sys
import threading

from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(REPO, "web")
ZIEL = os.path.join(WEB, "bild.js")
OEFFENTLICH = os.path.join(WEB, "messpunkte.json")
BLOCK = re.compile(r"(// MESSPUNKTE-ANFANG\n)(.*?)(\n// MESSPUNKTE-ENDE)", re.S)

SUCHEN = r"""async () => {
  const B = MACHART_BILD, sprachen = Object.keys(KIH.T);
  const bild = async (c, p, l) => B.bildDaten(await B.pngBlob(KIH.badge({c, k: 0, p}, l)));
  // Felder aus der Plakette selbst (.hit je Feld, Umriss per getBBox), in Pixeln der PNG-Datei (doppelt)
  const tmp = document.body.appendChild(document.createElement('div')); tmp.innerHTML = KIH.badge({c: [0, 0, 0, 0], k: 0, p: 1}, sprachen[0]);
  const felder = [...tmp.querySelectorAll('.hit')].map(e => { const b = e.getBBox(); return [Math.ceil(b.x * 2), Math.floor((b.x + b.width) * 2)]; });
  tmp.remove();
  if (felder.length !== 6) throw new Error(`Plakette hat ${felder.length} statt 6 Felder (.hit)`);
  // einheitlich: alle Pixel im Quadrat (2r+1)² haben genau diese Farbe, voll deckend
  const flach = (img, x, y, r, f) => { for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++){
      const i = ((y + dy) * img.width + x + dx) * 4;
      if (img.data[i] !== f[0] || img.data[i + 1] !== f[1] || img.data[i + 2] !== f[2] || img.data[i + 3] !== 255) return false; }
    return true; };
  const farbe = (img, x, y) => { const i = (y * img.width + x) * 4; return [img.data[i], img.data[i + 1], img.data[i + 2]]; };
  const WEISS = [255, 255, 255], SCHWARZ = [0, 0, 0];
  const alle = [], bereiche = [];
  for (let i = 0; i < 4; i++){
    const bilder = [];   // [Stufe][Sprache]
    for (let v = 0; v < 4; v++){ const c = [0, 0, 0, 0]; c[i] = v; bilder.push(await Promise.all(sprachen.map(l => bild(c, 1, l)))); }
    alle.push(...bilder.flat());
    // Füllfarbe: aus der Mitte der Form bei Stufe 3 abgelesen (die einheitliche Farbe, die nicht weiß ist)
    const [x0, x1] = felder[i + 1], H = bilder[0][0].height;
    let fuell = null;
    for (let y = 20; y < 70 && !fuell; y++) for (let x = x0 + 6; x < x1 - 6 && !fuell; x++){
      const f = farbe(bilder[3][0], x, y);
      if (f.join() !== WEISS.join() && bilder[3].every(img => flach(img, x, y, 3, f)) && bilder[0].every(img => flach(img, x, y, 3, WEISS))) fuell = f;
    }
    if (!fuell) throw new Error('Bereich ' + i + ': keine Füllfarbe gefunden');
    // Punkte je Muster: unten [W,F,F,F], mitte [W,W,F,F], oben [W,W,W,F]; größter einheitlicher Rand, dann nah an der Feldmitte
    const muster = {unten: 1, mitte: 2, oben: 3}, wahl = {};
    for (const [name, ab] of Object.entries(muster)){
      let best = null;
      for (const r of [4, 3, 2, 1]){
        for (let y = r + 4; y < H - r - 4; y++) for (let x = x0 + r + 2; x < x1 - r - 2; x++){
          const ok = bilder.every((imgs, v) => imgs.every(img => flach(img, x, y, r, v >= ab ? fuell : WEISS)));
          const abstand = Math.abs(x - (x0 + x1) / 2) + Math.abs(y - 48);
          if (ok && (!best || abstand < best.abstand)) best = {punkt: [x, y], abstand};
        }
        if (best) break;
      }
      if (!best) throw new Error('Bereich ' + i + ': kein Messpunkt für ' + name);
      wahl[name] = best.punkt;
    }
    bereiche.push({...wahl, farbe: fuell});
  }
  // meins/ungeprüft: Feld 5, Mensch gegen Roboter
  const sicht = [await Promise.all(sprachen.map(l => bild([1, 0, 0, 0], 0, l))), await Promise.all(sprachen.map(l => bild([1, 0, 0, 0], 1, l)))];
  alle.push(...sicht.flat());
  const [s0, s1] = felder[5];
  let meins = null;
  // Mensch und Roboter sind Strichzeichnungen (Striche knapp 5 Pixel breit): hier reicht 1 Pixel Rand
  for (const r of [2, 1]){
    for (let y = r + 4; y < 80 && !meins; y++) for (let x = s0 + r + 2; x < s1 - r - 2 && !meins; x++)
      for (const [a, b] of [[SCHWARZ, WEISS], [WEISS, SCHWARZ]])
        if (!meins && sicht[1].every(img => flach(img, x, y, r, a)) && sicht[0].every(img => flach(img, x, y, r, b))) meins = {punkt: [x, y], meins: a, ungeprueft: b};
    if (meins) break;
  }
  if (!meins) throw new Error('kein Messpunkt für meins/ungeprüft');
  // Kontrollpunkte: in allen gerenderten Plaketten dieselbe Farbe, mit Rand (schwarz 2, weiß 3 Pixel), damit
  // eine etwas andere Kantenglättung (Safari, Firefox) keinen Punkt grau macht; über die Breite verteilt
  const img0 = alle[0], kandidaten = [];
  for (let y = 4; y < img0.height - 4; y++) for (let x = 4; x < img0.width - 4; x++){
    const f = farbe(img0, x, y), rand = f.join() === SCHWARZ.join() ? 2 : f.join() === WEISS.join() ? 3 : 0;
    if (rand && alle.every(img => flach(img, x, y, rand, f))) kandidaten.push([x, y, ...f]);
  }
  const verteilt = (liste, n) => liste.length <= n ? liste : Array.from({length: n}, (_, j) => liste[Math.floor(j * (liste.length - 1) / (n - 1))]);
  const sortiert = l => l.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const kontrolle = [...verteilt(sortiert(kandidaten.filter(k => k[2] === 0)), 12), ...verteilt(sortiert(kandidaten.filter(k => k[2] === 255)), 8)];
  if (kontrolle.filter(k => k[2] === 0).length < 6) throw new Error('zu wenig schwarze Kontrollpunkte');
  return {breite: img0.width, hoehe: img0.height, kontrolle, bereiche, meins};
}"""

PRUEFEN = r"""async ([M, punkte]) => {
  const B = MACHART_BILD, fehler = [], farben = [];
  let n = 0;
  for (const l of Object.keys(KIH.T)) for (let z = 0; z < 256; z++) for (const p of [0, 1]){
    const c = [z >> 6 & 3, z >> 4 & 3, z >> 2 & 3, z & 3];
    if (!c.some(v => v) && p === 0) continue;   // alles selbst gibt es nur mit meins
    const img = await B.bildDaten(await B.pngBlob(KIH.badge({c, k: z & 1, p}, l))), r = B.pixelLesen(img, M);
    // die Farben an den öffentlichen Punkten (web/messpunkte.json): daraus muss kern.pixel_lesen dasselbe lesen
    farben.push([c, p, punkte.map(([x, y]) => { const i = (y * img.width + x) * 4; return [img.data[i], img.data[i + 1], img.data[i + 2]]; })]);
    n++;
    if (!r || r.stufen.join() !== c.join() || r.p !== p) fehler.push(`${l} ${c.join('')} m${p}: ${JSON.stringify(r)}`);
  }
  // Veränderte Bilder: kleiner, größer, verschoben -- nie raten
  const png = await B.pngBlob(KIH.badge({c: [1, 2, 3, 0], k: 0, p: 0}, 'de')), bm = await createImageBitmap(png);
  for (const [w, h, dx] of [[807, 124, 0], [404, 62, 0], [808, 124, 3]]){
    const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
    const x = cv.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, w, h); x.drawImage(bm, dx, 0, dx ? 808 : w, dx ? 124 : h);
    if (B.pixelLesen(x.getImageData(0, 0, w, h), M)) fehler.push(`verändertes Bild ${w}×${h}+${dx} wurde gelesen`);
  }
  return {n, fehler: fehler.slice(0, 10), anzahl: fehler.length, farben};
}"""


def herkunft():
    """Prüfsummen der Dateien, die die Pixel der PNG-Datei bestimmen: app.js (badge), schrift.js
    (Buchstaben) und bild.js (pngBlob, pixelLesen) ohne den Messpunkte-Block selbst."""
    aus = {}
    for name in ("app.js", "schrift.js", "bild.js"):
        with open(os.path.join(WEB, name), encoding="utf-8") as f:
            text = f.read()
        if name == "bild.js":
            text = BLOCK.sub(r"\1\3", text)
        aus[name] = hashlib.sha256(text.encode()).hexdigest()[:16]
    return aus


def oeffentlich(M):
    """web/messpunkte.json: die Punkte in der Reihenfolge, in der api/v1/explain?pixels= die Farben erwartet."""
    punkte = ([k[:2] for k in M["kontrolle"]]
              + [b[n] for b in M["bereiche"] for n in ("unten", "mitte", "oben")] + [M["meins"]["punkt"]])
    return {"width": M["breite"], "height": M["hoehe"], "tolerance": 12, "points": punkte,
            "note": "Machart badge PNG (808 x 124, unchanged): each point is [x, y], the 0-based pixel column and row "
                    "with the origin at the top left. Read the RGB colour of exactly that pixel (ignore alpha), keep this "
                    "order, and send them as GET https://machar.at/api/v1/explain?pixels=RRGGBB,RRGGBB,... "
                    "Only these colours leave your computer, never the image. Rules: https://machar.at/llms.txt"}


def stopp(text):
    print("FEHLER " + text, file=sys.stderr)
    sys.exit(1)


def main():
    pruefen = "--pruefen" in sys.argv
    if "--schnell" in sys.argv:
        with open(ZIEL, encoding="utf-8") as f:
            quelle = f.read()
        m = re.search(r"// aus: (\{.*?\})\n", quelle)
        if not m or json.loads(m.group(1)) != herkunft():
            stopp("Messpunkte in web/bild.js passen nicht mehr zu app.js/schrift.js/bild.js -- python3 -I werkzeuge/messpunkte-bauen.py, committen")
        block = re.search(r"const MESSPUNKTE = (\{.*\});", quelle)
        if not block:
            stopp("web/bild.js ohne Messpunkte -- python3 -I werkzeuge/messpunkte-bauen.py")
        with open(OEFFENTLICH, encoding="utf-8") as f:
            if json.load(f) != oeffentlich(json.loads(block.group(1))):
                stopp("web/messpunkte.json passt nicht zu web/bild.js -- python3 -I werkzeuge/messpunkte-bauen.py, committen")
        print("Messpunkte passen zu app.js, schrift.js und bild.js")
        return

    class Still(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Still, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with open(ZIEL, encoding="utf-8") as f:
        quelle = f.read()
    m = BLOCK.search(quelle)
    if not m:
        stopp("web/bild.js ohne // MESSPUNKTE-ANFANG … // MESSPUNKTE-ENDE")
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/chromium")
        pg = b.new_page()
        fehler = []
        pg.on("pageerror", lambda e: fehler.append(str(e)))
        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/zeige.html")
        pg.wait_for_function("window.KIH && window.MACHART_BILD")
        if fehler:
            stopp(f"Seite meldet Fehler: {fehler}")
        if pruefen:
            punkte = pg.evaluate("() => MACHART_BILD.MESSPUNKTE")
            if not punkte:
                stopp("web/bild.js hat noch keine Messpunkte -- python3 -I werkzeuge/messpunkte-bauen.py")
        else:
            punkte = pg.evaluate(SUCHEN)
        erg = pg.evaluate(PRUEFEN, [punkte, oeffentlich(punkte)["points"]])
        b.close()
    srv.shutdown()
    # Server (api/v1/explain?pixels=) liest aus denselben Farben dasselbe
    sys.path.insert(0, os.path.join(REPO, "server"))
    import kern
    for c, p, farben in erg["farben"]:
        r = kern.pixel_lesen([tuple(f) for f in farben], punkte)
        if not r or list(r["stufen"]) != c or r["meins"] != p:
            stopp(f"kern.pixel_lesen weicht ab: {c} m{p}: {r}")
    if erg["anzahl"]:
        stopp(f"pixelLesen liest {erg['anzahl']} von {erg['n']} falsch, etwa: {erg['fehler']}"
              + (" -- python3 -I werkzeuge/messpunkte-bauen.py" if pruefen else ""))
    if pruefen:
        print(f"Messpunkte stimmen ({erg['n']} Angaben in allen Sprachen, veränderte Bilder abgelehnt)")
        return
    text = ("// aus: " + json.dumps(herkunft(), separators=(",", ":")) + "\n"
            + "const MESSPUNKTE = " + json.dumps(punkte, separators=(",", ":")) + ";")
    with open(ZIEL, "w", encoding="utf-8") as f:
        f.write(quelle[:m.start(2)] + text + quelle[m.end(2):])
    with open(OEFFENTLICH, "w", encoding="utf-8") as f:
        json.dump(oeffentlich(punkte), f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(f"gebaut: Messpunkte in web/bild.js ({len(punkte['kontrolle'])} Kontrollpunkte, je Bereich 3, 1 für meins); "
          f"{erg['n']} Angaben in allen Sprachen richtig gelesen (Browser und Server), veränderte Bilder abgelehnt")


if __name__ == "__main__":
    main()
