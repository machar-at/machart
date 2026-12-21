// Gemeinsamer Teil aller Seiten: Einstellungen, Übersetzungen, Kopf, Plaketten.
(function(){

// Einstellungen für den eigenen Betrieb
const CFG = {
  SITE: 'https://machar.at/',     // Ziel von Link und QR-Code; leer = Ordner der aktuellen Seite
  STATS_URL: '/zaehle',                   // leer = nichts senden
  STATS_JSON: '/stats.json',             // leer = Beispielzahlen
  WEEKS_JSON: '/wochen.json',
  CONTACT_URL: '/kontakt',               // leer = Formular ausgeblendet
  // Öffentlicher Turnstile-Schlüssel des eigenen Widgets für machar.at (leer = Formular ausgeblendet)
  TURNSTILE_SITEKEY: '0x4AAAAAAG0vMdUrzd9Am1-3'
};

// Übersetzungen. de und en geprüft; die übrigen sollten Muttersprachler gegenlesen.
const T = {
de:{writeFile:'In Datei schreiben',fileNoRoom:'Am Anfang dieser Datei ist kein Platz für die Angabe. Mit ffmpeg oder mkvmerge neu gepackt geht es (ohne neu zu kodieren).',fileWrittenIptc:'Datei gespeichert: Angabe und KI-Kennzeichnung (IPTC) eingetragen.',fileWriteXmp:'Die Metadaten dieser Datei lassen sich hier nicht ergänzen.',fileLoad:'Ein Teil des Generators ließ sich nicht laden. Bitte die Verbindung prüfen und noch einmal versuchen.',fileWritten:'Datei gespeichert: Angabe eingetragen.',fileSigned:'Signierte Dateien ändert der Generator nicht: Die Signatur wäre danach ungültig.',fileLocked:'Verschlüsselte Dateien und alte Office-Formate (.doc, .ppt, .xls) kann der Generator nicht öffnen.',imgWriteXmp:'Die Metadaten dieses Bildes lassen sich hier nicht ergänzen.',imgWrite:'Trägt die Angabe in eine eigene Datei ein (JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV).',imgWritten:'Bild gespeichert: Angabe und KI-Kennzeichnung (IPTC) eingetragen.',imgWrittenCode:'Bild gespeichert: Angabe eingetragen. KI war nicht an den Pixeln beteiligt, daher keine KI-Kennzeichnung.',imgWriteFail:'Dieses Dateiformat geht hier nicht. Möglich sind: JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV.',shortNote:'Ohne Unterpunkte gelesen: Kurzform und Plakettenbild zeigen nicht, ob es um Text, Bilder, Code, Ton oder Übersetzung geht.',imgCheck:'Plakette oder eigene Datei mit Angabe (PNG, JPEG, SVG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV)',checkFile:'Datei prüfen',imgNone:'In dieser Datei steckt keine lesbare Machart-Angabe. Gelesen werden unveränderte Plakettendateien von machar.at und Dateien, in die der Generator die Angabe geschrieben hat.',bmLink:'Machart finden',bmHint:'In die Lesezeichenleiste ziehen, dann auf einer Seite anklicken: findet dort Machart-Angaben. Gesucht wird nur in deinem Browser.',bmTitle:'Machart auf dieser Seite',bmNone:'Keine Machart-Angabe gefunden.',bmOpen:'Erklären',bmClose:'Schließen',themeH:'Farbschema',theme:['automatisch','hell','dunkel'],asH:'Kopieren als',as:['Plakette','Satz','Kurzform','Link','Markdown','Git-Trailer','Einbettcode','QR-Code','SVG-Datei','PNG-Datei'],pendH:'Noch offen:',pendT:'Erst dann lässt sich die Angabe kopieren.',sEmpty:'Noch keine abgeschlossene Woche. Die Zahlen einer Woche erscheinen am Montag danach.',legalNav:'Rechtliches',cWait:'Einen Moment, die Prüfung gegen Bots läuft noch.',cTsFail:'Die Bot-Prüfung von Cloudflare ließ sich nicht laden (vielleicht ein Blocker). Ohne sie kann das Formular nicht senden.',agents:'Für KI-Agenten und Schnittstellen',copyShown:'Kopieren ging nicht – hier zum Markieren und Kopieren:',downloaded:'Bild als Datei gespeichert.',qrMissing:'Der QR-Code konnte nicht erzeugt werden.',pngMissing:'Die PNG-Datei konnte nicht erzeugt werden.',cMailBad:'Bitte prüf die E-Mail-Adresse.',cLimit:'Gerade kommen zu viele Nachrichten an. Bitte versuch es später noch einmal.',statsDown:'Die Zahlen sind gerade nicht abrufbar.',choose:'Bitte wähle noch, ob das Werk für dich spricht.',makeOwn:'Eigene Angabe erstellen',noData:'Dieser Link enthält keine gültige Angabe.',resp:['ungeprüft','meins'],respH:'Spricht für mich?',name:'Deutsch',colon:': ',
 ki:'KI',cats:['Idee','Recherche','Inhalt','Schliff'],hints:['Thema, Konzept, Aufbau','Fakten, Quellen, Vorlagen','der eigentliche Text, das Bild, der Code oder der Ton','Korrektur, Stil, Übersetzung'],lv:['selbst','mit KI besprochen','gemeinsam mit KI','von KI'],subs:['Text','Bilder','Code','Ton','Übersetzung'],q:'Wobei hat KI mitgewirkt?',subH:'genauer, freiwillig:',
 yes:'Ja, spricht für mich',partly:'Nein, ungeprüft übernommen',ok:'Spricht für mich.',notOk:'Ungeprüft übernommen.',all:'Alles',none:'Ohne KI erstellt.',
 nav:['Statistik','Kontakt'],
 h1:'Wie viel KI steckt drin?',lead:'Gib an, wobei KI an deinem Werk mitgewirkt hat, und kopier das als Plakette, Satz oder Link. Eine Selbstauskunft, kein Nachweis.',
 q3:'Spricht das Werk für dich?',
 copied:'Kopiert.',fail:'Das Bild ließ sich weder kopieren noch speichern.',
 checkHead:'Angabe der Person, die das veröffentlicht hat',subsH:'Unterpunkte',zeigeT:'Angabe',checkNote:'Eine Selbstauskunft; keine Garantie.',
 
 sH:'Was andere angeben',sample:'Beispielzahlen, bis der Zähler läuft.',live:n=>`${n} Angaben der letzten zwölf Monate, gezählt beim Kopieren, Teilen und Speichern.`,asOf:t=>`Stand: ${t}.`,
 sUse:'Wie die Angaben verwendet werden',sOut:'Verwendet als',sFiles:'Dateiarten',outs:['Satz','Kurzform','Link','Markdown','Git-Trailer','Plakette','QR','In der Datei','Agenten (MCP)'],sWeeks:'Angaben je Woche',sTop:'Häufigste Angaben',
 sHow:'So wird gezählt',sHowT:'Gezählt wird nur, wenn jemand eine Angabe kopiert, teilt oder speichert: die Stufe je Bereich, die Unterpunkte, ob das Werk für die Person spricht, die Sprache und die Form, bei Dateien auch die Dateiart. Keine Cookies, keine IP-Adresse, nur Wochensummen. Wochen mit weniger als fünf Angaben fehlen in den Summen; Kombinationen erscheinen erst ab fünf Nennungen. Die Zahlen lassen sich fälschen; sie sind ein Stimmungsbild, keine Messung. Die laufende Woche erscheint erst nach ihrem Ende.',
 cH:'Kontakt',cLead:'Fragen, Fehler, Übersetzungen, Ideen: Schreib uns.',cName:'Name',cMail:'E-Mail',opt:'freiwillig',cMailH:'nur wenn du eine Antwort möchtest',cMsg:'Nachricht',cSend:'Senden',cSent:'Danke, deine Nachricht ist angekommen.',cSending:'Wird gesendet …',cFail:'Senden ging nicht. Bitte später noch einmal.',cOff:'Das Kontaktformular folgt in Kürze.',cEmpty:'Bitte schreib eine Nachricht.',
 legalH:'Datenschutz und Impressum'},
en:{writeFile:'Write into a file',fileNoRoom:'There is no room for the statement at the start of this file. Remuxed with ffmpeg or mkvmerge it works (no re-encoding).',fileWrittenIptc:'File saved: statement and AI label (IPTC) written.',fileWriteXmp:'The metadata of this file cannot be extended here.',fileLoad:'Part of the generator could not be loaded. Please check your connection and try again.',fileWritten:'File saved: statement written.',fileSigned:'The generator does not change signed files: the signature would no longer be valid.',fileLocked:'The generator cannot open encrypted files or old Office formats (.doc, .ppt, .xls).',imgWriteXmp:'The metadata of this image cannot be extended here.',imgWrite:'Adds the statement to your own file (JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV).',imgWritten:'Image saved: statement and AI label (IPTC) written.',imgWrittenCode:'Image saved: statement written. AI did not work on the pixels, so no AI label.',imgWriteFail:'This file format does not work here. Possible: JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV.',shortNote:'Read without details: the short form and the badge image do not show whether text, images, code, audio or translation are meant.',imgCheck:'A badge or your own file with a statement (PNG, JPEG, SVG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV)',checkFile:'Check a file',imgNone:'This file holds no readable Machart statement. Readable are unchanged badge files from machar.at and files the generator wrote the statement into.',bmLink:'Find Machart',bmHint:'Drag it to your bookmarks bar, then click it on a page: it finds the Machart statements there. The search runs only in your browser.',bmTitle:'Machart on this page',bmNone:'No Machart statement found.',bmOpen:'Explain',bmClose:'Close',themeH:'Color scheme',theme:['automatic','light','dark'],asH:'Copy as',as:['Badge','Sentence','Short form','Link','Markdown','Git trailer','Embed code','QR code','SVG file','PNG file'],pendH:'Still open:',pendT:'Only then can the statement be copied.',sEmpty:'No completed week yet. A week’s figures appear on the following Monday.',legalNav:'Legal',cWait:'One moment, the bot check is still running.',cTsFail:'The Cloudflare bot check could not load (perhaps a blocker). Without it the form cannot send.',agents:'For AI agents and APIs',copyShown:'Copying failed. Select and copy here:',downloaded:'Image saved as a file.',qrMissing:'The QR code could not be created.',pngMissing:'The PNG file could not be created.',cMailBad:'Please check the email address.',cLimit:'Too many messages right now. Please try again later.',statsDown:'The figures are not available right now.',choose:'Please choose whether the work speaks for you.',makeOwn:'Create your own',noData:'This link contains no valid statement.',resp:['unchecked','mine'],respH:'Speaks for me?',name:'English',colon:': ',
 ki:'AI',cats:['Idea','Research','Content','Polish'],hints:['topic, concept, structure','facts, sources, references','the actual text, image, code or audio','proofreading, style, translation'],lv:['myself','discussed with AI','together with AI','by AI'],subs:['text','images','code','audio','translation'],q:'Where did AI play a part?',subH:'more precisely, optional:',
 yes:'Yes, it speaks for me',partly:'No, used unchecked',ok:'Speaks for me.',notOk:'Used unchecked.',all:'Everything',none:'Made without AI.',
 nav:['Statistics','Contact'],
 h1:'How much AI is in it?',lead:'State where AI was involved in your work and copy it as a badge, sentence or link. Self-declared, not proof.',
 q3:'Does the work speak for you?',
 copied:'Copied.',fail:'The image could not be copied or saved.',
 checkHead:'Statement by the person who published this',subsH:'Details',zeigeT:'Statement',checkNote:'Self-declared; no guarantee.',
 
 sH:'What others state',sample:'Sample figures until the counter runs.',live:n=>`${n} statements in the last twelve months, counted when copied, shared or saved.`,asOf:t=>`As of ${t}.`,
 sUse:'How statements are used',sOut:'Used as',sFiles:'File types',outs:['Sentence','Short form','Link','Markdown','Git trailer','Badge','QR','In the file','Agents (MCP)'],sWeeks:'Statements per week',sTop:'Most common statements',
 sHow:'How we count',sHowT:'We count only when someone copies, shares or saves a statement: the level per area, the details, whether the work speaks for them, the language and the form, for files also the file type. No cookies, no IP address, weekly totals only. Weeks with fewer than five statements are left out of the totals; combinations appear only once they occur five times. The figures can be faked; they are a rough picture, not a measurement. The current week only appears once it has ended.',
 cH:'Contact',cLead:'Questions, bugs, translations, ideas: write to us.',cName:'Name',cMail:'Email',opt:'optional',cMailH:'only if you want a reply',cMsg:'Message',cSend:'Send',cSent:'Thanks, your message was received.',cSending:'Sending…',cFail:'Sending failed. Please try again later.',cOff:'The contact form is coming soon.',cEmpty:'Please write a message.',
 legalH:'Privacy and legal notice'},
fr:{writeFile:'Écrire dans un fichier',fileNoRoom:'Il n’y a pas de place pour la déclaration au début de ce fichier. Remultiplexé avec ffmpeg ou mkvmerge, cela fonctionne (sans réencodage).',fileWrittenIptc:'Fichier enregistré : déclaration et mention IA (IPTC) écrites.',fileWriteXmp:'Les métadonnées de ce fichier ne peuvent pas être complétées ici.',fileLoad:'Une partie du générateur n’a pas pu être chargée. Vérifiez la connexion et réessayez.',fileWritten:'Fichier enregistré : déclaration écrite.',fileSigned:'Le générateur ne modifie pas les fichiers signés : la signature ne serait plus valide.',fileLocked:'Le générateur ne peut ouvrir ni les fichiers chiffrés ni les anciens formats Office (.doc, .ppt, .xls).',imgWriteXmp:'Les métadonnées de cette image ne peuvent pas être complétées ici.',imgWrite:'Ajoute la déclaration à votre propre fichier (JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV).',imgWritten:'Image enregistrée : déclaration et mention IA (IPTC) écrites.',imgWrittenCode:'Image enregistrée : déclaration écrite. L’IA n’a pas travaillé sur les pixels, donc pas de mention IA.',imgWriteFail:'Ce format de fichier ne fonctionne pas ici. Possibles : JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV.',shortNote:'Lu sans les détails : la forme courte et l’image du badge n’indiquent pas s’il s’agit de texte, d’images, de code, de son ou de traduction.',imgCheck:'Badge ou votre fichier avec déclaration (PNG, JPEG, SVG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV)',checkFile:'Vérifier un fichier',imgNone:'Ce fichier ne contient aucune déclaration Machart lisible. Sont lisibles les fichiers de badge non modifiés de machar.at et les fichiers dans lesquels le générateur a écrit la déclaration.',bmLink:'Trouver Machart',bmHint:'Faites-le glisser dans votre barre de favoris, puis cliquez dessus sur une page : il y trouve les déclarations Machart. La recherche se fait uniquement dans votre navigateur.',bmTitle:'Machart sur cette page',bmNone:'Aucune déclaration Machart trouvée.',bmOpen:'Expliquer',bmClose:'Fermer',themeH:'Apparence',theme:['automatique','clair','sombre'],asH:'Copier comme',as:['Badge','Phrase','Forme courte','Lien','Markdown','Trailer Git','Code HTML','Code QR','Fichier SVG','Fichier PNG'],pendH:'Encore à faire :',pendT:'Ensuite seulement, la déclaration peut être copiée.',sEmpty:'Pas encore de semaine terminée. Les chiffres d’une semaine apparaissent le lundi suivant.',legalNav:'Mentions légales',cWait:'Un instant, la vérification anti-robots est en cours.',cTsFail:'La vérification anti-robots de Cloudflare n’a pas pu se charger (peut-être un bloqueur). Sans elle, le formulaire ne peut pas envoyer.',agents:'Pour agents IA et API',copyShown:'La copie a échoué – sélectionnez et copiez ici :',downloaded:'Image enregistrée comme fichier.',qrMissing:'Le code QR n’a pas pu être créé.',pngMissing:'Le fichier PNG n’a pas pu être créé.',cMailBad:'Veuillez vérifier l’adresse e-mail.',cLimit:'Trop de messages en ce moment. Réessayez plus tard.',statsDown:'Les chiffres ne sont pas disponibles pour le moment.',choose:'Veuillez indiquer si l’œuvre parle pour vous.',makeOwn:'Créer la vôtre',noData:'Ce lien ne contient pas de déclaration valide.',resp:['non vérifié','le mien'],respH:'Parle pour moi ?',name:'Français',colon:' : ',
 ki:'IA',cats:['Idée','Recherche','Contenu','Finition'],hints:['sujet, concept, plan','faits, sources, modèles','le texte, l’image, le code ou le son proprement dits','relecture, style, traduction'],lv:['moi-même','discuté avec l’IA','en collaboration avec l’IA','par l’IA'],subs:['texte','images','code','son','traduction'],q:'Où l’IA a-t-elle contribué ?',subH:'plus précisément, facultatif :',
 yes:'Oui, elle parle pour moi',partly:'Non, reprise sans vérification',ok:'Parle pour moi.',notOk:'Repris sans vérification.',all:'Tout',none:'Réalisé sans IA.',
 nav:['Statistiques','Contact'],
 h1:'Combien d’IA y a-t-il dedans ?',lead:'Indiquez où l’IA a participé à votre œuvre et copiez le résultat comme badge, phrase ou lien. Une auto-déclaration, pas une preuve.',
 q3:'L’œuvre parle-t-elle pour vous ?',
 copied:'Copié.',fail:'L’image n’a pu être ni copiée ni enregistrée.',
 checkHead:'Déclaration de la personne qui a publié ceci',subsH:'Détails',zeigeT:'Déclaration',checkNote:'Une auto-déclaration\u00a0; aucune garantie.',
 
 sH:'Ce que déclarent les autres',sample:'Chiffres d’exemple en attendant le compteur.',live:n=>`${n} déclarations sur les douze derniers mois, comptées à la copie, au partage ou à l’enregistrement.`,asOf:t=>`Données au ${t}.`,
 sUse:'Comment les déclarations sont utilisées',sOut:'Utilisé comme',sFiles:'Types de fichiers',outs:['Phrase','Forme courte','Lien','Markdown','Trailer Git','Badge','QR','Dans le fichier','Agents (MCP)'],sWeeks:'Déclarations par semaine',sTop:'Déclarations les plus fréquentes',
 sHow:'Comment nous comptons',sHowT:'Nous comptons seulement quand quelqu’un copie, partage ou enregistre une déclaration : le niveau par domaine, les détails, si l’œuvre parle pour la personne, la langue et la forme, pour les fichiers aussi le type de fichier. Pas de cookies, pas d’adresse IP, seulement des totaux hebdomadaires. Les semaines de moins de cinq déclarations ne comptent pas dans les totaux ; les combinaisons n’apparaissent qu’à partir de cinq occurrences. Les chiffres peuvent être faussés ; ils donnent une tendance, pas une mesure. La semaine en cours n’apparaît qu’une fois terminée.',
 cH:'Contact',cLead:'Questions, erreurs, traductions, idées : écrivez-nous.',cName:'Nom',cMail:'E-mail',opt:'facultatif',cMailH:'seulement si vous souhaitez une réponse',cMsg:'Message',cSend:'Envoyer',cSent:'Merci, votre message est bien arrivé.',cSending:'Envoi en cours …',cFail:'L’envoi a échoué. Réessayez plus tard.',cOff:'Le formulaire de contact arrive bientôt.',cEmpty:'Veuillez écrire un message.',
 legalH:'Confidentialité et mentions légales'},
it:{writeFile:'Scrivi in un file',fileNoRoom:'All’inizio di questo file non c’è spazio per la dichiarazione. Rimuxato con ffmpeg o mkvmerge funziona (senza ricodifica).',fileWrittenIptc:'File salvato: dichiarazione e indicazione IA (IPTC) scritte.',fileWriteXmp:'I metadati di questo file non si possono integrare qui.',fileLoad:'Non è stato possibile caricare una parte del generatore. Controlla la connessione e riprova.',fileWritten:'File salvato: dichiarazione scritta.',fileSigned:'Il generatore non modifica i file firmati: la firma non sarebbe più valida.',fileLocked:'Il generatore non può aprire file cifrati né i vecchi formati Office (.doc, .ppt, .xls).',imgWriteXmp:'I metadati di questa immagine non si possono integrare qui.',imgWrite:'Aggiunge la dichiarazione a un tuo file (JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV).',imgWritten:'Immagine salvata: dichiarazione e indicazione IA (IPTC) scritte.',imgWrittenCode:'Immagine salvata: dichiarazione scritta. L’IA non ha lavorato sui pixel, quindi nessuna indicazione IA.',imgWriteFail:'Questo formato di file non funziona qui. Possibili: JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV.',shortNote:'Letto senza dettagli: la forma breve e l’immagine del badge non indicano se si tratta di testo, immagini, codice, audio o traduzione.',imgCheck:'Badge o il tuo file con dichiarazione (PNG, JPEG, SVG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV)',checkFile:'Controlla un file',imgNone:'Questo file non contiene una dichiarazione Machart leggibile. Si possono leggere i file del badge di machar.at non modificati e i file in cui il generatore ha scritto la dichiarazione.',bmLink:'Trova Machart',bmHint:'Trascinalo nella barra dei preferiti, poi cliccalo su una pagina: trova lì le dichiarazioni Machart. La ricerca avviene solo nel tuo browser.',bmTitle:'Machart in questa pagina',bmNone:'Nessuna dichiarazione Machart trovata.',bmOpen:'Spiega',bmClose:'Chiudi',themeH:'Tema',theme:['automatico','chiaro','scuro'],asH:'Copia come',as:['Badge','Frase','Forma breve','Link','Markdown','Trailer Git','Codice HTML','Codice QR','File SVG','File PNG'],pendH:'Ancora da fare:',pendT:'Solo allora la dichiarazione si può copiare.',sEmpty:'Nessuna settimana conclusa finora. I dati di una settimana compaiono il lunedì successivo.',legalNav:'Note legali',cWait:'Un momento, il controllo anti-bot è ancora in corso.',cTsFail:'Il controllo anti-bot di Cloudflare non si è caricato (forse un blocco). Senza, il modulo non può inviare.',agents:'Per agenti IA e API',copyShown:'Copia non riuscita – seleziona e copia qui:',downloaded:'Immagine salvata come file.',qrMissing:'Non è stato possibile creare il codice QR.',pngMissing:'Non è stato possibile creare il file PNG.',cMailBad:'Controlla l’indirizzo e-mail.',cLimit:'Troppi messaggi in questo momento. Riprova più tardi.',statsDown:'Le cifre non sono disponibili al momento.',choose:'Scegli se l’opera parla per te.',makeOwn:'Crea la tua',noData:'Questo link non contiene una dichiarazione valida.',resp:['non verificato','mio'],respH:'Parla per me?',name:'Italiano',colon:': ',
 ki:'IA',cats:['Idea','Ricerca','Contenuto','Rifinitura'],hints:['tema, concetto, struttura','fatti, fonti, modelli','il vero e proprio testo, immagine, codice o audio','correzione, stile, traduzione'],lv:['da me','discusso con l’IA','insieme all’IA','dall’IA'],subs:['testo','immagini','codice','audio','traduzione'],q:'Dove ha contribuito l’IA?',subH:'più nel dettaglio, facoltativo:',
 yes:'Sì, parla per me',partly:'No, ripresa senza verifica',ok:'Parla per me.',notOk:'Ripreso senza verifica.',all:'Tutto',none:'Realizzato senza IA.',
 nav:['Statistiche','Contatto'],
 h1:'Quanta IA c’è dentro?',lead:'Indica dove l’IA ha contribuito alla tua opera e copialo come badge, frase o link. Un’autodichiarazione, non una prova.',
 q3:'L’opera parla per te?',
 copied:'Copiato.',fail:'Non è stato possibile copiare né salvare l’immagine.',
 checkHead:'Dichiarazione di chi ha pubblicato quest’opera',subsH:'Dettagli',zeigeT:'Dichiarazione',checkNote:'Un’autodichiarazione; nessuna garanzia.',
 
 sH:'Cosa dichiarano gli altri',sample:'Cifre di esempio finché il contatore non è attivo.',live:n=>`${n} dichiarazioni negli ultimi dodici mesi, contate quando copiate, condivise o salvate.`,asOf:t=>`Dati aggiornati: ${t}.`,
 sUse:'Come vengono usate le dichiarazioni',sOut:'Usato come',sFiles:'Tipi di file',outs:['Frase','Forma breve','Link','Markdown','Trailer Git','Badge','QR','Nel file','Agenti (MCP)'],sWeeks:'Dichiarazioni per settimana',sTop:'Dichiarazioni più frequenti',
 sHow:'Come contiamo',sHowT:'Contiamo solo quando qualcuno copia, condivide o salva una dichiarazione: il livello per area, i dettagli, se l’opera parla per la persona, la lingua e la forma, per i file anche il tipo di file. Nessun cookie, nessun indirizzo IP, solo totali settimanali. Le settimane con meno di cinque dichiarazioni restano fuori dai totali; le combinazioni compaiono solo da cinque occorrenze. Le cifre si possono falsare; danno un’idea, non una misura. La settimana in corso compare solo quando è finita.',
 cH:'Contatto',cLead:'Domande, errori, traduzioni, idee: scrivici.',cName:'Nome',cMail:'E-mail',opt:'facoltativo',cMailH:'solo se desideri una risposta',cMsg:'Messaggio',cSend:'Invia',cSent:'Grazie, il tuo messaggio è arrivato.',cSending:'Invio in corso …',cFail:'Invio non riuscito. Riprova più tardi.',cOff:'Il modulo di contatto arriverà presto.',cEmpty:'Scrivi un messaggio.',
 legalH:'Privacy e note legali'},
es:{writeFile:'Escribir en un archivo',fileNoRoom:'No hay espacio para la declaración al principio de este archivo. Remultiplexado con ffmpeg o mkvmerge funciona (sin recodificar).',fileWrittenIptc:'Archivo guardado: declaración y marca de IA (IPTC) escritas.',fileWriteXmp:'Los metadatos de este archivo no se pueden completar aquí.',fileLoad:'No se pudo cargar una parte del generador. Comprueba la conexión e inténtalo de nuevo.',fileWritten:'Archivo guardado: declaración escrita.',fileSigned:'El generador no modifica archivos firmados: la firma dejaría de ser válida.',fileLocked:'El generador no puede abrir archivos cifrados ni los formatos antiguos de Office (.doc, .ppt, .xls).',imgWriteXmp:'Los metadatos de esta imagen no se pueden completar aquí.',imgWrite:'Añade la declaración a tu propio archivo (JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV).',imgWritten:'Imagen guardada: declaración y marca de IA (IPTC) escritas.',imgWrittenCode:'Imagen guardada: declaración escrita. La IA no trabajó en los píxeles, así que sin marca de IA.',imgWriteFail:'Este formato de archivo no funciona aquí. Posibles: JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV.',shortNote:'Leído sin detalles: la forma corta y la imagen de la insignia no indican si se trata de texto, imágenes, código, audio o traducción.',imgCheck:'Insignia o tu propio archivo con declaración (PNG, JPEG, SVG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV)',checkFile:'Comprobar un archivo',imgNone:'Este archivo no contiene ninguna declaración Machart legible. Se pueden leer archivos de insignia de machar.at sin modificar y archivos en los que el generador escribió la declaración.',bmLink:'Buscar Machart',bmHint:'Arrástralo a la barra de marcadores y haz clic en él en una página: encuentra allí las declaraciones Machart. La búsqueda se hace solo en tu navegador.',bmTitle:'Machart en esta página',bmNone:'No se encontró ninguna declaración Machart.',bmOpen:'Explicar',bmClose:'Cerrar',themeH:'Tema',theme:['automático','claro','oscuro'],asH:'Copiar como',as:['Insignia','Frase','Forma corta','Enlace','Markdown','Trailer de Git','Código HTML','Código QR','Archivo SVG','Archivo PNG'],pendH:'Falta:',pendT:'Solo entonces se puede copiar la declaración.',sEmpty:'Todavía no hay ninguna semana cerrada. Las cifras de una semana aparecen el lunes siguiente.',legalNav:'Aviso legal',cWait:'Un momento, la comprobación contra bots sigue en curso.',cTsFail:'La comprobación contra bots de Cloudflare no se pudo cargar (quizá un bloqueador). Sin ella el formulario no puede enviar.',agents:'Para agentes de IA y API',copyShown:'No se pudo copiar – selecciona y copia aquí:',downloaded:'Imagen guardada como archivo.',qrMissing:'No se pudo crear el código QR.',pngMissing:'No se pudo crear el archivo PNG.',cMailBad:'Revisa la dirección de correo.',cLimit:'Demasiados mensajes ahora mismo. Inténtalo más tarde.',statsDown:'Las cifras no están disponibles ahora.',choose:'Elige si la obra habla por ti.',makeOwn:'Crea la tuya',noData:'Este enlace no contiene una declaración válida.',resp:['sin revisar','mío'],respH:'¿Habla por mí?',name:'Español',colon:': ',
 ki:'IA',cats:['Idea','Indagación','Contenido','Pulido'],hints:['tema, concepto, estructura','datos, fuentes, referencias','el texto, la imagen, el código o el audio propiamente dichos','corrección, estilo, traducción'],lv:['por mí','comentado con IA','junto con IA','por IA'],subs:['texto','imágenes','código','audio','traducción'],q:'¿Dónde participó la IA?',subH:'con más detalle, opcional:',
 yes:'Sí, habla por mí',partly:'No, usada sin revisar',ok:'Habla por mí.',notOk:'Usado sin revisar.',all:'Todo',none:'Hecho sin IA.',
 nav:['Estadística','Contacto'],
 h1:'¿Cuánta IA hay dentro?',lead:'Indica dónde intervino la IA en tu obra y cópialo como insignia, frase o enlace. Una autodeclaración, no una prueba.',
 q3:'¿La obra habla por ti?',
 copied:'Copiado.',fail:'No se pudo copiar ni guardar la imagen.',
 checkHead:'Declaración de quien publicó esto',subsH:'Detalles',zeigeT:'Declaración',checkNote:'Una autodeclaración; sin garantía.',
 
 sH:'Lo que indican otros',sample:'Cifras de ejemplo hasta que funcione el contador.',live:n=>`${n} declaraciones de los últimos doce meses, contadas al copiar, compartir o guardar.`,asOf:t=>`Datos hasta el ${t}.`,
 sUse:'Cómo se usan las declaraciones',sOut:'Usado como',sFiles:'Tipos de archivo',outs:['Frase','Forma corta','Enlace','Markdown','Trailer de Git','Insignia','QR','En el archivo','Agentes (MCP)'],sWeeks:'Declaraciones por semana',sTop:'Declaraciones más frecuentes',
 sHow:'Cómo contamos',sHowT:'Solo contamos cuando alguien copia, comparte o guarda una declaración: el nivel por área, los detalles, si la obra habla por la persona, el idioma y la forma, en los archivos también el tipo de archivo. Sin cookies, sin dirección IP, solo totales semanales. Las semanas con menos de cinco declaraciones quedan fuera de los totales; las combinaciones aparecen solo a partir de cinco menciones. Las cifras se pueden falsear; dan una idea, no una medición. La semana en curso solo aparece cuando termina.',
 cH:'Contacto',cLead:'Preguntas, errores, traducciones, ideas: escríbenos.',cName:'Nombre',cMail:'Correo',opt:'opcional',cMailH:'solo si quieres respuesta',cMsg:'Mensaje',cSend:'Enviar',cSent:'Gracias, tu mensaje ha llegado.',cSending:'Enviando …',cFail:'No se pudo enviar. Inténtalo más tarde.',cOff:'El formulario de contacto llegará pronto.',cEmpty:'Escribe un mensaje.',
 legalH:'Privacidad y aviso legal'},
pt:{writeFile:'Escrever num ficheiro',fileNoRoom:'Não há espaço para a declaração no início deste ficheiro. Remultiplexado com ffmpeg ou mkvmerge funciona (sem recodificar).',fileWrittenIptc:'Ficheiro guardado: declaração e indicação de IA (IPTC) escritas.',fileWriteXmp:'Os metadados deste ficheiro não podem ser completados aqui.',fileLoad:'Não foi possível carregar uma parte do gerador. Verifique a ligação e tente novamente.',fileWritten:'Ficheiro guardado: declaração escrita.',fileSigned:'O gerador não altera ficheiros assinados: a assinatura deixaria de ser válida.',fileLocked:'O gerador não consegue abrir ficheiros encriptados nem os formatos antigos do Office (.doc, .ppt, .xls).',imgWriteXmp:'Os metadados desta imagem não podem ser completados aqui.',imgWrite:'Acrescenta a declaração a um ficheiro seu (JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV).',imgWritten:'Imagem guardada: declaração e indicação de IA (IPTC) escritas.',imgWrittenCode:'Imagem guardada: declaração escrita. A IA não trabalhou nos píxeis, por isso sem indicação de IA.',imgWriteFail:'Este formato de ficheiro não funciona aqui. Possíveis: JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV.',shortNote:'Lido sem pormenores: a forma curta e a imagem do selo não indicam se se trata de texto, imagens, código, áudio ou tradução.',imgCheck:'Selo ou o seu ficheiro com declaração (PNG, JPEG, SVG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV)',checkFile:'Verificar um ficheiro',imgNone:'Este ficheiro não contém nenhuma declaração Machart legível. Podem ler-se ficheiros de selo de machar.at não alterados e ficheiros em que o gerador escreveu a declaração.',bmLink:'Encontrar Machart',bmHint:'Arraste-o para a barra de marcadores e clique nele numa página: encontra aí as declarações Machart. A pesquisa decorre apenas no seu navegador.',bmTitle:'Machart nesta página',bmNone:'Nenhuma declaração Machart encontrada.',bmOpen:'Explicar',bmClose:'Fechar',themeH:'Tema',theme:['automático','claro','escuro'],asH:'Copiar como',as:['Selo','Frase','Forma curta','Link','Markdown','Trailer Git','Código HTML','Código QR','Ficheiro SVG','Ficheiro PNG'],pendH:'Falta:',pendT:'Só então a declaração pode ser copiada.',sEmpty:'Ainda não há nenhuma semana concluída. Os números de uma semana aparecem na segunda-feira seguinte.',legalNav:'Informação legal',cWait:'Um momento, a verificação contra bots ainda está a decorrer.',cTsFail:'A verificação contra bots da Cloudflare não carregou (talvez um bloqueador). Sem ela o formulário não pode enviar.',agents:'Para agentes de IA e APIs',copyShown:'Não foi possível copiar – selecione e copie aqui:',downloaded:'Imagem guardada como ficheiro.',qrMissing:'Não foi possível criar o código QR.',pngMissing:'Não foi possível criar o ficheiro PNG.',cMailBad:'Verifique o endereço de e-mail.',cLimit:'Demasiadas mensagens neste momento. Tente mais tarde.',statsDown:'Os números não estão disponíveis de momento.',choose:'Escolha se a obra fala em seu nome.',makeOwn:'Criar a sua',noData:'Este link não contém uma declaração válida.',resp:['não revisto','meu'],respH:'Fala por mim?',name:'Português',colon:': ',
 ki:'IA',cats:['Ideia','Pesquisa','Conteúdo','Acabamento'],hints:['tema, conceito, estrutura','factos, fontes, referências','o texto, a imagem, o código ou o áudio propriamente ditos','revisão, estilo, tradução'],lv:['por mim','discutido com IA','em conjunto com IA','pela IA'],subs:['texto','imagens','código','áudio','tradução'],q:'Onde participou a IA?',subH:'com mais detalhe, opcional:',
 yes:'Sim, fala por mim',partly:'Não, usada sem revisão',ok:'Fala por mim.',notOk:'Usado sem revisão.',all:'Tudo',none:'Feito sem IA.',
 nav:['Estatística','Contacto'],
 h1:'Quanta IA tem aqui?',lead:'Indique onde a IA participou na sua obra e copie como selo, frase ou link. Uma autodeclaração, não uma prova.',
 q3:'A obra fala em seu nome?',
 copied:'Copiado.',fail:'Não foi possível copiar nem guardar a imagem.',
 checkHead:'Declaração de quem publicou isto',subsH:'Detalhes',zeigeT:'Declaração',checkNote:'Uma autodeclaração; sem garantia.',
 
 sH:'O que outros indicam',sample:'Números de exemplo até o contador funcionar.',live:n=>`${n} declarações nos últimos doze meses, contadas ao copiar, partilhar ou guardar.`,asOf:t=>`Dados até ${t}.`,
 sUse:'Como as declarações são usadas',sOut:'Usado como',sFiles:'Tipos de ficheiro',outs:['Frase','Forma curta','Link','Markdown','Trailer Git','Selo','QR','No ficheiro','Agentes (MCP)'],sWeeks:'Declarações por semana',sTop:'Declarações mais frequentes',
 sHow:'Como contamos',sHowT:'Só contamos quando alguém copia, partilha ou guarda uma declaração: o nível por área, os detalhes, se a obra fala pela pessoa, o idioma e a forma, nos ficheiros também o tipo de ficheiro. Sem cookies, sem endereço IP, apenas totais semanais. As semanas com menos de cinco declarações ficam fora dos totais; as combinações só aparecem a partir de cinco menções. Os números podem ser falseados; dão uma ideia, não uma medição. A semana em curso só aparece depois de terminar.',
 cH:'Contacto',cLead:'Perguntas, erros, traduções, ideias: escreva-nos.',cName:'Nome',cMail:'E-mail',opt:'opcional',cMailH:'só se quiser resposta',cMsg:'Mensagem',cSend:'Enviar',cSent:'Obrigado, a sua mensagem chegou.',cSending:'A enviar …',cFail:'Não foi possível enviar. Tente mais tarde.',cOff:'O formulário de contacto chega em breve.',cEmpty:'Escreva uma mensagem.',
 legalH:'Privacidade e informação legal'},
nl:{writeFile:'In bestand schrijven',fileNoRoom:'Aan het begin van dit bestand is geen ruimte voor de verklaring. Opnieuw gemuxt met ffmpeg of mkvmerge lukt het wel (zonder hercoderen).',fileWrittenIptc:'Bestand opgeslagen: verklaring en AI-label (IPTC) geschreven.',fileWriteXmp:'De metadata van dit bestand kunnen hier niet worden aangevuld.',fileLoad:'Een deel van de generator kon niet worden geladen. Controleer de verbinding en probeer het opnieuw.',fileWritten:'Bestand opgeslagen: verklaring geschreven.',fileSigned:'De generator wijzigt geen ondertekende bestanden: de handtekening zou daarna ongeldig zijn.',fileLocked:'De generator kan versleutelde bestanden en oude Office-formaten (.doc, .ppt, .xls) niet openen.',imgWriteXmp:'De metadata van deze afbeelding kunnen hier niet worden aangevuld.',imgWrite:'Zet de verklaring in je eigen bestand (JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV).',imgWritten:'Afbeelding opgeslagen: verklaring en AI-label (IPTC) geschreven.',imgWrittenCode:'Afbeelding opgeslagen: verklaring geschreven. AI werkte niet aan de pixels, dus geen AI-label.',imgWriteFail:'Dit bestandsformaat werkt hier niet. Mogelijk: JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV.',shortNote:'Gelezen zonder details: de korte vorm en de badge als afbeelding tonen niet of het om tekst, afbeeldingen, code, audio of vertaling gaat.',imgCheck:'Badge of je eigen bestand met verklaring (PNG, JPEG, SVG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV)',checkFile:'Bestand controleren',imgNone:'Dit bestand bevat geen leesbare Machart-verklaring. Leesbaar zijn ongewijzigde badgebestanden van machar.at en bestanden waarin de generator de verklaring heeft geschreven.',bmLink:'Machart zoeken',bmHint:'Sleep hem naar je bladwijzerbalk en klik erop op een pagina: hij vindt daar Machart-verklaringen. Er wordt alleen in je eigen browser gezocht.',bmTitle:'Machart op deze pagina',bmNone:'Geen Machart-verklaring gevonden.',bmOpen:'Uitleggen',bmClose:'Sluiten',themeH:'Kleurenschema',theme:['automatisch','licht','donker'],asH:'Kopiëren als',as:['Badge','Zin','Korte vorm','Link','Markdown','Git-trailer','HTML-code','QR-code','SVG-bestand','PNG-bestand'],pendH:'Nog open:',pendT:'Pas dan kun je de verklaring kopiëren.',sEmpty:'Nog geen afgesloten week. De cijfers van een week verschijnen de maandag erna.',legalNav:'Juridisch',cWait:'Even geduld, de controle tegen bots loopt nog.',cTsFail:'De botcontrole van Cloudflare kon niet laden (misschien een blocker). Zonder kan het formulier niet versturen.',agents:'Voor AI-agents en API’s',copyShown:'Kopiëren lukte niet – selecteer en kopieer hier:',downloaded:'Afbeelding opgeslagen als bestand.',qrMissing:'De QR-code kon niet worden gemaakt.',pngMissing:'Het PNG-bestand kon niet worden gemaakt.',cMailBad:'Controleer het e-mailadres.',cLimit:'Er komen nu te veel berichten binnen. Probeer het later opnieuw.',statsDown:'De cijfers zijn nu niet beschikbaar.',choose:'Kies of het werk voor jou spreekt.',makeOwn:'Maak je eigen',noData:'Deze link bevat geen geldige verklaring.',resp:['ongetoetst','van mij'],respH:'Spreekt voor mij?',name:'Nederlands',colon:': ',
 ki:'AI',cats:['Idee','Onderzoek','Inhoud','Afwerking'],hints:['onderwerp, concept, opbouw','feiten, bronnen, voorbeelden','de eigenlijke tekst, afbeelding, code of audio','correctie, stijl, vertaling'],lv:['zelf','met AI besproken','samen met AI','door AI'],subs:['tekst','afbeeldingen','code','audio','vertaling'],q:'Waarbij heeft AI meegewerkt?',subH:'preciezer, optioneel:',
 yes:'Ja, spreekt voor mij',partly:'Nee, ongetoetst overgenomen',ok:'Spreekt voor mij.',notOk:'Ongetoetst overgenomen.',all:'Alles',none:'Gemaakt zonder AI.',
 nav:['Statistiek','Contact'],
 h1:'Hoeveel AI zit erin?',lead:'Geef aan waar AI aan je werk heeft meegewerkt en kopieer dat als badge, zin of link. Een eigen verklaring, geen bewijs.',
 q3:'Spreekt het werk voor jou?',
 copied:'Gekopieerd.',fail:'De afbeelding kon niet worden gekopieerd of opgeslagen.',
 checkHead:'Verklaring van wie dit heeft gepubliceerd',subsH:'Details',zeigeT:'Verklaring',checkNote:'Een eigen verklaring; geen garantie.',
 
 sH:'Wat anderen aangeven',sample:'Voorbeeldcijfers tot de teller draait.',live:n=>`${n} verklaringen in de laatste twaalf maanden, geteld bij kopiëren, delen of opslaan.`,asOf:t=>`Stand per ${t}.`,
 sUse:'Hoe verklaringen worden gebruikt',sOut:'Gebruikt als',sFiles:'Bestandstypen',outs:['Zin','Korte vorm','Link','Markdown','Git-trailer','Badge','QR','In het bestand','Agents (MCP)'],sWeeks:'Verklaringen per week',sTop:'Meest gekozen',
 sHow:'Zo tellen we',sHowT:'We tellen alleen als iemand een verklaring kopieert, deelt of opslaat: het niveau per gebied, de details, of het werk voor iemand spreekt, de taal en de vorm, bij bestanden ook het bestandstype. Geen cookies, geen IP-adres, alleen weektotalen. Weken met minder dan vijf verklaringen tellen niet mee in de totalen; combinaties verschijnen pas vanaf vijf keer. De cijfers zijn te vervalsen; ze geven een indruk, geen meting. De lopende week verschijnt pas als die voorbij is.',
 cH:'Contact',cLead:'Vragen, fouten, vertalingen, ideeën: schrijf ons.',cName:'Naam',cMail:'E-mail',opt:'optioneel',cMailH:'alleen als je antwoord wilt',cMsg:'Bericht',cSend:'Versturen',cSent:'Dank je, je bericht is aangekomen.',cSending:'Wordt verzonden …',cFail:'Versturen lukte niet. Probeer het later opnieuw.',cOff:'Het contactformulier komt binnenkort.',cEmpty:'Schrijf een bericht.',
 legalH:'Privacy en colofon'},
pl:{writeFile:'Zapisz w pliku',fileNoRoom:'Na początku tego pliku nie ma miejsca na deklarację. Po ponownym zmultipleksowaniu w ffmpeg lub mkvmerge to działa (bez ponownego kodowania).',fileWrittenIptc:'Plik zapisany: deklaracja i oznaczenie AI (IPTC) zapisane.',fileWriteXmp:'Metadanych tego pliku nie da się tu uzupełnić.',fileLoad:'Nie udało się wczytać części generatora. Sprawdź połączenie i spróbuj ponownie.',fileWritten:'Plik zapisany: deklaracja zapisana.',fileSigned:'Generator nie zmienia podpisanych plików: podpis przestałby być ważny.',fileLocked:'Generator nie otworzy zaszyfrowanych plików ani starych formatów Office (.doc, .ppt, .xls).',imgWriteXmp:'Metadanych tego obrazu nie da się tu uzupełnić.',imgWrite:'Dodaje deklarację do twojego własnego pliku (JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV).',imgWritten:'Obraz zapisany: deklaracja i oznaczenie AI (IPTC) zapisane.',imgWrittenCode:'Obraz zapisany: deklaracja zapisana. AI nie pracowała nad pikselami, więc bez oznaczenia AI.',imgWriteFail:'Ten format pliku tu nie działa. Możliwe: JPEG, PNG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV.',shortNote:'Odczytano bez szczegółów: krótka forma i obraz plakietki nie pokazują, czy chodzi o tekst, obrazy, kod, dźwięk czy tłumaczenie.',imgCheck:'Plakietka lub własny plik z deklaracją (PNG, JPEG, SVG, PDF, Word, PowerPoint, Excel, OpenDocument, MP3, MP4, WebM, MKV)',checkFile:'Sprawdź plik',imgNone:'Ten plik nie zawiera czytelnej deklaracji Machart. Odczytać można niezmienione pliki plakietek z machar.at i pliki, w których generator zapisał deklarację.',bmLink:'Znajdź Machart',bmHint:'Przeciągnij go na pasek zakładek i kliknij go na stronie: znajdzie tam deklaracje Machart. Wyszukiwanie odbywa się tylko w twojej przeglądarce.',bmTitle:'Machart na tej stronie',bmNone:'Nie znaleziono deklaracji Machart.',bmOpen:'Wyjaśnij',bmClose:'Zamknij',themeH:'Motyw',theme:['automatyczny','jasny','ciemny'],asH:'Kopiuj jako',as:['Plakietka','Zdanie','Krótka forma','Link','Markdown','Trailer Git','Kod HTML','Kod QR','Plik SVG','Plik PNG'],pendH:'Brakuje jeszcze:',pendT:'Dopiero wtedy można skopiować deklarację.',sEmpty:'Nie ma jeszcze zakończonego tygodnia. Liczby z tygodnia pojawiają się w następny poniedziałek.',legalNav:'Informacje prawne',cWait:'Chwileczkę, trwa jeszcze sprawdzanie przeciw botom.',cTsFail:'Nie udało się załadować sprawdzania Cloudflare (może bloker). Bez niego formularz nie może wysłać.',agents:'Dla agentów AI i API',copyShown:'Nie udało się skopiować – zaznacz i skopiuj tutaj:',downloaded:'Obraz zapisano jako plik.',qrMissing:'Nie udało się utworzyć kodu QR.',pngMissing:'Nie udało się utworzyć pliku PNG.',cMailBad:'Sprawdź adres e-mail.',cLimit:'Za dużo wiadomości w tej chwili. Spróbuj później.',statsDown:'Liczby są teraz niedostępne.',choose:'Wybierz, czy dzieło mówi za ciebie.',makeOwn:'Utwórz własną',noData:'Ten link nie zawiera prawidłowej deklaracji.',resp:['bez kontroli','moje'],respH:'Mówi za mnie?',name:'Polski',colon:': ',
 ki:'AI',cats:['Pomysł','Źródła','Treść','Szlif'],hints:['temat, koncepcja, struktura','fakty, źródła, wzorce','właściwy tekst, obraz, kod lub dźwięk','korekta, styl, tłumaczenie'],lv:['samodzielnie','omówione z AI','razem z AI','przez AI'],subs:['tekst','obrazy','kod','dźwięk','tłumaczenie'],q:'Gdzie AI miała udział?',subH:'dokładniej, opcjonalnie:',
 yes:'Tak, mówi za mnie',partly:'Nie, przejęte bez kontroli',ok:'Mówi za mnie.',notOk:'Przejęte bez kontroli.',all:'Wszystko',none:'Stworzone bez AI.',
 nav:['Statystyka','Kontakt'],
 h1:'Ile jest w tym AI?',lead:'Podaj, w czym AI pomogła przy twoim dziele, i skopiuj to jako plakietkę, zdanie lub link. Deklaracja własna, nie dowód.',
 q3:'Czy dzieło mówi za ciebie?',
 copied:'Skopiowano.',fail:'Nie udało się skopiować ani zapisać obrazu.',
 checkHead:'Deklaracja osoby, która to opublikowała',subsH:'Szczegóły',zeigeT:'Deklaracja',checkNote:'Deklaracja własna; bez gwarancji.',
 
 sH:'Co podają inni',sample:'Przykładowe liczby, dopóki licznik nie działa.',live:n=>`${n} deklaracji z ostatnich dwunastu miesięcy, liczonych przy kopiowaniu, udostępnianiu lub zapisywaniu.`,asOf:t=>`Stan na ${t}.`,
 sUse:'Jak używane są deklaracje',sOut:'Użyto jako',sFiles:'Typy plików',outs:['Zdanie','Krótka forma','Link','Markdown','Trailer Git','Plakietka','QR','W pliku','Agenci (MCP)'],sWeeks:'Deklaracje na tydzień',sTop:'Najczęstsze deklaracje',
 sHow:'Jak liczymy',sHowT:'Liczymy tylko wtedy, gdy ktoś kopiuje, udostępnia lub zapisuje deklarację: poziom w każdym obszarze, szczegóły, czy dzieło mówi za daną osobę, język i formę, a przy plikach także typ pliku. Bez ciasteczek, bez adresu IP, tylko sumy tygodniowe. Tygodnie z mniej niż pięcioma deklaracjami nie wchodzą do sum; kombinacje pojawiają się dopiero od pięciu wskazań. Liczby można sfałszować; dają obraz, a nie pomiar. Bieżący tydzień pojawia się dopiero po jego zakończeniu.',
 cH:'Kontakt',cLead:'Pytania, błędy, tłumaczenia, pomysły: napisz do nas.',cName:'Imię',cMail:'E-mail',opt:'opcjonalnie',cMailH:'tylko jeśli chcesz odpowiedzi',cMsg:'Wiadomość',cSend:'Wyślij',cSent:'Dziękujemy, wiadomość dotarła.',cSending:'Wysyłanie …',cFail:'Nie udało się wysłać. Spróbuj później.',cOff:'Formularz kontaktowy wkrótce.',cEmpty:'Napisz wiadomość.',
 legalH:'Prywatność i nota prawna'}
};
const LANGS = Object.keys(T);
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// Darf der Browser nichts speichern, gilt der Wert wenigstens für diesen Besuch
const mem = {};
function store(k, v){
  if (v !== undefined){ mem[k] = v; try{ localStorage.setItem(k, v); }catch(e){} return null; }
  try{ const x = localStorage.getItem(k); if (x !== null) return x; }catch(e){}
  return k in mem ? mem[k] : null;
}

// Sprache: gespeichert, sonst Browser, sonst Englisch
const guess = (navigator.language || 'en').slice(0,2).toLowerCase();
let lang = LANGS.includes(store('kih-lang')) ? store('kih-lang') : LANGS.includes(guess) ? guess : 'en';
const listeners = [];
const L = () => T[lang];
// Farbschema: automatisch (folgt dem Gerät), hell oder dunkel; gespeichert, am <html> als data-theme
const THEMES = ['auto','light','dark'], THEME_ICON = ['sun-moon','sun','moon'];
let theme = Math.max(0, THEMES.indexOf(store('kih-theme')));
const applyTheme = () => { if (theme) document.documentElement.dataset.theme = THEMES[theme]; else delete document.documentElement.dataset.theme; };
applyTheme();

// Modell: {c:[Stufe 0–3 je Bereich], k: Bitmaske der Unterpunkte (5), p: spricht für mich 0|1, bei c0000 immer 1}
// Bereiche 0 Idee, 1 Recherche, 2 Inhalt, 3 Schliff. Unterpunkte nur für das, was die Plakette
// nicht zeigt: beim Inhalt Text/Bilder/Code/Ton, beim Schliff Übersetzung.
const SUB_CAT = [2,2,2,2, 3];
// Alles selbst (c0000): nichts von KI übernommen, also spricht es für einen (p1); die Frage entfällt
const clean = s => ({c:s.c.slice(), k:s.k & SUB_CAT.reduce((m,cat,i)=>s.c[cat] ? m | 1<<i : m, 0),
  p:s.c.every(v=>!v) ? 1 : s.p === 0 || s.p === 1 ? s.p : null});
// Gewählte Unterpunkte eines Bereichs, als Texte
const subsOf = (st, i, l) => SUB_CAT.map((cat,j)=>cat === i && st.k>>j&1 ? l.subs[j] : null).filter(Boolean);

function sentence(s, code = lang){
  const l = T[code], st = clean(s);
  const own = st.p === null ? '' : ' ' + (st.p ? l.ok : l.notOk);
  if (st.c.every(v=>!v)) return l.none + own;
  const klammer = subs => subs.length ? ' (' + subs.join(', ') + ')' : '';
  // Alle vier gleich: „Alles von KI (Text, Übersetzung).“
  if (st.c.every(v=>v === st.c[0])) return l.all + ' ' + l.lv[st.c[0]] + klammer([0,1,2,3].flatMap(i=>subsOf(st, i, l))) + '.' + own;
  // Sonst Bereiche mit derselben Stufe zusammen, die meiste KI zuerst (das will man zuerst wissen),
  // „selbst“ am Ende; Unterpunkte in Klammern am Bereich: „Inhalt (Text), Schliff: von KI; Idee: selbst.“
  const teile = [];
  for (const v of [3,2,1,0]){
    const bereiche = [0,1,2,3].filter(i=>st.c[i] === v).map(i=>l.cats[i] + klammer(subsOf(st, i, l)));
    if (bereiche.length) teile.push(bereiche.join(', ') + l.colon + l.lv[v]);
  }
  return teile.join('; ') + '.' + own;
}
// Kurzform: die Formen der Plakette als Unicode-Zeichen mit Stufe, dazu „meins“/„ungeprüft“ (ohne Unterpunkte).
// Für Menschen, wo der Satz zu lang ist; ohne Unicode nimmt man den Code.
const SHORT = ['■', '▲', '◆', '●'];   // Quadrat Idee, Dreieck Recherche, Raute Inhalt, Kreis Schliff (FORM)
function short(s, code = lang){
  const l = T[code], st = clean(s);
  return `${l.ki} ${st.c.map((v, i) => SHORT[i] + v).join(' ')}` + (st.p === null ? '' : ` · ${l.resp[st.p]}`);
}
// Link: #v1-a<vier Ziffern>-d<hex>-m<0|1> (a areas, d details, m mine); der Lesende sieht ihn in seiner Sprache
const encode = s => { const t = clean(s); return `v1-a${t.c.join('')}-d${t.k.toString(16)}-m${t.p}`; };
function decode(h){
  const r = /^#?v1-a([0-3]{4})-d([0-9a-fA-F]{1,2})-m([01])$/.exec(h || '');  // Hex auch groß: Agenten schreiben es mal so
  return r ? clean({c:[...r[1]].map(Number), k:parseInt(r[2],16)&31, p:+r[3]}) : null;
}
// Rückrichtung: eine Angabe in irgendeiner Form lesen, wie kern.lesen in server/kern.py (kern-bauen.py
// vergleicht beide an allen Sätzen und Kurzformen). Code (auch in Link, Meta-Tag, Trailer), Satz
// (Tabelle aller Sätze aller Sprachen, beim ersten Aufruf gebaut), Kurzform (Stufen und meins; der
// Code nur, wenn Inhalt und Schliff 0 sind, sonst fehlen die Unterpunkte). Gibt {form, st, stufen,
// p, lang} oder null; st ist null, wenn der Code nicht feststeht.
const CODE_IM_TEXT = /(?<![0-9a-z])v1-a[0-3]{4}-d[0-9a-f]{1,2}-m[01](?![0-9a-z])/i;
// Leerraum vereinheitlichen (Kopieren macht aus dem geschützten Leerzeichen oft ein normales), ’ wie '
const rein = t => t.split(/\s+/).filter(Boolean).join(' ').replace(/\u2019/g, "'");
function* angaben(){   // alle kanonischen Angaben, Reihenfolge wie kern.angaben()
  for (let n = 0; n < 256; n++){
    const c = [n >> 6 & 3, n >> 4 & 3, n >> 2 & 3, n & 3], maske = SUB_CAT.reduce((m, cat, j) => c[cat] ? m | 1 << j : m, 0);
    for (let k = 0; k < 32; k++) if (!(k & ~maske)) for (const p of c.some(v => v) ? [0, 1] : [1]) yield {c, k, p};
  }
}
const SAETZE = {};   // je Sprache: Satz → Angabe, erst gebaut, wenn ein Text auf ihren Schlusssatz endet
const reEsc = t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
function lesen(text){
  const m = CODE_IM_TEXT.exec(text);
  if (m){ const st = decode(m[0].toLowerCase()); return {form: 'code', st, stufen: st.c, p: st.p, lang: null}; }
  let r = rein(text);
  if (r.toLowerCase().startsWith('machart:')) r = r.slice('machart:'.length).trim();
  // Erst die Kurzform (billig); Sätze enthalten keine Formen, die Reihenfolge ändert nichts (kern-bauen prüft das)
  for (const l of Object.keys(T)){
    const w = T[l], k = new RegExp(reEsc(w.ki) + SHORT.map(f => ' ' + f + '([0-3])').join('') +
      ' · (' + w.resp.map(reEsc).join('|') + ')(?![\\p{L}\\p{N}_])', 'u').exec(r);   // Satzzeichen danach erlaubt
    if (k){
      const stufen = [1, 2, 3, 4].map(i => +k[i]), p = stufen.some(v => v) ? w.resp.indexOf(k[5]) : 1;
      return {form: 'short', st: stufen[2] || stufen[3] ? null : clean({c: stufen, k: 0, p}), stufen, p, lang: l};
    }
  }
  // Satz: nur die Sprachen, auf deren Schlusssatz der Text endet (je ~11 000 Sätze statt aller 87 800)
  for (const l of Object.keys(T)){
    if (!r.endsWith(rein(T[l].ok)) && !r.endsWith(rein(T[l].notOk))) continue;
    if (!SAETZE[l]){ SAETZE[l] = new Map(); for (const st of angaben()) SAETZE[l].set(rein(sentence(st, l)), clean(st)); }
    const st = SAETZE[l].get(r);
    if (st) return {form: 'sentence', st, stufen: st.c, p: st.p, lang: l};
  }
  return null;
}
// Feld eines Plakettenlinks (?f=0 … ?f=5 vor dem #, gehört nicht zum Code), sonst null
const fieldOf = h => { const r = /[?&]f=([0-5])(?=[&#]|$)/.exec(h || ''); return r ? +r[1] : null; };
// Link auf Feld i: ?f=i vor das # setzen
const fieldLink = (href, i) => href.replace('#', `?f=${i}#`);

// Formen je Bereich, Grundfarben je Stufe (weiß = selbst … kräftig = von KI)
const PAL = [
  ['#ffffff','#ffb3c4','#ff4f7a','#e0002b'],   // Idee: rot, Quadrat
  ['#ffffff','#ffe14d','#ffa600','#f25500'],   // Recherche: gelb bis orange, Dreieck
  ['#ffffff','#94f5b8','#1ed96a','#00873a'],   // Inhalt: grün, Raute
  ['#ffffff','#b8c8ff','#5c7cff','#1433ff']    // Schliff: blau, Kreis
];
const STROKE = ['#a3001f','#a83a00','#00602a','#0a1fa8'];
// Form je Bereich: Farbe und Form bleiben die Paare nach Kandinsky (Quadrat rot, Dreieck gelb,
// Raute grün, Kreis blau); die Bereiche Idee → Schliff laufen so im Regenbogen von Rot nach Blau.
const FORM = [2, 1, 3, 0];  // Nummer der Form in shapePath: 0 Kreis, 1 Dreieck, 2 Quadrat, 3 Raute
// Form je Bereich. Stufe = Füllstand von unten (leer, ⅓, ⅔, voll) in der Bereichsfarbe, dazu die Zahl 0–3.
function shapePath(i, x, y, s){
  if (i === 0) return {d:`M${x-s*0.92} ${y}a${s*0.92} ${s*0.92} 0 1 0 ${s*1.84} 0a${s*0.92} ${s*0.92} 0 1 0 ${-s*1.84} 0Z`, top:y-s*0.92, bot:y+s*0.92, ny:y};
  if (i === 1) return {d:`M${x} ${y-s}L${x+s*1.08} ${y+s*0.8}L${x-s*1.08} ${y+s*0.8}Z`, top:y-s, bot:y+s*0.8, ny:y+s*0.12};  // ny: Schwerpunkt (0.2) sass optisch zu tief, 0.12 mit Betreiber 2026-12-18
  if (i === 2) return {d:`M${x-s*0.82} ${y-s*0.82}h${s*1.64}v${s*1.64}h${-s*1.64}Z`, top:y-s*0.82, bot:y+s*0.82, ny:y};
  return {d:`M${x} ${y-s*1.08}L${x+s*1.08} ${y}L${x} ${y+s*1.08}L${x-s*1.08} ${y}Z`, top:y-s*1.08, bot:y+s*1.08, ny:y};
}
function shape(i, x, y, lv, s = 12){
  // Feste ID aus der Geometrie: gleiche Form, gleiche Bytes (Server-Plakette, Prüfsummen). Zwei gleiche
  // Formen auf einer Seite teilen sich die ID, beschneiden aber auch genau gleich.
  const g = shapePath(FORM[i], x, y, s), id = `mc-${i}-${x}-${y}-${s}`;
  const hgt = (g.bot - g.top) * lv / 3, sw = (s/8).toFixed(2);
  const fill = lv ? `<clipPath id="${id}"><path d="${g.d}"/></clipPath><rect x="${x-s*1.2}" y="${(g.bot-hgt).toFixed(2)}" width="${s*2.4}" height="${hgt.toFixed(2)}" fill="${PAL[i][3]}" clip-path="url(#${id})"/>` : '';
  const num = textPath(String(lv), x, g.ny + s*0.36, s*0.95, 700, {halo: s/4});
  return `<path d="${g.d}" fill="#fff"/>${fill}<path d="${g.d}" fill="none" stroke="${STROKE[i]}" stroke-width="${sw}" stroke-linejoin="round"/>${num}`;
}
const shapeIcon = (i, lv) => `<svg class="ball" viewBox="0 0 28 28" aria-hidden="true">${shape(i, 14, 14, lv, 11)}</svg>`;

// Text der Plakette als Pfad: Umrisse aus Atkinson Hyperlegible Next (web/schrift.js, gebaut von
// werkzeuge/schrift-bauen.py). Keine Schrift des Rechners: die Plakette sieht überall gleich aus und
// ihre PNG-Datei hat auf jedem Rechner dieselben Pixel. Mittig um x, Grundlinie y, size wie font-size;
// breiter als max wird nur waagerecht gestaucht (wie textLength mit spacingAndGlyphs). Die Punkte
// bleiben kleine ganze Zahlen in Schrifteinheiten, eine Matrix setzt sie an ihren Platz (hält das SVG klein).
// halo: weißer Rand dieser Breite um die Zeichen (Ziffern auf der Füllung).
const zahl = (v, n = 2) => String(+v.toFixed(n));
function textPath(t, x, y, size, weight, {fill = '#000', halo = 0, max = Infinity} = {}){
  const F = window.MACHART_SCHRIFT, W = F && F.w[weight];
  if (!W) throw new Error('web/schrift.js fehlt oder ohne Schnitt ' + weight);
  const z = [...t], vor = [];
  let breite = 0;
  z.forEach((c, i) => {
    if (!W.g[c]) throw new Error(`Zeichen ${c} fehlt in web/schrift.js (${weight}): werkzeuge/schrift-bauen.py`);
    vor.push(breite); breite += W.g[c][0] + (W.k[c + (z[i + 1] || '')] || 0);
  });
  const s = size / F.upm, sx = Math.min(1, max / (breite * s));
  // Jeder Umriss beginnt mit dem einzigen absoluten Punkt (M x y): ihn um den Vorschub verschieben
  const d = z.map((c, i) => W.g[c][1].replace(/^M(-?\d+)/, (_, a) => 'M' + (+a + vor[i]))).join('');
  const rand = halo ? ` stroke="#fff" stroke-width="${zahl(halo / s, 1)}" paint-order="stroke" stroke-linejoin="round"` : '';
  return `<path transform="matrix(${zahl(s * sx, 5)} 0 0 ${zahl(-s, 5)} ${zahl(x - breite * s * sx / 2)} ${zahl(y)})" fill="${fill}"${rand} d="${d}"/>`;
}

// Symbole aus Lucide (ISC-Lizenz, siehe vendor/LICENSE-lucide), Strichzeichnungen auf 24 × 24
const LUCIDE = {
  'user': '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2" /> <circle cx="12" cy="7" r="4" />',
  'bot': '<path d="M12 8V4H8" /> <rect width="16" height="12" x="4" y="8" rx="2" /> <path d="M2 14h2" /> <path d="M20 14h2" /> <path d="M15 13v2" /> <path d="M9 13v2" />',
  'brain': '<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z" /> <path d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z" /> <path d="M15 13a4.5 4.5 0 0 1-3-4 4.5 4.5 0 0 1-3 4" /> <path d="M17.599 6.5a3 3 0 0 0 .399-1.375" /> <path d="M6.003 5.125A3 3 0 0 0 6.401 6.5" /> <path d="M3.477 10.896a4 4 0 0 1 .585-.396" /> <path d="M19.938 10.5a4 4 0 0 1 .585.396" /> <path d="M6 18a4 4 0 0 1-1.967-.516" /> <path d="M19.967 17.484A4 4 0 0 1 18 18" />',
  'sun': '<circle cx="12" cy="12" r="4" /> <path d="M12 2v2" /> <path d="M12 20v2" /> <path d="m4.93 4.93 1.41 1.41" /> <path d="m17.66 17.66 1.41 1.41" /> <path d="M2 12h2" /> <path d="M20 12h2" /> <path d="m6.34 17.66-1.41 1.41" /> <path d="m19.07 4.93-1.41 1.41" />',
  'moon': '<path d="M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401" />',
  'sun-moon': '<path d="M12 2v2" /> <path d="M14.837 16.385a6 6 0 1 1-7.223-7.222c.624-.147.97.66.715 1.248a4 4 0 0 0 5.26 5.259c.589-.255 1.396.09 1.248.715" /> <path d="M16 12a4 4 0 0 0-4-4" /> <path d="m19 5-1.256 1.256" /> <path d="M20 12h2" />',
  'brain-circuit': '<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z" /> <path d="M9 13a4.5 4.5 0 0 0 3-4" /> <path d="M6.003 5.125A3 3 0 0 0 6.401 6.5" /> <path d="M3.477 10.896a4 4 0 0 1 .585-.396" /> <path d="M6 18a4 4 0 0 1-1.967-.516" /> <path d="M12 13h4" /> <path d="M12 18h6a2 2 0 0 1 2 2v1" /> <path d="M12 8h8" /> <path d="M16 8V5a2 2 0 0 1 2-2" /> <circle cx="16" cy="13" r=".5" /> <circle cx="18" cy="3" r=".5" /> <circle cx="20" cy="21" r=".5" /> <circle cx="20" cy="8" r=".5" />'
};
// Paar für „spricht für mich“: Mensch = meins, Maschine = ungeprüft, grauer Mensch mit ? = noch nicht gewählt.
// 'robot': Person / Roboter, 'brain': Gehirn / Gehirn mit Schaltkreis
let PAIR = 'robot';
const PAIRS = {robot: ['user','bot'], brain: ['brain','brain-circuit']};
function lucide(name, x, y, size, ink){
  return `<svg aria-hidden="true" x="${(x-size/2).toFixed(2)}" y="${(y-size/2).toFixed(2)}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="${ink}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" overflow="visible">${LUCIDE[name]}</svg>`;
}
function respMark(x, y, p, s = 11, ink = '#000'){
  const [human, machine] = PAIRS[PAIR], size = s*2.1;
  if (p === 1) return lucide(human, x, y, size, ink);
  if (p === 0) return lucide(machine, x, y, size, ink);
  return lucide(human, x, y, size, '#bbb') + textPath('?', x, y + s*1.25, s*0.75, 700, {fill: '#888'});
}
const respIcon = p => `<svg class="ball" viewBox="0 0 28 28" aria-hidden="true">${respMark(14,14,p,11,'currentColor')}</svg>`;

// Plakette: Profil-Leiste. Rahmen, links das Kürzel, dann vier Formen mit Namen, rechts „spricht für mich“ (meins/ungeprüft).
function badge(s, code = lang, opt = {}){
  const l = T[code], st = clean(s);
  // Sechs Felder: Kürzel, vier Bereiche, „spricht für mich“. Das Kürzel braucht wenig Platz, das fette
  // letzte Feld mehr (sonst klebt sie am Strich). Feste Größe 404 × 62 in jeder Sprache;
  // zu lange Beschriftungen werden gestaucht.
  const CW = [58, 66, 66, 66, 66, 74], PAD = [3, 3, 3, 3, 3, 6], m = 4, h = 62;
  const x0 = i => m + CW.slice(0, i).reduce((a, b) => a + b, 0), w = x0(6) + m, cx = i => x0(i) + CW[i]/2;
  const lc = t => t.toLocaleLowerCase(code);
  const label = (t0, i, bold) => textPath(lc(t0), cx(i), 52, 12, bold ? 600 : 400, {max: CW[i] - PAD[i]*2});
  // Jedes Feld: Tooltip (<title>); mit opt.href zusätzlich ein eigener Link mit Ansage für Screenreader und Fokusrahmen
  const all = sentence(st, code);   // trägt die Unterpunkte selbst (in Klammern am Bereich)
  // Name je Feld beginnt mit dem sichtbaren Wort (WCAG 2.5.3: Sprachsteuerung sagt, was sie sieht);
  // die Ziffern in Formen und Skala sind aria-hidden, sie stehen im Namen als „(n/3)“
  const say = [(opt.href ? l.ki + l.colon : '') + all, ...l.cats.map((c,i)=>c + l.colon + l.lv[st.c[i]] + ' (' + st.c[i] + '/3)'),
    st.p === null ? l.respH : l.resp[st.p] + l.colon + (st.p ? l.ok : l.notOk)];
  // Streifen eines Felds über die ganze Höhe, von Feldgrenze zu Feldgrenze; an den Enden der Plakette
  // gerundet wie der Rahmen (Mitte der Rundung bei 6.75), sonst eckig. t = Abstand vom Rand oben, unten, außen.
  const pill = (i, t) => {
    const r = 6.75 - t, a = i ? x0(i) : t, b = i < 5 ? x0(i + 1) : w - t, ar = (x, y) => `A${r} ${r} 0 0 ${+(i > 0)} ${x} ${y}`;
    if (i === 0) return `M${b} ${t}H${a + r}${ar(a, t + r)}V${h - t - r}${ar(a + r, h - t)}H${b}z`;
    if (i === 5) return `M${a} ${t}H${b - r}${ar(b, t + r)}V${h - t - r}${ar(b - r, h - t)}H${a}z`;
    return `M${a} ${t}H${b}V${h - t}H${a}z`;
  };
  // .hit: der Streifen innen am Rahmen, Hover tönt ihn. .ring (nur mit Links): der Fokusrahmen, 6 breit,
  // in derselben Form; er ragt 1 über die Plakette hinaus (overflow:visible), sonst schimmert an den
  // Ecken die Kantenglättung des schwarzen Rahmens durch
  const field = (i, body) => {
    const inner = `<title>${esc(say[i])}</title><path class="hit" d="${pill(i, 1.5)}" fill="${i ? '#000' : '#fff'}" fill-opacity="0"/>` + body;
    return opt.href ? `<a href="${esc(fieldLink(opt.href, i))}" aria-label="${esc(say[i])}">${inner}<path class="ring" d="${pill(i, 2)}" fill="none"/></a>` : `<g>${inner}</g>`;
  };
  // Feld „KI“ ist die Legende, keine Angabe: schwarz, alles darin invertiert. Oben das Symbol (die Skala,
  // vier Kästchen von leer = 0 bis voll = 3, die Enden im Kästchen selbst), unten die Beschriftung, fett wie „meins“
  const ramp = [0,1,2,3].map(v=>{ const x = x0(0) + 6 + v*12, y = 16, hh = 16*v/3;
    return `<rect x="${x}" y="${y}" width="10" height="16" fill="#000" stroke="#fff" stroke-width="1"/>` + (v ? `<rect x="${x}" y="${(y+16-hh).toFixed(2)}" width="10" height="${hh.toFixed(2)}" fill="#fff"/>` : '')
      + ((v === 0 || v === 3) ? textPath(String(v), x + 5, y + 11.6, 10, 700, {fill: v ? '#000' : '#fff'}) : ''); }).join('');
  const cells = field(0, ramp + textPath(l.ki, cx(0), 52, 12, 600, {fill: '#fff'})) + l.cats.map((c,i)=>field(i+1, shape(i, cx(i+1), 24, st.c[i]) + label(c, i+1))).join('')+
    field(5, respMark(cx(5), 24, st.p, 13) + label(st.p === null ? '?' : l.resp[st.p], 5, true));
  // Mit Links trägt Feld 0 („KI: …“) den ganzen Satz; die Gruppe heißt nur Machart, sonst hörte man ihn zweimal
  const role = opt.href ? `role="group" aria-label="Machart"` : `role="img" aria-label="${esc(all)}"`;
  return `<svg xmlns="http://www.w3.org/2000/svg" class="machart-plakette" lang="${code}" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" ${role}>`+
    `<title>${esc(all)}</title><desc>${esc(all)}</desc>`+
    (opt.href ? `<style>.machart-plakette{overflow:visible}.machart-plakette a:hover .hit{fill-opacity:.06}.machart-plakette a:focus-visible .ring{stroke:#eeff00;stroke-width:6}.machart-plakette a:focus-visible{outline:none}</style>` : '')+
    `<rect x=".75" y=".75" width="${w-1.5}" height="${h-1.5}" rx="6" fill="#fff" stroke="#000" stroke-width="1.5"/>`+
    // Trennstrich vor „spricht für mich“, gestrichelt wie der Summenstrich auf einem Bon; Feld „KI“ schwarz hinterlegt,
    // 1.5 vom Rahmen abgerückt: der weiße Saum begrenzt es auch auf dunklem Grund
    `<path d="M${x0(5)} 8V${h-8}" stroke="#000" stroke-width="1.5" stroke-dasharray="4 3"/><path d="${pill(0, 3)}" fill="#000"/>`+cells+'</svg>';
}

// Logo: ein Etikett wie im T-Shirt (dort steht, woraus etwas gemacht ist), darauf der
// Roboter aus der Plakette (Lucide „bot“), gefüllt in einer der vier Bereichsfarben.
// Je Aufruf zufällig eine; es gibt genau vier Logos. web/favicon.svg ist logo(0).
function logo(i){
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'+
    '<path d="M6 3h20v24a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2z" fill="#fff" stroke="#111" stroke-width="1.8" stroke-linejoin="round"/>'+
    '<path d="M8 6.5h16" stroke="#111" stroke-width="1" stroke-dasharray="1.6 1.2"/>'+
    '<g transform="translate(8.5 9.5) scale(.625)" fill="none" stroke="#111" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">'+
    `<path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2" fill="${PAL[i][3]}"/><path d="M2 14h2"/><path d="M20 14h2"/>`+
    '<path d="M15 13v2" stroke="#fff"/><path d="M9 13v2" stroke="#fff"/></g></svg>';
}
// Knopf fürs Farbschema: zeigt das gewählte, ein Klick schaltet weiter (automatisch → hell → dunkel)
function themeBtn(){
  const b = $('themeBtn'), l = L();
  b.innerHTML = `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${LUCIDE[THEME_ICON[theme]]}</svg>`;
  b.title = l.themeH + l.colon + l.theme[theme];
  b.setAttribute('aria-label', b.title);
}
// Kopf mit Logo, Menü, Farbschema und Sprache
function header(){
  const page = document.body.dataset.page, pages = ['statistik.html','kontakt.html','rechtliches.html'];
  const farbe = Math.floor(Math.random() * 4), icon = document.querySelector('link[rel="icon"]');
  if (icon) icon.href = 'data:image/svg+xml,' + encodeURIComponent(logo(farbe));  // Tab zeigt dasselbe Logo
  $('top').innerHTML = `<a class="logo" href="index.html"><span class="marke" aria-hidden="true">${logo(farbe)}</span><span>Machart</span></a>`+
    `<nav>${pages.map((p,i)=>`<a href="${p}" id="nav${i}"${p===page?' aria-current="page"':''}></a>`).join('')}</nav>`+
    `<div class="einst"><button type="button" id="themeBtn"></button><span class="sr" role="status" id="themeSay"></span>`+
    `<select id="langSel" aria-label="Sprache / Language">${LANGS.map(k=>`<option value="${k}" lang="${k}">${esc(T[k].name)}</option>`).join('')}</select></div>`;
  $('themeBtn').addEventListener('click', ()=>{
    theme = (theme + 1) % THEMES.length;
    store('kih-theme', THEMES[theme]);
    applyTheme(); themeBtn();
    $('themeSay').textContent = L().theme[theme];  // VoiceOver liest das geänderte aria-label nicht immer vor
  });
  const sel = $('langSel');
  sel.value = lang;
  sel.addEventListener('change', e=>setLang(e.target.value));
}
// Texte mit data-t="schlüssel" füllen
function fill(){
  const l = L();
  document.documentElement.lang = lang;
  // Jede Seite ein eigener Titel (WCAG 2.4.2); die Startseite heißt nur „Machart“
  const titel = {'statistik.html': l.nav[0], 'kontakt.html': l.nav[1], 'rechtliches.html': l.legalNav, 'spec.html': l.agents, 'zeige.html': l.zeigeT}[document.body.dataset.page];
  document.title = titel ? 'Machart · ' + titel : 'Machart';
  [...l.nav, l.legalNav].forEach((t,i)=>$('nav'+i).textContent = t);
  themeBtn(); $('themeSay').textContent = '';  // alte Ansage nicht in der alten Sprache stehen lassen
  document.querySelectorAll('[data-t]').forEach(e=>{ const v = l[e.dataset.t]; if (typeof v === 'string') e.textContent = v; });
  // Rechtstexte gibt es auf Deutsch und Englisch: wer eine andere Sprache wählt, liest Englisch
  // lang am Block: sonst läse ein Screenreader den englischen Text mit französischer Stimme (WCAG 3.1.2)
  document.querySelectorAll('[data-lang]').forEach(e => { e.hidden = e.dataset.lang !== (lang === 'de' ? 'de' : 'en'); e.lang = e.dataset.lang; });
  // Absätze, die nur mit laufendem Zähler bzw. Formular stimmen
  const an = {stats: !!CFG.STATS_URL, contact: !!(CFG.CONTACT_URL && CFG.TURNSTILE_SITEKEY)};
  document.querySelectorAll('[data-needs]').forEach(e => e.hidden = !an[e.dataset.needs]);
  document.querySelectorAll('[data-off]').forEach(e => e.hidden = an[e.dataset.off]);
}
function setLang(code){ lang = code; store('kih-lang', code); fill(); listeners.forEach(f=>f(code)); }

// Link zur Erklärungsseite: eigene Domain aus CFG, sonst der Ordner der aktuellen Seite
const showUrl = s => (CFG.SITE || location.origin + location.pathname.replace(/[^/]*$/, '')) + 'zeige.html#' + encode(s);
window.KIH = {T, showUrl, CFG, $, esc, store, L, lang: () => lang, onLang: f => listeners.push(f),
  SUB_CAT, subsOf, clean, sentence, short, lesen, encode, decode, fieldOf, shapeIcon, respIcon, respMark, setPair: k => { PAIR = k; }, badge};

// app.js steht am Ende von <body>; der Kopf ist also schon da.
header(); fill();
})();
