# E2E der Erklärungsseite (zeige.html) und der Plakette, unter der CSP von csp-eigen.
# Aufruf: (cd web && python3 -m http.server 8765 --bind 127.0.0.1) & python3 -I e2e-zeige.py e2e-zeige-ergebnis.txt
# Braucht python-playwright und /usr/bin/chromium.
import re
import sys
from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8765/'; OUT=sys.argv[1]
CSP="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
res=[]
def ok(name,cond,info=''): res.append(('OK  ' if cond else 'FEHL')+'  '+name+(' — '+str(info) if info and not cond else ''))
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/chromium')
    def page(url, w=1060, locale='de-DE'):
        ctx=b.new_context(locale=locale,viewport={'width':w,'height':900})
        ctx.route('**/*', lambda r: r.fulfill(response=r.fetch(), headers={**r.fetch().headers,'content-security-policy':CSP}) if r.request.resource_type=='document' else r.continue_())
        pg=ctx.new_page(); pg.errs=[]
        pg.on('pageerror',lambda e:pg.errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and pg.errs.append(m.text))
        pg.goto(BASE+url); pg.wait_for_timeout(600); return pg
    marks=lambda pg: pg.evaluate("()=>[...document.querySelectorAll('#angabe tbody tr')].map(r=>r.id+':'+[...r.querySelectorAll('td')].map(t=>t.classList.contains('on')?1:0).join(''))")
    res.append('zeige.html')
    pg=page('zeige.html#v3-c0333-k1-p1')
    ok('keine Fehler unter CSP', not pg.errs, pg.errs)
    m=marks(pg); ok('Markierung c0333 p1', m==['lg-1:1000','lg-2:0001','lg-3:0001','lg-4:0001','lg-5:10'], m)
    ok('Unterpunkt „Text“ unter Inhalt', pg.locator('#lg-3 th small:not(.st)').inner_text()=='Text')
    ok('Kopf 0 · selbst … 3 · von KI', pg.locator('#angabe thead th').nth(0).inner_text().strip()=='0 · selbst' and pg.locator('#angabe thead th').nth(3).inner_text().strip()=='3 · von KI')
    ok('Hinweis Selbstauskunft da', 'Selbstauskunft' in pg.locator('.erkl').inner_text())
    sv=pg.locator('#badge > svg'); ok('Plakette 404 × 62', sv.get_attribute('width')=='404' and sv.get_attribute('height')=='62')
    ok('Feld KI: Skala oben (4 Kästchen, 0 und 3 darin), KI darunter', pg.evaluate("()=>{const a=document.querySelector('#badge > svg a');const t=[...a.querySelectorAll('text')];return a.querySelectorAll('rect').length-1>=4 && t.map(x=>x.textContent).join(',')+'|'+(t[2].getBBox().y>Math.max(...[...a.querySelectorAll('rect')].slice(1).map(r=>r.getBBox().y+r.getBBox().height)))}")=='0,3,KI|true')
    gap=pg.evaluate("()=>{const s=document.querySelector('#badge > svg');const l=[...s.querySelectorAll('line')].pop();const t=[...s.querySelectorAll('a')][5].querySelector('text');return t.getBBox().x-(+l.getAttribute('x1'))}")
    ok('Abstand „meins“ zum Strich ≥ 5', gap>=5, gap)
    pg.locator('#badge > svg a').nth(4).click(); pg.wait_for_timeout(300)
    ok('Klick auf Feld Schliff hebt lg-4 hervor', pg.evaluate("()=>document.querySelector('#lg-4').classList.contains('hl') && location.hash.endsWith('-f4')"))
    pg.select_option('#langSel','en'); pg.wait_for_timeout(300)
    ok('Sprache en: Kopf und Zeilen übersetzt', pg.locator('#lg-1 th').inner_text().startswith('Idea') and '3 · by AI' in pg.locator('#angabe thead').inner_text(), pg.locator('#angabe thead').inner_text())
    ok('Sprache en: Hervorhebung bleibt', pg.evaluate("()=>document.querySelector('#lg-4').classList.contains('hl')"))
    pg=page('zeige.html#v3-c1203-k15-p0-f2')
    m=marks(pg); ok('Markierung c1203 p0', m==['lg-1:0100','lg-2:0010','lg-3:1000','lg-4:0001','lg-5:01'], m)
    ok('Feld aus Link (-f2) hervorgehoben', pg.evaluate("()=>document.querySelector('#lg-2').classList.contains('hl')"))
    ok('Unterpunkt Übersetzung unter Schliff', pg.locator('#lg-4 th small:not(.st)').inner_text()=='Übersetzung')
    ok('Screenreader: gewählte Zelle sagt die Stufe', pg.locator('#lg-3 td.on .sr').inner_text()=='Inhalt: selbst' and pg.locator('#lg-3 td.off .sr').count()==0, pg.locator('#lg-3 td.on .sr').all_inner_texts())
    ok('Screenreader: Sicht-Zeile nur am Zeilenkopf', pg.evaluate("()=>[...document.querySelectorAll('#lg-5 td')].every(t=>t.getAttribute('headers')==='lg-5h')") and pg.locator('#lg-5 td.on .sr').inner_text()=='Ungeprüft übernommen.')
    ok('Screenreader: Tabelle sagt je Zeile nur die gewählte Angabe', pg.evaluate("()=>[...document.querySelectorAll('#angabe tbody tr')].map(r=>{const c=r.cloneNode(true);c.querySelectorAll('[aria-hidden]').forEach(e=>e.remove());return c.textContent.trim().replace(/\\s+/g,' ')}).join(' | ')")=='IdeeIdee: mit KI besprochen | RechercheRecherche: gemeinsam mit KI | InhaltInhalt: selbst | SchliffÜbersetzungSchliff: von KI | Spricht für mich?Ungeprüft übernommen.', pg.evaluate("()=>[...document.querySelectorAll('#angabe tbody tr')].map(r=>{const c=r.cloneNode(true);c.querySelectorAll('[aria-hidden]').forEach(e=>e.remove());return c.textContent.trim().replace(/\\s+/g,' ')}).join(' | ')"))
    ok('Hervorhebung nicht blass (Zellhintergrund voll)', pg.evaluate("()=>[...document.querySelectorAll('#lg-2 td')].every(t=>getComputedStyle(t).opacity==='1')"))
    pg.locator('#badge > svg a').nth(0).click(); pg.wait_for_timeout(300)
    ok('Klick auf Feld KI hebt Erklärsatz hervor', pg.evaluate("()=>document.querySelector('#lg-0').classList.contains('hl')"))
    ok('breit: Stufe am Zeilenkopf nur für Screenreader, Unterpunkt sichtbar', pg.locator('#lg-4 th small.st').bounding_box()['width']<=1 and pg.locator('#lg-4 th small:not(.st)').is_visible())
    pg=page('zeige.html#kaputt'); ok('kaputter Hash: keine gültige Angabe', pg.locator('#none').is_visible() and not pg.locator('#ok').is_visible())
    pg=page('zeige.html#v3-c0333-k1-p1', w=390)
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
    datei = d.value; inhalt = open(datei.path(), encoding='utf-8').read()
    ok('SVG-Datei: Name mit Code', re.fullmatch(r'machart-v3-c[0-3]{4}-k[0-9a-f]{1,2}-p1\.svg', datei.suggested_filename) is not None, datei.suggested_filename)
    ok('SVG-Datei: gültiges SVG, 404 × 62, ohne Links', inhalt.startswith('<?xml') and 'width="404" height="62"' in inhalt and '<a ' not in inhalt, inhalt[:120])
    ok('SVG-Datei: Knopf in allen Sprachen beschriftet', all(pg.evaluate(f"()=>{{document.querySelector('#langSel').value='{k}';document.querySelector('#langSel').dispatchEvent(new Event('change'));return document.querySelector('#cpSvg').textContent.length>0}}") for k in ['de','en','fr','it','es','pt','nl','pl']))
    res.append('statistik.html (lokal ohne Dienst, nur Skriptfehler)'); pg=page('statistik.html')
    ok('keine Skriptfehler', not [e for e in pg.errs if 'Failed to load resource' not in e], pg.errs)
    b.close()
open(OUT,'w').write('E2E 2026-12-18, lokal unter der CSP von csp-eigen (script-src \'self\'), Chromium (Playwright)\n\n'+'\n'.join(res)+'\n')
print('\n'.join(res))
