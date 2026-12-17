{
const {$, esc, BADGES, sentence, onLang, ball, icon, lang} = KIH;

// Entwurf: mehrere Bereiche. Stufen 0 selbst, 1 besprochen, 2 gemeinsam, 3 von KI (Kreis 0, ¼, ½, ganz).
const M = {
  de:{cats:['Idee','Recherche','Inhalt','Feinschliff'],hints:['Thema, Konzept','Fakten, Quellen','Text, Bild, Code oder Ton','Korrektur, Stil, Übersetzung'],
      lv:['selbst','mit KI besprochen','gemeinsam mit KI','von KI'],none:'Ohne KI erstellt.',ok:'Von mir geprüft.',ki:'KI',chk:'geprüft'},
  en:{cats:['Idea','Research','Content','Polish'],hints:['topic, concept','facts, sources','text, image, code or audio','proofreading, style, translation'],
      lv:['myself','discussed with AI','together with AI','by AI'],none:'Made without AI.',ok:'Reviewed by me.',ki:'AI',chk:'reviewed'}
};
const FILL = [0,1,2,4];               // Stufe -> Viertel im Kreis
let ms = [1,0,0,3];                   // Beispiel: Idee besprochen, Korrektur von KI

// Formen je Bereich, Farbstufen je Intensität (eine Farbe, hell bis dunkel)
// Grundfarben je Bereich (Bauhaus/Kandinsky: Kreis blau, Dreieck gelb, Quadrat rot; Raute grün)
const CAT_PAL = [
  ['#ffffff','#b8c8ff','#5c7cff','#1433ff'],   // Idee: blau
  ['#ffffff','#fff58a','#ffe500','#ffae00'],   // Recherche: gelb
  ['#ffffff','#ffb3c4','#ff4f7a','#ff0033'],   // Inhalt: rot
  ['#ffffff','#a6ffc8','#2bef7c','#00b84a']    // Feinschliff: grün
];
const STROKE = ['#0a1fa8','#a86a00','#b00024','#00702c'];
const PAL = {
  Grundfarben: null,
  Grau:   ['#ffffff','#d4d4d4','#8a8a8a','#111111'],
  Blau:   ['#ffffff','#c6dbef','#4292c6','#08306b'],
  Violett:['#ffffff','#dadaeb','#9e9ac8','#3f007d']
};
let pal = 'Grundfarben';
const palFor = i => PAL[pal] || CAT_PAL[i];
function shape(i, x, y, lv, p = palFor(i), s = 12){
  const f = p[lv], st = `fill="${f}" stroke="${PAL[pal] ? p[3] : STROKE[i]}" stroke-width="${s/8}" stroke-linejoin="round"`;
  if (i === 0) return `<circle cx="${x}" cy="${y}" r="${s*0.92}" ${st}/>`;
  if (i === 1) return `<path d="M${x} ${y-s}L${x+s*1.08} ${y+s*0.8}L${x-s*1.08} ${y+s*0.8}Z" ${st}/>`;
  if (i === 2) return `<rect x="${x-s*0.82}" y="${y-s*0.82}" width="${s*1.64}" height="${s*1.64}" ${st}/>`;
  return `<path d="M${x} ${y-s*1.08}L${x+s*1.08} ${y}L${x} ${y+s*1.08}L${x-s*1.08} ${y}Z" ${st}/>`;
}
const shapeIcon = (i, lv) => `<svg class="ball" viewBox="0 0 28 28" aria-hidden="true">${shape(i, 14, 14, lv, palFor(i), 11)}</svg>`;
function badgeJ(){
  const l = ML(), cw = Math.max(64, ...l.cats.map(c=>W(c,'400 12px')+14)), w = Math.ceil(36 + cw*4 + 6), h = 62;
  const cells = l.cats.map((c,i)=>{ const x = 36 + i*cw + cw/2;
    return shape(i, x, 24, ms[i]) + `<text x="${x}" y="52" text-anchor="middle" ${F} font-size="12" fill="#000">${esc(c)}</text>`; }).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(msentence())}">`+
    `<rect x=".75" y=".75" width="${w-1.5}" height="${h-1.5}" rx="6" fill="#fff" stroke="#000" stroke-width="1.5"/>`+
    `<line x1="30" x2="30" y1="8" y2="${h-8}" stroke="#000" stroke-width="1.5"/>`+
    `<text x="15.5" y="${h/2+5}" text-anchor="middle" ${F} font-size="13" font-weight="700" fill="#000" transform="rotate(-90 15.5 ${h/2})">${esc(l.ki)}</text>`+cells+'</svg>';
}
// Alle vier Stufen eines Bereichs nebeneinander, als Legende
function scale(){
  const l = ML();
  return l.cats.map((c,i)=>`<svg xmlns="http://www.w3.org/2000/svg" width="140" height="40" viewBox="0 0 140 40">`+
    [0,1,2,3].map(v=>shape(i, 18 + v*34, 20, v)).join('')+'</svg>').join('');
}
const ML = () => M[lang()] || M.en;
const W = (t, f) => { const c = W.c || (W.c = document.createElement('canvas').getContext('2d')); c.font = f + ' system-ui, Arial, sans-serif'; return c.measureText(t).width; };
const F = 'font-family="system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif"';
function msentence(){
  const l = ML();
  if (ms.every(v=>!v)) return l.none;
  const used = ms.map((v,i)=>[v,i]).filter(([v])=>v);
  const rest = ms.map((v,i)=>[v,i]).filter(([v])=>!v).map(([,i])=>l.cats[i]);
  return used.map(([v,i])=>`${l.cats[i]}: ${l.lv[v]}`).join('; ') + (rest.length ? `; ${rest.join(', ')}: ${l.lv[0]}` : '') + '. ' + l.ok;
}
function badgeG(){
  const l = ML(), cw = Math.max(64, ...l.cats.map(c=>W(c,'400 12px')+14)), w = Math.ceil(36 + cw*4 + 6), h = 62;
  const cells = l.cats.map((c,i)=>{ const x = 36 + i*cw + cw/2;
    return ball(x, 24, 12, FILL[ms[i]], '#000', '#fff') + `<text x="${x}" y="52" text-anchor="middle" ${F} font-size="12" fill="#000">${esc(c)}</text>`; }).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(msentence())}">`+
    `<rect x=".75" y=".75" width="${w-1.5}" height="${h-1.5}" rx="6" fill="#fff" stroke="#000" stroke-width="1.5"/>`+
    `<line x1="30" x2="30" y1="8" y2="${h-8}" stroke="#000" stroke-width="1.5"/>`+
    `<text x="15.5" y="${h/2+5}" text-anchor="middle" ${F} font-size="13" font-weight="700" fill="#000" transform="rotate(-90 15.5 ${h/2})">${esc(l.ki)}</text>`+cells+'</svg>';
}
function badgeH(){
  const l = ML(), lw = Math.max(...l.cats.map(c=>W(c,'600 13px'))), vw = Math.max(...l.lv.map(v=>W(v,'400 13px')));
  const w = Math.ceil(12 + lw + 14 + 20 + 8 + vw + 12), rowH = 22, h = 30 + rowH*4 + 8;
  const rows = l.cats.map((c,i)=>{ const y = 30 + i*rowH;
    return `<line x1="8" x2="${w-8}" y1="${y}" y2="${y}" stroke="#000" stroke-width="${i?0.75:1.5}"/>`+
      `<text x="12" y="${y+15}" ${F} font-size="13" font-weight="600" fill="#000">${esc(c)}</text>`+
      ball(12 + lw + 14 + 8, y + 11, 7, FILL[ms[i]], '#000', '#fff')+
      `<text x="${12 + lw + 14 + 22}" y="${y+15}" ${F} font-size="13" fill="#000">${esc(l.lv[ms[i]])}</text>`; }).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(msentence())}">`+
    `<rect x=".75" y=".75" width="${w-1.5}" height="${h-1.5}" fill="#fff" stroke="#000" stroke-width="1.5"/>`+
    `<text x="12" y="21" ${F} font-size="15" font-weight="700" fill="#000">${esc(l.ki)}</text>`+
    `<text x="${w-12}" y="21" text-anchor="end" ${F} font-size="12" fill="#444">✓ ${esc(l.chk)}</text>`+rows+'</svg>';
}
function badgeI(){
  const l = ML(); let x = 10 + W(l.ki,'700 14px') + 14, parts = '';
  l.cats.forEach((c,i)=>{ parts += ball(x + 7, 15, 7, FILL[ms[i]], '#000', '#fff') + `<text x="${x + 18}" y="20" ${F} font-size="13" fill="#000">${esc(c)}</text>`; x += 18 + W(c,'400 13px') + 12; });
  const w = Math.ceil(x);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="30" viewBox="0 0 ${w} 30" role="img" aria-label="${esc(msentence())}">`+
    `<rect x=".75" y=".75" width="${w-1.5}" height="28.5" fill="#fff" stroke="#000" stroke-width="1.5"/>`+
    `<text x="10" y="20" ${F} font-size="14" font-weight="700" fill="#000">${esc(l.ki)}</text>`+parts+'</svg>';
}
function mform(){
  const l = ML();
  $('mf').innerHTML = l.cats.map((c,i)=>`<fieldset class="mrow"><legend>${esc(c)} <small>${esc(l.hints[i])}</small></legend><div class="chips">`+
    l.lv.map((v,j)=>`<label><input type="radio" name="c${i}" value="${j}"${ms[i]===j?' checked':''}><span>${shapeIcon(i,j)}${esc(v)}</span></label>`).join('')+`</div></fieldset>`).join('');
  $('palSel').innerHTML = Object.keys(PAL).map(k=>`<button type="button" data-pal="${k}" aria-pressed="${k===pal}">${k}</button>`).join('');
}
function mdraw(){
  $('msent').textContent = msentence();
  $('bJ').innerHTML = badgeJ() + `<div style="flex-basis:100%"></div>` + scale();
  $('bG').innerHTML = badgeG(); $('bH').innerHTML = badgeH(); $('bI').innerHTML = badgeI();
}
$('mf').addEventListener('input', ()=>{ ms = ms.map((_,i)=>+document.querySelector(`input[name=c${i}]:checked`).value); mdraw(); });
$('palSel').addEventListener('click', e=>{ const k = e.target.dataset.pal; if (!k) return; pal = k; mform(); mdraw(); });
mform(); mdraw();
onLang(()=>{ mform(); mdraw(); });
const EX = [
  {a:0, m:0, p:1},
  {a:1, m:(1<<5)|(1<<6), p:1},
  {a:2, m:(1<<3)|(1<<7), p:1},
  {a:4, m:(1<<7), p:0}
];
const C = [
  ['ball','A · Viertelkreis',
   'Ein Kreis, der zu 0, ¼, ½, ¾ oder ganz gefüllt ist, zeigt den Anteil. Darunter stehen die Tätigkeiten in Worten.',
   'Ohne Farbe lesbar, auch farbenblind und im Ausdruck. Die Form kennt man aus Testberichten. Die Wörter versteht jeder sofort.',
   'Zwei Zeilen brauchen etwas Platz. Ganz klein bleibt nur der Kreis lesbar.'],
  ['meter','B · Ladeanzeige',
   'Vier Felder, die sich füllen, wie bei einem Akku.',
   'Sehr vertraut, gut zu zählen.',
   '„Voll“ wirkt wie „gut“ oder „fertig“; bei KI ist mehr nicht besser. Eckiger und technischer.'],
  ['color','C · Farbstufen',
   'Eine Farbe von hell nach dunkel zeigt den Anteil, der Viertelkreis bleibt als Form dazu.',
   'Auf einen Blick, auch aus der Ferne. Eine einzige Farbe wertet nicht wie Ampelfarben.',
   'Bricht mit Schwarz-Weiß. Farbe allein reicht nicht (Farbenblindheit, Druck), deshalb bleibt die Form dabei. Ampelfarben (grün/rot) habe ich bewusst nicht genommen: Sie würden KI-Nutzung als schlecht markieren.'],
  ['picto','D · Piktogramme',
   'Ein kleines Bild je Tätigkeit: Glühbirne, Lupe, Liste, Stift, Pfeile, Wellenlinie, Globus, Bild, Klammern, Note.',
   'Eine Zeile, sprachunabhängig, wirkt aufgeräumt.',
   'Zehn Bilder muss man lernen; Lupe oder Wellenlinie errät kaum jemand. Ohne Wörter daneben unklar. Das Häkchen für „geprüft“ ist mehrdeutig.'],
  ['text','E · Nur Schrift',
   'Kürzel und Bruch: „KI ¼“, dahinter die Tätigkeiten.',
   'Am schlichtesten, passt in jede Fußzeile, auch als reiner Text ohne Bild.',
   'Brüche lesen viele nicht schnell. Weniger Wiedererkennung als ein Symbol.'],
  ['seal','F · Stempel',
   'Rundes Siegel: Der Ring füllt sich mit dem Anteil, innen das Kürzel, darunter bis zu vier Piktogramme.',
   'Quadratisch, passt in eine Bildecke oder neben ein Profilbild. Wirkt wie ein Gütesiegel.',
   'Wirkt amtlich, als hätte jemand geprüft; das ist es nicht. Ohne Text schwer zu deuten.']
];
function draw(){
  $('list').innerHTML = C.map(([k,name,idea,pro,con])=>`<section class="concept"><div><h2>${esc(name)}</h2><p>${esc(idea)}</p><p class="pc"><b>Dafür:</b> ${esc(pro)}</p><p class="pc"><b>Dagegen:</b> ${esc(con)}</p></div>`+
    `<div class="ex">${EX.map(s=>BADGES[k](s).replace('<svg ', `<svg class="${k==='seal'?'s':'w'}" `)).join('')}</div></section>`).join('');
}
draw(); onLang(draw);
}
