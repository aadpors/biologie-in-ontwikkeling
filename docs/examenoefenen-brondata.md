# Examenoefenen — databron en herbouw

## Runtimebron

De oefenmodule laadt uitsluitend \`exam-data/bioscope-examenoefenen.json\`. De oude exports \`exam-open.json\` en \`exam-mcq.json\`, en de eerdere Claude-export \`exam-data/claude-2024-2026/\`, zijn geen runtimebron.

De module is een zelfstandige HTML/JavaScript-implementatie. Er wordt geen iframe of oude oefenmodule ingesloten.

## Welke Examenverwerker-bron is leidend?

Er zijn twee synchronisatiesnapshots aangetroffen:

| Branch | Manifest | Volledig geregistreerde examens | Beoordeling |
|---|---:|---:|---|
| \`examen-data\` | 2.095 bestanden | 7 | Onvoldoende voor havo/vwo 2023–2026 |
| \`data/examenverwerker-sync\` | 4.772 bestanden | 16 | Gebruikt voor deze herbouw |

De branch \`examen-data\` bevat inderdaad 2.095 bestanden, maar het manifest en bronregister tonen slechts zeven examens. Deze snapshot is dus geen volledige bron voor de gevraagde periode. De actieve Examenverwerker-werkbranch bevat de zestien volledig verwerkte examens en daarnaast twaalf aanvullende bron-/holdoutmappen. Alleen de zestien volledig verwerkte examens zijn in de oefenmodule opgenomen.

De gebruikte bronversie is vastgezet op commit:

\`5d97a346394848f0079e6dd48cc83abf8022c629\`

Manifest: \`examenverwerker/0.19/synced-data/sync-manifest.json\`  
Leerdata: \`examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json\`

De originele PDF's en de geselecteerde PNG-fragmenten worden rechtstreeks uit deze onveranderlijke commit geladen. Zo hoeft niet de volledige verzameling van duizenden bronbestanden en honderden megabytes opnieuw in de Bioscope-repository te worden gekopieerd.

## Gecontroleerde inhoud

- 16 examens: havo en vwo, 2023–2026.
- 691 vragen met antwoordmodel.
- 346 afzonderlijk beoordeelde contextfragmenten.
- 97 logische contextgroepen.
- 691 definitieve geselecteerde vraagafbeeldingen.
- 16 originele opgaven-PDF's en 16 correctievoorschriften.
- 2 aanvullingen op correctievoorschriften.
- 2 uitwerkbijlagen.

Alle vragen zijn aan precies één contextgroep gekoppeld. Contextfragmenten die één of meer vraagnummers delen, worden samengevoegd tot één contextgroep; alle bijbehorende afbeeldingen blijven zichtbaar. De vragen worden niet gedupliceerd. Bij 327 van de 346 contextfragmenten is het oorspronkelijke paginanummer beschikbaar; 90 contextgroepen krijgen daarom directe links naar de volledige bronpagina's in de originele opgaven-PDF. Voor de overige 7 groepen, waarvan de fragmenten geen exact paginanummer bevatten, biedt de module een rechtstreekse link naar het volledige opgavenboekje. De contextuitsneden vervangen de volledige examenpagina dus nergens.

### Vraagafbeeldingen

De module gebruikt de definitieve \`selected-question-XX\`-fragmenten. In vwo 2026 tijdvak 1 waren voor vraag 3 en vraag 5 meerdere versies aanwezig. Die zijn visueel vergeleken; de gekozen versies zijn vastgelegd in de dataset-builder en de auditmetadata. De losse paginafragmenten blijven in de Examenverwerker-bron beschikbaar voor controle.

### Thema's en concepten

De huidige historische basis bevat 691 brongecontroleerde records voor havo en vwo 2023–2026. De crosswalk op niveau, jaar, tijdvak en vraagnummer is exact gecontroleerd: 691 overeenkomsten, geen ontbrekende of dubbele koppelingen. De 2023-vragen gebruiken de afzonderlijke historische CvTE-syllabi havo 2023 en vwo 2023. In de nieuwe Examenverwerker wordt voor elk nieuw examen een syllabusgestuurde rubriceringsstap verplicht. Nieuwe vragen krijgen waar de inhoud duidelijke trefwoorden bevat een automatische suggestie; een docent moet de koppeling controleren en bevestigen. Zonder volledige rubricering wordt niet gepubliceerd. Er worden geen vraagteksten, antwoordmodellen of vraagafbeeldingen uit de oude Claude-export hergebruikt.

De eerdere tussenstand van 124 nog niet ingedeelde vragen is achterhaald: alle 172 vragen uit 2023 zijn inmiddels afzonderlijk gerubriceerd. De definitieve dataset bevat 0 ongeclassificeerde vragen; er zijn geen thema's of concepten op basis van vermoedens toegekend.

### Vraagtypen en nakijken

In 19 gevallen verschillen het geregistreerde vraagtype uit de vraaganalyse en het antwoordtype uit de antwoordextractie. Beide bronvelden blijven behouden. De interactievorm wordt afgeleid uit de aanwezige antwoordopties, gesloten antwoordvorm en antwoordsoort. Automatisch nakijken wordt alleen gebruikt wanneer het antwoordmodel één eenduidige antwoordletter bevat. Open en gesloten antwoorden worden niet automatisch als goed of fout bestempeld.

## Dataset opbouwen

De builder verwacht een lokale checkout/worktree van de bronbranch en de exacte broncommit. Vanuit de Bioscope-repository:

\`\`\`bash
git fetch origin data/examenverwerker-sync
git worktree add ../examenverwerker-bron 5d97a346394848f0079e6dd48cc83abf8022c629
node scripts/build-examenoefenen-data.mjs ../examenverwerker-bron/examenverwerker/0.19/synced-data 5d97a346394848f0079e6dd48cc83abf8022c629
\`\`\`

De builder controleert de context-ID's, bronafbeeldingen, vraagkoppelingen, rubric-crosswalk en de huidige verwachte aantallen voordat het JSON-bestand wordt geschreven. Bij een nieuwe bronversie moet de nieuwe commit bewust worden vastgelegd en moeten de aantallen, uitzonderingen en browsercontroles opnieuw worden beoordeeld.

## Validatie

\`scripts/validate-site.mjs\` controleert de nieuwe databundel op aantallen, unieke vraag-ID's, contextgroeptoewijzing, bron-PDF's, afbeeldings-URL's, thematische dekking en typeconflicten.

\`tests/examenoefenen-browser-test.cjs\` controleert in Chromium onder meer:
- laden van alle vragen en contextgroepen die op dat moment gepubliceerd zijn;
- weergave van meerdere contextfragmenten en definitieve vraagfragmenten;
- thema-, concept-, jaar- en vraagtypefilters;
- de rubricering van alle gepubliceerde vragen, inclusief de historische 2023-syllabi;
- open, gesloten en meerkeuze-interacties;
- opslag van antwoorden en zichtbaarheid van antwoordmodellen;
- bereikbaarheid van opgaven, correctievoorschriften, aanvullingen en uitwerkbijlagen;
- mobiele weergave zonder horizontale overflow.

De oude exports blijven buiten de runtime van deze module. Bestaande legacy-validaties mogen ze nog controleren zolang die oude bestanden in de repository worden bewaard.


## Automatische publicatie na synchronisatie

De workflow `.github/workflows/publish-examenoefenen.yml` vergelijkt periodiek en bij synchronisatiepushes de fingerprint van de gepubliceerde examendata met de online bundel. Alleen een nieuw of gewijzigd volledig gepubliceerd examen activeert de bouw. De workflow voert de sitevalidator en volledige Chromium-browsercontrole uit. Pas als beide slagen, wordt de bijgewerkte JSON-dataset naar `main` gecommit. GitHub Pages kan daarna de nieuwe oefenvragen tonen zonder handmatige bestandskopie.

De publicatieworkflow wordt na integratie ook op de vaste synchronisatiebranch geplaatst. De geplande controle op `main` blijft als vangnet bestaan. Een examen dat lokaal is verwerkt maar nog niet volledig is gerubriceerd, gecontroleerd en gepubliceerd, verschijnt niet online.

## Scheiding tussen v13-validatie en legacy-herverwerking

De genormaliseerde databundel uit Examenverwerker 0.19 is de enige runtimebron voor de nieuwe oefenmodule. De CI-filter `exam_processing` triggert de oude PDF-/snippet-herbouw daarom alleen bij wijzigingen in `examens/**` of de expliciet genoemde legacy extractie- en renderingscripts. Wijzigingen in `examenverwerker/**` zijn wel relevant voor de v13-validatie en browsercontrole, maar mogen niet automatisch de oude exports `exam-open.json` en `exam-mcq.json` opnieuw genereren.

De reden is functioneel: de legacy herbouw leest de PDF's uit `examens/**`; de nieuwe dataset-builder leest de vastgezette Examenverwerker-synchronisatie. Dit zijn gescheiden pipelines. Een rubriceringsfout in een opnieuw gegenereerde legacy-export mag de validatie van de nieuwe, gecontroleerde v13-dataset niet blokkeren. De v13-builder en `scripts/validate-site.mjs` blijven de nieuwe dataset volledig controleren.


### Gecontroleerde gesloten antwoordvormen uit vraagfragmenten

De bronanalyse bevat voor sommige gesloten vragen geen afzonderlijk veld `closed_answer_form`, terwijl de antwoordvorm wel letterlijk in het oorspronkelijke vraagfragment staat. Voor VWO 2023 tijdvak 1 zijn vraag 17 (periode a / periode b), vraag 18 (aangeboren / verworven) en vraag 20 (stimulering (+) / remming (−)) daarom als expliciete, brongecontroleerde uitzonderingen in de dataset-builder vastgelegd. De formuleringen zijn gecontroleerd aan de hand van de definitieve vraagafbeeldingen. De officiële antwoordmodellen blijven ongewijzigd. De browserregressietest controleert dat alle drie antwoordvormen in de invoervelden zichtbaar zijn.

Voor VWO 2026 zijn drie aanvullende antwoordvormen op dezelfde manier gecontroleerd:
- VWO 2026 tijdvak 1 vraag 27: wel / geen;
- VWO 2026 tijdvak 2 vraag 19: wel / geen;
- VWO 2026 tijdvak 2 vraag 23: wel / geen.

De drie opgaven vragen expliciet om per genummerde stelling aan te geven of iets wel of geen effect, informatie of oorzaak oplevert. De afgeleide database bevatte aanvankelijk 23 gesloten interacties met een expliciet vastgelegde antwoordvorm. Bij een aanvullende visuele broncontrole zijn vier extra uitzonderingen bevestigd en in de builder vastgelegd:
- HAVO 2024 tijdvak 1 vraag 8: juist / onjuist (drie onderdelen);
- HAVO 2026 tijdvak 2 vraag 15: wel een conclusie / geen conclusie (drie onderdelen);
- HAVO 2026 tijdvak 2 vraag 30: juist / onjuist (drie onderdelen);
- VWO 2023 tijdvak 2 vraag 6: wel / niet (vier onderdelen).

De afgeleide database bevatte 27 gesloten interacties met een expliciet vastgelegde antwoordvorm. Bij een volgende visuele broncontrole zijn nog elf HAVO-vragen bevestigd: HAVO 2024-I vragen 11, 25 en 44; HAVO 2024-II vragen 14, 17 en 28; HAVO 2026-I vragen 2, 12 en 36; HAVO 2026-II vragen 6 en 19. In alle elf opgaven staat expliciet dat per drie genummerde uitspraken juist of onjuist moet worden gekozen. De exacte formulering en drie invoeronderdelen zijn gecontroleerd op de definitieve vraagfragmenten. Daarmee zijn nu 68 van de 93 gesloten interacties brongecontroleerd; de overige 25 blijven bewust onbevestigd. Het antwoordmodel alleen is geen voldoende bewijs om een invoerformat te reconstrueren. De officiële antwoordmodellen zijn niet aangepast. De browserregressietest controleert de elf nieuwe uitzonderingen afzonderlijk. Een volgende visuele batch bevestigde nog zes HAVO-vragen: HAVO 2024-II vraag 8 en HAVO 2026-II vragen 22, 24, 38, 40 en 45. Ook deze opgaven vragen expliciet om drie juist/onjuist-beoordelingen. Daarmee zijn 44 van de 93 gesloten interacties brongecontroleerd; 49 blijven onbevestigd. De zes gevallen zijn individueel in de browserregressietest opgenomen. Een volgende batch leverde zes aanvullende VWO 2023-I-vragen op: vraag 5, 9, 10, 16, 29 en 33. De opgaven vragen elk expliciet om drie juist/onjuist-beoordelingen. Daarmee zijn 50 van de 93 gesloten interacties brongecontroleerd; 43 blijven onbevestigd. Een aanvullende batch bevestigde VWO 2023-II vragen 3, 7, 25, 29 en 35 en VWO 2024-I vraag 1. De eerste vier en de laatste vraag 1 gebruiken juist/onjuist; VWO 2023-II vraag 35 vraagt expliciet om wel/niet. Alle zes hebben drie onderdelen. De inventaris staat nu op 56 van de 93 brongecontroleerd en 37 onbevestigd. De daaropvolgende controle bevestigde VWO 2024-I vragen 7, 12, 14, 16, 21 en 31: vijf met juist/onjuist en één met wel/niet, telkens drie onderdelen. De nieuwe stand is 62 van de 93 brongecontroleerd; 31 blijven onbevestigd. Daarna zijn zes VWO 2024-II-vraagfragmenten gecontroleerd: vraag 2 (wel/niet, drie onderdelen), vraag 4, 12, 15 en 21 (juist/onjuist, drie onderdelen) en vraag 26 (wel/niet, vier onderdelen). De inventaris staat nu op 68 van de 93 brongecontroleerd; 25 blijven onbevestigd. Ook deze zes gevallen zijn als browserregressies toegevoegd. De datasetversie is verhoogd naar `2026-12-11-v8`.

### Open respons ondanks gesloten bronvraagtype

VWO 2025 tijdvak 2 vraag 24 is een afzonderlijke, gecontroleerde uitzondering. De opgave vraagt of de TSH-concentratie hoger of lager was én vraagt om een toelichting. Het antwoordmodel beoordeelt een inhoudelijke verklaring. De oefenmodule biedt deze vraag daarom als open respons aan. De bronvelden `questionType=gesloten` en `answerKind=open` blijven ongewijzigd; alleen het afgeleide `interactionType` is expliciet `open`.

HAVO 2026 tijdvak 1 vraag 41 is eveneens gecontroleerd: de opgave toont vier beeldopties A–D en het antwoordmodel bevat één antwoordletter. Ondanks `questionType=open` blijft de afgeleide interactie terecht meerkeuze. Omdat de opties in de bron als afbeelding zijn weergegeven, gebruikt de module een antwoordletterinvoer in plaats van tekstuele keuzeregels.

De browserregressietest controleert deze uitzonderingen afzonderlijk, naast de drie eerder vastgelegde VWO 2023-vormen. De datasetversie is `2026-12-11-v2`.


### Gestructureerde invoer voor brongecontroleerde gesloten vragen

Voor de 23 gesloten vragen met een expliciete antwoordvorm is het aantal genummerde onderdelen gecontroleerd aan de hand van de definitieve vraagfragmenten. De dataset bevat daarvoor `closedAnswerItemCount` (drie of vier onderdelen). De oefenmodule toont per onderdeel een afzonderlijke keuzelijst met de antwoordcategorieën uit `closedAnswerForm`. Antwoorden worden lokaal opgeslagen; het antwoordmodel blijft leidend voor zelfcontrole en er vindt geen automatische inhoudelijke beoordeling plaats. De overige 70 gesloten vragen zonder bevestigde antwoordvorm behouden vrije tekstinvoer.


## Broncontrole gesloten antwoordvormen — 11 december 2026

De resterende 25 gesloten interacties zijn één voor één gecontroleerd aan de definitieve vraagfragmenten uit de vastgezette Examenverwerker-broncommit. De controle bevestigde:
- VWO 2024-II: vraag 30 — juist / onjuist, 3 onderdelen.
- VWO 2025-I: vragen 1, 7 en 14 — juist / onjuist, 3 onderdelen; vraag 12 — wel / niet, 3 onderdelen; vraag 23 — wel / niet, 4 onderdelen; vraag 25 — wel / niet, 3 onderdelen; vraag 36 — wel / niet, 4 onderdelen.
- VWO 2025-II: vragen 8, 18, 26, 30, 31, 32 en 38 — juist / onjuist, telkens 3 onderdelen.
- VWO 2026-I: vragen 6, 38, 39 en 41 — juist / onjuist, telkens 3 onderdelen.
- VWO 2026-II: vragen 9, 12, 18, 26, 32 en 36 — juist / onjuist, telkens 3 onderdelen.

Daarmee zijn **93 van de 93 gesloten interacties** voorzien van een expliciete antwoordvorm en een brongecontroleerd aantal onderdelen. De dataset is verhoogd naar `2026-12-11-v9`. De 25 nieuwe gevallen zijn toegevoegd aan de builder, dataset, sitevalidator en browserregressietest. De antwoordmodellen zijn niet aangepast; de antwoordcategorieën zijn uitsluitend uit de originele vraagfragmenten overgenomen.


## Visuele correctie VWO 2026-II vraag 32 — 11 december 2026

Bij de visuele controle van de definitieve vraagfragmenten bleek de standaardselectie van vraag 32 onvolledig: deze bevatte alleen de instructieregel en niet de drie uitspraken over AON-therapie en CRISPR-Cas-therapie. In dezelfde vastgezette Examenverwerker-broncommit is een tweede selectie aanwezig: `selected-question-32-f9ffffbe536a.png`. Deze is visueel gecontroleerd en bevat alle drie de uitspraken plus de instructie.

De dataset-builder bevat nu een expliciete selectieoverride voor examen `dec33635fcfd2ac1562f`, vraag 32. De dataset verwijst naar die complete afbeelding. De datasetversie is verhoogd naar `2026-12-11-v10`. De Chromium-regressietest controleert zowel de exacte afbeeldingsselectie als een minimale afbeeldingshoogte, zodat terugval naar de onvolledige uitsnede wordt gedetecteerd.

De broncommit, officiële antwoordmodeltekst en antwoordvorm zijn niet gewijzigd. De correctie betreft uitsluitend de keuze van het reeds aanwezige, volledige vraagfragment.



## Havo 2023-rubricering

Voor alle havo-examens uit 2023 wordt de historische CvTE-syllabus *Biologie havo 2023*, versie 2 (21 juni 2021), gebruikt. De eindtermcodes zijn dus de codes uit die syllabus (onder meer A5, A8, B2, B3, B4, B5, B7, B8, C1, D4, E4, F1 en F2), niet de hernummerde codes uit 2024–2026.

Havo 2023 tijdvak 1 is volledig gerubriceerd: 48 van de 48 vragen. De brongecontroleerde koppelingen zijn opgenomen in `scripts/exam-rubricering.json` en in de genormaliseerde database. De datasetversie is `2026-12-12-v13`; in totaal zijn 567 van de 691 vragen geclassificeerd en blijven 124 vragen uit 2023 nog open.

De eerste tien vragen zijn bij een expliciete audit alsnog gecorrigeerd naar de historische eindtermcodes. De thema- en conceptlabels zijn daarbij behouden. De laatste batch (vragen 41–48) is rechtstreeks aan de officiële opgaven, het correctievoorschrift en de historische syllabus getoetst.



### Rubricering havo 2023 tijdvak 2

De eerste tien vragen van havo 2023 tijdvak 2 zijn brongecontroleerd en opgenomen in de rubricering. Voor alle havo-examens uit 2023 geldt de historische CvTE-syllabus versie 2 (21 juni 2021). De dataset bevat nu 577 geclassificeerde vragen en 114 nog niet geclassificeerde vragen; datasetversie `2026-12-12-v14`.



De rubricering voor havo 2023 tijdvak 2 is uitgebreid tot en met vraag 20. De totale database bevat 587 geclassificeerde vragen en 104 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v15`.



De rubricering voor havo 2023 tijdvak 2 is uitgebreid tot en met vraag 30. De totale database bevat 597 geclassificeerde vragen en 94 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v16`.



De rubricering voor havo 2023 tijdvak 2 is uitgebreid tot en met vraag 40. De totale database bevat 607 geclassificeerde vragen en 84 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v17`.



Havo 2023 tijdvak 2 is volledig gerubriceerd (46/46 vragen). Samen met havo 2023 tijdvak 1 zijn nu 94 van de 172 havo/vwo 2023-vragen ingedeeld; 78 vragen blijven open. De totale database bevat 613 geclassificeerde vragen. Datasetversie `2026-12-12-v18`.



## Vwo 2023-rubricering

Vwo-examens uit 2023 worden gerubriceerd aan de hand van de afzonderlijke historische CvTE-syllabus *Biologie vwo 2023*, versie 2. De vwo-codes verschillen op onderdelen van havo (bijvoorbeeld D5 voor interactie in ecosystemen en E3 voor voortplanting van het organisme). Gebruik voor vwo dus nooit de havo-syllabus of havo-eindtermcodes.

Vwo 2023 tijdvak 1 vragen 1–10 zijn ingedeeld. De totale dataset bevat 623 geclassificeerde vragen en 68 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v19`.



De rubricering voor vwo 2023 tijdvak 1 is uitgebreid tot en met vraag 20. De totale database bevat 633 geclassificeerde vragen en 58 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v20`.



De rubricering voor vwo 2023 tijdvak 1 is uitgebreid tot en met vraag 30. De totale database bevat 643 geclassificeerde vragen en 48 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v21`.



Vwo 2023 tijdvak 1 is volledig gerubriceerd (39/39 vragen). De totale database bevat 652 geclassificeerde vragen en 39 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v22`.



De rubricering voor vwo 2023 tijdvak 2 is uitgebreid tot en met vraag 10. De totale database bevat 662 geclassificeerde vragen en 29 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v23`.



De rubricering voor vwo 2023 tijdvak 2 is uitgebreid tot en met vraag 20. De totale database bevat 672 geclassificeerde vragen en 19 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v24`.



De rubricering voor vwo 2023 tijdvak 2 is uitgebreid tot en met vraag 30. De totale database bevat 682 geclassificeerde vragen en 9 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v25`.



## Volledige rubricering 2023–2026

Alle 691 vragen in de genormaliseerde examendatabase zijn nu thematisch ingedeeld: 519 vragen uit 2024–2026 en 172 vragen uit 2023. De 2023-vragen zijn gerubriceerd met de afzonderlijke historische CvTE-syllabi havo 2023 versie 2 en vwo 2023 versie 2. Datasetversie `2026-12-12-v26`; geen niet-gerubriceerde vragen meer.


## Rubriceringsbasis bijgewerkt — CE 2028

Per 23 december 2026 is de actieve indeling van havo- en vwo-examenvragen gebaseerd op de CvTE-syllabi biologie 2028, versie 2 (april 2026). De officiële CE/SE-afbakening is leidend. De rubricering gebruikt de syllabuscodes M/O/P en bewaart de oorspronkelijke B–F-codes als crosswalk. De inhoudelijke werkwijze staat in \`docs/rubricering-biologie-ce-2028.md\`; de officiële bronadressen en SHA-256-controlesommen staan in \`docs/rubricering-bronnen-2028.json\`.

Het SLO-programma vanaf 2029 wordt op dit moment niet gebruikt. De eerder opgeslagen \`from2029\`-koppelingen zijn alleen archiefmetadata en worden niet meegenomen in de oefendataset of AI-bronbundels. De bestaande 1.189 vraagkoppelingen zijn naar de CE 2028-frameworks overgezet; hun aanvullende herbeoordeling op de gedetailleerde syllabus-specificaties is nog niet afgerond.

## Publicatiestatus 23 december 2026 — CE 2028

PR #157 is samengevoegd (commit \`4771d03964470510749e4f51c82ad4eebf665064\`). De dataset is automatisch opnieuw opgebouwd en gepubliceerd in commit \`4d2e5fb568013941767175e7071f0d943562b440\`; de GitHub Pages-deployment is geslaagd (run \`51428870574\`).

De actieve dataset bevat 1.189 vragen: 630 havo en 559 vwo. Alle vragen verwijzen naar de CE 2028-frameworks; geen van de actieve records bevat een \`from2029\`-veld. Van de bestaande koppelingen zijn er 1.187 mapped en twee gemotiveerde \`no_direct_match\`. Alle 1.189 zijn voor de precieze detailcontrole aan de syllabus-specificaties als \`pending\` gemarkeerd.

De AI-bronbundels zijn compleet gepubliceerd (1.189/1.189), maar blijven alle \`pending\` voor menselijke inhoudelijke review (0 goedgekeurd). De SLO-koppelingen vanaf 2029 zijn uitsluitend archiefdata.


## Detailherbeoordeling CE 2028 — havo 2021 tijdvak 1 vragen 8–12

De contextgroep “Groenten telen op Mars” (vragen 8–12) is inhoudelijk opnieuw gekoppeld aan syllabus CE 2028 versie 2. De vastgelegde primaire koppelingen zijn A5, M2.3, M2.3, P1.2 en P1.2. Bij vraag 12 is aanvullend M2.3 opgenomen als alternatieve verklaring via aerobe dissimilatie of enzymwerking; de alternatieve route is niet cumulatief verplicht. Per vraag zijn de exacte specificatieverwijzing, het beheersingsniveau, het handelingswerkwoord en bewijs uit vraag/context/CV opgeslagen in \`scripts/exam-programme-rubricering.json\`.

Deze vijf records zijn centrale detailrubriceringen. Ze vormen geen menselijke AI-brongoedkeuring en maken de aparte Examenverwerker-stap niet automatisch compleet.


## Detailherbeoordeling CE 2028 — havo 2021 tijdvak 1 vragen 13–18

De contextgroep “Galstenen” (vragen 13–18) is inhoudelijk opnieuw gekoppeld aan syllabus CE 2028 versie 2. De primaire indeling is A8.1 (q13), O1.6.3 (q14), O1.4.1/O1.4.3 (q15), O1.6.1 (q16), O1.5.3 (q17) en O1.4.3 (q18). Bij q14 is daarnaast A8.1 vastgelegd voor het interpreteren van de gelabelde anatomische afbeelding. Per vraag staan de specifieke syllabusrij, het beheersingsniveau, het handelingswerkwoord en bewijs uit vraag/context/CV in \`scripts/exam-programme-rubricering.json\`.

Deze zes records zijn centrale detailrubriceringen; ze vormen geen menselijke AI-brongoedkeuring en maken de aparte Examenverwerker-stap niet automatisch compleet.


## Detailherbeoordeling CE 2028 — havo 2021 tijdvak 1 vragen 19–28 en contextgrens

De context “Verdachte chrysanten” is beperkt tot vragen 19–25. De vanaf pagina 14 expliciet nieuw getitelde context “Zeeslak maakt pijnstiller” omvat vragen 26–28. De overlap via vraag 26 is verwijderd met de publicatie-override \`scripts/exam-context-group-overrides.json\`, die per bronfragment-ID het juiste groepslidmaatschap en de contexttitel vastlegt. Deze override wordt in de publicatiefingerprint verwerkt; de nieuwe validator controleert beide groepen exact.

Detailrubricering:
- Q19 P4.3.2; Q20 M8.2.2; Q21 M3.2.3; Q22 M7.1.1; Q23 A5.5; Q24 M8.1.1; Q25 M8.1.3 (plus A8.1 voor het rechtstreeks interpreteren van DNA-fingerprintbanden);
- Q26 M3.1.1; Q27 A13; Q28 O2.3.2.

Alle tien records bevatten exacte bronverwijzing, niveau/werkwoord, rationale en bewijs uit vraag, context en correctievoorschrift. Hiermee zijn 28 vragen van havo 2021 tijdvak 1 gedetailleerd herbeoordeeld. De publicatie van de tweedeling en nieuwe dataset moet nog door de GitHub-workflows worden bevestigd.


## Detailherbeoordeling CE 2028 — havo 2021 tijdvak 1 vragen 29–33

De contextgroep “Zombieplanten” (Q29–33) is opnieuw gekoppeld aan de CE 2028-specificaties:
- Q29 M2.3.4 + M2.3.5;
- Q30 O1.1.1, met aanvullend A8.1 voor de gelabelde bladdoorsnede;
- Q31 P3.1.1;
- Q32 A5.8;
- Q33 M3.1.1.

De keuze voor O1.1.1 bij vraag 30 is bewust: O1.6 betreft in de havo-syllabus de bloedsomloop van de mens, niet de bastvaten van planten. De vijf centrale records zijn gedetailleerd herbeoordeeld; havo 2021 t1 staat hiermee op 33 volledig beoordeelde vragen.


## Detailherbeoordeling CE 2028 — havo 2021 tijdvak 1 vragen 34–36

De context “18p-tetrasomie” (Q34–36) is opnieuw gekoppeld aan de CE 2028-specificaties: Q34 M8.2.1, Q35 O1.6.1 en Q36 M2.3.9. Per vraag zijn rationale, bewijs, specificatieverwijzing, niveau en handelingswerkwoord opgeslagen. De centrale detailrubricering voor havo 2021 t1 staat hiermee op 36 vragen.


## Detailherbeoordeling CE 2028 — havo 2021 tijdvak 1 vragen 37–43

De context “Vleermuizen bedreigd!” (Q37–43) is opnieuw gekoppeld aan de CE 2028-specificaties:
- Q37 P1.1.2; Q38 M2.3.6; Q39 A5.5; Q40 A8.7; Q41 A5.8; Q42 O3.1.2/O3.1.3; Q43 M7.1.1.

De zeven records bevatten exacte syllabusverwijzing, niveau/werkwoord, rationale en bewijs uit context, vraag en correctievoorschrift. Alle 43 vragen van havo 2021 tijdvak 1 zijn nu centraal gedetailleerd herbeoordeeld. De contextgrens tussen chrysanten en zeeslakken moet nog in de nieuw gepubliceerde dataset worden bevestigd.


## Voortgang herbeoordeling CE 2028 — 24 december 2026

De centrale rubricering bevat nu 63 volledig herbeoordeelde vragen: havo 2021 tijdvak 1 Q1–43 en havo 2021 tijdvak 2 Q1–20. Er zijn 1.126 detailherbeoordelingen over. De nieuwe havo 2021 tijdvak 2-batches zijn opgeslagen met specifieke syllabusrijen, beheersingsniveaus, handelingswerkwoorden en bewijs uit opgaven/contexten/correctievoorschrift. De nog openstaande vragen van dit examen zijn Q21–42. De SLO-velden vanaf 2029 blijven inactief archief.
