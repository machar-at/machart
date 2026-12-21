# E2E: Angabe in Dokumente schreiben und lesen (web/dokument.js, Vikunja 1393), im Browser unter der CSP von csp-eigen.
# Testdateien baut LibreOffice (mit und ohne vorhandene eigene Eigenschaft); geprüft wird mit fremden Werkzeugen:
# Python zipfile (CRC) und LibreOffice (öffnet die Datei, sieht die Eigenschaft Machart, Text und andere Eigenschaften bleiben).
# Aufruf: (cd web && python3 -m http.server 8765 --bind 127.0.0.1) & python3 -I e2e-dokument.py e2e-dokument-ergebnis.txt
# Braucht python-playwright, /usr/bin/chromium, soffice.
import base64
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import warnings
import zipfile
from playwright.sync_api import sync_playwright
BASE = 'http://127.0.0.1:8765/'; OUT = sys.argv[1]
CSP = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
CODE = 'v1-a0333-d1-m0'; LINK = 'https://machar.at/zeige.html#' + CODE
res = []
def ok(name, cond, info=''): res.append(('OK  ' if cond else 'FEHL') + '  ' + name + (' — ' + str(info) if info and not cond else ''))
tmp = tempfile.mkdtemp()

# Flache OpenDocument-Dateien als Quelle; mit_eigenschaft: schon eine eigene Eigenschaft (muss erhalten bleiben)
def flach(art, mit_eigenschaft):
    meta = '<office:meta><meta:user-defined meta:name="Projekt">Test</meta:user-defined></office:meta>' if mit_eigenschaft else ''
    ns = ('xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0" '
          'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
          'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
          'xmlns:presentation="urn:oasis:names:tc:opendocument:xmlns:presentation:1.0"')
    koerper = {
        'text': '<office:text><text:p>Hallo Machart</text:p></office:text>',
        'spreadsheet': '<office:spreadsheet><table:table table:name="T"><table:table-row><table:table-cell office:value-type="string"><text:p>Hallo Machart</text:p></table:table-cell></table:table-row></table:table></office:spreadsheet>',
        'presentation': '<office:presentation><draw:page draw:name="S1"><draw:frame svg:width="10cm" svg:height="2cm" svg:x="1cm" svg:y="1cm"><draw:text-box><text:p>Hallo Machart</text:p></draw:text-box></draw:frame></draw:page></office:presentation>',
    }[art]
    return f'<?xml version="1.0" encoding="UTF-8"?><office:document {ns} office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.{art}">{meta}<office:body>{koerper}</office:body></office:document>'

ENDUNG = {'text': ('fodt', ['odt', 'docx']), 'spreadsheet': ('fods', ['ods', 'xlsx']), 'presentation': ('fodp', ['odp', 'pptx'])}
dateien = {}
for art, (quelle, ziele) in ENDUNG.items():
    for mit in (False, True):
        pfad = os.path.join(tmp, f'{art}-{int(mit)}.{quelle}'); open(pfad, 'w').write(flach(art, mit))
        for z in ziele:
            subprocess.run(['soffice', '--headless', '--convert-to', z, '--outdir', tmp, pfad], check=True, capture_output=True)
            dateien[(z, mit)] = open(os.path.join(tmp, f'{art}-{int(mit)}.{z}'), 'rb').read()

def neu_zip(paare):   # dict oder Liste von Paaren (dann auch doppelte Namen)
    buf = io.BytesIO(); z = zipfile.ZipFile(buf, 'w')
    for n, d in (paare.items() if isinstance(paare, dict) else paare): z.writestr(n, d)
    z.close(); return buf.getvalue()
def eintraege(daten): z = zipfile.ZipFile(io.BytesIO(daten)); return {n: z.read(n) for n in z.namelist()}
def inhalt(r): return eintraege(r['daten']) if 'daten' in r else {}
def sieht_machart(lo): return f'meta:name="Machart">{LINK}<' in lo.replace('&amp;', '&')
FLACH = {'docx': 'fodt', 'odt': 'fodt', 'xlsx': 'fods', 'ods': 'fods', 'pptx': 'fodp', 'odp': 'fodp'}
def libreoffice(pfad, endung):   # LibreOffice liest die Datei und schreibt sie als flaches XML: das, was es darin sieht
    aus = os.path.join(tmp, 'aus'); os.makedirs(aus, exist_ok=True)
    subprocess.run(['soffice', '--headless', '--convert-to', FLACH[endung], '--outdir', aus, pfad], capture_output=True)
    ziel = os.path.join(aus, os.path.splitext(os.path.basename(pfad))[0] + '.' + FLACH[endung])
    return open(ziel, encoding='utf-8').read() if os.path.exists(ziel) else ''

# Auch bei einem Absturz eine Ergebnisdatei schreiben: sonst läse man die alte für die neue
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/chromium')
        ctx = b.new_context(locale='de-DE')
        def csp(r):
            if r.request.resource_type != 'document': return r.continue_()
            a = r.fetch(); r.fulfill(response=a, headers={**a.headers, 'content-security-policy': CSP})
        ctx.route('**/*', csp)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: m.type == 'error' and errs.append(m.text))
        pg.goto(BASE + 'index.html'); pg.wait_for_timeout(500)
        ok('dokument.js ist nicht von Anfang an geladen', pg.evaluate('() => !window.MACHART_DOK'))
        pg.evaluate('() => MACHART_BILD.dokument()')
        ok('dokument.js lädt bei Bedarf, ohne Fehler unter der CSP', pg.evaluate('() => !!window.MACHART_DOK') and not errs, errs)

        def schreiben(daten):
            r = pg.evaluate("""async ([b64, link]) => { const roh = Uint8Array.from(atob(b64), z => z.charCodeAt(0));
                try { const {blob, art} = await MACHART_DOK.schreiben(roh.buffer, link); const u = new Uint8Array(await blob.arrayBuffer());
                      let t = ''; for (const z of u) t += String.fromCharCode(z); return {art, typ: blob.type, b64: btoa(t)}; }
                catch (e) { return {fehler: e.art || String(e)}; } }""", [base64.b64encode(daten).decode(), LINK])
            if 'b64' in r: r['daten'] = base64.b64decode(r.pop('b64'))
            return r
        def abgelehnt(name, daten, art): r = schreiben(daten); ok(f'{name}: abgelehnt ({art})', r.get('fehler') == art, r)
        def lesen(daten):
            return pg.evaluate("""async b64 => { const roh = Uint8Array.from(atob(b64), z => z.charCodeAt(0));
                try { return await MACHART_DOK.lesen(roh.buffer); } catch (e) { return 'Fehler: ' + e.message; } }""",
                               base64.b64encode(daten).decode())

        for (endung, mit), daten in sorted(dateien.items()):
            name = f'{endung} {"mit" if mit else "ohne"} eigene Eigenschaft'
            res.append(name)
            ok('vorher keine Angabe', lesen(daten) is None)
            r = schreiben(daten)
            if 'fehler' in r: ok('geschrieben', False, r['fehler']); continue
            ok(f'Art {endung}', r['art'] == endung, r['art'])
            pfad = os.path.join(tmp, f'neu-{int(mit)}.{endung}'); open(pfad, 'wb').write(r['daten'])
            z = zipfile.ZipFile(pfad)
            ok('ZIP heil (Python zipfile, CRC)', z.testzip() is None)
            if endung.startswith('od'):
                ok('OpenDocument: mimetype zuerst und ungepackt', z.infolist()[0].filename == 'mimetype' and z.infolist()[0].compress_type == 0)
            alt = zipfile.ZipFile(io.BytesIO(daten))
            gleich = [n for n in alt.namelist() if n not in ('docProps/custom.xml', '_rels/.rels', '[Content_Types].xml', 'meta.xml', 'META-INF/manifest.xml')]
            ok('übrige Einträge unverändert, auch gepackt (Größe, CRC)', all(alt.read(n) == z.read(n) and alt.getinfo(n).compress_size == z.getinfo(n).compress_size
                                                                         and alt.getinfo(n).CRC == z.getinfo(n).CRC for n in gleich))
            ok('lesen() findet den Link', lesen(r['daten']) == LINK, lesen(r['daten']))
            lo = libreoffice(pfad, endung)
            ok('LibreOffice öffnet die Datei, Text bleibt', 'Hallo Machart' in lo)
            ok('LibreOffice sieht die Eigenschaft Machart', sieht_machart(lo), lo[lo.find('<office:meta'):lo.find('</office:meta>')][:300])
            if mit: ok('vorhandene Eigenschaft bleibt', 'meta:name="Projekt">Test<' in lo)
            zwei = schreiben(r['daten'])
            z2 = zipfile.ZipFile(io.BytesIO(zwei['daten']))
            roh = b''.join(z2.read(n) for n in z2.namelist() if n in ('docProps/custom.xml', 'meta.xml'))
            ok('zweimal geschrieben: Machart genau einmal', roh.count(b'Machart') == 1 and lesen(zwei['daten']) == LINK, roh.count(b'Machart'))

        res.append('ODT ganz ohne meta.xml')
        odt = zipfile.ZipFile(io.BytesIO(dateien[('odt', False)]))
        buf = io.BytesIO(); z = zipfile.ZipFile(buf, 'w')
        for i in odt.infolist():
            if i.filename == 'meta.xml': continue
            d = odt.read(i.filename)
            if i.filename == 'META-INF/manifest.xml': d = re.sub(rb'<manifest:file-entry[^>]*full-path="meta.xml"[^>]*/>', b'', d)
            z.writestr(i, d)
        z.close(); r = schreiben(buf.getvalue())
        pfad = os.path.join(tmp, 'ohnemeta.odt'); open(pfad, 'wb').write(r.get('daten', b''))
        lo = libreoffice(pfad, 'odt')
        ok('geschrieben, Manifest nennt meta.xml, LibreOffice sieht Machart', b'meta.xml' in zipfile.ZipFile(pfad).read('META-INF/manifest.xml')
           and sieht_machart(lo) and 'Hallo Machart' in lo, r.get('fehler'))

        res.append('Generator und Erklärungsseite')
        pg2 = ctx.new_page(); errs2 = []
        pg2.on('pageerror', lambda e: errs2.append(str(e)))
        pg2.goto(BASE + 'index.html'); pg2.wait_for_timeout(500); pg2.locator('label:has(#p0)').click()
        gezaehlt = []; pg2.route('**/zaehle', lambda r: (gezaehlt.append(json.loads(r.request.post_data)), r.fulfill(status=204)))
        with pg2.expect_download() as d, pg2.expect_request('**/zaehle'):
            pg2.set_input_files('#dateiRein', files=[{'name': 'bericht.docx', 'mimeType': 'application/octet-stream', 'buffer': dateien[('docx', True)]}])
        neu = open(d.value.path(), 'rb').read()
        ok('Feld lädt bericht-machart.docx herunter, zählt out=datei, art=docx', d.value.suggested_filename == 'bericht-machart.docx'
           and [(z.get('out'), z.get('art')) for z in gezaehlt] == [('datei', 'docx')] and not errs2, (d.value.suggested_filename, gezaehlt, errs2))
        ok('Hinweis: Datei gespeichert', 'Angabe eingetragen' in pg2.inner_text('#toast'), pg2.inner_text('#toast'))
        pg4 = ctx.new_page(); pg4.route('**/dokument*.js', lambda r: r.abort()); pg4.goto(BASE + 'index.html'); pg4.wait_for_timeout(400)
        pg4.locator('label:has(#p0)').click()
        pg4.set_input_files('#dateiRein', files=[{'name': 'b.docx', 'mimeType': 'application/octet-stream', 'buffer': dateien[('docx', False)]}]); pg4.wait_for_timeout(800)
        ok('dokument.js nicht ladbar: Hinweis zur Verbindung, nicht zum Format', 'nicht laden' in pg4.inner_text('#toast'), pg4.inner_text('#toast'))
        pg3 = ctx.new_page(); pg3.goto(BASE + 'zeige.html'); pg3.wait_for_timeout(400)
        ok('Erklärungsseite: dokument.js noch nicht geladen', pg3.evaluate('() => !window.MACHART_DOK'))
        pg3.set_input_files('#bild', files=[{'name': 'x.odt', 'mimeType': 'application/octet-stream', 'buffer': r['daten']}]); pg3.wait_for_timeout(900)
        ok('Erklärungsseite liest die Angabe aus dem ODT', pg3.evaluate('() => location.hash') == '#' + CODE, pg3.evaluate('() => location.hash'))
        pg3.goto(BASE + 'zeige.html'); pg3.wait_for_timeout(400)
        pg3.set_input_files('#bild', files=[{'name': 'x.docx', 'mimeType': 'application/octet-stream', 'buffer': dateien[('docx', False)]}]); pg3.wait_for_timeout(900)
        ok('Dokument ohne Angabe: Hinweis „keine lesbare Angabe“', 'keine lesbare Machart-Angabe' in pg3.inner_text('#bildNein'), pg3.inner_text('#bildNein'))

        res.append('OOXML-Sonderfälle')
        mit, docx = eintraege(dateien[('docx', True)]), eintraege(dateien[('docx', False)])
        rels = re.sub(rb'<Relationship[^>]*custom-properties[^>]*/>', b'', mit['_rels/.rels'])
        r = schreiben(neu_zip({**mit, '_rels/.rels': rels}))
        n = inhalt(r)
        ok('custom.xml ohne Verweis: Eigenschaften bleiben, ein Verweis, ein Override', b'Projekt' in n.get('docProps/custom.xml', b'')
           and n['_rels/.rels'].count(b'custom-properties') == 1 and n['[Content_Types].xml'].lower().count(b'/docprops/custom.xml') == 1, r.get('fehler'))
        rels = mit['_rels/.rels'].replace(b'Target="docProps/custom.xml"', b'Target="/docProps/Custom.xml"')
        r = schreiben(neu_zip({**mit, '_rels/.rels': rels}))
        n = inhalt(r)
        ok('Verweis /docProps/Custom.xml (andere Schreibung): kein zweiter Eintrag, Eigenschaften bleiben',
           [k for k in n if k.lower() == 'docprops/custom.xml'] == ['docProps/custom.xml'] and b'Projekt' in n['docProps/custom.xml'] and b'Machart' in n['docProps/custom.xml'], (r.get('fehler'), list(n)))
        gross = {('_RELS/.rels' if k == '_rels/.rels' else k): v for k, v in docx.items()}
        r = schreiben(neu_zip(gross)); n = inhalt(r)
        ok('_RELS/.rels (andere Schreibung), ohne custom.xml: ein rels-Eintrag mit Verweis',
           [k for k in n if k.lower() == '_rels/.rels'] == ['_RELS/.rels'] and b'custom-properties' in n['_RELS/.rels'], (r.get('fehler'), list(n)))
        klein = mit['docProps/custom.xml'].replace(b'name="Projekt"', b'name="machart"')
        r = schreiben(neu_zip({**mit, 'docProps/custom.xml': klein}))
        ok('Eigenschaft „machart“ (klein) wird ersetzt, nicht verdoppelt', eintraege(r['daten'])['docProps/custom.xml'].lower().count(b'name="machart"') == 1)
        strict = neu_zip({**docx, '_rels/.rels': docx['_rels/.rels'].replace(b'http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument', b'http://purl.oclc.org/ooxml/officeDocument/relationships/officeDocument')})
        abgelehnt('Strict OOXML', strict, 'format')
        warnings.simplefilter('ignore')   # zipfile warnt beim doppelten Namen
        abgelehnt('doppelter Eintrag', neu_zip([*docx.items(), ('docProps/app.xml', b'<x/>')]), 'format')
        sig = neu_zip({**docx, '_rels/.rels': docx['_rels/.rels'].replace(b'</Relationships>', b'<Relationship Id="rS" Type="http://schemas.openxmlformats.org/package/2006/relationships/digital-signature/origin" Target="sig/origin.sigs"/></Relationships>')})
        abgelehnt('Signatur nur über den Paketverweis', sig, 'signiert')

        res.append('Ablehnen')
        sig = neu_zip({**docx, '_xmlsignatures/sig1.xml': '<x/>'})
        abgelehnt('signiertes DOCX', sig, 'signiert')
        sig = neu_zip({**eintraege(dateien[('odt', False)]), 'META-INF/documentsignatures.xml': '<x/>'})
        abgelehnt('signiertes ODT', sig, 'signiert')
        abgelehnt('verschlüsseltes Office (OLE)', bytes([0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1, 0x1a, 0xe1]) + bytes(504), 'verschluesselt')
        abgelehnt('fremdes ZIP', neu_zip({'a.txt': 'x'}), 'format')
        abgelehnt('kein ZIP', b'hallo welt', 'format')
        ok('keine Skriptfehler', not errs, errs)
        b.close()
except Exception as e:
    res.append(f'FEHL  Abbruch: {type(e).__name__}: {(str(e).splitlines() or [""])[0]}')

open(OUT, 'w').write('E2E Dokumente, lokal unter der CSP von csp-eigen, Chromium (Playwright), Testdateien aus LibreOffice\n\n' + '\n'.join(res) + '\n')
print('\n'.join(res))
sys.exit(1 if any(r.startswith('FEHL') for r in res) else 0)
