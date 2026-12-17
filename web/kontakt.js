{
const {CFG, $, L, lang, onLang} = KIH;
const started = Date.now();
function legal(){ const de = lang() === 'de'; document.querySelector('[data-lang=de]').hidden = !de; document.querySelector('[data-lang=en]').hidden = de; }
legal(); onLang(legal);
// Ohne Anschluss (oder ohne Turnstile-Schlüssel): Formular und die Absätze darüber ausblenden, stattdessen ehrlich sagen
const kontaktAn = !!(CFG.CONTACT_URL && CFG.TURNSTILE_SITEKEY);
$('cf').hidden = !kontaktAn;
$('cOffNote').hidden = kontaktAn;
for (const [part, url] of [['stats', CFG.STATS_URL], ['contact', kontaktAn]]){
  document.querySelectorAll(`[data-needs=${part}]`).forEach(e => e.hidden = !url);
  document.querySelectorAll(`[data-off=${part}]`).forEach(e => e.hidden = !!url);
}

// Turnstile (Cloudflare) nur hier und nur mit Formular laden; das Token geht mit der Nachricht an den Server
let token = '', tsKaputt = false, tsId = null;
function turnstileLaden(){
  if (!kontaktAn) return;
  const sc = document.createElement('script');
  sc.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
  sc.async = true;
  sc.onload = () => {
    // language 'auto': Turnstile nimmt die Browsersprache (nicht jede unserer Sprachen kennt es als Kürzel)
    tsId = window.turnstile.render('#ts', {sitekey: CFG.TURNSTILE_SITEKEY, language: 'auto',
      callback: t => { token = t; tsKaputt = false; $('cStatus').textContent = ''; }, 'expired-callback': () => { token = ''; }, 'error-callback': () => { token = ''; tsKaputt = true; $('cStatus').textContent = L().cTsFail; }});
  };
  sc.onerror = () => { tsKaputt = true; $('cStatus').textContent = L().cTsFail; };
  document.head.appendChild(sc);
}
// Erst laden, wenn jemand das Formular benutzt: wer nur liest, lädt nichts von Cloudflare
let geladen = false;
$('cf').addEventListener('focusin', () => { if (!geladen){ geladen = true; turnstileLaden(); } });

$('cf').addEventListener('submit', async e=>{
  e.preventDefault();
  const l = L(), msg = $('cMsg').value.trim();
  if (!msg){ $('cStatus').textContent = l.cEmpty; $('cMsg').focus(); return; }
  if ($('cMail').value.trim() && !$('cMail').checkValidity()){ $('cStatus').textContent = l.cMailBad; $('cMail').focus(); return; }
  if (!kontaktAn){ $('cStatus').textContent = l.cOff; return; }
  if (tsKaputt){ $('cStatus').textContent = l.cTsFail; return; }
  if (!token){ $('cStatus').textContent = l.cWait; return; }
  const knopf = $('cf').querySelector('button[type=submit]');
  knopf.disabled = true;
  // Der Server nimmt nur Nachrichten an, die frühestens nach 3 s kommen (gegen Bots): kurz warten statt abweisen
  const warten = 3200 - (Date.now() - started);
  if (warten > 0) await new Promise(r => setTimeout(r, warten));
  const body = {name:$('cName').value.trim(), mail:$('cMail').value.trim(), msg, website:$('cWeb').value, sec:Math.round((Date.now()-started)/1000), turnstile: token};
  try{
    const r = await fetch(CFG.CONTACT_URL, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body), signal:AbortSignal.timeout(15000)});
    if (r.ok){ $('cStatus').textContent = l.cSent; $('cf').reset(); }
    else { console.warn('Kontakt: HTTP', r.status); $('cStatus').textContent = r.status === 429 ? l.cLimit : l.cFail; }
  }catch(x){ console.warn('Kontakt:', x); $('cStatus').textContent = l.cFail; }
  finally{
    knopf.disabled = false;
    // Ein Token gilt nur einmal: nach jedem Versuch ein neues holen
    token = ''; if (tsId !== null) window.turnstile.reset(tsId);
  }
});
}
