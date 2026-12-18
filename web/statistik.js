{
const {CFG, $, esc, L, onLang, sentence, shapeIcon, respIcon, SUB_CAT} = KIH;
// Beispielzahlen, bis der Zähler läuft
const SAMPLE = {n:412, c:[[201,148,49,14],[262,96,41,13],[214,121,56,21],[118,92,77,125]], k:[96,40,35,9,92], p:[61,351],
  out:{satz:221,link:58,plakette:97,qr:36}, kombi:[['1003-1',61],['0003-1',44],['1102-1',29],['0013-1',22],['2232-0',14]]};
const SAMPLE_WEEKS = [5,7,6,9,8,12,10,11,9,14,13,15,12,16,18,17,15,19,21,20,18,22,24,23];
let d = null, w = null, kaputt = false;

function bars(title, labels, vals, icons){
  const max = Math.max(1, ...vals);
  return `<div><h3>${title}</h3>` + labels.map((l,i)=>`<div class="bar"><span>${icons ? icons[i] + ' ' : ''}${esc(l)}</span><b style="width:${(vals[i]/max*100).toFixed(1)}%"></b><em>${esc(vals[i])}</em></div>`).join('') + '</div>';
}
function kombi(k){ const r = /^([0-3]{4})-([01])$/.exec(k); return r ? {c:[...r[1]].map(Number), k:0, p:+r[2]} : null; }
function draw(){
  const l = L(), leer = d && d.n === 0;   // vor der ersten abgeschlossenen Woche
  $('note').textContent = leer ? l.sEmpty : d ? l.live(d.n) : kaputt ? l.statsDown : l.sample;
  $('csv').hidden = !d || leer;   // CSV nur mit echten Zahlen
  $('csvText').setAttribute('aria-label', l.csv);
  // Beispielzahlen nur, wenn gar kein Zähler eingestellt ist; sonst lieber nichts als Erfundenes
  const x = d || (CFG.STATS_JSON ? null : SAMPLE);
  document.querySelectorAll('[data-st]').forEach(e => e.hidden = !x || leer);   // ohne Zahlen keine leeren Überschriften
  if (!x){ $('bars').innerHTML = ''; $('top5').innerHTML = ''; $('weeks').innerHTML = ''; $('weeksNote').textContent = ''; return; }
  const ord = l.subs.map((_,i)=>i).sort((p,q)=>x.k[q]-x.k[p]);
  $('bars').innerHTML = l.cats.map((c,i)=>bars(shapeIcon(i,3) + ' ' + esc(c), l.lv, x.c[i], [0,1,2,3].map(v=>shapeIcon(i,v)))).join('')
    + bars(esc(l.subH.replace(/[,:：].*$/,'')), ord.map(i=>l.subs[i]), ord.map(i=>x.k[i]), ord.map(i=>shapeIcon(SUB_CAT[i],2)))
    + bars(esc(l.respH), [l.resp[1], l.resp[0]], [x.p[1], x.p[0]], [respIcon(1), respIcon(0)])
    + bars(esc(l.sOut), l.outs, ['satz','link','plakette','qr'].map(k=>(x.out||{})[k]||0));
  $('top5').innerHTML = (x.kombi||[]).slice(0,5).map(([k,n])=>{ const s = kombi(k); return s ? `<li><span>${s.c.map((v,i)=>shapeIcon(i,v)).join('')} ${esc(sentence(s))}</span><em>${esc(n)}</em></li>` : ''; }).join('');
  const weeks = w ? Object.values(w).slice(-26) : d ? [] : SAMPLE_WEEKS, max = Math.max(1, ...weeks);
  $('weeks').innerHTML = weeks.map(v=>`<b style="height:${(v/max*100).toFixed(1)}%"></b>`).join('');
  $('weeksNote').textContent = w || d ? '' : l.sample;
}
function csv(){
  const l = L(), x = d || SAMPLE, rows = [['feld','wert','anzahl']];
  l.cats.forEach((c,i)=>l.lv.forEach((v,j)=>rows.push([c, v, x.c[i][j]])));
  l.subs.forEach((t,i)=>rows.push(['unterpunkt', t, x.k[i]]));
  [1,0].forEach(p=>rows.push(['eigene sicht', l.resp[p], (x.p||[])[p] || 0]));
  Object.entries(x.lang||{}).forEach(([k,n])=>rows.push(['sprache', k, n]));
  Object.entries(x.out||{}).forEach(([k,n])=>rows.push(['kopiert', k, n]));
  (x.kombi||[]).forEach(([k,n])=>{ const s = kombi(k); if (s) rows.push(['kombination', sentence(s), n]); });
  return rows.map(r=>r.map(v=>'"' + String(v).replace(/"/g,'""') + '"').join(',')).join('\n');
}
$('csv').addEventListener('click', async ()=>{
  const text = csv();
  try{ await navigator.clipboard.writeText(text); $('toast').textContent = L().copied; $('csvBox').hidden = true; }
  catch(e){ console.warn('CSV kopieren:', e); $('toast').textContent = L().copyShown; $('csvBox').hidden = false; $('csvText').value = text; $('csvText').select(); }
});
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
