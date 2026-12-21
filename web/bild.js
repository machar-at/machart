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
const latin1 = b => new TextDecoder('latin1').decode(b);
// tEXt-Blöcke einer PNG-Datei als {Schlüssel: Text}; null, wenn es keine PNG-Datei ist
function pngText(puffer){
  const bloecke = pngBloecke(new Uint8Array(puffer)), aus = {};
  if (!bloecke) return null;
  for (const k of bloecke) if (k.art === 'tEXt'){
    const null0 = k.daten.indexOf(0);
    if (null0 > 0) aus[latin1(k.daten.subarray(0, null0))] = latin1(k.daten.subarray(null0 + 1));   // große Blöcke (ComfyUI): ohne Spread
  }
  return aus;
}
const fehler = (text, art) => Object.assign(new Error(text), {art});   // art: xmp, format, signiert, verschluesselt, laden (für die Meldung)
// Pixel einer Bilddatei (unverändert, ohne Farbumrechnung)
async function bildDaten(blob){
  const bm = await createImageBitmap(blob, {colorSpaceConversion: 'none', premultiplyAlpha: 'none'});
  const c = document.createElement('canvas'); c.width = bm.width; c.height = bm.height;
  const x = c.getContext('2d', {willReadFrequently: true}); x.drawImage(bm, 0, 0);
  return x.getImageData(0, 0, bm.width, bm.height);
}

// Messpunkte einer unveränderten PNG-Datei der Plakette (808 × 124), gebaut von werkzeuge/messpunkte-bauen.py:
// Kontrollpunkte, die in jeder Plakette jeder Sprache dieselbe Farbe haben (Rahmen, schwarzes
// KI-Feld mit Skala, weiße Flächen), je Bereich drei Punkte in einheitlichen Flächen (gefüllt ab Stufe 1, 2, 3) und einer für meins.
// Nicht von Hand ändern; das Werkzeug prüft alle Angaben in allen Sprachen gegen pixelLesen().
// MESSPUNKTE-ANFANG
// aus: {"app.js":"2717728a13f7fb0f","schrift.js":"a3664e762705fa86","bild.js":"ee6e99571c4d88ac"}
const MESSPUNKTE = {"breite":808,"hoehe":124,"kontrolle":[[8,15,0,0,0],[15,53,0,0,0],[25,19,0,0,0],[35,11,0,0,0],[45,92,0,0,0],[55,76,0,0,0],[69,20,0,0,0],[82,71,0,0,0],[93,16,0,0,0],[104,8,0,0,0],[114,108,0,0,0],[121,115,0,0,0],[46,57,255,255,255],[224,34,255,255,255],[297,23,255,255,255],[397,27,255,255,255],[502,86,255,255,255],[602,109,255,255,255],[694,86,255,255,255],[801,107,255,255,255]],"bereiche":[{"unten":[203,59],"mitte":[203,48],"oben":[198,34],"farbe":[224,0,43]},{"unten":[334,57],"mitte":[332,48],"oben":[322,35],"farbe":[242,85,0]},{"unten":[454,63],"mitte":[467,48],"oben":[454,34],"farbe":[0,135,58]},{"unten":[586,63],"mitte":[599,48],"oben":[586,33],"farbe":[20,51,255]}],"meins":{"punkt":[730,28],"meins":[0,0,0],"ungeprueft":[255,255,255]}};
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

// --- Angabe in ein eigenes Bild schreiben (XMP, Vikunja 1380) -----------------------------------------------
// In die Datei kommen die Angabe selbst (machart:code, machart:link) und, wenn KI an den Pixeln beteiligt war,
// der IPTC-Quelltyp (Iptc4xmpExt:DigitalSourceType). Die Bilddaten bleiben Byte für Byte gleich: nur ein
// Metadatenblock wird eingefügt oder ersetzt; vorhandenes XMP (Urheber, Kamera …) bleibt erhalten.
const NS = {m: 'https://machar.at/ns/v1#', iptc: 'http://iptc.org/std/Iptc4xmpExt/2008-02-29/',
            rdf: 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', x: 'adobe:ns:meta/'};
const QUELLTYP = 'http://cv.iptc.org/newscodes/digitalsourcetype/';
const EIGENE_TYPEN = ['trainedAlgorithmicMedia', 'compositeWithTrainedAlgorithmicMedia', 'algorithmicallyEnhanced'].map(t => QUELLTYP + t);
// IPTC-Quelltyp aus der Angabe (Spezifikation „Images“): Inhalt zählt fürs Bild, wenn der Unterpunkt Bilder
// gesetzt ist oder gar keiner bei Inhalt; Schliff 2–3 zählt fürs Bild, außer der Unterpunkt Übersetzung zeigt
// auf Text. Ohne KI an den Pixeln: null, der vorhandene Wert (Kamera, Zeichnung) bleibt.
// medien: welche Unterpunkte des Inhalts zählen (2 Bilder; für Video 2|8 Bilder oder Ton, für reinen Ton 8)
function quellTyp(st, medien = 2){
  const inhalt = st.c[2], schliff = st.c[3], bild = (st.k & 15) === 0 || (st.k & medien);
  if (bild && inhalt === 3) return QUELLTYP + 'trainedAlgorithmicMedia';
  if (bild && inhalt === 2) return QUELLTYP + 'compositeWithTrainedAlgorithmicMedia';
  if (schliff >= 2 && !(st.k & 16)) return QUELLTYP + 'algorithmicallyEnhanced';
  return null;
}
// XMP-Paket: vorhandenes ergänzen (alte Machart-Angaben und, falls wir einen setzen, den alten Quelltyp
// entfernen) oder neu anlegen
function xmpMitAngabe(alt, code, link, typ){
  // nur die xpacket-Anweisungen weg, der Rest bleibt (auch ältere Wurzeln wie x:xapmeta); lässt sich vorhandenes
  // XMP nicht lesen, lieber abbrechen als Urheber und Rechte still zu überschreiben
  let doc = alt ? new DOMParser().parseFromString(alt.replace(/<\?xpacket[^>]*\?>/g, '').trim(), 'application/xml') : null;
  if (doc && (doc.getElementsByTagName('parsererror').length || !doc.getElementsByTagNameNS(NS.rdf, 'RDF').length))
    throw fehler('vorhandenes XMP nicht lesbar', 'xmp');
  if (!doc) doc = new DOMParser().parseFromString(`<x:xmpmeta xmlns:x="${NS.x}"><rdf:RDF xmlns:rdf="${NS.rdf}"/></x:xmpmeta>`, 'application/xml');
  const rdf = doc.getElementsByTagNameNS(NS.rdf, 'RDF')[0];
  // Eigenschaft entfernen, als Element und als Attribut; passt: nur bestimmte Werte
  const weg = (ns, name, passt = () => true) => {
    for (const e of [...doc.getElementsByTagNameNS(ns, name)]) if (passt(e.textContent.trim())) e.remove();
    for (const d of doc.getElementsByTagNameNS(NS.rdf, 'Description'))
      if (d.hasAttributeNS(ns, name) && passt(d.getAttributeNS(ns, name))) d.removeAttributeNS(ns, name);
  };
  // auch im XML-Namensraum ohne #, leicht zu verwechseln: sonst bliebe die alte Angabe neben der neuen stehen
  for (const ns of [NS.m, NS.m.slice(0, -1)]) for (const name of ['code', 'link']) weg(ns, name);
  // neuer Quelltyp ersetzt jeden alten; ohne neuen fallen nur unsere eigenen KI-Werte weg, Kamera-Werte bleiben
  weg(NS.iptc, 'DigitalSourceType', typ ? undefined : w => EIGENE_TYPEN.includes(w));
  // leer gewordene Beschreibungen aufräumen (nur rdf:about und Namensräume übrig, keine Kinder)
  for (const beschr of [...doc.getElementsByTagNameNS(NS.rdf, 'Description')])
    if (!beschr.children.length && [...beschr.attributes].every(a => a.name === 'rdf:about' || a.name.startsWith('xmlns'))) beschr.remove();
  const d = doc.createElementNS(NS.rdf, 'rdf:Description'), XMLNS = 'http://www.w3.org/2000/xmlns/';
  d.setAttributeNS(NS.rdf, 'rdf:about', '');
  d.setAttributeNS(XMLNS, 'xmlns:machart', NS.m);
  if (typ) d.setAttributeNS(XMLNS, 'xmlns:Iptc4xmpExt', NS.iptc);
  const feld = (ns, name, wert) => { const e = doc.createElementNS(ns, name); e.textContent = wert; d.append(e); };
  feld(NS.m, 'machart:code', code); feld(NS.m, 'machart:link', link);
  if (typ) feld(NS.iptc, 'Iptc4xmpExt:DigitalSourceType', typ);
  rdf.append(d);
  return '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>' + new XMLSerializer().serializeToString(doc) + '<?xpacket end="w"?>';
}
const XMP_JPEG = 'http://ns.adobe.com/xap/1.0/\0', XMP_PNG = 'XML:com.adobe.xmp';
const utf8 = t => new TextEncoder().encode(t), text = b => new TextDecoder().decode(b), XMP_JPEG_KOPF = utf8(XMP_JPEG);
// das XMP-Segment (APP1 mit Adobe-Kopf) einer JPEG-Datei, oder undefined
const jpegXmpSegment = (b, seg) => seg.find(s => s.marker === 0xe1 && XMP_JPEG_KOPF.every((x, i) => b[s.start + 4 + i] === x));
// JPEG: Segmente bis zum Bildbeginn (SOS); [{start, ende, marker}]
function jpegSegmente(b){
  if (b[0] !== 0xff || b[1] !== 0xd8) return null;
  const seg = [];
  for (let i = 2; i + 4 <= b.length && b[i] === 0xff;){
    const marker = b[i + 1], ende = i + 2 + (b[i + 2] << 8 | b[i + 3]);
    seg.push({start: i, ende, marker});
    if (marker === 0xda) break;   // ab hier Bilddaten
    i = ende;
  }
  return seg;
}
// PNG: Blöcke; [{start, ende, art, daten}]
function pngBloecke(b){
  if (b.length < 8 || [137, 80, 78, 71, 13, 10, 26, 10].some((x, i) => b[i] !== x)) return null;
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength), aus = [];
  for (let i = 8; i + 12 <= b.length;){
    const n = v.getUint32(i), art = String.fromCharCode(...b.subarray(i + 4, i + 8));
    aus.push({start: i, ende: i + 12 + n, art, daten: b.subarray(i + 8, i + 8 + n)});
    if (art === 'IEND') break;
    i += 12 + n;
  }
  return aus;
}
async function inflate(b){ return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer()); }
// XMP aus einem iTXt-Block (Schlüssel XML:com.adobe.xmp), auch komprimiert
async function pngXmp(daten){
  const k = daten.indexOf(0);
  if (k < 0 || latin1(daten.subarray(0, k)) !== XMP_PNG) return null;
  const komprimiert = daten[k + 1], rest = daten.subarray(k + 3), l1 = rest.indexOf(0), l2 = rest.indexOf(0, l1 + 1);
  const inhalt = rest.subarray(l2 + 1);
  if (!komprimiert) return text(inhalt);
  try { return text(await inflate(inhalt)); }
  catch { throw fehler('XMP nicht entpackbar', 'xmp'); }
}
const CODE_IM = /(?<![0-9a-z])v1-a[0-3]{4}-d[0-9a-f]{1,2}-m[01](?![0-9a-z])/i;   // wie CODE_IM_TEXT in app.js
const codeIn = t => (CODE_IM.exec(t || '') || [''])[0].toLowerCase();
// Angabe aus den eigenen XMP-Feldern machart:link und machart:code (als Element oder Attribut), sonst null. Meist der
// Link; widersprechen sich beide, gilt der Code (so steht es in der Spezifikation). Ein Feld ohne lesbaren Code zählt nicht.
function angabeAusXmp(xmp){
  const feld = name => { const m = new RegExp(`<machart:${name}>([^<]+)<|\\smachart:${name}\\s*=\\s*(["'])(.*?)\\2`).exec(xmp), w = m && (m[1] || m[3]).trim(); return codeIn(w) && w; };
  const code = feld('code'), link = feld('link');
  return (link && (!code || codeIn(link) === codeIn(code)) ? link : code) || null;
}
// XMP einer JPEG- oder PNG-Datei als Text, oder null
async function xmpLesen(puffer){
  const b = new Uint8Array(puffer), seg = jpegSegmente(b);
  if (seg){
    const s = jpegXmpSegment(b, seg);
    return s ? text(b.subarray(s.start + 4 + XMP_JPEG_KOPF.length, s.ende)) : null;
  }
  for (const k of pngBloecke(b) || []) if (k.art === 'iTXt'){ const x = await pngXmp(k.daten); if (x !== null) return x; }
  return null;
}
// Die Datei mit der Angabe darin; Fehler, wenn sie weder JPEG noch PNG ist oder das XMP nicht in einen Block passt.
// quelle: dieselbe Datei als Blob; dann bestehen die unveränderten Teile aus Ausschnitten davon statt aus Kopien.
async function angabeInBild(puffer, code, link, typ, quelle){
  const b = new Uint8Array(puffer), xmp = utf8(xmpMitAngabe(await xmpLesen(puffer), code, link, typ));
  const teil = (a, e) => quelle ? quelle.slice(a, e) : b.subarray(a, e);
  const seg = jpegSegmente(b);
  if (seg){
    const laenge = 2 + XMP_JPEG_KOPF.length + xmp.length;
    if (laenge > 0xffff) throw fehler('XMP zu groß für JPEG', 'xmp');
    const neu = new Uint8Array([0xff, 0xe1, laenge >> 8, laenge & 255, ...XMP_JPEG_KOPF, ...xmp]);
    const alt = jpegXmpSegment(b, seg);
    // ersetzen, sonst nach APP0/APP1 (JFIF, Exif) am Anfang einfügen
    const vor = alt ? alt.start : (seg.find(s => s.marker !== 0xe0 && s.marker !== 0xe1) || {start: 2}).start;
    return new Blob([teil(0, vor), neu, teil(alt ? alt.ende : vor)], {type: 'image/jpeg'});
  }
  const bloecke = pngBloecke(b);
  if (!bloecke) throw fehler('weder JPEG noch PNG', 'format');
  const daten = new Uint8Array([...utf8(XMP_PNG), 0, 0, 0, 0, 0, ...xmp]);   // Schlüssel, unkomprimiert, ohne Sprache
  const block = new Uint8Array(12 + daten.length), v = new DataView(block.buffer);
  v.setUint32(0, daten.length); block.set([105, 84, 88, 116], 4); block.set(daten, 8);   // „iTXt“
  v.setUint32(8 + daten.length, crc32(block.subarray(4, 8 + daten.length)));
  const xmpBloecke = [];
  for (const k of bloecke) if (k.art === 'iTXt' && await pngXmp(k.daten) !== null) xmpBloecke.push(k);
  // neuer Block gleich hinter IHDR (immer der erste); alte XMP-Blöcke (alle dahinter) fallen weg
  const nachIhdr = bloecke[0].ende, teile = [teil(0, nachIhdr), block];
  let pos = nachIhdr;
  for (const k of xmpBloecke){ teile.push(teil(pos, k.start)); pos = k.ende; }
  teile.push(teil(pos));
  return new Blob(teile, {type: 'image/png'});
}

// Dokumente (dokument.js) erst laden, wenn jemand eins wählt. Den Namen nennt die Seite in <link rel="machart-dokument">:
// der Bau (ausgabe-bauen.py) setzt dort den Namen mit Prüfsumme ein; unbekannte rel lädt der Browser nicht.
let dok = null;
function dokument(){
  return dok ||= new Promise((ok, nein) => {
    const s = document.createElement('script');
    s.src = document.querySelector('link[rel="machart-dokument"]').href;
    const scheitern = t => { dok = null; s.remove(); nein(fehler(t, 'laden')); };   // beim nächsten Mal neu versuchen
    // geladen, aber beim Ausführen gescheitert: nicht als Erfolg merken
    s.onload = () => window.MACHART_DOK ? ok(window.MACHART_DOK) : scheitern('dokument.js ohne MACHART_DOK');
    s.onerror = () => scheitern('dokument.js nicht geladen');
    document.head.append(s);
  });
}

window.MACHART_BILD = {pngBlob, pngMitText, pngText, bildDaten, pixelLesen, MESSPUNKTE, quellTyp, xmpLesen, angabeAusXmp, CODE_IM, codeIn, xmpMitAngabe, angabeInBild, crc32, fehler, dokument};
})();
