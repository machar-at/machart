# E2E der Erklärungsseite (zeige.html), der Plakette und des Farbschema-Knopfs, unter der CSP von csp-eigen.
# Aufruf: (cd web && python3 -m http.server 8765 --bind 127.0.0.1) & python3 -I e2e-zeige.py e2e-zeige-ergebnis.txt
# Braucht python-playwright und /usr/bin/chromium.
import base64
import re
import sys
import urllib.parse
import zlib
from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8765/'; OUT=sys.argv[1]
CSP="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
res=[]
def ok(name,cond,info=''): res.append(('OK  ' if cond else 'FEHL')+'  '+name+(' — '+str(info) if info and not cond else ''))
def lauf(p):
    b=p.chromium.launch(executable_path='/usr/bin/chromium')
    def page(url, w=1060, locale='de-DE'):
        ctx=b.new_context(locale=locale,viewport={'width':w,'height':900})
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
    ok('Kopf 0 · selbst … 3 · von KI', pg.locator('#angabe thead th').nth(0).inner_text().strip()=='0 · selbst' and pg.locator('#angabe thead th').nth(3).inner_text().strip()=='3 · von KI')
    ok('Hinweis Selbstauskunft da', 'Selbstauskunft' in pg.locator('.erkl').inner_text())
    sv=pg.locator('#badge > svg'); ok('Plakette 404 × 62', sv.get_attribute('width')=='404' and sv.get_attribute('height')=='62')
    # Text der Plakette ist Pfad (feste Schrift): erkennbar am transform="matrix(…)"
    ok('Feld KI: Skala oben (4 Kästchen, 0 und 3 darin), KI darunter', pg.evaluate("()=>{const a=document.querySelector('#badge > svg a');const t=[...a.querySelectorAll('[transform^=matrix]')];const r=[...a.querySelectorAll('rect')].slice(1);return r.length>=4 && t.length===3 && t[2].getBoundingClientRect().top>Math.max(...r.map(x=>x.getBoundingClientRect().bottom))}"))
    ok('Plakette: keine Schrift des Rechners (kein <text>)', pg.evaluate("()=>document.querySelectorAll('#badge svg text').length")==0)
    gap=pg.evaluate("()=>{const s=document.querySelector('#badge > svg');const l=[...s.querySelectorAll('line')].pop();const t=[...s.querySelectorAll('a')][5].querySelector('[transform^=matrix]');const k=s.getBoundingClientRect().width/+s.getAttribute('width');return (t.getBoundingClientRect().left-l.getBoundingClientRect().left)/k-(+l.getAttribute('stroke-width'))/2}")
    ok('Abstand „meins“ zum Strich ≥ 5', gap>=5, gap)
    pg.locator('#badge > svg a').nth(4).click(); pg.wait_for_timeout(300)
    ok('Klick auf Feld Schliff hebt lg-4 hervor', pg.evaluate("()=>document.querySelector('#lg-4').classList.contains('hl') && location.search=='?f=4'"))
    pg.select_option('#langSel','en'); pg.wait_for_timeout(300)
    ok('Sprache en: Kopf und Zeilen übersetzt', pg.locator('#lg-1 th').inner_text().startswith('Idea') and '3 · by AI' in pg.locator('#angabe thead').inner_text(), pg.locator('#angabe thead').inner_text())
    ok('Sprache en: Hervorhebung bleibt', pg.evaluate("()=>document.querySelector('#lg-4').classList.contains('hl')"))
    pg=page('zeige.html?f=2#v1-a1203-d15-m0')
    m=marks(pg); ok('Markierung a1203 m0', m==['lg-1:0100','lg-2:0010','lg-3:1000','lg-4:0001','lg-5:01'], m)
    ok('Feld aus Link (?f=2) hervorgehoben', pg.evaluate("()=>document.querySelector('#lg-2').classList.contains('hl')"))
    ok('Unterpunkt Übersetzung unter Schliff', pg.locator('#lg-4 th small:not(.st)').inner_text()=='Übersetzung')
    ok('Screenreader: gewählte Zelle sagt die Stufe', pg.locator('#lg-3 td.on .sr').inner_text()=='Inhalt: selbst' and pg.locator('#lg-3 td.off .sr').count()==0, pg.locator('#lg-3 td.on .sr').all_inner_texts())
    ok('Screenreader: Sicht-Zeile nur am Zeilenkopf', pg.evaluate("()=>[...document.querySelectorAll('#lg-5 td')].every(t=>t.getAttribute('headers')==='lg-5h')") and pg.locator('#lg-5 td.on .sr').inner_text()=='Ungeprüft übernommen.')
    ok('Screenreader: Tabelle sagt je Zeile nur die gewählte Angabe', pg.evaluate("()=>[...document.querySelectorAll('#angabe tbody tr')].map(r=>{const c=r.cloneNode(true);c.querySelectorAll('[aria-hidden]').forEach(e=>e.remove());return c.textContent.trim().replace(/\\s+/g,' ')}).join(' | ')")=='IdeeIdee: mit KI besprochen | RechercheRecherche: gemeinsam mit KI | InhaltInhalt: selbst | SchliffÜbersetzungSchliff: von KI | Spricht für mich?Ungeprüft übernommen.', pg.evaluate("()=>[...document.querySelectorAll('#angabe tbody tr')].map(r=>{const c=r.cloneNode(true);c.querySelectorAll('[aria-hidden]').forEach(e=>e.remove());return c.textContent.trim().replace(/\\s+/g,' ')}).join(' | ')"))
    ok('Hervorhebung nicht blass (Zellhintergrund voll)', pg.evaluate("()=>[...document.querySelectorAll('#lg-2 td')].every(t=>getComputedStyle(t).opacity==='1')"))
    pg.locator('#badge > svg a').nth(0).click(); pg.wait_for_timeout(300)
    ok('Klick auf Feld KI hebt Erklärsatz hervor', pg.evaluate("()=>document.querySelector('#lg-0').classList.contains('hl')"))
    ok('breit: Stufe am Zeilenkopf nur für Screenreader, Unterpunkt sichtbar', pg.locator('#lg-4 th small.st').bounding_box()['width']<=1 and pg.locator('#lg-4 th small:not(.st)').is_visible())
    pg=page('zeige.html#kaputt'); ok('kaputter Hash: keine gültige Angabe', pg.locator('#none').is_visible() and not pg.locator('#ok').is_visible())
    pg=page('zeige.html#v1-a0333-d1-m1', w=390)
    ok('Handy: Tabelle passt in die Breite', pg.evaluate("()=>{const t=document.querySelector('#angabe');return t.scrollWidth<=t.clientWidth}"))
    ok('Handy: Stufentexte für Screenreader da', 'selbst' in pg.locator('#angabe thead').text_content())
    ok('Handy: gewählte Stufe am Zeilenkopf sichtbar', pg.locator('#lg-2 th small.st').is_visible() and pg.locator('#lg-2 th small.st').inner_text()=='3 · von KI')
    ok('Handy: Text „meins/ungeprüft“ sichtbar', pg.locator('#lg-5 td.on .rt').is_visible())
    for u in ['index.html']:
        res.append(u); pg=page(u); ok('Plakette rendert, keine Fehler', pg.locator('svg.machart-plakette').count()>0 and not pg.errs, pg.errs)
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
    res.append('statistik.html (lokal ohne Dienst, nur Skriptfehler)'); pg=page('statistik.html')
    ok('keine Skriptfehler', not [e for e in pg.errs if 'Failed to load resource' not in e], pg.errs)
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
