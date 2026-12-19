// Plakette ↔ Bild: PNG erzeugen (Generator), Code in die PNG-Datei schreiben und wieder lesen, und eine
// unveränderte PNG-Datei der Plakette über wenige Pixel zurücklesen (Erklärungsseite, Vikunja 1396).
// Alles läuft im Browser; kein Bild verlässt den Rechner.
(() => {
// PNG doppelt so groß wie das SVG (Plakette 808 × 124): reicht für hochauflösende Bildschirme.
// Feste Größe, weil pixelLesen() genau diese Datei erwartet.
function pngBlob(svg){
  return new Promise((res, rej)=>{
    const img = new Image();
    img.onload = () => {
      const c = document.createElement('canvas'), k = 2;
      c.width = (img.naturalWidth || 200) * k; c.height = (img.naturalHeight || 200) * k;
      const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0,0,c.width,c.height); x.drawImage(img,0,0,c.width,c.height);
      c.toBlob(b => b ? res(b) : rej(new Error('PNG-Erzeugung fehlgeschlagen')), 'image/png');
    };
    img.onerror = () => rej(new Error('SVG ließ sich nicht als Bild laden'));
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  });
}
// Text in eine PNG-Datei schreiben (tEXt-Block vor dem Ende, Latin-1): so trägt die PNG-Datei den Code
// selbst (Schlüssel „Machart“), auch ohne Link daneben. Viele Plattformen entfernen solche Blöcke beim
// Hochladen; dann bleibt nur das Bild (pixelLesen).
const CRC = Array.from({length: 256}, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
const crc32 = b => { let c = ~0; for (const x of b) c = CRC[(c ^ x) & 255] ^ (c >>> 8); return ~c >>> 0; };
async function pngMitText(png, schluessel, text){
  const alt = new Uint8Array(await png.arrayBuffer()), daten = new TextEncoder().encode(schluessel + '\0' + text);   // nur ASCII
  const block = new Uint8Array(12 + daten.length), v = new DataView(block.buffer);
  v.setUint32(0, daten.length); block.set([116, 69, 88, 116], 4); block.set(daten, 8);   // Länge, „tEXt“, Inhalt
  v.setUint32(8 + daten.length, crc32(block.subarray(4, 8 + daten.length)));
  const ende = alt.length - 12;   // IEND ist immer der letzte Block, 12 Bytes
  return new Blob([alt.subarray(0, ende), block, alt.subarray(ende)], {type: 'image/png'});
}
// tEXt-Blöcke einer PNG-Datei als {Schlüssel: Text}; null, wenn es keine PNG-Datei ist
function pngText(puffer){
  const b = new Uint8Array(puffer), v = new DataView(puffer), aus = {};
  if (b.length < 8 || [137, 80, 78, 71, 13, 10, 26, 10].some((x, i) => b[i] !== x)) return null;
  for (let i = 8; i + 12 <= b.length;){
    const n = v.getUint32(i), art = String.fromCharCode(...b.subarray(i + 4, i + 8));
    if (art === 'tEXt'){
      const inhalt = b.subarray(i + 8, i + 8 + n), null0 = inhalt.indexOf(0);
      if (null0 > 0) aus[String.fromCharCode(...inhalt.subarray(0, null0))] = String.fromCharCode(...inhalt.subarray(null0 + 1));
    }
    if (art === 'IEND') break;
    i += 12 + n;
  }
  return aus;
}
// Pixel einer Bilddatei (unverändert, ohne Farbumrechnung)
async function bildDaten(blob){
  const bm = await createImageBitmap(blob, {colorSpaceConversion: 'none', premultiplyAlpha: 'none'});
  const c = document.createElement('canvas'); c.width = bm.width; c.height = bm.height;
  const x = c.getContext('2d', {willReadFrequently: true}); x.drawImage(bm, 0, 0);
  return x.getImageData(0, 0, bm.width, bm.height);
}

// Messpunkte einer unveränderten PNG-Datei der Plakette (808 × 124), gebaut von werkzeuge/messpunkte-bauen.py:
// Kontrollpunkte, die in jeder Plakette jeder Sprache dieselbe Farbe haben (Rahmen, Trennstriche, Skala im
// KI-Feld), je Bereich drei Punkte in einheitlichen Flächen (gefüllt ab Stufe 1, 2, 3) und einer für meins.
// Nicht von Hand ändern; das Werkzeug prüft alle Angaben in allen Sprachen gegen pixelLesen().
// MESSPUNKTE-ANFANG
// aus: {"app.js":"f068a7a6cd28bd8f","schrift.js":"a3664e762705fa86","bild.js":"812c8459ddeeb691"}
const MESSPUNKTE = {"breite":808,"hoehe":124,"kontrolle":[[45,56,0,0,0],[54,59,0,0,0],[69,51,0,0,0],[73,45,0,0,0],[76,57,0,0,0],[80,51,0,0,0],[84,46,0,0,0],[93,46,0,0,0],[96,62,0,0,0],[102,61,0,0,0],[108,40,0,0,0],[110,62,0,0,0],[6,16,255,255,255],[127,9,255,255,255],[241,10,255,255,255],[352,76,255,255,255],[451,14,255,255,255],[554,17,255,255,255],[682,47,255,255,255],[801,107,255,255,255]],"bereiche":[{"unten":[203,59],"mitte":[203,48],"oben":[198,34],"farbe":[224,0,43]},{"unten":[334,57],"mitte":[332,48],"oben":[322,35],"farbe":[242,85,0]},{"unten":[454,63],"mitte":[467,48],"oben":[454,34],"farbe":[0,135,58]},{"unten":[586,63],"mitte":[599,48],"oben":[586,33],"farbe":[20,51,255]}],"meins":{"punkt":[730,28],"meins":[0,0,0],"ungeprueft":[255,255,255]}};
// MESSPUNKTE-ENDE

// Stufen und eigene Sicht aus den Pixeln, oder null, wenn das Bild keine unveränderte Plakette von uns ist
// (andere Größe, umgerechnet, beschnitten, neu komprimiert): dann wird nicht geraten. Je Bereich zwei
// Pixel: erst die Mitte (ab Stufe 2), dann oben (3) oder unten (1). Die Unterpunkte zeigt das Bild nicht.
const TOLERANZ = 12, WEISS = [255, 255, 255];
function pixelLesen(img, M = MESSPUNKTE){
  if (!M || img.width !== M.breite || img.height !== M.hoehe) return null;
  const d = img.data, ist = ([x, y], f) => { const i = (y * img.width + x) * 4;
    return d[i + 3] > 250 && [0, 1, 2].every(j => Math.abs(d[i + j] - f[j]) <= TOLERANZ); };
  if (!M.kontrolle.every(([x, y, ...f]) => ist([x, y], f))) return null;
  // 1 bei Farbe eins, 0 bei Farbe null, sonst null (dann ist das Bild nicht unverändert)
  const welche = (pt, eins, null0) => { if (ist(pt, eins)) return 1; if (ist(pt, null0)) return 0; return null; };
  const stufen = [];
  for (const b of M.bereiche){
    const mitte = welche(b.mitte, b.farbe, WEISS), zweite = mitte === null ? null : welche(mitte ? b.oben : b.unten, b.farbe, WEISS);
    if (zweite === null) return null;
    stufen.push(mitte ? 2 + zweite : zweite);
  }
  const p = welche(M.meins.punkt, M.meins.meins, M.meins.ungeprueft);
  return p === null ? null : {stufen, p};
}

window.MACHART_BILD = {pngBlob, pngMitText, pngText, bildDaten, pixelLesen, MESSPUNKTE};
})();
