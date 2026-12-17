{
const s = {c:[1,2,0,3],k:0};
for (const k of ['robot','brain']){
  KIH.setPair(k);
  document.getElementById(k).innerHTML = '<div class="case">' + [1,0,null].map(p=>KIH.badge({...s,p})).join('') + '</div>';
}
KIH.setPair('robot');
}
