# E2E der Erklärungsseite (zeige.html), der Plakette und des Farbschema-Knopfs, unter der CSP von csp-eigen.
# Geprüft wird, was ausgerollt wird (verkleinerte Skripte): erst python3 -I werkzeuge/ausgabe-bauen.py /tmp/machart-aus
# Aufruf: (cd /tmp/machart-aus && python3 -m http.server 8765 --bind 127.0.0.1) & python3 -I tests/e2e-zeige.py tests/e2e-zeige-ergebnis.txt
# Braucht python-playwright und /usr/bin/chromium.
import atexit
import base64
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.parse
import zlib
from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8765/'; OUT=sys.argv[1]
CSP="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
res=[]
def ok(name,cond,info=''): res.append(('OK  ' if cond else 'FEHL')+'  '+name+(' — '+str(info) if info and not cond else ''))
def lauf(p):
    b=p.chromium.launch(executable_path='/usr/bin/chromium')
    def page(url, w=1060, locale='de-DE', h=900):
        ctx=b.new_context(locale=locale,viewport={'width':w,'height':h})
        ctx.route('**/*', lambda r: r.fulfill(response=r.fetch(), headers={**r.fetch().headers,'content-security-policy':CSP}) if r.request.resource_type=='document' else r.continue_())
        pg=ctx.new_page(); pg.errs=[]
        pg.on('pageerror',lambda e:pg.errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and pg.errs.append(m.text))
        pg.goto(BASE+url); pg.wait_for_timeout(600); return pg
    marks=lambda pg: pg.evaluate("()=>[...document.querySelectorAll('#angabe tbody tr')].map(r=>r.id+':'+[...r.querySelectorAll('td')].map(t=>t.classList.contains('on')?1:0).join(''))")
    res.append('zeige.html')
    pg=page('zeige.html#v1-a0333-d1-m1')
    ok('keine Fehler unter CSP', not pg.errs, pg.errs)
    m=marks(pg); ok('Markierung a0333 m1', m==['lg-1:1000','lg-2:0001','lg-3:0001','lg-4:0001','lg-5:10'], m)
    ok('Unterpunkt „Text“ unter Inhalt', pg.locator('#lg-3 th small:not(.st)').inner_text()=='Text')
    kopf=lambda n: pg.evaluate(f"document.querySelectorAll('#angabe thead th')[{n}].textContent")   # so liest ihn ein Screenreader
    ok('Kopf 0 selbst … 3 von KI (Ziffer, dann Stufe, mit Leerzeichen)', kopf(0)=='0 selbst' and kopf(3)=='3 von KI', [kopf(0), kopf(3)])
    ok('Hinweis Selbstauskunft da', 'Selbstauskunft' in pg.locator('.erkl').inner_text())
    sv=pg.locator('#badge > svg'); ok('Plakette 404 × 62', sv.get_attribute('width')=='404' and sv.get_attribute('height')=='62')
    # Text der Plakette ist Pfad (feste Schrift): erkennbar am transform="matrix(…)"
    ok('Feld KI: Skala oben (4 Kästchen, 0 und 3 darin), KI darunter', pg.evaluate("()=>{const a=document.querySelector('#badge > svg a');const t=[...a.querySelectorAll('[transform^=matrix]')];const r=[...a.querySelectorAll('rect')];return r.length>=4 && t.length===3 && t[2].getBoundingClientRect().top>Math.max(...r.map(x=>x.getBoundingClientRect().bottom))}"))
    ok('Plakette: keine Schrift des Rechners (kein <text>)', pg.evaluate("()=>document.querySelectorAll('#badge svg text').length")==0)
    gap=pg.evaluate("()=>{const s=document.querySelector('#badge > svg');const l=s.querySelector('[stroke-dasharray]');const t=[...s.querySelectorAll('a')][5].querySelector('[transform^=matrix]');const k=s.getBoundingClientRect().width/+s.getAttribute('width');return (t.getBoundingClientRect().left-l.getBoundingClientRect().left)/k-(+l.getAttribute('stroke-width'))/2}")
    ok('Abstand „meins“ zum Strich ≥ 5', gap>=5, gap)
    pg.locator('#badge > svg a').nth(4).click(); pg.wait_for_timeout(300)
    ok('Klick auf Feld Schliff hebt lg-4 hervor', pg.evaluate("()=>document.querySelector('#lg-4').classList.contains('hl') && location.search=='?f=4'"))
    pg.select_option('#langSel','en'); pg.wait_for_timeout(300)
    ok('Sprache en: Kopf und Zeilen übersetzt', pg.locator('#lg-1 th').inner_text().startswith('Idea') and '3 by AI' in pg.locator('#angabe thead').text_content(), pg.locator('#angabe thead').inner_text())
    ok('Sprache en: Hervorhebung bleibt', pg.evaluate("()=>document.querySelector('#lg-4').classList.contains('hl')"))
    pg=page('zeige.html?f=2#v1-a1203-d15-m0')
    m=marks(pg); ok('Markierung a1203 m0', m==['lg-1:0100','lg-2:0010','lg-3:1000','lg-4:0001','lg-5:01'], m)
    ok('Feld aus Link (?f=2) hervorgehoben', pg.evaluate("()=>document.querySelector('#lg-2').classList.contains('hl')"))
    ok('Unterpunkt Übersetzung unter Schliff', pg.locator('#lg-4 th small:not(.st)').inner_text()=='Übersetzung')
    ok('Screenreader: gewählte Zelle sagt die Stufe', pg.locator('#lg-3 td.on .sr').inner_text()=='Inhalt: selbst' and pg.locator('#lg-3 td.off .sr').count()==0, pg.locator('#lg-3 td.on .sr').all_inner_texts())
    ok('Screenreader: Sicht-Zeile in eigener Tabelle, ohne die Spaltenköpfe der Stufen', pg.evaluate("()=>{const t=document.querySelector('#lg-5').closest('table');return !t.tHead && !t.querySelector('[id=lg-4]') && document.querySelector('#lg-5h').scope==='row'}") and pg.locator('#lg-5 td.on .sr').inner_text()=='Ungeprüft übernommen.')
    ok('Screenreader: Tabelle sagt je Zeile nur die gewählte Angabe', pg.evaluate("()=>[...document.querySelectorAll('#angabe tbody tr')].map(r=>{const c=r.cloneNode(true);c.querySelectorAll('[aria-hidden]').forEach(e=>e.remove());return c.textContent.trim().replace(/\\s+/g,' ')}).join(' | ')")=='IdeeIdee: mit KI besprochen | RechercheRecherche: gemeinsam mit KI | InhaltInhalt: selbst | SchliffÜbersetzungSchliff: von KI | Spricht für mich?Ungeprüft übernommen.', pg.evaluate("()=>[...document.querySelectorAll('#angabe tbody tr')].map(r=>{const c=r.cloneNode(true);c.querySelectorAll('[aria-hidden]').forEach(e=>e.remove());return c.textContent.trim().replace(/\\s+/g,' ')}).join(' | ')"))
    ok('Hervorhebung nicht blass (Zellhintergrund voll)', pg.evaluate("()=>[...document.querySelectorAll('#lg-2 td')].every(t=>getComputedStyle(t).opacity==='1')"))
    pg.locator('#badge > svg a').nth(0).click(); pg.wait_for_timeout(300)
    ok('Klick auf Feld KI hebt Erklärsatz hervor', pg.evaluate("()=>document.querySelector('#lg-0').classList.contains('hl')"))
    ok('breit: Stufe am Zeilenkopf nur für Screenreader, Unterpunkt sichtbar', pg.locator('#lg-4 th small.st').bounding_box()['width']<=1 and pg.locator('#lg-4 th small:not(.st)').is_visible())
    for ende in ('.', ')', ',', '/', '%29.'):   # Satzzeichen, die Mail und Chat mit in den Link nehmen
        pg=page('zeige.html#v1-a0333-d1-m1'+ende); ok(f'Link mit „{ende}“ am Ende geht', pg.locator('#ok').is_visible() and not pg.locator('#none').is_visible())
    pg=page('zeige.html#v1-a0333-d1-m12'); ok('Code mit Ziffer dahinter: keine gültige Angabe', pg.locator('#none').is_visible())
    pg=page('zeige.html#kaputt'); ok('kaputter Hash: keine gültige Angabe', pg.locator('#none').is_visible() and not pg.locator('#ok').is_visible())
    pg=page('zeige.html#v1-a0333-d1-m1', w=390)
    ok('Handy: Tabelle passt in die Breite', pg.evaluate("()=>{const t=document.querySelector('#angabe');return t.scrollWidth<=t.clientWidth}"))
    ok('Handy: Stufentexte für Screenreader da', 'selbst' in pg.locator('#angabe thead').text_content())
    ok('Handy: gewählte Stufe am Zeilenkopf sichtbar', pg.locator('#lg-2 th small.st').is_visible() and pg.locator('#lg-2 th small.st').inner_text()=='3 · von KI')
    ok('Handy: Text „meins/ungeprüft“ sichtbar', pg.locator('#lg-5 td.on .rt').is_visible())
    for w in (1060, 390, 360):
        pg.set_viewport_size({'width':w,'height':900})
        ok(f'{w} px, Tabellen bündig: „Spricht für mich?“ unter den Bereichen', pg.evaluate("()=>{const r=s=>document.querySelector(s).getBoundingClientRect(),a=r('#lg-4 th'),b=r('#lg-5h');return Math.abs(a.x-b.x)<.5&&Math.abs(a.right-b.right)<.5&&Math.abs(b.y-a.bottom-4)<.5&&Math.abs(r('#lg-4 td:last-child').right-r('#lg-5 td:last-child').right)<.5}"))
    # Handy mit Finger: kein Lesezeichen; Chrome auf Android ohne Nachfrage nach der Kamera (nur dort ein anderes accept)
    ua='Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Mobile Safari/537.36'
    handy=b.new_context(locale='de-DE',viewport={'width':360,'height':640},user_agent=ua,has_touch=True,is_mobile=True)
    for u,feld,name in (('index.html','#dateiRein','In Datei schreiben'),('zeige.html#v1-a0333-d1-m1','#bild','Datei prüfen')):
        h=handy.new_page(); h.goto(BASE+u); h.wait_for_timeout(400)
        ok(f'Android: {feld} ohne Kamera-Nachfrage', h.locator(feld).get_attribute('accept')=='application/octet-stream')
        pg=page(u); ok(f'sonst: {feld} nennt die Dateiarten', '.docx' in pg.locator(feld).get_attribute('accept'))
        ok(f'Screenreader: {feld} heißt „{name}“, der Text daneben ist verborgen', pg.get_by_role('button', name=name, exact=True).count()==1 and pg.locator(feld+'+span').get_attribute('aria-hidden')=='true')
    ok('Finger: kein Lesezeichen „Machart finden“', not h.locator('#bm').is_visible() and not h.locator('#bmText').is_visible())
    ok('Maus: Lesezeichen da', pg.locator('#bm').is_visible() and pg.locator('#bmText').is_visible())
    handy.close()
    for wer,ua in (('Firefox','Mozilla/5.0 (Android 15; Mobile; rv:140.0) Gecko/140.0 Firefox/140.0'),
                   ('App mit WebView','Mozilla/5.0 (Linux; Android 15; Pixel 8 Build/AP3A; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/149.0.0.0 Mobile Safari/537.36')):
        ctx=b.new_context(locale='de-DE',user_agent=ua)
        for u,feld in (('index.html','#dateiRein'),('zeige.html','#bild')):
            h=ctx.new_page(); h.goto(BASE+u); h.wait_for_timeout(400)
            ok(f'{wer} auf Android: {feld} nennt die Dateiarten', '.docx' in h.locator(feld).get_attribute('accept'))
        ctx.close()
    for u in ['index.html']:
        res.append(u); pg=page(u); ok('Plakette rendert, keine Fehler', pg.locator('svg.machart-plakette').count()>0 and not pg.errs, pg.errs)
    ok('Screenreader: jede Wahl hat ihren Namen am Feld, der sichtbare Text ist verborgen', pg.evaluate("()=>{const e=[...document.querySelectorAll('#f input')];return e.length===23&&e.every(i=>i.getAttribute('aria-label')&&i.nextElementSibling.getAttribute('aria-hidden')==='true')}"), pg.locator('#f input').count())
    ok('jedes Feld so groß wie sein Knopf (Screenreader: Tasten mit dem Finger)', pg.evaluate("()=>[...document.querySelectorAll('.chips input')].filter(i=>i.checkVisibility()).every(i=>{const a=i.getBoundingClientRect(),b=i.nextElementSibling.getBoundingClientRect();return Math.abs(a.width-b.width)<1&&Math.abs(a.height-b.height)<1})"))
    pg.emulate_media(forced_colors='active')
    ok('Kontrastmodus: gewählte Stufe hebt sich ab', pg.evaluate("()=>{const f=i=>getComputedStyle(document.querySelector(i+'+span')).backgroundColor;return f('#c0-1')!==f('#c0-0')&&f('#k4')!==f('#c0-0')}"))
    pg.emulate_media(forced_colors='none')
    ok('Screenreader: Bereich als Gruppe benannt', pg.get_by_role('group', name='Idee Thema, Konzept, Aufbau', exact=True).get_by_role('radio', name='mit KI besprochen', exact=True).is_checked())
    pg.locator('#badge > svg a').nth(4).click(); pg.wait_for_timeout(300)
    ok('Klick auf Feld Schliff springt zur gewählten Stufe', pg.evaluate("()=>document.activeElement.id")=='c3-3' and not pg.errs, pg.errs)
    pg.set_viewport_size({'width':390,'height':900})
    ok('Handy: Leiste über dem Bereichsnamen, ohne fieldset (Safari ordnet die legend nicht um)', pg.evaluate("()=>{const k=[...document.querySelectorAll('#cats .cat')];return k.length===4&&k.every(c=>c.tagName!=='FIELDSET'&&c.querySelector('.chips').getBoundingClientRect().bottom<=c.querySelector('.name').getBoundingClientRect().top+.5)}"))
    res.append('index.html: SVG-Datei')
    pg=page('index.html')
    pg.locator('#cpSvg').click(); pg.wait_for_timeout(200)
    ok('SVG-Datei ohne Wahl „spricht für mich“: fragt erst nach (kein Download)', pg.evaluate("()=>document.activeElement && document.activeElement.name==='p'"))
    pg.locator('label:has(#p0)').click()
    with pg.expect_download() as d:
        pg.locator('#cpSvg').click()
    datei = d.value; inhalt = open(datei.path(), encoding='utf-8').read(); svg_name = datei.suggested_filename
    ok('SVG-Datei: Name mit Code', re.fullmatch(r'machart-v1-a[0-3]{4}-d[0-9a-f]{1,2}-m1\.svg', datei.suggested_filename) is not None, datei.suggested_filename)
    ok('SVG-Datei: gültiges SVG, 404 × 62, ohne Links', inhalt.startswith('<?xml') and 'width="404" height="62"' in inhalt and '<a ' not in inhalt, inhalt[:120])
    pg.evaluate("()=>{window.__kopie=null; navigator.clipboard.writeText=t=>{window.__kopie=t; return Promise.resolve();}}")
    pg.locator('#cpShort').click(); pg.wait_for_timeout(200)
    kopie=pg.evaluate("()=>window.__kopie") or ''
    ok('Kurzform: Formen mit Stufe, „meins“, Link', re.fullmatch(r'KI ■[0-3] ▲[0-3] ◆[0-3] ●[0-3] · meins https://machar\.at/zeige\.html#v1-a[0-3]{4}-d[0-9a-f]{1,2}-m1', kopie) is not None, kopie)
    ok('Kurzform: Knopf beschriftet', pg.locator('#cpShort').inner_text()=='Kurzform', pg.locator('#cpShort').inner_text())
    with pg.expect_download() as d:
        pg.locator('#cpPng').click()
    datei=d.value; png=open(datei.path(),'rb').read()
    # Blöcke der PNG-Datei lesen: Größe aus IHDR, Text aus tEXt, Prüfsumme je Block
    bloecke, i = [], 8
    while i < len(png):
        n=int.from_bytes(png[i:i+4],'big'); art=png[i+4:i+8]; inh=png[i+8:i+8+n]; crc=int.from_bytes(png[i+8+n:i+12+n],'big')
        bloecke.append((art, inh, crc==zlib.crc32(art+inh))); i+=12+n
    code=re.search(r'machart-(v1-[^.]+)\.png', datei.suggested_filename)
    ok('PNG-Datei: Name mit Code, 808 × 124', code is not None and png[:8]==b'\x89PNG\r\n\x1a\n' and bloecke[0][1][:8]==(808).to_bytes(4,'big')+(124).to_bytes(4,'big'), (datei.suggested_filename, len(png)))
    text=[inh for art,inh,_ in bloecke if art==b'tEXt']
    ok('PNG-Datei: Code im tEXt-Block „Machart“, Prüfsummen stimmen, IEND zuletzt', code is not None and text==[b'Machart\0'+code.group(1).encode()] and all(g for *_,g in bloecke) and bloecke[-1][0]==b'IEND', (text, [a for a,_,g in bloecke if not g]))
    ok('PNG-Datei: Knopf beschriftet', pg.locator('#cpPng').inner_text()=='PNG-Datei', pg.locator('#cpPng').inner_text())
    ok('SVG-Datei: Knopf in allen Sprachen beschriftet', all(pg.evaluate(f"()=>{{document.querySelector('#langSel').value='{k}';document.querySelector('#langSel').dispatchEvent(new Event('change'));return document.querySelector('#cpSvg').textContent.length>0}}") for k in ['de','en','fr','it','es','pt','nl','pl']))
    res.append('index.html: Markdown, Git-Trailer, Weg auf dem Handy (Vikunja 1374)')
    pg=page('index.html'); pg.locator('label:has(#p0)').click()
    pg.evaluate("()=>{window.__kopie=null; navigator.clipboard.writeText=t=>{window.__kopie=t; return Promise.resolve();}}")
    gezaehlt=[]; pg.route('**/zaehle', lambda r: (gezaehlt.append(json.loads(r.request.post_data)['out']), r.fulfill(status=204)))
    pg.locator('#cpMd').click(); pg.wait_for_timeout(200); md=pg.evaluate("()=>window.__kopie") or ''
    ok('Markdown: [Machart: Satz](Link)', re.fullmatch(r'\[Machart: [^\]]+\]\(https://machar\.at/zeige\.html#v1-a[0-3]{4}-d[0-9a-f]{1,2}-m1\)', md) is not None, md)
    pg.locator('#cpTrailer').click(); pg.wait_for_timeout(300); tr=pg.evaluate("()=>window.__kopie") or ''
    ok('Git-Trailer: Machart: <Link>', re.fullmatch(r'Machart: https://machar\.at/zeige\.html#v1-a[0-3]{4}-d[0-9a-f]{1,2}-m1', tr) is not None, tr)
    ok('gezählt als markdown und trailer', gezaehlt==['markdown','trailer'], gezaehlt)
    breiten=pg.evaluate("()=>[...document.querySelectorAll('.as .seg button')].map(b=>Math.round(b.getBoundingClientRect().width))")
    ok('Knöpfe: zwei Zeilen zu dritt, zwei zu zweit', len(breiten)==10 and len(set(breiten[:6]))==1 and len(set(breiten[6:]))==1 and breiten[6]>breiten[0], breiten)
    pg=page('index.html', w=390); vorher=pg.evaluate("()=>document.querySelector('.out').getBoundingClientRect().top")
    pg.locator('label:has(#p0)').click(); pg.wait_for_timeout(900)
    nachher=pg.evaluate("()=>{const r=document.querySelector('.out').getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom), innerHeight]}")
    ok('Handy: nach „Spricht das Werk für dich?“ ist das Ergebnis ganz zu sehen', vorher>900 and nachher[0]>=0 and nachher[1]<=nachher[2], (vorher, nachher))
    # kleines Handy, mit der Tastatur: der Fokus bleibt zu sehen
    pk=page('index.html', w=320, h=640)
    pk.focus('#p0'); pk.keyboard.press('Space'); pk.wait_for_timeout(900)
    lage=pk.evaluate("()=>{const r=document.activeElement.getBoundingClientRect(); return [document.activeElement.id, Math.round(r.top), Math.round(r.bottom), innerHeight]}")
    ok('320 px, Tastatur: der gewählte Knopf bleibt im Bild', lage[0]=='p0' and lage[1]>=0 and lage[2]<=lage[3], lage)
    breit=pk.evaluate("""()=>['de','en','fr','it','es','pt','nl','pl'].flatMap(k=>{ const s=document.querySelector('#langSel'); s.value=k; s.dispatchEvent(new Event('change'));
        return [...document.querySelectorAll('.as .seg button')].filter(b=>b.scrollWidth>b.clientWidth).map(b=>k+':'+b.id); })""")
    ok('320 px: keine Beschriftung ragt aus ihrem Knopf, in allen Sprachen', not breit, breit)
    pg=page('index.html'); pg.locator('label:has(#p0)').click(); pg.wait_for_timeout(600)
    y=pg.evaluate("()=>scrollY")
    ok('Desktop: kein Sprung, das Ergebnis ist ohnehin zu sehen', y==0, y)
    res.append('Kopf: Farbschema')
    pg=page('index.html')
    zustand=lambda: (pg.get_attribute('#themeBtn','aria-label'), pg.evaluate("()=>document.documentElement.dataset.theme||'auto'"), pg.evaluate("()=>getComputedStyle(document.body).backgroundColor"))
    ok('Start: automatisch, hell auf hellem Gerät', zustand()==('Farbschema: automatisch','auto','rgb(255, 255, 255)'), zustand())
    ok('Statusfeld vor dem Klick leer', pg.locator('#themeSay').text_content()=='')
    pg.locator('#themeBtn').click(); ok('1. Klick: hell', zustand()==('Farbschema: hell','light','rgb(255, 255, 255)'), zustand())
    pg.locator('#themeBtn').click(); ok('2. Klick: dunkel', zustand()==('Farbschema: dunkel','dark','rgb(0, 0, 0)'), zustand())
    ok('Statusfeld sagt das neue Schema an', pg.locator('#themeSay').text_content()=='dunkel', pg.locator('#themeSay').text_content())
    # sobald <body> entsteht (Kopf fertig, app.js noch nicht gelaufen), muss das Schema schon stehen
    pg.add_init_script("new MutationObserver((m,o)=>{if(document.body){window.__themaFrueh=document.documentElement.dataset.theme||'';o.disconnect()}}).observe(document,{childList:true,subtree:true})")
    pg.reload(); pg.wait_for_timeout(300); ok('nach Neuladen weiter dunkel', zustand()==('Farbschema: dunkel','dark','rgb(0, 0, 0)'), zustand())
    ok('keine Fehler unter CSP', not pg.errs, pg.errs)
    for u in ['404.html','index.html','zeige.html','statistik.html','kontakt.html','rechtliches.html','spec.html']:
        pg.goto(BASE+u); ok(f'{u}: Schema schon beim Anlegen von <body> gesetzt (kein Aufblitzen)', pg.evaluate("()=>window.__themaFrueh")=='dark', pg.evaluate("()=>window.__themaFrueh"))
    pg.goto(BASE+'index.html'); pg.wait_for_timeout(300)
    pg.select_option('#langSel','fr'); ok('Beschriftung folgt der Sprache', pg.get_attribute('#themeBtn','aria-label')=='Apparence\u00a0: sombre', pg.get_attribute('#themeBtn','aria-label'))
    pg.select_option('#langSel','de')
    pg.locator('#themeBtn').click(); ok('3. Klick: wieder automatisch', zustand()==('Farbschema: automatisch','auto','rgb(255, 255, 255)'), zustand())
    ok('Symbol als SVG, für Screenreader verborgen', pg.locator('#themeBtn svg[aria-hidden=true]').count()==1)
    # statistik.html holt lokal vergebens stats.json (404); fehlte thema.js, schlüge die Schleife oben fehl
    ok('keine Skriptfehler auf allen Seiten', not [e for e in pg.errs if 'Failed to load resource' not in e], pg.errs)
    ctx=b.new_context(locale='de-DE', color_scheme='dark'); pd=ctx.new_page(); pd.goto(BASE+'index.html'); pd.wait_for_timeout(300)
    ok('dunkles Gerät, automatisch: dunkel', pd.evaluate("()=>getComputedStyle(document.body).backgroundColor")=='rgb(0, 0, 0)')
    pd.locator('#themeBtn').click(); ok('dunkles Gerät, hell gewählt: hell', pd.evaluate("()=>getComputedStyle(document.body).backgroundColor")=='rgb(255, 255, 255)')
    pg=page('index.html', w=360)
    ok('Handy: Knopf und Sprache in einer Zeile', abs(pg.locator('#themeBtn').bounding_box()['y']-pg.locator('#langSel').bounding_box()['y'])<2)
    res.append('Kein deutscher Text vor der Übersetzung (thema.js)')
    # app.js bleibt hängen, bis der Test es freigibt: so steht der Zustand vor der Übersetzung still
    def haengend(url, locale, gespeichert=None):
        ctx=b.new_context(locale=locale); wartet=[]
        if gespeichert: ctx.add_init_script(f"localStorage.setItem('kih-lang','{gespeichert}')")
        ctx.route(re.compile(r'/app(\.[0-9a-f]{10})?\.js$'), wartet.append); pg=ctx.new_page(); pg.goto(BASE+url, wait_until='commit')
        pg.wait_for_selector('h1, #file', state='attached'); return pg, wartet
    sicht=lambda pg: pg.evaluate("()=>getComputedStyle(document.body).visibility")
    for u in ['index.html','zeige.html','statistik.html','kontakt.html','rechtliches.html','spec.html']:
        pg,wartet=haengend(u,'en-US'); vorher=sicht(pg); wartet[0].continue_()
        pg.wait_for_function("()=>document.documentElement.lang==='en'")
        ok(f'{u}, Browser en: verborgen, bis app.js übersetzt hat', vorher=='hidden' and sicht(pg)=='visible', [vorher, sicht(pg)])
    pg,wartet=haengend('index.html','de-DE'); ok('Browser de: sofort sichtbar', sicht(pg)=='visible')
    pg,wartet=haengend('index.html','en-US','de'); ok('Browser en, de gespeichert: sofort sichtbar', sicht(pg)=='visible')
    pg,wartet=haengend('index.html','de-DE','fr'); ok('Browser de, fr gespeichert: verborgen', sicht(pg)=='hidden')
    pg=page('index.html'); alle=pg.evaluate("()=>Object.keys(KIH.T).sort()")
    muster=re.search(r"\^\(([a-z|]+)\)\$", open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/thema.js')).read())
    ok('thema.js kennt genau die Sprachen aus app.js', bool(muster) and sorted(muster[1].split('|'))==alle, alle)
    pg,wartet=haengend('index.html','en-US'); wartet[0].abort(); pg.wait_for_timeout(2300)
    ok('app.js fehlt: nach 2 s doch sichtbar', sicht(pg)=='visible')
    pg=b.new_context(locale='en-US').new_page(); pg.goto(BASE+'404.html'); ok('404 (ohne app.js): sofort sichtbar', sicht(pg)=='visible')
    pg=b.new_context(locale='en-US', java_script_enabled=False).new_page(); pg.goto(BASE+'index.html')
    ok('ohne JavaScript: sichtbar', pg.locator('h1').is_visible())
    res.append('Lesezeichen „Machart finden“')
    pg=page('zeige.html#v1-a0333-d1-m0')
    lz=pg.get_attribute('#bm','href') or ''
    ok('Lesezeichen: javascript:-Link, beschriftet', lz.startswith('javascript:') and pg.locator('#bm').inner_text()=='Machart finden', lz[:40])
    finder_js=urllib.parse.unquote(lz[len('javascript:'):])
    pg.locator('#bm').click(); pg.wait_for_timeout(200)
    ok('Lesezeichen: Klick auf unserer Seite tut nichts, kein Fehler', not pg.errs, pg.errs)
    # Fremde Seite mit strenger CSP (kein Skript, kein Stil): Meta-Tag, Kurzform, Zeile „Machart: <Satz>“, Link mit Code
    fremd=b.new_context(locale='de-DE').new_page()
    fremd.route('**/fremd.html', lambda r: r.fulfill(status=200, headers={'content-type':'text/html; charset=utf-8',
        'content-security-policy':"default-src 'none'"}, body="""<!doctype html><html><head><meta name="machart" content="v1-a3300-d0-m1"></head><body>
<p>Text von jemand.</p><p>Autorin · KI ■0 ▲3 ◆3 ●3 · ungeprüft</p>
<p>Machart: Recherche, Inhalt (Text), Schliff: von KI; Idee: selbst. Ungeprüft übernommen. Mehr dazu unten.</p>
<p>Machart: Slim Fit</p><button id="vorher">vorher</button>
<p><a href="https://machar.at/zeige.html?f=2#v1-a0102-d0-m1">Plakette</a></p>
<p><a href="https://machar.at/zeige.html#v1-a0102-d0-m1">Machart: Schliff: gemeinsam mit KI; Recherche: mit KI besprochen; Idee, Inhalt: selbst. Spricht für mich.</a></p>
<p>Angabe nach <a href="https://machar.at/">Machart</a>.</p>
<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"><a href="https://machar.at/zeige.html?f=1#v1-a1111-d0-m1"><rect width="40" height="20"/></a></svg></body></html>"""))
    fremd.goto(BASE+'fremd.html'); fremd.focus('#vorher'); fremd.evaluate(finder_js)
    kasten=fremd.evaluate("""()=>{const r=document.getElementById('machart-finder').shadowRoot;
        return {titel:r.querySelector('strong').textContent, fokus:r.activeElement&&r.activeElement.textContent,
                links:[...r.querySelectorAll('a')].map(a=>[a.getAttribute('href'), a.rel, a.target])}}""")
    ziele=[h for h,_,_ in kasten['links']]
    texte=fremd.evaluate("()=>[...document.getElementById('machart-finder').shadowRoot.querySelectorAll('li span')].map(s=>s.textContent.trim())")
    ok('Lesezeichen: Kurzform endet mit „ungeprüft“, Satzzeile am Satzende abgeschnitten, kein „Slim Fit“',
       'KI ■0 ▲3 ◆3 ●3 · ungeprüft' in texte and any(t.endswith('Ungeprüft übernommen.') for t in texte) and not any('Slim' in t for t in texte), texte)
    ok('Lesezeichen: findet Meta-Tag, Link, eingebettete Plakette (SVG), Kurzform und Satzzeile, Linktext nicht doppelt', kasten['titel']=='Machart auf dieser Seite' and len(ziele)==5
       and any(z.endswith('#v1-a1111-d0-m1') for z in ziele)
       and any(z.endswith('#v1-a3300-d0-m1') for z in ziele) and any(z.endswith('#v1-a0102-d0-m1') for z in ziele)
       and sum('#lesen=' in z for z in ziele)==2, kasten)
    ok('Lesezeichen: Links ohne Referer, neuer Tab, Fokus auf Schließen', all(r=='noopener noreferrer' and t=='_blank' for _,r,t in kasten['links']) and kasten['fokus']=='Schließen', kasten)
    fremd.keyboard.press('Escape')
    ok('Lesezeichen: Escape schließt den Kasten, Fokus zurück', fremd.evaluate("()=>!document.getElementById('machart-finder') && document.activeElement.id==='vorher'"))
    fremd.set_content('<p>nichts</p>'); fremd.evaluate(finder_js)
    ok('Lesezeichen: ohne Angabe „Keine Machart-Angabe gefunden.“', 'Keine Machart-Angabe gefunden.' in fremd.evaluate("()=>document.getElementById('machart-finder').shadowRoot.textContent"))
    satz=[z for z in ziele if '#lesen=' in z and 'Recherche' in urllib.parse.unquote(z)][0]
    kurz=[z for z in ziele if '#lesen=' in z and '■' in urllib.parse.unquote(z)][0]
    pg=page('zeige.html'+satz[satz.index('#'):])
    ok('#lesen=Satz: springt auf den Code, zeigt die Angabe', pg.evaluate("()=>location.hash")=='#v1-a0333-d1-m0' and not pg.locator('#ok').is_hidden() and pg.locator('#teil').is_hidden(), pg.evaluate("()=>location.hash"))
    pg=page('zeige.html'+kurz[kurz.index('#'):])
    m=marks(pg)
    ok('#lesen=Kurzform: Stufen und Hinweis „ohne Unterpunkte“, Plakette ohne Links', m==['lg-1:1000','lg-2:0001','lg-3:0001','lg-4:0001','lg-5:01'] and not pg.locator('#teil').is_hidden()
       and pg.locator('#badge a').count()==0 and not pg.errs, (m, pg.errs))
    pg=page('zeige.html#lesen=Hallo%20Welt')
    ok('#lesen=Unsinn: keine gültige Angabe', not pg.locator('#none').is_hidden() and pg.locator('#ok').is_hidden())
    res.append('Plakette als Datei prüfen (zeige.html)')
    png_code=code.group(1)
    # PNG ohne tEXt-Block: Blöcke neu zusammensetzen
    teile, i = [png[:8]], 8
    while i < len(png):
        n=int.from_bytes(png[i:i+4],'big')
        if png[i+4:i+8]!=b'tEXt': teile.append(png[i:i+12+n])
        i+=12+n
    ohne_text=b''.join(teile)
    def pruefe_datei(name, mime, daten):
        pg=page('zeige.html')
        pg.set_input_files('#bild', files=[{'name': name, 'mimeType': mime, 'buffer': daten}]); pg.wait_for_timeout(900)
        return pg, pg.evaluate("()=>location.hash"), pg.locator('#bildNein').inner_text()
    stufen=re.match(r'v1-a([0-3]{4})-d([0-9a-f]+)-m([01])', png_code)
    pg,h,nein=pruefe_datei('a.png','image/png',png)
    ok('PNG mit tEXt: voller Code (mit Unterpunkten)', h=='#'+png_code and not nein, (h, png_code))
    pg,h,nein=pruefe_datei('b.png','image/png',ohne_text)
    c2c3_null = stufen.group(1)[2:]=='00'
    erwartet = ('#'+re.sub(r'-d[0-9a-f]+-', '-d0-', png_code)) if c2c3_null else None
    ok('PNG ohne tEXt: Stufen und Sicht aus den Pixeln', (h==erwartet) if c2c3_null else (h.startswith('#lesen=') and marks(pg)[:4]==[f'lg-{j+1}:'+''.join('1' if k==int(stufen.group(1)[j]) else '0' for k in range(4)) for j in range(4)]
       and not pg.locator('#teil').is_hidden()), (h, png_code))
    pg,h,nein=pruefe_datei('c.svg','image/svg+xml',inhalt.encode())
    ok('SVG-Datei: voller Code aus dem Satz im <title>', h=='#'+svg_name[len('machart-'):-len('.svg')], (h, svg_name))
    pg=page('zeige.html#v1-a0123-d1-m0')
    einbett=pg.evaluate("()=>KIH.badge(KIH.decode('#v1-a0123-d1-m0'),'de',{href:'https://machar.at/zeige.html#v1-a0123-d1-m0'})")
    pg,h,nein=pruefe_datei('d.svg','image/svg+xml',einbett.encode())
    ok('Einbettcode als SVG: Code aus den Links', h=='#v1-a0123-d1-m0', h)
    klein=page('zeige.html').evaluate("""async (b64)=>{ const bl=new Blob([Uint8Array.from(atob(b64), z=>z.charCodeAt(0))], {type:'image/png'}), bm=await createImageBitmap(bl);
        const c=document.createElement('canvas'); c.width=404; c.height=62; c.getContext('2d').drawImage(bm,0,0,404,62);
        const u=c.toDataURL('image/png'); return u.slice(u.indexOf(',')+1); }""", base64.b64encode(ohne_text).decode())
    pg,h,nein=pruefe_datei('e.png','image/png',base64.b64decode(klein))
    ok('verkleinertes PNG: abgelehnt, Hinweis', h=='' and 'keine lesbare Machart-Angabe' in nein, (h, nein))
    pg,h,nein=pruefe_datei('f.svg','image/svg+xml',b'<svg xmlns="http://www.w3.org/2000/svg"><title>Hallo</title></svg>')
    ok('fremdes SVG: abgelehnt, Hinweis', h=='' and nein!='', (h, nein))
    res.append('Angabe in ein eigenes Bild schreiben (XMP, IPTC)')
    pg=page('index.html')
    roh=pg.evaluate("""async ()=>{ const c=document.createElement('canvas'); c.width=40; c.height=30; const x=c.getContext('2d');
        x.fillStyle='#3a7'; x.fillRect(0,0,40,30); x.fillStyle='#fff'; x.fillRect(5,5,10,10);
        const b64=async t=>{ const bl=await new Promise(r=>c.toBlob(r,t,0.9)); const u=new Uint8Array(await bl.arrayBuffer()); let s=''; for(const z of u) s+=String.fromCharCode(z); return btoa(s); };
        return {jpg: await b64('image/jpeg'), png: await b64('image/png')}; }""")
    tmp=tempfile.mkdtemp(); atexit.register(shutil.rmtree, tmp, True)   # auch nach einem Abbruch weg
    vorher={}
    for art in ('jpg','png'):
        pfad=os.path.join(tmp,'bild.'+art); open(pfad,'wb').write(base64.b64decode(roh[art]))
        subprocess.run(['exiftool','-q','-overwrite_original','-XMP-dc:Creator=Test Person',
                        '-XMP-iptcExt:DigitalSourceType=http://cv.iptc.org/newscodes/digitalsourcetype/digitalCapture',pfad],check=True)
        vorher[art]=open(pfad,'rb').read()
    def schreiben(art, st):
        b=pg.evaluate("""async ([b64, st])=>{ const roh=Uint8Array.from(atob(b64), z=>z.charCodeAt(0)), B=MACHART_BILD, s=KIH.clean(st);
            const bl=await B.angabeInBild(roh.buffer, KIH.encode(s), 'https://machar.at/zeige.html#'+KIH.encode(s), B.quellTyp(s));
            const u=new Uint8Array(await bl.arrayBuffer()); let t=''; for(const z of u) t+=String.fromCharCode(z); return btoa(t); }""",
            [base64.b64encode(vorher[art]).decode(), st])
        pfad=os.path.join(tmp,f'neu.{art}'); open(pfad,'wb').write(base64.b64decode(b)); return pfad
    def meta(pfad):
        j=json.loads(subprocess.run(['exiftool','-j','-u','-XMP:all',pfad],capture_output=True,text=True).stdout)[0]
        return j.get('DigitalSourceType'), j.get('Creator'), j.get('Code'), j.get('Link')
    quelle='http://cv.iptc.org/newscodes/digitalsourcetype/'
    faelle=[({'c':[0,3,3,3],'k':2,'p':0}, 'trainedAlgorithmicMedia'), ({'c':[1,1,2,0],'k':0,'p':1}, 'compositeWithTrainedAlgorithmicMedia'),
            ({'c':[0,0,0,3],'k':0,'p':1}, 'algorithmicallyEnhanced'), ({'c':[0,0,3,0],'k':1,'p':0}, 'digitalCapture'), ({'c':[2,1,0,0],'k':0,'p':1}, 'digitalCapture')]
    for art in ('jpg','png'):
        for st, soll in faelle:
            code=pg.evaluate("st=>KIH.encode(st)", st)
            pfad=schreiben(art, st); typ, urheber, c, l = meta(pfad)
            ok(f'{art} {code}: IPTC {soll}, Urheber bleibt, Code und Link im XMP', typ==quelle+soll and urheber=='Test Person' and c==code and l=='https://machar.at/zeige.html#'+code, (typ, urheber, c, l))
        roh_x=subprocess.run(['exiv2','-pX',pfad],capture_output=True,text=True).stdout
        ok(f'{art}: exiv2 liest dasselbe XMP (machart:code)', 'machart:code' in roh_x and 'Iptc4xmpExt:DigitalSourceType' in roh_x, roh_x[:200])
    # Bilddaten Byte für Byte gleich: JPEG ab SOS, PNG die IDAT-Blöcke
    def jpeg_daten(b): return b[b.index(b'\xff\xda'):]
    def png_idat(b):
        aus, i = b'', 8
        while i < len(b):
            n=int.from_bytes(b[i:i+4],'big')
            if b[i+4:i+8]==b'IDAT': aus+=b[i+8:i+8+n]
            i+=12+n
        return aus
    neu_jpg=open(schreiben('jpg', faelle[0][0]),'rb').read(); neu_png=open(schreiben('png', faelle[0][0]),'rb').read()
    ok('JPEG: Bilddaten unverändert', jpeg_daten(neu_jpg)==jpeg_daten(vorher['jpg']))
    ok('PNG: Bilddaten unverändert', png_idat(neu_png)==png_idat(vorher['png']) and neu_png[:33]==vorher['png'][:33])
    code0=pg.evaluate("st=>KIH.encode(st)", faelle[0][0])
    vorher['jpg']=open(schreiben('jpg', faelle[1][0]),'rb').read()   # schon eine Angabe drin
    zweimal=schreiben('jpg', faelle[0][0]); typ,_,c,_=meta(zweimal)
    ok('zweimal geschrieben: nur die neue Angabe', c==code0 and typ==quelle+'trainedAlgorithmicMedia'
       and subprocess.run(['exiv2','-pX',zweimal],capture_output=True,text=True).stdout.count('<machart:code')==1)
    # erst KI an den Pixeln, dann ohne: unser alter Quelltyp darf nicht stehen bleiben
    vorher['jpg']=open(schreiben('jpg', {'c':[0,0,3,0],'k':0,'p':0}),'rb').read()
    typ,_,c,_=meta(schreiben('jpg', {'c':[2,0,0,0],'k':0,'p':1}))
    ok('erst KI, dann ohne: kein KI-Quelltyp mehr', typ is None and c==pg.evaluate("st=>KIH.encode(st)", {'c':[2,0,0,0],'k':0,'p':1}), (typ, c))
    kaputt=bytes([0xff,0xd8])+b'\xff\xe1'+(2+29+12).to_bytes(2,'big')+b'http://ns.adobe.com/xap/1.0/\x00'+b'<rdf:RDF><x>'+vorher['jpg'][2:]
    art=pg.evaluate("""async (b64)=>{ const roh=Uint8Array.from(atob(b64), z=>z.charCodeAt(0));
        try { await MACHART_BILD.angabeInBild(roh.buffer, 'v1-a0333-d1-m0', 'x', null); return 'geschrieben'; } catch(e){ return e.art || String(e); } }""", base64.b64encode(kaputt).decode())
    ok('kaputtes XMP: kein stilles Überschreiben, Fehler art=xmp', art=='xmp', art)
    pg=page('zeige.html')
    pg.set_input_files('#bild', files=[{'name':'foto.jpg','mimeType':'image/jpeg','buffer':neu_jpg}]); pg.wait_for_timeout(900)
    ok('Erklärungsseite liest die Angabe aus dem Bild', pg.evaluate("()=>location.hash")=='#'+code0, pg.evaluate("()=>location.hash"))
    # PNG mit riesigem tEXt-Block (wie ComfyUI-Workflows) und der Angabe im XMP: wird gelesen
    gross=neu_png[:33]+(lambda d: len(d).to_bytes(4,'big')+b'tEXt'+d+zlib.crc32(b'tEXt'+d).to_bytes(4,'big'))(b'workflow\x00'+b'x'*200000)+neu_png[33:]
    pg=page('zeige.html')
    pg.set_input_files('#bild', files=[{'name':'comfy.png','mimeType':'image/png','buffer':gross}]); pg.wait_for_timeout(900)
    ok('PNG mit 200-KB-Textblock: Angabe aus dem XMP gelesen', pg.evaluate("()=>location.hash")=='#'+code0, pg.evaluate("()=>location.hash"))
    pg=page('index.html'); pg.locator('label:has(#p0)').click()
    gezaehlt=[]; pg.route('**/zaehle', lambda r: (gezaehlt.append(json.loads(r.request.post_data)), r.fulfill(status=204)))
    with pg.expect_download() as d, pg.expect_request('**/zaehle'):
        pg.set_input_files('#dateiRein', files=[{'name':'foto.jpg','mimeType':'image/jpeg','buffer':vorher['jpg']}])
    ok('Generator: Feld lädt das Bild mit Angabe herunter (foto-machart.jpg)', d.value.suggested_filename=='foto-machart.jpg' and not pg.errs, (d.value.suggested_filename, pg.errs))
    pg.wait_for_timeout(300)   # nur für „genau einmal“; die Zählung selbst ist oben schon abgewartet
    ok('Generator: Schreiben ins Bild zählt einmal als out=datei, art=jpeg', [(z.get('out'), z.get('art')) for z in gezaehlt]==[('datei', 'jpeg')], gezaehlt)
    gezaehlt.clear()
    # erst den Fehlerhinweis abwarten: so ist sicher, dass der catch-Zweig lief und nicht nur nichts passierte
    pg.set_input_files('#dateiRein', files=[{'name':'kaputt.jpg','mimeType':'image/jpeg','buffer':kaputt}])
    pg.wait_for_function("()=>document.getElementById('toast').textContent.includes('Metadaten dieses Bildes')", timeout=3000)
    pg.wait_for_timeout(300)
    ok('Generator: gescheitertes Schreiben zählt nicht', not gezaehlt, gezaehlt)
    res.append('statistik.html (lokal ohne Dienst, nur Skriptfehler)'); pg=page('statistik.html')
    ok('keine Skriptfehler', not [e for e in pg.errs if 'Failed to load resource' not in e], pg.errs)
    # Zahlen wie vom Dienst (server.stats), damit „Verwendet als“ gezeichnet wird
    stats={'n':40,'c':[[10,10,10,10]]*4,'k':[1,2,3,4,5],'p':[6,34],'lang':{'de':40},'kombi':[['1003-1',8]],
           'out':{'satz':20,'kurz':1,'link':6,'plakette':9,'qr':3,'datei':7,'mcp':2}, 'art':{'jpeg':5,'pdf':2}}
    ctx=b.new_context(locale='de-DE'); ctx.route('**/stats.json', lambda r: r.fulfill(json=stats)); pg=ctx.new_page()
    with pg.expect_response('**/wochen.json'):   # erst die (fehlende) wochen.json abwarten, sonst prüfte „ohne Stand“ nur „noch nicht geladen“
        pg.goto(BASE+'statistik.html')
    pg.wait_for_selector('#bars .bar')
    balken_note=pg.inner_text('#note')
    balken=pg.evaluate("()=>Object.fromEntries([...document.querySelectorAll('.bars .bar')].map(e=>[e.querySelector('span').textContent.trim(), e.querySelector('em').textContent]))")
    ok('Balken „In der Datei“ zeigt out.datei, Dateiarten nur mit Zählung', balken.get('In der Datei')=='7' and balken.get('QR')=='3' and balken.get('PDF')=='2' and 'MP3' not in balken, balken)
    # Stand aus wochen.json: Sonntag der letzten Woche, in der Sprache der Seite (Vikunja 1382)
    for loc, soll in [('de-DE', 'Stand: 13. Dezember 2026.'), ('en-US', 'As of December 13, 2026.')]:
        ctx=b.new_context(locale=loc); ctx.route('**/stats.json', lambda r: r.fulfill(json=stats))
        ctx.route('**/wochen.json', lambda r: r.fulfill(json={'2026-W49': 5, '2026-W50': 35})); pg=ctx.new_page(); pg.goto(BASE+'statistik.html')
        pg.wait_for_function("s=>document.getElementById('note').textContent.endsWith(s)", arg=soll, timeout=3000)
        ok(f'Stand {loc}: „{soll}“', pg.inner_text('#note').endswith(soll), pg.inner_text('#note'))
    ok('ohne wochen.json kein Stand', 'Stand' not in balken_note, balken_note)
    # Häufigste Angaben: Anzahl und Anteil an allen Angaben (8 von 40)
    top=pg.evaluate("()=>[...document.querySelectorAll('#top5 li em')].map(e=>e.textContent)")
    ok('Häufigste Angabe zeigt Anzahl und Anteil (8, 20 %)', len(top)==2 and top[0]=='8' and top[1].replace('\u00a0','')=='20%', top)   # Leerzeichen vor % je nach Sprache
    res.append('Widerspruch in einer Datei: der Code gilt (llms.txt), das eigene Feld vor der Beschreibung')
    A, Z, L = 'v1-a0333-d1-m0', 'v1-a3000-d0-m0', 'https://machar.at/zeige.html#'
    xmp = lambda t: ('<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description rdf:about="" '
                     'xmlns:machart="https://machar.at/ns/v1#"' + t + '</rdf:Description></rdf:RDF></x:xmpmeta>').encode()
    link_vorn = xmp(f'><machart:link>{L}{Z}</machart:link><machart:code>{A}</machart:code>')
    beschreibung = xmp(f' xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:description>{L}{Z}</dc:description><machart:code>{A}</machart:code>')
    attribute = xmp(f' machart:link="{L}{Z}" machart:code="{A}">')
    def jpeg(x):
        d = b'http://ns.adobe.com/xap/1.0/\0' + x
        return b'\xff\xd8\xff\xe1' + struct.pack('>H', len(d) + 2) + d + b'\xff\xd9'
    mp4 = lambda x: struct.pack('>I', 16) + b'ftypisom\0\0\0\0' + struct.pack('>I', 24 + len(x)) + b'uuid' + bytes.fromhex('be7acfcb97a942e89c71999491e3afac') + x
    def pdf(info, x, typ=b''):
        teile = [b'<< /Type /Catalog /Pages 2 0 R /Metadata 4 0 R >>', b'<< /Type /Pages /Kids [] /Count 0 >>', info.encode(),
                 b'<< /Type /Metadata /Subtype /XML %s/Length %d >>\nstream\n' % (typ, len(x)) + x + b'\nendstream']
        aus, ab = b'%PDF-1.4\n', []
        for i, t in enumerate(teile, 1): ab.append(len(aus)); aus += b'%d 0 obj\n' % i + t + b'\nendobj\n'
        return aus + b'xref\n0 5\n0000000000 65535 f \n' + b''.join(b'%010d 00000 n \n' % k for k in ab) + b'trailer\n<< /Size 5 /Root 1 0 R /Info 3 0 R >>\nstartxref\n%d\n%%%%EOF\n' % len(aus)
    info = f'<< /Machart ({L}{A}) >>'
    for name, daten in {'JPEG, Link vorn': jpeg(link_vorn), 'JPEG, Beschreibung vorn': jpeg(beschreibung), 'JPEG, Attribute': jpeg(attribute),
                        'MP4, Link vorn': mp4(link_vorn), 'MP4, Attribute': mp4(attribute), 'MP4, Beschreibung vorn': mp4(beschreibung),
                        'PDF, Info gegen Code im XMP': pdf(f'<< /Machart ({L}{Z}) >>', link_vorn), 'PDF, nur XMP': pdf('<< /Title (x) >>', link_vorn),
                        'PDF, Code-Feld unlesbar, Info gilt': pdf(info, xmp('><machart:code>v2-x</machart:code>')),
                        'PDF, Code-Feld unlesbar, Link gilt': pdf('<< /Title (x) >>', xmp(f'><machart:link>{L}{A}</machart:link><machart:code>kaputt</machart:code>')),
                        'MP4, Code-Feld unlesbar, Link gilt': mp4(xmp(f'><machart:link>{L}{A}</machart:link><machart:code>kaputt</machart:code>')),
                        'PDF, Info mit fremdem XMP': pdf(info, xmp('>')), 'PDF, Info mit unlesbarem XMP': pdf(info, b'kaputt', b'/Filter /FlateDecode ')}.items():
        pg = page('zeige.html'); pg.set_input_files('#bild', files=[{'name': 'f', 'mimeType': 'application/octet-stream', 'buffer': daten}]); pg.wait_for_timeout(500)
        ok(name, pg.evaluate('location.hash') == '#' + A, pg.evaluate('location.hash')); pg.context.close()
    pg = page('zeige.html')
    for name, alt in {'Link gegen Code': link_vorn, 'Attribute': attribute, 'Namensraum ohne #': link_vorn.replace(b'ns/v1#', b'ns/v1')}.items():
        r = pg.evaluate('([alt, link, code]) => { const x = MACHART_BILD.xmpMitAngabe(alt, code, link, null); return [MACHART_BILD.angabeAusXmp(x), x.split("<machart:code").length - 1]; }',
                        [alt.decode(), L + 'v1-a1111-d2-m1', 'v1-a1111-d2-m1'])
        ok(f'neu geschrieben, vorher {name}: nur die neue Angabe', r == [L + 'v1-a1111-d2-m1', 1], r)
    pg.context.close()
    b.close()
# Auch bei einem Absturz eine Ergebnisdatei schreiben: sonst läse man die alte für die neue
try:
    with sync_playwright() as p:
        lauf(p)
except Exception as e:
    res.append(f'FEHL  Abbruch: {type(e).__name__}: {(str(e).splitlines() or [''])[0]}')
open(OUT,'w').write('E2E 2026-12-18, lokal unter der CSP von csp-eigen (script-src \'self\'), Chromium (Playwright)\n\n'+'\n'.join(res)+'\n')
print('\n'.join(res))
sys.exit(1 if any(r.startswith('FEHL') for r in res) else 0)  # Absturz oder Fehlschlag: nicht still 0
