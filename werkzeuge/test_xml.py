#!/usr/bin/env python3
"""Prüft XML und JSON-LD der Schnittstelle (Vikunja 1391) gegen web/schema/v1.xsd und gegen die Angabe.

Für alle 10 975 Angaben in allen Sprachen: das XML aus schnittstelle.antwort() ist gültig nach dem XSD,
und seine Felder (Stufen, Unterpunkte, own_view, Code, Sprache, Satz, Link) sagen dasselbe wie die
Angabe; das JSON-LD ebenso. Dazu Fälle, die das XSD abweisen muss.

Aufruf: python3 -I werkzeuge/test_xml.py   (braucht python-lxml)
"""
import json
import os
import sys

from lxml import etree

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "server"))
import kern  # noqa: E402
import schnittstelle  # noqa: E402

NS = "{" + schnittstelle.XML_NS + "}"
XSD = etree.XMLSchema(etree.parse(os.path.join(REPO, "web", "schema", "v1.xsd")))
fehler = []


def pruefe(name, bedingung, info=""):
    if not bedingung:
        print(f"FEHL  {name} -- {info}")
        fehler.append(name)


def main():
    n = 0
    for lang in kern.SPRACHEN:
        for st in kern.angaben():
            a = schnittstelle.antwort(st, lang)
            wo = f"{kern.encode(st)} {lang}"
            x = etree.fromstring(a["xml"].encode())
            pruefe(f"XSD: {wo}", XSD.validate(x), XSD.error_log)
            details = [e.tag[len(NS):] for e in x.find(NS + "details")]
            ist = ([int(x.find(NS + b).text) for b in schnittstelle.BEREICHE], details, x.find(NS + "own_view").text,
                   x.get("code"), x.find(NS + "sentence").get("lang"), x.find(NS + "sentence").text, x.find(NS + "link").text)
            soll = (list(st[0]), a["statement"]["details"], "true" if st[2] else "false", a["code"], lang, a["sentence"], a["link"])
            pruefe(f"XML-Felder: {wo}", ist == soll, (ist, soll))
            # über JSON hin und zurück: prüft nebenbei, dass es serialisierbar bleibt und own_view ein bool ist
            jl = json.loads(json.dumps(a["jsonld"]))
            werte = {p["name"].split(" ", 1)[1]: p["value"] for p in [jl["identifier"], *jl["additionalProperty"]]}
            pruefe(f"JSON-LD-Felder: {wo}", werte == {"statement": a["code"], **dict(zip(schnittstelle.BEREICHE, st[0])),
                                                       "details": a["statement"]["details"], "own_view": bool(st[2])}, werte)
            n += 1
    ok = '<machart xmlns="https://machar.at/ns/v1" code="v1-a0333-d1-m0"><idea>0</idea><research>3</research><content>3</content><polish>3</polish><details>{d}</details><own_view>false</own_view></machart>'
    pruefe("XSD: Minimalform ohne Satz und Link gültig", XSD.validate(etree.fromstring(ok.format(d="<text/>").encode())), XSD.error_log)
    abweisen = [("Stufe 4", ok.replace("<idea>0</idea>", "<idea>4</idea>").format(d="")),
                    ("Unterpunkt doppelt", ok.format(d="<text/><text/>")),
                    ("Unterpunkte falsch sortiert", ok.format(d="<translation/><text/>")),
                    ("unbekannter Unterpunkt", ok.format(d="<video/>")),
                    ("Code mit d01", ok.replace("-d1-", "-d01-").format(d="")),
                    ("Code großgeschrieben", ok.replace("v1-a0333-d1-m0", "V1-A0333-D1-M0").format(d="")),
                    ("ohne own_view", ok.replace("<own_view>false</own_view>", "").format(d="")),
                    ("falscher Namensraum", ok.replace("ns/v1", "ns/v2").format(d=""))]
    for name, x in abweisen:
        pruefe(f"XSD weist ab: {name}", not XSD.validate(etree.fromstring(x.encode())), "angenommen")
    print(f"{n} Antworten geprüft (XSD, XML- und JSON-LD-Felder), {1 + len(abweisen)} Sonderfälle")
    print(f"\n{len(fehler)} FEHLER" if fehler else "alles gut")
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
