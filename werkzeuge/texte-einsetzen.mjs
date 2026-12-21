#!/usr/bin/env node
// Schreibt die deutschen Texte aus web/app.js fest in die Seiten (web/*.html), damit sie auch
// ohne JavaScript lesbar sind (Vikunja 1365): jedes Element mit data-t="schlüssel", den Kopf
// mit Logo (das feste rote, web/favicon.svg) und Menü, und den Seitentitel. Mit JavaScript
// ersetzt app.js das alles wie bisher, je nach gewählter Sprache.
// Elemente mit data-t sind Blätter (app.js setzt textContent): ersetzt wird nur ihr Text.
// Mit --englisch entsteht aus denselben Seiten die englische Fassung für alle Browser, die nicht
// Deutsch wollen (ruft ausgabe-bauen.py auf; nginx wählt nach Accept-Language).
// Aufruf: node werkzeuge/texte-einsetzen.mjs                  (nach jeder Änderung an T in app.js)
//         node werkzeuge/texte-einsetzen.mjs --pruefen        (Exit 1, wenn eine Seite veraltet ist)
//         node werkzeuge/texte-einsetzen.mjs --englisch ZIEL  (schreibt ZIEL/*.html, web/ bleibt)
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {WEB, EIGEN, esc, stopp, appLaden} from './app-laden.mjs';

const {T} = appLaden();
if (!T.de || !T.en) stopp('T.de oder T.en fehlt');

const logo = fs.readFileSync(path.join(WEB, 'favicon.svg'), 'utf8').trim();
const SEITEN = ['spec.html', 'statistik.html', 'kontakt.html', 'rechtliches.html'];
const menue = l => [...l.nav, l.legalNav];   // Beschriftungen zu SEITEN, wie in app.js
// Wie fill() in app.js: Titel je Seite.
// 404.html lädt kein app.js (feste Seite für jede falsche Adresse)
const titel = (l, datei) => ({'index.html': l.h1, 'spec.html': l.nav[0], 'statistik.html': l.nav[1], 'kontakt.html': l.nav[2], 'rechtliches.html': l.legalNav,
  'zeige.html': l.zeigeT, '404.html': l === T.de ? 'Seite nicht gefunden' : 'Page not found'}[datei]);

// Was nicht aus T kommt: Texte für Suchmaschinen und Link-Vorschau. Schlüssel ist der deutsche Text:
// ändert ihn jemand in der Seite, bricht der Bau ab, bis hier auch die Übersetzung stimmt
const META_EN = new Map([
  ['Welche KI-Anteile Menschen mit Machart angeben und wie sie die Angaben verwenden. Anonym gezählt, je Woche.',
    'How much AI people state with Machart and how they use the statements. Counted anonymously, per week.'],
  ['Schreib uns zu Machart: Fragen, Fehler, Ideen.',
    'Write to us about Machart: questions, mistakes, ideas.'],
  ['Lizenz, Datenschutz und Impressum von Machart. Plakette CC BY 4.0, Programmcode GNU AGPL-3.0.',
    'Licence, privacy and legal notice of Machart. Badge CC BY 4.0, program code GNU AGPL-3.0.'],
  ['Eine Angabe, wie viel KI in einem Werk steckt: in wenigen Klicks als Plakette, Satz, Link oder QR-Code.',
    'A statement of how much AI is in a work: in a few clicks as a badge, sentence, link or QR code.'],
  ['Was die Machart-Plakette bedeutet und wie man sie in Dateien, Webseiten und Programme einbaut.',
    'What the Machart badge means and how to build it into files, web pages and programs.'],
  ['Wie viel KI an diesem Werk beteiligt war. Eine Selbstauskunft; keine Garantie.',
    'How much AI was involved in this work. Self-declared; no guarantee.'],
]);
// In beiden Fassungen gleich. og:title füllt fuellen(), Bild und Bildbeschreibung sind englisch (siehe vorschau-bauen.py)
const META_NEUTRAL = ['viewport', 'robots', 'machart', 'og:title', 'og:image', 'og:image:alt', 'twitter:card'];

// Wie header() in app.js, ohne Sprachwahl (die braucht JavaScript)
const kopf = (l, seite) => `<a class="logo" href="index.html"><span class="marke" aria-hidden="true">${logo}</span><span>Machart</span></a>` +
  `<nav>${SEITEN.map((p, i) => `<a href="${p}" id="nav${i}"${p === seite ? ' aria-current="page"' : ''}>${esc(menue(l)[i])}</a>`).join('')}</nav>`;

const seiten = () => fs.readdirSync(WEB).filter(d => d.endsWith('.html')).sort();
const lesen = datei => fs.readFileSync(path.join(WEB, datei), 'utf8');

// Ersetzt genau eine Stelle; keine oder mehrere: Abbruch statt still falscher Seite
function einmal(html, datei, muster, ersatz) {
  const n = [...html.matchAll(new RegExp(muster, 'g'))].length;
  if (n !== 1) stopp(`${datei}: ${muster} ${n}-mal gefunden statt einmal -- werkzeuge/texte-einsetzen.mjs anpassen`);
  return html.replace(muster, ersatz);
}

// Eine Seite mit den Texten aus l (T.de oder T.en)
function fuellen(html, datei, l) {
  let neu = html.replace(/(<(\w+)\b[^>]*\bdata-t="([^"]+)"[^>]*>)([^<]*)(<\/\2>)/g, (m, auf, tag, k, innen, zu) => {
    const v = l[k];
    if (typeof v !== 'string') stopp(`${datei}: data-t="${k}" ist in T.${l === T.de ? 'de' : 'en'} kein Text`);
    return auf + esc(v) + zu;
  });
  neu = einmal(neu, datei, /(<header class="band top" id="top">)[\s\S]*?(<\/header>)/, (m, auf, zu) => auf + kopf(l, datei) + zu);
  neu = einmal(neu, datei, /<title>[^<]*<\/title>(?=[\s\S]*<\/head>)/, () => `<title>Machart · ${esc(titel(l, datei))}</title>`);
  // Titel der Link-Vorschau. Auf der Angabe-Seite nur der Name: der Server kennt die Angabe hinter # nicht
  if (datei !== '404.html') neu = einmal(neu, datei, /<meta property="og:title" content="[^"]*">/, () => `<meta property="og:title" content="Machart${datei === 'zeige.html' ? '' : ' · ' + esc(titel(l, datei))}">`);
  // Machart über sich selbst: überall dieselbe Angabe
  const eigene = /<meta name="machart" content="([^"]*)">/.exec(neu);
  if (eigene && eigene[1] !== EIGEN) stopp(`${datei}: <meta name="machart"> ist nicht ${EIGEN} (EIGEN in app-laden.mjs)`);
  // Elemente mit data-t, die noch Kinder haben, wären hier übersprungen worden: app.js überschriebe sie
  const rest = [...neu.matchAll(/<(\w+)\b[^>]*\bdata-t="([^"]+)"[^>]*>(?=[^<]*<(?!\/\1>))/g)].map(m => m[2]);
  if (rest.length) stopp(`${datei}: data-t mit Kindelementen (${rest.join(', ')}) -- app.js ersetzt deren Inhalt ganz`);
  return neu;
}

export function einsetzen({pruefen = false} = {}) {
  const veraltet = [];
  for (const datei of seiten()) {
    const alt = lesen(datei), neu = fuellen(alt, datei, T.de);
    if (neu !== alt) {
      veraltet.push(datei);
      if (!pruefen) fs.writeFileSync(path.join(WEB, datei), neu);
    }
  }
  if (pruefen) {
    if (veraltet.length) stopp(`Texte in ${veraltet.join(', ')} veraltet -- node werkzeuge/texte-einsetzen.mjs`);
    console.log('Texte in den Seiten aktuell');
  } else console.log(veraltet.length ? `eingesetzt: ${veraltet.join(', ')}` : 'nichts zu tun');
}

// Zweisprachige Stellen: die Seiten tragen beide Fassungen nebeneinander, deutsch zuerst. Hier
// bleibt vom Hinweis ohne JavaScript und von der 404-Seite nur der englische Absatz, und von den
// Blöcken mit data-lang ist der deutsche verborgen (app.js zeigt ihn wieder, wenn jemand Deutsch wählt).
function englisch(ziel) {
  fs.mkdirSync(ziel, {recursive: true});
  for (const datei of seiten()) {
    let neu = einmal(fuellen(lesen(datei), datei, T.en), datei, /<html lang="de">/, '<html lang="en">');
    neu = neu.replace(/<meta (?:name|property)="([^"]+)" content="([^"]*)"/g, (m, name, text) => {
      if (META_NEUTRAL.includes(name)) return m;
      const en = [...META_EN].find(([de]) => esc(de) === text)?.[1];
      if (!en) stopp(`${datei}: <meta> ${name} ohne englischen Text (META_EN in texte-einsetzen.mjs): ${text}`);
      return m.slice(0, -text.length - 1) + esc(en) + '"';
    });
    if (datei === '404.html') neu = einmal(neu, datei, /<h1>[^<]*<\/h1>\s*<p class="lead">.*?<\/p>\s*<p class="lead" lang="en"[^>]*>Page not found\. /, '<h1>Page not found</h1>\n  <p class="lead">');
    const nojs = neu.match(/<p class="lead nojs">/g)?.length || 0;
    if (nojs !== (neu.match(/<p class="lead nojs" lang="en">/g)?.length || 0)) stopp(`${datei}: Hinweis ohne JavaScript nicht in beiden Sprachen`);
    neu = neu.replace(/<p class="lead nojs">[\s\S]*?<\/p>\s*/g, '');
    neu = neu.replace(/<\w+\b[^>]*\bdata-lang="(de|en)"[^>]*>/g, (tag, s) => tag.replace(/ hidden(?=[ >])/, '').replace(/>$/, s === 'de' ? ' hidden>' : '>'));
    deutschUebrig(neu, datei);
    fs.writeFileSync(path.join(ziel, datei), neu);
  }
}

// Letzter Riegel vor dem Ausrollen: bleibt sichtbar Deutsches stehen (neuer Text ohne data-t), bricht der Bau ab.
// Ausgenommen: die verborgenen deutschen Blöcke, die Wörtertabelle der Spezifikation, der Name der Behörde
function deutschUebrig(html, datei) {
  const text = html.replace(/<!--[\s\S]*?-->|<(style|table|script)\b[\s\S]*?<\/\1>/g, ' ')
    .replace(/<\w+\b[^>]*\bdata-lang="de"[^>]*>[\s\S]*?(?=<\w+\b[^>]*\bdata-lang="en")/g, ' ')
    .replace(/<(\w+)\b[^>]*\bdata-lang="(?!de|en)\w+"[^>]* hidden>[\s\S]*?<\/\1>/g, ' ')   // weitere Sprachen (kein gleiches Element darin)
    .replace(/<[^>]*>/g, tag => ' ' + (tag.match(/ (?:title|alt|placeholder|aria-label)="[^"]*"/g) || []).join(' ') + ' ').replace(/Datenschutzbehörde/g, ' ');
  const fund = text.match(/.{0,40}(?:[äöüßÄÖÜ]|\b(?:und|der|die|das|nicht|eine?|mit|für|ist|Erklärung|Statistik|Kontakt|Rechtliches)\b).{0,40}/);
  if (fund) stopp(`${datei}: in der englischen Fassung bleibt Deutsch stehen: „${fund[0].trim()}“ -- data-t benutzen oder texte-einsetzen.mjs ergänzen`);
}

// Als Skript aufgerufen (nicht importiert von spec-bauen.mjs)
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const i = process.argv.indexOf('--englisch');
  if (i < 0) einsetzen({pruefen: process.argv.includes('--pruefen')});
  else if (process.argv[i + 1]) englisch(process.argv[i + 1]);
  else stopp('--englisch braucht einen Zielordner');
}
