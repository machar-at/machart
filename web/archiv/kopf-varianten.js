// Archiv: die drei verworfenen Kopf-Symbole für „eigene Sicht“. Die Zeichnungen stehen hier selbst,
// weil app.js inzwischen das Lucide-Paar verwendet; die Plaketten darunter zeigen den aktuellen Stand.
{
function headPath(kind, x, y, s){
  const f = v => v.toFixed(2), P = (a, b) => `${f(x + a*s)} ${f(y + b*s)}`;
  if (kind === 'top'){
    const hr = 0.82, cy = 0.14, er = 0.26;
    return `M${P(-hr,cy)}A${f(hr*s)} ${f(hr*s)} 0 1 0 ${P(hr,cy)}A${f(hr*s)} ${f(hr*s)} 0 1 0 ${P(-hr,cy)}Z`+
      `M${P(0.24,cy-hr+0.08)}Q${P(0,cy-hr-0.5)} ${P(-0.24,cy-hr+0.08)}Z`+
      [-1,1].map(d=>`M${P(d*hr*0.96,cy-er)}A${f(er*s)} ${f(er*s)} 0 0 ${d>0?1:0} ${P(d*hr*0.96,cy+er)}Z`).join('');
  }
  if (kind === 'profile')
    return `M${P(-0.42,1)}L${P(-0.42,0.55)}C${P(-0.95,0.2)} ${P(-0.85,-0.75)} ${P(-0.15,-0.92)}C${P(0.45,-1.05)} ${P(0.78,-0.6)} ${P(0.74,-0.18)}L${P(0.92,0.12)}Q${P(0.94,0.2)} ${P(0.84,0.22)}L${P(0.74,0.24)}L${P(0.74,0.4)}Q${P(0.72,0.6)} ${P(0.45,0.58)}L${P(0.32,0.58)}L${P(0.32,1)}Z`;
  // Büste: runder Kopf, darunter Schultern
  return `M${P(-0.4,-0.42)}A${f(0.4*s)} ${f(0.4*s)} 0 1 0 ${P(0.4,-0.42)}A${f(0.4*s)} ${f(0.4*s)} 0 1 0 ${P(-0.4,-0.42)}Z`+
    `M${P(-0.88,1)}C${P(-0.88,0.38)} ${P(-0.5,0.12)} ${P(0,0.12)}C${P(0.5,0.12)} ${P(0.88,0.38)} ${P(0.88,1)}Z`;
}
// Netz aus verbundenen Neuronen (für „ungeprüft“: so, wie die KI es geliefert hat)
function neurons(x, y, s, ink){
  const N = [[-0.78,-0.5],[-0.78,0.5],[0,-0.82],[0,0],[0,0.82],[0.78,-0.4],[0.78,0.4]], f = v => v.toFixed(2);
  const E = [[0,2],[0,3],[0,4],[1,2],[1,3],[1,4],[2,5],[3,5],[3,6],[4,6],[2,6],[4,5]];
  const at = i => [x + N[i][0]*s, y + N[i][1]*s];
  return `<g stroke="${ink}" stroke-width="${f(s*0.09)}" stroke-linecap="round">` + E.map(([a,b])=>{ const [x1,y1] = at(a), [x2,y2] = at(b); return `<line x1="${f(x1)}" y1="${f(y1)}" x2="${f(x2)}" y2="${f(y2)}"/>`; }).join('') + '</g>'+
    N.map((_,i)=>{ const [cx,cy] = at(i); return `<circle cx="${f(cx)}" cy="${f(cy)}" r="${f(s*0.2)}" fill="${ink}"/>`; }).join('');
}
// Kopf = meine Sicht, Neuronen = ungeprüft (so, wie die KI es geliefert hat), grauer Umriss mit ? = noch nicht gewählt
function mark(kind, x, y, p, s){
  if (p === 1) return `<path d="${headPath(kind, x, y, s)}" fill="#000"/>`;
  if (p === 0) return neurons(x, y, s, '#000');
  return `<path d="${headPath(kind, x, y, s)}" fill="none" stroke="#bbb" stroke-width="${(s/8).toFixed(2)}"/>`+
    `<text x="${x}" y="${(y + s*0.3).toFixed(2)}" text-anchor="middle" font-family="system-ui,sans-serif" font-size="${(s*0.75).toFixed(1)}" font-weight="700" fill="#888">?</text>`;
}
const s = {c:[1,2,0,3],k:0};
let html = '';
for (const [k,name] of [['top','A · von oben'],['bust','B · Büste'],['profile','C · Profil']]){
  html += `<div><b>${name}</b><svg width="270" height="90" viewBox="0 0 90 30">${mark(k,15,15,1,12)}${mark(k,45,15,0,12)}${mark(k,75,15,null,12)}</svg>${KIH.badge({...s,p:1})}${KIH.badge({...s,p:0})}${KIH.badge({...s,p:null})}</div>`;
}
document.getElementById('v').innerHTML = html;
}
