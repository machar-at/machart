{
const {$, esc, L, subsOf, decode, encode, fieldOf, shapeIcon, respIcon, badge, onLang} = KIH;

// Angabe und Legende in einem: je Bereich alle vier Stufen, die gewählte markiert, die übrigen blass.
// Zeilen-IDs lg-1 … lg-5 passen zu den Feldern der Plakette (?f=1 … ?f=5), lg-0 ist der Erklärsatz.
// Nur die gewählte Zelle trägt Text für Screenreader (alles Sichtbare ist aria-hidden); die gewählte Stufe steht zusätzlich klein am
// Zeilenkopf (schmale Schirme zeigen in den Spaltenköpfen nur die Ziffern).
function table(st){
  const l = L(), cell = (on, icon, say, opt = {}) =>
    `<td${opt.span ? ` colspan="${opt.span}"` : ''}${opt.headers ? ` headers="${opt.headers}"` : ''} class="${on ? 'on' : 'off'}"><span aria-hidden="true">${icon}${opt.text ? ` <span class="rt">${esc(opt.text)}</span>` : ''}</span>${on ? `<span class="sr">${esc(say)}</span>` : ''}</td>`;
  return `<table class="angabe"><thead><tr><td></td>${l.lv.map((v,j)=>`<th scope="col">${j}<span class="lvt"> · ${esc(v)}</span></th>`).join('')}</tr></thead><tbody>` +
    l.cats.map((c,i)=>{
      const v = st.c[i], subs = subsOf(st, i, l).join(', ');
      return `<tr id="lg-${i+1}"><th scope="row">${esc(c)}<small class="st" aria-hidden="true">${esc(v + ' · ' + l.lv[v])}</small>${subs ? `<small>${esc(subs)}</small>` : ''}</th>` +
        l.lv.map((s,j)=>cell(v === j, shapeIcon(i, j), c + l.colon + s)).join('') + '</tr>';
    }).join('') +
    `<tr id="lg-5"><th id="lg-5h">${esc(l.respH)}</th>` +
    [1,0].map(p=>cell(st.p === p, respIcon(p), p ? l.ok : l.notOk, {span: 2, headers: 'lg-5h', text: l.resp[p]})).join('') +
    '</tr></tbody></table>';
}
function highlight(scroll){
  document.querySelectorAll('.hl').forEach(e=>e.classList.remove('hl'));
  const f = fieldOf(location.search), e = f !== null && $('lg-' + f);
  if (e){ e.classList.add('hl'); if (scroll) e.scrollIntoView({block:'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'}); }
}
function draw(scroll){
  const seen = decode(location.hash);
  $('ok').hidden = !seen; $('none').hidden = !!seen;
  document.title = 'Machart · ' + (seen ? L().zeigeT : L().noData);   // auch nach hashchange (fill() läuft nur bei Sprache)
  if (!seen) return;
  $('badge').innerHTML = badge(seen, undefined, {href: '#' + encode(seen)});
  $('angabe').innerHTML = table(seen);
  highlight(scroll);
}
// Klick auf ein Feld: Legendenzeile hervorheben, Adresse merkt sich das Feld
$('badge').addEventListener('click', e=>{
  const a = e.target.closest('a'); if (!a) return;
  e.preventDefault(); history.replaceState(null, '', a.getAttribute('href')); highlight(true);
});
addEventListener('hashchange', ()=>draw(true));
draw(true); onLang(()=>draw(false));
}
