{
const {$, decode, encode, fieldOf, sentence, extra, badge, legend, onLang} = KIH;

function highlight(scroll){
  document.querySelectorAll('.hl').forEach(e=>e.classList.remove('hl'));
  const f = fieldOf(location.hash), e = f !== null && $('lg-' + f);
  if (e){ e.classList.add('hl'); if (scroll) e.scrollIntoView({block:'center', behavior:'smooth'}); }
}
function draw(scroll){
  const seen = decode(location.hash);
  $('ok').hidden = !seen; $('none').hidden = !!seen;
  if (!seen) return;
  $('badge').innerHTML = badge(seen, undefined, {href: '#' + encode(seen)});
  $('extra').textContent = extra(seen);
  $('sentence').textContent = sentence(seen);
  $('legend').innerHTML = legend();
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
