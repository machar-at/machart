// Lädt web/app.js ohne Browser (node vm) und gibt window.KIH zurück: T, encode, sentence, …
// Gemeinsam für spec-bauen.mjs und texte-einsetzen.mjs, damit beide dasselbe app.js sehen.
// Jeder Fehler ist hart: eine stille Rückfallebene baute sonst veraltete Dateien.
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import {fileURLToPath} from 'node:url';

export const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'web');
export const SITE = 'https://machar.at/';
export const QUELLE = 'https://github.com/machar-at/machart';   // öffentliche Kopie des Quellcodes
export const EIGEN = 'v1-a2333-d15-m1';   // Machart über sich selbst (im Kopf der Seiten, in der Erklärung, im README)
export const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
export const stopp = text => { console.error('FEHLER ' + text); process.exit(1); };

export function appLaden() {
  const quelle = fs.readFileSync(path.join(WEB, 'app.js'), 'utf8');
  // Ohne den Start am Ende (header(); fill();): die brauchen ein echtes document
  const ohneStart = quelle.replace(/header\(\);\s*fill\(\);\s*\}\)\(\);\s*$/, '})();');
  if (ohneStart === quelle) stopp('app.js endet nicht mehr mit "header(); fill(); })();" -- werkzeuge/app-laden.mjs anpassen');
  const leer = () => null;
  const fenster = {document: {getElementById: leer, querySelectorAll: () => [], documentElement: {dataset: {}, removeAttribute: leer},
                              body: {dataset: {}}, createElement: () => ({getContext: () => ({measureText: () => ({width: 0})})})},
                   localStorage: {getItem: leer, setItem: leer}, navigator: {language: 'de'}, location: {origin: '', pathname: '/'},
                   addEventListener: leer, console};
  fenster.window = fenster;
  const schrift = fs.readFileSync(path.join(WEB, 'schrift.js'), 'utf8');   // Buchstaben der Plakette, für badge()
  try { vm.createContext(fenster); vm.runInContext(schrift, fenster); vm.runInContext(ohneStart, fenster); } catch (e) { stopp('app.js laeuft im vm nicht: ' + e.message); }
  if (!fenster.KIH || !fenster.KIH.T) stopp('window.KIH ohne T');
  return fenster.KIH;
}
