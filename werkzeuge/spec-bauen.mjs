#!/usr/bin/env node
// Baut die Spezifikation für Agenten aus den Übersetzungen in web/app.js:
//   web/llms.txt        Klartext für KI-Agenten (llmstxt.org)
//   web/schema/v3.json  JSON-Schema der Angabe
//   web/spec.html       dieselbe Spezifikation für Menschen (de/en)
// Aufruf: node werkzeuge/spec-bauen.mjs   (nach jeder Änderung an T in app.js)
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

const WEB = path.join(path.dirname(new URL(import.meta.url).pathname), '..', 'web');
const SITE = 'https://machar.at/';
const SUB_KEYS = ['text', 'images', 'code', 'audio', 'translation'];
const CAT_KEYS = ['idea', 'research', 'content', 'polish'];
const stopp = text => { console.error('FEHLER ' + text); process.exit(1); };

// app.js ohne Browser laufen lassen und Wörter, Unterpunkte, encode() und sentence()
// direkt von dort nehmen: die Spezifikation kann so nicht von der Seite abweichen.
// Jeder Fehler ist hart: eine stille Rückfallebene baute sonst veraltete Dateien.
const quelle = fs.readFileSync(path.join(WEB, 'app.js'), 'utf8');
const ohneStart = quelle.replace(/header\(\);\s*fill\(\);\s*\}\)\(\);\s*$/, '})();');
if (ohneStart === quelle) stopp('app.js endet nicht mehr mit "header(); fill(); })();" -- spec-bauen.mjs anpassen');
const leer = () => null;
const fenster = {document: {getElementById: leer, querySelectorAll: () => [], documentElement: {dataset: {}, removeAttribute: leer},
                            body: {dataset: {}}, createElement: () => ({getContext: () => ({measureText: () => ({width: 0})})})},
                 localStorage: {getItem: leer, setItem: leer}, navigator: {language: 'de'}, location: {origin: '', pathname: '/'},
                 addEventListener: leer, console};
fenster.window = fenster;
try { vm.runInNewContext(ohneStart, fenster); } catch (e) { stopp('app.js laeuft im vm nicht: ' + e.message); }
const K = fenster.KIH;
if (!K || !K.T || !K.SUB_CAT || !K.encode || !K.sentence || !K.clean) stopp('window.KIH ohne T/SUB_CAT/encode/sentence/clean');
const {T, SUB_CAT} = K, LANGS = Object.keys(T);
if (SUB_CAT.join() !== '2,2,2,2,3') stopp(`SUB_CAT ist ${SUB_CAT} -- Bits und Texte in diesem Skript (SUB_KEYS, llms.txt) anpassen`);
const code = s => K.encode(s);
const satzVonSeite = (s, lang) => K.sentence(s, lang);

// Die Bauanleitung für den Satz in llms.txt, als Code. Muss für jede Angabe dasselbe
// ergeben wie die Seite; geprüft unten an allen 4^4 × 32 × 2 Angaben je Sprache.
function satz(roh, l) {
  const s = K.clean(roh), own = ' ' + (s.p ? l.ok : l.notOk);
  if (s.c.every(v => !v)) return l.none + own;
  const used = [], rest = [];
  s.c.forEach((v, i) => {
    if (!v) { rest.push(l.cats[i]); return; }
    const subs = SUB_CAT.map((cat, j) => cat === i && s.k >> j & 1 ? l.subs[j] : null).filter(Boolean);
    used.push(l.cats[i] + l.colon + l.lv[v] + (subs.length ? ' (' + subs.join(', ') + ')' : ''));
  });
  if (rest.length) used.push(rest.join(', ') + l.colon + l.lv[0]);
  return used.join('; ') + '.' + own;
}
let geprueft = 0;
for (const lang of LANGS) for (let n = 0; n < 256; n++) for (let k = 0; k < 32; k++) for (const p of [0, 1]) {
  const s = {c: [n >> 6 & 3, n >> 4 & 3, n >> 2 & 3, n & 3], k, p};
  if (satz(s, T[lang]) !== satzVonSeite(s, lang)) stopp(`Satzregel weicht ab: ${code(s)} ${lang}`);
  geprueft++;
}

const BEISPIELE = [
  [{c: [0, 3, 3, 3], k: 1, p: 0}, 'Text largely written by an AI agent, not yet reviewed'],
  [{c: [0, 1, 0, 2], k: 0, p: 1}, 'Own text, research discussed with AI, AI-assisted proofreading, author confirmed'],
  [{c: [2, 2, 3, 3], k: 4, p: 0}, 'Code written by an AI agent together with a person'],
  [{c: [0, 0, 0, 3], k: 16, p: 1}, 'Own text, translated by AI, author confirmed'],
];

// --- llms.txt -----------------------------------------------------------------
const zitate = a => a.map(w => JSON.stringify(w)).join(', ');
const vokabeln = LANGS.map(k => {
  const l = T[k];
  return `- ${k}: areas ${zitate(l.cats)}; levels 0–3 ${zitate(l.lv)}; details ${zitate(l.subs)}; separator ${JSON.stringify(l.colon)}; all zero ${JSON.stringify(l.none)}; p1 ${JSON.stringify(l.ok)}; p0 ${JSON.stringify(l.notOk)}`;
}).join('\n');
const beispiele = BEISPIELE.map(([s, was]) => `- ${was}: \`${code(s)}\`\n  ${SITE}zeige.html#${code(s)}\n  de: ${satzVonSeite(s, 'de')}\n  en: ${satzVonSeite(s, 'en')}`).join('\n');
const llms = `# Machart

> Machart (${SITE}) is a small, open badge that states how much AI was involved in a work: four areas (idea, research, content, polish), each on a level from 0 (myself) to 3 (by AI), plus whether the content reflects the author's own view. No account, no key, no server call needed: the whole statement lives in a short code inside the link.

AI agents and automated tools may attach a Machart statement to anything they help create. It is optional: the person decides whether to add one. If they want one, make it as honest as you can. Build the link yourself from the rules below.

**The code**

\`v3-c<I><R><C><P>-k<hex>-p<0|1>\`

- \`c\` + four digits, one per area, always in this order: 1st digit idea, 2nd research, 3rd content, 4th polish. Each 0–3:
  0 = myself (no AI), 1 = discussed with AI, 2 = together with AI, 3 = by AI.
  Example: idea 2, research 0, content 0, polish 3 gives \`c2003\`.
  Check before you answer: read the four digits back one by one and make sure the sentence says the same.
- \`k\` + the sum of the detail bits in lowercase hex, \`k0\` to \`k1f\`: 1 text, 2 images, 4 code, 8 audio refine content; 16 translation refines polish. Leave out bits of an area that is 0. Use \`k0\` if none. Example: text + translation = 1 + 16 = 17 = \`k11\`.
- \`p1\` = "reflects my own view" (the person behind the work has checked it and stands behind it), \`p0\` = "not reviewed by me".
- **Rule for agents: use p1 only if a human has explicitly confirmed it. Otherwise always p0.** An agent must not claim a person's view.

Link: \`${SITE}zeige.html#<code>\` (the part after # is never sent to the server; the page shows the badge, a table and an explanation in the reader's language).

**How to choose the levels**

Base it on what actually happened: go through the session (and anything else you know about how the work was made) and judge your own share per area. Do not round down to make the work look more human. If parts were made outside what you know (earlier sessions, other tools, other people), say so and ask instead of guessing. Before you finish, show the person your levels with one short reason per area, so they can correct facts you could not know.
- idea: topic, concept, structure
- research: facts, sources, references
- content: the text, image, code or audio itself
- polish: proofreading, style, translation

Judge each area on its own: working closely on the content does not make the idea shared. If you (the AI) produced most of that area, it is 3. If a person and you shaped that area together, 2. If the person only talked it through with you, 1. If it came from the person and you did not change it, 0 (an idea or outline the person gave you stays 0, even if you then built everything from it). When in doubt about a level, choose the higher one.

**The sentence**

Plain-text form, e.g. for footers, commit messages or alt text. Build it like this: list every area with level > 0 as "<area><separator><level>" plus "(<details>)" if any, joined by "; "; then the areas with level 0 joined by ", " followed by "<separator><level 0>"; end with "." and a space and the p sentence. If all areas are 0, use the "all zero" sentence plus the p sentence.

${vokabeln}

**Examples**

${beispiele}

**If you prefer a tool**

- MCP server: \`${SITE}mcp\` (Streamable HTTP, no sign-in). Tools \`machart_statement\` (create, same fields as the JSON schema) and \`machart_explain\` (explain a code). Add it in your agent's MCP settings.
- JSON: \`GET ${SITE}api/v3?idea=0&research=3&content=3&polish=3&details=text&own_view=false&lang=en\` or \`GET ${SITE}api/v3/<code>?lang=en\`. The first form answers with a redirect (301) to the second; follow it. Returns code, link, sentence, svg, markdown, html, meta tag and git trailer.
- Both only compute. They take no free text and store nothing about the work; the same honesty rules apply.

**Where to put it**

- Web page: a visible link, plus \`<meta name="machart" content="<code>">\` in the head. Do not load anything from machar.at in the work: a plain link is enough. For the badge image use the embed code (inline SVG) or the SVG file from the generator and put it into the work; it loads nothing.
- Markdown, README, issue, pull request: \`[Machart: <sentence>](${SITE}zeige.html#<code>)\`
- Git commit: trailer line \`Machart: <code>\` at the end of the message (like Co-authored-by).
- HTTP API that returns AI-made content: response header \`Machart: <code>\`.
- Anything else: the sentence plus the link.

## Docs

- [Specification](${SITE}spec.html): the same rules for people, German and English, with a table of all words
- [JSON schema](${SITE}schema/v3.json): a statement as an object (idea, research, content, polish, details, own_view)
- [MCP server](${SITE}mcp): tools machart_statement and machart_explain (Streamable HTTP, no sign-in)
- [JSON API](${SITE}api/v3/v3-c0333-k1-p0?lang=en): GET, explain a code or build one from parameters
- [Explanation page](${SITE}zeige.html#v3-c0333-k1-p0): what readers see when they open a link

## Optional

- [Generator](${SITE}): for people; pick the levels, copy link, image, embed code or QR code
- [License](${SITE}rechtliches.html): badge and vocabulary CC BY 4.0, credit "Machart (machar.at)"; code GNU AGPL-3.0
`;
fs.writeFileSync(path.join(WEB, 'llms.txt'), llms);

// --- schema/v3.json ---------------------------------------------------------------
const stufe = {type: 'integer', minimum: 0, maximum: 3, description: '0 myself, 1 discussed with AI, 2 together with AI, 3 by AI'};
const schema = {
  $schema: 'https://json-schema.org/draft/2020-12/schema',
  $id: SITE + 'schema/v3.json',
  title: 'Machart statement v3',
  description: 'How much AI was involved in a work. Encodes to the code v3-c<idea><research><content><polish>-k<sum of detail bits, lowercase hex 0 to 1f>-p<0|1>; link ' + SITE + 'zeige.html#<code>. Rules: ' + SITE + 'llms.txt',
  type: 'object',
  required: CAT_KEYS.concat('own_view'),
  additionalProperties: false,
  properties: {
    ...Object.fromEntries(CAT_KEYS.map((k, i) => [k, {...stufe, description: `${T.en.cats[i]} (${T.en.hints[i]}): ${stufe.description}`}])),
    details: {type: 'array', uniqueItems: true, items: {enum: SUB_KEYS},
      description: 'Optional. text, images, code, audio refine content (bits 1, 2, 4, 8); translation refines polish (bit 16). Ignored if that area is 0.'},
    own_view: {type: 'boolean', description: 'true = reflects the author\u2019s own view (p1). Agents: true only after a human confirmed it; otherwise false (p0).'},
  },
  examples: BEISPIELE.map(([s]) => ({
    ...Object.fromEntries(CAT_KEYS.map((k, i) => [k, s.c[i]])),
    details: SUB_KEYS.filter((_, j) => s.k >> j & 1),
    own_view: !!s.p,
  })),
};
fs.mkdirSync(path.join(WEB, 'schema'), {recursive: true});
fs.writeFileSync(path.join(WEB, 'schema', 'v3.json'), JSON.stringify(schema, null, 2) + '\n');

// --- spec.html ----------------------------------------------------------------------
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const tabelle = `<div class="scroll"><table class="spec"><thead><tr><th><span class="sr">Sprache / language</span></th>${CAT_KEYS.map((_, i) => `<th>c${i + 1}</th>`).join('')}<th>0</th><th>1</th><th>2</th><th>3</th><th>k</th><th>p1 / p0</th></tr></thead><tbody>` +
  LANGS.map(k => { const l = T[k]; return `<tr lang="${k}"><th>${k}</th>${l.cats.map(c => `<td>${esc(c)}</td>`).join('')}${l.lv.map(v => `<td>${esc(v)}</td>`).join('')}<td>${esc(l.subs.join(', '))}</td><td>${esc(l.ok)} / ${esc(l.notOk)}</td></tr>`; }).join('') +
  '</tbody></table></div>';
const bsp = lang => '<ul>' + BEISPIELE.map(([s]) => `<li><a href="zeige.html#${code(s)}"><code>${code(s)}</code></a><br>${esc(satzVonSeite(s, lang))}</li>`).join('') + '</ul>';
const html = `<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Machart · Für KI-Agenten und Schnittstellen</title>
<meta name="claude:search" content="Spezifikation der Machart-Angabe für Agenten und Schnittstellen: Aufbau des Codes v3-c…-k…-p…, Stufen 0 bis 3 je Bereich, Unterpunkte als Bitmaske, Regel zur eigenen Sicht, Satzbausteine in acht Sprachen, Einbindung als Link, Meta-Tag, Git-Trailer und HTTP-Kopf. Deutsch und Englisch; maschinenlesbar auch als llms.txt und JSON-Schema.">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<meta property="og:description" content="Spezifikation der Machart-Angabe für KI-Agenten und Schnittstellen.">
<meta property="og:image" content="https://machar.at/vorschau.png">
<meta property="og:image:alt" content="know your human – wie viel Mensch, wie viel Roboter? (hoffentlich) ehrliche Selbstauskünfte. machar.at">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="style.css">
<link rel="alternate" type="text/plain" href="llms.txt">
<style>
.spec-seite{max-width:1040px}
.spec-seite pre{white-space:pre-wrap;background:var(--rule);padding:10px 12px;font-size:14px}
.spec-seite code{font-size:.95em;overflow-wrap:anywhere}
table.spec{border-collapse:collapse;font-size:13px}
table.spec th,table.spec td{padding:5px 8px;border-bottom:1px solid var(--rule);text-align:left;vertical-align:top}
</style>
</head>
<body data-page="spec.html">
<header class="band top" id="top"></header>

<main class="band"><div class="wrap spec-seite">
  <!-- erzeugt von werkzeuge/spec-bauen.mjs aus den Übersetzungen in app.js; nicht von Hand ändern -->
  <div data-lang="de" lang="de">
    <h1>Machart für Agenten und Schnittstellen</h1>
    <p class="lead">Jeder KI-Agent und jedes Programm kann eine Machart-Angabe selbst bauen: Die ganze Angabe steht in einem kurzen Code im Link. Kein Konto, kein Schlüssel, kein Aufruf unseres Servers. Für Agenten gibt es dasselbe als <a href="llms.txt">llms.txt</a> und als <a href="schema/v3.json">JSON-Schema</a>.</p>
    <h2>Der Code</h2>
    <pre>v3-c&lt;Idee&gt;&lt;Recherche&gt;&lt;Inhalt&gt;&lt;Schliff&gt;-k&lt;hex&gt;-p&lt;0|1&gt;
${SITE}zeige.html#v3-c0333-k1-p0</pre>
    <ul>
      <li><code>c</code> und vier Ziffern, je Bereich 0 selbst, 1 mit KI besprochen, 2 gemeinsam mit KI, 3 von KI.</li>
      <li><code>k</code> und die Summe der freiwilligen Unterpunkte als Hex-Zahl in Kleinbuchstaben, <code>k0</code> bis <code>k1f</code>: 1 Text, 2 Bilder, 4 Code, 8 Ton gehören zu Inhalt, 16 Übersetzung zu Schliff. Bits eines Bereichs auf 0 weglassen. Beispiel: Text und Übersetzung = 1 + 16 = 17 = <code>k11</code>.</li>
      <li><code>p1</code> gibt meine eigene Sicht wieder, <code>p0</code> nicht von mir durchgesehen. <b>Ein Agent setzt p1 nur, wenn ein Mensch es ausdrücklich bestätigt hat.</b></li>
    </ul>
    <h2>Wohin damit</h2>
    <ul>
      <li>Webseite: sichtbarer Link, dazu <code>&lt;meta name="machart" content="v3-…"&gt;</code> im Kopf. Nichts von machar.at ins Werk laden, ein Link genügt; für die Plakette den Einbettcode oder die SVG-Datei aus dem Generator ins Werk legen (lädt nichts nach).</li>
      <li>Markdown, README, Issue: <code>[Machart: &lt;Satz&gt;](${SITE}zeige.html#v3-…)</code></li>
      <li>Git-Commit: Zeile <code>Machart: v3-…</code> am Ende der Nachricht, wie <code>Co-authored-by</code>.</li>
      <li>HTTP-Schnittstelle, die KI-Inhalte ausliefert: Kopf <code>Machart: v3-…</code>.</li>
    </ul>
    <h2>Lieber ein Werkzeug?</h2>
    <ul>
      <li>MCP-Server: <code>${SITE}mcp</code> (Streamable HTTP, ohne Anmeldung) mit den Werkzeugen <code>machart_statement</code> und <code>machart_explain</code>. In den MCP-Einstellungen des Agenten eintragen.</li>
      <li>JSON: <code>GET ${SITE}api/v3?idea=0&amp;research=3&amp;content=3&amp;polish=3&amp;details=text&amp;own_view=false&amp;lang=de</code> oder <code>GET ${SITE}api/v3/&lt;code&gt;?lang=de</code>. Die erste Form leitet per 301 auf die zweite um. Liefert Code, Link, Satz, SVG, Markdown, HTML, Meta-Tag und Git-Trailer.</li>
      <li>Beide rechnen nur. Sie nehmen keinen Freitext an und speichern nichts über das Werk; es gelten dieselben Regeln zur Ehrlichkeit.</li>
    </ul>
    <h2>Anweisung für Agenten zum Einfügen</h2>
    <pre>Wenn du an einem Werk mitarbeitest, das veröffentlicht wird, schlage am Ende eine Machart-Angabe vor (ich kann sie auch weglassen). Schätze je Bereich (Idee, Recherche, Inhalt, Schliff) deinen Anteil ehrlich nach dem, was in unserer Sitzung wirklich passiert ist, auf der Stufe 0–3 ein, mit einem kurzen Grund je Bereich, und baue den Link nach ${SITE}llms.txt. Setze p1 nur, wenn ich bestätige, dass das Werk meine eigene Sicht wiedergibt, sonst p0. Gib Link und Satz aus.</pre>
    <h2>Beispiele</h2>
    ${bsp('de')}
  </div>
  <div data-lang="en" lang="en">
    <h1>Machart for agents and APIs</h1>
    <p class="lead">Any AI agent or program can build a Machart statement on its own: the whole statement is a short code inside the link. No account, no key, no call to our server. For agents the same is available as <a href="llms.txt">llms.txt</a> and as a <a href="schema/v3.json">JSON schema</a>.</p>
    <h2>The code</h2>
    <pre>v3-c&lt;idea&gt;&lt;research&gt;&lt;content&gt;&lt;polish&gt;-k&lt;hex&gt;-p&lt;0|1&gt;
${SITE}zeige.html#v3-c0333-k1-p0</pre>
    <ul>
      <li><code>c</code> and four digits, per area 0 myself, 1 discussed with AI, 2 together with AI, 3 by AI.</li>
      <li><code>k</code> and the sum of the optional details as lowercase hex, <code>k0</code> to <code>k1f</code>: 1 text, 2 images, 4 code, 8 audio refine content, 16 translation refines polish. Leave out bits of an area that is 0. Example: text and translation = 1 + 16 = 17 = <code>k11</code>.</li>
      <li><code>p1</code> reflects my own view, <code>p0</code> not reviewed by me. <b>An agent uses p1 only if a human explicitly confirmed it.</b></li>
    </ul>
    <h2>Where to put it</h2>
    <ul>
      <li>Web page: a visible link, plus <code>&lt;meta name="machart" content="v3-…"&gt;</code> in the head. Load nothing from machar.at in the work, a link is enough; for the badge put the embed code or the SVG file from the generator into the work (loads nothing).</li>
      <li>Markdown, README, issue: <code>[Machart: &lt;sentence&gt;](${SITE}zeige.html#v3-…)</code></li>
      <li>Git commit: a line <code>Machart: v3-…</code> at the end of the message, like <code>Co-authored-by</code>.</li>
      <li>HTTP API that returns AI-made content: header <code>Machart: v3-…</code>.</li>
    </ul>
    <h2>Prefer a tool?</h2>
    <ul>
      <li>MCP server: <code>${SITE}mcp</code> (Streamable HTTP, no sign-in) with the tools <code>machart_statement</code> and <code>machart_explain</code>. Add it in your agent's MCP settings.</li>
      <li>JSON: <code>GET ${SITE}api/v3?idea=0&amp;research=3&amp;content=3&amp;polish=3&amp;details=text&amp;own_view=false&amp;lang=en</code> or <code>GET ${SITE}api/v3/&lt;code&gt;?lang=en</code>. The first form answers with a redirect (301) to the second. Returns code, link, sentence, SVG, markdown, HTML, meta tag and git trailer.</li>
      <li>Both only compute. They take no free text and store nothing about the work; the same honesty rules apply.</li>
    </ul>
    <h2>Instruction for agents, ready to paste</h2>
    <pre>When you help create a work that will be published, suggest a Machart statement at the end (I may leave it out). Estimate your share per area (idea, research, content, polish) honestly from what really happened in our session, on a level 0–3 with one short reason per area, and build the link following ${SITE}llms.txt. Use p1 only if I confirm the work reflects my own view, otherwise p0. Output link and sentence.</pre>
    <h2>Examples</h2>
    ${bsp('en')}
  </div>
  <h2 data-lang="de" lang="de">Wörter in allen Sprachen</h2>
  <h2 data-lang="en" lang="en">Words in all languages</h2>
  ${tabelle}
</div></main>

<script src="app.js"></script>
</body>
</html>
`;
fs.writeFileSync(path.join(WEB, 'spec.html'), html);
console.log(`gebaut: web/llms.txt, web/schema/v3.json, web/spec.html (Satzregel an ${geprueft} Angaben geprueft)`);
// Die Vorlage hat einen leeren Kopf und leere data-t: gleich die festen deutschen Texte einsetzen (ohne JavaScript lesbar)
const {execFileSync} = await import('node:child_process');
execFileSync(process.execPath, [path.join(path.dirname(new URL(import.meta.url).pathname), 'texte-einsetzen.mjs')], {stdio: 'inherit'});
