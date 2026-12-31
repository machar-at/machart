{
const {T, $, esc, L, subsOf, decode, encode, lesen, fieldOf, shapeIcon, respIcon, badge, onLang} = KIH;

// Angabe und Legende in einem: je Bereich alle vier Stufen, die gewählte markiert, die übrigen blass.
// Zeilen-IDs lg-1 … lg-5 passen zu den Feldern der Plakette (?f=1 … ?f=5), lg-0 ist der Erklärsatz.
// Nur die gewählte Zelle trägt Text für Screenreader (alles Sichtbare ist aria-hidden); die gewählte Stufe steht zusätzlich klein am
// Zeilenkopf (schmale Schirme zeigen in den Spaltenköpfen nur die Ziffern).
function table(st){
  const l = L(), cell = (on, icon, say, text) =>
    `<td class="${on ? 'on' : 'off'}"><span aria-hidden="true">${icon}${text ? ` <span class="rt">${esc(text)}</span>` : ''}</span>${on ? `<span class="sr">${esc(say)}</span>` : ''}</td>`;
  return `<table class="angabe"><thead><tr><td></td>${l.lv.map((v,j)=>`<th scope="col">${j} <span class="lvt">${esc(v)}</span></th>`).join('')}</tr></thead><tbody>` +
    l.cats.map((c,i)=>{
      const v = st.c[i], subs = subsOf(st, i, l).join(', ');
      return `<tr id="lg-${i+1}"><th scope="row">${esc(c)}<small class="st" aria-hidden="true">${esc(v + ' · ' + l.lv[v])}</small>${subs ? `<small>${esc(subs)}</small>` : ''}</th>` +
        l.lv.map((s,j)=>cell(v === j, shapeIcon(i, j), c + l.colon + s)).join('') + '</tr>';
    }).join('') +
    // eigene Tabelle: sonst liest TalkBack hier die Spaltenköpfe der Stufen mit („Spricht für mich. 0 selbst“)
    '</tbody></table><table class="angabe"><tbody>' +
    `<tr id="lg-5"><th scope="row" id="lg-5h">${esc(l.respH)}</th>` +
    [1,0].map(p=>cell(st.p === p, respIcon(p), p ? l.ok : l.notOk, l.resp[p])).join('') +
    '</tr></tbody></table>';
}
function highlight(scroll){
  document.querySelectorAll('.hl').forEach(e=>e.classList.remove('hl'));
  const f = fieldOf(location.search), e = f !== null && $('lg-' + f);
  if (e){ e.classList.add('hl'); if (scroll) e.scrollIntoView({block:'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'}); }
}
// #lesen=<Satz oder Kurzform>: kommt vom Lesezeichen „Machart finden“; gelesen wird hier im Browser
// (app.js lesen), nichts geht an den Server. Mit Code: auf die normale Adresse; Kurzform ohne Code:
// Stufen und eigene Sicht zeigen, mit dem Hinweis, dass Unterpunkte fehlen.
function draw(scroll){
  // Satzzeichen am Ende gehören nicht zum Code: Mail- und Chatprogramme nehmen sie oft mit in den Link
  let seen = decode(location.hash.replace(/^(#v1-\w+-\w+-m[01])[^0-9a-z].*$/i, '$1')), teil = null;
  if (!seen && location.hash.startsWith('#lesen=')){
    let t = '';
    try { t = decodeURIComponent(location.hash.slice('#lesen='.length)); } catch {}
    const r = t.length <= 400 ? lesen(t) : null;
    if (r && r.st){ seen = r.st; history.replaceState(null, '', location.pathname + location.search + '#' + encode(seen)); }
    else if (r) teil = {c: r.stufen, k: 0, p: r.p};
  }
  const st = seen || teil;
  $('ok').hidden = !st; $('none').hidden = !!st; $('teil').hidden = !teil;
  document.title = 'Machart · ' + (st ? L().zeigeT : L().noData);   // auch nach hashchange (fill() läuft nur bei Sprache)
  if (!st) return;
  $('badge').innerHTML = badge(st, undefined, seen ? {href: '#' + encode(seen)} : {});
  $('angabe').innerHTML = table(st);
  highlight(scroll);
}

// Datei prüfen: nur im Browser, nichts wird hochgeladen (Vikunja 1396, 1380, 1393). Dokumente (ZIP: Office,
// OpenDocument): die Eigenschaft „Machart“ mit dem Link (dokument.js, erst dann geladen). Bilder: zuerst
// machart:code im XMP eines eigenen Bildes (JPEG oder PNG, Generator). Sonst die Plakette (bis 2 MB, kein
// JPEG). PNG: erst der Code im tEXt-Block „Machart“, sonst die Pixel einer unveränderten Datei (pixelLesen,
// ohne Unterpunkte). SVG: ein Code darin (Einbettcode), sonst der Satz im <title> (mit Unterpunkten).
// Ergebnis als Adresse dieser Seite.
const {pngText, bildDaten, pixelLesen, xmpLesen, angabeAusXmp, CODE_IM, codeIn, dokument} = MACHART_BILD;
// Zuerst die eigenen Stellen; bei Fotos ohne Treffer zuletzt Link oder Code in Beschreibung, Kommentar, Bildunterschrift
// (dokument.js, erst dann geladen: das übliche Prüfen der Plakette braucht es nicht)
async function bildLesen(datei){
  const eigen = await bildLesenEigen(datei);
  if (eigen) return eigen;
  const k = new Uint8Array(await datei.slice(0, 2).arrayBuffer());
  if (!((k[0] === 0xff && k[1] === 0xd8) || (k[0] === 0x89 && k[1] === 0x50))) return null;
  return ausWert(await (await dokument()).bildText(datei));
}
// Code in einem gelesenen Wert (Link, Text) → Adresse dieser Seite; oder null
function ausWert(w){ const st = decode(codeIn(w)); return st ? encode(st) : null; }
async function bildLesenEigen(datei){
  // Dokumente (ZIP, PDF), MP3 mit ID3-Tag, MP4, WebM/MKV, jede Größe: dokument.js liest nur, was es braucht
  const k = new Uint8Array(await datei.slice(0, 8).arrayBuffer());
  if (k[0] === 0xff && (k[1] & 0xe6) === 0xe2) return null;   // MP3 ohne Tag: keine Angabe möglich
  const zip = k[0] === 0x50 && k[1] === 0x4b, pdf = String.fromCharCode(...k.subarray(0, 5)) === '%PDF-', id3 = k[0] === 0x49 && k[1] === 0x44 && k[2] === 0x33;
  const mp4 = String.fromCharCode(...k.subarray(4, 8)) === 'ftyp', mkv = k[0] === 0x1a && k[1] === 0x45 && k[2] === 0xdf && k[3] === 0xa3;
  if (zip || pdf || id3 || mp4 || mkv){
    return ausWert(await (await dokument()).lesen(datei));
  }
  if (datei.size > 50e6) return null;   // Fotos mit Angabe im XMP sind oft groß; gelesen wird nur lokal
  const puffer = await datei.arrayBuffer();
  // eigenes Bild mit der Angabe im XMP (Generator: „in ein eigenes Bild schreiben“), JPEG oder PNG; zuerst,
  // denn große Fotos und KI-PNGs mit riesigen Textblöcken kommen nur hier weiter
  const xmp = await xmpLesen(puffer).catch(() => null), ausXmp = xmp && ausWert(angabeAusXmp(xmp) || xmp);
  if (ausXmp) return ausXmp;
  // Plakette (PNG-Text, Pixel) und SVG: kleine Dateien; ein großes Bild voll zu dekodieren kostete zu viel Speicher
  if (datei.size > 2e6 || (k[0] === 0xff && k[1] === 0xd8)) return null;
  const bloecke = pngText(puffer);   // null: keine PNG-Datei
  let r = null;
  if (bloecke){
    const st = bloecke.Machart && decode(bloecke.Machart);
    if (st) return encode(st);
    const px = pixelLesen(await bildDaten(datei));
    r = px && lesen(KIH.short({c: px.stufen, k: 0, p: px.p}));   // wie eine Kurzform: Stufen und Sicht
  } else {
    const svg = new TextDecoder().decode(puffer);
    r = CODE_IM.test(svg) ? lesen(svg) : null;
    if (!r){
      const t = new DOMParser().parseFromString(svg, 'image/svg+xml').querySelector('title');
      r = t && lesen(t.textContent);
    }
  }
  if (!r) return null;
  return r.st ? encode(r.st) : 'lesen=' + encodeURIComponent(KIH.short({c: r.stufen, k: 0, p: r.p}));
}
// Chrome auf Android: ohne Nachfrage nach der Kamera (Begründung in hinweis.js)
if (/Android(?!.*; wv\)).*Chrome\//.test(navigator.userAgent)) $('bild').accept = 'application/octet-stream';
$('bild').addEventListener('change', async e => {
  const datei = e.target.files[0];
  $('bildNein').textContent = '';
  if (!datei) return;
  let ziel = null;
  try { ziel = await bildLesen(datei); } catch (x) { console.warn('Bild lesen:', x); }
  e.target.value = '';
  // gleich zeichnen (hashchange kommt erst später) und das Ergebnis ansagen: Fokus auf seine Überschrift
  // ohne hashchange (sonst scrollte draw(true) danach noch zu einem alten ?f=-Feld); ?f gehört zur vorigen Angabe
  if (ziel){ history.replaceState(null, '', location.pathname + '#' + ziel); draw(false); const h = $('ok').querySelector('h1'); h.scrollIntoView({block: 'start'}); h.focus(); }
  else $('bildNein').textContent = L().imgNone;
});

// Lesezeichen „Machart finden“: läuft auf fremden Seiten. Sucht dort nur im Browser (Meta-Tag, Links auf
// machar.at, Codes und Kurzformen im Text, Zeilen „Machart: …“) und zeigt einen Kasten mit Links auf diese
// Seite; Satz und Kurzform gehen als #lesen=… mit, also nie an einen Server. Shadow-DOM und Stile über
// CSSOM: fremdes CSS stört nicht, und eine strenge Content-Security-Policy erlaubt beides.
function finder(S, B){
  // S.kurz: Muster der Kurzform bis zum Wort meins/ungeprüft (alle Sprachen); S.enden: Schlusssätze aller Sprachen.
  // „Machart:“ ist auch ein gewöhnliches Wort (Machart: Slim Fit): eine Zeile zählt nur, wenn sie auf einen Schlusssatz endet.
  const R = /(?<![0-9a-z])v1-a[0-3]{4}-d[0-9a-f]{1,2}-m[01](?![0-9a-z])/gi, K = new RegExp(S.kurz, 'gu');
  const gef = new Map(), dazu = (zeige, ziel) => { if (!gef.has(ziel)) gef.set(ziel, zeige.trim().slice(0, 90)); };
  // In SVG (eingebettete Plakette) ist a.href kein Text, sondern ein SVGAnimatedString
  const url = a => typeof a.href === 'string' ? a.href : new URL(a.getAttribute('href') || '', location.href).href;
  const links = [...document.querySelectorAll('a[href]')].filter(a => /machar\.at/.test(url(a)));
  const linkTexte = links.map(a => a.textContent.replace(/\s+/g, ' ').trim()).filter(Boolean);
  const quellen = [...document.querySelectorAll('meta[name="machart" i]')].map(m => m.content)
    .concat(links.map(url), document.body ? document.body.innerText : '');
  for (const q of quellen){
    for (const m of q.matchAll(R)) dazu(m[0], B + m[0].toLowerCase());
    for (const m of q.matchAll(K)) dazu(m[0], B + 'lesen=' + encodeURIComponent(m[0]));
    for (const roh of q.split('\n')){
      const z = roh.replace(/\s+/g, ' ').trim();
      if (!/^machart:/i.test(z) || z.match(R) || linkTexte.includes(z)) continue;   // genau ein Linktext: kommt schon über den Link
      const ende = S.enden.map(e => z.indexOf(e) < 0 ? -1 : z.indexOf(e) + e.length).filter(i => i > 0);
      if (ende.length) dazu(z.slice(0, Math.min(...ende)), B + 'lesen=' + encodeURIComponent(z.slice(0, Math.min(...ende, 400))));
    }
  }
  const alt = document.getElementById('machart-finder'); if (alt) alt.remove();
  const host = document.createElement('div'), root = host.attachShadow({mode: 'open'}), box = document.createElement('div'), el = (t, txt) => { const e = document.createElement(t); if (txt) e.textContent = txt; return e; };
  host.id = 'machart-finder';
  Object.assign(host.style, {position: 'fixed', top: '12px', right: '12px', zIndex: '2147483647'});
  Object.assign(box.style, {font: '15px/1.45 system-ui,sans-serif', background: '#fff', color: '#000', border: '2px solid #000', borderRadius: '8px', padding: '12px 14px', maxWidth: '380px', boxShadow: '0 4px 16px rgba(0,0,0,.25)'});
  box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', S.title);
  box.append(el('strong', S.title));
  if (!gef.size) box.append(el('p', S.none));
  else {
    const ul = el('ul'); Object.assign(ul.style, {margin: '8px 0', paddingLeft: '18px'});
    for (const [ziel, zeige] of gef){
      const li = el('li'), a = el('a', S.open); a.href = ziel; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.style.color = '#00f';
      li.append(el('span', zeige + ' '), a); ul.append(li);
    }
    box.append(ul);
  }
  const vorher = document.activeElement, weg = () => { host.remove(); if (vorher && vorher.focus) vorher.focus(); };
  const zu = el('button', S.close); zu.onclick = weg;
  box.addEventListener('keydown', e => { if (e.key === 'Escape') weg(); });
  box.append(zu); root.append(box); (document.body || document.documentElement).append(host); zu.focus();
}
function finderLink(){
  const l = L(), W = Object.values(T), reEsc = t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const S = {title: l.bmTitle, none: l.bmNone, open: l.bmOpen, close: l.bmClose,
    kurz: '\\S+ ■[0-3] ▲[0-3] ◆[0-3] ●[0-3] · (?:' + W.flatMap(w => w.resp).map(reEsc).join('|') + ')(?![\\p{L}\\p{N}_])',
    enden: W.flatMap(w => [w.ok, w.notOk]).map(e => e.replace(/\s+/g, ' '))};
  const B = location.origin + location.pathname.replace(/[^/]*$/, '') + 'zeige.html#';
  $('bm').href = 'javascript:' + encodeURIComponent(`(${finder})(${JSON.stringify(S)},${JSON.stringify(B)})`);
}
// Hier auf der Seite tut das Lesezeichen nichts (unsere CSP verbietet javascript:-Links): nur ziehen
$('bm').addEventListener('click', e => e.preventDefault());
// Klick auf ein Feld: Legendenzeile hervorheben, Adresse merkt sich das Feld
$('badge').addEventListener('click', e=>{
  const a = e.target.closest('a'); if (!a) return;
  e.preventDefault(); history.replaceState(null, '', a.getAttribute('href')); highlight(true);
});
addEventListener('hashchange', ()=>draw(true));
draw(true); finderLink(); onLang(()=>{ draw(false); finderLink(); });
}
