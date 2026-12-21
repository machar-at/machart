# Recherche: Wie Menschen KI-Beteiligung angeben (Stand 2026-12-17)

Zusammengestellt per Websuche. Was nicht selbst nachgesehen werden konnte,
trägt **(ungeprüft)**.

## Bestehende Ansätze

**1. IBM AI Attribution Toolkit** (Forschungsprototyp, IBM Research; Blog
13.05.2025, CHI 2025). Vokabular aus dem Quellcode: Anteil in fünf Stufen
(Entirely AI / Primarily AI / Human-AI blend / Primarily human / Entirely
human); Art (stilistische Änderungen / inhaltliche Änderungen / neuer Inhalt);
Auslöser (Mensch oder KI); Prüfung (geprüft / nicht geprüft); Modell. Ausgabe:
Kurzcode („AIA PAI Ce Hin R …“), Langtext, Icons je Stufe. Repo ohne Lizenz,
kaum verbreitet; die Seite bindet Umami-Analytics ein.
https://www.research.ibm.com/blog/AI-attribution-toolkit ·
https://aiattribution.github.io · https://arxiv.org/abs/2502.18357

**2. AI Usage Cards** (Wahle u. a., Uni Göttingen, 2023). Fragebogen nach
Forschungsphase (Projekt, Methodik, Schreiben, Ethik); je Aufgabe Modell und
menschliche Prüfung. Ausgabe Text/LaTeX/Word. Keine Stufen, kein Icon, auf
Wissenschaft zugeschnitten. https://arxiv.org/abs/2303.03886 ·
https://aicards.uni-goettingen.de/what-are-ai-usage-cards/

**3. IPTC digitalSourceType / C2PA.** Kontrolliertes Vokabular (CC BY 4.0),
KI-relevant: `trainedAlgorithmicMedia`, `compositeWithTrainedAlgorithmicMedia`,
`compositeSynthetic`, `algorithmicallyEnhanced`; zum Abgrenzen `humanEdits`,
`digitalCreation`, `digitalCapture`. C2PA bettet das signiert in Mediendateien
ein (Spezifikation 2.3, 05.01.2026). Nur Medien, nicht Text; braucht
Zertifikate; für Laien unsichtbar. https://cv.iptc.org/newscodes/digitalsourcetype/ ·
https://spec.c2pa.org/specifications/specifications/2.3/specs/C2PA_Specification

**4. „Not By AI“** (kommerziell, seit 2023). Plakette bei mindestens 90 %
menschlich, nach eigener Schätzung; nur ja/nein, proprietäre Lizenz,
kommerziell kostenpflichtig. https://notbyai.fyi

**5. EU-KI-Verordnung Art. 50.** Ab 02.08.2026: Anbieter generativer Systeme
markieren maschinenlesbar (50(2)); Betreiber kennzeichnen Deepfakes und
KI-Texte zu Themen öffentlichen Interesses ohne menschliche redaktionelle
Prüfung (50(4)). Aufschub für 50(2) bis 02.12.2026 für Altsysteme über den
Digital-Omnibus **(Nummer der Verordnung ungeprüft)**. Freiwilliger
Verhaltenskodex vom 10.06.2026 mit drei EU-Icons (Basis / „Fully
AI-Generated“ / „Partially AI-Modified“), frei nutzbar.
https://digital-strategy.ec.europa.eu/en/policies/code-practice-ai-generated-content ·
https://digital-strategy.ec.europa.eu/en/policies/eu-icons-labelling-ai-generated-content

**6. STM-Klassifikation** (Wissenschaftsverlage, 2025). Neun Tätigkeiten:
Sprache glätten (ohne Offenlegungspflicht), Text entwerfen, Übersetzen, Daten
formatieren, Illustrationen, Datenvisualisierung, Code, Literaturliste,
KI-Inhalt als Originaldaten. Nur Vokabular. **(Endfassung ungeprüft, Liste aus
dem Entwurf.)** https://scholarlykitchen.sspnet.org/2025/09/23/guest-post-classifying-ai-use-in-manuscript-preparation-a-recommendation/

**7. AID Framework** (University of Waterloo, 2024). „AID Statement“ im Stil
von CRediT, rund 14 Überschriften mit Freitext, keine Stufen.
https://crln.acrl.org/index.php/crlnews/article/view/26548

**8. GAIDeT** (2025). Zwei Ebenen delegierter Aufgaben plus Aufsicht;
Generator auf GitHub, LaTeX-Paket `aidisclose`.
https://ctan.org/tex-archive/macros/latex/contrib/aidisclose

**9. Weitere.** REAL Rating (Stufen 0–5 nach SAE-Vorbild,
https://arxiv.org/abs/2610.04021); CHI-2026-Studie: reine Text-Hinweise kamen
im Journalismus am schlechtesten an (https://arxiv.org/html/2601.11072v1);
NN/g: Offenlegung senkt Vertrauen teils, teils nicht
(https://www.nngroup.com/articles/disclose-ai-paced/).

**10. CC signals** (Creative Commons): Wünsche zur KI-*Nutzung* eines Werks,
nicht zur KI-Beteiligung daran.
https://creativecommons.org/2026/05/13/from-signals-to-infrastructure/

## Lücke

- Kein offenes Werkzeug ohne Server, das Satz, Plakette und QR-Code zusammen
  erzeugt, für Text, Bild, Code und Ton.
- Gute Stufen gibt es (IBM), aber englisch, mit kryptischen Kürzeln. Den
  häufigsten Fall „selbst gemacht, KI hat geholfen“ trifft kaum jemand sauber.
- Keine Brücke von der Selbstauskunft zu IPTC-Begriffen.
- Kein Hinweis, wann Art. 50 greift.
- Deutsch fehlt überall.
- Alles ist Selbstauskunft; niemand bindet die Angabe an einen Menschen.
