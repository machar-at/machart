// Alte Links (Angabe auf der Hauptseite) auf die Erklärungsseite umlenken
if (/^#v1-/.test(location.hash)) location.replace('zeige.html' + location.hash);

// Hauptseite: Auswahl je Bereich, Satz, Plakette, QR, Kopieren, Zählen
{
const {CFG, showUrl, $, esc, store, L, lang, onLang, SUB_CAT, clean, sentence, short, encode, decode, fieldOf, shapeIcon, badge} = KIH;

// Beispiel: Idee besprochen, Schliff von KI, darunter Übersetzung. „Spricht für mich“ bewusst ohne Voreinstellung.
let st = {c:[1,0,0,3], k:(1<<4), p:null};
// Alles selbst (c0000): die Frage „Spricht für mich?“ entfällt, clean() setzt p1
const allesSelbst = s => s.c.every(v=>!v);
const link = () => st.p === null ? '' : showUrl(st);

// QR mit fester Größe (sonst raten Browser beim PNG die Maße) und voller Ruhezone von 4 Modulen (margin zählt in Pixeln)
function qrSvg(text){
  if (!text || typeof qrcode !== 'function') return '';
  const q = qrcode(0,'M'); q.addData(text); q.make();
  return q.createSvgTag({cellSize:8, margin:32});
}

const {pngBlob, pngMitText, quellTyp, angabeInBild, dokument} = MACHART_BILD;   // web/bild.js
// Datei herunterladen (SVG- und PNG-Datei)
function herunterladen(blob, name){
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = name; a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href), 5000);
}
function speichern(blob, name, out = 'plakette'){ herunterladen(blob, name); toast(L().downloaded); count(out); }
const dataUrl = b => new Promise((res, rej)=>{ const f = new FileReader(); f.onload = () => res(f.result); f.onerror = () => rej(f.error); f.readAsDataURL(b); });

let tt;
// Erst leeren, dann im nächsten Bild setzen: sonst sagt die Live-Region denselben Text („Kopiert.“) kein zweites Mal an
function toast(t){ $('toast').textContent = ''; clearTimeout(tt); requestAnimationFrame(()=>{ $('toast').textContent = t; }); tt = setTimeout(()=>$('toast').textContent='', 3000); }
const weich = () => matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';   // Bewegung nur, wenn erwünscht
// Eingabefeld samt seiner Frage in die Mitte holen und fokussieren
function focusField(e){
  e.closest('fieldset,.cat').scrollIntoView({block:'center', behavior: weich()});
  e.focus({preventScroll:true});
}
// Erst kopieren, wenn „spricht für mich“ gewählt ist
function needChoice(){
  if (st.p !== null) return false;
  toast(L().choose); focusField($('p0'));
  return true;
}
// Ging das Kopieren nicht: Text markiert in einem Feld zeigen, damit man ihn selbst kopieren kann
function showForCopy(text){
  $('copyBox').hidden = false;
  const t = $('copyText'); t.value = text; t.focus(); t.select();
}
async function copyText(text, out){
  if (needChoice()) return;
  $('copyBox').hidden = true;
  try{ await navigator.clipboard.writeText(text); toast(L().copied); count(out); }
  catch(e){ console.warn('Kopieren:', e); showForCopy(text); }
}
// Bild kopieren: PNG und zugleich HTML (verlinktes Bild mit Alternativtext und Tooltip).
// Geht das nicht, wird das PNG als Datei gespeichert, nie still SVG-Code kopiert.
async function copyImage(svg, out, withHtml){
  if (needChoice()) return;
  if (!svg){ toast(L().qrMissing); return; }
  $('copyBox').hidden = true;
  const png = pngBlob(svg);
  try{
    const items = {'image/png': png};
    if (withHtml){
      const alt = esc(sentence(st));   // der Satz nennt die Unterpunkte schon
      items['text/html'] = png.then(dataUrl).then(u => new Blob([`<a href="${esc(link())}"><img src="${u}" width="404" height="62" alt="${alt}" title="${alt}"></a>`], {type:'text/html'}));
    }
    await navigator.clipboard.write([new ClipboardItem(items)]);
    toast(L().copied); count(out);
  }catch(e){
    console.warn('Bild kopieren:', e);
    // die Plakette wie beim Knopf „PNG-Datei“: Code im Namen und im tEXt-Block
    try{ speichern(out === 'plakette' ? await pngMitText(await png, 'Machart', encode(st)) : await png,
                   'machart-' + (out === 'plakette' ? encode(st) : out) + '.png', out); }
    catch(x){ console.warn('Bild speichern:', x); toast(L().fail); }
  }
}
// Zählen: nur beim Kopieren, Teilen oder Speichern, nur die Auswahl
function count(out, art){   // art: Dateiart bei out=datei (jpeg, pdf, …)
  if (!CFG.STATS_URL) return;
  const t = clean(st);
  const body = JSON.stringify({v:3, c:t.c, k:t.k, p:t.p, lang:lang(), out, ...(art && {art})});
  if (!navigator.sendBeacon || !navigator.sendBeacon(CFG.STATS_URL, new Blob([body], {type:'text/plain'}))) console.debug('Zählen nicht eingereiht');
}

// Name am Feld selbst, der sichtbare Text daneben verborgen: sonst hält TalkBack an jedem Feld zweimal
const wahl = (attr, an, name, inhalt = esc(name)) => `<label><input ${attr}${an ? ' checked' : ''} aria-label="${esc(name)}"><span aria-hidden="true">${inhalt}</span></label>`;
function form(){
  const l = L();
  const kopf = `<div class="kopf" aria-hidden="true"><span></span>${l.lv.map(v=>`<span>${esc(v)}</span>`).join('')}</div>`;
  $('cats').innerHTML = kopf + l.cats.map((c,i)=>`<div class="cat" role="group" aria-labelledby="cat${i}"><div class="name" id="cat${i}"><b>${esc(c)}</b> <small>${esc(l.hints[i])}</small></div>`+
    `<div class="chips">${l.lv.map((v,j)=>wahl(`type="radio" name="c${i}" id="c${i}-${j}" value="${j}"`, st.c[i]===j, v, shapeIcon(i,j))).join('')}</div>`+
    (SUB_CAT.includes(i) ? `<div class="subs" id="subs${i}"${st.c[i]?'':' hidden'}><span class="small">${esc(l.subH)}</span><span class="chips">`+
    SUB_CAT.map((cat,j)=>cat===i ? wahl(`type="checkbox" id="k${j}"`, st.k>>j&1, l.subs[j]) : '').join('')+
    `</span></div>` : '') + `</div>`).join('');
  $('checked').innerHTML = [l.yes, l.partly].map((t,i)=>wahl(`type="radio" name="p" id="p${i}" value="${1-i}"`, st.p===1-i && !allesSelbst(st), t)).join('');
}
function render(){
  st.c.forEach((v,i)=>{ const e = $('subs'+i); if (e) e.hidden = !v; });
  $('fsCheck').hidden = allesSelbst(st);
  $('sentence').textContent = sentence(st);
  $('badge').innerHTML = badge(st, undefined, {href: '#form'});
  $('pend').hidden = st.p !== null;
  // Solange offen, beschreibt der Hinweis die Frage: der Fokus springt dorthin, und die Ansage kommt mit
  if (st.p === null) $('fsCheck').setAttribute('aria-describedby', 'pend'); else $('fsCheck').removeAttribute('aria-describedby');
  if (st.p !== null) store('kih3', JSON.stringify(clean(st)));
}
function read(){
  st.c = [0,1,2,3].map(i=>+document.querySelector(`input[name=c${i}]:checked`).value);
  st.k = SUB_CAT.reduce((m,_,j)=>m | ($('k'+j).checked ? 1<<j : 0), 0);
  // Alles selbst: p1, die Wahl darüber bleibt für später stehen
  const pe = document.querySelector('input[name=p]:checked');
  if (allesSelbst(st)) st.p = 1; else st.p = pe ? +pe.value : null;
  render();
}

// Klick auf ein Feld der eigenen Plakette: zur passenden Frage springen (Feld 0, das Kürzel: zur ersten)
$('badge').addEventListener('click', e=>{
  const a = e.target.closest('a'); if (!a) return;
  e.preventDefault();
  const f = fieldOf(a.getAttribute('href'));
  if (f === 0) focusField($(`c0-${st.c[0]}`));
  else if (f >= 1 && f <= 4) focusField($(`c${f-1}-${st.c[f-1]}`));
  else if (f === 5) focusField(allesSelbst(st) ? $(`c0-${st.c[0]}`) : $(st.p === null ? 'p0' : 'p' + (1 - st.p)));   // alles selbst: keine Frage, also zur ersten
});

// Start: zuletzt gewählte Bereiche; „spricht für mich“ wird jedes Mal neu gewählt
const saved = (()=>{ try{ return decode('#' + encode(JSON.parse(store('kih3')))); }catch(e){ return null; } })();
// alles selbst: keine Frage, p1 gilt (clean()); sonst wird neu gewählt, sonst sperrte „Noch offen“ das Kopieren
if (saved) st = Object.assign(saved, {p: allesSelbst(saved) ? 1 : null});
const COPY = ['cpBadge','cpSentence','cpShort','cpLink','cpMd','cpTrailer','cpEmbed','cpQr','cpSvg','cpPng'];   // Reihenfolge wie l.as
function draw(){
  const l = L();
  COPY.forEach((id,i)=>$(id).textContent = l.as[i]);
  form(); render();
}
draw(); onLang(draw);
// Auf schmalen Seiten liegt das Ergebnis weit unter den Fragen: nach der letzten Frage dorthin, wenn es nicht zu sehen ist
$('f').addEventListener('input', e => {
  read();
  if (e.target.name !== 'p' || st.p === null) return;
  // nur so weit, bis das Ergebnis unten ganz zu sehen ist, und nie über die Frage hinaus (sonst verlöre, wer mit der
  // Tastatur wählt, auf kleinen Handys den Fokus aus dem Blick)
  const out = document.querySelector('.out').getBoundingClientRect(), frage = $('fsCheck').getBoundingClientRect();
  if (out.top > innerHeight * 0.6) scrollBy({top: Math.max(0, Math.min(out.bottom - innerHeight, frage.top)), behavior: weich()});
});
// Satz mit Rahmen: allein (Fußnote, Abspann) wüsste sonst niemand, was er ist und wo er erklärt wird
$('cpSentence').addEventListener('click', ()=>copyText('Machart: ' + sentence(st) + ' ' + link(), 'satz'));
// Kurzform mit Link: der Link sagt, was die Zeichen bedeuten
$('cpShort').addEventListener('click', ()=>copyText(short(st) + ' ' + link(), 'kurz'));
// Link: am Handy das Teilen-Menü des Geräts (darin auch „Kopieren“), sonst kopieren
$('cpLink').addEventListener('click', async ()=>{
  if (needChoice()) return;
  if (!navigator.share || !matchMedia('(pointer:coarse)').matches) return copyText(link(), 'link');
  $('copyBox').hidden = true;
  try{ await navigator.share({url: link()}); count('link'); }
  // Abbruch oder Menü schon offen: still; sonst ersatzweise kopieren
  catch(e){ if (!['AbortError','InvalidStateError'].includes(e.name)){ console.warn('Teilen:', e); copyText(link(), 'link'); } }
});
// Markdown (README, Issue) und Git-Trailer (Commit-Nachricht): wie in der Spezifikation, ohne Bild von machar.at
$('cpMd').addEventListener('click', ()=>copyText(`[Machart: ${sentence(st)}](${link()})`, 'markdown'));
$('cpTrailer').addEventListener('click', ()=>copyText('Machart: ' + link(), 'trailer'));
$('cpBadge').addEventListener('click', ()=>copyImage(badge(st), 'plakette', true));
// Einbettcode: das SVG selbst; jedes Feld ist ein Link zur Erklärung und zeigt beim Drüberfahren seine Stufe
$('cpEmbed').addEventListener('click', ()=>copyText(badge(st, undefined, {href: link()}), 'plakette'));
$('cpQr').addEventListener('click', ()=>copyImage(qrSvg(link()), 'qr'));
// SVG als Datei: fürs Werk selbst (README, Dokument), damit es nichts von machar.at nachlädt.
// Ohne Links in den Feldern: in <img> wären sie ohnehin tot; den Link schreibt man daneben.
$('cpSvg').addEventListener('click', ()=>{
  if (needChoice()) return;
  const code = encode(st);
  speichern(new Blob(['<?xml version="1.0" encoding="UTF-8"?>\n' + badge(st) + '\n'], {type:'image/svg+xml'}), 'machart-' + code + '.svg');
});
// PNG als Datei: für Orte ohne SVG (Mail, Newsletter, Office, soziale Netzwerke); 808 × 124, mit dem Code im tEXt-Block
$('cpPng').addEventListener('click', async ()=>{
  if (needChoice()) return;
  const code = encode(st);
  try { speichern(await pngMitText(await pngBlob(badge(st)), 'Machart', code), 'machart-' + code + '.png'); }
  catch(e){ console.warn('PNG:', e); toast(L().pngMissing); }
});
// Angabe in eine eigene Datei schreiben, nur im Browser. Bild (JPEG, PNG): XMP mit Code und, wenn KI an den Pixeln
// war, dem IPTC-Quelltyp (bild.js). Dokumente: Eigenschaft „Machart“ mit dem Link (PDF: Info und XMP), MP3: ID3-Frame TXXX „Machart“,
// MP4/MOV/M4A: XMP-Block, mit IPTC-Quelltyp, wenn KI an Bild oder Ton war; WebM/MKV: Tag MACHART
// (dokument.js, erst jetzt geladen).
// Name: wie das Original, mit „-machart“ davor.
const FEHLER_TEXT = {xmp: 'imgWriteXmp', xmpDatei: 'fileWriteXmp', signiert: 'fileSigned', verschluesselt: 'fileLocked', laden: 'fileLoad', platz: 'fileNoRoom'};
// Chrome auf Android fragt bei jeder anderen Auswahl zuerst nach der Kamera; mit genau diesem einen Typ nicht, und
// wählbar bleibt jede Datei. Nur dort: andere Browser und Apps mit eingebautem Browser („; wv)“) blendeten damit
// womöglich alles Passende aus (ebenso in zeige.js)
if (/Android(?!.*; wv\)).*Chrome\//.test(navigator.userAgent)) $('dateiRein').accept = 'application/octet-stream';
$('dateiRein').addEventListener('change', async e => {
  const datei = e.target.files[0];
  e.target.value = '';
  if (!datei || needChoice()) return;   // auch beim Ablegen per Ziehen, da gibt es keinen click
  const name = datei.name.replace(/(\.[a-z0-9]+)?$/i, '-machart$1');
  try {
    const b = new Uint8Array(await datei.slice(0, 2).arrayBuffer());
    if ((b[0] === 0xff && b[1] === 0xd8) || (b[0] === 0x89 && b[1] === 0x50)){   // JPEG, PNG
      const typ = quellTyp(clean(st)), neu = await angabeInBild(await datei.arrayBuffer(), encode(st), link(), typ, datei);
      herunterladen(neu, name); toast(typ ? L().imgWritten : L().imgWrittenCode); count('datei', neu.type.split('/')[1]);
    } else {   // Dokumente, MP3, MP4, WebM/MKV: dokument.js liest nur, was es braucht, nie die ganze Datei
      const {blob, art, iptc} = await (await dokument()).schreiben(datei, link(), clean(st));
      herunterladen(blob, name); toast(iptc ? L().fileWrittenIptc : L().fileWritten); count('datei', art);
    }
  } catch (x) { console.warn('Datei schreiben:', x); toast(L()[FEHLER_TEXT[x.art] || 'imgWriteFail']); }
});
// ohne Wahl bei „spricht für mich“ den Dateidialog gar nicht erst öffnen (sonst müsste man die Datei nochmal wählen)
$('dateiRein').addEventListener('click', e => { if (needChoice()) e.preventDefault(); });
$('pendQ').addEventListener('click', e=>{ e.preventDefault(); focusField($('p0')); });
}
