// Angabe in Dokumente und Ton schreiben und daraus lesen (Vikunja 1393): PDF, Word, PowerPoint, Excel (Office Open
// XML), OpenDocument, MP3, MP4 (auch MOV, M4A), WebM und MKV. Wird erst geladen, wenn jemand eine solche Datei wählt (bild.js: dokument()). Alles im Browser.
// Feld: benutzerdefinierte Eigenschaft „Machart“ (MP3: ID3-Frame TXXX „Machart“, PDF: /Machart im Info-Wörterbuch
// und XMP wie beim Bild; MP4: XMP-Block; WebM/MKV: Tag MACHART) mit dem Link (trägt den Code und erklärt sich selbst).
(() => {
const {crc32, fehler} = MACHART_BILD;   // web/bild.js
const utf8 = t => new TextEncoder().encode(t), text = b => new TextDecoder().decode(b);
const NAME = 'Machart';
// Alles arbeitet auf der Datei (Blob) selbst und liest nur die Stellen, die es braucht: auch ein Podcast oder eine
// Präsentation mit Video kommt nie ganz in den Speicher. Unveränderte Teile gehen als Ausschnitt der Datei ins Ergebnis.
const bytes = async blob => new Uint8Array(await blob.arrayBuffer());
const lies = (datei, ab, n) => bytes(datei.slice(ab, ab + n));
// Wer kein eigenes Feld setzen kann (Lightroom, GIMP, viele Tag-Editoren), schreibt den Link in Beschreibung, Kommentar
// oder Stichwörter. Gelesen wird darum, wenn das eigene Feld fehlt, auch dort: nur der volle Link oder der genaue Code
// (so eindeutig, dass ein Treffer kein Zufall ist). Andere Werkzeuge legen auch das eigene Feld anderswo ab (ffmpeg, iTunes).
const CODE_TEXT = /(?:https:\/\/machar\.at\/zeige\.html#)?(?<![0-9a-z])v1-a[0-3]{4}-d[0-9a-f]{1,2}-m[01](?![0-9a-z])/i;
const imText = (...texte) => { for (const t of texte){ const m = t && CODE_TEXT.exec(t); if (m) return m[0]; } return null; };

// ---- ZIP: lesen, einzelne Einträge ersetzen; unveränderte bleiben gepackt, wie sie sind ----
// Packen und Entpacken macht der Browser (deflate-raw); ZIP64, verschlüsselte Einträge und fremde Packverfahren nicht.
const strom = (b, s) => new Response(new Blob([b]).stream().pipeThrough(s)).arrayBuffer().then(x => new Uint8Array(x));
// Gelesen werden nur das Ende (Verzeichnis) und die lokalen Köpfe; die gepackten Daten bleiben Ausschnitte der Datei
async function zipLesen(datei){
  const ab = Math.max(0, datei.size - 22 - 0xffff), b = await lies(datei, ab, datei.size - ab), v = new DataView(b.buffer);
  let e = -1;
  for (let i = b.length - 22; i >= 0; i--) if (v.getUint32(i, true) === 0x06054b50){ e = i; break; }
  if (e < 0) throw fehler('kein ZIP', 'format');
  if (e >= 20 && v.getUint32(e - 20, true) === 0x07064b50) throw fehler('ZIP64', 'format');
  const anzahl = v.getUint16(e + 10, true), vg = v.getUint32(e + 12, true), vo = v.getUint32(e + 16, true);
  if (vo + vg > ab + e) throw fehler('ZIP-Verzeichnis kaputt', 'format');
  const vb = await lies(datei, vo, vg), vv = new DataView(vb.buffer), eintraege = [], namen = new Set();
  let p = 0;
  for (let i = 0; i < anzahl; i++){
    if (p + 46 > vb.length || vv.getUint32(p, true) !== 0x02014b50) throw fehler('ZIP-Verzeichnis kaputt', 'format');
    const n = vv.getUint16(p + 28, true), x = vv.getUint16(p + 30, true), k = vv.getUint16(p + 32, true);
    const name = text(vb.subarray(p + 46, p + 46 + n));
    // doppelt (ohne Groß und klein, wie zipSuchen): Leser wären sich uneins, welcher gilt
    if (namen.has(name.toLowerCase())) throw fehler('Eintrag doppelt: ' + name, 'format');
    namen.add(name.toLowerCase());
    eintraege.push({name, flags: vv.getUint16(p + 8, true), methode: vv.getUint16(p + 10, true), lh: vv.getUint32(p + 42, true),
                    groesse: vv.getUint32(p + 20, true), verz: vb.subarray(p, p + 46 + n + x + k)});
    p += 46 + n + x + k;
  }
  return {datei, eintraege, kommentar: b.subarray(e + 22, e + 22 + v.getUint16(e + 20, true))};
}
// Gepackte Daten eines Eintrags als Ausschnitt der Datei; der lokale Kopf (30 Byte) sagt, wo sie anfangen. Erst bei Bedarf
// gelesen: erkannt und gelesen werden nur wenige Einträge, auch wenn das ZIP Tausende hat.
async function gepackt(zip, e){
  if (!e.gepackt){
    const k = await lies(zip.datei, e.lh, 30), kv = new DataView(k.buffer);
    if (k.length < 30 || kv.getUint32(0, true) !== 0x04034b50) throw fehler('ZIP-Eintrag kaputt', 'format');
    const daten = e.lh + 30 + kv.getUint16(26, true) + kv.getUint16(28, true);
    if (daten + e.groesse > zip.datei.size) throw fehler('ZIP-Eintrag kaputt', 'format');
    e.gepackt = zip.datei.slice(daten, daten + e.groesse);
  }
  return e.gepackt;
}
// Eintrag nach Namen, ohne Groß und klein (OPC-Teilnamen sind es auch); der echte Name steht in e.name
const zipSuchen = (zip, name) => zip.eintraege.find(e => e.name.toLowerCase() === name.toLowerCase());
async function zipEintrag(zip, name){
  const e = zipSuchen(zip, name);
  if (!e) return null;
  if (e.flags & 1) throw fehler('verschlüsselt', 'verschluesselt');
  if (e.methode === 0) return bytes(await gepackt(zip, e));
  if (e.methode === 8) return strom(await gepackt(zip, e), new DecompressionStream('deflate-raw'));
  throw fehler('Packverfahren ' + e.methode, 'format');
}
// Neue ZIP-Datei: neu = {name: Uint8Array}; ersetzt gleichnamige Einträge (ohne Groß und klein) an ihrer Stelle, neue ans Ende.
// Lokale Köpfe entstehen aus dem Verzeichnis (ohne Datendeskriptor, Bit 3 aus); dessen Extras und Kommentare bleiben.
async function zipSchreiben(zip, neu, typ){
  const teile = [], verz = [];
  let pos = 0;
  // Verzeichniseintrag übernehmen (Bit 3 aus, neuer Versatz); der lokale Kopf sind dessen Felder 6–29, ohne Extras
  const anhaengen = (eintragVerz, gepackt) => {
    const d = new Uint8Array(eintragVerz), dv = new DataView(d.buffer), n = dv.getUint16(28, true);
    dv.setUint16(8, dv.getUint16(8, true) & ~8, true); dv.setUint32(42, pos, true);
    const k = new Uint8Array(30 + n), kv = new DataView(k.buffer);
    k.set(d.subarray(6, 30), 4); k.set(d.subarray(46, 46 + n), 30);
    kv.setUint32(0, 0x04034b50, true); kv.setUint16(4, 20, true);
    teile.push(k, gepackt); verz.push(d); pos += k.length + (gepackt.size ?? gepackt.length);   // Blob-Ausschnitt oder neu gepackt
  };
  const jetzt = new Date(), zeit = jetzt.getHours() << 11 | jetzt.getMinutes() << 5 | jetzt.getSeconds() >> 1,
        datum = (jetzt.getFullYear() - 1980) << 9 | (jetzt.getMonth() + 1) << 5 | jetzt.getDate();
  const eintrag = async (name, daten) => {
    const gepackt = await strom(daten, new CompressionStream('deflate-raw')), nameB = utf8(name);
    const d = new Uint8Array(46 + nameB.length), v = new DataView(d.buffer);
    v.setUint32(0, 0x02014b50, true); v.setUint16(4, 20, true); v.setUint16(6, 20, true); v.setUint16(8, 0x800, true);   // UTF-8-Namen
    v.setUint16(10, 8, true); v.setUint16(12, zeit, true); v.setUint16(14, datum, true); v.setUint32(16, crc32(daten), true);
    v.setUint32(20, gepackt.length, true); v.setUint32(24, daten.length, true); v.setUint16(28, nameB.length, true);
    d.set(nameB, 46);
    anhaengen(d, gepackt);
  };
  // ohne Groß und klein wie zipSuchen: ersetzt wird unter dem Namen, den der Eintrag schon hat (sonst gäbe es ihn doppelt)
  const offen = new Map(Object.entries(neu).map(([n, d]) => [n.toLowerCase(), [n, d]]));
  // lokale Köpfe in Gruppen zu 256 lesen: schnell, aber nie Zehntausende Lesevorgänge auf einmal
  for (let i = 0; i < zip.eintraege.length; i += 256) await Promise.all(zip.eintraege.slice(i, i + 256).map(e => gepackt(zip, e)));
  for (const e of zip.eintraege){
    const k = e.name.toLowerCase();
    if (offen.has(k)){ await eintrag(e.name, offen.get(k)[1]); offen.delete(k); }
    else anhaengen(e.verz, e.gepackt);
  }
  for (const [name, daten] of offen.values()) await eintrag(name, daten);
  const groesse = verz.reduce((s, d) => s + d.length, 0), ende = new Uint8Array(22 + zip.kommentar.length), v = new DataView(ende.buffer);
  if (verz.length > 0xffff || pos + groesse > 0xffffffff) throw fehler('zu groß für ZIP ohne ZIP64', 'format');
  v.setUint32(0, 0x06054b50, true); v.setUint16(8, verz.length, true); v.setUint16(10, verz.length, true);
  v.setUint32(12, groesse, true); v.setUint32(16, pos, true); v.setUint16(20, zip.kommentar.length, true); ende.set(zip.kommentar, 22);
  return new Blob([...teile, ...verz, ende], {type: typ});
}

// ---- XML ----
const xml = t => { const d = new DOMParser().parseFromString(t, 'application/xml');
  if (d.getElementsByTagName('parsererror').length) throw fehler('XML nicht lesbar', 'format'); return d; };
const XML_KOPF = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
// Chromium und Firefox geben die Deklaration eines eingelesenen Dokuments mit aus, Safari nicht: immer genau eine
const xmlBytes = d => utf8(XML_KOPF + new XMLSerializer().serializeToString(d).replace(/^<\?xml[^>]*\?>\s*/, ''));

// ---- Office Open XML (docx, pptx, xlsx): docProps/custom.xml ----
const OX = {
  ct: 'http://schemas.openxmlformats.org/package/2006/content-types',
  rel: 'http://schemas.openxmlformats.org/package/2006/relationships',
  cp: 'http://schemas.openxmlformats.org/officeDocument/2006/custom-properties',
  vt: 'http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes',
  typ: 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties',
  sig: 'http://schemas.openxmlformats.org/package/2006/relationships/digital-signature/origin',
  mime: 'application/vnd.openxmlformats-officedocument.custom-properties+xml',
  fmtid: '{D5CDD505-2E9C-101B-9397-08002B2CF9AE}',
};
// Hauptteil → [Art, MIME-Typ]
const OOXML = {'word/document.xml': ['docx', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
  'ppt/presentation.xml': ['pptx', 'application/vnd.openxmlformats-officedocument.presentationml.presentation'],
  'xl/workbook.xml': ['xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet']};
// Paketverweise (_rels/.rels): Pfad von custom.xml (Target ohne / oder ./ davor, sonst der übliche), ob es einen
// Verweis gibt und ob das Paket signiert ist. Strict-OOXML hat eigene Namensräume: nicht unterstützt.
async function ooxmlPaket(zip){
  const rels = await zipEintrag(zip, '_rels/.rels');
  if (!rels) throw fehler('ohne _rels/.rels', 'format');
  const doc = xml(text(rels)), alle = [...doc.getElementsByTagNameNS(OX.rel, 'Relationship')], typ = r => r.getAttribute('Type') || '';
  if (alle.some(r => typ(r).startsWith('http://purl.oclc.org/ooxml/'))) throw fehler('Strict OOXML', 'format');
  const r = alle.find(r => typ(r) === OX.typ);
  let pfad = r ? r.getAttribute('Target').replace(/^\.?\//, '') : 'docProps/custom.xml';
  try { pfad = decodeURIComponent(pfad); } catch { /* kaputte %-Folge: so lassen */ }
  pfad = (zipSuchen(zip, pfad) || {name: pfad}).name;   // wie im ZIP geschrieben, sonst entstünde ein zweiter Eintrag
  return {rels: doc, verweis: r, pfad,
          signiert: alle.some(r => typ(r) === OX.sig) || zip.eintraege.some(e => e.name.startsWith('_xmlsignatures/'))};
}
// Office vergleicht Namen eigener Eigenschaften ohne Groß und klein
const istMachart = p => (p.getAttribute('name') || '').toLowerCase() === NAME.toLowerCase();
// Die geänderten Einträge {name: Uint8Array}
async function ooxmlNeu(zip, link){
  const pk = await ooxmlPaket(zip);
  if (pk.signiert) throw fehler('signiert', 'signiert');
  // custom.xml auch ohne Verweis lesen, wenn es sie gibt: sonst gingen ihre Eigenschaften verloren
  const neu = {}, custom = await zipEintrag(zip, pk.pfad);
  const doc = custom ? xml(text(custom)) : xml(`<Properties xmlns="${OX.cp}" xmlns:vt="${OX.vt}"/>`), wurzel = doc.documentElement;
  const props = [...wurzel.getElementsByTagNameNS(OX.cp, 'property')];
  for (const p of props) if (istMachart(p)) p.remove();
  // pid: ab 2, eindeutig im Dokument
  const pid = Math.max(1, ...props.map(p => +p.getAttribute('pid') || 0)) + 1;
  const p = doc.createElementNS(OX.cp, 'property'), wert = doc.createElementNS(OX.vt, 'vt:lpwstr');
  p.setAttribute('fmtid', OX.fmtid); p.setAttribute('pid', pid); p.setAttribute('name', NAME);
  wert.textContent = link; p.append(wert); wurzel.append(p);
  // Verweis und Inhaltstyp nur ergänzen, wo sie fehlen: höchstens ein Verweis, Teilnamen nur einmal (ohne Groß und klein)
  if (!pk.verweis){
    const rels = pk.rels, r = rels.createElementNS(OX.rel, 'Relationship');
    const ids = new Set([...rels.getElementsByTagNameNS(OX.rel, 'Relationship')].map(r => r.getAttribute('Id')));
    let id = 'rIdMachart'; for (let i = 2; ids.has(id); i++) id = 'rIdMachart' + i;
    r.setAttribute('Id', id); r.setAttribute('Type', OX.typ); r.setAttribute('Target', pk.pfad);
    rels.documentElement.append(r); neu['_rels/.rels'] = xmlBytes(rels);
  }
  const ctRoh = await zipEintrag(zip, '[Content_Types].xml');
  if (!ctRoh) throw fehler('ohne [Content_Types].xml', 'format');
  const ct = xml(text(ctRoh)), teil = '/' + pk.pfad.toLowerCase();
  if (![...ct.getElementsByTagNameNS(OX.ct, 'Override')].some(o => (o.getAttribute('PartName') || '').toLowerCase() === teil)){
    const o = ct.createElementNS(OX.ct, 'Override');
    o.setAttribute('PartName', '/' + pk.pfad); o.setAttribute('ContentType', OX.mime);
    ct.documentElement.append(o); neu['[Content_Types].xml'] = xmlBytes(ct);
  }
  neu[pk.pfad] = xmlBytes(doc);
  return neu;
}
async function ooxmlLesen(zip){
  const custom = await zipEintrag(zip, (await ooxmlPaket(zip)).pfad);
  const p = custom && [...xml(text(custom)).getElementsByTagNameNS(OX.cp, 'property')].find(istMachart);
  if (p) return p.textContent.trim();
  // sonst in Titel, Thema, Beschreibung, Stichwörtern (docProps/core.xml) und den übrigen eigenen Eigenschaften
  const core = await zipEintrag(zip, 'docProps/core.xml');
  return imText(core && text(core), custom && text(custom));
}

// ---- OpenDocument (odt, odp, ods): meta.xml, meta:user-defined ----
const OD = {office: 'urn:oasis:names:tc:opendocument:xmlns:office:1.0', meta: 'urn:oasis:names:tc:opendocument:xmlns:meta:1.0',
            manifest: 'urn:oasis:names:tc:opendocument:xmlns:manifest:1.0'};
const OD_ART = {text: 'odt', presentation: 'odp', spreadsheet: 'ods'};
const istMachartOd = u => u.getAttributeNS(OD.meta, 'name') === NAME;
async function odfNeu(zip, link){
  if (zip.eintraege.some(e => /^META-INF\/(document|macro)?signatures/.test(e.name))) throw fehler('signiert', 'signiert');
  const manifest = xml(text(await zipEintrag(zip, 'META-INF/manifest.xml') || utf8('<x/>')));
  if (manifest.getElementsByTagNameNS(OD.manifest, 'encryption-data').length) throw fehler('verschlüsselt', 'verschluesselt');
  const neu = {}, alt = await zipEintrag(zip, 'meta.xml');
  // neu angelegt mit der Version des Pakets (ODF verlangt dieselbe in allen Teilen)
  // (ODF 1.0/1.1 kennen kein manifest:version und lassen das Attribut weg)
  const version = manifest.documentElement.getAttributeNS(OD.manifest, 'version');
  const doc = alt ? xml(text(alt)) : xml(`<office:document-meta xmlns:office="${OD.office}" xmlns:meta="${OD.meta}"${version ? ` office:version="${version}"` : ''}><office:meta/></office:document-meta>`);
  let meta = doc.getElementsByTagNameNS(OD.office, 'meta')[0];
  if (!meta){ meta = doc.createElementNS(OD.office, 'office:meta'); doc.documentElement.append(meta); }
  for (const u of [...meta.getElementsByTagNameNS(OD.meta, 'user-defined')]) if (istMachartOd(u)) u.remove();
  const u = doc.createElementNS(OD.meta, 'meta:user-defined');
  u.setAttributeNS(OD.meta, 'meta:name', NAME); u.textContent = link; meta.append(u);
  neu['meta.xml'] = xmlBytes(doc);
  if (!alt){   // meta.xml neu: im Manifest eintragen
    const m = manifest.documentElement;
    if (m.localName !== 'manifest') throw fehler('ohne Manifest', 'format');
    const e = manifest.createElementNS(OD.manifest, 'manifest:file-entry');
    e.setAttributeNS(OD.manifest, 'manifest:full-path', 'meta.xml'); e.setAttributeNS(OD.manifest, 'manifest:media-type', 'text/xml');
    m.append(e); neu['META-INF/manifest.xml'] = xmlBytes(manifest);
  }
  return neu;
}
async function odfLesen(zip){
  const meta = await zipEintrag(zip, 'meta.xml');
  if (!meta) return null;
  const u = [...xml(text(meta)).getElementsByTagNameNS(OD.meta, 'user-defined')].find(istMachartOd);
  return u ? u.textContent.trim() : imText(text(meta));   // sonst Beschreibung, Stichwörter, andere eigene Eigenschaften
}

// ---- MP3: ID3v2-Tag, Frame TXXX mit der Beschreibung „Machart“ ----
// Ein vorhandenes Tag (v2.3, v2.4) bleibt mit allen Frames, nur ein alter Machart-Frame fällt weg (der erweiterte
// Kopf und die Fußzeile auch: beide freiwillig). Ohne Tag kommt ein v2.3-Tag davor (das lesen auch ältere Programme).
// Die Tondaten bleiben Byte für Byte. Nicht: v2.2 und Unsynchronisation über das ganze Tag (selten, alte Programme).
const syncsafe = (b, i) => (b[i] & 127) << 21 | (b[i + 1] & 127) << 14 | (b[i + 2] & 127) << 7 | (b[i + 3] & 127);
const syncsafeBytes = n => [n >> 21 & 127, n >> 14 & 127, n >> 7 & 127, n & 127];
// MPEG-Frame Layer III ab i, davor höchstens Nullen (manche Programme füllen hinter dem Tag auf)
function tonAb(b, i){
  while (i < b.length && b[i] === 0) i++;
  return b[i] === 0xff && (b[i + 1] & 0xe6) === 0xe2;
}
// {version, flags, groesse, ende} oder null: groesse ohne Kopf und Fußzeile, ende = erstes Byte hinter dem Tag
function id3Kopf(b){
  if (b[0] !== 0x49 || b[1] !== 0x44 || b[2] !== 0x33) return null;
  const groesse = syncsafe(b, 6);
  return {version: b[3], flags: b[5], groesse, ende: 10 + groesse + (b[5] & 0x10 ? 10 : 0)};
}
function id3Frames(b, kopf){
  if (kopf.version !== 3 && kopf.version !== 4) throw fehler('ID3v2.' + kopf.version, 'format');
  if (kopf.flags & 0x80) throw fehler('ID3 mit Unsynchronisation', 'format');
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength), ende = 10 + kopf.groesse;
  if (ende > b.length) throw fehler('ID3-Tag länger als die Datei', 'format');
  const start = 10 + (kopf.flags & 0x40 ? (kopf.version === 4 ? syncsafe(b, 10) : 4 + v.getUint32(10)) : 0);
  // Frames ablaufen; null, wenn es nicht aufgeht (falsche ID, zu lang, hinter der ersten Null nicht nur Auffüllung)
  const ablaufen = groesse => {
    const frames = [];
    let p = start;
    while (p + 10 <= ende && b[p] !== 0){
      const id = text(b.subarray(p, p + 4)), n = groesse(p + 4);
      if (!/^[A-Z0-9]{4}$/.test(id) || p + 10 + n > ende) return null;
      frames.push({id, flags: v.getUint16(p + 8), daten: b.subarray(p + 10, p + 10 + n), roh: b.subarray(p, p + 10 + n)});
      p += 10 + n;
    }
    return b.subarray(p, ende).every(x => x === 0) ? frames : null;
  };
  // v2.4: Frame-Größen syncsafe; manche Programme (iTunes) schreiben sie dort trotzdem als einfache Zahl
  const frames = (kopf.version === 4 && ablaufen(i => syncsafe(b, i))) || ablaufen(i => v.getUint32(i));
  if (!frames) throw fehler('ID3-Frames nicht lesbar', 'format');
  return frames;
}
// Kodierung (0 ISO-8859-1, 1 UTF-16 mit BOM, auch big-endian, 2 UTF-16BE, 3 UTF-8)
const id3Dekoder = (k, d) => new TextDecoder(k === 1 && d[0] === 0xfe && d[1] === 0xff ? 'utf-16be' : ['latin1', 'utf-16le', 'utf-16be', 'utf-8'][k] || 'latin1');
// TXXX: Kodierung, Beschreibung, Null(en), Wert
function txxx(f){
  const k = f.daten[0], d = f.daten.subarray(1), breit = k === 1 || k === 2;
  let i = 0;
  while (i < d.length && (d[i] || (breit && d[i + 1]))) i += breit ? 2 : 1;
  const dekoder = id3Dekoder(k, d);
  return {beschreibung: dekoder.decode(d.subarray(0, i)), wert: dekoder.decode(d.subarray(i + (breit ? 2 : 1))).replace(/\0+$/, '')};
}
// gepackte oder verschlüsselte Frames (Formatflags im unteren Byte) sind nie unsere
const istMachartTxxx = f => f.id === 'TXXX' && !(f.flags & 0xff) && txxx(f).beschreibung.toLowerCase() === NAME.toLowerCase();
// Gelesen wird nur das Tag und der Anfang der Tondaten; die Tondaten gehen als Ausschnitt der Datei ins Ergebnis
async function mp3Schreiben(datei, link){
  const kopf = id3Kopf(await lies(datei, 0, 10)), frames = kopf ? id3Frames(await lies(datei, 0, kopf.ende), kopf) : [];
  const version = kopf ? kopf.version : 3, ton = kopf ? kopf.ende : 0;
  if (!tonAb(await lies(datei, ton, 1 << 16), 0)) throw fehler('keine MP3-Tondaten', 'format');   // Nullen dazwischen bis 64 KB
  const inhalt = utf8('\0' + NAME + '\0' + link);   // Kodierung 0: Name und Link sind ASCII
  const frame = new Uint8Array(10 + inhalt.length);
  frame.set(utf8('TXXX')); frame.set(inhalt, 10);
  if (version === 4) frame.set(syncsafeBytes(inhalt.length), 4); else new DataView(frame.buffer).setUint32(4, inhalt.length);
  const behalten = frames.filter(f => !istMachartTxxx(f)).map(f => f.roh);
  // reicht die alte Auffüllung, bleibt das Tag so groß wie vorher (der Ton dann an derselben Stelle, außer es gab eine Fußzeile)
  const laenge = behalten.reduce((s, r) => s + r.length, 0) + frame.length, groesse = Math.max(laenge, kopf ? kopf.groesse : 0);
  const tagKopf = new Uint8Array([0x49, 0x44, 0x33, version, 0, 0, ...syncsafeBytes(groesse)]);
  return new Blob([tagKopf, ...behalten, frame, new Uint8Array(groesse - laenge), datei.slice(ton)], {type: 'audio/mpeg'});
}
// Text eines Frames: T… und TXXX, COMM (Kommentar), W… (Adressen); andere Frames leer
function id3Text(f){
  if (f.flags & 0xff) return '';   // gepackt oder verschlüsselt
  if (f.id[0] === 'W') return latin(f.daten);   // Adressen sind immer ISO-8859-1 (bei WXXX nur die Beschreibung nicht)
  if (f.id[0] !== 'T' && f.id !== 'COMM') return '';
  const k = f.daten[0], d = f.daten.subarray(f.id === 'COMM' ? 4 : 1);   // COMM: dazwischen 3 Byte Sprache
  return id3Dekoder(k, d).decode(d);
}
function mp3Lesen(b){
  const kopf = id3Kopf(b), frames = kopf ? id3Frames(b, kopf) : [], f = frames.find(istMachartTxxx);
  return f ? txxx(f).wert.trim() : imText(...frames.map(id3Text));   // sonst Kommentar, Adressen, andere Textfelder
}

// ---- PDF: angehängtes Update (inkrementell): Info-Eintrag /Machart und XMP (machart:code, machart:link) ----
// Das Original bleibt Byte für Byte; hinten kommen neue Fassungen von Info und Metadaten (hatte es noch keine
// Metadaten, auch vom Katalog) und ein neuer Querverweis derselben Art (Tabelle oder Strom). Gelesen werden
// Querverweis-Tabellen und -Ströme (auch gemischt), Objektströme und FlateDecode mit PNG-Prädiktoren.
// Verschlüsselte und signierte PDFs bleiben, wie sie sind; Unbekanntes wird abgelehnt, nie geraten.
const latin = b => new TextDecoder('latin1').decode(b), ascii = t => Uint8Array.from(t, z => z.charCodeAt(0));
// Wert eines Schlüssels im Wörterbuch-Text: Zahl, Verweis {num, gen} oder null (nur einfache Fälle, mehr braucht es nicht)
const zahl = (d, k) => { const m = new RegExp('/' + k + '\\s+(\\d+)(?![\\d\\s]*R\\b)').exec(d); return m ? +m[1] : null; };
const liste = (d, k) => { const m = new RegExp('/' + k + '\\s*\\[([^\\]]*)\\]').exec(d); return m ? m[1].trim().split(/\s+/).map(Number) : null; };
const verweis = (d, k) => { const m = new RegExp('/' + k + '\\s+(\\d+)\\s+(\\d+)\\s+R').exec(d); return m ? {num: +m[1], gen: +m[2]} : null; };
// Fehlt ein Ende im gelesenen Ausschnitt, liest fenster() mehr; erst am Dateiende ist es ein Formatfehler
const ohneEnde = t => Object.assign(fehler(t, 'format'), {ende: true});
// Text ab Versatz ab, so lang, dass f(text, bytes, amEnde) ihn auswerten kann (wächst ab 64 KB, nie die ganze Datei)
async function fenster(datei, ab, f){
  for (let n = 1 << 16; ; n *= 4){
    const b = await lies(datei, ab, n), amEnde = ab + n >= datei.size;
    try { return f(latin(b), b, amEnde); }
    catch (x) { if (!x.ende || amEnde) throw x; }
  }
}
// ASCII-Wort in der Datei suchen, in Stücken zu 4 MB und direkt in den Bytes (ohne Text daraus): Versatz oder -1
async function suchen(datei, wort, ab = 0){
  const w = ascii(wort), STUECK = 1 << 22;
  for (let i = ab; i < datei.size; i += STUECK - w.length){
    const b = await lies(datei, i, STUECK);
    for (let j = b.indexOf(w[0]); j >= 0 && j <= b.length - w.length; j = b.indexOf(w[0], j + 1)){
      let k = 1;
      while (k < w.length && b[j + k] === w[k]) k++;
      if (k === w.length) return i + j;
    }
  }
  return -1;
}
// Ende der Zeichenkette, die bei t[i] mit ( beginnt (Klammern darin paarweise, \ maskiert)
function klammerEnde(t, i){
  for (let k = 0, j = i; j < t.length; j++){ if (t[j] === '\\') j++; else if (t[j] === '(') k++; else if (t[j] === ')' && --k === 0) return j + 1; }
  throw ohneEnde('Zeichenkette ohne Ende');
}
// Ende des Wörterbuchs, das bei t[i] mit << beginnt (Zeichenketten, <hex> und %-Kommentare übersprungen)
function dictEnde(t, i){
  let tiefe = 0;
  while (i < t.length){
    if (t.startsWith('<<', i)){ tiefe++; i += 2; }
    else if (t.startsWith('>>', i)){ i += 2; if (--tiefe === 0) return i; }
    else if (t[i] === '(') i = klammerEnde(t, i);
    else if (t[i] === '<') i = t.indexOf('>', i) + 1 || t.length;
    else if (t[i] === '%') while (i < t.length && t[i] !== '\r' && t[i] !== '\n') i++;
    else i++;
  }
  throw ohneEnde('Wörterbuch ohne Ende');
}
// PNG-Prädiktoren rückgängig machen (je Zeile ein Filterbyte; 1 Byte je Pixel wie in Querverweis-Strömen)
function praediktor(d, spalten){
  const zeile = spalten + 1, aus = new Uint8Array(Math.floor(d.length / zeile) * spalten);
  for (let r = 0; r < aus.length / spalten; r++){
    const f = d[r * zeile], o = r * spalten;
    for (let c = 0; c < spalten; c++){
      const x = d[r * zeile + 1 + c], a = c ? aus[o + c - 1] : 0, b = r ? aus[o - spalten + c] : 0, cc = r && c ? aus[o - spalten + c - 1] : 0;
      const p = a + b - cc, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - cc);
      aus[o + c] = (x + [0, a, b, (a + b) >> 1, pa <= pb && pa <= pc ? a : pb <= pc ? b : cc][f]) & 255;
    }
  }
  return aus;
}
// Strom (Blob-Ausschnitt) entpacken
async function dekodieren(dict, daten){
  const filter = (/\/Filter\s*(\[[^\]]*\]|\/\w+)/.exec(dict) || [, ''])[1].replace(/[[\]]/g, '').trim();
  if (!filter) return bytes(daten);
  if (filter !== '/FlateDecode') throw fehler('PDF-Filter ' + filter, 'format');
  let d = await strom(daten, new DecompressionStream('deflate'));
  const pr = zahl(dict, 'Predictor');
  if (pr >= 10) d = praediktor(d, zahl(dict, 'Columns') || 1);
  else if (pr > 1) throw fehler('TIFF-Prädiktor', 'format');
  return d;
}
async function pdfOeffnen(datei){
  // startxref von hinten: meist in den letzten 2 KB, nach Auffüllung (Scanner, Archive) auch weiter vorn
  let schluss = '', sx = -1;
  for (let n = 2048; sx < 0; n = Math.min(datei.size, Math.max(1 << 20, n * 4))){
    schluss = latin(await lies(datei, Math.max(0, datei.size - n), n)); sx = schluss.lastIndexOf('startxref');
    if (sx < 0 && n >= datei.size) throw fehler('ohne startxref', 'format');
  }
  const start = parseInt(schluss.slice(sx + 9, sx + 40).trim(), 10), xref = new Map(), gesehen = new Set(), objStroeme = new Map();
  let trailer = null, trailerRoh = null, klassisch;
  // Objekt ab Versatz: {dict (Text, leer, wenn kein Wörterbuch), roh (Bytes des Wörterbuchs oder Werts), daten (Strom als Blob-Ausschnitt)}
  const objekt = async (off, num) => {
    const o = await fenster(datei, off, (t, b, amEnde) => {
      const m = /^\s*(\d+)\s+(\d+)\s+obj\b\s*/.exec(t.slice(0, 64));
      if (!m || (num !== undefined && +m[1] !== num)) throw fehler('Querverweis zeigt daneben', 'format');
      const a = m[0].length;
      if (!t.startsWith('<<', a)){ const e = t.indexOf('endobj', a); if (e < 0) throw ohneEnde('ohne endobj'); return {dict: '', roh: b.subarray(a, e)}; }
      const e = dictEnde(t, a), s = /^\s*stream[ \t]*(\r\n|\n|\r)/.exec(t.slice(e, e + 20));
      if (t.length - e < 20 && !amEnde) throw ohneEnde('Strom?');   // ob (und wie, \r oder \r\n) ein Strom folgt, steht erst dahinter
      return {dict: t.slice(a, e), roh: b.subarray(a, e), d0: s ? off + e + s[0].length : -1};
    });
    if (o.d0 < 0) return {dict: o.dict, roh: o.roh};
    const lr = verweis(o.dict, 'Length');
    let laenge = lr ? +latin((await wert(lr.num)).roh).trim() : zahl(o.dict, 'Length');
    if (!(laenge >= 0) || o.d0 + laenge > datei.size){
      const e = await suchen(datei, 'endstream', o.d0);
      if (e < 0) throw fehler('Strom ohne Ende', 'format');
      laenge = e - o.d0;
    }
    return {dict: o.dict, roh: o.roh, daten: datei.slice(o.d0, o.d0 + laenge)};
  };
  // Objekt nach Nummer, auch aus Objektströmen
  const wert = async num => {
    const x = xref.get(num);
    if (!x) throw fehler('Objekt ' + num + ' fehlt', 'format');
    if (x.off !== undefined) return objekt(x.off, num);
    if (!objStroeme.has(x.stm)){
      const s = await wert(x.stm), d = await dekodieren(s.dict, s.daten), erst = zahl(s.dict, 'First');
      const kopf = latin(d.subarray(0, erst)).trim().split(/\s+/).map(Number), lage = new Map();
      for (let i = 0; i + 1 < kopf.length; i += 2) lage.set(kopf[i], [erst + kopf[i + 1], erst + (i + 3 < kopf.length ? kopf[i + 3] : d.length - erst)]);
      objStroeme.set(x.stm, {d, lage});
    }
    const {d, lage} = objStroeme.get(x.stm), l = lage.get(num);
    if (!l) throw fehler('Objekt ' + num + ' fehlt im Objektstrom', 'format');
    const roh = d.subarray(l[0], l[1]), txt = latin(roh), a = txt.search(/\S/);
    if (!txt.startsWith('<<', a)) return {dict: '', roh};   // kein Wörterbuch
    const r = roh.subarray(a, dictEnde(txt, a));
    return {dict: latin(r), roh: r};
  };
  // Querverweis-Abschnitte von hinten nach vorn; das jüngste Vorkommen einer Nummer gilt
  const abschnitt = async off => {
    if (!(off >= 0 && off < datei.size) || gesehen.has(off)) return;
    gesehen.add(off);
    let dict, roh;
    const tabelle = await fenster(datei, off, (t, b) => {
      const x = t.indexOf('xref');
      if (x < 0 || t.slice(0, x).trim()) return null;   // kein „xref“ am Anfang: ein Querverweis-Strom
      const tr = t.indexOf('trailer', x), a = tr < 0 ? -1 : t.indexOf('<<', tr);
      if (a < 0) throw ohneEnde('ohne trailer');
      const e = dictEnde(t, a);
      return {w: t.slice(x + 4, tr).trim().split(/\s+/), dict: t.slice(a, e), roh: b.subarray(a, e)};
    });
    if (tabelle){
      const w = tabelle.w;
      for (let i = 0; i + 1 < w.length;){
        const erst = +w[i], n = +w[i + 1];
        i += 2;
        for (let j = 0; j < n; j++, i += 3) if (w[i + 2] === 'n' && !xref.has(erst + j)) xref.set(erst + j, {off: +w[i], gen: +w[i + 1]});
      }
      ({dict, roh} = tabelle);
    } else {
      const o = await objekt(off);
      if (!/\/Type\s*\/XRef\b/.test(o.dict) || !o.daten) throw fehler('Querverweis nicht gefunden', 'format');
      const d = await dekodieren(o.dict, o.daten), w = liste(o.dict, 'W') || [], idx = liste(o.dict, 'Index') || [0, zahl(o.dict, 'Size')];
      const feld = (p, n, std) => { if (!n) return std; let v = 0; for (let i = 0; i < n; i++) v = v * 256 + d[p + i]; return v; };
      let p = 0;
      for (let k = 0; k + 1 < idx.length; k += 2) for (let j = 0; j < idx[k + 1]; j++, p += w[0] + w[1] + w[2]){
        const typ = feld(p, w[0], 1), f2 = feld(p + w[0], w[1], 0), f3 = feld(p + w[0] + w[1], w[2], 0), num = idx[k] + j;
        if (xref.has(num)) continue;
        if (typ === 1) xref.set(num, {off: f2, gen: f3});
        else if (typ === 2) xref.set(num, {stm: f2, gen: 0});
      }
      dict = o.dict; roh = o.roh;
    }
    if (!trailer){ trailer = dict; trailerRoh = roh; klassisch = !!tabelle; }   // der jüngste Abschnitt bestimmt
    const stm = zahl(dict, 'XRefStm'), prev = zahl(dict, 'Prev');
    if (stm !== null) await abschnitt(stm);
    if (prev !== null) await abschnitt(prev);
  };
  await abschnitt(start);
  // nächste freie Nummer: /Size, aber nie unter einem vorhandenen Objekt (manche Programme schreiben /Size zu klein)
  let groesse = zahl(trailer, 'Size') || 0;
  for (const n of xref.keys()) if (n >= groesse) groesse = n + 1;
  return {trailer, trailerRoh, klassisch, start, wert, groesse};
}
// PDF-Zeichenkette (Klammern) lesen, nur was hier vorkommt: Escapes \\ \( \) und \ooo
const pdfText = s => s.replace(/\\([0-7]{1,3}|.)/g, (_, z) => /^[0-7]/.test(z) ? String.fromCharCode(parseInt(z, 8)) : ({n: '\n', r: '\r', t: '\t'})[z] || z);
// /Machart im Info-Wörterbuch: {anfang, ende, wert (gelesen)} oder null
function machartInfo(t){
  const m = /\/Machart\s*/.exec(t);
  if (!m) return null;
  const a = m.index + m[0].length;
  if (t[a] === '('){ const e = klammerEnde(t, a); return {anfang: m.index, ende: e, wert: pdfText(t.slice(a + 1, e - 1))}; }
  const e = t[a] === '<' ? t.indexOf('>', a) + 1 : 0;
  if (e <= a) return null;
  const hex = t.slice(a + 1, e - 1).replace(/\s/g, '').match(/../g) || [];
  return {anfang: m.index, ende: e, wert: latin(Uint8Array.from(hex, h => parseInt(h, 16)))};
}
// PDF/A-1 bis -3 verlangen für eigene XMP-Eigenschaften eine Beschreibung im Erweiterungsschema (ab PDF/A-4 nicht mehr)
const PDFA = {id: 'http://www.aiim.org/pdfa/ns/id/', ext: 'http://www.aiim.org/pdfa/ns/extension/', schema: 'http://www.aiim.org/pdfa/ns/schema#',
              prop: 'http://www.aiim.org/pdfa/ns/property#', rdf: 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', m: 'https://machar.at/ns/v1#'};
function pdfaSchema(xmp){
  const doc = new DOMParser().parseFromString(xmp.replace(/<\?xpacket[^>]*\?>/g, ''), 'application/xml');
  const d = [...doc.getElementsByTagNameNS(PDFA.rdf, 'Description')], teil = d.map(e => e.getAttributeNS(PDFA.id, 'part')).find(Boolean)
    || (doc.getElementsByTagNameNS(PDFA.id, 'part')[0] || {}).textContent;
  if (!(+teil >= 1 && +teil <= 3) || [...doc.getElementsByTagNameNS(PDFA.schema, 'namespaceURI')].some(e => e.textContent.trim() === PDFA.m)) return xmp;
  const el = (ns, name, ...kinder) => { const e = doc.createElementNS(ns, name); for (const k of kinder) e.append(k); return e; };
  const res = (...kinder) => { const e = el(PDFA.rdf, 'rdf:li', ...kinder); e.setAttributeNS(PDFA.rdf, 'rdf:parseType', 'Resource'); return e; };
  const eig = (name, was) => res(el(PDFA.prop, 'pdfaProperty:name', name), el(PDFA.prop, 'pdfaProperty:valueType', 'Text'),
    el(PDFA.prop, 'pdfaProperty:category', 'external'), el(PDFA.prop, 'pdfaProperty:description', was));
  const XMLNS = 'http://www.w3.org/2000/xmlns/';
  const schema = res(el(PDFA.schema, 'pdfaSchema:schema', 'Machart'), el(PDFA.schema, 'pdfaSchema:namespaceURI', PDFA.m),
    el(PDFA.schema, 'pdfaSchema:prefix', 'machart'), el(PDFA.schema, 'pdfaSchema:property',
      el(PDFA.rdf, 'rdf:Seq', eig('code', 'Machart-Code (v1-…), siehe https://machar.at/spec.html'), eig('link', 'Link auf die Erklärung der Angabe'))));
  // Namensräume einmal oben, sonst wiederholte sie der Serializer an jedem Element
  schema.setAttributeNS(XMLNS, 'xmlns:pdfaSchema', PDFA.schema); schema.setAttributeNS(XMLNS, 'xmlns:pdfaProperty', PDFA.prop);
  // in die vorhandene Liste, sonst eine neue Beschreibung (eine Eigenschaft darf je Subjekt nur einmal vorkommen)
  let bag = doc.getElementsByTagNameNS(PDFA.ext, 'schemas')[0];
  bag = bag && bag.getElementsByTagNameNS(PDFA.rdf, 'Bag')[0];
  if (!bag){
    const beschr = el(PDFA.rdf, 'rdf:Description', el(PDFA.ext, 'pdfaExtension:schemas', bag = el(PDFA.rdf, 'rdf:Bag')));
    beschr.setAttributeNS(PDFA.rdf, 'rdf:about', ''); beschr.setAttributeNS(XMLNS, 'xmlns:pdfaExtension', PDFA.ext);
    doc.getElementsByTagNameNS(PDFA.rdf, 'RDF')[0].append(beschr);
  }
  bag.append(schema);
  return '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>' + new XMLSerializer().serializeToString(doc) + '<?xpacket end="w"?>';
}
// /ID [..] des Trailers als Bytes (leer, wenn es keine gibt oder sie nicht lesbar ist; fehlen darf sie ohne Verschlüsselung)
function idBytes(tr, roh){
  const m = /\/ID\s*\[/.exec(tr);
  if (!m) return new Uint8Array(0);
  for (let j = m.index + m[0].length; j < tr.length;){
    if (/\s/.test(tr[j])) j++;
    else if (tr[j] === '(') j = klammerEnde(tr, j);
    else if (tr[j] === '<') j = tr.indexOf('>', j) + 1 || tr.length;
    else if (tr[j] === ']') return roh.subarray(m.index, j + 1);
    else break;
  }
  return new Uint8Array(0);
}
async function pdfNeu(datei, link){
  if (await suchen(datei, '/ByteRange') >= 0) throw fehler('signiert', 'signiert');
  const pdf = await pdfOeffnen(datei), tr = pdf.trailer, root = verweis(tr, 'Root');
  if (/\/Encrypt\b/.test(tr)) throw fehler('verschlüsselt', 'verschluesselt');
  if (!root || !pdf.groesse) throw fehler('ohne Katalog', 'format');
  const katalog = await pdf.wert(root.num), neu = [], code = link.slice(link.indexOf('#') + 1);
  let groesse = pdf.groesse;
  // vor dem letzten >> etwas einfügen (Bytes außen herum bleiben, wie sie sind)
  const einfuegen = (roh, zusatz) => { const i = latin(roh).lastIndexOf('>>'); return [roh.subarray(0, i), ascii(' ' + zusatz + ' '), roh.subarray(i)]; };
  // Metadaten: dasselbe Objekt neu fassen, sonst ein neues und der Katalog verweist darauf
  const meta = verweis(katalog.dict, 'Metadata');
  let altXmp = null;
  if (meta){
    const m = await pdf.wert(meta.num);
    if (!m.daten) throw fehler('Metadaten nicht lesbar', 'xmpDatei');   // nie fremdes XMP still ersetzen
    altXmp = text(await dekodieren(m.dict, m.daten));
  }
  let xmp;
  try { xmp = utf8(pdfaSchema(MACHART_BILD.xmpMitAngabe(altXmp, code, link, null))); }
  catch (x) { throw x.art === 'xmp' ? fehler(x.message, 'xmpDatei') : x; }
  const metaRef = meta || {num: groesse++, gen: 0};
  neu.push({...metaRef, teile: [ascii(`<< /Type /Metadata /Subtype /XML /Length ${xmp.length} >>\nstream\n`), xmp, ascii('\nendstream')]});
  if (!meta) neu.push({...root, teile: einfuegen(katalog.roh, `/Metadata ${metaRef.num} 0 R`)});
  // Info: vorhandenes Wörterbuch neu fassen (ohne alte /Machart), sonst ein neues
  const eintrag = `/Machart (${link.replace(/[\\()]/g, '\\$&')})`, info = verweis(tr, 'Info');
  const alt = info && await pdf.wert(info.num);
  let infoObj;
  if (alt && alt.dict){
    const m = machartInfo(alt.dict);
    infoObj = {...info, teile: einfuegen(m ? new Uint8Array([...alt.roh.subarray(0, m.anfang), ...alt.roh.subarray(m.ende)]) : alt.roh, eintrag)};
  } else infoObj = {num: groesse++, gen: 0, teile: [ascii(`<< ${eintrag} >>`)]};   // fehlt oder kein Wörterbuch
  neu.push(infoObj);
  // anhängen: Objekte, dann Querverweis derselben Art wie bisher; das Original geht als Ganzes (Blob) vorne mit
  const teile = [datei], lage = [], letztes = (await lies(datei, datei.size - 1, 1))[0];
  let pos = datei.size;
  const dazu = u => { teile.push(u); pos += u.length; };
  if (letztes !== 0x0a && letztes !== 0x0d) dazu(ascii('\n'));
  for (const o of neu){
    lage.push({num: o.num, gen: o.gen, off: pos});
    dazu(ascii(`${o.num} ${o.gen} obj\n`)); o.teile.forEach(dazu); dazu(ascii('\nendobj\n'));
  }
  // /ID Byte für Byte übernehmen (auch Zeichenketten in Klammern; PDF/A verlangt sie im jüngsten Trailer)
  const id = idBytes(tr, pdf.trailerRoh), kopf = `/Root ${root.num} ${root.gen} R /Info ${infoObj.num} ${infoObj.gen} R /Prev ${pdf.start} `;
  const xrefPos = pos;
  lage.sort((a, b) => a.num - b.num);
  if (pdf.klassisch){
    dazu(ascii('xref\n' + lage.map(l => `${l.num} 1\n${String(l.off).padStart(10, '0')} ${String(l.gen).padStart(5, '0')} n\r\n`).join('')
      + `trailer\n<< /Size ${groesse} ${kopf}`)); dazu(id); dazu(ascii(` >>\nstartxref\n${xrefPos}\n%%EOF\n`));
  } else {
    const selbst = groesse++;
    lage.push({num: selbst, gen: 0, off: xrefPos});
    const d = new Uint8Array(lage.length * 7), v = new DataView(d.buffer);
    lage.forEach((l, i) => { d[i * 7] = 1; v.setUint32(i * 7 + 1, l.off); v.setUint16(i * 7 + 5, l.gen); });
    dazu(ascii(`${selbst} 0 obj\n<< /Type /XRef /Size ${groesse} /W [1 4 2] /Index [${lage.map(l => l.num + ' 1').join(' ')}] ${kopf}`)); dazu(id);
    dazu(ascii(` /Length ${d.length} >>\nstream\n`));
    dazu(d); dazu(ascii(`\nendstream\nendobj\nstartxref\n${xrefPos}\n%%EOF\n`));
  }
  return new Blob(teile, {type: 'application/pdf'});
}
// Angabe lesen: /Machart im Info-Wörterbuch oder machart:link/machart:code im XMP der Metadaten (widersprechen sie
// sich, gilt der Code im XMP); oder null
async function pdfLesen(datei){
  const pdf = await pdfOeffnen(datei), info = verweis(pdf.trailer, 'Info');
  if (/\/Encrypt\b/.test(pdf.trailer)) return null;   // verschlüsselt: Zeichenketten und meist auch XMP sind Geheimtext
  const infoDict = info ? (await pdf.wert(info.num)).dict : '', m = machartInfo(infoDict);
  const xmpText = async () => {
    const root = verweis(pdf.trailer, 'Root'), meta = root && verweis((await pdf.wert(root.num)).dict, 'Metadata'), mo = meta && await pdf.wert(meta.num);
    return mo && mo.daten ? text(await dekodieren(mo.dict, mo.daten)) : '';
  };
  const xmp = await (m ? xmpText().catch(x => { console.warn('PDF-XMP lesen:', x); return ''; }) : xmpText());   // unlesbares XMP verdeckt den Info-Eintrag nicht
  const x = MACHART_BILD.angabeAusXmp(xmp);
  if (m && (!x || MACHART_BILD.codeIn(m.wert) === MACHART_BILD.codeIn(x))) return m.wert;
  // sonst in Titel, Thema, Stichwörtern, Kommentar des Info-Wörterbuchs (auch UTF-16) oder sonstwo im XMP (dc:description …)
  return x || imText(...pdfZeichenketten(infoDict), xmp);
}
// alle Zeichenketten eines Wörterbuchs, gelesen: (…) mit Escapes, <hex>; beide als PDFDocEncoding oder UTF-16 (FEFF davor)
const u16 = z => z.startsWith('\xFE\xFF') ? new TextDecoder('utf-16be').decode(ascii(z.slice(2))) : z;
function pdfZeichenketten(t){
  const aus = [];
  for (let i = 0; i < t.length; i++){
    if (t[i] === '('){ const e = klammerEnde(t, i); aus.push(u16(pdfText(t.slice(i + 1, e - 1)))); i = e - 1; }
    else if (t[i] === '<' && t[i + 1] !== '<' && t[i - 1] !== '<'){
      const e = t.indexOf('>', i), hex = t.slice(i + 1, e).replace(/\s/g, '');
      aus.push(u16(latin(Uint8Array.from((hex.length % 2 ? hex + '0' : hex).match(/../g) || [], x => parseInt(x, 16))))); i = e;
    }
  }
  return aus;
}
const istPdf = b => latin(b.subarray(0, 5)) === '%PDF-';   // wie die Erklärungsseite: am Anfang

// ---- MP4, MOV, M4A: XMP in einem eigenen Block (uuid BE7ACFCB-…) am Dateiende, wie Adobe ----
// Gelesen werden nur die Köpfe der obersten Blöcke und ein vorhandener XMP-Block; Video und Ton bleiben Byte für
// Byte, kein Versatz in den Spuren ändert sich. Ein alter XMP-Block am Ende wird ersetzt, ältere weiter vorn werden
// „free“ (übernommen wird das XMP des letzten). XMP an anderen Stellen (MOV: udta/XMP_) bleibt, wie es ist.
// Mit KI an den Bildern auch der IPTC-Quelltyp, wie beim Foto.
const XMP_UUID = [0xbe, 0x7a, 0xcf, 0xcb, 0x97, 0xa9, 0x42, 0xe8, 0x9c, 0x71, 0x99, 0x94, 0x91, 0xe3, 0xaf, 0xac];
const MOV = ['mov', 'video/quicktime'], M4A = ['m4a', 'audio/mp4'], MP4 = ['mp4', 'video/mp4'];
// Bilder und Rohdaten haben auch „ftyp“ (HEIC, AVIF, Canon CR3): kein MP4, ihr XMP gehört woandershin
const BILD_MARKEN = new Set(['mif1', 'msf1', 'heic', 'heix', 'hevc', 'hevx', 'avif', 'avis', 'crx ']);
// Marken aus ftyp: Hauptmarke, dann die kompatiblen (die Nebenversion dazwischen zählt nicht)
function mp4Marken(b){
  const n = Math.min(b.length, new DataView(b.buffer, b.byteOffset, b.byteLength).getUint32(0)), m = [];
  for (let i = 8; i + 4 <= n; i += 4) if (i !== 12) m.push(latin(b.subarray(i, i + 4)));
  return m;
}
const istMp4 = b => latin(b.subarray(4, 8)) === 'ftyp' && !BILD_MARKEN.has(latin(b.subarray(8, 12)));
function mp4Art(b){
  const m = mp4Marken(b);
  if (m[0] === 'qt  ') return MOV;
  return m.some(x => x === 'M4A ' || x === 'M4B ') ? M4A : MP4;
}
// oberste Blöcke: [{typ, start, groesse, kopf (8 oder 16), bisEnde (Größe 0), xmp}]. Ein übliches MP4 hat eine Handvoll
// Blöcke: deren Köpfe einzeln lesen. Ein zerstückeltes (Bildschirmaufnahmen) hat Tausende: dann den Rest einmal
// durchströmen und die Köpfe unterwegs auslesen (jeder Lesevorgang kostet sonst eigene Zeit); gehalten wird nur ein Stück.
async function mp4Bloecke(datei){
  const bloecke = [];
  const kopf = (k, p) => {   // Kopf ab p auswerten, Block merken, Anfang des nächsten zurück
    const v = new DataView(k.buffer, k.byteOffset, k.byteLength);
    if (k.length < 8) throw fehler('MP4: Rest hinter dem letzten Block', 'format');
    const roh = v.getUint32(0);
    let groesse = roh, lang = 8;
    if (groesse === 1){ if (k.length < 16) throw fehler('MP4-Block kaputt', 'format'); groesse = Number(v.getBigUint64(8)); lang = 16; }
    else if (groesse === 0) groesse = datei.size - p;   // reicht bis zum Dateiende
    if (groesse < lang || p + groesse > datei.size) throw fehler('MP4-Block kaputt', 'format');
    const typ = latin(k.subarray(4, 8));
    bloecke.push({typ, start: p, groesse, kopf: lang, bisEnde: roh === 0,
                  xmp: typ === 'uuid' && groesse >= lang + 16 && XMP_UUID.every((x, i) => k[lang + i] === x)});
    return p + groesse;
  };
  let p = 0;
  while (p < datei.size && bloecke.length < 64) p = kopf(await lies(datei, p, 32), p);
  if (p >= datei.size) return bloecke;
  const leser = datei.slice(p).stream().getReader();
  let stueck = new Uint8Array(0), stueckAb = p;   // gelesenes Stück und sein Versatz in der Datei
  try {
    while (p < datei.size){
      const bis = Math.min(p + 32, datei.size);
      while (stueckAb + stueck.length < bis){   // bis der Kopf ganz da ist; Übersprungenes fällt weg
        const {value, done} = await leser.read();
        if (done) break;
        const weg = Math.min(p - stueckAb, stueck.length), rest = stueck.subarray(weg);
        stueckAb += weg;
        if (rest.length){ const z = new Uint8Array(rest.length + value.length); z.set(rest); z.set(value, rest.length); stueck = z; }
        else stueck = value;
      }
      p = kopf(stueck.subarray(p - stueckAb, bis - stueckAb), p);
    }
  } finally { leser.cancel().catch(() => {}); }
  return bloecke;
}
const mp4Xmp = async (datei, b) => text(await lies(datei, b.start + b.kopf + 16, b.groesse - b.kopf - 16));
async function mp4Neu(datei, link, typ, mime){
  const bloecke = await mp4Bloecke(datei), xmpBloecke = bloecke.filter(b => b.xmp), letzter = bloecke[bloecke.length - 1];
  const altXmp = xmpBloecke.length ? await mp4Xmp(datei, xmpBloecke[xmpBloecke.length - 1]) : null;
  let xmp;
  try { xmp = utf8(MACHART_BILD.xmpMitAngabe(altXmp, link.slice(link.indexOf('#') + 1), link, typ)); }
  catch (x) { throw x.art === 'xmp' ? fehler(x.message, 'xmpDatei') : x; }
  // Der neue Block kommt ans Ende, bei zerstückelten MP4 aber vor „mfra“: dessen letzte Bytes (mfro) sucht ein Player am
  // Dateiende, um den Sprungindex zu finden; seine Versätze zeigen nach vorn und bleiben richtig.
  const mfra = letzter.typ === 'mfra' ? letzter : null, ende = mfra ? mfra.start : datei.size;
  const davor = bloecke.filter(b => b.start < ende), zuletzt = davor[davor.length - 1];
  // unveränderte Blöcke am Stück als ein Ausschnitt (ein zerstückeltes MP4 hätte sonst Tausende Teile)
  const teile = [];
  let von = 0;
  for (const b of davor){
    if (!b.xmp && !b.bisEnde) continue;
    if (b.start > von) teile.push(datei.slice(von, b.start));
    von = b.start + b.groesse;
    if (b.xmp && b === zuletzt) continue;   // alter XMP-Block am Ende: fällt weg, der neue kommt an seine Stelle
    // Kopf neu: alter XMP-Block weiter vorn wird „free“; Größe 0 („bis zum Ende“) wird ausdrücklich, sonst gehörte der neue Block dazu
    const kopf = await lies(datei, b.start, b.kopf), v = new DataView(kopf.buffer);
    if (b.xmp) kopf.set(ascii('free'), 4);
    if (b.bisEnde){ if (b.groesse > 0xffffffff) throw fehler('MP4: letzter Block über 4 GB ohne Größe', 'format'); v.setUint32(0, b.groesse); }
    teile.push(kopf, datei.slice(b.start + b.kopf, b.start + b.groesse));
  }
  if (von < ende) teile.push(datei.slice(von, ende));
  const block = new Uint8Array(24 + xmp.length);
  new DataView(block.buffer).setUint32(0, block.length); block.set(ascii('uuid'), 4); block.set(XMP_UUID, 8); block.set(xmp, 24);
  return new Blob([...teile, block, ...(mfra ? [datei.slice(mfra.start)] : [])], {type: mime});
}
// Angabe lesen: machart:link oder machart:code im (letzten) XMP-Block; oder null
async function mp4Lesen(datei){
  const bloecke = await mp4Bloecke(datei), b = bloecke.filter(b => b.xmp).pop(), eigen = b && MACHART_BILD.angabeAusXmp(await mp4Xmp(datei, b));
  if (eigen) return eigen;
  // sonst die Metadaten im moov: udta und meta (ffmpeg -metadata mit use_metadata_tags, iTunes ----, Kommentar ©cmt,
  // XMP_ von Adobe in MOV); gelesen werden nur diese Kinder, nie die Spuren
  const moov = bloecke.find(x => x.typ === 'moov');
  if (!moov) return null;
  const texte = [];
  for (let p = moov.start + moov.kopf; p + 8 <= moov.start + moov.groesse;){
    const k = await lies(datei, p, 8), n = new DataView(k.buffer).getUint32(0), typ = latin(k.subarray(4, 8));
    if (n < 8 || p + n > moov.start + moov.groesse) break;
    if (typ === 'udta' || typ === 'meta') mp4Texte(await lies(datei, p, Math.min(n, 1 << 24)), texte);
    p += n;
  }
  return imText(...texte);
}
// Texte aus Metadaten-Blöcken (udta, meta, ilst und ihre Einträge), ohne das Titelbild (covr): eine Angabe darin gehört
// zum Bild, nicht zum Film. meta hat bei ISO 4 Byte Version davor, bei QuickTime nicht (dann folgt gleich hdlr).
function mp4Texte(b, aus){
  for (let p = 0; p + 8 <= b.length;){
    const n = new DataView(b.buffer, b.byteOffset + p, 4).getUint32(0), typ = latin(b.subarray(p + 4, p + 8));
    if (n < 8 || p + n > b.length){ aus.push(latin(b.subarray(p))); break; }   // nicht zerlegbar: als Ganzes
    const inhalt = b.subarray(p + 8, p + n);
    if (typ === 'meta') mp4Texte(latin(inhalt.subarray(4, 8)) === 'hdlr' ? inhalt : inhalt.subarray(4), aus);
    else if (typ === 'udta' || typ === 'ilst') mp4Texte(inhalt, aus);
    else if (typ !== 'covr'){
      aus.push(latin(inhalt));
      // klassischer QuickTime-Text (©cmt, ©des …): Länge und Sprache davor; der Text auch für sich (sonst Buchstabe davor)
      if (b[p + 4] === 0xa9 && latin(inhalt.subarray(4, 8)) !== 'data') aus.push(latin(inhalt.subarray(4)));
    }
    p += n;
  }
}

// ---- WebM, MKV (Matroska): Tag MACHART (SimpleTag für die ganze Datei) mit dem Link ----
// Matroska verweist mit Versätzen auf seine Teile (Inhaltsverzeichnis SeekHead, Cues). Darum bleiben die Videodaten
// (ab dem ersten Cluster) genau, wo sie sind: neu gebaut wird nur der Bereich davor – SeekHead, die übrigen Elemente
// unverändert, die Tags (vorhandene plus MACHART) und der Rest des reservierten Platzes (Void), den ffmpeg und mkvmerge
// dort lassen. Reicht er nicht, Fehler „platz“. Bei offener Länge und ohne Verweise nach hinten (Aufnahmen im Browser,
// MediaRecorder: Chrome ohne SeekHead, Firefox mit leerem) zeigt nichts auf die Cluster: dann darf der Bereich wachsen.
// Tags weiter hinten werden Void.
const EB = {ebml: 0x1A45DFA3, doctype: 0x4282, segment: 0x18538067, seekhead: 0x114D9B74, seek: 0x4DBB, seekId: 0x53AB,
            seekPos: 0x53AC, tags: 0x1254C367, tag: 0x7373, targets: 0x63C0, simple: 0x67C8, tagName: 0x45A3, tagString: 0x4487,
            cluster: 0x1F43B675, cues: 0x1C53BB6B, void: 0xEC, crc: 0xBF, info: 0x1549A966, title: 0x7BA9};
const istMkv = b => b[0] === 0x1a && b[1] === 0x45 && b[2] === 0xdf && b[3] === 0xa3;
// variable Zahl ab i: {wert, laenge, offen (Größe „unbekannt“)}; als ID mit Markierungsbit
function vint(b, i, id = false){
  const f = b[i];
  let l = 1;
  while (l <= 8 && !(f & (0x80 >> (l - 1)))) l++;
  if (l > (id ? 4 : 8) || i + l > b.length) throw fehler('EBML kaputt', 'format');
  let w = id ? f : f & (0xff >> l), offen = !id && (f & (0xff >> l)) === (0xff >> l);
  for (let k = 1; k < l; k++){ w = w * 256 + b[i + k]; offen = offen && b[i + k] === 0xff; }
  return {wert: w, laenge: l, offen};   // offen: alle Wertbits 1 = Größe unbekannt
}
const groesseBytes = (n, w = 0) => {   // kleinste Breite (oder w), nie „unbekannt“
  if (!w) for (w = 1; n >= 2 ** (7 * w) - 1; w++);
  const z = [];
  for (let k = 0, m = n; k < w; k++, m = Math.floor(m / 256)) z.unshift(m % 256);
  z[0] |= 0x80 >> (w - 1);
  return z;
};
const uintBytes = n => { const z = []; do { z.unshift(n % 256); n = Math.floor(n / 256); } while (n); return new Uint8Array(z); };
const uintLesen = b => b.reduce((v, x) => v * 256 + x, 0);
const element = (id, ...inhalt) => {   // id als Zahl mit Markierungsbit (ihre Bytes sind die ID); inhalt: Uint8Arrays
  const n = inhalt.reduce((s, x) => s + x.length, 0), kopf = [...uintBytes(id), ...groesseBytes(n)], e = new Uint8Array(kopf.length + n);
  e.set(kopf); let p = kopf.length; for (const x of inhalt){ e.set(x, p); p += x.length; }
  return e;
};
// Kinder eines Elements (Bytes ab 0): [{id, start, ende, inhalt}]
function kinder(b){
  const k = [];
  for (let i = 0; i < b.length;){
    const id = vint(b, i, true), g = vint(b, i + id.laenge), d = i + id.laenge + g.laenge;
    if (g.offen || d + g.wert > b.length) throw fehler('EBML-Element kaputt', 'format');
    k.push({id: id.wert, start: i, ende: d + g.wert, inhalt: b.subarray(d, d + g.wert)});
    i = d + g.wert;
  }
  return k;
}
// Kopf eines Elements in der Datei ab p: {id, start, daten, ende (null bei offener Größe)}
async function mkvKopf(datei, p){
  const b = await lies(datei, p, 12), id = vint(b, 0, true), g = vint(b, id.laenge), d = p + id.laenge + g.laenge;
  if (!g.offen && d + g.wert > datei.size) throw fehler('EBML-Element länger als die Datei', 'format');
  return {id: id.wert, start: p, daten: d, ende: g.offen ? null : d + g.wert};
}
// Aufbau bis zum ersten Cluster: Segment, die Elemente davor, SeekHead-Einträge, alle Tags (vorn und hinten)
async function mkvOeffnen(datei){
  const ebml = await mkvKopf(datei, 0);
  if (ebml.id !== EB.ebml || ebml.ende === null) throw fehler('kein EBML', 'format');
  const dt = kinder(await lies(datei, ebml.daten, ebml.ende - ebml.daten)).find(k => k.id === EB.doctype);
  const doctype = dt ? latin(dt.inhalt) : '';
  if (doctype !== 'webm' && doctype !== 'matroska') throw fehler('EBML, aber weder WebM noch Matroska', 'format');
  const seg = await mkvKopf(datei, ebml.ende);
  if (seg.id !== EB.segment) throw fehler('ohne Segment', 'format');
  const vorn = [];
  let p = seg.daten, cluster = null;
  while (p < (seg.ende ?? datei.size)){
    const e = await mkvKopf(datei, p);
    if (e.id === EB.cluster){ cluster = p; break; }
    if (e.ende === null) throw fehler('Element offener Größe vor dem ersten Cluster', 'format');
    vorn.push(e); p = e.ende;
  }
  if (cluster === null) throw fehler('ohne Cluster', 'format');
  const seekLesen = async e => {   // Einträge eines SeekHead: [{id, pos, start, ende (Lage des Seek in der Datei)}], CRC?
    const k = kinder(await lies(datei, e.daten, e.ende - e.daten)), aus = [];
    for (const s of k.filter(x => x.id === EB.seek)){
      const t = kinder(s.inhalt), i = t.find(x => x.id === EB.seekId), q = t.find(x => x.id === EB.seekPos);
      if (i && q) aus.push({id: vint(i.inhalt, 0, true).wert, pos: uintLesen(q.inhalt), start: e.daten + s.start, ende: e.daten + s.ende});
    }
    return {aus, crc: k.some(x => x.id === EB.crc)};
  };
  const sh = vorn.find(e => e.id === EB.seekhead), {aus: eintraege, crc: shCrc} = sh ? await seekLesen(sh) : {aus: [], crc: false};
  // ein zweiter SeekHead hinter den Clustern (mkvmerge): zeigt er nach vorn, wird nicht geschrieben (dort verschöbe sich
  // etwas); lesen geht trotzdem. Seine Einträge zählen mit; ohne CRC dürfen Tags-Einträge darin später zu Void werden.
  const weitere = [];
  let vornVerweis = false;
  for (const e of eintraege) if (e.id === EB.seekhead && seg.daten + e.pos >= cluster){
    const k = await mkvKopf(datei, seg.daten + e.pos);
    if (k.id !== EB.seekhead || k.ende === null) continue;
    const z = await seekLesen(k);
    vornVerweis ||= z.aus.some(x => seg.daten + x.pos < cluster);
    weitere.push(...z.aus.map(x => ({...x, crc: z.crc})));
  }
  // Tags hinter dem ersten Cluster: über die SeekHeads gefunden, nur Tags-Elemente
  const hinten = [];
  for (const e of [...eintraege, ...weitere]) if (e.id === EB.tags && seg.daten + e.pos >= cluster){
    const t = await mkvKopf(datei, seg.daten + e.pos);
    if (t.id === EB.tags && t.ende !== null && !hinten.some(h => h.start === t.start)) hinten.push(t);
  }
  const [art, mime] = doctype === 'webm' ? ['webm', 'video/webm'] : ['mkv', 'video/x-matroska'];
  return {seg, vorn, cluster, sh, eintraege, shCrc, hinten, tags: [...vorn.filter(e => e.id === EB.tags), ...hinten], art, mime, vornVerweis, weitere};
}
// Inhalt jedes Tag-Elements der Tags-Liste, eins nach dem anderen gelesen
async function* mkvTagInhalte(datei, liste){
  for (const t of liste) for (const tag of kinder(await lies(datei, t.daten, t.ende - t.daten))) if (tag.id === EB.tag) yield tag.inhalt;
}
const istMachartTag = simple => { const n = kinder(simple).find(x => x.id === EB.tagName); return !!n && text(n.inhalt).toUpperCase() === NAME.toUpperCase(); };
// vorhandene Tag-Elemente ohne MACHART (und ohne CRC, die nach dem Ändern nicht mehr stimmte)
async function alteTags(datei, liste){
  const aus = [];
  for await (const tb of mkvTagInhalte(datei, liste)){
    const bleiben = kinder(tb).filter(k => k.id !== EB.crc && !(k.id === EB.simple && istMachartTag(k.inhalt)));
    if (bleiben.some(k => k.id === EB.simple)) aus.push(element(EB.tag, ...bleiben.map(k => tb.subarray(k.start, k.ende))));
  }
  return aus;
}
const mkvTagMachart = link => element(EB.tag, element(EB.targets),
  element(EB.simple, element(EB.tagName, utf8(NAME.toUpperCase())), element(EB.tagString, utf8(link))));
// Kopf eines Void, das genau n Bytes einnimmt (n ≥ 2): höchstens 9 Byte; dahinter beliebige Bytes
const voidKopf = n => { const w = Math.min(8, n - 1); return new Uint8Array([EB.void, ...groesseBytes(n - 1 - w, w)]); };
const void_ = n => { const v = new Uint8Array(n); v.set(voidKopf(n)); return v; };
async function mkvNeu(datei, link){
  const m = await mkvOeffnen(datei), {seg, cluster, sh} = m;
  if (m.vornVerweis) throw fehler('zweiter SeekHead zeigt nach vorn', 'format');
  const tags = element(EB.tags, ...await alteTags(datei, m.tags), mkvTagMachart(link));
  const bleiben = m.vorn.filter(e => e.id !== EB.tags && e.id !== EB.void && e.id !== EB.seekhead && e.id !== EB.crc);
  // wachsen darf der Bereich nur, wenn nichts auf die Cluster zeigt: offene Länge, kein Verweis nach hinten, keine Cues vorn
  const wachsen = seg.ende === null && !m.hinten.length && !bleiben.some(e => e.id === EB.cues)
    && !m.eintraege.some(e => e.id !== EB.tags && seg.daten + e.pos >= cluster);
  let kopf = null, rest = 0;
  if (sh){
    // Bereich vor dem ersten Cluster neu: SeekHead, übrige Elemente, Tags, Void; Versätze darin neu, dahinter gleich
    const aufbau = shLaenge => {
      const lage = new Map();
      let p = shLaenge;
      for (const e of bleiben){ lage.set(e.start - seg.daten, p); p += e.ende - e.start; }
      const eintraege = m.eintraege.filter(e => e.id !== EB.tags).map(e => {
        if (seg.daten + e.pos >= cluster) return e;   // hinter dem ersten Cluster: unverändert
        if (!lage.has(e.pos)) throw fehler('SeekHead zeigt auf Unbekanntes', 'format');
        return {id: e.id, pos: lage.get(e.pos)};
      });
      eintraege.push({id: EB.tags, pos: p});
      const inhalt = new Uint8Array(eintraege.flatMap(e => [...element(EB.seek, element(EB.seekId, uintBytes(e.id)), element(EB.seekPos, uintBytes(e.pos)))]));
      const crc = new Uint8Array(4);
      new DataView(crc.buffer).setUint32(0, crc32(inhalt), true);
      return {kopf: element(EB.seekhead, ...(m.shCrc ? [element(EB.crc, crc)] : []), inhalt), belegt: p + tags.length};
    };
    // die Länge des SeekHead hängt von den Versätzen ab und diese von ihr: bis es aufgeht
    let laenge = 0, a = aufbau(0);
    for (let i = 0; i < 8 && a.kopf.length !== laenge; i++){ laenge = a.kopf.length; a = aufbau(laenge); }
    if (a.kopf.length !== laenge) throw fehler('SeekHead-Länge geht nicht auf', 'format');
    rest = cluster - seg.daten - a.belegt;
    if (rest < 0 || rest === 1){   // passt nicht genau: nur wachsen darf es
      if (!wachsen) throw fehler('kein Platz vor dem ersten Cluster', 'platz');
      rest = 0;
    }
    kopf = a.kopf;
  } else if (!wachsen) throw fehler('Matroska ohne SeekHead, Cluster-Versätze ungewiss', 'platz');
  // bis zum Segment-Inhalt unverändert, dann der neue Bereich, ab dem ersten Cluster alles; alte Tags hinten zu Void
  // derselben Länge, ebenso Einträge zweiter SeekHeads (ohne CRC), die auf sie zeigten (Void darf in jedem Element stehen)
  const aus = [datei.slice(0, seg.daten), ...(kopf ? [kopf] : []), ...bleiben.map(e => datei.slice(e.start, e.ende)), tags, ...(rest ? [void_(rest)] : [])];
  const weg = [...m.hinten, ...m.weitere.filter(x => x.id === EB.tags && !x.crc && m.hinten.some(t => t.start === seg.daten + x.pos))];
  let von = cluster;
  for (const t of weg.sort((x, y) => x.start - y.start)){
    const k = voidKopf(t.ende - t.start);
    aus.push(datei.slice(von, t.start), k); von = t.start + k.length;
  }
  aus.push(datei.slice(von));
  return {art: m.art, blob: new Blob(aus, {type: m.mime})};
}
// Angabe lesen: TagString des SimpleTag MACHART in den Tags (vorn oder über die SeekHeads); oder null
async function mkvLesen(datei){
  const m = await mkvOeffnen(datei), texte = [];
  for await (const tb of mkvTagInhalte(datei, m.tags)){
    for (const s of kinder(tb)) if (s.id === EB.simple && istMachartTag(s.inhalt)){
      const w = kinder(s.inhalt).find(x => x.id === EB.tagString);
      if (w) return text(w.inhalt).trim();
    }
    tagStrings(tb, texte);
  }
  // sonst in anderen Tags (COMMENT, DESCRIPTION …) oder im Titel (Info)
  for (const i of m.vorn.filter(e => e.id === EB.info))
    for (const k of kinder(await lies(datei, i.daten, i.ende - i.daten))) if (k.id === EB.title) texte.push(text(k.inhalt));
  return imText(...texte);
}
// alle TagString-Werte eines Tag (auch verschachtelter SimpleTags), als Text: rohe Bytes hätten Element-IDs am Rand
function tagStrings(b, aus){
  for (const k of kinder(b)){
    if (k.id === EB.simple) tagStrings(k.inhalt, aus);
    else if (k.id === EB.tagString) aus.push(text(k.inhalt));
  }
}

// ---- Fotos (JPEG, PNG): Link oder Code in Beschreibung, Kommentar, Bildunterschrift ----
// Die Erklärungsseite liest erst machart:code im XMP (bild.js); fehlt der, sucht sie hier in allen Metadaten: JPEG alle
// APP-Segmente (EXIF mit Beschreibung und UserComment, auch Windows-XPComment in UTF-16, IPTC, XMP) und Kommentare,
// PNG die Textblöcke (tEXt, zTXt, iTXt, auch gepackt) und eXIf. Gelesen werden nur diese, nie die Bilddaten.
async function bildText(datei){
  const kopf = await lies(datei, 0, 8), texte = [];
  // ASCII und UTF-16 beider Byte-Reihenfolgen, auch um ein Byte versetzt (EXIF XP*: UTF-16LE; UserComment „UNICODE“: wie die EXIF-Daten)
  const u = (art, b) => new TextDecoder(art).decode(b.subarray(0, b.length & ~1));
  const beide = b => texte.push(latin(b), u('utf-16le', b), u('utf-16be', b), u('utf-16le', b.subarray(1)), u('utf-16be', b.subarray(1)));
  // gepackter Text, höchstens 16 MB (gegen „Zip-Bomben“); kaputt: auslassen, nicht das ganze Bild verwerfen
  const entpackt = async b => {
    try {
      const r = new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate')).getReader(), teile = [];
      for (let n = 0; ;){ const {value, done} = await r.read(); if (done) break; teile.push(value); if ((n += value.length) > 1 << 24){ r.cancel(); break; } }
      return text(await bytes(new Blob(teile)));
    } catch { return ''; }
  };
  if (kopf[0] === 0xff && kopf[1] === 0xd8){
    for (let p = 2; p + 4 <= datei.size;){
      const k = await lies(datei, p, 4);
      if (k[0] !== 0xff) break;
      if (k[1] === 0xff){ p++; continue; }   // Füllbytes vor einer Marke
      if (k[1] === 0xd8 || (k[1] >= 0xd0 && k[1] <= 0xd7) || k[1] === 0x01){ p += 2; continue; }
      if (k[1] === 0xda || k[1] === 0xd9) break;   // ab hier Bilddaten
      const n = k[2] << 8 | k[3];
      if ((k[1] >= 0xe1 && k[1] <= 0xef) || k[1] === 0xfe){
        const d = await lies(datei, p + 4, n - 2);
        beide(d);
        // IPTC (APP13): jeden Wert für sich, sonst stünde das Längenbyte als Buchstabe direkt vor einem Code am Anfang
        if (k[1] === 0xed) for (let i = 0; i + 5 <= d.length; i++) if (d[i] === 0x1c && d[i + 1] === 2) texte.push(latin(d.subarray(i + 5, i + 5 + (d[i + 3] << 8 | d[i + 4]))));
      }
      p += 2 + n;
    }
  } else if (kopf[0] === 0x89 && latin(kopf.subarray(1, 4)) === 'PNG'){
    // viele kleine Bildblöcke (IDAT): Köpfe aus einem 64-KB-Fenster, nach großen Blöcken nur den nächsten Kopf lesen
    let fenster = new Uint8Array(0), fAb = 0, klein = true;
    for (let p = 8; p + 12 <= datei.size;){
      if (p < fAb || p + 8 > fAb + fenster.length){ fAb = p; fenster = await lies(datei, p, klein ? 1 << 16 : 8); }
      const k = fenster.subarray(p - fAb, p - fAb + 8), n = new DataView(k.buffer, k.byteOffset, 8).getUint32(0), typ = latin(k.subarray(4, 8));
      klein = n < 1 << 14;
      if (typ === 'IEND') break;
      if (['tEXt', 'zTXt', 'iTXt', 'eXIf'].includes(typ) && n < 1 << 24){
        const d = await lies(datei, p + 8, n), null1 = d.indexOf(0);
        if (typ === 'zTXt') texte.push(latin(d.subarray(0, null1)), await entpackt(d.subarray(null1 + 2)));
        else if (typ === 'iTXt' && d[null1 + 1] === 1){   // gepackt: hinter Schlüssel, Flag, Methode, Sprache, Übersetzung
          let i = d.indexOf(0, null1 + 3); i = d.indexOf(0, i + 1);
          texte.push(latin(d.subarray(0, null1)), await entpackt(d.subarray(i + 1)));
        } else beide(d);
      }
      p += 12 + n;
    }
  }
  return imText(...texte);
}

// ---- Weiche ----
// Welche Datei ist das? {art, zip, mime} oder null. Office-Verschlüsselung steckt in einer OLE-Datei, kein ZIP.
async function erkennen(datei){
  const b = await lies(datei, 0, 4096);
  if (id3Kopf(b) || tonAb(b, 0)) return {art: 'mp3', mp3: true};
  if (istPdf(b)) return {art: 'pdf', pdf: true};
  if (istMkv(b)) return {mkv: true};   // Art (webm, mkv) erst aus dem DocType
  if (istMp4(b)){ const [art, mime] = mp4Art(b); return {art, mime, mp4: true}; }
  if (b[0] === 0xd0 && b[1] === 0xcf && b[2] === 0x11 && b[3] === 0xe0) throw fehler('OLE: verschlüsselt oder altes Office-Format', 'verschluesselt');
  if (b[0] !== 0x50 || b[1] !== 0x4b) return null;
  const zip = await zipLesen(datei);
  const mt = zip.eintraege[0] && zip.eintraege[0].name === 'mimetype' && text(await zipEintrag(zip, 'mimetype')).trim();
  const od = mt && /^application\/vnd\.oasis\.opendocument\.(text|presentation|spreadsheet)(-template)?$/.exec(mt);
  if (od) return {art: OD_ART[od[1]], zip, mime: mt, odf: true};
  const haupt = Object.keys(OOXML).find(n => zip.eintraege.some(e => e.name === n));
  if (haupt && zip.eintraege.some(e => e.name === '[Content_Types].xml')){ const [art, mime] = OOXML[haupt]; return {art, zip, mime}; }
  return null;
}
// Angabe in die Datei (Blob) schreiben: {blob, art, iptc}; Fehler mit art 'format', 'signiert', 'verschluesselt', 'xmpDatei' oder 'platz'.
// st: die Auswahl (clean), für den IPTC-Quelltyp in MP4 (Video: Bilder oder Ton zählen, M4A: nur Ton)
async function schreiben(datei, link, st){
  const d = await erkennen(datei);
  if (!d) throw fehler('unbekanntes Format', 'format');
  if (d.mp3) return {art: 'mp3', blob: await mp3Schreiben(datei, link)};
  if (d.pdf) return {art: 'pdf', blob: await pdfNeu(datei, link)};
  if (d.mkv) return mkvNeu(datei, link);
  if (d.mp4){
    const typ = st && MACHART_BILD.quellTyp(st, d.art === 'm4a' ? 8 : (2 | 8));
    return {art: d.art, blob: await mp4Neu(datei, link, typ, d.mime), iptc: !!typ};
  }
  const neu = await (d.odf ? odfNeu(d.zip, link) : ooxmlNeu(d.zip, link));
  return {art: d.art, blob: await zipSchreiben(d.zip, neu, d.mime)};
}
// Angabe lesen aus einer Datei (Blob): der Wert des Felds (Link) oder null
async function lesen(datei){
  const kopf = await lies(datei, 0, 10), id3 = id3Kopf(kopf);
  if (id3) return mp3Lesen(await lies(datei, 0, id3.ende));
  if (tonAb(kopf, 0)) return null;   // MP3 ohne Tag: nichts zu lesen
  const d = await erkennen(datei);
  if (!d || d.mp3) return null;
  if (d.pdf) return pdfLesen(datei);
  if (d.mp4) return mp4Lesen(datei);
  if (d.mkv) return mkvLesen(datei);
  return d.odf ? odfLesen(d.zip) : ooxmlLesen(d.zip);
}

window.MACHART_DOK = {schreiben, lesen, bildText};
})();
