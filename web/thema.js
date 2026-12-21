// Farbschema vor dem ersten Bild setzen (im <head>, nicht am Ende von <body>), sonst blitzt
// beim Laden das Schema des Geräts auf; den Knopf dazu baut app.js (Schlüssel kih-theme)
try{ const t = localStorage.getItem('kih-theme'); if (t === 'light' || t === 'dark') document.documentElement.dataset.theme = t; }catch(e){}
// Die Seiten kommen auf Deutsch oder Englisch (nginx, nach Accept-Language). Wer eine andere Sprache
// liest oder gewählt hat, sähe den Text auf langsamen Geräten kurz aufblitzen: Inhalt verbergen
// (data-warten, style.css), bis app.js übersetzt hat (es setzt dabei lang am <html>), höchstens
// 2 s, falls app.js ausbleibt. Sprachen ohne Übersetzung zeigt app.js auf Englisch.
(() => {
  const html = document.documentElement;
  let sprache = null;
  try{ sprache = localStorage.getItem('kih-lang'); }catch(e){}
  sprache = (sprache || navigator.language || 'en').slice(0, 2).toLowerCase();
  if (!/^(de|en|fr|it|es|pt|nl|pl)$/.test(sprache)) sprache = 'en';
  if (sprache === html.lang) return;
  html.dataset.warten = '';
  const zeigen = () => { delete html.dataset.warten; };
  new MutationObserver((_, o) => { o.disconnect(); zeigen(); }).observe(html, {attributeFilter: ['lang']});
  setTimeout(zeigen, 2000);
})();
