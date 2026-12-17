{
const {$, esc, badge, legend, extra, onLang} = KIH;
const EX = [
  {c:[0,0,0,0], k:0, p:1},
  {c:[1,0,0,3], k:(1<<4), p:1},
  {c:[2,1,0,1], k:0, p:1},
  {c:[0,0,2,0], k:(1<<1), p:1},
  {c:[3,2,3,3], k:0, p:0}
];
function draw(){
  $('leg').innerHTML = legend();
  $('ex').innerHTML = EX.map(s=>`<div class="case">${badge(s)}<p><b>${esc(extra(s))}</b></p></div>`).join('');
}
draw(); onLang(draw);
}
