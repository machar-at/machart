#!/usr/bin/env python3
"""Baut web/schrift.js: die Buchstaben der Plakette als Pfade.

Die Plakette setzt ihren Text nicht in einer Schrift des Rechners, sondern
zeichnet ihn als Umrisse aus Atkinson Hyperlegible Next (SIL OFL 1.1, siehe
werkzeuge/schrift/OFL.txt und web/vendor/LICENSE-atkinson-hyperlegible-next).
So sieht sie auf jedem Gerät gleich aus, sie lädt keine Schrift nach, und eine
PNG-Datei der Plakette hat auf jedem Rechner dieselben Pixel (Rückrichtung
PNG → Code, Vikunja 1396).

Aus der variablen Schrift werden die drei Schnitte 400, 600 und 700 erzeugt;
übernommen werden nur die Zeichen, die die Plakette in einer der Sprachen aus
web/app.js braucht, dazu das Kerning zwischen genau diesen Zeichen (GPOS).
Ligaturen gibt es keine: jedes Zeichen ist ein eigener Umriss.

Format von window.MACHART_SCHRIFT:
  {upm, w: {400|600|700: {g: {Zeichen: [Vorschub, Pfad]}, k: {Paar: Kerning}}}}
Koordinaten in Schrifteinheiten, y nach oben; im Pfad steht nur der erste Punkt
absolut (M x y), alles Weitere relativ (m l q c z), Punkte als „x y“, mehrere
Punkte eines Befehls mit Komma getrennt.

Aufruf: python3 -I werkzeuge/schrift-bauen.py   (nach jeder Änderung an den
Wörtern der Plakette in T, also ki, cats, resp; danach kern-bauen.py).
Mit --pruefen nur vergleichen (deploy.sh): Exit 1, wenn web/schrift.js veraltet ist.
"""
import json
import os
import subprocess
import sys

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCHRIFT = os.path.join(REPO, "werkzeuge", "schrift", "AtkinsonHyperlegibleNext-wght.ttf")
ZIEL = os.path.join(REPO, "web", "schrift.js")
RASTER = 4  # Schrifteinheiten je Pfadeinheit: 1000 → 250 je Geviert, bei 12 px 0,05 px, spart eine Stelle je Zahl


def stopp(text):
    print("FEHLER " + text, file=sys.stderr)
    sys.exit(1)


def texte():
    """Je Schnitt die Texte der Plakette, genau wie badge() in app.js sie setzt."""
    js = ("import {appLaden} from './werkzeuge/app-laden.mjs'; const K = appLaden(); const o = {};"
          "for (const [k, l] of Object.entries(K.T)) o[k] = {ki: l.ki, cats: l.cats.map(c => c.toLocaleLowerCase(k)), resp: l.resp};"
          "console.log(JSON.stringify(o));")
    roh = subprocess.run(["node", "--input-type=module", "-e", js], cwd=REPO, capture_output=True, text=True)
    if roh.returncode:
        stopp("app.js nicht lesbar: " + roh.stderr.strip())
    sprachen = json.loads(roh.stdout)
    return {
        400: [c for l in sprachen.values() for c in l["cats"]],          # Bereichsnamen
        600: [t for l in sprachen.values() for t in [l["ki"], *l["resp"]]] + ["?"],  # Kürzel, meins/ungeprüft, offene Wahl
        700: ["0123", "?"],                                               # Ziffern, offene Wahl
    }


class Pfad(BasePen):
    """Umriss als SVG-Pfad: nur der erste Punkt absolut (M), alles Weitere relativ (m l q c z).

    So steht im SVG fast nur Kleines, und die Plakette verschiebt einen Buchstaben, indem
    sie allein dieses erste M ändert. Gerundet wird der absolute Punkt, die Abstände kommen
    aus den gerundeten Punkten: es sammelt sich kein Rundungsfehler an.
    BasePen löst TrueType-Kurven mit mehreren Kontrollpunkten in einzelne Stücke auf."""

    def __init__(self, glyphen):
        super().__init__(glyphen)
        self.teile, self.jetzt, self.start, self.zuletzt = [], None, None, None

    def _weiter(self, befehl, *punkte):
        punkte = [(round(x / RASTER), round(y / RASTER)) for x, y in punkte]
        x0, y0 = self.jetzt
        rel = ",".join(f"{x - x0} {y - y0}" for x, y in punkte)
        # Gleicher Befehl wie davor: nur die Zahlen (SVG wiederholt den Befehl dann von selbst)
        self.teile.append(("," if befehl == self.zuletzt else befehl) + rel)
        self.jetzt, self.zuletzt = punkte[-1], befehl

    def _moveTo(self, p):
        if self.jetzt is None:
            self.jetzt = (round(p[0] / RASTER), round(p[1] / RASTER))
            self.teile.append(f"M{self.jetzt[0]} {self.jetzt[1]}")
            self.zuletzt = "M"
        else:
            self._weiter("m", p)
            self.zuletzt = "m*"  # nach m wären weitere Paare Linien: nie zusammenfassen
        self.start = self.jetzt

    def _lineTo(self, p):
        self._weiter("l", p)

    def _qCurveToOne(self, p1, p2):
        self._weiter("q", p1, p2)

    def _curveToOne(self, p1, p2, p3):
        self._weiter("c", p1, p2, p3)

    def _closePath(self):
        self.teile.append("z")
        self.jetzt, self.zuletzt = self.start, "z"  # nach z steht der Stift wieder am Anfang des Umrisses


def kern_lookups(font):
    """Nummern der Lookups des Merkmals kern (hängt nur von der Schrift ab, nicht vom Paar)."""
    gpos = font["GPOS"].table
    return sorted({i for fr in gpos.FeatureList.FeatureRecord if fr.FeatureTag == "kern" for i in fr.Feature.LookupListIndex})


def kerning(font, lookups, links, rechts):
    """Kerning zwischen zwei Glyphen aus den PairPos-Tabellen (0, wenn keins)."""
    gpos = font["GPOS"].table
    for i in lookups:
        lookup = gpos.LookupList.Lookup[i]
        for st in lookup.SubTable:
            if lookup.LookupType == 9:  # Erweiterung: die eigentliche Tabelle steckt darin
                st = st.ExtSubTable
            if getattr(st, "LookupType", 2) != 2 or links not in st.Coverage.glyphs:
                continue
            if st.Format == 1:
                for pv in st.PairSet[st.Coverage.glyphs.index(links)].PairValueRecord:
                    if pv.SecondGlyph == rechts:
                        return getattr(pv.Value1, "XAdvance", 0) or 0
            else:
                c1, c2 = st.ClassDef1.classDefs.get(links, 0), st.ClassDef2.classDefs.get(rechts, 0)
                wert = getattr(st.Class1Record[c1].Class2Record[c2].Value1, "XAdvance", 0) or 0
                if wert:
                    return wert
    return 0


def main():
    gesamt = TTFont(SCHRIFT)
    upm = gesamt["head"].unitsPerEm
    aus = {"upm": upm / RASTER, "w": {}}
    for gewicht, liste in texte().items():
        font = instancer.instantiateVariableFont(gesamt, {"wght": gewicht})  # ohne inplace: eine Kopie
        cmap, glyphen = font.getBestCmap(), font.getGlyphSet()
        zeichen = sorted(set("".join(liste)))
        g = {}
        for z in zeichen:
            if ord(z) not in cmap:
                stopp(f"Zeichen {z!r} fehlt in der Schrift ({gewicht})")
            name = cmap[ord(z)]
            pen = Pfad(glyphen)
            glyphen[name].draw(pen)
            g[z] = [round(glyphen[name].width / RASTER, 2), "".join(pen.teile)]
        # Kerning nur für Paare, die in den Texten wirklich nebeneinander stehen
        paare = {t[i:i + 2] for t in liste for i in range(len(t) - 1)}
        k, lookups = {}, kern_lookups(font)
        for p in sorted(paare):
            wert = kerning(font, lookups, cmap[ord(p[0])], cmap[ord(p[1])])
            if wert:
                k[p] = round(wert / RASTER, 2)
        aus["w"][str(gewicht)] = {"g": g, "k": k}
    kopf = ("// Erzeugt von werkzeuge/schrift-bauen.py; nicht von Hand ändern.\n"
            "// Umrisse aus Atkinson Hyperlegible Next, Copyright 2020-2024 The Atkinson Hyperlegible Next\n"
            "// Project Authors, SIL Open Font License 1.1 (vendor/LICENSE-atkinson-hyperlegible-next).\n")
    inhalt = kopf + "window.MACHART_SCHRIFT = " + json.dumps(aus, ensure_ascii=False, separators=(",", ":")) + ";\n"
    n = sum(len(w["g"]) for w in aus["w"].values())
    if "--pruefen" in sys.argv:  # für deploy.sh: passt web/schrift.js noch zu T und zur Schrift?
        with open(ZIEL, encoding="utf-8") as f:
            if f.read() != inhalt:
                stopp("web/schrift.js veraltet -- python3 -I werkzeuge/schrift-bauen.py, dann kern-bauen.py, committen")
        print("web/schrift.js aktuell")
        return
    with open(ZIEL, "w", encoding="utf-8") as f:
        f.write(inhalt)
    print(f"gebaut: web/schrift.js ({n} Zeichen in {len(aus['w'])} Schnitten, {len(inhalt.encode())} Bytes)")


if __name__ == "__main__":
    main()
