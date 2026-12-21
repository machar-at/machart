// Die Erklärseite web/spec.html (Menü „Erklärung“): erst was Machart ist, dann die Technik. Gebaut von
// spec-bauen.mjs; Code, Sätze, Plakette und Schemata kommen aus app.js und web/schema/, nicht von Hand.
// Aufbau: Inhalt links, Text in der Mitte, Randnotizen rechts (nach Tufte); schmal alles untereinander.
// Jeder Abschnitt hat eine Kennung für alle Sprachen und besteht aus Teilen: {de, en} oder für alle gleich (Text).
// „Was es ist“ gibt es in allen acht Sprachen, die Technik auf Deutsch und Englisch.
import fs from 'node:fs';
import path from 'node:path';
import {WEB, SITE, QUELLE, EIGEN, esc} from './app-laden.mjs';

const pre = s => `<pre translate="no">${esc(s.trim())}</pre>`;
const c = s => `<code translate="no">${esc(s)}</code>`;
// Tabelle: Kopf und Zeilen als fertiges HTML; die erste Spalte ist die Zeilenüberschrift
const tab = (kopf, zeilen) => `<table class="tafel"><thead><tr>${kopf.map(k => `<th scope="col">${k}</th>`).join('')}</tr></thead><tbody>` +
  zeilen.map(([z, ...r]) => `<tr><th scope="row">${z}</th>${r.map(x => `<td>${x}</td>`).join('')}</tr>`).join('') + '</tbody></table>';
// Eine Fassung je Sprache in t, Deutsch sichtbar. Reihenfolge de, en, dann die übrigen (texte-einsetzen.mjs verlässt sich
// darauf). Fehlt eine Sprache, zeigt app.js Englisch; Geschwister müssen darum dieselben Sprachen haben.
const fassungen = (tag, t, attr = '') => Object.keys(t).map(l => `<${tag}${attr} data-lang="${l}" lang="${l}"${l === 'de' ? '' : ' hidden'}>${t[l]}</${tag}>`).join('');
const datei = (name, t) => `<details><summary>${fassungen('span', t)}</summary><p><a href="schema/${name}">${name}</a></p>${pre(fs.readFileSync(path.join(WEB, 'schema', name), 'utf8'))}</details>`;

// K: window.KIH aus app.js; anweisung(l): Anweisung für Agenten; woerter: fertiges HTML
export function erklaerseite({K, anweisung, woerter}) {
  const {T} = K, B = {c: [0, 1, 2, 3], k: 1, p: 1}, code = K.encode(B), link = `${SITE}zeige.html#${code}`;
  const satz = l => K.sentence(B, l), zahl = B.c[0] << 12 | B.c[1] << 10 | B.c[2] << 8 | B.c[3] << 6 | B.k << 1 | B.p;
  // Eigene Kennungen je Sprache: eine Form im verborgenen Block beschnitte sonst die sichtbare nicht
  // Nur Deutsch und Englisch stehen fest in der Seite; die übrigen brauchen ohnehin JavaScript, dort zeichnet web/spec.js
  const plakette = l => l === 'de' || l === 'en' ? `<p class="bild">${K.badge(B, l).replace(/\bmc-(?=\d)/g, `mc-${l}-`)}</p>` : `<p class="bild" data-plakette="${code}" lang="${l}"></p>`;
  const EIGENE = K.decode('#' + EIGEN);
  const plaketteEigen = l => `<p class="bild">${K.badge(EIGENE, l, {href: `${SITE}zeige.html#${EIGEN}`}).replace(/\bmc-(?=\d)/g, `me-${l}-`)}</p>`;
  // Randnotiz: Ziffer im Text, die Notiz direkt dahinter (vorgelesen und schmal an derselben Stelle)
  const zaehler = Object.fromEntries(Object.keys(T).map(l => [l, 0]));
  const rand = (l, t) => { const n = ++zaehler[l]; return `<sup>${n}</sup><span class="rand"><sup>${n}</sup> ${t}</span>`; };
  const bereiche = l => T[l].cats.map((name, i) => [`${K.shapeIcon(i, 3).replace(/\bmc-(?=\d)/g, `mc-${l}-`)} ${esc(name)}`, esc(T[l].hints[i])]);
  // Was die Stufen meinen, wie in llms.txt („How to choose the levels“)
  const MEINT = {de: ['kam vom Menschen, die KI hat daran nichts geändert', 'der Mensch hat es nur mit der KI durchgesprochen', 'Mensch und KI haben es zusammen erarbeitet', 'das meiste stammt von der KI'],
    en: ['came from the person, AI changed nothing about it', 'the person only talked it through with AI', 'person and AI worked it out together', 'most of it was made by AI'],
    fr: ['vient de la personne, l’IA n’y a rien changé', 'la personne en a seulement discuté avec l’IA', 'la personne et l’IA l’ont élaboré ensemble', 'l’essentiel vient de l’IA'],
    it: ['viene dalla persona, l’IA non ha cambiato nulla', 'la persona ne ha solo discusso con l’IA', 'la persona e l’IA l’hanno elaborato insieme', 'la maggior parte viene dall’IA'],
    es: ['viene de la persona, la IA no cambió nada', 'la persona solo lo comentó con la IA', 'la persona y la IA lo elaboraron juntas', 'la mayor parte viene de la IA'],
    pt: ['vem da pessoa, a IA não alterou nada', 'a pessoa apenas o discutiu com a IA', 'a pessoa e a IA elaboraram-no em conjunto', 'a maior parte vem da IA'],
    nl: ['komt van de mens, AI heeft er niets aan veranderd', 'de mens heeft het alleen met AI besproken', 'mens en AI hebben het samen uitgewerkt', 'het meeste komt van AI'],
    pl: ['pochodzi od człowieka, AI niczego nie zmieniła', 'człowiek tylko omówił to z AI', 'człowiek i AI opracowali to razem', 'większość pochodzi od AI']};
  const stufen = l => T[l].lv.map((name, i) => [`${i} ${esc(name)}`, MEINT[l][i]]);

  const jsonld = JSON.stringify({'@context': 'https://schema.org', '@type': 'Article', identifier: {'@type': 'PropertyValue',
    propertyID: 'https://machar.at/ns/v1#statement', name: 'Machart statement', value: code, url: link, description: satz('en')}}, null, 2);
  const xml = `<machart xmlns="https://machar.at/ns/v1" code="${code}">
  <idea>0</idea>
  <research>1</research>
  <content>2</content>
  <polish>3</polish>
  <details><text/></details>
  <own_view>true</own_view>
  <sentence lang="en">${satz('en')}</sentence>
  <link>${link}</link>
</machart>`;
  const objekt = JSON.stringify({idea: 0, research: 1, content: 2, polish: 3, details: ['text'], own_view: true}, null, 2);
  const exifConfig = `%Image::ExifTool::UserDefined = (
  'Image::ExifTool::XMP::Main' => {
    machart => { SubDirectory => {
      TagTable => 'Image::ExifTool::UserDefined::machart' } },
  },
);
%Image::ExifTool::UserDefined::machart = (
  GROUPS    => { 0 => 'XMP', 1 => 'XMP-machart', 2 => 'Other' },
  NAMESPACE => { 'machart' => 'https://machar.at/ns/v1#' },
  WRITABLE  => 'string',
  code => { }, link => { },
);
1;`;
  const xmp = `<rdf:Description rdf:about=""
    xmlns:machart="https://machar.at/ns/v1#">
  <machart:code>${code}</machart:code>
  <machart:link>${link}</machart:link>
</rdf:Description>`;
  const h3 = (de, en) => fassungen('h3', {de, en});

  const DETAILS = ['text', 'images', 'code', 'audio', 'translation'].map(c).join(', ');
  const FELDER = ['code', 'link', 'lang', 'sentence', 'short', 'statement', 'markdown', 'meta', 'git_trailer', 'http_header', 'comment', 'jsonld', 'xml'].map(c).join(', ');

  // [Kennung, Eintrag in der Navigation, Überschrift, Teile]
  const ABSCHNITTE = [
    ['about', {de: 'Was es ist', en: 'What it is', fr: 'Ce que c’est', it: 'Che cos’è', es: 'Qué es', pt: 'O que é', nl: 'Wat het is', pl: 'Co to jest'}, {de: 'Eine Plakette, die sagt, wie viel KI in einem Werk steckt', en: 'A badge that says how much AI is in a work', fr: 'Un badge qui dit quelle part d’IA contient une œuvre', it: 'Un badge che dice quanta IA c’è in un’opera', es: 'Una insignia que dice cuánta IA hay en una obra', pt: 'Um selo que diz quanta IA há numa obra', nl: 'Een badge die zegt hoeveel AI er in een werk zit', pl: 'Plakietka, która mówi, ile AI jest w utworze'}, [
      {de: `<p>Wer einen Text, ein Bild, ein Programm oder eine Aufnahme veröffentlicht, sagt mit Machart in einer Zeile, wobei KI beteiligt war und wie stark. Leser sehen die Plakette, klicken darauf und bekommen die Erklärung in ihrer Sprache.${rand('de', 'Der Name antwortet auf die Frage „Wie ist das gemacht?“')}</p>
      ${plakette('de')}
      <p>Diese Plakette heißt ausgeschrieben: „${esc(satz('de'))}“ Vier Formen stehen für vier Bereiche der Arbeit. Je voller eine Form, desto mehr kam von der KI; die Zahl darin sagt dasselbe. Das schwarze Feld links zeigt die Skala von 0 (leer) bis 3 (voll).</p>
      ${tab(['Bereich', 'Was dazugehört'], bereiche('de'))}
      ${tab(['Stufe', 'Bedeutung'], stufen('de'))}
      <p>Das Feld ganz rechts sagt, ob die Person, die das Werk veröffentlicht, hinter dem Ergebnis steht. „${esc(T.de.resp[1])}“ heißt: Ich stehe dahinter. „${esc(T.de.resp[0])}“ heißt: Ich habe es so übernommen, wie die KI es geliefert hat.</p>
      <p>Machart ist eine Selbstauskunft und kein Nachweis. Niemand prüft sie, und sie erkennt keine KI. Du brauchst dafür kein Konto. Am schnellsten geht es mit dem <a href="index.html">Generator</a>; alles Weitere hier ist für Leute, die es selbst einbauen wollen.</p>`,
       en: `<p>If you publish a text, an image, a program or a recording, Machart lets you say in one line where AI was involved and how much. Readers see the badge, click it and get the explanation in their own language.${rand('en', '“Machart” is German for the way something is made.')}</p>
      ${plakette('en')}
      <p>Spelled out, this badge reads: “${esc(satz('en'))}” Four shapes stand for four areas of the work. The fuller a shape, the more came from AI; the number inside says the same. The black field on the left shows the scale from 0 (empty) to 3 (full).</p>
      ${tab(['Area', 'What belongs to it'], bereiche('en'))}
      ${tab(['Level', 'Meaning'], stufen('en'))}
      <p>The field on the far right says whether the person who publishes the work stands behind the result. “${esc(T.en.resp[1])}” means: I stand behind it. “${esc(T.en.resp[0])}” means: I used it the way the AI delivered it.</p>
      <p>Machart is a self-declaration, not proof. Nobody checks it, and it does not detect AI. You need no account. The <a href="index.html">generator</a> is the quickest way; everything below is for people who want to build it in themselves.</p>`,
       fr: `<p>Si vous publiez un texte, une image, un programme ou un enregistrement, Machart vous permet de dire en une ligne où l’IA est intervenue et dans quelle mesure. Les lecteurs voient le badge, cliquent dessus et obtiennent l’explication dans leur langue.${rand('fr', '« Machart » est un mot allemand qui désigne la façon dont une chose est faite.')}</p>
      ${plakette('fr')}
      <p>En toutes lettres, ce badge dit : « ${esc(satz('fr'))} » Quatre formes représentent quatre domaines du travail. Plus une forme est remplie, plus l’IA y a contribué ; le chiffre à l’intérieur dit la même chose. Le champ noir à gauche montre l’échelle de 0 (vide) à 3 (plein).</p>
      ${tab(['Domaine', 'Ce qu’il comprend'], bereiche('fr'))}
      ${tab(['Niveau', 'Signification'], stufen('fr'))}
      <p>Le champ tout à droite indique si la personne qui publie l’œuvre assume le résultat. « ${esc(T.fr.resp[1])} » signifie : je l’assume. « ${esc(T.fr.resp[0])} » signifie : je l’ai repris tel que l’IA l’a livré.</p>
      <p>Machart est une déclaration volontaire, pas une preuve. Personne ne la vérifie, et Machart ne détecte pas l’IA. Aucun compte n’est nécessaire. Le plus rapide est d’utiliser le <a href="index.html">générateur</a>. La suite de cette page s’adresse à celles et ceux qui veulent l’intégrer eux-mêmes ; elle est en anglais.</p>`,
       it: `<p>Se pubblichi un testo, un’immagine, un programma o una registrazione, con Machart dici in una riga dove è intervenuta l’IA e in che misura. Chi legge vede il badge, ci clicca e ottiene la spiegazione nella propria lingua.${rand('it', '«Machart» è una parola tedesca che indica il modo in cui una cosa è fatta.')}</p>
      ${plakette('it')}
      <p>Per esteso, questo badge dice: «${esc(satz('it'))}» Quattro forme rappresentano quattro ambiti del lavoro. Più una forma è piena, più è venuto dall’IA; il numero al suo interno dice la stessa cosa. Il campo nero a sinistra mostra la scala da 0 (vuoto) a 3 (pieno).</p>
      ${tab(['Ambito', 'Che cosa comprende'], bereiche('it'))}
      ${tab(['Livello', 'Significato'], stufen('it'))}
      <p>Il campo all’estrema destra dice se chi pubblica l’opera risponde del risultato. «${esc(T.it.resp[1])}» significa: ne rispondo io. «${esc(T.it.resp[0])}» significa: l’ho usato così come l’IA l’ha fornito.</p>
      <p>Machart è un’autodichiarazione, non una prova. Nessuno la verifica, e Machart non riconosce l’IA. Non serve un account. Il modo più rapido è il <a href="index.html">generatore</a>. Il resto di questa pagina è per chi vuole integrarlo da sé ed è in inglese.</p>`,
       es: `<p>Si publicas un texto, una imagen, un programa o una grabación, con Machart dices en una línea dónde intervino la IA y en qué medida. Quien lee ve la insignia, hace clic en ella y obtiene la explicación en su idioma.${rand('es', '«Machart» es una palabra alemana que designa la forma en que algo está hecho.')}</p>
      ${plakette('es')}
      <p>En palabras, esta insignia dice: «${esc(satz('es'))}» Cuatro formas representan cuatro áreas del trabajo. Cuanto más llena está una forma, más vino de la IA; el número en su interior dice lo mismo. El campo negro de la izquierda muestra la escala de 0 (vacío) a 3 (lleno).</p>
      ${tab(['Área', 'Qué incluye'], bereiche('es'))}
      ${tab(['Nivel', 'Significado'], stufen('es'))}
      <p>El campo de la derecha dice si la persona que publica la obra responde del resultado. «${esc(T.es.resp[1])}» significa: respondo de ello. «${esc(T.es.resp[0])}» significa: lo usé tal como lo entregó la IA.</p>
      <p>Machart es una autodeclaración, no una prueba. Nadie la comprueba, y Machart no detecta la IA. No hace falta una cuenta. Lo más rápido es el <a href="index.html">generador</a>. El resto de esta página es para quienes quieran integrarlo por su cuenta y está en inglés.</p>`,
       pt: `<p>Quem publica um texto, uma imagem, um programa ou uma gravação diz com o Machart, numa linha, onde a IA participou e em que medida. Quem lê vê o selo, clica nele e obtém a explicação na sua língua.${rand('pt', '«Machart» é uma palavra alemã que designa a forma como algo é feito.')}</p>
      ${plakette('pt')}
      <p>Por extenso, este selo diz: «${esc(satz('pt'))}» Quatro formas representam quatro áreas do trabalho. Quanto mais cheia está uma forma, mais veio da IA; o número no interior diz o mesmo. O campo preto à esquerda mostra a escala de 0 (vazio) a 3 (cheio).</p>
      ${tab(['Área', 'O que inclui'], bereiche('pt'))}
      ${tab(['Nível', 'Significado'], stufen('pt'))}
      <p>O campo mais à direita diz se a pessoa que publica a obra responde pelo resultado. «${esc(T.pt.resp[1])}» significa: respondo por ele. «${esc(T.pt.resp[0])}» significa: usei-o tal como a IA o entregou.</p>
      <p>O Machart é uma autodeclaração, não uma prova. Ninguém a verifica, e o Machart não deteta IA. Não é preciso ter conta. O mais rápido é o <a href="index.html">gerador</a>. O resto desta página é para quem quer integrá-lo por conta própria e está em inglês.</p>`,
       nl: `<p>Als je een tekst, een afbeelding, een programma of een opname publiceert, zeg je met Machart in één regel waar AI bij betrokken was en in welke mate. Lezers zien de badge, klikken erop en krijgen de uitleg in hun eigen taal.${rand('nl', '‘Machart’ is Duits voor de manier waarop iets gemaakt is.')}</p>
      ${plakette('nl')}
      <p>Voluit zegt deze badge: ‘${esc(satz('nl'))}’ Vier vormen staan voor vier onderdelen van het werk. Hoe voller een vorm, hoe meer er van AI kwam; het cijfer erin zegt hetzelfde. Het zwarte vak links toont de schaal van 0 (leeg) tot 3 (vol).</p>
      ${tab(['Onderdeel', 'Wat erbij hoort'], bereiche('nl'))}
      ${tab(['Niveau', 'Betekenis'], stufen('nl'))}
      <p>Het vak helemaal rechts zegt of degene die het werk publiceert achter het resultaat staat. ‘${esc(T.nl.resp[1])}’ betekent: ik sta erachter. ‘${esc(T.nl.resp[0])}’ betekent: ik heb het overgenomen zoals AI het leverde.</p>
      <p>Machart is een eigen verklaring, geen bewijs. Niemand controleert die, en Machart herkent geen AI. Je hebt geen account nodig. Het snelst gaat het met de <a href="index.html">generator</a>. De rest van deze pagina is voor wie het zelf wil inbouwen en is in het Engels.</p>`,
       pl: `<p>Publikując tekst, obraz, program lub nagranie, możesz dzięki Machart powiedzieć w jednym wierszu, gdzie i w jakim stopniu brała udział AI. Czytelnicy widzą plakietkę, klikają ją i dostają wyjaśnienie w swoim języku.${rand('pl', '„Machart” to niemieckie słowo oznaczające sposób, w jaki coś jest zrobione.')}</p>
      ${plakette('pl')}
      <p>Słowami ta plakietka mówi: „${esc(satz('pl'))}” Cztery kształty oznaczają cztery obszary pracy. Im pełniejszy kształt, tym więcej pochodzi od AI; cyfra w środku mówi to samo. Czarne pole po lewej pokazuje skalę od 0 (puste) do 3 (pełne).</p>
      ${tab(['Obszar', 'Co obejmuje'], bereiche('pl'))}
      ${tab(['Poziom', 'Znaczenie'], stufen('pl'))}
      <p>Pole po prawej mówi, czy osoba publikująca utwór bierze odpowiedzialność za wynik. „${esc(T.pl.resp[1])}” oznacza: biorę za to odpowiedzialność. „${esc(T.pl.resp[0])}” oznacza: użyto tak, jak dostarczyła to AI.</p>
      <p>Machart to deklaracja własna, a nie dowód. Nikt jej nie sprawdza, a Machart nie wykrywa AI. Konto nie jest potrzebne. Najszybciej działa <a href="index.html">generator</a>. Dalsza część strony jest dla osób, które chcą wbudować to samodzielnie, i jest po angielsku.</p>`},
    ]],

    ['self', {de: 'Machart selbst', en: 'Machart itself'}, {de: 'Wie Machart gemacht ist', en: 'How Machart itself is made'}, [
      {de: `${plaketteEigen('de')}
      <p>„${esc(K.sentence(EIGENE, 'de'))}“ Einfall, Gestaltung und Entscheidungen sind im Gespräch zwischen einem Menschen und einem KI-Agenten entstanden. Vom Menschen kommen zum Beispiel eine Farbe und Form je Bereich, die Reihenfolge nach dem Regenbogen, die schwarze Legende und „know your human“. Recherchiert, programmiert, geschrieben und übersetzt hat der Agent. Die Übersetzungen hat kein Muttersprachler geprüft.</p>`,
       en: `${plaketteEigen('en')}
      <p>“${esc(K.sentence(EIGENE, 'en'))}” The idea, the design and the decisions came out of a conversation between a person and an AI agent. The person contributed, for example, one colour and shape per area, the rainbow order, the black legend and “know your human”. The agent did the research, wrote the code and the texts, and translated them. No native speaker has checked the translations.</p>`},
    ]],

    ['code', {de: 'Der Code', en: 'The code'}, {de: 'Der Code trägt die ganze Angabe', en: 'The code carries the whole statement'}, [
      {de: `<p>Hinter jeder Plakette steckt ein kurzer Code, den man ohne Datenbank lesen kann.${rand('de', 'Im Link steht der Code hinter dem #. Diesen Teil schickt der Browser nicht an den Server.')}</p>`,
       en: `<p>Behind every badge there is a short code that can be read without a database.${rand('en', 'In the link the code comes after the #. Browsers do not send that part to the server.')}</p>`},
      pre(link),
      {de: tab(['Teil', 'Bedeutung'], [
        [c('v1'), 'Fassung der Spezifikation'],
        [c('a0123'), 'Bereiche (areas): je eine Ziffer 0 bis 3 für Idee, Recherche, Inhalt und Schliff, immer in dieser Reihenfolge'],
        [c('d1'), 'Unterpunkte (details), freiwillig: Summe der Werte unten, als Hex-Zahl von <code>0</code> bis <code>1f</code>'],
        [c('m1'), '<code>m1</code> (mine) spricht für mich, <code>m0</code> ungeprüft'],
      ]) + `<p>Die Unterpunkte sagen genauer, was gemeint ist: beim Inhalt 1 Text, 2 Bilder, 4 Code, 8 Ton; beim Schliff 16 Übersetzung. Text und Übersetzung ergeben 1 + 16 = 17, also <code>d11</code>.</p>
      <p>Zwei Regeln: Unterpunkte eines Bereichs mit Stufe 0 fallen weg, und wenn alle vier Bereiche 0 sind, gilt immer <code>m1</code>. Geschrieben wird der Code immer klein und ohne führende Null:</p>`,
       en: tab(['Part', 'Meaning'], [
        [c('v1'), 'Version of the specification'],
        [c('a0123'), 'Areas: one digit from 0 to 3 each for idea, research, content and polish, always in this order'],
        [c('d1'), 'Details, optional: sum of the values below, as a hex number from <code>0</code> to <code>1f</code>'],
        [c('m1'), '<code>m1</code> (mine) speaks for me, <code>m0</code> unchecked'],
      ]) + `<p>Details say more precisely what is meant: for content 1 text, 2 images, 4 code, 8 audio; for polish 16 translation. Text and translation add up to 1 + 16 = 17, which is <code>d11</code>.</p>
      <p>Two rules: details of an area at level 0 are dropped, and if all four areas are 0, it is always <code>m1</code>. The code is always written in lower case and without a leading zero:</p>`},
      pre('v1-a[0-3]{4}-d1?[0-9a-f]-m[01]'),
      {de: `<p>Beim Suchen sei großzügig und ignoriere Groß- und Kleinschreibung. Lies nur, was die Stufen erlauben: Unterpunkte zu Stufe 0 fallen weg, von <code>d</code> zählen nur die fünf Werte oben (<code>d</code> modulo 32), <code>a0000</code> ist immer <code>m1</code>.</p>`,
       en: `<p>When searching, be generous and ignore case. Read only what the levels allow: details of level 0 are dropped, of <code>d</code> only the five values above count (<code>d</code> modulo 32), <code>a0000</code> is always <code>m1</code>.</p>`},
      pre('(?<![0-9a-z])v1-a[0-3]{4}-d[0-9a-f]{1,2}-m[01](?![0-9a-z])'),
    ]],

    ['sentence', {de: 'Satz und Kurzform', en: 'Sentence and short form'}, {de: 'Satz und Kurzform', en: 'Sentence and short form'}, [
      {de: `<p>Der Satz steht für die Plakette, wo kein Bild hinpasst, etwa im Alternativtext.${rand('de', 'Jede Angabe hat je Sprache genau einen Satz, und jeder Satz gehört zu genau einer Angabe. So führt er auch zurück zum Code.')}</p>
      ${pre(satz('de'))}
      <p>Die höchste Stufe kommt zuerst. Bereiche derselben Stufe verbindet ein Komma, dann folgen Trenner und Stufe; zwischen den Gruppen steht ein Semikolon, am Ende der Schlusssatz zu <code>m</code>. Unterpunkte stehen in Klammern hinter ihrem Bereich. Sind alle vier Stufen gleich, heißt es „${esc(T.de.all)} ${esc(T.de.lv[3])} (${esc(T.de.subs[0])}, ${esc(T.de.subs[4])}).“, ganz ohne KI „${esc(T.de.none)} ${esc(T.de.ok)}“ Alle Bausteine: <a href="#words">Wörter</a>.</p>
      <p>Noch kürzer, ohne Unterpunkte, etwa für eine Bio:${rand('de', 'Vorleseprogramme lesen die Zeichen wörtlich vor („schwarzes Quadrat“). Wo das zählt, nimm den Satz.')}</p>
      ${pre(K.short(B, 'de'))}`,
       en: `<p>The sentence stands in for the badge where no image fits, for example in alt text.${rand('en', 'Every statement has exactly one sentence per language, and every sentence belongs to exactly one statement. So it also leads back to the code.')}</p>
      ${pre(satz('en'))}
      <p>The highest level comes first. Areas at the same level are joined by commas, followed by separator and level; semicolons go between the groups, the closing sentence for <code>m</code> at the end. Details follow their area in brackets. If all four levels are equal, it is “${esc(T.en.all)} ${esc(T.en.lv[3])} (${esc(T.en.subs[0])}, ${esc(T.en.subs[4])}).”, entirely without AI “${esc(T.en.none)} ${esc(T.en.ok)}” All parts: <a href="#words">words</a>.</p>
      <p>Even shorter, without details, for example for a bio:${rand('en', 'Screen readers read the characters aloud (“black square”). Where that matters, use the sentence.')}</p>
      ${pre(K.short(B, 'en'))}`},
    ]],

    ['place', {de: 'Anbringen', en: 'Where to put it'}, {de: 'Eine Angabe anbringen', en: 'Attaching a statement'}, [
      {de: `<p>Lade nichts von machar.at in dein Werk: Einbettcode und Bilddatei aus dem Generator bringen alles mit.</p>
      ${tab(['Wo', 'Was'], [
        ['Webseite', `Link oder Plakette, dazu im Kopf ${c(`<meta name="machart" content="${code}">`)}`],
        ['Markdown', c(`[Machart: <Satz>](${SITE}zeige.html#<Code>)`)],
        ['README mit Plakette', `SVG-Datei aus dem Generator ins Repository legen, dann ${c(`[![Machart: <Satz>](machart-<Code>.svg)](${SITE}zeige.html#<Code>)`)}`],
        ['Git-Commit', `letzte Zeile: ${c(`Machart: ${SITE}zeige.html#<Code>`)}`],
        ['Einzelne Code-Datei', `Kommentar oben: ${c('# Machart: <Link>')}`],
        ['HTTP-Antwort', `Kopfzeile ${c(`Machart: ${code}`)}`],
        ['Mail, soziale Netzwerke', 'PNG-Datei der Plakette und Link'],
        ['Podcast, Video', 'Satz sprechen oder einblenden, Link in die Shownotes'],
        ['Druck', 'Plakette ab 20 mm Breite und Link; kleiner oder schwarz-weiß den Satz'],
        ['Sonst überall', c('Machart: <Satz> <Link>')],
      ])}`,
       en: `<p>Load nothing from machar.at into your work: the embed code and the image file from the generator bring everything along.</p>
      ${tab(['Where', 'What'], [
        ['Web page', `link or badge, plus in the head ${c(`<meta name="machart" content="${code}">`)}`],
        ['Markdown', c(`[Machart: <sentence>](${SITE}zeige.html#<code>)`)],
        ['README with badge', `put the SVG file from the generator into the repository, then ${c(`[![Machart: <sentence>](machart-<code>.svg)](${SITE}zeige.html#<code>)`)}`],
        ['Git commit', `last line: ${c(`Machart: ${SITE}zeige.html#<code>`)}`],
        ['Single code file', `comment near the top: ${c('# Machart: <link>')}`],
        ['HTTP response', `header ${c(`Machart: ${code}`)}`],
        ['Mail, social networks', 'PNG file of the badge and link'],
        ['Podcast, video', 'speak or show the sentence, link in the show notes'],
        ['Print', 'badge from 20 mm wide and link; smaller or in black and white, the sentence'],
        ['Anywhere else', c('Machart: <sentence> <link>')],
      ])}`},
      h3('Regel für Open-Source-Projekte', 'Rule for open source projects'),
      {de: `<p>Wer Beiträge mit KI annimmt und wissen will, was von ihr kommt, kann das in <code>CONTRIBUTING.md</code> schreiben:</p>`,
       en: `<p>If your project accepts contributions made with AI and wants to know which part that was, put this into <code>CONTRIBUTING.md</code>:</p>`},
      pre(`## Use of AI

Say in every pull request where AI was involved, as a Machart statement
(${SITE}): one line in the description, or in each commit the trailer

    Machart: ${SITE}zeige.html#<code>

"No AI" is a statement too. Submit only what you understand and stand
behind; we do not review anything marked "unchecked".`),
    ]],

    ['metadata', {de: 'Metadaten', en: 'Metadata'}, {de: 'Metadaten schreiben und lesen', en: 'Writing and reading metadata'}, [
      {de: `<p>Die Angabe kann in der Datei selbst mitreisen. Der <a href="index.html">Generator</a> schreibt sie hinein, die Seite <a href="zeige.html">Angabe</a> liest sie aus, beides im Browser und ohne Upload.${rand('de', 'Viele Plattformen entfernen Metadaten beim Hochladen, ein sichtbarer Link bleibt also wichtig. Trägt die Datei schon einen signierten Herkunftsnachweis (<a href="https://c2pa.org/">C2PA</a>), kann jede Änderung ihn ungültig machen.')} Im Feld steht der Link, im XMP stehen Code und Link.</p>
      ${tab(['Datei', 'Feld'], [
        ['JPEG, PNG', `XMP ${c('machart:code')} und ${c('machart:link')}`],
        ['PDF', `${c('/Machart')} im Info-Wörterbuch, dazu XMP wie beim Bild`],
        ['MP4, MOV, M4A', `XMP wie beim Bild, im ${c('uuid')}-Block ${c('BE7ACFCB-97A9-42E8-9C71-999491E3AFAC')}`],
        ['MP3', `ID3v2-Frame ${c('TXXX')} mit der Beschreibung ${c('Machart')}`],
        ['WebM, MKV', `Tag ${c('MACHART')} für die ganze Datei`],
        ['Word, PowerPoint, Excel', `eigene Eigenschaft ${c('Machart')} in ${c('docProps/custom.xml')}`],
        ['OpenDocument', `${c('meta:user-defined')} mit dem Namen ${c('Machart')} in ${c('meta.xml')}`],
      ])}`,
       en: `<p>The statement can travel in the file itself. The <a href="index.html">generator</a> writes it, the <a href="zeige.html">Statement</a> page reads it, both in the browser and without an upload.${rand('en', 'Many platforms strip metadata on upload, so a visible link remains important. If the file already carries signed provenance (<a href="https://c2pa.org/">C2PA</a>), any change can invalidate it.')} The field holds the link; XMP holds code and link.</p>
      ${tab(['File', 'Field'], [
        ['JPEG, PNG', `XMP ${c('machart:code')} and ${c('machart:link')}`],
        ['PDF', `${c('/Machart')} in the document information dictionary, plus XMP as for images`],
        ['MP4, MOV, M4A', `XMP as for images, in the ${c('uuid')} box ${c('BE7ACFCB-97A9-42E8-9C71-999491E3AFAC')}`],
        ['MP3', `ID3v2 frame ${c('TXXX')} with the description ${c('Machart')}`],
        ['WebM, MKV', `tag ${c('MACHART')} for the whole file`],
        ['Word, PowerPoint, Excel', `custom property ${c('Machart')} in ${c('docProps/custom.xml')}`],
        ['OpenDocument', `${c('meta:user-defined')} named ${c('Machart')} in ${c('meta.xml')}`],
      ])}`},
      h3('XMP mit exiftool', 'XMP with exiftool'),
      pre(xmp),
      {de: `<p>Zum Schreiben braucht exiftool den Namensraum, gespeichert als <code>machart.config</code>. Zum Lesen reicht der Befehl.${rand('de', 'Ohne Konfiguration geht die Beschreibung: <code>exiftool -XMP-dc:Description="Machart: &lt;Link&gt;" foto.jpg</code>. Im PDF schreibt exiftool nur das XMP, nicht <code>/Machart</code>.')}</p>`,
       en: `<p>To write, exiftool needs the namespace, saved as <code>machart.config</code>. To read, the command is enough.${rand('en', 'Without a configuration, use the description: <code>exiftool -XMP-dc:Description="Machart: &lt;link&gt;" photo.jpg</code>. In a PDF, exiftool writes only the XMP, not <code>/Machart</code>.')}</p>`},
      pre(exifConfig),
      pre(`# write
exiftool -config machart.config \\
  -XMP-machart:code=${code} \\
  "-XMP-machart:link=${link}" \\
  photo.jpg

# read
exiftool -s3 -XMP-machart:Code photo.jpg

# read /Machart from a PDF written by the generator
pdfinfo -custom document.pdf`),
      {de: `<p>War KI am Bild oder Ton beteiligt, setzt der Generator bei Bildern, MP4, MOV und M4A auch den Quelltyp der IPTC: <code>http://cv.iptc.org/newscodes/digitalsourcetype/</code> und dahinter den Begriff aus der Tabelle.${rand('de', 'Inhalt zählt, wenn der Unterpunkt Bilder gesetzt ist oder gar keiner beim Inhalt; bei Videos auch Ton, bei M4A nur Ton. Schliff zählt, außer der Unterpunkt Übersetzung ist gesetzt.')}</p>
      ${tab(['Angabe', c('Iptc4xmpExt:DigitalSourceType')], [
        ['Inhalt 3', c('trainedAlgorithmicMedia')], ['Inhalt 2', c('compositeWithTrainedAlgorithmicMedia')], ['sonst Schliff 2 oder 3', c('algorithmicallyEnhanced')]])}`,
       en: `<p>If AI worked on the picture or sound, the generator also sets the IPTC digital source type in images, MP4, MOV and M4A: <code>http://cv.iptc.org/newscodes/digitalsourcetype/</code> followed by the term from the table.${rand('en', 'Content counts if the detail “images” is set or content has no detail at all; for video also audio, for M4A only audio. Polish counts unless the detail “translation” is set.')}</p>
      ${tab(['Statement', c('Iptc4xmpExt:DigitalSourceType')], [
        ['Content 3', c('trainedAlgorithmicMedia')], ['Content 2', c('compositeWithTrainedAlgorithmicMedia')], ['otherwise polish 2 or 3', c('algorithmicallyEnhanced')]])}`},
      h3('Ton und Video mit ffmpeg', 'Audio and video with ffmpeg'),
      {de: `<p>Hat die Datei mehrere Tonspuren oder Untertitel, ergänze <code>-map 0</code>, sonst fallen die übrigen weg.${rand('de', 'In MP4 legt ffmpeg das Feld woanders ab als der Generator. Die Seite „Angabe“ liest beide.')}</p>`,
       en: `<p>If the file has several audio tracks or subtitles, add <code>-map 0</code>, otherwise the others are dropped.${rand('en', 'In MP4, ffmpeg puts the field in a different place than the generator. The Statement page reads both.')}</p>`},
      pre(`# write: MP3, WebM, MKV
ffmpeg -i in.mp3 -c copy \\
  -metadata "MACHART=${link}" out.mp3

# write: MP4, MOV, M4A
ffmpeg -i in.mp4 -c copy -movflags use_metadata_tags \\
  -metadata "MACHART=${link}" out.mp4

# read
ffprobe -v error -show_entries format_tags=MACHART -of csv=p=0 out.mp3`),
      h3('Office-Dokumente', 'Office documents'),
      {de: `<p>LibreOffice: Datei, Eigenschaften, Benutzerdefiniert. Word: Datei, Informationen, Eigenschaften, Erweiterte Eigenschaften, Anpassen. Lesen geht ohne Office:${rand('de', 'Signierte und verschlüsselte Dokumente und PDFs ändert der Generator nicht.')}</p>`,
       en: `<p>LibreOffice: File, Properties, Custom. Word: File, Info, Properties, Advanced Properties, Custom. Reading works without Office:${rand('en', 'The generator does not change signed or encrypted documents and PDFs.')}</p>`},
      pre(`unzip -p document.docx docProps/custom.xml
unzip -p document.odt meta.xml`),
    ]],

    ['read', {de: 'Angaben finden', en: 'Finding statements'}, {de: 'Eine gefundene Angabe verstehen', en: 'Understanding a statement you found'}, [
      {de: `<p>Das eigene Feld hat Vorrang. Fehlt es, zählt ein Machart-Link oder Code in Beschreibung, Kommentar, Stichwörtern oder Titel. Groß- und Kleinschreibung der Feldnamen ist egal. Widersprechen sich Code, Link und einzelne Felder, gilt der Code.${rand('de', 'Auf Webseiten findet das Lesezeichen „Machart finden“ von der Seite <a href="zeige.html">Angabe</a> alle Angaben.')}</p>
      ${tab(['Gefunden', 'So kommst du zur Angabe'], [
        ['Code oder Link', 'mit dem <a href="#code">Suchausdruck</a>; ein <code>?f=…</code> vor dem # gehört nicht dazu'],
        ['Satz', 'mit allen möglichen Sätzen vergleichen oder die <a href="#api">API</a> fragen'],
        ['Kurzform', 'Formen und letztes Wort lesen; die Unterpunkte bleiben unbekannt'],
        ['PNG-Plakette', `Textblock ${c('tEXt')} mit dem Schlüssel ${c('Machart')}; fehlt er, die Farben an den Punkten aus <a href="messpunkte.json">messpunkte.json</a> an die <a href="#api">API</a> schicken`],
        ['JSON-LD', `${c('value')} im ${c('identifier')} mit der ${c('propertyID')} ${c('https://machar.at/ns/v1#statement')}`],
        ['XML', `Attribut ${c('code')}`],
      ])}`,
       en: `<p>The dedicated field wins. If there is none, a Machart link or code in description, comment, keywords or title counts. Field names may be in upper or lower case. If code, link and single fields contradict each other, the code wins.${rand('en', 'On web pages, the bookmark “Find Machart” from the <a href="zeige.html">Statement</a> page finds all statements.')}</p>
      ${tab(['Found', 'How to get to the statement'], [
        ['Code or link', 'with the <a href="#code">search expression</a>; a <code>?f=…</code> before the # is not part of it'],
        ['Sentence', 'compare it with all possible sentences or ask the <a href="#api">API</a>'],
        ['Short form', 'read the shapes and the last word; the details remain unknown'],
        ['PNG badge', `text chunk ${c('tEXt')} with the keyword ${c('Machart')}; if it is missing, send the colours at the points in <a href="messpunkte.json">messpunkte.json</a> to the <a href="#api">API</a>`],
        ['JSON-LD', `${c('value')} in the ${c('identifier')} with the ${c('propertyID')} ${c('https://machar.at/ns/v1#statement')}`],
        ['XML', `attribute ${c('code')}`],
      ])}`},
    ]],

    ['formats', {de: 'Datenformate', en: 'Data formats'}, {de: 'Die Angabe als Daten', en: 'The statement as data'}, [
      h3('JSON', 'JSON'),
      pre(objekt),
      {de: `<p><code>own_view</code> entspricht <code>m</code>. In <code>details</code> dürfen ${DETAILS} stehen.</p>`,
       en: `<p><code>own_view</code> corresponds to <code>m</code>. <code>details</code> may contain ${DETAILS}.</p>`},
      datei('v1.json', {de: 'JSON-Schema ansehen', en: 'Show the JSON schema'}),
      h3('JSON-LD für Webseiten', 'JSON-LD for web pages'),
      {de: `<p>Bei <code>@type</code> steht die Art deines Werks. Hat es schon einen <code>identifier</code>, etwa eine DOI, mach daraus eine Liste.${rand('de', 'Die API liefert unter <code>additionalProperty</code> auch jede Stufe einzeln. Der Validator von schema.org warnt dabei, Suchmaschinen übergehen das Feld.')}</p>`,
       en: `<p>Set <code>@type</code> to the kind of your work. If it already has an <code>identifier</code>, such as a DOI, make it a list.${rand('en', 'The API also returns every level separately under <code>additionalProperty</code>. The schema.org validator warns about it, search engines skip the field.')}</p>`},
      pre(jsonld),
      h3('XML', 'XML'),
      pre(xml),
      {de: `<p><code>details</code> bleibt ohne Unterpunkte leer stehen. Das Schema kennt die zwei Regeln aus <a href="#code">Der Code</a> nicht, prüf sie selbst.</p>`,
       en: `<p>Without details, <code>details</code> stays as an empty element. The schema does not know the two rules from <a href="#code">The code</a>; check them yourself.</p>`},
      datei('v1.xsd', {de: 'XML-Schema ansehen', en: 'Show the XML schema'}),
      h3('Datenbank', 'Database'),
      {de: `<p>Drei Varianten: nur der Code (geprüft wird nur sein Format), einzelne Spalten zum Auswerten, oder alles in 14 Bit:</p>`,
       en: `<p>Three variants: only the code (only its format is checked), separate columns for queries, or everything in 14 bits:</p>`},
      pre(`idea<<12 | research<<10 | content<<8 | polish<<6 | details<<1 | own_view

${code} = ${zahl}`),
      datei('v1-postgresql.sql', {de: 'PostgreSQL ansehen', en: 'Show PostgreSQL'}),
      datei('v1-sqlite.sql', {de: 'SQLite ansehen', en: 'Show SQLite'}),
      datei('v1-mysql.sql', {de: 'MySQL und MariaDB ansehen', en: 'Show MySQL and MariaDB'}),
    ]],

    ['api', {de: 'API und MCP', en: 'API and MCP'}, {de: 'API und MCP', en: 'API and MCP'}, [
      {de: `<p>Den Code kann jedes Programm selbst bauen. Wer lieber fragt, braucht dafür weder Schlüssel noch Anmeldung.${rand('de', 'Schick nie Text aus dem Werk, nur die Angabe (höchstens 400 Zeichen). Sie wird nicht gespeichert.')}</p>`,
       en: `<p>Any program can build the code itself. If you would rather ask, you need neither key nor sign-in.${rand('en', 'Never send text from the work, only the statement (at most 400 characters). It is not stored.')}</p>`},
      pre(`# build a statement
curl -L -G ${SITE}api/v1 \\
  -d "idea=0&research=1&content=2&polish=3" \\
  -d "details=text&own_view=true&lang=en"

# explain a code
curl "${SITE}api/v1/${code}?lang=en"

# save the badge as an SVG file
curl -fsS "${SITE}api/v1/${code}?lang=en&svg=1" | jq -er .svg > machart.svg

# explain a sentence, short form or link you found
curl -L -G ${SITE}api/v1/explain \\
  --data-urlencode "statement=${satz('en')}"

# explain a PNG badge by its colours
curl -L "${SITE}api/v1/explain?pixels=RRGGBB,RRGGBB,…"`),
      {de: `<p>Zurück kommt JSON mit ${FELDER}, bei falschen Eingaben Status 400 mit <code>error</code>. Kurzform und Farben verraten die Unterpunkte nicht; dann sind <code>code</code> und <code>details</code> leer (<code>null</code>).${rand('de', 'Es können Felder dazukommen: Übergeh, was du nicht kennst. Vorhandene behalten Namen und Typ.')}</p>`,
       en: `<p>You get JSON with ${FELDER}, or for wrong input status 400 with <code>error</code>. Short form and colours do not reveal the details; then <code>code</code> and <code>details</code> are <code>null</code>.${rand('en', 'New fields may be added: ignore those you do not know. Existing ones keep their name and type.')}</p>`},
      {de: `<p>KI-Agenten verbindest du über MCP mit <code>${SITE}mcp</code> (Streamable HTTP). <code>machart_statement</code> erstellt eine Angabe, <code>machart_explain</code> erklärt eine gefundene.${rand('de', 'Erstellte Angaben erhöhen einen anonymen Wochenzähler, ohne Stufen und IP-Adresse; <code>count: false</code> schaltet das ab. Die JSON-API zählt nichts.')}</p>`,
       en: `<p>Connect AI agents through MCP to <code>${SITE}mcp</code> (Streamable HTTP). <code>machart_statement</code> creates a statement, <code>machart_explain</code> explains one you found.${rand('en', 'Created statements add to an anonymous weekly count, without levels or IP address; <code>count: false</code> turns that off. The JSON API counts nothing.')}</p>`},
    ]],

    ['agents', {de: 'KI-Agenten', en: 'AI agents'}, {de: 'Regeln für KI-Agenten', en: 'Rules for AI agents'}, [
      {de: `<p><b>Ein Agent fragt, ob das Werk für dich spricht, und setzt <code>m1</code> nur bei einem Ja.</b> Diese Anweisung kannst du ihm geben:${rand('de', 'Auch als MCP-Prompt <code>statement</code>. Die ganze Spezifikation für Agenten: <a href="llms.txt">llms.txt</a> (englisch).')}</p>
      ${anweisung('de')}`,
       en: `<p><b>An agent asks whether the work speaks for you and uses <code>m1</code> only if you say yes.</b> You can give it this instruction:${rand('en', 'Also available as the MCP prompt <code>statement</code>. The whole specification for agents: <a href="llms.txt">llms.txt</a>.')}</p>
      ${anweisung('en')}`},
    ]],

    ['stability', {de: 'Stabilität und Lizenz', en: 'Stability and licence'}, {de: 'Ein Code bedeutet für immer dasselbe', en: 'A code means the same forever'}, [
      {de: `<p>Übersetzungen dürfen besser werden, alte Sätze bleiben lesbar. Die Bedeutung eines v1-Codes ändert sich nie. Müsste sie es, gäbe es ein neues Präfix. Unbekannte Präfixe nicht deuten, sondern unverändert zeigen.</p>
      <p>Plakette und Spezifikation stehen unter <a href="rechtliches.html">CC BY 4.0</a>, der <a href="${QUELLE}">Programmcode</a> unter der GNU AGPL-3.0.</p>`,
       en: `<p>Translations may get better, and old sentences stay readable. The meaning of a v1 code never changes. If it had to, there would be a new prefix. Do not interpret unknown prefixes, show them unchanged.</p>
      <p>Badge and specification are under <a href="rechtliches.html">CC BY 4.0</a>, the <a href="${QUELLE}">program code</a> under the GNU AGPL-3.0.</p>`},
    ]],

    ['words', {de: 'Wörter', en: 'Words'}, {de: 'Wörter in allen Sprachen', en: 'Words in all languages'}, [woerter]],
  ];

  const teil = t => typeof t === 'string' ? t : fassungen('div', t);
  const inhalt = ABSCHNITTE.map(([id, kurz]) => `<li><a href="#${id}">${fassungen('span', kurz)}</a></li>`).join('\n      ');
  const text = ABSCHNITTE.map(([id, , titel, teile]) => `<section id="${id}">
    ${fassungen('h2', titel)}
    ${teile.map(teil).join('\n    ')}
  </section>`).join('\n  ');

  return `<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Machart</title>
<meta name="description" content="Was die Machart-Plakette bedeutet und wie man sie in Dateien, Webseiten und Programme einbaut.">
<meta name="machart" content="${EIGEN}">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<meta property="og:title" content="Machart">
<meta property="og:description" content="Was die Machart-Plakette bedeutet und wie man sie in Dateien, Webseiten und Programme einbaut.">
<meta property="og:image" content="https://machar.at/vorschau.png">
<meta property="og:image:alt" content="know your human – how much human, how much robot? (hopefully) honest self-declarations. machar.at">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="style.css">
<script src="thema.js"></script>
<link rel="alternate" type="text/plain" href="llms.txt">
<style>
/* Drei Spalten: Inhalt, Text, Randnotizen (schweben neben ihrem Absatz) */
.lehre{--rand:240px;--luft:40px;display:grid;grid-template-columns:170px minmax(0,1fr);column-gap:var(--luft)}
.lehre>.kopf,.lehre>.text{grid-column:2;padding-right:calc(var(--rand) + var(--luft))}
.lehre>.inhalt{grid-column:1;grid-row:1/span 2}
.inhalt{display:block}
.inhalt ul{list-style:none;margin:-7px;padding:7px;position:sticky;top:0;max-height:100vh;overflow-y:auto}
.inhalt a{padding:4px 0;font-size:15px;line-height:1.25;display:flex}
.inhalt a[aria-current]{font-weight:700}
.inhalt a:hover{text-decoration:underline;text-underline-offset:4px}
.text section{padding-top:12px}
.text h2{margin-top:36px}
.text h3{font-size:17px;color:var(--ink);margin:32px 0 8px}
.text p{margin:0 0 14px}
.text sup{font-size:.7em;line-height:0}
.rand{float:right;clear:right;width:var(--rand);margin:4px calc(-1*(var(--rand) + var(--luft))) 14px 0;font-size:13.5px;line-height:1.45;color:var(--mute)}
.text .bild{margin:22px 0}.bild svg{display:block;max-width:100%;height:auto}
.text pre{white-space:pre-wrap;overflow-wrap:anywhere;border-left:1px solid var(--ink);padding:2px 0 2px 14px;margin:0 0 18px;font-size:13px;line-height:1.5}
.text code{font-size:.92em;overflow-wrap:anywhere}
.text ul{padding-left:18px}.text li{margin-bottom:8px}
.tafel{border-collapse:collapse;width:100%;margin:4px 0 20px;font-size:15px;line-height:1.4;border-block:1.5px solid var(--ink)}
.tafel th,.tafel td{text-align:left;vertical-align:top;padding:6px 14px 6px 0}
.tafel thead th{font-weight:400;color:var(--mute);font-size:14px;border-bottom:1px solid var(--ink)}
.tafel tbody th{font-weight:600}
.tafel th:first-child{width:26%;min-width:6em}
.text summary{cursor:pointer;min-height:44px;padding:10px 0}
#words{margin-right:calc(-1*(var(--rand) + var(--luft)))}
table.spec{border-collapse:collapse;font-size:13px}
table.spec th,table.spec td{padding:5px 8px 5px 0;border-bottom:1px solid var(--rule);text-align:left;vertical-align:top}
/* Kein Platz für den Rand: Notizen als kleiner Absatz im Text */
@media(max-width:1080px){.lehre{--rand:0px;--luft:32px}.lehre>.kopf,.lehre>.text{padding-right:0}#words{margin-right:0}
  .rand{float:none;display:block;width:auto;margin:6px 0 0;padding-left:14px}}
@media(max-width:820px){.lehre{display:block}
  .inhalt ul{position:static;max-height:none;overflow:visible;display:flex;flex-wrap:wrap;gap:0 18px;margin:16px 0 0;padding:0}}
</style>
</head>
<body data-page="spec.html">
<header class="band top" id="top"></header>

<main class="band"><div class="wrap lehre">
  <!-- erzeugt von werkzeuge/spec-bauen.mjs (Text in werkzeuge/erklaerseite.mjs); nicht von Hand ändern -->
  <div class="kopf">
    ${fassungen('h1', {de: 'Wie Machart funktioniert', en: 'How Machart works', fr: 'Comment fonctionne Machart', it: 'Come funziona Machart', es: 'Cómo funciona Machart', pt: 'Como funciona o Machart', nl: 'Hoe Machart werkt', pl: 'Jak działa Machart'})}
    ${fassungen('p', {de: 'Zuerst, was die Plakette bedeutet. Danach, wie man sie in Dateien schreibt, wieder ausliest und in eigene Programme einbaut.',
      en: 'First, what the badge means. Then, how to write it into files, read it back and build it into your own programs.', fr: 'D’abord, ce que signifie le badge. Ensuite, en anglais, comment l’écrire dans des fichiers, le relire et l’intégrer dans ses propres programmes.', it: 'Prima, che cosa significa il badge. Poi, in inglese, come scriverlo nei file, rileggerlo e integrarlo nei propri programmi.', es: 'Primero, qué significa la insignia. Después, en inglés, cómo escribirla en archivos, volver a leerla e integrarla en programas propios.', pt: 'Primeiro, o que significa o selo. Depois, em inglês, como escrevê-lo em ficheiros, voltar a lê-lo e integrá-lo em programas próprios.', nl: 'Eerst wat de badge betekent. Daarna, in het Engels, hoe je hem in bestanden schrijft, weer uitleest en in eigen programma’s inbouwt.', pl: 'Najpierw, co oznacza plakietka. Potem, po angielsku, jak zapisać ją w plikach, odczytać i wbudować we własne programy.'}, ' class="lead"')}
  </div>
  <nav class="inhalt" aria-labelledby="inhalt"><span class="sr" id="inhalt">${fassungen('span', {de: 'Inhalt dieser Seite', en: 'Contents of this page'})}</span>
    <ul>
      ${inhalt}
    </ul></nav>
  <div class="text">
  ${text}
  </div>
</div></main>

<script src="schrift.js"></script>
<script src="app.js"></script>
<script src="spec.js"></script>
</body>
</html>
`;
}
