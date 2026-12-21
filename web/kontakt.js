{
const {CFG, $, L, onLang} = KIH;
const started = Date.now();

// Status über den Schlüssel setzen: so wechselt er bei einer anderen Sprache mit
let statusKey = '';
function status(key){ statusKey = key; $('cStatus').textContent = key ? L()[key] : ''; }
onLang(() => status(statusKey));
// Fehler am Feld: aria-invalid und die Meldung als Beschreibung, damit sie mit dem Fokus angesagt wird
// Erst Fokus, dann (im nächsten Takt) die Meldung: sonst läse ein Screenreader sie zweimal,
// einmal als Beschreibung des Felds und einmal aus der Live-Region
function feldFehler(feld, key){
  feld.setAttribute('aria-invalid', 'true'); feld.setAttribute('aria-describedby', 'cStatus');
  feld.addEventListener('input', () => { feld.removeAttribute('aria-invalid'); feld.removeAttribute('aria-describedby'); }, {once: true});
  feld.focus();
  setTimeout(() => status(key));
}

// Ohne Anschluss blendet app.js das Formular aus (data-needs="contact") und zeigt stattdessen cOff.
// Turnstile (Cloudflare) erst laden, wenn jemand das Formular benutzt: wer nur liest, lädt nichts von Cloudflare.
// Das Token geht mit der Nachricht an den Server.
let token = '', tsKaputt = false, tsId = null, geladen = false;
function turnstileLaden(){
  if (geladen) return;
  geladen = true;
  const sc = document.createElement('script');
  sc.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
  sc.async = true;
  sc.onload = () => {
    // language 'auto': Turnstile nimmt die Browsersprache (nicht jede unserer Sprachen kennt es als Kürzel)
    // interaction-only: sichtbar nur, wenn Cloudflare wirklich nachfragt; sonst steht kein leerer Kasten im Formular
    tsId = window.turnstile.render('#ts', {sitekey: CFG.TURNSTILE_SITEKEY, language: 'auto', appearance: 'interaction-only',
      'before-interactive-callback': () => $('ts').classList.add('frage'),
      // Nur Turnstile-eigene Meldungen löschen, nie „Danke …“ oder einen Fehler vom Server
      callback: t => { token = t; if (tsKaputt || statusKey === 'cWait' || statusKey === 'cTsFail') status(''); tsKaputt = false; }, 'expired-callback': () => { token = ''; }, 'error-callback': () => { token = ''; tsKaputt = true; status('cTsFail'); }});
  };
  sc.onerror = () => { tsKaputt = true; status('cTsFail'); };
  document.head.appendChild(sc);
}
$('cf').addEventListener('focusin', turnstileLaden);

$('cf').addEventListener('submit', async e=>{
  e.preventDefault();
  const msg = $('cMsg').value.trim();
  if (!msg) return feldFehler($('cMsg'), 'cEmpty');
  if ($('cMail').value.trim() && !$('cMail').checkValidity()) return feldFehler($('cMail'), 'cMailBad');
  turnstileLaden();   // z. B. Safari: Klick auf „Senden“ ohne vorherigen Fokus
  if (tsKaputt) return status('cTsFail');
  if (!token) return status('cWait');
  const knopf = $('cf').querySelector('button[type=submit]');
  knopf.disabled = true;
  status('cSending');   // bis zu 3 s Wartezeit plus Netz: sonst geschähe scheinbar nichts
  // Der Server nimmt nur Nachrichten an, die frühestens nach 3 s kommen (gegen Bots): kurz warten statt abweisen
  const warten = 3200 - (Date.now() - started);
  if (warten > 0) await new Promise(r => setTimeout(r, warten));
  const body = {name:$('cName').value.trim(), mail:$('cMail').value.trim(), msg, website:$('cWeb').value, sec:Math.round((Date.now()-started)/1000), turnstile: token};
  try{
    const r = await fetch(CFG.CONTACT_URL, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body), signal:AbortSignal.timeout(15000)});
    if (r.ok){ status('cSent'); $('cf').reset(); }
    else { console.warn('Kontakt: HTTP', r.status); status(r.status === 429 ? 'cLimit' : 'cFail'); }
  }catch(x){ console.warn('Kontakt:', x); status('cFail'); }
  finally{
    knopf.disabled = false;
    // Ein Token gilt nur einmal: nach jedem Versuch ein neues holen
    token = ''; if (tsId !== null) window.turnstile.reset(tsId);
  }
});
}
