{
const {CFG, $, L, lang, onLang} = KIH;
const started = Date.now();
function legal(){ const de = lang() === 'de'; document.querySelector('[data-lang=de]').hidden = !de; document.querySelector('[data-lang=en]').hidden = de; }
legal(); onLang(legal);
// Ohne Anschluss: Formular und die Absätze über Zählung und Formular ausblenden, stattdessen ehrlich sagen
$('cf').hidden = !CFG.CONTACT_URL;
$('cOffNote').hidden = !!CFG.CONTACT_URL;
for (const [part, url] of [['stats', CFG.STATS_URL], ['contact', CFG.CONTACT_URL]]){
  document.querySelectorAll(`[data-needs=${part}]`).forEach(e => e.hidden = !url);
  document.querySelectorAll(`[data-off=${part}]`).forEach(e => e.hidden = !!url);
}

$('cf').addEventListener('submit', async e=>{
  e.preventDefault();
  const l = L(), msg = $('cMsg').value.trim();
  if (!msg){ $('cStatus').textContent = l.cEmpty; $('cMsg').focus(); return; }
  if ($('cMail').value.trim() && !$('cMail').checkValidity()){ $('cStatus').textContent = l.cMailBad; $('cMail').focus(); return; }
  if (!CFG.CONTACT_URL){ $('cStatus').textContent = l.cOff; return; }
  const knopf = $('cf').querySelector('button[type=submit]');
  knopf.disabled = true;
  // Der Server nimmt nur Nachrichten an, die frühestens nach 3 s kommen (gegen Bots): kurz warten statt abweisen
  const warten = 3200 - (Date.now() - started);
  if (warten > 0) await new Promise(r => setTimeout(r, warten));
  const body = {name:$('cName').value.trim(), mail:$('cMail').value.trim(), msg, website:$('cWeb').value, sec:Math.round((Date.now()-started)/1000)};
  try{
    const r = await fetch(CFG.CONTACT_URL, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body), signal:AbortSignal.timeout(15000)});
    if (r.ok){ $('cStatus').textContent = l.cSent; $('cf').reset(); }
    else { console.warn('Kontakt: HTTP', r.status); $('cStatus').textContent = r.status === 429 ? l.cLimit : l.cFail; }
  }catch(x){ console.warn('Kontakt:', x); $('cStatus').textContent = l.cFail; }
  finally{ knopf.disabled = false; }
});
}
