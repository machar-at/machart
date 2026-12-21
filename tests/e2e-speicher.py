# Speicher und Zeit mit großen Dateien (Vikunja 1393): der Generator schreibt die Angabe in ein MP3 (300 MB), eine
# PowerPoint mit Video (200 MB), ein PDF (200 MB), ein MP4 und ein MKV (je 300 MB) und ein Foto; die Erklärungsseite liest sie wieder. Gemessen wird der
# Spitzen-Speicher aller Chromium-Prozesse (RSS) über dem Stand davor. Dokumente und MP3 dürfen nie ganz in den Speicher:
# Fehlschlag, wenn ein Schreiben oder Lesen mehr als GRENZE MB dazu braucht. Nicht gleichzeitig mit anderen
# Playwright-Läufen starten: deren Speicher zählte mit (nur falscher Alarm möglich, nie ein falsches OK).
# Geprüft wird, was ausgerollt wird (verkleinerte Skripte): erst python3 -I werkzeuge/ausgabe-bauen.py /tmp/machart-aus
# Aufruf: (cd /tmp/machart-aus && python3 -m http.server 8765 --bind 127.0.0.1) & python3 -I tests/e2e-speicher.py tests/e2e-speicher-ergebnis.txt
# Braucht python-playwright, /usr/bin/chromium, ffmpeg, soffice; baut ~700 MB Testdateien in einem Temp-Ordner.
import os, subprocess, sys, tempfile, time, threading, glob, zipfile, shutil
from playwright.sync_api import sync_playwright
BASE = 'http://127.0.0.1:8765/'; OUT = sys.argv[1]; GRENZE = 150
D = tempfile.mkdtemp()
def bauen():
    cover = os.path.join(D, 'cover.png'); klein = os.path.join(D, 'klein.mp3')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=300x300', '-frames:v', '1', cover], check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'sine=d=20', '-i', cover, '-map', '0', '-map', '1', '-c:v', 'copy',
                    '-id3v2_version', '3', '-metadata', 'title=Folge', '-c:a', 'libmp3lame', klein], check=True)
    b = open(klein, 'rb').read(); e = 10 + ((b[6] & 127) << 21 | (b[7] & 127) << 14 | (b[8] & 127) << 7 | (b[9] & 127))
    with open(os.path.join(D, 'gross.mp3'), 'wb') as f:
        f.write(b[:e]); n = 0
        while n < 300_000_000: f.write(b[e:]); n += len(b) - e
    fodp = os.path.join(D, 'p.fodp')
    open(fodp, 'w').write('<?xml version="1.0" encoding="UTF-8"?><office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.presentation"><office:body><office:presentation><draw:page draw:name="S1"><draw:frame svg:width="10cm" svg:height="2cm" svg:x="1cm" svg:y="1cm"><draw:text-box><text:p>Hallo</text:p></draw:text-box></draw:frame></draw:page></office:presentation></office:body></office:document>')
    subprocess.run(['soffice', '--headless', '--convert-to', 'pptx', '--outdir', D, fodp], check=True, capture_output=True)
    src = zipfile.ZipFile(os.path.join(D, 'p.pptx')); z = zipfile.ZipFile(os.path.join(D, 'gross.pptx'), 'w')
    for i in src.infolist(): z.writestr(i, src.read(i.filename))
    z.writestr(zipfile.ZipInfo('ppt/media/video1.mp4'), os.urandom(200_000_000), compress_type=zipfile.ZIP_STORED); z.close()
    teile = [b'%PDF-1.7\n%\xe2\xe3\xcf\xd3\n']; off = {}
    def obj(n, body): off[n] = sum(len(t) for t in teile); teile.append(f'{n} 0 obj\n'.encode() + body + b'\nendobj\n')
    obj(1, b'<< /Type /Catalog /Pages 2 0 R >>'); obj(2, b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>')
    obj(3, b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R >>')
    inh = b'BT ET'; obj(4, b'<< /Length %d >>\nstream\n' % len(inh) + inh + b'\nendstream')
    gross = os.urandom(200_000_000); obj(5, b'<< /Length %d >>\nstream\n' % len(gross) + gross + b'\nendstream')
    obj(6, b'<< /Producer (Test) >>'); x = sum(len(t) for t in teile)
    teile.append(b'xref\n0 7\n0000000000 65535 f\r\n' + b''.join(b'%010d 00000 n\r\n' % off[i] for i in range(1, 7))
                 + b'trailer\n<< /Size 7 /Root 1 0 R /Info 6 0 R >>\nstartxref\n%d\n%%%%EOF\n' % x)
    open(os.path.join(D, 'gross.pdf'), 'wb').write(b''.join(teile))
    # MP4, zerstückelt wie eine Bildschirmaufnahme: ~6000 oberste Blöcke (je moof und mdat mit 100 KB), 300 MB
    klein4 = os.path.join(D, 'klein.mp4')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=d=2:s=160x120', '-c:v', 'libx264',
                    '-movflags', 'frag_keyframe+empty_moov', klein4], check=True)
    b = open(klein4, 'rb').read(); p, bloecke = 0, []
    while p < len(b): n = int.from_bytes(b[p:p + 4], 'big'); bloecke.append(b[p:p + n]); p += n
    kopf = b''.join(x for x in bloecke if x[4:8] in (b'ftyp', b'moov')); moof = next(x for x in bloecke if x[4:8] == b'moof')
    mdat = (100_008).to_bytes(4, 'big') + b'mdat' + os.urandom(100_000)
    with open(os.path.join(D, 'gross.mp4'), 'wb') as f:
        f.write(kopf)
        for _ in range(3000): f.write(moof); f.write(mdat)
    # MKV 300 MB: kleines MKV aus ffmpeg, dahinter 300 MB Füllung (Void) im Segment; Segmentgröße (8 Byte) angepasst
    klein_mkv = os.path.join(D, 'klein.mkv')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=d=2:s=160x120', '-c:v', 'libx264', klein_mkv], check=True)
    b = bytearray(open(klein_mkv, 'rb').read()); kopf = 5 + (b[4] & 0x7f)   # EBML-Kopf: 4 Byte ID, 1 Byte Größe
    assert b[kopf:kopf + 4] == bytes.fromhex('18538067') and b[kopf + 4] == 0x01
    alt = int.from_bytes(b[kopf + 5:kopf + 12], 'big'); fuell = 300_000_000
    b[kopf + 5:kopf + 12] = (alt + 9 + fuell).to_bytes(7, 'big')
    with open(os.path.join(D, 'gross.mkv'), 'wb') as f:
        f.write(b); f.write(bytes([0xEC, 0x01]) + fuell.to_bytes(7, 'big'))
        for _ in range(fuell // (1 << 24)): f.write(bytes(1 << 24))
        f.write(bytes(fuell % (1 << 24)))
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=8000x6000', '-vf', 'noise=alls=25:allf=t',
                    '-frames:v', '1', '-q:v', '3', os.path.join(D, 'gross.jpg')], check=True)
def rss():
    s = 0
    for p in glob.glob('/proc/[0-9]*'):
        try:
            if b'playwright_chromiumdev_profile' in open(p + '/cmdline', 'rb').read():   # nur der hier gestartete Browser
                for z in open(p + '/status'):
                    if z.startswith('VmRSS:'): s += int(z.split()[1])
        except OSError: pass
    return s // 1024
class Spitze:
    def __enter__(self):
        self.start, self.max, self.lauf = rss(), 0, True
        def f():
            while self.lauf: self.max = max(self.max, rss()); time.sleep(0.02)
        self.t = threading.Thread(target=f); self.t.start(); self.t0 = time.time(); return self
    def __exit__(self, *a):
        self.dauer = time.time() - self.t0; self.lauf = False; self.t.join()
res = []
try:
    bauen()
    dateien = ['gross.mp3', 'gross.pptx', 'gross.pdf', 'gross.mp4', 'gross.mkv', 'gross.jpg']
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/chromium')
        for name in dateien:
            pfad = os.path.join(D, name); mb = os.path.getsize(pfad) // 2**20
            pg = b.new_page(); pg.goto(BASE + 'index.html'); pg.wait_for_timeout(500); pg.locator('label:has(#p0)').click()
            pg.evaluate('() => MACHART_BILD.dokument()'); pg.wait_for_timeout(300); time.sleep(1)
            with Spitze() as s:
                with pg.expect_download(timeout=300000) as dl:
                    pg.set_input_files('#dateiRein', pfad)
                ziel = os.path.join(D, 'neu-' + name); dl.value.save_as(ziel)
            plus = s.max - s.start
            res.append(('OK  ' if plus <= GRENZE else 'FEHL') + f'  {name:11} {mb:4} MB schreiben: {s.dauer:5.1f} s, Speicher +{plus} MB')
            pg.close()
            pg = b.new_page(); pg.goto(BASE + 'zeige.html'); pg.wait_for_timeout(500); time.sleep(1)
            with Spitze() as s:
                pg.set_input_files('#bild', ziel)
                pg.wait_for_function("() => location.hash.length > 1 || document.getElementById('bildNein').textContent", timeout=300000)
            plus, gefunden = s.max - s.start, pg.evaluate("() => location.hash") == '#v1-a1003-d10-m1'
            res.append(('OK  ' if plus <= GRENZE and gefunden else 'FEHL') + f'  {"":11} {"":4}    lesen:     {s.dauer:5.1f} s, Speicher +{plus} MB' + ('' if gefunden else ' (Angabe nicht gefunden)'))
            pg.close()
        b.close()
finally:
    shutil.rmtree(D, ignore_errors=True)   # ~700 MB, auch nach einem Abbruch weg
open(OUT, 'w').write(f'E2E Speicher, lokal, Chromium (Playwright); Grenze +{GRENZE} MB je Vorgang\n\n' + '\n'.join(res) + '\n')
print('\n'.join(res))
sys.exit(1 if any(r.startswith('FEHL') for r in res) else 0)
