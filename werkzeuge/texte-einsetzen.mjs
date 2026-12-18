#!/usr/bin/env node
// Schreibt die deutschen Texte aus web/app.js fest in die Seiten (web/*.html), damit sie auch
// ohne JavaScript lesbar sind (Vikunja 1365): jedes Element mit data-t="schlüssel", den Kopf
// mit Logo (das feste rote, web/favicon.svg) und Menü, und den Seitentitel. Mit JavaScript
// ersetzt app.js das alles wie bisher, je nach gewählter Sprache.
// Elemente mit data-t sind Blätter (app.js setzt textContent): ersetzt wird nur ihr Text.
// Aufruf: node werkzeuge/texte-einsetzen.mjs            (nach jeder Änderung an T in app.js)
//         node werkzeuge/texte-einsetzen.mjs --pruefen  (Exit 1, wenn eine Seite veraltet ist)
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {WEB, stopp, appLaden} from './app-laden.mjs';

const de = appLaden().T.de;
if (!de) stopp('T.de fehlt');

const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const logo = fs.readFileSync(path.join(WEB, 'favicon.svg'), 'utf8').trim();
const SEITEN = ['statistik.html', 'kontakt.html', 'rechtliches.html'];
const MENUE = [...de.nav, de.legalNav];   // Beschriftungen zu SEITEN, wie in app.js
// Wie fill() in app.js: Titel je Seite (die Startseite heißt nur „Machart“)
const TITEL = {'statistik.html': de.nav[0], 'kontakt.html': de.nav[1], 'rechtliches.html': de.legalNav, 'spec.html': de.agents, 'zeige.html': de.checkHead,
               '404.html': 'Seite nicht gefunden'};   // 404.html lädt kein app.js (feste Seite für jede falsche Adresse)

// Wie header() in app.js, ohne Sprachwahl (die braucht JavaScript)
const kopf = seite => `<a class="logo" href="index.html"><span class="marke" aria-hidden="true">${logo}</span><span>Machart</span></a>` +
  `<nav>${SEITEN.map((p, i) => `<a href="${p}" id="nav${i}"${p === seite ? ' aria-current="page"' : ''}>${esc(MENUE[i])}</a>`).join('')}</nav>`;

export function einsetzen({pruefen = false} = {}) {
  const veraltet = [];
  for (const datei of fs.readdirSync(WEB).filter(d => d.endsWith('.html')).sort()) {
    const pfad = path.join(WEB, datei), alt = fs.readFileSync(pfad, 'utf8');
    let neu = alt.replace(/(<(\w+)\b[^>]*\bdata-t="([^"]+)"[^>]*>)([^<]*)(<\/\2>)/g, (m, auf, tag, k, innen, zu) => {
      const v = de[k];
      if (typeof v !== 'string') stopp(`${datei}: data-t="${k}" ist in T.de kein Text`);
      return auf + esc(v) + zu;
    });
    neu = neu.replace(/(<header class="band top" id="top">)[\s\S]*?(<\/header>)/, (m, auf, zu) => auf + kopf(datei) + zu);
    neu = neu.replace(/<title>[^<]*<\/title>/, `<title>${esc(TITEL[datei] ? 'Machart · ' + TITEL[datei] : 'Machart')}</title>`);
    // Elemente mit data-t, die noch Kinder haben, wären hier übersprungen worden: app.js überschriebe sie
    const rest = [...neu.matchAll(/<(\w+)\b[^>]*\bdata-t="([^"]+)"[^>]*>(?=[^<]*<(?!\/\1>))/g)].map(m => m[2]);
    if (rest.length) stopp(`${datei}: data-t mit Kindelementen (${rest.join(', ')}) -- app.js ersetzt deren Inhalt ganz`);
    if (neu !== alt) {
      veraltet.push(datei);
      if (!pruefen) fs.writeFileSync(pfad, neu);
    }
  }
  if (pruefen) {
    if (veraltet.length) stopp(`Texte in ${veraltet.join(', ')} veraltet -- node werkzeuge/texte-einsetzen.mjs`);
    console.log('Texte in den Seiten aktuell');
  } else console.log(veraltet.length ? `eingesetzt: ${veraltet.join(', ')}` : 'nichts zu tun');
}

// Als Skript aufgerufen (nicht importiert von spec-bauen.mjs)
if (process.argv[1] === fileURLToPath(import.meta.url)) einsetzen({pruefen: process.argv.includes('--pruefen')});
