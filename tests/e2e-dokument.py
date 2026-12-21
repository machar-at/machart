# E2E: Angabe in Dokumente schreiben und lesen (web/dokument.js, Vikunja 1393), im Browser unter der CSP von csp-eigen.
# Testdateien baut LibreOffice (mit und ohne vorhandene eigene Eigenschaft); geprüft wird mit fremden Werkzeugen:
# Python zipfile (CRC) und LibreOffice (öffnet die Datei, sieht die Eigenschaft Machart, Text und andere Eigenschaften bleiben).
# Geprüft wird, was ausgerollt wird (verkleinerte Skripte): erst python3 -I werkzeuge/ausgabe-bauen.py /tmp/machart-aus
# Aufruf: (cd /tmp/machart-aus && python3 -m http.server 8765 --bind 127.0.0.1) & python3 -I tests/e2e-dokument.py tests/e2e-dokument-ergebnis.txt
# MP3 (ID3-Frame TXXX „Machart“): Testdateien aus ffmpeg (ID3v2.3 mit Cover, v2.4, ohne Tag); geprüft mit ffprobe,
# exiftool und ffmpeg (dekodiert ohne Fehler); die Tondaten bleiben Byte für Byte.
# PDF (angehängtes Update: /Machart im Info-Wörterbuch und XMP): Testdateien aus LibreOffice (auch PDF/A mit XMP und
# verschlüsselt), pdflatex (Objektströme, Querverweis-Strom) und Chromium; geprüft mit pdfinfo, pdftotext, exiftool und
# Ghostscript; das Original bleibt Byte für Byte vorn.
# MP4, MOV, M4A (XMP-Block am Dateiende): Testdateien aus ffmpeg (Metadaten hinten, vorn, zerstückelt), dazu eins mit
# XMP von exiftool; geprüft mit exiftool, ffprobe und ffmpeg (dekodiert ohne Fehler).
# WebM, MKV (Tag MACHART): Testdateien aus ffmpeg (mit reserviertem Platz), eine Aufnahme aus MediaRecorder (ohne
# SeekHead) und eine mit Tags hinter den Clustern; geprüft mit ffprobe, exiftool, ffmpeg und eigener SeekHead-Prüfung.
# Braucht python-playwright, /usr/bin/chromium, soffice, ffmpeg, ffprobe, exiftool, pdflatex, poppler (pdfinfo, pdftotext), gs.
import atexit
import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import warnings
import zipfile
import zlib
from playwright.sync_api import sync_playwright
BASE = 'http://127.0.0.1:8765/'; OUT = sys.argv[1]
CSP = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
CODE = 'v1-a0333-d1-m0'; LINK = 'https://machar.at/zeige.html#' + CODE
res = []
def ok(name, cond, info=''): res.append(('OK  ' if cond else 'FEHL') + '  ' + name + (' — ' + str(info) if info and not cond else ''))
tmp = tempfile.mkdtemp()
atexit.register(shutil.rmtree, tmp, True)   # Testdateien auch nach einem Abbruch weg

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
# MP3-Testdateien: eine Sekunde Sinuston
cover = os.path.join(tmp, 'cover.png')
subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=96x96', '-frames:v', '1', cover], check=True)   # einige KB: Frame-Größe über 127
MP3 = {}
for name, args in [('v2.3 mit Cover', ['-i', cover, '-map', '0', '-map', '1', '-c:v', 'copy', '-id3v2_version', '3', '-metadata', 'title=Titel', '-metadata', 'artist=Wer']),
                   ('v2.4', ['-id3v2_version', '4', '-metadata', 'title=Titel']),
                   ('ohne Tag', ['-id3v2_version', '0', '-write_id3v1', '0'])]:
    pfad = os.path.join(tmp, name.replace(' ', '_') + '.mp3')
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=d=1', *args, '-c:a', 'libmp3lame', pfad], check=True)
    MP3[name] = open(pfad, 'rb').read()
def id3_ende(b):   # erstes Byte hinter dem ID3v2-Tag
    if b[:3] != b'ID3': return 0
    return 10 + ((b[6] & 127) << 21 | (b[7] & 127) << 14 | (b[8] & 127) << 7 | (b[9] & 127)) + (10 if b[5] & 0x10 else 0)
def ffprobe_tags(pfad):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format_tags', '-of', 'json', pfad], capture_output=True, text=True).stdout or '{}')
    return j.get('format', {}).get('tags', {})

# PDF-Testdateien
PDF = {}
fodt = os.path.join(tmp, 'pdf.fodt'); open(fodt, 'w').write(flach('text', False))
for name, filter_ in [('LibreOffice', 'pdf'), ('LibreOffice PDF/A (mit XMP)', 'pdf:writer_pdf_Export:{"SelectPdfVersion":{"type":"long","value":"2"}}'),
                      ('verschlüsselt', 'pdf:writer_pdf_Export:{"EncryptFile":{"type":"boolean","value":"true"},"DocumentOpenPassword":{"type":"string","value":"geheim"}}')]:
    aus = os.path.join(tmp, 'pdf-' + str(len(PDF))); subprocess.run(['soffice', '--headless', '--convert-to', filter_, '--outdir', aus, fodt], check=True, capture_output=True)
    PDF[name] = open(os.path.join(aus, 'pdf.pdf'), 'rb').read()
tex = os.path.join(tmp, 'tex'); os.makedirs(tex)
open(os.path.join(tex, 't.tex'), 'w').write('\\documentclass{article}\\begin{document}Hallo Machart\\end{document}\n')
subprocess.run(['pdflatex', '-interaction=batchmode', 't.tex'], cwd=tex, check=True, capture_output=True)
PDF['pdflatex (Objektströme)'] = open(os.path.join(tex, 't.pdf'), 'rb').read()
def pdf_bauen(info=b'<< /Producer (Test) >>', meta=None, extra=0, nachspann=b''):
    # kleines gültiges PDF (Tabelle als Querverweis): meta = fertiges Metadaten-Objekt (ohne „n 0 obj“), extra = Zahl leerer Objekte
    teile = [b'%PDF-1.7\n']; off = {}
    def obj(n, body): off[n] = sum(len(t) for t in teile); teile.append(b'%d 0 obj\n' % n + body + b'\nendobj\n')
    obj(1, b'<< /Type /Catalog /Pages 2 0 R' + (b' /Metadata 6 0 R' if meta else b'') + b' >>')
    obj(2, b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>'); obj(3, b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R >>')
    inh = b'0 0 m 100 100 l S'; obj(4, b'<< /Length %d >>\nstream\n' % len(inh) + inh + b'\nendstream')
    obj(5, info)
    if meta: obj(6, meta)
    n = 7 + extra
    for i in range(7, n): obj(i, b'null')
    x = sum(len(t) for t in teile)
    teile.append(b'xref\n0 %d\n0000000000 65535 f\r\n' % n + b''.join((b'%010d 00000 n\r\n' % off[i]) if i in off else b'0000000000 00000 f\r\n' for i in range(1, n))
                 + b'trailer\n<< /Size %d /Root 1 0 R /Info 5 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (n, x) + nachspann)
    return b''.join(teile)
def xmp_alt(titel): return ('<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
    f'<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title><rdf:Alt><rdf:li xml:lang="x-default">{titel}</rdf:li></rdf:Alt></dc:title></rdf:Description>'
    '</rdf:RDF></x:xmpmeta><?xpacket end="w"?>').encode()
def pdf_pruefen(pfad):   # was fremde Leser sagen: Info, XMP, Text, Fehlermeldungen
    info = subprocess.run(['pdfinfo', '-custom', pfad], capture_output=True, text=True)
    meta = subprocess.run(['pdfinfo', '-meta', pfad], capture_output=True, text=True).stdout
    txt = subprocess.run(['pdftotext', pfad, '-'], capture_output=True, text=True)
    gs = subprocess.run(['gs', '-q', '-dNOPAUSE', '-dBATCH', '-dSAFER', '-sDEVICE=nullpage', pfad], capture_output=True, text=True)
    ex = subprocess.run(['exiftool', '-s3', '-Machart', pfad], capture_output=True, text=True).stdout.strip()
    return {'info': info.stdout, 'meta': meta, 'text': txt.stdout, 'fehler': (info.stderr + txt.stderr + gs.stdout + gs.stderr).strip(), 'exif': ex}

# MP4-Testdateien: zwei Sekunden Testbild und Ton
MP4 = {}
for name, endung, args in [('MP4 (moov hinten)', 'mp4', ['-c:v', 'libx264', '-c:a', 'aac']),
                           ('MP4 faststart (moov vorn)', 'mp4', ['-c:v', 'libx264', '-c:a', 'aac', '-movflags', '+faststart']),
                           ('MP4 zerstückelt', 'mp4', ['-c:v', 'libx264', '-c:a', 'aac', '-movflags', 'frag_keyframe+empty_moov']),
                           ('MOV', 'mov', ['-c:v', 'libx264', '-c:a', 'aac']),
                           ('M4A', 'm4a', ['-vn', '-c:a', 'aac'])]:
    pfad = os.path.join(tmp, 'v-' + str(len(MP4)) + '.' + endung)
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=d=2:s=160x120', '-f', 'lavfi', '-i', 'sine=d=2', *args, '-shortest', pfad], check=True)
    MP4[name] = (endung, open(pfad, 'rb').read())
alt_xmp = os.path.join(tmp, 'v-alt.mp4'); open(alt_xmp, 'wb').write(MP4['MP4 (moov hinten)'][1])
subprocess.run(['exiftool', '-q', '-overwrite_original', '-XMP-dc:Title=Alt', alt_xmp], check=True)
MP4['MP4 mit XMP von exiftool'] = ('mp4', open(alt_xmp, 'rb').read())
def mp4_pruefen(pfad):
    j = json.loads(subprocess.run(['exiftool', '-j', '-XMP:all', pfad], capture_output=True, text=True).stdout or '[{}]')[0]
    dek = subprocess.run(['ffmpeg', '-v', 'error', '-i', pfad, '-f', 'null', '-'], capture_output=True, text=True)
    return j, dek.stderr.strip() or (f'Rückgabe {dek.returncode}' if dek.returncode else '')

# Matroska: kleine EBML-Hilfen für Testdateien und Prüfungen
def ev(b, i, ident=False):
    f = b[i]; l = 1
    while l <= 8 and not f & (0x80 >> (l - 1)): l += 1
    v = f if ident else f & (0xff >> l)
    for k in range(1, l): v = v << 8 | b[i + k]
    return v, l, (not ident and v == (1 << (7 * l)) - 1)
def ebml_oben(b):   # (seg_start, seg_daten, seg_groesse oder None, [(id, start, daten, ende)] bis zum Ende)
    i = ev(b, 0, True)[1]; g, gl, _ = ev(b, i); s = i + gl + g
    sid, sl, _ = ev(b, s, True); sg, sgl, offen = ev(b, s + sl); d = s + sl + sgl; e = len(b) if offen else d + sg; aus = []; p = d
    while p < e:
        eid, il, _ = ev(b, p, True); eg, egl, eo = ev(b, p + il); ed = p + il + egl
        aus.append((eid, p, ed, None if eo else ed + eg))
        if eo: break
        p = ed + eg
    return s, d, (None if offen else sg), aus
def ebml_kinder(b, p, ende):   # (id, start, daten, ende) der Elemente in b[p:ende]
    while p < ende:
        eid, il, _ = ev(b, p, True); g, gl, _ = ev(b, p + il); d = p + il + gl
        yield eid, p, d, d + g; p = d + g
def seek_eintraege(b, el):   # [(SeekID, Position, Lage der SeekPosition-Daten)] aus dem SeekHead
    sh = next((x for x in el if x[0] == 0x114D9B74), None); aus = []
    for eid, _, q, qe in (ebml_kinder(b, sh[2], sh[3]) if sh else ()):
        if eid != 0x4DBB: continue
        f = {cid: (cd, ce) for cid, _, cd, ce in ebml_kinder(b, q, qe)}
        (pd, pe) = f[0x53AC]
        aus.append((ev(b, f[0x53AB][0], True)[0], int.from_bytes(b[pd:pe], 'big'), pd, pe))
    return aus
def seekhead_stimmt(b):   # jeder Eintrag zeigt auf ein Element mit genau dieser ID
    _, d, _, el = ebml_oben(b)
    return all(ev(b, d + pos, True)[0] == sid for sid, pos, *_ in seek_eintraege(b, el))
erster_cluster = lambda b: next(x[1] for x in ebml_oben(b)[3] if x[0] == 0x1F43B675)
MKV = {}
for name, args in [('MKV (ffmpeg)', ['-c:v', 'libx264', '-c:a', 'aac', '-f', 'matroska']),
                   ('WebM (ffmpeg)', ['-c:v', 'libvpx', '-c:a', 'libopus', '-f', 'webm']),
                   ('WebM live (offene Länge)', ['-c:v', 'libvpx', '-c:a', 'libopus', '-f', 'webm', '-live', '1'])]:
    pfad = os.path.join(tmp, f'm-{len(MKV)}.mkv')   # in eine Datei: in eine Pipe ließe ffmpeg die Längen offen
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=d=2:s=160x120', '-f', 'lavfi', '-i', 'sine=d=2',
                    *args, '-shortest', pfad], check=True)
    MKV[name] = open(pfad, 'rb').read()
# MKV mit Tags hinter den Clustern: Tags vorn zu Void, hinten angehängt, Segmentgröße und SeekHead (samt CRC) angepasst
def tags_nach_hinten(b):
    b = bytearray(b); s, d, sg, el = ebml_oben(bytes(b)); t = next(x for x in el if x[0] == 0x1254C367); tags = bytes(b[t[1]:t[3]])
    n = t[3] - t[1]; b[t[1]:t[3]] = bytes([0xEC]) + bytes([0x01]) + (n - 9).to_bytes(7, 'big') + bytes(n - 9)
    neu = len(b) - d; b += tags; sl = ev(bytes(b), s, True)[1]; b[s + sl + 1:s + sl + 8] = (sg + len(tags)).to_bytes(7, 'big')
    for sid, _, pd, pe in seek_eintraege(bytes(b), el):
        if sid == 0x1254C367: b[pd:pe] = neu.to_bytes(pe - pd, 'big')
    sh = next(x for x in el if x[0] == 0x114D9B74)
    if b[sh[2]] == 0xBF:   # CRC-32 des SeekHead neu
        b[sh[2] + 2:sh[2] + 6] = zlib.crc32(bytes(b[sh[2] + 6:sh[3]])).to_bytes(4, 'little')
    return bytes(b)
MKV['MKV, Tags hinter den Clustern'] = tags_nach_hinten(MKV['MKV (ffmpeg)'])
# wie eine Aufnahme aus Firefox: leerer SeekHead, offene Segmentlänge, Info, Tracks, dann nur Cluster (keine Tags, keine Cues)
def wie_firefox(b):
    s, _, _, el = ebml_oben(b)
    vorn = b''.join(b[e[1]:e[3]] for e in el if e[0] in (0x1549A966, 0x1654AE6B))
    cl = b''.join(b[e[1]:e[3]] for e in el if e[0] == 0x1F43B675)
    return b[:s] + bytes.fromhex('18538067 01ffffffffffffff 114d9b74 0100000000000000') + vorn + cl
MKV['WebM wie Firefox (leerer SeekHead, offene Länge)'] = wie_firefox(MKV['WebM (ffmpeg)'])

# Fremde Stellen: Angaben, die gängige Werkzeuge anderswo ablegen (ffmpeg, exiftool, LibreOffice), sollen gelesen werden
def testbild(pfad): subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=64x48', '-frames:v', '1', pfad], check=True)
def mit_exif(quelle, ziel, *befehl):   # Kopie mit exiftool-Änderung, als Bytes
    shutil.copy(quelle, ziel); subprocess.run(['exiftool', '-q', '-overwrite_original', *befehl, ziel], check=True, capture_output=True); return open(ziel, 'rb').read()
def fremd(name, quelle, endung, befehl):
    ein = os.path.join(tmp, 'fq.' + endung); aus = os.path.join(tmp, 'fz-' + str(len(FREMD)) + '.' + endung); open(ein, 'wb').write(quelle)
    if befehl[0] == 'exiftool':
        shutil.copy(ein, aus); subprocess.run([*befehl, '-q', '-overwrite_original', aus], check=True, capture_output=True)
    else: subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', ein, '-c', 'copy', *befehl, aus], check=True, capture_output=True)
    FREMD[name] = open(aus, 'rb').read()
FREMD = {}
TEXT = 'Machart: ' + LINK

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
        pg_pdf = b.new_page(); pg_pdf.set_content('<p>Hallo Machart</p>'); CHROME = pg_pdf.pdf(); pg_pdf.close()
        ok('dokument.js ist nicht von Anfang an geladen', pg.evaluate('() => !window.MACHART_DOK'))
        pg.evaluate('() => MACHART_BILD.dokument()')
        ok('dokument.js lädt bei Bedarf, ohne Fehler unter der CSP', pg.evaluate('() => !!window.MACHART_DOK') and not errs, errs)

        def schreiben(daten):
            r = pg.evaluate("""async ([b64, link]) => { const roh = Uint8Array.from(atob(b64), z => z.charCodeAt(0));
                try { const {blob, art} = await MACHART_DOK.schreiben(new Blob([roh]), link); const u = new Uint8Array(await blob.arrayBuffer());
                      let t = ''; for (const z of u) t += String.fromCharCode(z); return {art, typ: blob.type, b64: btoa(t)}; }
                catch (e) { return {fehler: e.art || String(e)}; } }""", [base64.b64encode(daten).decode(), LINK])
            if 'b64' in r: r['daten'] = base64.b64decode(r.pop('b64'))
            return r
        def abgelehnt(name, daten, art): r = schreiben(daten); ok(f'{name}: abgelehnt ({art})', r.get('fehler') == art, r)
        def lesen(daten):
            return pg.evaluate("""async b64 => { const roh = Uint8Array.from(atob(b64), z => z.charCodeAt(0));
                try { return await MACHART_DOK.lesen(new Blob([roh])); } catch (e) { return 'Fehler: ' + e.message; } }""",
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

        for name, daten in MP3.items():
            res.append(f'MP3 {name}')
            ok('vorher keine Angabe', lesen(daten) is None)
            r = schreiben(daten)
            if 'fehler' in r: ok('geschrieben', False, r['fehler']); continue
            ok('Art mp3, Typ audio/mpeg', (r['art'], r['typ']) == ('mp3', 'audio/mpeg'), (r['art'], r['typ']))
            pfad = os.path.join(tmp, 'neu.mp3'); open(pfad, 'wb').write(r['daten'])
            ok('Tondaten Byte für Byte gleich', r['daten'][id3_ende(r['daten']):] == daten[id3_ende(daten):])
            t = ffprobe_tags(pfad)
            ok('ffprobe liest Machart', t.get('Machart') == LINK, t)
            if name != 'ohne Tag': ok('Titel bleibt', t.get('title') == 'Titel', t)
            if 'Cover' in name:
                bilder = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=codec_name', '-of', 'csv=p=0', pfad], capture_output=True, text=True).stdout.split()
                ok('Cover bleibt', bilder == ['png'], bilder)
            ex = subprocess.run(['exiftool', '-s', '-s', '-s', '-Machart', pfad], capture_output=True, text=True).stdout.strip()
            ok('exiftool liest Machart', ex == LINK, ex)
            dek = subprocess.run(['ffmpeg', '-v', 'error', '-i', pfad, '-f', 'null', '-'], capture_output=True, text=True)
            ok('ffmpeg dekodiert ohne Fehler', dek.returncode == 0 and not dek.stderr.strip(), dek.stderr[:200])
            ok('lesen() findet den Link', lesen(r['daten']) == LINK, lesen(r['daten']))
            zwei = schreiben(r['daten'])['daten']
            ok('zweimal geschrieben: Machart genau einmal, Tag nicht größer', zwei[:id3_ende(zwei)].count(b'Machart') == 1 and id3_ende(zwei) == id3_ende(r['daten']), zwei[:id3_ende(zwei)].count(b'Machart'))
        res.append('MP3 ablehnen')
        abgelehnt('ID3v2.2', b'ID3\x02\x00\x00\x00\x00\x00\x00' + MP3['ohne Tag'], 'format')
        unsync = bytearray(MP3['v2.4']); unsync[5] |= 0x80
        abgelehnt('ID3 mit Unsynchronisation', bytes(unsync), 'format')
        abgelehnt('ID3-Tag vor FLAC statt MP3', MP3['v2.4'][:id3_ende(MP3['v2.4'])] + b'fLaC' + bytes(100), 'format')
        abgelehnt('ID3-Tag länger als die Datei', MP3['v2.4'][:20], 'format')
        t3 = MP3['v2.3 mit Cover']; e3 = id3_ende(t3)
        frames3 = t3[10:e3].rstrip(b'\0')
        abgelehnt('hinter der Auffüllung kein Null-Byte', t3[:10] + frames3 + b'\0\0\x07' + bytes(e3 - 10 - len(frames3) - 3) + t3[e3:], 'format')
        res.append('MP3 Sonderfälle')
        itunes = bytearray(t3); itunes[3] = 4   # v2.4 mit einfachen Frame-Größen wie iTunes
        r = schreiben(bytes(itunes)); neu = r.get('daten', b'')
        ok('v2.4 mit einfachen Frame-Größen (iTunes): alle Frames bleiben unverändert, Angabe dazu', 'daten' in r and frames3 in neu[:id3_ende(neu)]
           and lesen(neu) == LINK, r.get('fehler'))
        def txxx_be(beschr, wert):   # TXXX in UTF-16 mit Big-Endian-BOM
            inh = b'\x01' + b'\xfe\xff' + beschr.encode('utf-16-be') + b'\0\0' + b'\xfe\xff' + wert.encode('utf-16-be')
            return b'TXXX' + len(inh).to_bytes(4, 'big') + b'\0\0' + inh
        f = txxx_be('Machart', 'https://machar.at/zeige.html#v1-a0000-d0-m1'); n = len(f)
        alt = b'ID3\x03\0\0' + bytes([n >> 21 & 127, n >> 14 & 127, n >> 7 & 127, n & 127]) + f + MP3['ohne Tag']
        ok('vorhandenes Machart-Feld in UTF-16 BE wird gelesen', lesen(alt) == 'https://machar.at/zeige.html#v1-a0000-d0-m1', lesen(alt))
        neu = schreiben(alt)['daten']
        ok('… und ersetzt: nur noch die neue Angabe', lesen(neu) == LINK and neu[:id3_ende(neu)].count(b'Machart') == 1, lesen(neu))

        for name, daten in [(n, d) for n, d in PDF.items() if n != 'verschlüsselt'] + [('Chromium', CHROME)]:
            res.append(f'PDF {name}')
            ok('vorher keine Angabe', lesen(daten) is None)
            r = schreiben(daten)
            if 'fehler' in r: ok('geschrieben', False, r['fehler']); continue
            ok('Art pdf, Typ application/pdf', (r['art'], r['typ']) == ('pdf', 'application/pdf'), (r['art'], r['typ']))
            ok('Original Byte für Byte vorn, nur angehängt', r['daten'][:len(daten)] == daten and len(r['daten']) - len(daten) < 4000, len(r['daten']) - len(daten))
            pfad = os.path.join(tmp, 'neu.pdf'); open(pfad, 'wb').write(r['daten'])
            alt = os.path.join(tmp, 'alt.pdf'); open(alt, 'wb').write(daten)
            vorher, nachher = pdf_pruefen(alt), pdf_pruefen(pfad)
            ok('pdfinfo: /Machart im Info-Wörterbuch', f'Machart:         {LINK}' in nachher['info'], nachher['info'])
            ok('übrige Info-Einträge bleiben', all(z in nachher['info'] for z in vorher['info'].splitlines() if z.split(':')[0] in ('Creator', 'Producer', 'CreationDate', 'Pages', 'PDF version')))
            ok('XMP: machart:code und machart:link', f'<machart:code>{CODE}</machart:code>' in nachher['meta'] and f'<machart:link>{LINK}</machart:link>' in nachher['meta'], nachher['meta'][-400:])
            if 'PDF/A' in name:
                ok('PDF/A-Kennung im XMP bleibt', '<pdfaid:part>2</pdfaid:part>' in nachher['meta'])
                ok('PDF/A: Erweiterungsschema beschreibt machart (code, link)', 'https://machar.at/ns/v1#</pdfaSchema:namespaceURI>' in nachher['meta']
                   and '<pdfaProperty:name>code</pdfaProperty:name>' in nachher['meta'] and '<pdfaProperty:name>link</pdfaProperty:name>' in nachher['meta'], nachher['meta'][-1500:])
            ok('Text bleibt (pdftotext)', 'Hallo Machart' in nachher['text'])
            ok('exiftool liest Machart', nachher['exif'] == LINK, nachher['exif'])
            ok('keine Fehlermeldungen (pdfinfo, pdftotext, Ghostscript)', not nachher['fehler'], nachher['fehler'][:300])
            ok('lesen() findet den Link', lesen(r['daten']) == LINK, lesen(r['daten']))
            zwei = schreiben(r['daten']).get('daten', b'')
            open(pfad, 'wb').write(zwei); n2 = pdf_pruefen(pfad)
            ok('zweimal geschrieben: Info und XMP je einmal Machart, ohne Fehler', n2['info'].count('Machart:') == 1 and n2['meta'].count('<machart:code>') == 1
               and n2['meta'].count('https://machar.at/ns/v1#</pdfaSchema:namespaceURI>') <= 1
               and not n2['fehler'] and lesen(zwei) == LINK and zwei[:len(r['daten'])] == r['daten'], (n2['info'].count('Machart:'), n2['meta'].count('<machart:code>'), n2['fehler'][:200]))
        res.append('PDF groß und ungewöhnlich (Lesefenster wachsen, Ende gesucht)')
        faelle = [('Querverweis-Tabelle über 64 KB (5000 Objekte)', pdf_bauen(extra=5000)),
                  ('Info-Wörterbuch über 64 KB', pdf_bauen(info=b'<< /Producer (' + b'x' * 200000 + b') >>')),
                  ('3 KB Auffüllung hinter %%EOF', pdf_bauen(nachspann=b' ' * 3000))]
        x = zlib.compress(xmp_alt('Alt'))
        faelle.append(('/Filter nicht als letzter Schlüssel', pdf_bauen(meta=b'<</Filter/FlateDecode/Length %d/Type/Metadata/Subtype/XML>>\nstream\n' % len(x) + x + b'\nendstream')))
        # „stream\r“ endet genau am Rand des ersten Lesefensters (64 KB ab Objektanfang), danach \n
        kopf = b'6 0 obj\n<< /Type /Metadata /Subtype /XML /Filter /FlateDecode /Length %d /Pad (' % len(x)
        rest = b') >>\nstream\r'
        pad = 65536 - len(kopf) - len(rest)
        faelle.append(('stream\\r genau am Fensterrand, dann \\n', pdf_bauen(meta=(kopf + b'x' * pad + rest)[len(b'6 0 obj\n'):] + b'\n' + x + b'\nendstream')))
        for name, daten in faelle:
            r = schreiben(daten); pfad = os.path.join(tmp, 'sonder.pdf'); open(pfad, 'wb').write(r.get('daten', b'')); n6 = pdf_pruefen(pfad)
            alt_titel = 'Alt' in n6['meta'] if b'/Metadata' in daten else True
            ok(name + ': geschrieben, gelesen, fremde Leser ohne Fehler', 'daten' in r and lesen(r['daten']) == LINK and LINK in n6['info']
               and not n6['fehler'] and alt_titel and r['daten'][:len(daten)] == daten, (r.get('fehler'), n6['fehler'][:200], alt_titel))
        res.append('PDF ablehnen')
        abgelehnt('verschlüsselt', PDF['verschlüsselt'], 'verschluesselt')
        lo = PDF['LibreOffice']
        abgelehnt('signiert (/ByteRange)', lo.replace(b'/Producer', b'/ByteRange [0 0 0 0] /Producer', 1), 'signiert')
        abgelehnt('ohne startxref', lo.replace(b'startxref', b'startxrex'), 'format')
        sx = lo.rindex(b'startxref'); kaputt = lo[:sx] + b'startxref\n12\n%%EOF\n'
        abgelehnt('Querverweis zeigt daneben', kaputt, 'format')
        assert b'/CreationDate(' in lo   # sonst prüften die beiden Fälle unten nichts
        abgelehnt('Zeichenkette ohne Ende im Info-Wörterbuch (keine Endlosschleife)', lo.replace(b'/CreationDate(', b'/CreationDate((', 1), 'format')
        loa = PDF['LibreOffice PDF/A (mit XMP)']; mi = loa.index(b'/Type/Metadata') if b'/Type/Metadata' in loa else loa.index(b'/Metadata')
        st = loa.index(b'stream', mi)
        abgelehnt('Metadaten-Objekt ohne lesbaren Strom: nicht still ersetzen', loa[:st] + b'strea_' + loa[st + 6:], 'xmpDatei')
        res.append('PDF Sonderfälle')
        cd = re.search(rb'/CreationDate\([^)]*\)', lo).group(0)   # gleich lang ersetzen: die Versätze im Querverweis bleiben richtig
        alt_m = lo.replace(cd, b'/Machart (alt(x)y)'.ljust(len(cd)), 1)
        r = schreiben(alt_m); pfad = os.path.join(tmp, 'altm.pdf'); open(pfad, 'wb').write(r.get('daten', b'')); n3 = pdf_pruefen(pfad)
        idm = re.search(rb'/ID\s*\[\s*(<[0-9A-Fa-f]+>)', lo); hexid = idm.group(1)
        lit = b'(' + b'Mach]art(1)'.ljust(len(hexid) - 2, b'x') + b')'   # gleich lang, mit ] und Klammern darin
        r = schreiben(lo.replace(hexid, lit)); neu = r.get('daten', b''); pfad = os.path.join(tmp, 'litid.pdf'); open(pfad, 'wb').write(neu); n4 = pdf_pruefen(pfad)
        ok('/ID als Zeichenkette mit ] darin wird Byte für Byte übernommen', neu.rfind(lit) > len(lo) and not n4['fehler'] and LINK in n4['info'], (r.get('fehler'), n4['fehler'][:200]))
        chrome_klein = re.sub(rb'/Size \d+', lambda m: b'/Size 1'.ljust(len(m.group(0))), CHROME)
        r = schreiben(chrome_klein); pfad = os.path.join(tmp, 'klein.pdf'); open(pfad, 'wb').write(r.get('daten', b'')); n5 = pdf_pruefen(pfad)
        ok('/Size zu klein: neue Objekte überschreiben keine vorhandenen', not n5['fehler'] and 'Hallo Machart' in n5['text'] and LINK in n5['info'], (r.get('fehler'), n5['fehler'][:200]))
        ok('verschlüsseltes PDF lesen: keine Angabe, kein Fehler', lesen(PDF['verschlüsselt']) is None, lesen(PDF['verschlüsselt']))
        ok('alte /Machart mit Klammern darin wird ganz ersetzt', f'Machart:         {LINK}' in n3['info'] and 'y)' not in n3['info'] and not n3['fehler'], (r.get('fehler'), n3['info'], n3['fehler'][:200]))

        for name, (endung, daten) in MP4.items():
            res.append(name)
            ok('vorher keine Angabe', lesen(daten) is None)
            r = schreiben(daten)
            if 'fehler' in r: ok('geschrieben', False, r['fehler']); continue
            ok(f'Art {endung}', r['art'] == endung, r['art'])
            pfad = os.path.join(tmp, 'neu.' + endung); open(pfad, 'wb').write(r['daten'])
            j, fehl = mp4_pruefen(pfad)
            ok('exiftool liest machart:code und machart:link', j.get('Code') == CODE and j.get('Link') == LINK, {k: v for k, v in j.items() if k in ('Code', 'Link', 'Title')})
            if 'exiftool' in name: ok('vorhandenes XMP bleibt (dc:title)', j.get('Title') == 'Alt', j.get('Title'))
            elif 'zerstückelt' in name:   # mfra bleibt letzter Block, mfro in den letzten Bytes (Sprungindex für Player)
                ok('mfra bleibt am Ende (mfro in den letzten 12 Byte), XMP davor', r['daten'][-12:-8] == b'mfro' and daten[-12:-8] == b'mfro'
                   and r['daten'].index(b'<machart:code>') < len(r['daten']) - 12, r['daten'][-12:-8])
            else: ok('nur angehängt: Original Byte für Byte vorn', r['daten'][:len(daten)] == daten)
            ok('ffmpeg dekodiert ohne Fehler', not fehl, fehl[:200])
            ok('lesen() findet den Link', lesen(r['daten']) == LINK, lesen(r['daten']))
            # Link und Code widersprechen sich: der Code gilt (llms.txt)
            anders = r['daten'].replace(LINK.encode() + b'</machart:link>', LINK.replace('a0333', 'a3000').encode() + b'</machart:link>')
            ok('Link und Code verschieden: der Code gilt', anders != r['daten'] and lesen(anders) == CODE, lesen(anders))
            zwei = schreiben(r['daten']).get('daten', b'')
            ok('zweimal geschrieben: ein XMP-Block, Datei nicht größer', zwei.count(b'<machart:code>') == 1 and len(zwei) == len(r['daten']) and lesen(zwei) == LINK, (zwei.count(b'<machart:code>'), len(zwei) - len(r['daten'])))
        res.append('MP4 mit KI-Kennzeichnung (IPTC)')
        r = pg.evaluate("""async ([b64, link]) => { const roh = Uint8Array.from(atob(b64), z => z.charCodeAt(0));
            const {blob, iptc} = await MACHART_DOK.schreiben(new Blob([roh]), link, KIH.clean({c: [0, 3, 3, 3], k: 0, p: 0}));
            const u = new Uint8Array(await blob.arrayBuffer()); let t = ''; for (const z of u) t += String.fromCharCode(z); return {iptc, b64: btoa(t)}; }""",
            [base64.b64encode(MP4['MP4 (moov hinten)'][1]).decode(), LINK])
        pfad = os.path.join(tmp, 'iptc.mp4'); open(pfad, 'wb').write(base64.b64decode(r['b64']))
        j, _ = mp4_pruefen(pfad)
        ok('IPTC-Quelltyp trainedAlgorithmicMedia, iptc gemeldet', r['iptc'] and str(j.get('DigitalSourceType', '')).endswith('trainedAlgorithmicMedia'), (r['iptc'], j.get('DigitalSourceType')))
        # M4A: nur Ton zählt (Unterpunkt 8); „nur Bilder von KI“ bekommt keinen KI-Quelltyp, „Ton von KI“ schon
        def m4a_typ(k):
            return pg.evaluate("""async ([b64, link, k]) => { const roh = Uint8Array.from(atob(b64), z => z.charCodeAt(0));
                return (await MACHART_DOK.schreiben(new Blob([roh]), link, KIH.clean({c: [0, 0, 3, 0], k, p: 0}))).iptc; }""",
                [base64.b64encode(MP4['M4A'][1]).decode(), LINK, k])
        ok('M4A: Ton von KI → IPTC, nur Bilder von KI → kein IPTC', m4a_typ(8) is True and m4a_typ(2) is False, (m4a_typ(8), m4a_typ(2)))
        res.append('MP4 ablehnen')
        m = MP4['MP4 (moov hinten)'][1]
        abgelehnt('Block länger als die Datei', m[:-100], 'format')
        abgelehnt('Rest hinter dem letzten Block', m + b'xyz', 'format')
        abgelehnt('HEIC (ftyp heic) ist kein MP4', b'\0\0\0\x18ftypheic\0\0\0\0mif1heic' + bytes(100), 'format')

        rec = base64.b64decode(pg.evaluate("""async () => { const c = document.createElement('canvas'); c.width = 160; c.height = 120; const x = c.getContext('2d');
            const s = c.captureStream(25), rec = new MediaRecorder(s, {mimeType: 'video/webm'}), teile = []; rec.ondataavailable = e => teile.push(e.data);
            let i = 0; const t = setInterval(() => { x.fillStyle = 'hsl(' + (i++ * 10) + ',80%,50%)'; x.fillRect(0, 0, 160, 120); }, 40);
            rec.start(500); await new Promise(r => setTimeout(r, 1500)); rec.stop(); await new Promise(r => rec.onstop = r); clearInterval(t);
            const u = new Uint8Array(await new Blob(teile).arrayBuffer()); let z = ''; for (const b of u) z += String.fromCharCode(b); return btoa(z); }"""))
        MKV['WebM aus MediaRecorder (ohne SeekHead)'] = rec
        for name, daten in MKV.items():
            res.append(name)
            ok('vorher keine Angabe', lesen(daten) is None)
            r = schreiben(daten)
            if 'fehler' in r: ok('geschrieben', False, r['fehler']); continue
            endung = 'mkv' if 'MKV' in name else 'webm'
            ok(f'Art {endung}', r['art'] == endung, r['art'])
            pfad = os.path.join(tmp, 'neu.' + endung); open(pfad, 'wb').write(r['daten'])
            tags = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format_tags', '-of', 'json', pfad], capture_output=True, text=True).stdout or '{}').get('format', {}).get('tags', {})
            hatte = b'\x12\x54\xc3\x67' in daten   # Tags-ID: hatte die Datei schon Tags?
            ok('ffprobe liest MACHART' + (', vorhandene Tags bleiben' if hatte else ''), tags.get('MACHART') == LINK and (not hatte or any(k.lower() == 'encoder' for k in tags)), tags)
            ok('exiftool liest Machart', subprocess.run(['exiftool', '-s3', '-Machart', pfad], capture_output=True, text=True).stdout.strip() == LINK)
            dek = subprocess.run(['ffmpeg', '-v', 'error', '-i', pfad, '-f', 'null', '-'], capture_output=True, text=True)
            ok('ffmpeg dekodiert ohne Fehler', dek.returncode == 0 and not dek.stderr.strip(), dek.stderr[:200])
            ok('SeekHead: jeder Eintrag zeigt auf das richtige Element', seekhead_stimmt(r['daten']))
            cl_alt, cl_neu = erster_cluster(daten), erster_cluster(r['daten'])
            if 'MediaRecorder' in name or 'Firefox' in name: ok('Aufnahme: Bereich vor dem ersten Cluster wächst, Rest Byte für Byte', r['daten'][cl_neu:] == daten[cl_alt:])
            elif 'hinter' in name: ok('alte Tags hinten sind Void, Cluster bleiben an ihrer Stelle', cl_neu == cl_alt and len(r['daten']) == len(daten)
                                     and r['daten'][cl_alt:].count(b'\x12\x54\xc3\x67') == 0)
            else: ok('gleiche Länge, Cluster an derselben Stelle, ab dort Byte für Byte', len(r['daten']) == len(daten) and cl_neu == cl_alt and r['daten'][cl_alt:] == daten[cl_alt:])
            ok('lesen() findet den Link', lesen(r['daten']) == LINK, lesen(r['daten']))
            zwei = schreiben(r['daten']).get('daten', b'')
            ok('zweimal geschrieben: MACHART genau einmal, Länge gleich', zwei.count(b'MACHART') == 1 and len(zwei) == len(r['daten']) and lesen(zwei) == LINK, zwei.count(b'MACHART'))
        res.append('WebM/MKV ablehnen')
        s_, d_, _, _ = ebml_oben(rec); fest = bytearray(rec); sl_ = ev(rec, s_, True)[1]
        fest[s_ + sl_:s_ + sl_ + 8] = bytes([0x01]) + (len(rec) - d_).to_bytes(7, 'big')
        abgelehnt('ohne SeekHead, aber feste Länge (Versätze ungewiss)', bytes(fest), 'platz')
        abgelehnt('EBML, aber kein Matroska', bytes([0x1a, 0x45, 0xdf, 0xa3, 0x84, 0x42, 0x82, 0x81, 0x78]) + bytes(20), 'format')

        res.append('Fremde Stellen (Werkzeuge ohne eigenes Feld)')
        mp4q, mp3q, mkvq, webmq = MP4['MP4 (moov hinten)'][1], MP3['v2.4'], MKV['MKV (ffmpeg)'], MKV['WebM (ffmpeg)']
        fremd('MP4: ffmpeg -metadata MACHART (use_metadata_tags)', mp4q, 'mp4', ['-metadata', 'MACHART=' + LINK, '-movflags', 'use_metadata_tags'])
        fremd('MP4: Kommentar (ffmpeg comment)', mp4q, 'mp4', ['-metadata', 'comment=' + TEXT])
        fremd('MOV: XMP dc:description (exiftool, udta/XMP_)', MP4['MOV'][1], 'mov', ['exiftool', '-XMP-dc:Description=' + TEXT])
        fremd('MP3: Kommentar (ffmpeg comment, COMM)', mp3q, 'mp3', ['-metadata', 'comment=' + TEXT])
        fremd('MKV: Kommentar (ffmpeg comment)', mkvq, 'mkv', ['-metadata', 'comment=' + TEXT])
        fremd('WebM: Titel (ffmpeg title)', webmq, 'webm', ['-metadata', 'title=Film ' + TEXT])
        fremd('PDF: Stichwörter (exiftool Keywords)', PDF['LibreOffice'], 'pdf', ['exiftool', '-PDF:Keywords=' + TEXT])
        fremd('PDF: XMP dc:description (exiftool)', PDF['LibreOffice'], 'pdf', ['exiftool', '-XMP-dc:Description=' + TEXT])
        for name, daten in FREMD.items():
            w = lesen(daten)
            ok(name, w is not None and CODE in w, w)
        # Word und ODT mit Beschreibung aus LibreOffice (Datei › Eigenschaften › Beschreibung)
        beschr = flach('text', False).replace('<office:body>', f'<office:meta><dc:description xmlns:dc="http://purl.org/dc/elements/1.1/">Gemacht mit KI. {TEXT}</dc:description></office:meta><office:body>')
        q = os.path.join(tmp, 'beschr.fodt'); open(q, 'w').write(beschr)
        for z in ('docx', 'odt'):
            subprocess.run(['soffice', '--headless', '--convert-to', z, '--outdir', tmp, q], check=True, capture_output=True)
            w = lesen(open(os.path.join(tmp, 'beschr.' + z), 'rb').read())
            ok(f'{z.upper()}: Beschreibung (LibreOffice)', w is not None and CODE in w, w)
        # Fotos: Beschreibung, Windows-Kommentar (UTF-16), IPTC-Bildunterschrift, JPEG-Kommentar; PNG tEXt und gepackt (zTXt)
        foto, png = os.path.join(tmp, 'foto.jpg'), os.path.join(tmp, 'foto.png'); testbild(foto); testbild(png)
        def bild_text(daten):
            return pg.evaluate("""async b64 => { const roh = Uint8Array.from(atob(b64), z => z.charCodeAt(0)); return MACHART_DOK.bildText(new Blob([roh])); }""", base64.b64encode(daten).decode())
        for name, q, befehl in [('JPEG: EXIF-Beschreibung', foto, ['-EXIF:ImageDescription=' + TEXT]), ('JPEG: Windows-Kommentar (XPComment, UTF-16)', foto, ['-XPComment=' + TEXT]),
                                ('JPEG: IPTC-Bildunterschrift', foto, ['-IPTC:Caption-Abstract=' + TEXT]), ('JPEG: Kommentar (COM)', foto, ['-Comment=' + TEXT]),
                                ('PNG: Kommentar (tEXt)', png, ['-PNG:Comment=' + TEXT]), ('PNG: Beschreibung gepackt (zTXt)', png, ['-z', '-PNG:Description=' + TEXT])]:
            w = bild_text(mit_exif(q, os.path.join(tmp, 'fb' + os.path.splitext(q)[1]), *befehl))
            ok(name, w is not None and CODE in w, w)
        ok('Gegenprobe: Beschreibung ohne Link oder Code → keine Angabe', bild_text(mit_exif(foto, os.path.join(tmp, 'ohne.jpg'), '-EXIF:ImageDescription=Urlaub am Meer, machar.at ist toll')) is None)
        # MP4/M4A mit Titelbild, das selbst eine Angabe trägt (eigenes Foto mit dem Generator gekennzeichnet): gilt nicht für den Ton
        mitbild = os.path.join(tmp, 'mitbild.m4a'); cov = os.path.join(tmp, 'cov.jpg')
        testbild(cov)
        subprocess.run(['exiftool', '-q', '-overwrite_original', '-Comment=' + TEXT, cov], check=True)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(tmp, 'v-4.m4a'), '-i', cov, '-map', '0', '-map', '1', '-c', 'copy', '-disposition:v', 'attached_pic', mitbild], check=True)
        ok('M4A: Angabe im Titelbild gilt nicht für den Ton', CODE.encode() in open(mitbild, 'rb').read() and lesen(open(mitbild, 'rb').read()) is None, lesen(open(mitbild, 'rb').read()))
        # MP3: WXXX mit UTF-16-Beschreibung (Adresse bleibt ISO-8859-1)
        inh = b'\x01' + b'\xff\xfeQ\x00u\x00\x00\x00' + LINK.encode()
        f = b'WXXX' + len(inh).to_bytes(4, 'big') + b'\0\0' + inh; n = len(f)
        ok('MP3: Adresse in WXXX mit UTF-16-Beschreibung', lesen(b'ID3\x03\0\0' + bytes([n >> 21 & 127, n >> 14 & 127, n >> 7 & 127, n & 127]) + f + MP3['ohne Tag']) == LINK)
        # PDF: Stichwörter als UTF-16 in Klammern (Acrobat, Word, hyperref)
        u = '\\376\\377' + ''.join('\\000' + c for c in TEXT)
        kw = pdf_bauen(info=f'<< /Producer (Test) /Keywords ({u}) >>'.encode())
        w = lesen(kw); ok('PDF: Stichwörter UTF-16 in Klammern', w is not None and CODE in w, w)
        # IPTC-Bildunterschrift, die mit dem Code beginnt und deren Längenbyte ein Buchstabe ist (65 Byte = „A“)
        bu = (CODE + ' Text mit KI überarbeitet, Bild selbst fotografiert').encode('latin1').ljust(65, b'.').decode('latin1')
        w = bild_text(mit_exif(foto, os.path.join(tmp, 'iptc.jpg'), '-IPTC:Caption-Abstract=' + bu))
        ok('JPEG: IPTC-Bildunterschrift beginnt mit dem Code', w is not None and CODE in w, w)
        ok('Code mitten in einem Wort zählt nicht', lesen(pdf_bauen(info=b'<< /Keywords (xv1-a0333-d1-m0 v1-a0333-d1-m01) >>')) is None)
        ok('eigenes Feld hat Vorrang vor dem Kommentar', lesen(schreiben(FREMD['MP3: Kommentar (ffmpeg comment, COMM)'].replace(CODE.encode(), b'v1-a0000-d0-m1'))['daten']) == LINK)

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
        pg2.wait_for_function("() => document.getElementById('toast').textContent.includes('Angabe eingetragen')", timeout=3000)   # Hinweis kommt im nächsten Frame
        ok('Hinweis: Datei gespeichert', 'Angabe eingetragen' in pg2.inner_text('#toast'), pg2.inner_text('#toast'))
        pg4 = ctx.new_page(); pg4.route('**/dokument*.js', lambda r: r.abort()); pg4.goto(BASE + 'index.html'); pg4.wait_for_timeout(400)
        pg4.locator('label:has(#p0)').click()
        pg4.set_input_files('#dateiRein', files=[{'name': 'b.docx', 'mimeType': 'application/octet-stream', 'buffer': dateien[('docx', False)]}]); pg4.wait_for_timeout(800)
        pg4.wait_for_function("() => document.getElementById('toast').textContent.includes('nicht laden')", timeout=3000)
        ok('dokument.js nicht ladbar: Hinweis zur Verbindung, nicht zum Format', 'nicht laden' in pg4.inner_text('#toast'), pg4.inner_text('#toast'))
        pg3 = ctx.new_page(); pg3.goto(BASE + 'zeige.html'); pg3.wait_for_timeout(400)
        ok('Erklärungsseite: dokument.js noch nicht geladen', pg3.evaluate('() => !window.MACHART_DOK'))
        pg3.set_input_files('#bild', files=[{'name': 'x.odt', 'mimeType': 'application/octet-stream', 'buffer': r['daten']}]); pg3.wait_for_timeout(900)
        ok('Erklärungsseite liest die Angabe aus dem ODT', pg3.evaluate('() => location.hash') == '#' + CODE, pg3.evaluate('() => location.hash'))
        pg3.goto(BASE + 'zeige.html'); pg3.wait_for_timeout(400)
        mp3 = schreiben(MP3['v2.3 mit Cover'])['daten']
        pg3.set_input_files('#bild', files=[{'name': 'folge.mp3', 'mimeType': 'audio/mpeg', 'buffer': mp3}]); pg3.wait_for_timeout(900)
        ok('Erklärungsseite liest die Angabe aus dem MP3', pg3.evaluate('() => location.hash') == '#' + CODE, pg3.evaluate('() => location.hash'))
        pg3.goto(BASE + 'zeige.html'); pg3.wait_for_timeout(400)
        pg3.set_input_files('#bild', files=[{'name': 'roh.mp3', 'mimeType': 'audio/mpeg', 'buffer': MP3['ohne Tag']}]); pg3.wait_for_timeout(600)
        ok('MP3 ohne Tag: „keine lesbare Angabe“, dokument.js nicht nötig', 'keine lesbare Machart-Angabe' in pg3.inner_text('#bildNein') and pg3.evaluate('() => !window.MACHART_DOK'), pg3.inner_text('#bildNein'))

        pg3.goto(BASE + 'zeige.html'); pg3.wait_for_timeout(400)
        pdf_neu = schreiben(PDF['pdflatex (Objektströme)'])['daten']
        pg3.set_input_files('#bild', files=[{'name': 'artikel.pdf', 'mimeType': 'application/pdf', 'buffer': pdf_neu}]); pg3.wait_for_timeout(900)
        ok('Erklärungsseite liest die Angabe aus dem PDF', pg3.evaluate('() => location.hash') == '#' + CODE, pg3.evaluate('() => location.hash'))

        pg3.goto(BASE + 'zeige.html'); pg3.wait_for_timeout(400)
        pg3.set_input_files('#bild', files=[{'name': 'film.mp4', 'mimeType': 'video/mp4', 'buffer': schreiben(MP4['MP4 faststart (moov vorn)'][1])['daten']}]); pg3.wait_for_timeout(900)
        ok('Erklärungsseite liest die Angabe aus dem MP4', pg3.evaluate('() => location.hash') == '#' + CODE, pg3.evaluate('() => location.hash'))

        pg3.goto(BASE + 'zeige.html'); pg3.wait_for_timeout(400)
        pg3.set_input_files('#bild', files=[{'name': 'film.webm', 'mimeType': 'video/webm', 'buffer': schreiben(MKV['WebM (ffmpeg)'])['daten']}]); pg3.wait_for_timeout(900)
        ok('Erklärungsseite liest die Angabe aus dem WebM', pg3.evaluate('() => location.hash') == '#' + CODE, pg3.evaluate('() => location.hash'))

        pg3.goto(BASE + 'zeige.html'); pg3.wait_for_timeout(400)
        pg3.set_input_files('#bild', files=[{'name': 'foto.jpg', 'mimeType': 'image/jpeg', 'buffer': mit_exif(os.path.join(tmp, 'foto.jpg'), os.path.join(tmp, 'zfoto.jpg'), '-EXIF:ImageDescription=' + TEXT)}]); pg3.wait_for_timeout(900)
        ok('Erklärungsseite liest den Link aus der Bildbeschreibung', pg3.evaluate('() => location.hash') == '#' + CODE, pg3.evaluate('() => location.hash'))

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
