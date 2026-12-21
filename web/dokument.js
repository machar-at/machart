// Angabe in Dokumente schreiben und daraus lesen (Vikunja 1393): Word, PowerPoint, Excel (Office Open XML) und
// OpenDocument. Wird erst geladen, wenn jemand eine solche Datei wählt (bild.js: dokument()). Alles im Browser.
// Feld: benutzerdefinierte Eigenschaft „Machart“ mit dem Link (trägt den Code und erklärt sich selbst).
(() => {
const {crc32, fehler} = MACHART_BILD;   // web/bild.js
const utf8 = t => new TextEncoder().encode(t), text = b => new TextDecoder().decode(b);
const NAME = 'Machart';

// ---- ZIP: lesen, einzelne Einträge ersetzen; unveränderte bleiben gepackt, wie sie sind ----
// Packen und Entpacken macht der Browser (deflate-raw); ZIP64, verschlüsselte Einträge und fremde Packverfahren nicht.
const strom = (b, s) => new Response(new Blob([b]).stream().pipeThrough(s)).arrayBuffer().then(x => new Uint8Array(x));
function zipLesen(b){
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength);
  let e = -1;
  for (let i = b.length - 22; i >= Math.max(0, b.length - 22 - 0xffff); i--) if (v.getUint32(i, true) === 0x06054b50){ e = i; break; }
  if (e < 0) throw fehler('kein ZIP', 'format');
  if (e >= 20 && v.getUint32(e - 20, true) === 0x07064b50) throw fehler('ZIP64', 'format');
  const anzahl = v.getUint16(e + 10, true), eintraege = [], namen = new Set();
  let p = v.getUint32(e + 16, true);
  for (let i = 0; i < anzahl; i++){
    if (p + 46 > e || v.getUint32(p, true) !== 0x02014b50) throw fehler('ZIP-Verzeichnis kaputt', 'format');
    const n = v.getUint16(p + 28, true), x = v.getUint16(p + 30, true), k = v.getUint16(p + 32, true), lh = v.getUint32(p + 42, true);
    if (lh + 30 > b.length || v.getUint32(lh, true) !== 0x04034b50) throw fehler('ZIP-Eintrag kaputt', 'format');
    const daten = lh + 30 + v.getUint16(lh + 26, true) + v.getUint16(lh + 28, true), groesse = v.getUint32(p + 20, true);
    if (daten + groesse > b.length) throw fehler('ZIP-Eintrag kaputt', 'format');
    const name = text(b.subarray(p + 46, p + 46 + n));
    // doppelt (ohne Groß und klein, wie zipSuchen): Leser wären sich uneins, welcher gilt
    if (namen.has(name.toLowerCase())) throw fehler('Eintrag doppelt: ' + name, 'format');
    namen.add(name.toLowerCase());
    eintraege.push({name, flags: v.getUint16(p + 8, true), methode: v.getUint16(p + 10, true),
                    gepackt: b.subarray(daten, daten + groesse), verz: b.subarray(p, p + 46 + n + x + k)});
    p += 46 + n + x + k;
  }
  return {eintraege, kommentar: b.subarray(e + 22, e + 22 + v.getUint16(e + 20, true))};
}
// Eintrag nach Namen, ohne Groß und klein (OPC-Teilnamen sind es auch); der echte Name steht in e.name
const zipSuchen = (zip, name) => zip.eintraege.find(e => e.name.toLowerCase() === name.toLowerCase());
async function zipEintrag(zip, name){
  const e = zipSuchen(zip, name);
  if (!e) return null;
  if (e.flags & 1) throw fehler('verschlüsselt', 'verschluesselt');
  if (e.methode === 0) return e.gepackt;
  if (e.methode === 8) return strom(e.gepackt, new DecompressionStream('deflate-raw'));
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
    teile.push(k, gepackt); verz.push(d); pos += k.length + gepackt.length;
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
  if (!custom) return null;
  const p = [...xml(text(custom)).getElementsByTagNameNS(OX.cp, 'property')].find(istMachart);
  return p ? p.textContent.trim() : null;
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
  return u ? u.textContent.trim() : null;
}

// ---- Weiche ----
// Welche Datei ist das? {art, zip, mime} oder null. Office-Verschlüsselung steckt in einer OLE-Datei, kein ZIP.
async function erkennen(b){
  if (b[0] === 0xd0 && b[1] === 0xcf && b[2] === 0x11 && b[3] === 0xe0) throw fehler('OLE: verschlüsselt oder altes Office-Format', 'verschluesselt');
  if (b[0] !== 0x50 || b[1] !== 0x4b) return null;
  const zip = zipLesen(b);
  const mt = zip.eintraege[0] && zip.eintraege[0].name === 'mimetype' && text(await zipEintrag(zip, 'mimetype')).trim();
  const od = mt && /^application\/vnd\.oasis\.opendocument\.(text|presentation|spreadsheet)(-template)?$/.exec(mt);
  if (od) return {art: OD_ART[od[1]], zip, mime: mt, odf: true};
  const haupt = Object.keys(OOXML).find(n => zip.eintraege.some(e => e.name === n));
  if (haupt && zip.eintraege.some(e => e.name === '[Content_Types].xml')){ const [art, mime] = OOXML[haupt]; return {art, zip, mime}; }
  return null;
}
// Angabe hineinschreiben: {blob, art}; Fehler mit art 'format', 'signiert' oder 'verschluesselt'
async function schreiben(puffer, link){
  const d = await erkennen(new Uint8Array(puffer));
  if (!d) throw fehler('unbekanntes Format', 'format');
  const neu = await (d.odf ? odfNeu(d.zip, link) : ooxmlNeu(d.zip, link));
  return {art: d.art, blob: await zipSchreiben(d.zip, neu, d.mime)};
}
// Angabe lesen: der Wert des Felds (Link) oder null
async function lesen(puffer){
  const d = await erkennen(new Uint8Array(puffer));
  return d ? (d.odf ? odfLesen(d.zip) : ooxmlLesen(d.zip)) : null;
}

window.MACHART_DOK = {schreiben, lesen};
})();
