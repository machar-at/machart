// Gemeinsamer Teil aller Seiten: Einstellungen, Übersetzungen, Kopf, Plaketten.
(function(){

// Einstellungen für den eigenen Betrieb
const CFG = {
  SITE: 'https://ki-hinweis.example/',  // eigene Adresse der Seite
  STATS_URL: '',                         // z. B. '/zaehle'; leer = nichts senden
  STATS_JSON: '',                        // z. B. '/stats.json'; leer = Beispielzahlen
  WEEKS_JSON: '',                        // z. B. '/wochen.json'
  CONTACT_URL: ''                        // z. B. '/kontakt'; leer = Formular sendet nicht
};

// Übersetzungen. de und en geprüft; die übrigen sollten Muttersprachler gegenlesen.
const T = {
de:{name:'Deutsch',logo:'KI-Hinweis',chk:'geprüft',colon:': ',and:'und',
 amount:['Ohne KI','Mit KI-Hilfe','Gemeinsam mit KI','Überwiegend KI','Ganz KI'],
 hint:['alles selbst','an einzelnen Stellen','etwa halb und halb','ich habe angeleitet','KI hat es gemacht'],
 kinds:['Ideen','Recherche','Gliederung','Entwurf','Umformulieren','Korrektur','Übersetzung','Bilder','Code','Ton'],
 yes:'Ja, ich stehe dafür ein',partly:'Nicht vollständig',ok:'Von mir geprüft.',notOk:'Nicht vollständig geprüft.',none:'Ohne KI erstellt.',
 nav:['Hinweis','Statistik','Kontakt'],modes:['Auto','Hell','Dunkel'],
 h1:'Wie viel KI steckt drin?',lead:'Antippen, kopieren, fertig. Der Hinweis ist eine Selbstauskunft: Er sagt, was du angibst, nicht was nachweisbar ist.',
 q1:'Wie viel hat KI beigetragen?',q2:'Wobei?',q2h:'mehrere möglich',q3:'Hast du das Ergebnis geprüft?',
 out:'Dein Hinweis',cpS:'Satz kopieren',cpL:'Link kopieren',badgeH:'Plakette',cpI:'Bild kopieren',copied:'Kopiert.',fail:'Kopieren ging nicht. Bitte markieren und kopieren.',
 checkHead:'Angabe der Person, die das veröffentlicht hat',checkNote:'Eine Selbstauskunft, nicht überprüft.',
 countShort:'Beim Kopieren zählt die Seite anonym deine Auswahl.',noCount:'Bei mir nicht mitzählen',
 sH:'Was andere angeben',sample:'Beispielzahlen, bis der Zähler läuft.',live:n=>`${n} Hinweise der letzten zwölf Monate, gezählt beim Kopieren.`,
 sAmount:'Anteil',sKinds:'Wobei',sOut:'Kopiert wurde',outs:['Satz','Link','Plakette','QR'],sWeeks:'Hinweise je Woche',sTop:'Häufigste Angaben',csv:'Als CSV kopieren',
 sHow:'So wird gezählt',sHowT:'Gezählt wird nur, wenn jemand einen Hinweis kopiert: Anteil, Tätigkeiten, geprüft, Sprache und was kopiert wurde. Kein Cookie, keine IP-Adresse, nur Wochensummen. Kombinationen erscheinen erst ab fünf Nennungen. Die Zahlen lassen sich fälschen; sie sind ein Stimmungsbild, keine Messung.',
 cH:'Kontakt',cLead:'Fragen, Fehler, Übersetzungen, Ideen: Schreib uns.',cName:'Name',cMail:'E-Mail',opt:'freiwillig',cMailH:'nur wenn du eine Antwort möchtest',cMsg:'Nachricht',cSend:'Senden',cSent:'Danke, deine Nachricht ist angekommen.',cFail:'Senden ging nicht. Bitte später noch einmal.',cOff:'In dieser Vorschau ist das Formular nicht angeschlossen; es wird nichts gesendet.',cEmpty:'Bitte schreib eine Nachricht.',
 legalH:'Datenschutz und Impressum'},
en:{name:'English',logo:'AI note',chk:'reviewed',colon:': ',and:'and',
 amount:['No AI','AI-assisted','Made with AI','Mostly AI','Fully AI'],
 hint:['all my own','in places','about half and half','I directed it','AI made it'],
 kinds:['ideas','research','structure','drafting','rewording','proofreading','translation','images','code','audio'],
 yes:'Yes, I stand by it',partly:'Not fully',ok:'Reviewed by me.',notOk:'Not fully reviewed.',none:'Made without AI.',
 nav:['Note','Statistics','Contact'],modes:['Auto','Light','Dark'],
 h1:'How much AI is in it?',lead:'Tap, copy, done. The note is a self-declaration: it says what you state, not what can be proven.',
 q1:'How much did AI contribute?',q2:'For what?',q2h:'choose any',q3:'Did you review the result?',
 out:'Your note',cpS:'Copy sentence',cpL:'Copy link',badgeH:'Badge',cpI:'Copy image',copied:'Copied.',fail:'Copying failed. Please select and copy.',
 checkHead:'Statement by the person who published this',checkNote:'Self-declared, not verified.',
 countShort:'When you copy, the page anonymously counts your choices.',noCount:'Don’t count me',
 sH:'What others state',sample:'Sample figures until the counter runs.',live:n=>`${n} notes in the last twelve months, counted when copied.`,
 sAmount:'Share',sKinds:'For what',sOut:'Copied',outs:['Sentence','Link','Badge','QR'],sWeeks:'Notes per week',sTop:'Most common statements',csv:'Copy as CSV',
 sHow:'How we count',sHowT:'We count only when someone copies a note: share, tasks, reviewed, language and what was copied. No cookie, no IP address, weekly totals only. Combinations appear only once named five times. The figures can be faked; they are a rough picture, not a measurement.',
 cH:'Contact',cLead:'Questions, bugs, translations, ideas: write to us.',cName:'Name',cMail:'Email',opt:'optional',cMailH:'only if you want a reply',cMsg:'Message',cSend:'Send',cSent:'Thank you, your message has arrived.',cFail:'Sending failed. Please try again later.',cOff:'In this preview the form is not connected; nothing is sent.',cEmpty:'Please write a message.',
 legalH:'Privacy and legal notice'},
fr:{name:'Français',logo:'Mention IA',chk:'vérifié',colon:' : ',and:'et',
 amount:['Sans IA','Avec l’aide de l’IA','Réalisé avec l’IA','Surtout par IA','Entièrement par IA'],
 hint:['tout moi-même','par endroits','à peu près moitié-moitié','je l’ai dirigée','l’IA l’a fait'],
 kinds:['idées','recherche','structure','rédaction','reformulation','relecture','traduction','images','code','son'],
 yes:'Oui, j’en réponds',partly:'Pas entièrement',ok:'Vérifié par moi.',notOk:'Pas entièrement vérifié.',none:'Réalisé sans IA.',
 nav:['Mention','Statistiques','Contact'],modes:['Auto','Clair','Sombre'],
 h1:'Combien d’IA y a-t-il dedans ?',lead:'Cliquer, copier, c’est fait. La mention est une auto-déclaration : elle dit ce que vous indiquez, pas ce qui est prouvé.',
 q1:'Quelle part revient à l’IA ?',q2:'Pour quoi ?',q2h:'plusieurs choix',q3:'Avez-vous vérifié le résultat ?',
 out:'Votre mention',cpS:'Copier la phrase',cpL:'Copier le lien',badgeH:'Badge',cpI:'Copier l’image',copied:'Copié.',fail:'La copie a échoué. Sélectionnez et copiez.',
 checkHead:'Déclaration de la personne qui a publié ceci',checkNote:'Auto-déclaration, non vérifiée.',
 countShort:'À la copie, la page compte vos choix de façon anonyme.',noCount:'Ne pas me compter',
 sH:'Ce que déclarent les autres',sample:'Chiffres d’exemple en attendant le compteur.',live:n=>`${n} mentions sur les douze derniers mois, comptées à la copie.`,
 sAmount:'Part',sKinds:'Pour quoi',sOut:'Copié',outs:['Phrase','Lien','Badge','QR'],sWeeks:'Mentions par semaine',sTop:'Déclarations les plus fréquentes',csv:'Copier en CSV',
 sHow:'Comment nous comptons',sHowT:'Nous comptons seulement quand quelqu’un copie une mention : part, tâches, vérification, langue et ce qui a été copié. Pas de cookie, pas d’adresse IP, seulement des totaux hebdomadaires. Les combinaisons n’apparaissent qu’à partir de cinq occurrences. Les chiffres peuvent être faussés ; ils donnent une tendance, pas une mesure.',
 cH:'Contact',cLead:'Questions, erreurs, traductions, idées : écrivez-nous.',cName:'Nom',cMail:'E-mail',opt:'facultatif',cMailH:'seulement si vous souhaitez une réponse',cMsg:'Message',cSend:'Envoyer',cSent:'Merci, votre message est bien arrivé.',cFail:'L’envoi a échoué. Réessayez plus tard.',cOff:'Dans cet aperçu, le formulaire n’est pas relié ; rien n’est envoyé.',cEmpty:'Veuillez écrire un message.',
 legalH:'Confidentialité et mentions légales'},
it:{name:'Italiano',logo:'Nota IA',chk:'verificato',colon:': ',and:'e',
 amount:['Senza IA','Con l’aiuto dell’IA','Realizzato con l’IA','Soprattutto IA','Interamente IA'],
 hint:['tutto da me','in alcuni punti','circa metà e metà','l’ho guidata io','l’ha fatto l’IA'],
 kinds:['idee','ricerca','struttura','stesura','riformulazione','correzione','traduzione','immagini','codice','audio'],
 yes:'Sì, ne rispondo',partly:'Non del tutto',ok:'Verificato da me.',notOk:'Non verificato del tutto.',none:'Realizzato senza IA.',
 nav:['Nota','Statistiche','Contatto'],modes:['Auto','Chiaro','Scuro'],
 h1:'Quanta IA c’è dentro?',lead:'Tocca, copia, fatto. La nota è un’autodichiarazione: dice ciò che dichiari, non ciò che è dimostrabile.',
 q1:'Quanto ha contribuito l’IA?',q2:'Per cosa?',q2h:'più scelte',q3:'Hai verificato il risultato?',
 out:'La tua nota',cpS:'Copia la frase',cpL:'Copia il link',badgeH:'Badge',cpI:'Copia l’immagine',copied:'Copiato.',fail:'Copia non riuscita. Seleziona e copia.',
 checkHead:'Dichiarazione di chi ha pubblicato questo contenuto',checkNote:'Autodichiarazione, non verificata.',
 countShort:'Quando copi, la pagina conta le tue scelte in modo anonimo.',noCount:'Non contarmi',
 sH:'Cosa dichiarano gli altri',sample:'Cifre di esempio finché il contatore non è attivo.',live:n=>`${n} note negli ultimi dodici mesi, contate alla copia.`,
 sAmount:'Quota',sKinds:'Per cosa',sOut:'Copiato',outs:['Frase','Link','Badge','QR'],sWeeks:'Note per settimana',sTop:'Dichiarazioni più frequenti',csv:'Copia come CSV',
 sHow:'Come contiamo',sHowT:'Contiamo solo quando qualcuno copia una nota: quota, attività, verifica, lingua e cosa è stato copiato. Nessun cookie, nessun indirizzo IP, solo totali settimanali. Le combinazioni compaiono solo da cinque occorrenze. Le cifre si possono falsare; danno un’idea, non una misura.',
 cH:'Contatto',cLead:'Domande, errori, traduzioni, idee: scrivici.',cName:'Nome',cMail:'E-mail',opt:'facoltativo',cMailH:'solo se desideri una risposta',cMsg:'Messaggio',cSend:'Invia',cSent:'Grazie, il tuo messaggio è arrivato.',cFail:'Invio non riuscito. Riprova più tardi.',cOff:'In questa anteprima il modulo non è collegato; non viene inviato nulla.',cEmpty:'Scrivi un messaggio.',
 legalH:'Privacy e note legali'},
es:{name:'Español',logo:'Nota IA',chk:'revisado',colon:': ',and:'y',
 amount:['Sin IA','Con ayuda de IA','Hecho con IA','Sobre todo IA','Totalmente IA'],
 hint:['todo por mí','en algunos puntos','más o menos a medias','yo la dirigí','lo hizo la IA'],
 kinds:['ideas','investigación','estructura','borrador','reformulación','corrección','traducción','imágenes','código','audio'],
 yes:'Sí, respondo de ello',partly:'No del todo',ok:'Revisado por mí.',notOk:'No revisado del todo.',none:'Hecho sin IA.',
 nav:['Nota','Estadística','Contacto'],modes:['Auto','Claro','Oscuro'],
 h1:'¿Cuánta IA hay dentro?',lead:'Toca, copia, listo. La nota es una autodeclaración: dice lo que indicas, no lo que se puede demostrar.',
 q1:'¿Cuánto aportó la IA?',q2:'¿Para qué?',q2h:'varias opciones',q3:'¿Revisaste el resultado?',
 out:'Tu nota',cpS:'Copiar frase',cpL:'Copiar enlace',badgeH:'Insignia',cpI:'Copiar imagen',copied:'Copiado.',fail:'No se pudo copiar. Selecciona y copia.',
 checkHead:'Declaración de quien publicó esto',checkNote:'Autodeclaración, no verificada.',
 countShort:'Al copiar, la página cuenta tu selección de forma anónima.',noCount:'No contarme',
 sH:'Lo que indican otros',sample:'Cifras de ejemplo hasta que funcione el contador.',live:n=>`${n} notas de los últimos doce meses, contadas al copiar.`,
 sAmount:'Parte',sKinds:'Para qué',sOut:'Copiado',outs:['Frase','Enlace','Insignia','QR'],sWeeks:'Notas por semana',sTop:'Indicaciones más frecuentes',csv:'Copiar como CSV',
 sHow:'Cómo contamos',sHowT:'Solo contamos cuando alguien copia una nota: parte, tareas, revisión, idioma y lo que se copió. Sin cookies, sin dirección IP, solo totales semanales. Las combinaciones aparecen solo a partir de cinco menciones. Las cifras se pueden falsear; dan una idea, no una medición.',
 cH:'Contacto',cLead:'Preguntas, errores, traducciones, ideas: escríbenos.',cName:'Nombre',cMail:'Correo',opt:'opcional',cMailH:'solo si quieres respuesta',cMsg:'Mensaje',cSend:'Enviar',cSent:'Gracias, tu mensaje ha llegado.',cFail:'No se pudo enviar. Inténtalo más tarde.',cOff:'En esta vista previa el formulario no está conectado; no se envía nada.',cEmpty:'Escribe un mensaje.',
 legalH:'Privacidad y aviso legal'},
pt:{name:'Português',logo:'Nota IA',chk:'verificado',colon:': ',and:'e',
 amount:['Sem IA','Com ajuda de IA','Feito com IA','Sobretudo IA','Totalmente IA'],
 hint:['tudo por mim','em alguns pontos','mais ou menos metade-metade','eu orientei','a IA fez'],
 kinds:['ideias','pesquisa','estrutura','rascunho','reformulação','revisão','tradução','imagens','código','áudio'],
 yes:'Sim, assumo a responsabilidade',partly:'Não totalmente',ok:'Verificado por mim.',notOk:'Não totalmente verificado.',none:'Feito sem IA.',
 nav:['Nota','Estatística','Contacto'],modes:['Auto','Claro','Escuro'],
 h1:'Quanta IA tem aqui?',lead:'Toque, copie, pronto. A nota é uma autodeclaração: diz o que indica, não o que se pode provar.',
 q1:'Quanto contribuiu a IA?',q2:'Para quê?',q2h:'várias opções',q3:'Verificou o resultado?',
 out:'A sua nota',cpS:'Copiar frase',cpL:'Copiar link',badgeH:'Selo',cpI:'Copiar imagem',copied:'Copiado.',fail:'Não foi possível copiar. Selecione e copie.',
 checkHead:'Declaração de quem publicou isto',checkNote:'Autodeclaração, não verificada.',
 countShort:'Ao copiar, a página conta a sua seleção de forma anónima.',noCount:'Não me contar',
 sH:'O que outros indicam',sample:'Números de exemplo até o contador funcionar.',live:n=>`${n} notas nos últimos doze meses, contadas ao copiar.`,
 sAmount:'Parte',sKinds:'Para quê',sOut:'Copiado',outs:['Frase','Link','Selo','QR'],sWeeks:'Notas por semana',sTop:'Indicações mais frequentes',csv:'Copiar como CSV',
 sHow:'Como contamos',sHowT:'Só contamos quando alguém copia uma nota: parte, tarefas, verificação, idioma e o que foi copiado. Sem cookies, sem endereço IP, apenas totais semanais. As combinações só aparecem a partir de cinco menções. Os números podem ser falseados; dão uma ideia, não uma medição.',
 cH:'Contacto',cLead:'Perguntas, erros, traduções, ideias: escreva-nos.',cName:'Nome',cMail:'E-mail',opt:'opcional',cMailH:'só se quiser resposta',cMsg:'Mensagem',cSend:'Enviar',cSent:'Obrigado, a sua mensagem chegou.',cFail:'Não foi possível enviar. Tente mais tarde.',cOff:'Nesta pré-visualização o formulário não está ligado; nada é enviado.',cEmpty:'Escreva uma mensagem.',
 legalH:'Privacidade e informação legal'},
nl:{name:'Nederlands',logo:'AI-vermelding',chk:'gecontroleerd',colon:': ',and:'en',
 amount:['Zonder AI','Met hulp van AI','Samen met AI','Grotendeels AI','Volledig AI'],
 hint:['alles zelf','op enkele plekken','ongeveer half om half','ik heb het gestuurd','AI heeft het gemaakt'],
 kinds:['ideeën','onderzoek','structuur','eerste versie','herformulering','correctie','vertaling','afbeeldingen','code','audio'],
 yes:'Ja, ik sta ervoor in',partly:'Niet volledig',ok:'Door mij gecontroleerd.',notOk:'Niet volledig gecontroleerd.',none:'Gemaakt zonder AI.',
 nav:['Vermelding','Statistiek','Contact'],modes:['Auto','Licht','Donker'],
 h1:'Hoeveel AI zit erin?',lead:'Tikken, kopiëren, klaar. De vermelding is een eigen verklaring: ze zegt wat jij aangeeft, niet wat aantoonbaar is.',
 q1:'Hoeveel heeft AI bijgedragen?',q2:'Waarbij?',q2h:'meerdere mogelijk',q3:'Heb je het resultaat gecontroleerd?',
 out:'Jouw vermelding',cpS:'Zin kopiëren',cpL:'Link kopiëren',badgeH:'Badge',cpI:'Afbeelding kopiëren',copied:'Gekopieerd.',fail:'Kopiëren lukte niet. Selecteer en kopieer.',
 checkHead:'Verklaring van wie dit heeft gepubliceerd',checkNote:'Eigen verklaring, niet gecontroleerd.',
 countShort:'Bij het kopiëren telt de pagina je keuzes anoniem.',noCount:'Mij niet meetellen',
 sH:'Wat anderen aangeven',sample:'Voorbeeldcijfers tot de teller draait.',live:n=>`${n} vermeldingen in de laatste twaalf maanden, geteld bij het kopiëren.`,
 sAmount:'Aandeel',sKinds:'Waarbij',sOut:'Gekopieerd',outs:['Zin','Link','Badge','QR'],sWeeks:'Vermeldingen per week',sTop:'Meest gekozen',csv:'Kopiëren als CSV',
 sHow:'Zo tellen we',sHowT:'We tellen alleen als iemand een vermelding kopieert: aandeel, taken, gecontroleerd, taal en wat er gekopieerd is. Geen cookie, geen IP-adres, alleen weektotalen. Combinaties verschijnen pas vanaf vijf keer. De cijfers zijn te vervalsen; ze geven een indruk, geen meting.',
 cH:'Contact',cLead:'Vragen, fouten, vertalingen, ideeën: schrijf ons.',cName:'Naam',cMail:'E-mail',opt:'optioneel',cMailH:'alleen als je antwoord wilt',cMsg:'Bericht',cSend:'Versturen',cSent:'Dank je, je bericht is aangekomen.',cFail:'Versturen lukte niet. Probeer het later opnieuw.',cOff:'In deze voorbeeldweergave is het formulier niet aangesloten; er wordt niets verstuurd.',cEmpty:'Schrijf een bericht.',
 legalH:'Privacy en colofon'},
pl:{name:'Polski',logo:'Informacja o AI',chk:'sprawdzone',colon:': ',and:'i',
 amount:['Bez AI','Z pomocą AI','Razem z AI','Głównie AI','W całości AI'],
 hint:['wszystko samodzielnie','w pojedynczych miejscach','mniej więcej pół na pół','pod moim kierunkiem','zrobiła to AI'],
 kinds:['pomysły','wyszukiwanie informacji','struktura','szkic','przeredagowanie','korekta','tłumaczenie','obrazy','kod','dźwięk'],
 yes:'Tak, ręczę za to',partly:'Nie w pełni',ok:'Sprawdzone przeze mnie.',notOk:'Nie w pełni sprawdzone.',none:'Stworzone bez AI.',
 nav:['Informacja','Statystyka','Kontakt'],modes:['Auto','Jasny','Ciemny'],
 h1:'Ile jest w tym AI?',lead:'Wybierz, skopiuj, gotowe. Informacja to deklaracja własna: mówi, co podajesz, a nie co da się udowodnić.',
 q1:'Ile wniosła AI?',q2:'Przy czym?',q2h:'można wybrać kilka',q3:'Czy sprawdzono wynik?',
 out:'Twoja informacja',cpS:'Kopiuj zdanie',cpL:'Kopiuj link',badgeH:'Plakietka',cpI:'Kopiuj obraz',copied:'Skopiowano.',fail:'Nie udało się skopiować. Zaznacz i skopiuj.',
 checkHead:'Deklaracja osoby, która to opublikowała',checkNote:'Deklaracja własna, niesprawdzona.',
 countShort:'Przy kopiowaniu strona anonimowo liczy twój wybór.',noCount:'Nie licz mnie',
 sH:'Co podają inni',sample:'Przykładowe liczby, dopóki licznik nie działa.',live:n=>`${n} informacji z ostatnich dwunastu miesięcy, liczonych przy kopiowaniu.`,
 sAmount:'Udział',sKinds:'Przy czym',sOut:'Skopiowano',outs:['Zdanie','Link','Plakietka','QR'],sWeeks:'Informacje na tydzień',sTop:'Najczęstsze deklaracje',csv:'Kopiuj jako CSV',
 sHow:'Jak liczymy',sHowT:'Liczymy tylko wtedy, gdy ktoś kopiuje informację: udział, zadania, sprawdzenie, język i to, co skopiowano. Bez ciasteczek, bez adresu IP, tylko sumy tygodniowe. Kombinacje pojawiają się dopiero od pięciu wskazań. Liczby można sfałszować; dają obraz, a nie pomiar.',
 cH:'Kontakt',cLead:'Pytania, błędy, tłumaczenia, pomysły: napisz do nas.',cName:'Imię',cMail:'E-mail',opt:'opcjonalnie',cMailH:'tylko jeśli chcesz odpowiedzi',cMsg:'Wiadomość',cSend:'Wyślij',cSent:'Dziękujemy, wiadomość dotarła.',cFail:'Nie udało się wysłać. Spróbuj później.',cOff:'W tym podglądzie formularz nie jest podłączony; nic nie zostanie wysłane.',cEmpty:'Napisz wiadomość.',
 legalH:'Prywatność i nota prawna'}
};
const LANGS = Object.keys(T);
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function store(k, v){ try{ if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); }catch(e){} return null; }

// Sprache: gespeichert, sonst Browser, sonst Englisch
const guess = (navigator.language || 'en').slice(0,2).toLowerCase();
let lang = LANGS.includes(store('kih-lang')) ? store('kih-lang') : LANGS.includes(guess) ? guess : 'en';
const listeners = [];
const L = () => T[lang];

// Satz aus der Auswahl {a: Anteil 0–4, m: Bitmaske der Tätigkeiten, p: geprüft 0|1}
function join(words, l, code){
  if (words.length < 2) return words.join('');
  let and = l.and;
  if (code === 'es' && /^h?i[^aeiouáé]/i.test(words[words.length-1])) and = 'e';
  return words.slice(0,-1).join(', ') + ' ' + and + ' ' + words[words.length-1];
}
function sentence(s, code = lang){
  const l = T[code];
  if (s.a === 0) return l.none;
  const ks = l.kinds.filter((_,i)=>s.m>>i&1);
  return l.amount[s.a] + (ks.length ? l.colon + join(ks, l, code) : '') + '. ' + (s.p ? l.ok : l.notOk);
}
// Link: #v1-a<Anteil>-m<Bitmaske hex>-p<0|1>; der Lesende sieht ihn in seiner Sprache
const encode = s => `v1-a${s.a}-m${s.m.toString(16)}-p${s.p}`;
function decode(h){
  const r = /^#?v1-a([0-4])-m([0-9a-f]{1,3})-p([01])$/.exec(h || '');
  return r ? {a:+r[1], m:parseInt(r[2],16)&1023, p:+r[3]} : null;
}

// Viertelkreis: 0, ¼, ½, ¾ oder ganz gefüllt
function ball(cx, cy, r, a, ink, bg){
  const f = a/4, sw = r/7;
  let fill = '';
  if (f >= 1) fill = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${ink}"/>`;
  else if (f > 0){
    const t = f*2*Math.PI, x = (cx + r*Math.sin(t)).toFixed(2), y = (cy - r*Math.cos(t)).toFixed(2);
    fill = `<path d="M${cx} ${cy}L${cx} ${cy-r}A${r} ${r} 0 ${f>0.5?1:0} 1 ${x} ${y}Z" fill="${ink}"/>`;
  }
  return `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${bg}"/>${fill}<circle cx="${cx}" cy="${cy}" r="${r-sw/2}" fill="none" stroke="${ink}" stroke-width="${sw}"/>`;
}
const icon = a => `<svg class="ball" viewBox="0 0 20 20" aria-hidden="true">${ball(10,10,9,a,'currentColor','transparent')}</svg>`;

// Piktogramme je Tätigkeit, Strichzeichnungen auf 16×16
const PICTO = [
  '<circle cx="8" cy="6.5" r="4"/><path d="M6.5 13h3M7 15h2M6.5 10.5v2h3v-2"/>',           // Ideen
  '<circle cx="7" cy="7" r="4.2"/><path d="M10.2 10.2L14 14"/>',                              // Recherche
  '<path d="M5.5 4h8.5M5.5 8h8.5M5.5 12h8.5M2 4h1M2 8h1M2 12h1"/>',                          // Gliederung
  '<path d="M3 13l.8-3L11 2.8l2.2 2.2L6 12.2zM9.5 4.3l2.2 2.2"/>',                           // Entwurf
  '<path d="M2.5 5.5h10l-2.5-2.5M13.5 10.5h-10l2.5 2.5"/>',                                   // Umformulieren
  '<path d="M2 5.5h12M2 10q1.5-2 3 0t3 0 3 0 3 0"/>',                                         // Korrektur
  '<circle cx="8" cy="8" r="6"/><path d="M2 8h12M8 2q-3.5 6 0 12M8 2q3.5 6 0 12"/>',          // Übersetzung
  '<rect x="2" y="3" width="12" height="10" rx="1"/><path d="M2.5 12l4-4 3 3 2-2 2.5 2.5"/><circle cx="11" cy="6" r="1"/>', // Bilder
  '<path d="M5 4L1.5 8 5 12M11 4l3.5 4-3.5 4M9.5 3l-3 10"/>',                                 // Code
  '<path d="M6 12V3.5l7.5-1.5v8.5"/><circle cx="4.5" cy="12" r="1.8"/><circle cx="12" cy="10.5" r="1.8"/>' // Ton
];
const picto = (i, x, y, s, ink) => `<g transform="translate(${x} ${y}) scale(${s/16})" fill="none" stroke="${ink}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">${PICTO[i]}</g>`;

// Textbreite messen (für Plaketten)
const ctx = document.createElement('canvas').getContext('2d');
const width = (t, font) => { ctx.font = font + ' system-ui, Arial, sans-serif'; return ctx.measureText(t).width; };
const FONT = 'font-family="system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif"';
const svgOpen = (w, h, s, code) => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(sentence(s, code))}">`;
const kindsLine = (s, l) => { const ks = s.a ? l.kinds.filter((_,i)=>s.m>>i&1) : []; return ks.length > 3 ? ks.slice(0,3).join(' · ') + ' +' + (ks.length-3) : ks.join(' · '); };

// Plaketten-Konzepte. Alle bekommen dieselbe Auswahl und geben SVG zurück.
const BADGES = {
  // A: Viertelkreis + Anteil, darunter die Tätigkeiten in Worten
  ball(s, code = lang){
    const l = T[code], label = l.amount[s.a], chk = s.a && s.p ? ' · ' + l.chk : '', line2 = kindsLine(s, l);
    const two = !!line2, h = two ? 54 : 38, x = 44;
    const w = Math.ceil(x + Math.max(width(label,'600 15px') + width(chk,'400 13px'), two ? width(line2,'400 13px') : 0) + 14);
    return svgOpen(w,h,s,code)+`<rect x=".75" y=".75" width="${w-1.5}" height="${h-1.5}" rx="6" fill="#fff" stroke="#000" stroke-width="1.5"/>`+
      ball(22, h/2, 12, s.a, '#000', '#fff')+
      `<text x="${x}" y="${two?23:24}" ${FONT} font-size="15" fill="#000"><tspan font-weight="600">${esc(label)}</tspan><tspan font-size="13" fill="#444">${esc(chk)}</tspan></text>`+
      (two ? `<text x="${x}" y="42" ${FONT} font-size="13" fill="#444">${esc(line2)}</text>` : '')+'</svg>';
  },
  // B: vier Felder wie eine Ladeanzeige
  meter(s, code = lang){
    const l = T[code], label = l.amount[s.a], chk = s.a && s.p ? ' · ' + l.chk : '', line2 = kindsLine(s, l);
    const two = !!line2, h = two ? 54 : 38, x = 92;
    const w = Math.ceil(x + Math.max(width(label,'600 15px') + width(chk,'400 13px'), two ? width(line2,'400 13px') : 0) + 14);
    const segs = [0,1,2,3].map(i=>`<rect x="${12+i*18}" y="${h/2-8}" width="14" height="16" fill="${i<s.a?'#000':'#fff'}" stroke="#000" stroke-width="1.5"/>`).join('');
    return svgOpen(w,h,s,code)+`<rect x=".75" y=".75" width="${w-1.5}" height="${h-1.5}" fill="#fff" stroke="#000" stroke-width="1.5"/>`+segs+
      `<text x="${x}" y="${two?23:24}" ${FONT} font-size="15" fill="#000"><tspan font-weight="600">${esc(label)}</tspan><tspan font-size="13" fill="#444">${esc(chk)}</tspan></text>`+
      (two ? `<text x="${x}" y="42" ${FONT} font-size="13" fill="#444">${esc(line2)}</text>` : '')+'</svg>';
  },
  // C: Farbe zeigt den Grad (eine Farbe, hell bis dunkel), Viertelkreis bleibt als Form
  color(s, code = lang){
    const l = T[code], label = l.amount[s.a], chk = s.a && s.p ? ' · ' + l.chk : '', line2 = kindsLine(s, l);
    const BG = ['#ffffff','#dbe9f6','#9ecae1','#3182bd','#08306b'], dark = s.a >= 3, ink = dark ? '#fff' : '#000';
    const two = !!line2, h = two ? 54 : 38, x = 44;
    const w = Math.ceil(x + Math.max(width(label,'600 15px') + width(chk,'400 13px'), two ? width(line2,'400 13px') : 0) + 14);
    return svgOpen(w,h,s,code)+`<rect x=".75" y=".75" width="${w-1.5}" height="${h-1.5}" rx="6" fill="${BG[s.a]}" stroke="#08306b" stroke-width="1.5"/>`+
      ball(22, h/2, 12, s.a, ink, BG[s.a])+
      `<text x="${x}" y="${two?23:24}" ${FONT} font-size="15" fill="${ink}"><tspan font-weight="600">${esc(label)}</tspan><tspan font-size="13">${esc(chk)}</tspan></text>`+
      (two ? `<text x="${x}" y="42" ${FONT} font-size="13" fill="${ink}">${esc(line2)}</text>` : '')+'</svg>';
  },
  // D: Viertelkreis + Piktogramme je Tätigkeit, ohne zweite Textzeile
  picto(s, code = lang){
    const l = T[code], label = l.amount[s.a], ks = s.a ? l.kinds.map((_,i)=>i).filter(i=>s.m>>i&1) : [];
    const chk = s.a && s.p ? '✓' : '', h = 38, x = 42;
    const tw = width(label,'600 15px');
    const w = Math.ceil(x + tw + (ks.length ? 12 + ks.length*22 : 0) + (chk ? 22 : 0) + 10);
    const icons = ks.map((k,j)=>picto(k, x + tw + 12 + j*22, h/2-9, 18, '#000')).join('');
    return svgOpen(w,h,s,code)+`<rect x=".75" y=".75" width="${w-1.5}" height="${h-1.5}" rx="6" fill="#fff" stroke="#000" stroke-width="1.5"/>`+
      ball(20, h/2, 11, s.a, '#000', '#fff')+
      `<text x="${x}" y="24" ${FONT} font-size="15" font-weight="600" fill="#000">${esc(label)}</text>`+icons+
      (chk ? `<text x="${w-22}" y="25" ${FONT} font-size="16" font-weight="700" fill="#000">✓</text>` : '')+'</svg>';
  },
  // E: nur Schrift, Anteil als Bruch: „KI ¼ · Korrektur · Übersetzung“
  text(s, code = lang){
    const l = T[code], frac = ['0','¼','½','¾','1'][s.a], ki = (l.logo.match(/\b(KI|AI|IA)\b/)||['AI'])[0];
    const rest = s.a ? kindsLine(s, l) : l.amount[0];
    const chk = s.a && s.p ? ' ✓' : '';
    const head = ki + ' ' + frac, h = 32, x = 10;
    const w = Math.ceil(x + width(head,'700 15px') + 12 + width(rest + chk,'400 14px') + 12);
    return svgOpen(w,h,s,code)+`<rect x=".75" y=".75" width="${w-1.5}" height="${h-1.5}" fill="#fff" stroke="#000" stroke-width="1.5"/>`+
      `<rect x=".75" y=".75" width="${width(head,'700 15px')+18}" height="${h-1.5}" fill="#000"/>`+
      `<text x="${x}" y="21" ${FONT} font-size="15" font-weight="700" fill="#fff">${esc(head)}</text>`+
      `<text x="${x + width(head,'700 15px') + 18}" y="21" ${FONT} font-size="14" fill="#000">${esc(rest + chk)}</text></svg>`;
  },
  // F: runder Stempel; der Ring füllt sich mit dem Anteil, innen das Kürzel
  seal(s, code = lang){
    const l = T[code], ki = (l.logo.match(/\b(KI|AI|IA)\b/)||['AI'])[0], ks = s.a ? l.kinds.map((_,i)=>i).filter(i=>s.m>>i&1).slice(0,4) : [];
    const R = 34, c = 40, f = s.a/4, t = f*2*Math.PI;
    let arc = '';
    if (f >= 1) arc = `<circle cx="${c}" cy="${c}" r="${R}" fill="none" stroke="#000" stroke-width="8"/>`;
    else if (f > 0) arc = `<path d="M${c} ${c-R}A${R} ${R} 0 ${f>0.5?1:0} 1 ${(c+R*Math.sin(t)).toFixed(2)} ${(c-R*Math.cos(t)).toFixed(2)}" fill="none" stroke="#000" stroke-width="8"/>`;
    const icons = ks.map((k,j)=>picto(k, c - ks.length*8 + j*16 + 1, 47, 14, '#000')).join('');
    return svgOpen(80,80,s,code)+`<circle cx="${c}" cy="${c}" r="${R+5}" fill="#fff"/><circle cx="${c}" cy="${c}" r="${R}" fill="none" stroke="#ccc" stroke-width="8"/>`+arc+
      `<text x="${c}" y="${ks.length ? 42 : 46}" text-anchor="middle" ${FONT} font-size="17" font-weight="700" fill="#000">${esc(ki)}${s.a && s.p ? '✓' : ''}</text>`+icons+'</svg>';
  }
};

// Kopf mit Menü, Sprache und Hell/Dunkel
const MODES = ['auto','light','dark'];
function setMode(m){
  if (m === 'auto') document.documentElement.removeAttribute('data-mode'); else document.documentElement.dataset.mode = m;
  MODES.forEach(k=>{ const b = $('m-'+k); if (b) b.setAttribute('aria-pressed', k === m); });
  store('kih-mode', m);
}
function header(){
  const page = document.body.dataset.page, pages = ['index.html','statistik.html','kontakt.html'];
  const h = $('top');
  h.innerHTML = `<a class="logo" href="index.html">${icon(2)}<span id="t-logo"></span></a>`+
    `<nav>${pages.map((p,i)=>`<a href="${p}" id="nav${i}"${p===page?' aria-current="page"':''}></a>`).join('')}</nav>`+
    `<div class="ctl"><select id="langSel" aria-label="Sprache / Language">${LANGS.map(k=>`<option value="${k}">${esc(T[k].name)}</option>`).join('')}</select>`+
    `<div class="seg" role="group">${MODES.map(m=>`<button type="button" id="m-${m}"></button>`).join('')}</div></div>`;
  $('langSel').value = lang;
  $('langSel').addEventListener('change', e=>setLang(e.target.value));
  MODES.forEach(m=>$('m-'+m).addEventListener('click', ()=>setMode(m)));
  setMode(MODES.includes(store('kih-mode')) ? store('kih-mode') : 'auto');
}
// Texte mit data-t="schlüssel" füllen
function fill(){
  const l = L();
  document.documentElement.lang = lang;
  $('t-logo').textContent = l.logo;
  l.nav.forEach((t,i)=>$('nav'+i).textContent = t);
  MODES.forEach((m,i)=>$('m-'+m).textContent = l.modes[i]);
  document.querySelectorAll('[data-t]').forEach(e=>{ const v = l[e.dataset.t]; if (typeof v === 'string') e.textContent = v; });
}
function setLang(code){
  lang = code; store('kih-lang', code); fill(); listeners.forEach(f=>f(code));
}

window.KIH = {CFG, T, LANGS, $, esc, store, L, lang: () => lang, onLang: f => listeners.push(f),
  sentence, encode, decode, ball, icon, picto, BADGES, badge: (s, code) => BADGES.ball(s, code)};

// app.js steht am Ende von <body>; der Kopf ist also schon da.
header(); fill();
})();
