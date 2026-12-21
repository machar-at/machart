{
const {CFG, $, esc, L, lang, onLang, sentence, shapeIcon, respIcon, SUB_CAT} = KIH;
// Beispielzahlen, bis der Zähler läuft
const SAMPLE = {n:412, c:[[201,148,49,14],[262,96,41,13],[214,121,56,21],[118,92,77,125]], k:[96,40,35,9,92], p:[61,351],
  out:{satz:221,kurz:40,link:58,markdown:31,trailer:19,plakette:97,qr:36,datei:18,mcp:12}, art:{jpeg:7,png:2,pdf:4,docx:3,pptx:1,odt:1}, kombi:[['1003-1',61],['0003-1',44],['1102-1',29],['0013-1',22],['2232-0',14]]};
const SAMPLE_WEEKS = [5,7,6,9,8,12,10,11,9,14,13,15,12,16,18,17,15,19,21,20,18,22,24,23];
let d = null, w = null, kaputt = false;

function anteil(v, total){ return new Intl.NumberFormat(lang(), {style: 'percent'}).format(total ? v / total : 0); }
// Je Zeile Anzahl und Anteil; die Gruppe nennt ihre Gesamtzahl. total: wovon der Anteil gerechnet wird
// (Unterpunkte: von allen Angaben, weil eine Angabe mehrere haben kann; sonst die Summe der Gruppe)
function bars(title, labels, vals, icons, total = vals.reduce((a, b) => a + b, 0)){
  const max = Math.max(1, ...vals);
  return `<div><h3 class="gruppe"><span>${title}</span><em>${esc(total)}</em></h3>` + labels.map((l,i)=>`<div class="bar"><span>${icons ? icons[i] : ''}<span>${esc(l)}</span></span><b style="width:${(vals[i]/max*100).toFixed(1)}%"></b><em>${esc(vals[i])}</em><em>${anteil(vals[i], total)}</em></div>`).join('') + '</div>';
}
function kombi(k){ const r = /^([0-3]{4})-([01])$/.exec(k); return r ? {c:[...r[1]].map(Number), k:0, p:+r[2]} : null; }
// Sonntag der Kalenderwoche „2026-W50“ (ISO: Woche 1 enthält den 4. Januar), als Datum in UTC
function sonntag(k){
  const r = /^(\d{4})-W(\d{2})$/.exec(k); if (!r) return null;
  const j = +r[1], wtag4 = new Date(Date.UTC(j, 0, 4)).getUTCDay() || 7;   // ISO-Wochentag des 4. Januar, 1–7
  return new Date(Date.UTC(j, 0, 4 + 7 * r[2] - wtag4));
}
// Stand: letzte abgeschlossene Woche aus wochen.json; ohne echte Zahlen kein Stand (Vikunja 1382)
function stand(){
  const tag = w && sonntag(Object.keys(w).pop());
  return tag ? ' ' + L().asOf(new Intl.DateTimeFormat(lang(), {dateStyle: 'long', timeZone: 'UTC'}).format(tag)) : '';
}
// Dateiarten: nur die mit Zählung, häufigste zuerst; Namen sind die Endungen, in jeder Sprache gleich
function dateiarten(l, art = {}){
  const da = Object.keys(art).filter(a => art[a] > 0).sort((p, q) => art[q] - art[p]);
  return da.length ? bars(esc(l.sFiles), da.map(a => a.toUpperCase()), da.map(a => art[a])) : '';
}
// Verwendet als: häufigste zuerst, wie die Dateiarten
function verwendet(l, out){
  const n = ['satz','kurz','link','markdown','trailer','plakette','qr','datei','mcp'].map(k => out[k] || 0);
  const ord = n.map((_, i) => i).sort((p, q) => n[q] - n[p]);
  return bars(esc(l.sOut), ord.map(i => l.outs[i]), ord.map(i => n[i]));
}
function draw(){
  const l = L(), leer = d && d.n === 0;   // vor der ersten abgeschlossenen Woche
  $('note').textContent = leer ? l.sEmpty : d ? l.live(d.n) + stand() : kaputt ? l.statsDown : l.sample;
  // Beispielzahlen nur, wenn gar kein Zähler eingestellt ist; sonst lieber nichts als Erfundenes
  const x = d || (CFG.STATS_JSON ? null : SAMPLE);
  const nichts = !x || leer;
  document.querySelectorAll('[data-st]').forEach(e => e.hidden = nichts);   // ohne Zahlen keine leeren Überschriften
  if (nichts){ $('bars').innerHTML = ''; $('wege').innerHTML = ''; $('top5').innerHTML = ''; $('weeks').innerHTML = ''; $('achse').innerHTML = ''; $('weeksText').innerHTML = ''; $('weeksNote').textContent = ''; return; }
  const ord = l.subs.map((_,i)=>i).sort((p,q)=>x.k[q]-x.k[p]);
  $('bars').innerHTML = l.cats.map((c,i)=>bars(shapeIcon(i,3) + ' ' + esc(c), l.lv, x.c[i], [0,1,2,3].map(v=>shapeIcon(i,v)))).join('')
    + bars(esc(l.subsH), ord.map(i=>l.subs[i]), ord.map(i=>x.k[i]), ord.map(i=>shapeIcon(SUB_CAT[i],2)), x.n)
    + bars(esc(l.respH), [l.resp[1], l.resp[0]], [x.p[1], x.p[0]], [respIcon(1), respIcon(0)]);
  $('wege').innerHTML = verwendet(l, x.out) + dateiarten(l, x.art);
  $('top5').innerHTML = (x.kombi||[]).slice(0,5).map(([k,n])=>{ const s = kombi(k); return s ? `<li><span>${s.c.map((v,i)=>shapeIcon(i,v)).join('')} ${esc(sentence(s))}</span><em>${esc(n)}</em><em>${anteil(n, x.n)}</em></li>` : ''; }).join('');
  const weeks = w ? Object.values(w).slice(-26) : d ? [] : SAMPLE_WEEKS, max = Math.max(1, ...weeks);
  $('weeks').innerHTML = weeks.map(v=>`<b style="height:${(v/max*100).toFixed(1)}%"><i>${esc(v)}</i></b>`).join('');
  // Achse: Montag der ersten und Sonntag der letzten gezeigten Woche
  const wk = w ? Object.keys(w).slice(-26) : [], tag = new Intl.DateTimeFormat(lang(), {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'});
  const von = wk.length && sonntag(wk[0]), bis = wk.length && sonntag(wk[wk.length - 1]);
  $('achse').innerHTML = von && bis ? `<span>${esc(tag.format(new Date(von - 6 * 864e5)))}</span><span>${esc(tag.format(bis))}</span>` : '';
  // Die Säulen sind aria-hidden: dieselben Zahlen als Liste für Screenreader (Woche: Anzahl, „2026 W50“ statt „2026-W50“: das Minus läse ein Screenreader mit)
  $('weeksText').innerHTML = w ? Object.entries(w).slice(-26).map(([k,v])=>`<li>${esc(k.replace('-', ' '))}: ${esc(v)}</li>`).join('') : '';
  $('weeksNote').textContent = w || d ? '' : l.sample;
}
// Zahlen vom Server: nur übernehmen, wenn Antwort und Form stimmen; sonst ehrlich melden
const laden = (url, ok, set) => fetch(url)
  .then(r => { if (!r.ok) throw new Error(url + ': HTTP ' + r.status); return r.json(); })
  .then(j => { if (!ok(j)) throw new Error(url + ': unerwartetes Format'); set(j); draw(); })
  .catch(e => { console.warn(e); kaputt = true; draw(); });
if (CFG.STATS_JSON) laden(CFG.STATS_JSON, j => typeof j.n === 'number' && Array.isArray(j.c) && j.c.length === 4 && j.c.every(a => Array.isArray(a) && a.length === 4) && Array.isArray(j.k) && j.k.length === 5 && Array.isArray(j.p) && j.p.length === 2 && j.out && typeof j.out === 'object', j => d = j);
if (CFG.WEEKS_JSON) laden(CFG.WEEKS_JSON, j => j && typeof j === 'object' && Object.values(j).every(v => typeof v === 'number'), j => w = j);
draw();
onLang(draw);
}
