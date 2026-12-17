// Gemeinsamer Teil aller Seiten: Einstellungen, Übersetzungen, Kopf, Plaketten.
(function(){

// Einstellungen für den eigenen Betrieb
const CFG = {
  SITE: 'https://machart.example.org/',     // Ziel von Link und QR-Code; leer = Ordner der aktuellen Seite
  STATS_URL: '/zaehle',                   // leer = nichts senden
  STATS_JSON: '/stats.json',             // leer = Beispielzahlen
  WEEKS_JSON: '/wochen.json',
  CONTACT_URL: '/kontakt',               // leer = Formular ausgeblendet
  // Öffentlicher Turnstile-Schlüssel des eigenen Widgets für machart.example.org (leer = Formular ausgeblendet)
  TURNSTILE_SITEKEY: '0x4AAAAAAG0vMdUrzd9Am1-3'
};

// Übersetzungen. de und en geprüft; die übrigen sollten Muttersprachler gegenlesen.
const T = {
de:{sEmpty:'Noch keine abgeschlossene Woche. Die Zahlen einer Woche erscheinen am Montag danach.',legalNav:'Rechtliches',cWait:'Einen Moment, die Prüfung gegen Bots läuft noch.',cTsFail:'Die Bot-Prüfung von Cloudflare ließ sich nicht laden (vielleicht ein Blocker). Ohne sie kann das Formular nicht senden.',arch:'Archiv',cpQrA:'QR-Code als Bild kopieren',allLevels:'Alle Stufen der Plakette',plLead:'Form und Farbe zeigen den Bereich, Füllstand und Zahl 0–3, wie viel KI beteiligt war.',plEx:'Beispiele',modesLabel:'Darstellung',copyShown:'Kopieren ging nicht – hier zum Markieren und Kopieren:',downloaded:'Bild als Datei gespeichert.',qrMissing:'Der QR-Code konnte nicht erzeugt werden.',cMailBad:'Bitte prüf die E-Mail-Adresse.',cLimit:'Heute sind schon sehr viele Nachrichten eingegangen. Bitte morgen noch einmal.',statsDown:'Die Zahlen sind gerade nicht abrufbar.',choose:'Bitte wähle noch, ob der Inhalt deine eigene Sicht wiedergibt.',makeOwn:'Eigene Angabe erstellen',noData:'Dieser Link enthält keine gültige Angabe.',cpE:'Einbettcode kopieren',asText:'Als Text',resp:['ungeprüft','meine sicht'],respH:'Eigene Sicht',name:'Deutsch',logo:'Machart',colon:': ',
 ki:'KI',cats:['Idee','Recherche','Inhalt','Schliff'],hints:['Thema, Konzept, Aufbau','Fakten, Quellen, Vorlagen','der Text, das Bild, der Code oder der Ton selbst','Korrektur, Stil, Übersetzung'],lv:['selbst','mit KI besprochen','gemeinsam mit KI','von KI'],subs:['Text','Bilder','Code','Ton','Übersetzung'],q:'Wobei hat KI mitgewirkt?',qh:'je Bereich eine Stufe',subH:'genauer, freiwillig:',legend:'So liest man die Plakette',legendT:'Jede Form ist ein Bereich. Je voller die Form, desto mehr hat KI beigetragen: 0 leer = ohne KI, 3 voll = von KI.',
 yes:'Ja, so sehe ich das',partly:'Nicht durchgesehen',ok:'Gibt meine eigene Sicht wieder.',notOk:'Nicht von mir durchgesehen.',none:'Ohne KI erstellt.',
 nav:['Generator','Statistik','Kontakt'],modes:['Auto','Hell','Dunkel'],
 h1:'Wie viel KI steckt drin?',lead:'Antippen, kopieren, fertig. Der Hinweis ist eine Selbstauskunft: Er sagt, was du angibst, nicht was nachweisbar ist.',
 q3:'Gibt der Inhalt deine eigene Sicht wieder?',
 out:'Dein Hinweis',cpS:'Satz kopieren',cpL:'Link kopieren',badgeH:'Plakette',cpI:'Bild kopieren',copied:'Kopiert.',fail:'Kopieren ging nicht. Bitte markieren und kopieren.',
 checkHead:'Angabe der Person, die das veröffentlicht hat',checkNote:'Eine Selbstauskunft, nicht überprüft.',
 countShort:'Beim Kopieren zählt die Seite anonym deine Auswahl.',noCount:'Bei mir nicht mitzählen',
 sH:'Was andere angeben',sample:'Beispielzahlen, bis der Zähler läuft.',live:n=>`${n} Hinweise der letzten zwölf Monate, gezählt beim Kopieren.`,
 sOut:'Kopiert wurde',outs:['Satz','Link','Plakette','QR'],sWeeks:'Hinweise je Woche',sTop:'Häufigste Angaben',csv:'Als CSV kopieren',
 sHow:'So wird gezählt',sHowT:'Gezählt wird nur, wenn jemand einen Hinweis kopiert: die Stufe je Bereich, die Unterpunkte, eigene Sicht, Sprache und was kopiert wurde. Kein Cookie, keine IP-Adresse, nur Wochensummen. Kombinationen erscheinen erst ab fünf Nennungen. Die Zahlen lassen sich fälschen; sie sind ein Stimmungsbild, keine Messung. Die laufende Woche erscheint erst nach ihrem Ende.',
 cH:'Kontakt',cLead:'Fragen, Fehler, Übersetzungen, Ideen: Schreib uns.',cName:'Name',cMail:'E-Mail',opt:'freiwillig',cMailH:'nur wenn du eine Antwort möchtest',cMsg:'Nachricht',cSend:'Senden',cSent:'Danke, deine Nachricht ist angekommen.',cFail:'Senden ging nicht. Bitte später noch einmal.',cOff:'Das Kontaktformular folgt in Kürze.',cEmpty:'Bitte schreib eine Nachricht.',
 legalH:'Datenschutz und Impressum'},
en:{sEmpty:'No completed week yet. A week’s figures appear on the following Monday.',legalNav:'Legal',cWait:'One moment, the bot check is still running.',cTsFail:'The Cloudflare bot check could not load (perhaps a blocker). Without it the form cannot send.',arch:'Archive',cpQrA:'Copy QR code as image',allLevels:'All levels of the badge',plLead:'Shape and colour show the area; fill and the number 0–3 show how much AI was involved.',plEx:'Examples',modesLabel:'Appearance',copyShown:'Copying failed – select and copy here:',downloaded:'Image saved as a file.',qrMissing:'The QR code could not be created.',cMailBad:'Please check the email address.',cLimit:'We have received a lot of messages today. Please try again tomorrow.',statsDown:'The figures are not available right now.',choose:'Please choose whether the content reflects your own view.',makeOwn:'Create your own',noData:'This link contains no valid statement.',cpE:'Copy embed code',asText:'As text',resp:['unchecked','my view'],respH:'Own view',name:'English',logo:'Machart',colon:': ',
 ki:'AI',cats:['Idea','Research','Content','Polish'],hints:['topic, concept, structure','facts, sources, references','the text, image, code or audio itself','proofreading, style, translation'],lv:['myself','discussed with AI','together with AI','by AI'],subs:['text','images','code','audio','translation'],q:'Where did AI play a part?',qh:'one level per area',subH:'more precisely, optional:',legend:'How to read the badge',legendT:'Each shape is an area. The fuller the shape, the more AI contributed: 0 empty = no AI, 3 full = by AI.',
 yes:'Yes, that is my view',partly:'Not reviewed',ok:'Reflects my own view.',notOk:'Not reviewed by me.',none:'Made without AI.',
 nav:['Generator','Statistics','Contact'],modes:['Auto','Light','Dark'],
 h1:'How much AI is in it?',lead:'Tap, copy, done. The note is a self-declaration: it says what you state, not what can be proven.',
 q3:'Does the content reflect your own view?',
 out:'Your note',cpS:'Copy sentence',cpL:'Copy link',badgeH:'Badge',cpI:'Copy image',copied:'Copied.',fail:'Copying failed. Please select and copy.',
 checkHead:'Statement by the person who published this',checkNote:'Self-declared, not verified.',
 countShort:'When you copy, the page anonymously counts your choices.',noCount:'Don’t count me',
 sH:'What others state',sample:'Sample figures until the counter runs.',live:n=>`${n} notes in the last twelve months, counted when copied.`,
 sOut:'Copied',outs:['Sentence','Link','Badge','QR'],sWeeks:'Notes per week',sTop:'Most common statements',csv:'Copy as CSV',
 sHow:'How we count',sHowT:'We count only when someone copies a note: the level per area, the details, own view, language and what was copied. No cookie, no IP address, weekly totals only. Combinations appear only once named five times. The figures can be faked; they are a rough picture, not a measurement. The current week only appears once it has ended.',
 cH:'Contact',cLead:'Questions, bugs, translations, ideas: write to us.',cName:'Name',cMail:'Email',opt:'optional',cMailH:'only if you want a reply',cMsg:'Message',cSend:'Send',cSent:'Thank you, your message has arrived.',cFail:'Sending failed. Please try again later.',cOff:'The contact form is coming soon.',cEmpty:'Please write a message.',
 legalH:'Privacy and legal notice'},
fr:{sEmpty:'Pas encore de semaine terminée. Les chiffres d’une semaine apparaissent le lundi suivant.',legalNav:'Mentions légales',cWait:'Un instant, la vérification anti-robots est en cours.',cTsFail:'La vérification anti-robots de Cloudflare n’a pas pu se charger (peut-être un bloqueur). Sans elle, le formulaire ne peut pas envoyer.',arch:'Archives',cpQrA:'Copier le code QR comme image',allLevels:'Tous les niveaux du badge',plLead:'La forme et la couleur indiquent le domaine ; le remplissage et le chiffre 0–3, la part de l’IA.',plEx:'Exemples',modesLabel:'Affichage',copyShown:'La copie a échoué – sélectionnez et copiez ici :',downloaded:'Image enregistrée comme fichier.',qrMissing:'Le code QR n’a pas pu être créé.',cMailBad:'Veuillez vérifier l’adresse e-mail.',cLimit:'Nous avons déjà reçu beaucoup de messages aujourd’hui. Réessayez demain.',statsDown:'Les chiffres ne sont pas disponibles pour le moment.',choose:'Veuillez indiquer si le contenu reflète votre propre avis.',makeOwn:'Créer la vôtre',noData:'Ce lien ne contient pas de déclaration valide.',cpE:'Copier le code',asText:'En texte',resp:['non vérifié','mon avis'],respH:'Avis personnel',name:'Français',logo:'Machart',colon:' : ',
 ki:'IA',cats:['Idée','Recherche','Contenu','Finition'],hints:['sujet, concept, plan','faits, sources, modèles','le texte, l’image, le code ou le son eux-mêmes','relecture, style, traduction'],lv:['moi-même','discuté avec l’IA','avec l’IA','par l’IA'],subs:['texte','images','code','son','traduction'],q:'Où l’IA a-t-elle contribué ?',qh:'un niveau par domaine',subH:'plus précisément, facultatif :',legend:'Comment lire le badge',legendT:'Chaque forme est un domaine. Plus la forme est remplie, plus l’IA a contribué : 0 vide = sans IA, 3 plein = par l’IA.',
 yes:'Oui, c’est mon avis',partly:'Pas relu',ok:'Reflète mon propre avis.',notOk:'Pas relu par moi.',none:'Réalisé sans IA.',
 nav:['Générateur','Statistiques','Contact'],modes:['Auto','Clair','Sombre'],
 h1:'Combien d’IA y a-t-il dedans ?',lead:'Cliquer, copier, c’est fait. La mention est une auto-déclaration : elle dit ce que vous indiquez, pas ce qui est prouvé.',
 q3:'Le contenu reflète-t-il votre propre avis ?',
 out:'Votre mention',cpS:'Copier la phrase',cpL:'Copier le lien',badgeH:'Badge',cpI:'Copier l’image',copied:'Copié.',fail:'La copie a échoué. Sélectionnez et copiez.',
 checkHead:'Déclaration de la personne qui a publié ceci',checkNote:'Auto-déclaration, non vérifiée.',
 countShort:'À la copie, la page compte vos choix de façon anonyme.',noCount:'Ne pas me compter',
 sH:'Ce que déclarent les autres',sample:'Chiffres d’exemple en attendant le compteur.',live:n=>`${n} mentions sur les douze derniers mois, comptées à la copie.`,
 sOut:'Copié',outs:['Phrase','Lien','Badge','QR'],sWeeks:'Mentions par semaine',sTop:'Déclarations les plus fréquentes',csv:'Copier en CSV',
 sHow:'Comment nous comptons',sHowT:'Nous comptons seulement quand quelqu’un copie une mention : le niveau par domaine, les détails, l’avis personnel, langue et ce qui a été copié. Pas de cookie, pas d’adresse IP, seulement des totaux hebdomadaires. Les combinaisons n’apparaissent qu’à partir de cinq occurrences. Les chiffres peuvent être faussés ; ils donnent une tendance, pas une mesure. La semaine en cours n’apparaît qu’une fois terminée.',
 cH:'Contact',cLead:'Questions, erreurs, traductions, idées : écrivez-nous.',cName:'Nom',cMail:'E-mail',opt:'facultatif',cMailH:'seulement si vous souhaitez une réponse',cMsg:'Message',cSend:'Envoyer',cSent:'Merci, votre message est bien arrivé.',cFail:'L’envoi a échoué. Réessayez plus tard.',cOff:'Le formulaire de contact arrive bientôt.',cEmpty:'Veuillez écrire un message.',
 legalH:'Confidentialité et mentions légales'},
it:{sEmpty:'Nessuna settimana conclusa finora. I dati di una settimana compaiono il lunedì successivo.',legalNav:'Note legali',cWait:'Un momento, il controllo anti-bot è ancora in corso.',cTsFail:'Il controllo anti-bot di Cloudflare non si è caricato (forse un blocco). Senza, il modulo non può inviare.',arch:'Archivio',cpQrA:'Copia il codice QR come immagine',allLevels:'Tutti i livelli del badge',plLead:'Forma e colore indicano l’area; riempimento e numero 0–3 quanto ha contribuito l’IA.',plEx:'Esempi',modesLabel:'Aspetto',copyShown:'Copia non riuscita – seleziona e copia qui:',downloaded:'Immagine salvata come file.',qrMissing:'Non è stato possibile creare il codice QR.',cMailBad:'Controlla l’indirizzo e-mail.',cLimit:'Oggi abbiamo già ricevuto molti messaggi. Riprova domani.',statsDown:'Le cifre non sono disponibili al momento.',choose:'Scegli se il contenuto riflette il tuo parere.',makeOwn:'Crea la tua',noData:'Questo link non contiene una dichiarazione valida.',cpE:'Copia il codice',asText:'Come testo',resp:['non verificato','mio parere'],respH:'Parere proprio',name:'Italiano',logo:'Machart',colon:': ',
 ki:'IA',cats:['Idea','Ricerca','Contenuto','Rifinitura'],hints:['tema, concetto, struttura','fatti, fonti, modelli','il testo, l’immagine, il codice o l’audio stessi','correzione, stile, traduzione'],lv:['da me','discusso con l’IA','insieme all’IA','dall’IA'],subs:['testo','immagini','codice','audio','traduzione'],q:'Dove ha contribuito l’IA?',qh:'un livello per area',subH:'più nel dettaglio, facoltativo:',legend:'Come leggere il badge',legendT:'Ogni forma è un’area. Più la forma è piena, più ha contribuito l’IA: 0 vuota = senza IA, 3 piena = dall’IA.',
 yes:'Sì, è il mio parere',partly:'Non rivisto',ok:'Riflette il mio parere.',notOk:'Non rivisto da me.',none:'Realizzato senza IA.',
 nav:['Generatore','Statistiche','Contatto'],modes:['Auto','Chiaro','Scuro'],
 h1:'Quanta IA c’è dentro?',lead:'Tocca, copia, fatto. La nota è un’autodichiarazione: dice ciò che dichiari, non ciò che è dimostrabile.',
 q3:'Il contenuto riflette il tuo parere?',
 out:'La tua nota',cpS:'Copia la frase',cpL:'Copia il link',badgeH:'Badge',cpI:'Copia l’immagine',copied:'Copiato.',fail:'Copia non riuscita. Seleziona e copia.',
 checkHead:'Dichiarazione di chi ha pubblicato questo contenuto',checkNote:'Autodichiarazione, non verificata.',
 countShort:'Quando copi, la pagina conta le tue scelte in modo anonimo.',noCount:'Non contarmi',
 sH:'Cosa dichiarano gli altri',sample:'Cifre di esempio finché il contatore non è attivo.',live:n=>`${n} note negli ultimi dodici mesi, contate alla copia.`,
 sOut:'Copiato',outs:['Frase','Link','Badge','QR'],sWeeks:'Note per settimana',sTop:'Dichiarazioni più frequenti',csv:'Copia come CSV',
 sHow:'Come contiamo',sHowT:'Contiamo solo quando qualcuno copia una nota: il livello per area, i dettagli, il parere proprio, lingua e cosa è stato copiato. Nessun cookie, nessun indirizzo IP, solo totali settimanali. Le combinazioni compaiono solo da cinque occorrenze. Le cifre si possono falsare; danno un’idea, non una misura. La settimana in corso compare solo quando è finita.',
 cH:'Contatto',cLead:'Domande, errori, traduzioni, idee: scrivici.',cName:'Nome',cMail:'E-mail',opt:'facoltativo',cMailH:'solo se desideri una risposta',cMsg:'Messaggio',cSend:'Invia',cSent:'Grazie, il tuo messaggio è arrivato.',cFail:'Invio non riuscito. Riprova più tardi.',cOff:'Il modulo di contatto arriverà presto.',cEmpty:'Scrivi un messaggio.',
 legalH:'Privacy e note legali'},
es:{sEmpty:'Todavía no hay ninguna semana cerrada. Las cifras de una semana aparecen el lunes siguiente.',legalNav:'Aviso legal',cWait:'Un momento, la comprobación contra bots sigue en curso.',cTsFail:'La comprobación contra bots de Cloudflare no se pudo cargar (quizá un bloqueador). Sin ella el formulario no puede enviar.',arch:'Archivo',cpQrA:'Copiar el código QR como imagen',allLevels:'Todos los niveles de la insignia',plLead:'La forma y el color indican el área; el relleno y el número 0–3, cuánta IA participó.',plEx:'Ejemplos',modesLabel:'Apariencia',copyShown:'No se pudo copiar – selecciona y copia aquí:',downloaded:'Imagen guardada como archivo.',qrMissing:'No se pudo crear el código QR.',cMailBad:'Revisa la dirección de correo.',cLimit:'Hoy ya hemos recibido muchos mensajes. Inténtalo mañana.',statsDown:'Las cifras no están disponibles ahora.',choose:'Elige si el contenido refleja tu propia visión.',makeOwn:'Crea la tuya',noData:'Este enlace no contiene una declaración válida.',cpE:'Copiar código',asText:'Como texto',resp:['sin revisar','mi visión'],respH:'Visión propia',name:'Español',logo:'Machart',colon:': ',
 ki:'IA',cats:['Idea','Búsqueda','Contenido','Pulido'],hints:['tema, concepto, estructura','datos, fuentes, referencias','el texto, la imagen, el código o el audio en sí','corrección, estilo, traducción'],lv:['por mí','comentado con IA','junto con IA','por IA'],subs:['texto','imágenes','código','audio','traducción'],q:'¿Dónde participó la IA?',qh:'un nivel por área',subH:'con más detalle, opcional:',legend:'Cómo leer la insignia',legendT:'Cada forma es un área. Cuanto más llena la forma, más aportó la IA: 0 vacía = sin IA, 3 llena = por IA.',
 yes:'Sí, así lo veo',partly:'Sin revisar',ok:'Refleja mi propia visión.',notOk:'No revisado por mí.',none:'Hecho sin IA.',
 nav:['Generador','Estadística','Contacto'],modes:['Auto','Claro','Oscuro'],
 h1:'¿Cuánta IA hay dentro?',lead:'Toca, copia, listo. La nota es una autodeclaración: dice lo que indicas, no lo que se puede demostrar.',
 q3:'¿El contenido refleja tu propia visión?',
 out:'Tu nota',cpS:'Copiar frase',cpL:'Copiar enlace',badgeH:'Insignia',cpI:'Copiar imagen',copied:'Copiado.',fail:'No se pudo copiar. Selecciona y copia.',
 checkHead:'Declaración de quien publicó esto',checkNote:'Autodeclaración, no verificada.',
 countShort:'Al copiar, la página cuenta tu selección de forma anónima.',noCount:'No contarme',
 sH:'Lo que indican otros',sample:'Cifras de ejemplo hasta que funcione el contador.',live:n=>`${n} notas de los últimos doce meses, contadas al copiar.`,
 sOut:'Copiado',outs:['Frase','Enlace','Insignia','QR'],sWeeks:'Notas por semana',sTop:'Indicaciones más frecuentes',csv:'Copiar como CSV',
 sHow:'Cómo contamos',sHowT:'Solo contamos cuando alguien copia una nota: el nivel por área, los detalles, la visión propia, idioma y lo que se copió. Sin cookies, sin dirección IP, solo totales semanales. Las combinaciones aparecen solo a partir de cinco menciones. Las cifras se pueden falsear; dan una idea, no una medición. La semana en curso solo aparece cuando termina.',
 cH:'Contacto',cLead:'Preguntas, errores, traducciones, ideas: escríbenos.',cName:'Nombre',cMail:'Correo',opt:'opcional',cMailH:'solo si quieres respuesta',cMsg:'Mensaje',cSend:'Enviar',cSent:'Gracias, tu mensaje ha llegado.',cFail:'No se pudo enviar. Inténtalo más tarde.',cOff:'El formulario de contacto llegará pronto.',cEmpty:'Escribe un mensaje.',
 legalH:'Privacidad y aviso legal'},
pt:{sEmpty:'Ainda não há nenhuma semana concluída. Os números de uma semana aparecem na segunda-feira seguinte.',legalNav:'Informação legal',cWait:'Um momento, a verificação contra bots ainda está a decorrer.',cTsFail:'A verificação contra bots da Cloudflare não carregou (talvez um bloqueador). Sem ela o formulário não pode enviar.',arch:'Arquivo',cpQrA:'Copiar o código QR como imagem',allLevels:'Todos os níveis do selo',plLead:'A forma e a cor indicam a área; o preenchimento e o número 0–3, quanta IA participou.',plEx:'Exemplos',modesLabel:'Aparência',copyShown:'Não foi possível copiar – selecione e copie aqui:',downloaded:'Imagem guardada como ficheiro.',qrMissing:'Não foi possível criar o código QR.',cMailBad:'Verifique o endereço de e-mail.',cLimit:'Hoje já recebemos muitas mensagens. Tente amanhã.',statsDown:'Os números não estão disponíveis de momento.',choose:'Escolha se o conteúdo reflete a sua própria visão.',makeOwn:'Criar a sua',noData:'Este link não contém uma declaração válida.',cpE:'Copiar código',asText:'Como texto',resp:['não revisto','minha visão'],respH:'Visão própria',name:'Português',logo:'Machart',colon:': ',
 ki:'IA',cats:['Ideia','Pesquisa','Conteúdo','Acabamento'],hints:['tema, conceito, estrutura','factos, fontes, referências','o texto, a imagem, o código ou o áudio em si','revisão, estilo, tradução'],lv:['por mim','discutido com IA','em conjunto com IA','pela IA'],subs:['texto','imagens','código','áudio','tradução'],q:'Onde participou a IA?',qh:'um nível por área',subH:'com mais detalhe, opcional:',legend:'Como ler o selo',legendT:'Cada forma é uma área. Quanto mais cheia a forma, mais contribuiu a IA: 0 vazia = sem IA, 3 cheia = pela IA.',
 yes:'Sim, é assim que vejo',partly:'Não revisto',ok:'Reflete a minha própria visão.',notOk:'Não revisto por mim.',none:'Feito sem IA.',
 nav:['Gerador','Estatística','Contacto'],modes:['Auto','Claro','Escuro'],
 h1:'Quanta IA tem aqui?',lead:'Toque, copie, pronto. A nota é uma autodeclaração: diz o que indica, não o que se pode provar.',
 q3:'O conteúdo reflete a sua própria visão?',
 out:'A sua nota',cpS:'Copiar frase',cpL:'Copiar link',badgeH:'Selo',cpI:'Copiar imagem',copied:'Copiado.',fail:'Não foi possível copiar. Selecione e copie.',
 checkHead:'Declaração de quem publicou isto',checkNote:'Autodeclaração, não verificada.',
 countShort:'Ao copiar, a página conta a sua seleção de forma anónima.',noCount:'Não me contar',
 sH:'O que outros indicam',sample:'Números de exemplo até o contador funcionar.',live:n=>`${n} notas nos últimos doze meses, contadas ao copiar.`,
 sOut:'Copiado',outs:['Frase','Link','Selo','QR'],sWeeks:'Notas por semana',sTop:'Indicações mais frequentes',csv:'Copiar como CSV',
 sHow:'Como contamos',sHowT:'Só contamos quando alguém copia uma nota: o nível por área, os detalhes, a visão própria, idioma e o que foi copiado. Sem cookies, sem endereço IP, apenas totais semanais. As combinações só aparecem a partir de cinco menções. Os números podem ser falseados; dão uma ideia, não uma medição. A semana em curso só aparece depois de terminar.',
 cH:'Contacto',cLead:'Perguntas, erros, traduções, ideias: escreva-nos.',cName:'Nome',cMail:'E-mail',opt:'opcional',cMailH:'só se quiser resposta',cMsg:'Mensagem',cSend:'Enviar',cSent:'Obrigado, a sua mensagem chegou.',cFail:'Não foi possível enviar. Tente mais tarde.',cOff:'O formulário de contacto chega em breve.',cEmpty:'Escreva uma mensagem.',
 legalH:'Privacidade e informação legal'},
nl:{sEmpty:'Nog geen afgesloten week. De cijfers van een week verschijnen de maandag erna.',legalNav:'Juridisch',cWait:'Even geduld, de controle tegen bots loopt nog.',cTsFail:'De botcontrole van Cloudflare kon niet laden (misschien een blocker). Zonder kan het formulier niet versturen.',arch:'Archief',cpQrA:'QR-code als afbeelding kopiëren',allLevels:'Alle niveaus van de badge',plLead:'Vorm en kleur tonen het gebied, vulling en het getal 0–3 hoeveel AI meedeed.',plEx:'Voorbeelden',modesLabel:'Weergave',copyShown:'Kopiëren lukte niet – selecteer en kopieer hier:',downloaded:'Afbeelding opgeslagen als bestand.',qrMissing:'De QR-code kon niet worden gemaakt.',cMailBad:'Controleer het e-mailadres.',cLimit:'Vandaag zijn er al veel berichten binnengekomen. Probeer het morgen opnieuw.',statsDown:'De cijfers zijn nu niet beschikbaar.',choose:'Kies of de inhoud je eigen visie weergeeft.',makeOwn:'Maak je eigen',noData:'Deze link bevat geen geldige verklaring.',cpE:'Code kopiëren',asText:'Als tekst',resp:['niet nagekeken','mijn visie'],respH:'Eigen visie',name:'Nederlands',logo:'Machart',colon:': ',
 ki:'AI',cats:['Idee','Onderzoek','Inhoud','Afwerking'],hints:['onderwerp, concept, opbouw','feiten, bronnen, voorbeelden','de tekst, afbeelding, code of audio zelf','correctie, stijl, vertaling'],lv:['zelf','met AI besproken','samen met AI','door AI'],subs:['tekst','afbeeldingen','code','audio','vertaling'],q:'Waarbij heeft AI meegewerkt?',qh:'per gebied één niveau',subH:'preciezer, optioneel:',legend:'Zo lees je de badge',legendT:'Elke vorm is een gebied. Hoe voller de vorm, hoe meer AI heeft bijgedragen: 0 leeg = zonder AI, 3 vol = door AI.',
 yes:'Ja, zo zie ik het',partly:'Niet nagekeken',ok:'Geeft mijn eigen visie weer.',notOk:'Niet door mij nagekeken.',none:'Gemaakt zonder AI.',
 nav:['Generator','Statistiek','Contact'],modes:['Auto','Licht','Donker'],
 h1:'Hoeveel AI zit erin?',lead:'Tikken, kopiëren, klaar. De vermelding is een eigen verklaring: ze zegt wat jij aangeeft, niet wat aantoonbaar is.',
 q3:'Geeft de inhoud je eigen visie weer?',
 out:'Jouw vermelding',cpS:'Zin kopiëren',cpL:'Link kopiëren',badgeH:'Badge',cpI:'Afbeelding kopiëren',copied:'Gekopieerd.',fail:'Kopiëren lukte niet. Selecteer en kopieer.',
 checkHead:'Verklaring van wie dit heeft gepubliceerd',checkNote:'Eigen verklaring, niet gecontroleerd.',
 countShort:'Bij het kopiëren telt de pagina je keuzes anoniem.',noCount:'Mij niet meetellen',
 sH:'Wat anderen aangeven',sample:'Voorbeeldcijfers tot de teller draait.',live:n=>`${n} vermeldingen in de laatste twaalf maanden, geteld bij het kopiëren.`,
 sOut:'Gekopieerd',outs:['Zin','Link','Badge','QR'],sWeeks:'Vermeldingen per week',sTop:'Meest gekozen',csv:'Kopiëren als CSV',
 sHow:'Zo tellen we',sHowT:'We tellen alleen als iemand een vermelding kopieert: het niveau per gebied, de details, eigen visie, taal en wat er gekopieerd is. Geen cookie, geen IP-adres, alleen weektotalen. Combinaties verschijnen pas vanaf vijf keer. De cijfers zijn te vervalsen; ze geven een indruk, geen meting. De lopende week verschijnt pas als die voorbij is.',
 cH:'Contact',cLead:'Vragen, fouten, vertalingen, ideeën: schrijf ons.',cName:'Naam',cMail:'E-mail',opt:'optioneel',cMailH:'alleen als je antwoord wilt',cMsg:'Bericht',cSend:'Versturen',cSent:'Dank je, je bericht is aangekomen.',cFail:'Versturen lukte niet. Probeer het later opnieuw.',cOff:'Het contactformulier komt binnenkort.',cEmpty:'Schrijf een bericht.',
 legalH:'Privacy en colofon'},
pl:{sEmpty:'Nie ma jeszcze zakończonego tygodnia. Liczby z tygodnia pojawiają się w następny poniedziałek.',legalNav:'Informacje prawne',cWait:'Chwileczkę, trwa jeszcze sprawdzanie przeciw botom.',cTsFail:'Nie udało się załadować sprawdzania Cloudflare (może bloker). Bez niego formularz nie może wysłać.',arch:'Archiwum',cpQrA:'Kopiuj kod QR jako obraz',allLevels:'Wszystkie poziomy plakietki',plLead:'Kształt i kolor pokazują obszar, wypełnienie i liczba 0–3 – udział AI.',plEx:'Przykłady',modesLabel:'Wygląd',copyShown:'Nie udało się skopiować – zaznacz i skopiuj tutaj:',downloaded:'Obraz zapisano jako plik.',qrMissing:'Nie udało się utworzyć kodu QR.',cMailBad:'Sprawdź adres e-mail.',cLimit:'Dziś dotarło już wiele wiadomości. Spróbuj jutro.',statsDown:'Liczby są teraz niedostępne.',choose:'Wybierz, czy treść oddaje twoje zdanie.',makeOwn:'Utwórz własną',noData:'Ten link nie zawiera prawidłowej deklaracji.',cpE:'Kopiuj kod',asText:'Jako tekst',resp:['niesprawdzone','moje zdanie'],respH:'Własne zdanie',name:'Polski',logo:'Machart',colon:': ',
 ki:'AI',cats:['Pomysł','Źródła','Treść','Szlif'],hints:['temat, koncepcja, struktura','fakty, źródła, wzorce','sam tekst, obraz, kod lub dźwięk','korekta, styl, tłumaczenie'],lv:['samodzielnie','omówione z AI','razem z AI','przez AI'],subs:['tekst','obrazy','kod','dźwięk','tłumaczenie'],q:'Gdzie AI miała udział?',qh:'jeden poziom na obszar',subH:'dokładniej, opcjonalnie:',legend:'Jak czytać plakietkę',legendT:'Każdy kształt to obszar. Im pełniejszy kształt, tym większy udział AI: 0 pusty = bez AI, 3 pełny = przez AI.',
 yes:'Tak, tak to widzę',partly:'Nie przejrzane',ok:'Oddaje moje zdanie.',notOk:'Nie przejrzane przeze mnie.',none:'Stworzone bez AI.',
 nav:['Generator','Statystyka','Kontakt'],modes:['Auto','Jasny','Ciemny'],
 h1:'Ile jest w tym AI?',lead:'Wybierz, skopiuj, gotowe. Informacja to deklaracja własna: mówi, co podajesz, a nie co da się udowodnić.',
 q3:'Czy treść oddaje twoje zdanie?',
 out:'Twoja informacja',cpS:'Kopiuj zdanie',cpL:'Kopiuj link',badgeH:'Plakietka',cpI:'Kopiuj obraz',copied:'Skopiowano.',fail:'Nie udało się skopiować. Zaznacz i skopiuj.',
 checkHead:'Deklaracja osoby, która to opublikowała',checkNote:'Deklaracja własna, niesprawdzona.',
 countShort:'Przy kopiowaniu strona anonimowo liczy twój wybór.',noCount:'Nie licz mnie',
 sH:'Co podają inni',sample:'Przykładowe liczby, dopóki licznik nie działa.',live:n=>`${n} informacji z ostatnich dwunastu miesięcy, liczonych przy kopiowaniu.`,
 sOut:'Skopiowano',outs:['Zdanie','Link','Plakietka','QR'],sWeeks:'Informacje na tydzień',sTop:'Najczęstsze deklaracje',csv:'Kopiuj jako CSV',
 sHow:'Jak liczymy',sHowT:'Liczymy tylko wtedy, gdy ktoś kopiuje informację: poziom w każdym obszarze, szczegóły, własne zdanie, język i to, co skopiowano. Bez ciasteczek, bez adresu IP, tylko sumy tygodniowe. Kombinacje pojawiają się dopiero od pięciu wskazań. Liczby można sfałszować; dają obraz, a nie pomiar. Bieżący tydzień pojawia się dopiero po jego zakończeniu.',
 cH:'Kontakt',cLead:'Pytania, błędy, tłumaczenia, pomysły: napisz do nas.',cName:'Imię',cMail:'E-mail',opt:'opcjonalnie',cMailH:'tylko jeśli chcesz odpowiedzi',cMsg:'Wiadomość',cSend:'Wyślij',cSent:'Dziękujemy, wiadomość dotarła.',cFail:'Nie udało się wysłać. Spróbuj później.',cOff:'Formularz kontaktowy wkrótce.',cEmpty:'Napisz wiadomość.',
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

// Modell: {c:[Stufe 0–3 je Bereich], k: Bitmaske der Unterpunkte (5), p: Verantwortung 0|1}
// Bereiche 0 Idee, 1 Recherche, 2 Inhalt, 3 Feinschliff. Unterpunkte nur für das, was die Plakette
// nicht zeigt: beim Inhalt Text/Bilder/Code/Ton, beim Feinschliff Übersetzung.
const SUB_CAT = [2,2,2,2, 3];
const clean = s => ({c:s.c.slice(), k:s.k & SUB_CAT.reduce((m,cat,i)=>s.c[cat] ? m | 1<<i : m, 0), p:s.p === 0 || s.p === 1 ? s.p : null});
// Gewählte Unterpunkte eines Bereichs, als Texte
const subsOf = (st, i, l) => SUB_CAT.map((cat,j)=>cat === i && st.k>>j&1 ? l.subs[j] : null).filter(Boolean);

function sentence(s, code = lang){
  const l = T[code], st = clean(s);
  const own = st.p === null ? '' : ' ' + (st.p ? l.ok : l.notOk);
  if (st.c.every(v=>!v)) return l.none + own;
  const used = [], rest = [];
  st.c.forEach((v,i)=>{
    if (!v){ rest.push(l.cats[i]); return; }
    const subs = subsOf(st, i, l);
    used.push(l.cats[i] + l.colon + l.lv[v] + (subs.length ? ' (' + subs.join(', ') + ')' : ''));
  });
  if (rest.length) used.push(rest.join(', ') + l.colon + l.lv[0]);
  return used.join('; ') + '.' + own;
}
// Zusatz unter der Plakette: nur die Unterpunkte, meistens leer
function extra(s, code = lang){
  const l = T[code], st = clean(s);
  return [2,3].map(i=>{ const subs = subsOf(st, i, l); return subs.length ? l.cats[i] + l.colon + subs.join(', ') : ''; })
    .filter(Boolean).join('; ');
}
// Link: #v3-c<vier Ziffern>-k<hex>-p<0|1>; der Lesende sieht ihn in seiner Sprache
const encode = s => { const t = clean(s); return `v3-c${t.c.join('')}-k${t.k.toString(16)}-p${t.p}`; };
function decode(h){
  const r = /^#?v3-c([0-3]{4})-k([0-9a-f]{1,2})-p([01])(?:-f[0-5])?$/.exec(h || '');
  return r ? clean({c:[...r[1]].map(Number), k:parseInt(r[2],16)&31, p:+r[3]}) : null;
}
// Angehängtes Feld (-f0 … -f5) eines Plakettenlinks, sonst null
const fieldOf = h => { const r = /-f([0-5])$/.exec(h || ''); return r ? +r[1] : null; };

// Formen je Bereich, Grundfarben je Stufe (weiß = selbst … kräftig = von KI)
const PAL = [
  ['#ffffff','#b8c8ff','#5c7cff','#1433ff'],   // Idee: blau, Kreis
  ['#ffffff','#ffe14d','#ffa600','#f25500'],   // Recherche: gelb bis orange, Dreieck
  ['#ffffff','#ffb3c4','#ff4f7a','#e0002b'],   // Inhalt: rot, Quadrat
  ['#ffffff','#94f5b8','#1ed96a','#00873a']    // Feinschliff: grün, Raute
];
const STROKE = ['#0a1fa8','#a83a00','#a3001f','#00602a'];
// Form je Bereich. Stufe = Füllstand von unten (leer, ⅓, ⅔, voll) in der Bereichsfarbe, dazu die Zahl 0–3.
let uid = 0;
function shapePath(i, x, y, s){
  if (i === 0) return {d:`M${x-s*0.92} ${y}a${s*0.92} ${s*0.92} 0 1 0 ${s*1.84} 0a${s*0.92} ${s*0.92} 0 1 0 ${-s*1.84} 0Z`, top:y-s*0.92, bot:y+s*0.92, ny:y};
  if (i === 1) return {d:`M${x} ${y-s}L${x+s*1.08} ${y+s*0.8}L${x-s*1.08} ${y+s*0.8}Z`, top:y-s, bot:y+s*0.8, ny:y+s*0.22};
  if (i === 2) return {d:`M${x-s*0.82} ${y-s*0.82}h${s*1.64}v${s*1.64}h${-s*1.64}Z`, top:y-s*0.82, bot:y+s*0.82, ny:y};
  return {d:`M${x} ${y-s*1.08}L${x+s*1.08} ${y}L${x} ${y+s*1.08}L${x-s*1.08} ${y}Z`, top:y-s*1.08, bot:y+s*1.08, ny:y};
}
function shape(i, x, y, lv, s = 12, opt = {}){
  const g = shapePath(i, x, y, s), id = 'kf' + (++uid) + Math.random().toString(36).slice(2,6);
  const hgt = (g.bot - g.top) * lv / 3, sw = (s/8).toFixed(2);
  const fill = lv ? `<clipPath id="${id}"><path d="${g.d}"/></clipPath><rect x="${x-s*1.2}" y="${(g.bot-hgt).toFixed(2)}" width="${s*2.4}" height="${hgt.toFixed(2)}" fill="${PAL[i][3]}" clip-path="url(#${id})"/>` : '';
  const num = opt.num === false ? '' : `<text x="${x}" y="${(g.ny + s*0.36).toFixed(2)}" text-anchor="middle" ${FONT} font-size="${(s*0.95).toFixed(1)}" font-weight="700" fill="#000" stroke="#fff" stroke-width="${(s/4).toFixed(2)}" paint-order="stroke" stroke-linejoin="round">${lv}</text>`;
  return `<path d="${g.d}" fill="#fff"/>${fill}<path d="${g.d}" fill="none" stroke="${STROKE[i]}" stroke-width="${sw}" stroke-linejoin="round"/>${num}`;
}
const shapeIcon = (i, lv) => `<svg class="ball" viewBox="0 0 28 28" aria-hidden="true">${shape(i, 14, 14, lv, 11)}</svg>`;

// Textbreite messen (für Plaketten)
const ctx = document.createElement('canvas').getContext('2d');
const width = (t, font) => { ctx.font = font + ' system-ui, Arial, sans-serif'; return ctx.measureText(t).width; };
const FONT = 'font-family="system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif"';

// Symbole aus Lucide (ISC-Lizenz, siehe vendor/LICENSE-lucide), Strichzeichnungen auf 24 × 24
const LUCIDE = {
  'user': '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2" /> <circle cx="12" cy="7" r="4" />',
  'bot': '<path d="M12 8V4H8" /> <rect width="16" height="12" x="4" y="8" rx="2" /> <path d="M2 14h2" /> <path d="M20 14h2" /> <path d="M15 13v2" /> <path d="M9 13v2" />',
  'brain': '<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z" /> <path d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z" /> <path d="M15 13a4.5 4.5 0 0 1-3-4 4.5 4.5 0 0 1-3 4" /> <path d="M17.599 6.5a3 3 0 0 0 .399-1.375" /> <path d="M6.003 5.125A3 3 0 0 0 6.401 6.5" /> <path d="M3.477 10.896a4 4 0 0 1 .585-.396" /> <path d="M19.938 10.5a4 4 0 0 1 .585.396" /> <path d="M6 18a4 4 0 0 1-1.967-.516" /> <path d="M19.967 17.484A4 4 0 0 1 18 18" />',
  'brain-circuit': '<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z" /> <path d="M9 13a4.5 4.5 0 0 0 3-4" /> <path d="M6.003 5.125A3 3 0 0 0 6.401 6.5" /> <path d="M3.477 10.896a4 4 0 0 1 .585-.396" /> <path d="M6 18a4 4 0 0 1-1.967-.516" /> <path d="M12 13h4" /> <path d="M12 18h6a2 2 0 0 1 2 2v1" /> <path d="M12 8h8" /> <path d="M16 8V5a2 2 0 0 1 2-2" /> <circle cx="16" cy="13" r=".5" /> <circle cx="18" cy="3" r=".5" /> <circle cx="20" cy="21" r=".5" /> <circle cx="20" cy="8" r=".5" />'
};
// Paar für „eigene Sicht“: Mensch = meine Sicht, Maschine = ungeprüft, grauer Mensch mit ? = noch nicht gewählt.
// 'robot': Person / Roboter, 'brain': Gehirn / Gehirn mit Schaltkreis
let PAIR = 'robot';
const PAIRS = {robot: ['user','bot'], brain: ['brain','brain-circuit']};
function lucide(name, x, y, size, ink){
  return `<svg x="${(x-size/2).toFixed(2)}" y="${(y-size/2).toFixed(2)}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="${ink}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" overflow="visible">${LUCIDE[name]}</svg>`;
}
function respMark(x, y, p, s = 11, ink = '#000'){
  const [human, machine] = PAIRS[PAIR], size = s*2.1;
  if (p === 1) return lucide(human, x, y, size, ink);
  if (p === 0) return lucide(machine, x, y, size, ink);
  return lucide(human, x, y, size, '#bbb') + `<text x="${x}" y="${(y + s*1.25).toFixed(2)}" text-anchor="middle" ${FONT} font-size="${(s*0.75).toFixed(1)}" font-weight="700" fill="#888">?</text>`;
}
const respIcon = p => `<svg class="ball" viewBox="0 0 28 28" aria-hidden="true">${respMark(14,14,p,11,'currentColor')}</svg>`;

// Plakette: Profil-Leiste. Rahmen, links das Kürzel, dann vier Formen mit Namen, rechts die Verantwortung.
function badge(s, code = lang, opt = {}){
  const l = T[code], st = clean(s);
  // Sechs Felder: Kürzel, vier Bereiche, Verantwortung. Das Kürzel braucht wenig Platz, die fette
  // Verantwortung mehr (sonst klebt sie am Strich). Feste Größe 404 × 62 in jeder Sprache;
  // zu lange Beschriftungen werden gestaucht.
  const CW = [58, 66, 66, 66, 66, 74], PAD = [3, 3, 3, 3, 3, 6], m = 4, h = 62;
  const x0 = i => m + CW.slice(0, i).reduce((a, b) => a + b, 0), w = x0(6) + m, cx = i => x0(i) + CW[i]/2;
  const lc = t => t.toLocaleLowerCase(code);
  const label = (t0, i, bold) => { const t = lc(t0), x = cx(i), max = CW[i] - PAD[i]*2, tw = width(t, (bold ? '600' : '400') + ' 12px');
    return `<text x="${x}" y="52" text-anchor="middle" ${FONT} font-size="12"${bold ? ' font-weight="600"' : ''} fill="#000"${tw > max ? ` textLength="${max}" lengthAdjust="spacingAndGlyphs"` : ''}>${esc(t)}</text>`; };
  const line = x => `<line x1="${x}" x2="${x}" y1="8" y2="${h-8}" stroke="#000" stroke-width="1.5"/>`;
  // Jedes Feld: Tooltip (<title>); mit opt.href zusätzlich ein eigener Link mit Ansage für Screenreader und Fokusrahmen
  const all = sentence(st, code), ex = extra(st, code);
  const say = [all, ...l.cats.map((c,i)=>c + l.colon + l.lv[st.c[i]] + ' (' + st.c[i] + '/3)'), st.p === null ? l.respH + ': ?' : st.p ? l.ok : l.notOk];
  const field = (i, body) => {
    const inner = `<title>${esc(say[i])}</title><rect class="hit" x="${x0(i) + 1}" y="3" width="${CW[i] - 2}" height="${h - 6}" rx="4" fill="#000" fill-opacity="0"/>` + body;
    return opt.href ? `<a href="${esc(opt.href + '-f' + i)}" aria-label="${esc(say[i])}">${inner}</a>` : `<g>${inner}</g>`;
  };
  // Unter „KI“ die Skala: vier Kästchen von leer (0, ohne KI) bis voll (3, von KI), in jeder Sprache lesbar
  const ramp = [0,1,2,3].map(v=>{ const x = x0(0) + 9 + v*11, y = 41, hh = 10*v/3;
    return `<rect x="${x}" y="${y}" width="8" height="10" fill="#fff" stroke="#000" stroke-width="1"/>` + (v ? `<rect x="${x}" y="${(y+10-hh).toFixed(2)}" width="8" height="${hh.toFixed(2)}" fill="#000"/>` : ''); }).join('')
    + `<text x="${x0(0)+5}" y="59" ${FONT} font-size="8" fill="#000">0</text><text x="${x0(0)+CW[0]-5}" y="59" text-anchor="end" ${FONT} font-size="8" fill="#000">3</text>`;
  const cells = field(0, `<text x="${cx(0)}" y="28" text-anchor="middle" ${FONT} font-size="19" font-weight="700" fill="#000">${esc(l.ki)}</text>${ramp}`)+
    line(x0(1)) + l.cats.map((c,i)=>field(i+1, shape(i, cx(i+1), 24, st.c[i]) + label(c, i+1))).join('') + line(x0(5))+
    field(5, respMark(cx(5), 24, st.p, 13) + label(st.p === null ? '?' : l.resp[st.p], 5, true));
  const role = opt.href ? `role="group" aria-label="${esc(all)}"` : `role="img" aria-label="${esc(all)}"`;
  return `<svg xmlns="http://www.w3.org/2000/svg" class="machart-plakette" lang="${code}" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" ${role}>`+
    `<title>${esc(all)}</title><desc>${esc(all + (ex ? ' ' + ex + '.' : ''))}</desc>`+
    (opt.href ? `<style>.machart-plakette a:hover .hit{fill-opacity:.06}.machart-plakette a:focus .hit{fill-opacity:0;stroke:#000;stroke-width:2}.machart-plakette a:focus{outline:none}</style>` : '')+
    `<rect x=".75" y=".75" width="${w-1.5}" height="${h-1.5}" rx="6" fill="#fff" stroke="#000" stroke-width="1.5"/>`+cells+'</svg>';
}
// Legende: je Bereich die vier Stufen
function legend(code = lang){
  const l = T[code];
  return `<table class="legend"><thead><tr><th></th>${l.lv.map((v,j)=>`<th>${j} · ${esc(v)}</th>`).join('')}</tr></thead><tbody>`+
    l.cats.map((c,i)=>`<tr id="lg-${i+1}"><th>${esc(c)}</th>${[0,1,2,3].map(v=>`<td>${shapeIcon(i,v)}<span class="sr">${esc(c + l.colon + l.lv[v])}</span></td>`).join('')}</tr>`).join('')+'</tbody></table>'+
    `<p class="small" id="lg-5" style="margin-top:10px">${esc(l.respH)}: ${respIcon(1)} ${esc(l.resp[1])} &nbsp; ${respIcon(0)} ${esc(l.resp[0])}</p>`;
}

// Kopf mit Menü, Sprache und Hell/Dunkel
const MODES = ['auto','light','dark'];
function setMode(m){
  if (m === 'auto') document.documentElement.removeAttribute('data-mode'); else document.documentElement.dataset.mode = m;
  MODES.forEach(k=>{ const b = $('m-'+k); if (b) b.setAttribute('aria-pressed', k === m); });
  store('kih-mode', m);
}
function header(){
  const page = document.body.dataset.page, pages = ['index.html','statistik.html','kontakt.html','rechtliches.html'];
  $('top').innerHTML = `<a class="logo" href="index.html"><svg class="ball" viewBox="0 0 28 28" aria-hidden="true">${shape(0,14,14,2,11,{num:false})}</svg><span id="t-logo"></span></a>`+
    `<nav>${pages.map((p,i)=>`<a href="${p}" id="nav${i}"${p===page?' aria-current="page"':''}></a>`).join('')}</nav>`+
    `<div class="ctl"><select id="langSel" aria-label="Sprache / Language">${LANGS.map(k=>`<option value="${k}">${esc(T[k].name)}</option>`).join('')}</select>`+
    `<div class="seg" role="group" id="modes">${MODES.map(m=>`<button type="button" id="m-${m}"></button>`).join('')}</div></div>`;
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
  const titel = {'statistik.html': l.nav[1], 'kontakt.html': l.nav[2], 'plaketten.html': l.badgeH, 'rechtliches.html': l.legalNav}[document.body.dataset.page];
  document.title = titel ? l.logo + ' · ' + titel : l.logo;
  [...l.nav, l.legalNav].forEach((t,i)=>$('nav'+i).textContent = t);
  MODES.forEach((m,i)=>$('m-'+m).textContent = l.modes[i]);
  $('modes').setAttribute('aria-label', l.modesLabel);
  document.querySelectorAll('[data-t]').forEach(e=>{ const v = l[e.dataset.t]; if (typeof v === 'string') e.textContent = v; });
  // Rechtstexte gibt es auf Deutsch (verbindlich) und Englisch
  document.querySelectorAll('[data-lang]').forEach(e => e.hidden = e.dataset.lang !== (lang === 'de' ? 'de' : 'en'));
  // Absätze, die nur mit laufendem Zähler bzw. Formular stimmen
  const an = {stats: !!CFG.STATS_URL, contact: !!(CFG.CONTACT_URL && CFG.TURNSTILE_SITEKEY)};
  document.querySelectorAll('[data-needs]').forEach(e => e.hidden = !an[e.dataset.needs]);
  document.querySelectorAll('[data-off]').forEach(e => e.hidden = an[e.dataset.off]);
}
function setLang(code){ lang = code; store('kih-lang', code); fill(); listeners.forEach(f=>f(code)); }

// Link zur Erklärungsseite: eigene Domain aus CFG, sonst der Ordner der aktuellen Seite
const showUrl = s => (CFG.SITE || location.origin + location.pathname.replace(/[^/]*$/, '')) + 'zeige.html#' + encode(s);
window.KIH = {showUrl, CFG, $, esc, store, L, lang: () => lang, onLang: f => listeners.push(f),
  SUB_CAT, subsOf, clean, sentence, extra, encode, decode, fieldOf, shapeIcon, respIcon, respMark, setPair: k => { PAIR = k; }, badge, legend};

// app.js steht am Ende von <body>; der Kopf ist also schon da.
header(); fill();
})();
