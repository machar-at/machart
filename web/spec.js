// Erklärseite: Plakette in der gewählten Sprache zeichnen und in der Navigation links den Abschnitt markieren, den man gerade liest
{
// Nur die sichtbare: gleiche Formen teilen sich die Kennung, eine verborgene davor nähme der sichtbaren die Füllung
const zeichnen = sprache => document.querySelectorAll('[data-plakette]').forEach(e =>
  { e.innerHTML = e.lang === sprache ? KIH.badge(KIH.decode(e.dataset.plakette), sprache) : ''; });
zeichnen(KIH.lang());
KIH.onLang(zeichnen);
const liste = document.querySelector('.inhalt ul');
const paare = [...liste.querySelectorAll('a')].map(a => [a, document.querySelector(a.getAttribute('href'))]);
let aktiv = null, wartet = false;
function markieren(){
  wartet = false;
  // Gelesen wird der letzte Abschnitt, der oben (120 px) schon begonnen hat. Ganz unten kommen die letzten
  // nicht mehr so weit hoch: dort gilt der angeklickte, solange man seinen Anfang sieht, sonst der letzte
  const h = innerHeight, oben = s => s.getBoundingClientRect().top;
  const unten = scrollY > 0 && scrollY + h >= document.documentElement.scrollHeight - 2;
  const geklickt = paare.find(([a, s]) => a.hash === location.hash && oben(s) > -2 && oben(s) < h);
  const neu = (unten ? geklickt || paare.at(-1) : paare.filter(([, s]) => oben(s) <= 120).at(-1) || paare[0])[0];
  if (neu === aktiv) return;
  aktiv?.removeAttribute('aria-current');
  neu.setAttribute('aria-current', 'location');
  aktiv = neu;
  // Niedriges Fenster: die Liste rollt selbst, der markierte Eintrag bleibt sichtbar
  const a = neu.getBoundingClientRect(), l = liste.getBoundingClientRect();
  if (a.top < l.top) liste.scrollTop -= l.top - a.top; else if (a.bottom > l.bottom) liste.scrollTop += a.bottom - l.bottom;
}
const bald = () => { if (!wartet){ wartet = true; requestAnimationFrame(markieren); } };
addEventListener('scroll', bald, {passive: true});
addEventListener('resize', bald);
addEventListener('hashchange', bald);
KIH.onLang(bald);
markieren();
}
