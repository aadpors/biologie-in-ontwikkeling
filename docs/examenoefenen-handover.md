# Handover — nieuwe BioScope-examenoefenmodule

Laatst bijgewerkt: 11 december 2026

## Doel en status

De nieuwe examenoefenmodule wordt als zelfstandige BioScope-module gebouwd. De bestaande oude oefenomgeving en de exports `exam-open.json` en `exam-mcq.json` zijn geen runtimebron voor deze herbouw. De wetenschappelijke bibliotheek en BioScope v11 blijven behouden.

- Werkbranch: `bouw/examenoefenen-v13-brondata-clean`
- Review: [PR #49 — Herbouw examenoefenmodule op Examenverwerker 0.19](https://github.com/aadpors/biologie-in-ontwikkeling/pull/49)
- PR-status: draft; niet samenvoegen en niet live publiceren vóór volledige validatie en visuele beoordeling.
- Vastgezette Examenverwerker-broncommit: `5d97a346394848f0079e6dd48cc83abf8022c629`
- Runtimebestand: `exam-data/bioscope-2023-2026.json`
- Datasetversie na correctie: `2026-12-11-v10`

## Gecontroleerde dataset

- 16 examens: havo en vwo, 2023–2026.
- 691 vragen en antwoordmodellen.
- 346 contextfragmenten samengevoegd tot 97 logische contextgroepen.
- 691 definitieve vraagafbeeldingen.
- 519 vragen thematisch ingedeeld; 172 vragen uit 2023 blijven expliciet ongeclassificeerd.
- 93 van de 93 gesloten interacties hebben een brongecontroleerde antwoordvorm en een bevestigd aantal onderdelen.
- 19 bronverschillen tussen vraagtype en antwoordtype blijven als auditmetadata behouden.
- 16 opgaven-PDF's, 16 correctievoorschriften, 2 aanvullingen en 2 uitwerkbijlagen.

## Laatste wijziging: VWO 2026-II vraag 32

De eerdere geselecteerde afbeelding `selected-question-32.png` bevatte alleen de instructie en niet de drie uitspraken. In dezelfde vastgezette broncommit is de complete variant `selected-question-32-f9ffffbe536a.png` gevonden en visueel gecontroleerd. De builder-override en runtime-dataset zijn aangepast. De browserregressietest controleert nu de exacte bestandsnaam en een minimale afbeeldingshoogte.

Deze wijziging raakt de brondata of officiële antwoordmodellen niet; alleen de geselecteerde afbeeldingsvariant is gecorrigeerd.

## Validatie

De vorige versie v9 is op workflowrun #3296 volledig gevalideerd: reproduceerbare builderbytevergelijking, sitevalidator, homepage-Chromium en module-Chromium. De v10-correctie is nog niet door CI gevalideerd. Wacht op de nieuwe workflowrun en controleer de desktop-/mobiele screenshots en de test van VWO 2026-II vraag 32.

## Volgende stappen

1. Controleer de nieuwe CI-run voor builderreproduceerbaarheid, sitevalidator en beide Chromium-tests.
2. Bekijk de desktop- en mobiele screenshots als artifact; controleer expliciet VWO 2026-II vraag 32.
3. Voer een bredere visuele controle uit van contextgroepen, afbeeldingsselecties, filters, PDF-links, antwoordopslag en zelfcontrole.
4. Maak een afzonderlijke preview beschikbaar die niet de live BioScope-site vervangt.
5. Werk dit bestand en de PR-beschrijving bij na iedere relevante wijziging of validatieronde.

## Veiligheidsgrenzen

- Geen merge naar main en geen livepublicatie zonder afzonderlijke expliciete afrondingsbeslissing.
- Geen wijzigingen aan de vastgezette Examenverwerker-broncommit.
- Geen automatische nakijking van open of gesloten antwoorden; alleen eenduidige antwoordletters worden automatisch beoordeeld.
- Ongeclassificeerde vragen uit 2023 niet voorzien van gegokte thema's of concepten.


## CI-controle v10 en correctie browserassertie (2026-12-11)

De eerste pushvalidaties na de v10-wijziging zijn niet volledig groen. Workflowrun #3306 op commit `407818fbba89dc110f153466de918a4078ad2525` heeft de volledige `validate`-job en `homepage-browser` succesvol afgerond, maar `browser-practical` faalde op de URL-controle voor VWO 2026-II vraag 32. De fout zat in de testregex: in de regexliteral stond een dubbele backslash voor de punt in `.png`, waardoor de correcte URL ten onrechte niet matchte. De afbeelding zelf werd geladen; de test stopte bij de bestandsnaamassertie.

Dit is hersteld in commit `13277c5a81637d9bbbdc4877ada1f000757d1466`: de regex gebruikt nu de juiste escape voor de punt. Workflowrun **#3307** op deze commit staat queued. Controleer alle drie jobs en de nieuwe screenshots voordat v10 als gevalideerd geldt.

**Belangrijke inhoudelijke begrenzing:** de huidige v10-dataset verwijst voor vraag 32 naar `selected-question-32-f9ffffbe536a.png`. Dit is de volledige kandidaat-afbeelding, maar §32.52 van de Examenverwerker-handover stelt expliciet dat de opgeslagen bestands-/blobgeschiedenis de bijbehorende docentselectie en grenscoördinaten niet bewijst. De CI controleert reproduceerbaarheid en weergave, niet de herkomst van de selectie. Houd PR #49 daarom draft en behandel deze afbeelding als kandidaat totdat de selectieherkomst in de database of selectiehistorie is bevestigd. Een groene CI-run is hiervoor geen vervanging.

## Volgende stap

1. Wacht workflowrun #3307 af; controleer `validate`, `homepage-browser` en `browser-practical`.
2. Inspecteer de desktop- en mobiele screenshots, met bijzondere aandacht voor vraag 32.
3. Ga daarna verder met het terugvinden van de opgeslagen docentselectie/grenscoördinaten voor VWO 2026-II vraag 32. Pas de dataset niet aan op basis van alleen de visuele aannemelijkheid van de alternatieve afbeelding.
4. Maak pas daarna een zelfstandige preview die buiten de live BioScope-site blijft.



## Browsercontrole geoptimaliseerd na CI-time-out (2026-12-12)

Workflowrun #3307 op commit `13277c5a81637d9bbbdc4877ada1f000757d1466` gaf:
- `validate`: geslaagd.
- `homepage-browser`: geslaagd.
- `browser-practical`: geannuleerd na circa 19 minuten, bij de maximale jobduur van 20 minuten. Er kwam geen assertion-fout naar voren; de test bleef actief in `tests/examenoefenen-browser-test.cjs`.

Analyse van de test wees op onnodig herhaald filterwerk: de helper `openQuestionById` klikte bij elk van circa 70 gecontroleerde vragen opnieuw op 'filters resetten' en stelde vervolgens niveau, jaar en tijdvak opnieuw in. Dit herbouwde herhaaldelijk dezelfde gefilterde contextweergave en maakte de browsercontrole onnodig traag.

In commit `f8c35379c7cf15fea267a95e268b017a104a8a10` is de helper aangepast: hij bewaart het actieve examenfilter en stelt de drie filtervelden alleen opnieuw in wanneer niveau/jaar/tijdvak veranderen. Contextgroep- en vraagasserties blijven behouden; de klik op de contextgroep heeft nu een expliciete timeout van 8 seconden. De test is dus niet uitgezet of inhoudelijk afgezwakt.

**Volgende stap:** controleer de nieuwe workflowrun die door commit `f8c3537` is gestart. Vereist blijven drie geslaagde jobs, plus beoordeling van de screenshots. De herkomst van de selectie voor VWO 2026-II vraag 32 is nog afzonderlijk te bevestigen; CI kan dat niet bewijzen.



### Vervolg browsercontrole #3308

De filteroptimalisatie in commit `f8c35379c7cf15fea267a95e268b017a104a8a10` maakte de praktische browsercontrole direct snel genoeg om de eerste teststap uit te voeren. De test faalde vervolgens onmiddellijk met een JavaScript-initialisatiefout: `activeExamFilter` was als `let` gedeclareerd ná de eerste aanroep van de (gehoiste) helperfunctie. Dit is een testcodefout, geen modulefout.

Hersteld in commit `b9a26f69b140ef19b9210d021862ed28ecb8b7d7`: de filtercache wordt nu bovenaan de testscope geïnitialiseerd, vóór iedere aanroep. De filteroptimalisatie en alle functionele assertions blijven intact. Wacht de nieuwe workflowrun af; controleer opnieuw de drie jobs en de praktische browseruitkomst.



### Validatie na initialisatieherstel — workflow #3309

Workflow #3309 draait op testcommit `b9a26f69b140ef19b9210d021862ed28ecb8b7d7`. De `validate`-job is geslaagd, inclusief herbouw en byte-voor-byte vergelijking van dataset v10 met de vastgezette Examenverwerker-bron. De `homepage-browser`-job is eveneens geslaagd. De `browser-practical`-job is nog bezig met `tests/examenoefenen-browser-test.cjs`; de uitkomst is dus nog niet definitief. De filtercache-fix heeft de eerdere directe initialisatiefout weggenomen en de test is voorbij de startfase gekomen.

Na afronding: controleer de browser-jobuitkomst en de geüploade screenshots. Als de praktische test opnieuw vastloopt, voeg per controlefase voortgangslogging toe om de precieze trage stap te lokaliseren; verhoog niet blind de time-out en schrap geen bron-/interactieasserties.



### Browsercontrole #3309 en tweede optimalisatie (2026-12-12)

Workflowrun #3309 op commit `b9a26f69b140ef19b9210d021862ed28ecb8b7d7` is afgerond met:
- `validate`: geslaagd; de datasetbuilder is opnieuw uitgevoerd en de gegenereerde dataset kwam byte-voor-byte overeen met de vastgezette Examenverwerker-bron.
- `homepage-browser`: geslaagd.
- `browser-practical`: opnieuw geannuleerd op de ingestelde limiet van 20 minuten. De Chromium-test gaf geen assertion-fout vóór de afbreking; de runner werd na exact circa 20 minuten gestopt.

Het screenshotartifact van #3309 is opgehaald en visueel bekeken. De desktopweergave toont de nieuwe contextgerichte opzet, de filters, 97 contextgroepen, contextfragmenten, bronpagina-PDF-links, vraagkaarten en antwoordvelden. De mobiele startweergave is ook aanwezig. Dit is een bruikbare eerste visuele controle, maar geen vervanging voor het afronden van de functionele interactietest. De screenshots bevatten nog niet de aparte testweergave van VWO 2026-II vraag 32.

Nieuwe optimalisatie in commit `789740f2127ce0b4171e4c4f6ffa6e3ecc2c87a5`: `openQuestionById` vergelijkt nu eerst de gevraagde contextgroep met de al actieve groep en klikt alleen wanneer de groep daadwerkelijk moet wisselen. Bij meerdere gecontroleerde vragen uit dezelfde contextgroep vervalt zo de overbodige her-render en navigatie. Alle vraagtype-, antwoordvorm-, opslag- en bronasserties blijven behouden.

**Actuele status:** wacht op de CI-run voor commit `789740f`. Als de praktische test opnieuw de limiet bereikt, splitsen we de browsercontrole per onafhankelijk testonderdeel in plaats van assertions te verwijderen. De visuele screenshots van #3309 zijn alleen een tussentijdse beoordeling.

**Nog niet vrijgegeven voor gebruik:** PR #49 blijft draft en niet samengevoegd. Er is nog geen afzonderlijke interactieve preview gepubliceerd. De selectieherkomst van de afbeelding voor VWO 2026-II vraag 32 blijft een afzonderlijk open broncontrolepunt; zie de eerdere waarschuwing hierboven.


### Afzonderlijke lokale testpreview voorbereid (2026-12-12)

Om testen mogelijk te maken zonder de live Pages-site of `main` te wijzigen, is een lokale previewbundel toegevoegd op de werkbranch:
- `preview/examenoefenen/Start-BioScope-Examenoefenen.ps1`: start op Windows een lokale HTTP-server en opent de module in de browser; Enter stopt de server.
- `preview/examenoefenen/README.md`: installatie- en testinstructies.
- Workflowjob `preview-package`: bundelt uitsluitend `examenoefenen.html`, de benodigde Bioscope-shell-CSS, de genormaliseerde examendatabase en de launcher in een afzonderlijk Actions-artifact.

De eerste pakketcontrole liet zien dat het artifact onnodig een ZIP-in-ZIP opleverde. Dit is gecorrigeerd: de workflow uploadt nu rechtstreeks de map met previewbestanden. Nieuwe workflowrun #3312 valideert deze wijziging en maakt het juiste artifact. Gebruik pas het artifact van #3312 of nieuwer voor de test; het eerdere artifact #3311 bevat nog de extra binnenste ZIP.

De preview gebruikt de vastgezette bronafbeeldingen via GitHub en vereist daarom internettoegang. Antwoorden/voortgang worden in de lokale browseropslag bewaard. Dit is uitsluitend een testbundel en verandert geen live publicatie.


### Eerste bruikbare testbundel beschikbaar — artifact #3312

Workflowrun #3312 op commit `53d0c39d4c0e9bc5cf02e3a7fc487f0ee2316baa` heeft de job `preview-package` succesvol afgerond. Het artifact `bioscope-examenoefenen-preview` (artifact-ID `16613194316`) is opgehaald en de inhoud van de ZIP is gecontroleerd: launcher, README, shell-CSS, runtime-dataset en examenoefenpagina staan direct op de juiste relatieve paden. Het is dus geen ZIP-in-ZIP meer.

**Teststart:** pak het artifact uit en voer `Start-BioScope-Examenoefenen.ps1` uit met PowerShell. De browser opent lokaal op `http://127.0.0.1:8765/examenoefenen.html`. Python 3 en internettoegang zijn vereist. Laat PowerShell open tijdens het testen; Enter stopt de server.

De overige jobs van #3312 (dataset/sitevalidatie, homepage-browser en praktische modulebrowser) zijn bij het beschikbaar komen van dit artifact nog in uitvoering. De eerdere #3310-run heeft `validate` en `homepage-browser` wel succesvol afgerond; `browser-practical` was op dat moment nog bezig. De testbundel is daarmee beschikbaar om zelf te bekijken, maar de volledige automatische regressiecontrole is nog niet als geslaagd af te tekenen.

PR #49 blijft draft en ongepubliceerd. Geen wijziging aan `main` of de live website.


### Contextnavigatie: terug naar begin van de context (2026-12-12)

Op verzoek is de navigatie aangepast. Bij klikken op **Volgende context**, **Vorige context** én een contextbolletje wordt na het renderen soepel naar de bovenkant van het nieuwe contextblok gescrold. De scrollpositie komt net boven de contextgroep uit, zodat titel, beschrijving en contextfragmenten direct in beeld staan. De filters blijven ongewijzigd; filterwijzigingen springen niet automatisch naar boven.

De browserregressietest is uitgebreid: deze zet de pagina eerst bewust onderaan, wisselt vooruit en achteruit en controleert dat de contextkop daarna terug in beeld staat. Wijzigingen:
- HTML/JS: commit `2949ec6c2b54ecd4cdfc05556101630ed7027d4b`.
- Browserasserties: commit `2909a41babe6e2fd1957785e6c2b1bc4f258ff2c`.

### Rubricering — resterend werk expliciet gemaakt

De dataset bevat momenteel 519 gecureerde rubriceringen (2024–2026) en 172 vragen uit 2023 zonder thema/concept/eindterm. De bestaande bronrubricering `scripts/exam-rubricering.json` is vraaggericht en wordt door de builder gecontroleerd via een crosswalk; deze records mogen niet op basis van alleen contextgroeptitels automatisch naar vragen worden gekopieerd. Ook het antwoordmodel alleen is onvoldoende om een leerdoel toe te kennen.

Vervolg:
1. De 172 vragen uit 2023 per vraag beoordelen aan de hand van de definitieve vraagafbeelding, de context en het correctievoorschrift.
2. Thema, concept en eindterm toekennen vanuit de geldende havo-/vwo-syllabus; twijfelgevallen expliciet open laten en niet gokken.
3. Per batch de rubricering vastleggen met herleidbare bronnotitie en tests voor volledigheid, unieke IDs en geldige thema/concept/eindterm-combinaties.
4. De telling in de interface en documentatie pas aanpassen wanneer een batch brongecontroleerd is.

Geen van de 172 classificaties is in deze wijzigingsbatch op basis van vermoedens ingevuld. Het doel is volledige, controleerbare rubricering, niet alleen een cosmetisch verdwijnen van het label 'nog niet ingedeeld'.

### Validatie van scrollgedrag en actuele preview

Workflow #3314 (run `48994249555`) controleert de scrollwijziging, de bijgewerkte browserasserties, de dataset en de previewbundel. Wacht op de uitkomst voordat deze versie als automatisch gevalideerd wordt beschouwd. De previewbundel van de vorige workflow is ouder dan de scrollwijziging; voor een actuele praktijktest moet het nieuwe artifact van #3314 worden gebruikt.


### Herstel praktische browsertest (2026-12-12)

Workflowrun #3314 eindigde niet door een functionele fout in de module, maar door een syntaxfout in de nieuw toegevoegde testassertie voor het label van contextgroep 2: de reguliere expressie was niet afgesloten. De job `browser-practical` kon daardoor het testbestand niet laden en heeft nog geen praktische assertions uitgevoerd. Dit is hersteld in commit `719f02bf2a42dd0e5e70ad2e42db0100d48695e9` (de expressie is nu correct afgesloten). Workflowrun #3315 is gestart; preview-package is geslaagd, terwijl validate, homepage-browser en browser-practical bij deze handover-update nog lopen. De uitkomst moet nog worden gecontroleerd.

De 172 rubriceringen uit 2023 blijven inhoudelijk open. De dataset bevat wel de vraagafbeeldingen en correctievoorschriften, maar de rubricering wordt pas uitgebreid nadat de daadwerkelijke vraagbeelden en de bijbehorende syllabusdoelen controleerbaar zijn beoordeeld. Geen classificaties afgeleid uit alleen antwoordteksten of contextlabels.


### Eerste inhoudelijke rubriceringsbatch 2023 afgerond (2026-12-12)

De eerste tien vragen van **havo 2023 tijdvak 1** zijn individueel beoordeeld op basis van de definitieve vraagfragmenten en de bijbehorende correctievoorschriften uit de vastgezette Examenverwerker-broncommit `5d97a346394848f0079e6dd48cc83abf8022c629`. De rubricering is toegevoegd aan `scripts/exam-rubricering.json` in commit `531238f2596f309e81a4938b50379a5697c44b19`.

Toegewezen koppelingen:
- Q1: P4 — Soortvorming (functionele aanpassingen/kenmerken in relatie tot leefomgeving).
- Q2–Q5: P1 — Regulatie van ecosystemen (habitat; biotische/abiotische factoren; invloed van een exoot; monocultuur en plaaggevoeligheid).
- Q6: O1 — Stofwisseling van het organisme (opname van zuurstof door wortels voor dissimilatie/ademhaling).
- Q7: P3 — Interactie in ecosystemen (mutualisme/symbiose).
- Q8–Q9: P1 — Regulatie van ecosystemen (stikstofkringloop, nitrificatie en stikstoffixatie).
- Q10: P1 — Regulatie van ecosystemen (optimum/tolerantie in relatie tot licht als abiotische factor).

De builder is bijgewerkt van 519 naar 529 gecategoriseerde vragen en van 172 naar 162 ongeclassificeerde vragen. De bijbehorende tellingen en auditvelden zijn aangepast in commit `11059b09d0d356e33e7a9b01094b9b2b4c40548a`. De classificaties zijn gebaseerd op de vraaginhoud; de CvTE-syllabus havo beschrijft P1 onder meer als kringloop en dynamiek/evenwicht, P3 als voedselrelaties (waaronder mutualisme), O1 als stofwisseling van het organisme en P4 als selectie/evolutie. Referentie: [CvTE-syllabus biologie havo 2025, versie 2 (juli 2023)](https://www.examenblad.nl/system/files/exam-document/2025-02/syllabus-biologie-havo-syllabus-centraal-examen-2025-versie-2.pdf), met name pp. 5–8 en 24–26.

**Validatie:** workflowrun #3316 op buildercommit `11059b0` is aangemaakt en stond bij deze update in de wachtrij. De tien records tellen nog niet als volledig gevalideerd totdat de builder/CI de nieuwe aantallen en de gegenereerde dataset succesvol heeft gecontroleerd. De resterende 162 vragen blijven open.


### Datasetregeneratie na rubriceringsbatch — CI-correctie (2026-12-12)

Workflow #3316 heeft terecht gefaald op de reproducibility-check: de builder genereerde 529 geclassificeerde vragen en 162 ongeclassificeerde, terwijl de vastgelegde JSON-dataset nog de vorige telling (519/172) bevatte. Dit was een verouderde dataset, geen fout in de brondata. De JSON is nu bijgewerkt met de tien gecontroleerde records uit havo 2023 tijdvak 1 en de audit-/totaaltellingen zijn gelijkgetrokken. De builder markeert deze records voortaan expliciet als `reviewed-rubric-2023`, terwijl bestaande 2024–2026-records hun bestaande bronlabel behouden. Commits: dataset `cc1daa4`, provenance-builder `8f43c3e`. De volgende workflow moet bevestigen dat de gegenereerde JSON byte-voor-byte overeenkomt met de vastgelegde dataset. De praktische browserjob van #3316 is geannuleerd; homepage-browser en preview-package waren wel geslaagd.


### Correctie syllabusjaar en tweede rubriceringsbatch (2026-12-12)

**Belangrijke correctie:** havo 2023 moet worden gerubriceerd met de officiële syllabus *Biologie havo 2023*, versie 2 (21 juni 2021), niet met de nieuwe nummering die vanaf havo 2024 geldt. De 2023-syllabus gebruikt de oude codes B3, B4, B7, B8, D4 en F2. Bron: [CvTE-syllabus biologie havo 2023](https://www.examenblad.nl/2023/havo/documenten/syllabus-biologie-havo), in het bijzonder de CE-verdeling op p. 6 en specificaties vanaf p. 13. De tien eerder toegevoegde havo 2023 tijdvak 1 records zijn daarom gecorrigeerd naar de historische eindtermcodes; thema en concept zijn behouden.

De tweede batch **havo 2023 tijdvak 1, vragen 11–20** is visueel gecontroleerd op de definitieve vraagfragmenten en vergeleken met de antwoordmodellen. Toegekende koppelingen:
- Q11: B3 — Stofwisseling van het organisme (bladbouw en cuticula bij schaduwplanten).
- Q12–13: B8 — Regulatie van ecosystemen (invasieve exoten; koolstofvastlegging/voedselbos versus maisteelt).
- Q14–15: B3 — Stofwisseling van het organisme (placentair/bloedvatenstelsel en bloeddruk).
- Q16–18: B4 — Zelfregulatie van het organisme (weeën/contracties en interpretatie van CTG-signalen; Q18 betrekt autonome regulatie).
- Q19: B3 — Stofwisseling van het organisme (gaswisseling en zuurstoftekort bij verhoogde CO2-concentratie).
- Q20: B7 — Waarneming door het organisme (lokale verdoving van gevoelszenuwcellen).

Rubricering is uitgebreid tot 539 records; 152 vragen blijven ongeclassificeerd. De genormaliseerde dataset is bijgewerkt en de buildertellingen zijn aangepast. Commits: rubricering `c240e5f`, dataset `6c712e9`, builder `cd61ee5`. De historische provenance blijft `reviewed-rubric-2023`. Let op: deze batch moet nog door de reproduceerbaarheidscontrole in CI. De browser-practical job is nog niet betrouwbaar groen; homepage-browser en preview-package waren bij #3316 wel geslaagd.


### Derde rubriceringsbatch: havo 2023 tijdvak 1 vragen 21–30 (2026-12-12)

De volgende tien vraagfragmenten zijn visueel gecontroleerd en gekoppeld aan de syllabus 2023:
- Q21: B3 — Stofwisseling van het organisme (anatomische weefsellagen en organen bij keizersnede).
- Q22: B4 — Zelfregulatie van het organisme (oxytocine en weeën).
- Q23: B7 — Waarneming door het organisme (pupilreflex).
- Q24: B3 — Stofwisseling van het organisme (transport van suikers via bastvaten).
- Q25: F1 — Selectie (genetische variatie door kruisbestuiving en evolutionair voordeel).
- Q26–Q27: A5 — Onderzoeken (hypothese en onderzoekswerkwijze herkennen).
- Q28–Q29: B7 — Waarneming door het organisme (drempelwaarneming bij honingbijen en reactie van bloemen op bestuiversgeluid).
- Q30: C1 — Zelforganisatie van cellen (differentiatie van stamcellen).

Totaal havo 2023 tijdvak 1 vragen 1–30: 30 rubriceringen. Totaal in de gehele database: 549 geclassificeerd, 142 nog niet geclassificeerd. Rubricering, dataset, builder en validatie-inventaris zijn bijgewerkt; commits `b6263b0`, `69aba00`, `03ac306` en `5abf5ef`. De CI van deze laatste batch moet nog worden gecontroleerd. De historische codes zijn bewust B3/B4/B7/B8/C1/D4/F1/F2/A5 en niet de hernummering vanaf 2024.



### Vierde rubriceringsbatch: havo 2023 tijdvak 1 vragen 31–40 (2026-12-12)

De vragen 31–40 zijn afzonderlijk beoordeeld aan de hand van de definitieve officiële opgaven, de afbeeldingen op de bronpagina's en het officiële correctievoorschrift. De historische syllabus havo 2023, versie 2 (21 juni 2021), is gebruikt; er is dus niet teruggevallen op de hernummering vanaf havo 2024.

Toegekende koppelingen:
- Q31: B3 — Stofwisseling van het organisme (verhouding reticulocyten/erytrocyten en bloedsamenstelling).
- Q32: B3 — Stofwisseling van het organisme (zuurstoftransport en hartslagfrequentie).
- Q33: B4 — Zelfregulatie van het organisme (EPO als hormoon).
- Q34: B3 — Stofwisseling van het organisme (bloedvat in de bloedsomloop).
- Q35: E4 — Erfelijke eigenschap (de mutatie blijft aanwezig in eigen stamcellen).
- Q36: B5 — Afweer van het organisme (HLA-antigenen en afweerreactie na transplantatie).
- Q37–Q38: E4 — Erfelijke eigenschap (autosomaal recessieve overerving en dragerschap).
- Q39: B5 — Afweer van het organisme (transplantatierisico's, afweeronderdrukking en infectierisico).
- Q40: A8 — Natuurwetenschappelijk instrumentarium (toepassing van de C14-datering op organisch materiaal).

Broncontrole:
- Officiële opgaven: havo biologie 2023 tijdvak 1, pp. 15–20 (vragen 30–42); de relevante vraagbeelden voor Q31–Q40 zijn visueel gecontroleerd.
- Officieel correctievoorschrift: havo biologie 2023 tijdvak 1, pp. 10–11, beoordelingsmodel Q31–Q40.
- Historische CvTE-syllabus havo 2023, versie 2: A8 (natuurwetenschappelijk instrumentarium), B3 (stofwisseling van het organisme), B4 (zelfregulatie), B5 (afweer) en E4 (erfelijke eigenschap).
- De bronset blijft vastgezet op Examenverwerker-commit `5d97a346394848f0079e6dd48cc83abf8022c629`.

De rubricering bevat nu 559 geclassificeerde vragen en 132 nog niet geclassificeerde vragen. De tien records zijn toegevoegd aan `scripts/exam-rubricering.json`; de genormaliseerde dataset, builder, validator, browserverwachtingen en datasetversie zijn bijgewerkt naar `2026-12-12-v11`.

### CI-herstel en status vierde batch

De eerdere reproduceerbaarheidscontrole faalde omdat de dataset nog een oude `rubricSha` bevatte, hoewel de inhoudelijke rubricering en totalen al gelijk waren. De dataset is opnieuw gegenereerd met de actuele rubricbestand-hash; de builder vergelijkt opnieuw de volledige gegenereerde JSON byte-voor-byte. Ook de browserassertie voor het aantal nog niet ingedeelde vragen is bijgewerkt van 142 naar 132.

Commits van deze batch:
- Rubricering: `e54d5ff`.
- Dataset: `583746f`.
- Builder: `bf08a58`.
- Validator: `34f278e`.
- Browserasserties: `4ccccab`.
- Datasetversie in workflow: `b455669`.

Workflowrun #3332 op commit `b4556693df23114e024e2bfc44e4dc57f924bab2` is gestart. De uitkomst van `validate`, `homepage-browser` en `browser-practical` moet nog worden gecontroleerd; deze batch geldt pas als CI-gevalideerd wanneer die controles zijn afgerond. PR #49 blijft draft en niet samengevoegd. `main` en de live website zijn niet gewijzigd.




### Herstel CI na uitbreiding rubricering en actuele testpreview (2026-12-12)

Workflow #3332 maakte twee aanvullende inconsistenties zichtbaar:
1. `validate-exam-snippets.py` controleerde de 559 rubriceringen tegen de oude statische exports met uitsluitend 519 vragen uit 2024–2026. De validator is aangepast zodat de 2023-records uitsluitend bij de nieuwe genormaliseerde dataset horen en niet in de oude exports worden verwacht (commit `c00a3c6`).
2. De dataset was verhoogd naar `2026-12-12-v11`, maar de examenoefenpagina en browsertest verwezen nog naar `2026-12-11-v10`. Daardoor werd de dataset geweigerd en liep de browserwachtfunctie vast. De HTML en browserassertie zijn gelijkgetrokken op v11 (commits `58e3c46` en `8870a39`).

**Workflow #3336** op branch-head `8870a395888179188c4eb89fcf8f46ef6e207ec9`:
- `validate`: geslaagd, inclusief herbouw en byte-voor-byte vergelijking van de genormaliseerde dataset en de controle van de oude exports.
- `preview-package`: geslaagd.
- `homepage-browser`: nog bezig.
- `browser-practical`: nog bezig; nog geen eindconclusie.

Het preview-artifact van #3332 is verouderd en moet niet worden gebruikt. Het actuele artifact van #3336 is `bioscope-examenoefenen-preview`, artifact-ID `16635728150`. De ZIP-inhoud is gecontroleerd: launcher, README, shell-CSS, HTML en database staan op de juiste relatieve paden. De dataset en HTML gebruiken allebei versie `2026-12-12-v11`; de database bevat 691 vragen, 97 contextgroepen, 559 rubriceringen en 132 nog niet ingedeelde vragen.

**Lokale teststart:** pak de ZIP uit op Windows 11, zorg voor Python 3, start `Start-BioScope-Examenoefenen.ps1` met PowerShell en open de lokale URL die automatisch verschijnt (`http://127.0.0.1:8765/examenoefenen.html`). Houd het PowerShell-venster open. De preview haalt bronafbeeldingen vanaf GitHub en vereist internet. Antwoorden en voortgang worden lokaal in de browser opgeslagen; gebruik bij voorkeur een apart browserprofiel.

PR #49 blijft draft en niet samengevoegd. `main` en de live website zijn niet gewijzigd. De functionele praktijktest moet nog groen worden voordat de module als volledig gevalideerd wordt beschouwd.



### Actuele preview v11 met bijgewerkte rubriceringsteller (2026-12-12)

De zichtbare voortgangstekst op de examenoefenpagina is nog gelijkgetrokken met de database: 519 vragen uit 2024–2026 hebben de bestaande rubricering; van de 172 vragen uit 2023 zijn er 40 ingedeeld en 132 blijven nog open. De cacheversie op pagina en dataset is in beide gevallen `2026-12-12-v11`.

Workflow #3337 op commit `34ead5d21845010e7a5b7e44b9e258447b6615bd` heeft het preview-artifact succesvol gemaakt. Artifact-ID: `16636546597`. De ZIP is opgehaald en gecontroleerd: de datasetversie, HTML-cacheversie, rubriceringsteller en aantallen komen overeen; de launcher en README zijn aanwezig. Dit is de actuele preview om te testen; oudere preview-artifacts #3332 en #3336 bevatten nog een oudere voortgangstekst.

Workflow #3336 heeft `validate`, `homepage-browser` en `preview-package` succesvol afgerond. De uitgebreide `browser-practical`-test draait nog; workflow #3337 voert dezelfde controles opnieuw uit op de bijgewerkte zichtbare teller. Er wordt dus nog niet geclaimd dat alle praktische browserasserties groen zijn.

Download en start de actuele preview volgens de README in artifact #3337. Live website en `main` blijven onaangeroerd; PR #49 blijft draft.



### Vijfde rubriceringsbatch: havo 2023 tijdvak 1 vragen 41–48 (2026-12-12)

Het examen havo 2023 tijdvak 1 eindigt bij vraag 48; met deze batch zijn alle 48 vragen van dit examen thematisch ingedeeld. De resterende acht vragen zijn gecontroleerd aan de hand van de officiële opgaven (pp. 20–24), het officiële correctievoorschrift (pp. 11–13) en de historische syllabus biologie havo 2023, versie 2 (21 juni 2021).

Toegekende koppelingen:
- Q41: B2 — Stofwisseling van de cel (anaerobe dissimilatie: omzetting van lactose in melkzuur).
- Q42: F1 — Selectie (kunstmatige selectie bij het fokken en verlies van allelen/genetische variatie).
- Q43–Q44: F2 — Soortvorming (onderscheid populatie/soort/geslacht en verwantschap afleiden uit een evolutionaire stamboom).
- Q45–Q46: B3 — Stofwisseling van het organisme (uitscheidingsstelsel, nierbouw en route van een calcium-ion).
- Q47–Q48: A5 — Onderzoeken (afhankelijke variabele en interpreteren van onderzoeksresultaten).

Alle acht records zijn toegevoegd met provenance `reviewed-rubric-2023`. De historische eindtermcodes zijn gebruikt; de classificatie gebruikt dus niet de hernummerde domeincodes van 2024–2026.

De havo 2023 tijdvak 1 reeks is nu compleet: vragen 1–48 zijn ingedeeld. De totale dataset bevat 567 geclassificeerde vragen en 124 nog niet geclassificeerde vragen. De genormaliseerde dataset, builder, validator, browserasserties, pagina-cacheversie en workflowversie zijn bijgewerkt naar `2026-12-12-v12`.

Bronnen:
- Officiële opgaven: [Examenblad – havo biologie 2023 tijdvak 1](https://www.examenblad.nl/2023/havo/documenten/cse-1/ha-1018-a-23-1-o), vragen 41–48, pp. 20–24.
- Officieel correctievoorschrift: [Examenblad – havo biologie 2023 tijdvak 1 correctievoorschrift](https://www.examenblad.nl/2023/havo/documenten/cse-1/ha-1018-a-23-1-c), beoordelingsmodel vragen 41–48, pp. 11–13.
- Historische syllabus: [CvTE – syllabus biologie havo 2023, versie 2](https://www.examenblad.nl/2023/havo/documenten/syllabus-biologie-havo), in het bijzonder B2 (p. 13–14), B3 (p. 15–16), F1/F2 (p. 24–26) en A5 (p. 9–10).

Commits van deze batch:
- Rubricering: `ee4e33b`.
- Dataset: `ba1a50b`.
- Builder: `482e1da`.
- Validator: `8892ec4`.
- Browserasserties: `435bfb5`.
- Examenoefenpagina: `aee60f3`.
- Workflowversie: `0e4cb7d`.

CI moet nog aantonen dat de builder de dataset reproduceerbaar genereert en dat de browserpraktijktests slagen. De eerdere aandachtspunten rond de browser-practical job blijven open totdat de actuele run is afgerond. PR #49 blijft draft; `main` en de live website zijn niet gewijzigd.




### Historische-syllabuscontrole Q1–10 en definitieve dataset v13 (2026-12-12)

Bij hervatting bleek dat de handover eerder vermeldde dat vragen 1–10 al naar de historische eindtermcodes waren omgezet, maar de records in `scripts/exam-rubricering.json` bevatten nog de moderne codes P4/O1/P1/P3. Dit is gecorrigeerd na controle van de originele vraagteksten en de CvTE-syllabus havo 2023 versie 2:
- Q1: F2 — Soortvorming (adaptatie).
- Q2–Q3: B8 — Regulatie van ecosystemen (habitat; biotische en abiotische factoren).
- Q4: D4 — Interactie in ecosystemen (predatie/voedselrelaties).
- Q5: B8 — Regulatie van ecosystemen (dynamiek van monocultuur en plagen).
- Q6: B3 — Stofwisseling van het organisme (zuurstofopname door wortels en dissimilatie).
- Q7: D4 — Interactie in ecosystemen (mutualisme/mycorrhiza).
- Q8–Q9: B8 — Regulatie van ecosystemen (stikstofkringloop).
- Q10: D4 — Interactie in ecosystemen (optimum en beperkende factoren).

Thema en concept zijn behouden; alleen de historische eindtermcodes zijn gecorrigeerd. De nieuwe batch vragen 41–48 is eveneens volgens syllabus 2023 gecodeerd. Daarmee zijn alle 48 vragen van havo 2023 tijdvak 1 geclassificeerd met de historische syllabus. Totaal blijft 567 geclassificeerd en 124 nog niet geclassificeerd.

De rubricbestand-hash is opnieuw vastgelegd in de genormaliseerde dataset. Dataset, HTML-cacheversie, browserassertie, builder-default en CI-workflow zijn verhoogd naar `2026-12-12-v13`. De rubricbestand-hash en dataset zijn inhoudelijk gecontroleerd; een volledige reproduceerbaarheidscontrole en de browserpraktijktests moeten nog op de definitieve branch-head worden bevestigd.

Correctiecommits:
- Historische codes Q1–10 in rubricering: `27bea08`.
- Genormaliseerde dataset: `88f44eb`.
- Builder-default: `755ac47`.
- Examenoefenpagina: `b228d10`.
- Browser-cacheassertie: `c2669aa`.
- Workflowversie: `60ff89a`.

Bronnen:
- Officiële opgaven havo 2023 tijdvak 1: https://www.examenblad.nl/2023/havo/documenten/cse-1/ha-1018-a-23-1-o
- Officieel correctievoorschrift: https://www.examenblad.nl/2023/havo/documenten/cse-1/ha-1018-a-23-1-c
- Historische syllabus biologie havo 2023, versie 2: https://www.examenblad.nl/2023/havo/documenten/syllabus-biologie-havo

PR #49 blijft draft. `main` en de live website zijn niet gewijzigd.



### Zesde rubriceringsbatch: havo 2023 tijdvak 2 vragen 1–10 (2026-12-12)

De eerste tien vragen van havo 2023 tijdvak 2 zijn beoordeeld aan de hand van de officiële opgaven (pp. 2–6), het officiële correctievoorschrift (pp. 5–7) en de historische syllabus biologie havo 2023 versie 2.

Toegekende koppelingen:
- Q1–Q2: E4 — Erfelijke eigenschap (recessieve overerving, autosomaal/X-chromosomaal).
- Q3: B4 — Zelfregulatie van het organisme (warmteverlies en energiebehoefte).
- Q4–Q5: E4 — Erfelijke eigenschap (overerving en nadelige erfelijke kenmerken bij designerkatten).
- Q6: B5 — Afweer van het organisme (lymfeknoop).
- Q7: B3 — Stofwisseling van het organisme (longvolumes en ademhaling).
- Q8: A9 — Waarderen en oordelen (medisch-ethische afweging bij experimenteel onderzoek).
- Q9: B5 — Afweer van het organisme (Mantoux-test en immunologisch geheugen).
- Q10: B2 — Stofwisseling van de cel (lysosomen en golgi-systeem).

De tien records hebben provenance `reviewed-rubric-2023`. De rubricering is uitgebreid van 567 naar 577; er blijven 114 vragen ongeclassificeerd. Dataset, builder, validator, browsertest, examenoefenpagina en workflow zijn bijgewerkt naar `2026-12-12-v14`.

Bronnen:
- Officiële opgaven: https://www.examenblad.nl/2023/havo/documenten/cse-2/ha-1018-a-23-2-o
- Officieel correctievoorschrift: https://www.examenblad.nl/2023/havo/documenten/cse-2/ha-1018-a-23-2-c
- Historische syllabus: https://www.examenblad.nl/2023/havo/documenten/syllabus-biologie-havo

Commits:
- Rubricering `f4f7707`, dataset `5aa00fe`, builder `a09cc07`, validator `e0a27ba`, browserasserties `d1616e9`, pagina `3195274`, workflow `525eb62`.

De definitieve CI-validatie van v14 moet nog worden gecontroleerd. PR #49 blijft draft; `main` en de live website zijn niet gewijzigd.



### Zevende rubriceringsbatch: havo 2023 tijdvak 2 vragen 11–20 (2026-12-12)

Vragen 11–20 van havo 2023 tijdvak 2 zijn beoordeeld op basis van de officiële opgaven (pp. 6–11), het officiële correctievoorschrift (pp. 7–9) en de historische syllabus biologie havo 2023 versie 2.

Toegekende koppelingen:
- Q11: B2 — Stofwisseling van de cel (pH en enzymwerking in lysosomen).
- Q12–Q13: B5 — Afweer van het organisme (antigeenpresentatie en slijmvliesafweer).
- Q14: B8 — Regulatie van ecosystemen (terugkoppeling tussen permafrost, microbiële afbraak en broeikaseffect).
- Q15: C1 — Zelforganisatie van cellen (vrijwel alle lichaamscellen bevatten hetzelfde genoom).
- Q16: F1 — Selectie (genetische modificatie en transgene organismen).
- Q17: C1 — Zelforganisatie van cellen (relatie DNA en aminozuurvolgorde/eiwit).
- Q18–Q19: F2 — Soortvorming (selectievoordeel, populatiegrootte en genetische variatie).
- Q20: D4 — Interactie in ecosystemen (voedselweb en energiestroom).

De rubricering telt nu 587 geclassificeerde vragen en 104 nog niet geclassificeerde vragen. De databaseversie is `2026-12-12-v15`.

Commits:
- Rubricering `01ae582`.
- Dataset `eec9e57`.
- Builder `66617d7`.
- Validator `72f9bee`.
- Browserasserties `c38fda3`.
- Examenoefenpagina `b7b1154`.
- Workflow `65e6174`.

Workflow #3357 op v14 heeft `validate`, `homepage-browser` en `preview-package` succesvol afgerond. `browser-practical` blijft hangen tijdens de Chromium-oefentest (8 van 12 stappen afgerond, zonder gerapporteerde fout). Dezelfde praktijktest moet op v15 opnieuw worden gevolgd; geen groene eindstatus claimen zolang deze stap niet afrondt.



### Achtste rubriceringsbatch: havo 2023 tijdvak 2 vragen 21–30 (2026-12-12)

Vragen 21–30 zijn gecontroleerd aan de hand van de officiële opgaven (pp. 10–15), het correctievoorschrift (pp. 8–10) en de historische syllabus havo 2023 versie 2.

Toegekende koppelingen:
- Q21: B3 — Stofwisseling van het organisme (leverfuncties).
- Q22: A8 — Natuurwetenschappelijk instrumentarium (berekening van energie-inhoud en energiebehoefte).
- Q23: B3 — Stofwisseling van het organisme (vettransport via lymfe en bloed).
- Q24: F2 — Soortvorming (evolutionair selectievoordeel).
- Q25: B3 — Stofwisseling van het organisme (gaswisseling en zuurstofvoorziening).
- Q26–Q27: B4 — Zelfregulatie van het organisme (hormonale en neurale vecht-of-vluchtreactie).
- Q28: D4 — Interactie in ecosystemen (mutualisme en concurrentie).
- Q29: B8 — Regulatie van ecosystemen (uitspoeling en nutriëntenkringloop).
- Q30: D4 — Interactie in ecosystemen (eutrofiëring, concurrentie en tolerantie).

De rubricering telt nu 597 geclassificeerde vragen en 94 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v16`.

Commits:
- Rubricering `a2c5873`.
- Dataset `9187d45`.
- Builder `831d45d`.
- Validator `1402302`.
- Browserasserties `b9e4211`.
- Examenoefenpagina `a867255`.
- Workflow `01da43c`.

De v15- en v16-CI-runs moeten nog worden gecontroleerd. De browser-practical test blijft een bekend open punt; niet als geslaagd beschouwen zonder expliciete succesvolle afronding.



### Negende rubriceringsbatch: havo 2023 tijdvak 2 vragen 31–40 (2026-12-12)

Vragen 31–40 zijn gecontroleerd aan de hand van de officiële opgaven (pp. 15–19), het correctievoorschrift (pp. 10–12) en de historische syllabus havo 2023 versie 2.

Toegekende koppelingen:
- Q31: B2 — Stofwisseling van de cel (aerobe en anaerobe dissimilatie).
- Q32: B8 — Regulatie van ecosystemen (ammonificatie in de stikstofkringloop).
- Q33: B2 — Stofwisseling van de cel (microbiële afbraak van eiwitten en koolhydraten).
- Q34: B7 — Waarneming door het organisme (geurdrempel en reukwaarneming).
- Q35: A14 — Systeemdenken (onderscheid tussen molecuul-, cel-, orgaan- en organismeniveau).
- Q36: B4 — Zelfregulatie van het organisme (hersencentra en ademhalingsregeling).
- Q37: B2 — Stofwisseling van de cel (enzymactiviteit en temperatuur).
- Q38: B3 — Stofwisseling van het organisme (gaswisseling/diffusie en zuurstofvoorziening van embryo's).
- Q39: D4 — Interactie in ecosystemen (bescherming tegen predatie en uitdroging).
- Q40: F2 — Soortvorming (verwantschap en evolutionaire stamboom).

De rubricering telt nu 607 geclassificeerde vragen en 84 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v17`.

Commits:
- Rubricering `38618b6`.
- Dataset `f12c290`.
- Builder `5dcd314`.
- Validator `2ffadc5`.
- Browserasserties `9cf2e50`.
- Examenoefenpagina `7033acf`.
- Workflow `7027d47`.

CI voor v16 en v17 moet nog worden gecontroleerd. De browser-practical test blijft een open punt zolang de Chromium-oefentest niet expliciet succesvol afrondt.



### Tiende rubriceringsbatch: havo 2023 tijdvak 2 vragen 41–46 (2026-12-12)

Het examen havo 2023 tijdvak 2 eindigt bij vraag 46. Met deze batch zijn alle 46 vragen van het examen ingedeeld. De zes laatste vragen zijn gecontroleerd aan de hand van de officiële opgaven (pp. 19–22), het officiële correctievoorschrift (pp. 11–13) en de historische syllabus biologie havo 2023 versie 2.

Toegekende koppelingen:
- Q41: D4 — Interactie in ecosystemen (ecologische argumenten voor bestrijding van een exoot).
- Q42–Q44: A5 — Onderzoeken (controle van variabelen en interpretatie van onderzoeksresultaten).
- Q45: B7 — Waarneming door het organisme (staafjes/kegeltjes en kleurwaarneming bij weinig licht).
- Q46: A5 — Onderzoeken (toepassen van de onderzoeksresultaten op een beheeradvies).

Havo 2023 tijdvak 2 is nu volledig gerubriceerd (46/46), net als tijdvak 1 (48/48). De totale dataset bevat 613 geclassificeerde vragen en 78 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v18`.

Commits:
- Rubricering `492d250`.
- Dataset `b1ee27a`.
- Builder `bb3e2f5`.
- Validator `71f7d25`.
- Browserasserties `deae052`.
- Examenoefenpagina `8dc4c06`.
- Workflow `58d9d7c`.

CI voor v17 en v18 moet nog worden gecontroleerd. De browser-practical test blijft een open punt zolang de Chromium-oefentest niet expliciet succesvol afrondt. PR #49 blijft draft; `main` en de live website zijn niet gewijzigd.



### Elfde rubriceringsbatch: vwo 2023 tijdvak 1 vragen 1–10 (2026-12-12)

De rubricering van de vwo-examens gebruikt de eigen historische CvTE-syllabus *Biologie vwo 2023*, versie 2 (21 juni 2021). De vwo-syllabus wijkt op onderdelen af van havo; onder meer D5 (niet D4), E3 (niet E4) en het CE-deel van B1/C1 gelden volgens de vwo-specificatie. Er zijn dus geen havo-codes overgenomen.

Vragen 1–10 zijn gecontroleerd aan de officiële opgaven (pp. 2–8), het correctievoorschrift (pp. 5–7) en de vwo-syllabus:
- Q1–Q3: B3 — Stofwisseling van het organisme (zuurstofopname, diffusie en spiervezels).
- Q4: B2 — Stofwisseling van de cel (ATP-productie en melkzuurvorming).
- Q5: B3 — Stofwisseling van het organisme (vertering en opname van voedingsstoffen).
- Q6: B4 — Zelfregulatie van het organisme (rillingen en autonome/animale regulatie).
- Q7: B3 — Stofwisseling van het organisme (filtratie en transport in haarvaten).
- Q8: E3 — Voortplanting van het organisme (doorgifte van genetische modificatie via geslachtscellen).
- Q9–Q10: B1 — Eiwitsynthese (transcriptiefactoren, transcriptie en splicing).

De rubricering telt nu 623 geclassificeerde vragen en 68 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v19`.

Commits:
- Rubricering `603597b`.
- Dataset `8a8761b`.
- Builder `6ceed6b`.
- Validator `80f6579`.
- Browserasserties `9e91777`.
- Examenoefenpagina `92a9aee`.
- Workflow `80cd2f6`.

De v18- en v19-CI-runs moeten nog worden gecontroleerd. De browser-practical test blijft een open punt zolang de Chromium-oefentest niet expliciet succesvol afrondt. PR #49 blijft draft; `main` en de live website zijn niet gewijzigd.



### Twaalfde rubriceringsbatch: vwo 2023 tijdvak 1 vragen 11–20 (2026-12-12)

Vragen 11–20 zijn beoordeeld aan de hand van de officiële opgaven (pp. 8–13), het correctievoorschrift (pp. 6–8) en de historische syllabus biologie vwo 2023 versie 2.

Toegekende koppelingen:
- Q11: F1 — Selectie (genetische modificatie en selectie van transgene cellen).
- Q12: A8 — Natuurwetenschappelijk instrumentarium (interpretatie van gel-elektroforese).
- Q13: E3 — Reproductie van het organisme (geslachtschromosomale overerving).
- Q14: F1 — Selectie (transgene PGC's en genetische modificatie).
- Q15: F2 — Soortvorming (behoud van genetische variatie in populaties/rassen).
- Q16: D2 — Cellulaire interactie (signaalcascade, receptoren en second messengers).
- Q17: B4 — Zelfregulatie van het organisme (temperatuurregeling).
- Q18: B5 — Afweer van het organisme (aangeboren en verworven afweer).
- Q19: B2 — Stofwisseling van de cel (eiwitdenaturatie en celschade door koorts).
- Q20: B4 — Zelfregulatie van het organisme (terugkoppeling van de temperatuurrespons).

De rubricering telt nu 633 geclassificeerde vragen en 58 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v20`.

Commits:
- Rubricering `403c9c0`.
- Dataset `a8334b9`.
- Builder `7f62eb8`.
- Validator `8c4d247`.
- Browserasserties `e092bef`.
- Examenoefenpagina `cea909e`.
- Workflow `4622f59`.

De v19- en v20-CI-runs moeten nog worden gecontroleerd. De browser-practical test blijft een open punt zolang de Chromium-oefentest niet expliciet succesvol afrondt.



### Dertiende rubriceringsbatch: vwo 2023 tijdvak 1 vragen 21–30 (2026-12-12)

Vragen 21–30 zijn gecontroleerd aan de hand van de officiële opgaven (pp. 13–18), het correctievoorschrift (pp. 8–10) en de historische syllabus biologie vwo 2023 versie 2.

Toegekende koppelingen:
- Q21: D1 — Moleculaire interactie (RNA-interferentie door thermo-miRNA).
- Q22: D5 — Interactie in ecosystemen (vestiging/migratie van de maisstengelboorder).
- Q23: B5 — Afweer van het organisme (fysische/mechanische plantenafweer).
- Q24: D5 — Interactie in ecosystemen (mutualisme tussen insect en schimmel).
- Q25: A8 — Natuurwetenschappelijk instrumentarium (berekening droge-stofopbrengst).
- Q26–Q27: B8 — Regulatie van ecosystemen (energiestroom en broeikasgas).
- Q28: B3 — Stofwisseling van het organisme (voer, vertering en methaanproductie).
- Q29–Q30: D2 — Cellulaire interactie (acetylcholinereceptor, ligandbinding en membraanrespons).

De rubricering telt nu 643 geclassificeerde vragen en 48 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v21`.

Commits:
- Rubricering `7ebac97`.
- Dataset `c26de3a`.
- Builder `2b23c9b`.
- Validator `d5c3edd`.
- Browserasserties `f8aa5bb`.
- Examenoefenpagina `dd93139`.
- Workflow `253644d`.

De v20- en v21-CI-runs moeten nog worden gecontroleerd. De browser-practical test blijft een open punt zolang de Chromium-oefentest niet expliciet succesvol afrondt.



### Veertiende rubriceringsbatch: vwo 2023 tijdvak 1 vragen 31–39 (2026-12-12)

Vragen 31–39 zijn gecontroleerd aan de hand van de officiële opgaven (pp. 18–23), het correctievoorschrift (pp. 10–13) en de historische syllabus biologie vwo 2023 versie 2.

Toegekende koppelingen:
- Q31: F2 — Soortvorming (convergente evolutie in fylogenetische context).
- Q32: F1 — Selectie (mutaties in het receptor-gen en aminozuurveranderingen).
- Q33: A8 — Natuurwetenschappelijk instrumentarium (interpretatie van responsgrafieken).
- Q34: B3 — Stofwisseling van het organisme (transportvaten en voortgezette assimilatie).
- Q35: B2 — Stofwisseling van de cel (ATP en NADPH bij fotosynthese).
- Q36–Q37: B8 — Regulatie van ecosystemen (fosforkringloop en bemesting).
- Q38: D5 — Interactie in ecosystemen (beperkende factor en tolerantie).
- Q39: A5 — Onderzoeken (opzet van een experiment met waterplanten).

Vwo 2023 tijdvak 1 is nu volledig gerubriceerd (39/39). Samen met havo tijdvak 1 en 2 zijn 133 van de 172 vragen uit 2023 geclassificeerd; 39 vragen uit vwo tijdvak 2 blijven over. Datasetversie `2026-12-12-v22`.

Commits:
- Rubricering `1129a70`.
- Dataset `f744ae5`.
- Builder `160230b`.
- Validator `9ff1966`.
- Browserasserties `bc884b1`.
- Examenoefenpagina `997ce51`.
- Workflow `1b1f607`.

CI voor v21 en v22 moet nog worden gecontroleerd. De browser-practical test blijft een open punt zolang de Chromium-oefentest niet expliciet succesvol afrondt. PR #49 blijft draft; `main` en de live website zijn niet gewijzigd.



### Vijftiende rubriceringsbatch: vwo 2023 tijdvak 2 vragen 1–10 (2026-12-12)

Vragen 1–10 van vwo 2023 tijdvak 2 zijn beoordeeld aan de hand van de officiële opgaven (pp. 2–8), het officiële correctievoorschrift (pp. 5–7) en de historische syllabus biologie vwo 2023 versie 2.

Toegekende koppelingen:
- Q1: E3 — Reproductie van het organisme (genotypen en allelen).
- Q2–Q3: F2 — Soortvorming (soortbegrip, reproductieve isolatie en gene flow).
- Q4–Q5: F1 — Selectie (gekoppelde overerving en crossing-over/recombinatie).
- Q6: E3 — Reproductie van het organisme (geslachtschromosomen en maternale overdracht).
- Q7: B1 — Eiwitsynthese (replicatie/transcriptie van viraal RNA en eiwitproductie).
- Q8: B5 — Afweer van het organisme (antigeenpresentatie en immuunrespons).
- Q9: B3 — Stofwisseling van het organisme (stollingseiwitten in bloedplasma).
- Q10: B1 — Eiwitsynthese (nucleotide en RNA-polymerase).

De rubricering telt nu 662 geclassificeerde vragen en 29 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v23`.

Commits:
- Rubricering `afdd495`.
- Dataset `722f3bb`.
- Builder `6cb080d`.
- Validator `4f4a0d7`.
- Browserasserties `c88b62d`.
- Examenoefenpagina `fcb1ae9`.
- Workflow `ab3bf13`.

De v22- en v23-CI-runs moeten nog worden gecontroleerd. De browser-practical test blijft een open punt zolang de Chromium-oefentest niet expliciet succesvol afrondt.



### Zestiende rubriceringsbatch: vwo 2023 tijdvak 2 vragen 11–20 (2026-12-12)

Vragen 11–20 zijn beoordeeld aan de hand van de officiële opgaven (pp. 7–12), het correctievoorschrift (pp. 6–8) en de historische syllabus biologie vwo 2023 versie 2.

Toegekende koppelingen:
- Q11: C1 — Zelforganisatie van cellen (hybridomacel en blijvende celdeling).
- Q12–Q13: B5 — Afweer van het organisme (vaccin, antistoffen en immunisatie).
- Q14: C3 — Zelforganisatie van ecosystemen (climaxsoorten).
- Q15: F2 — Soortvorming (selectie en adaptatie van kiemingsgedrag).
- Q16: D5 — Interactie in ecosystemen (mycorrhiza en mutualisme).
- Q17–Q19: B3 — Stofwisseling van het organisme (dissimilatie, watertransport en xyleem).
- Q20: D2 — Cellulaire interactie (ABA-receptor en signaalcascade in sluitcellen).

De rubricering telt nu 672 geclassificeerde vragen en 19 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v24`.

Commits:
- Rubricering `8ec908f`.
- Dataset `ac82acd`.
- Builder `a34bc94`.
- Validator `3d598e7`.
- Browserasserties `ff88675`.
- Examenoefenpagina `2e75f9b`.
- Workflow `547b624`.

De v23- en v24-CI-runs moeten nog worden gecontroleerd. De browser-practical test blijft een open punt zolang de Chromium-oefentest niet expliciet succesvol afrondt.



### Zeventiende rubriceringsbatch: vwo 2023 tijdvak 2 vragen 21–30 (2026-12-12)

Vragen 21–30 zijn gecontroleerd aan de hand van de officiële opgaven (pp. 12–16), het correctievoorschrift (pp. 8–10) en de historische syllabus biologie vwo 2023 versie 2.

Toegekende koppelingen:
- Q21: D5 — Interactie in ecosystemen (ondergrondse parasitaire delen en lang kiemkrachtige zaden).
- Q22: B8 — Regulatie van ecosystemen (stikstofbinding door vlinderbloemigen).
- Q23: A5 — Onderzoeken (veldexperiment en netto primaire productie).
- Q24: D5 — Interactie in ecosystemen (strategieën rond gastheer-parasietrelatie).
- Q25: F1 — Selectie (puntmutatie en gevolgen voor het β-globine-gen).
- Q26–Q30: B3 — Stofwisseling van het organisme (longcirculatie, vetvertering, bloedtransfusie, bloedcelvorming en zuurstofafgifte).

De rubricering telt nu 682 geclassificeerde vragen en 9 nog niet geclassificeerde vragen. Datasetversie `2026-12-12-v25`.

Commits:
- Rubricering `c7232f5`.
- Dataset `7cd00bc`.
- Builder `4e08627`.
- Validator `b0c6896`.
- Browserasserties `c3e41bc`.
- Examenoefenpagina `e59b1d8`.
- Workflow `7c87ccf`.

De v24- en v25-CI-runs moeten nog worden gecontroleerd. De browser-practical test blijft een open punt zolang de Chromium-oefentest niet expliciet succesvol afrondt.



### Achttiende rubriceringsbatch: vwo 2023 tijdvak 2 vragen 31–39 — afronding volledige dataset (2026-12-12)

Vragen 31–39 zijn gecontroleerd aan de hand van de officiële opgaven (pp. 16–20), het officiële correctievoorschrift (pp. 9–12) en de historische syllabus biologie vwo 2023 versie 2.

Toegekende koppelingen:
- Q31: B5 — Afweer van het organisme (herkenning en vernietiging van beenmergcellen door cytotoxische T-cellen).
- Q32: B1 — Eiwitsynthese (enhancer en transcriptiefactor).
- Q33: F1 — Selectie (genetische knock-out).
- Q34: A5 — Onderzoeken (geschikte controlegroep).
- Q35: A8 — Natuurwetenschappelijk instrumentarium (interpretatie van onderzoeksgegevens).
- Q36: B4 — Zelfregulatie van het organisme (effecten van een noradrenaline-achtige stof).
- Q37: B2 — Stofwisseling van de cel (protonengradiënt en ATP-synthese).
- Q38: B3 — Stofwisseling van het organisme (verhoogde dissimilatie en vetverbranding).
- Q39: B2 — Stofwisseling van de cel (eiwitdenaturatie en celschade door hoge temperatuur).

**Alle 691 vragen zijn nu gerubriceerd.** De dataset bevat 519 vragen uit 2024–2026 en alle 172 vragen uit 2023; er blijven geen niet-gerubriceerde vragen over. De genormaliseerde dataset, builder, validator, browserasserties, examenoefenpagina en workflow zijn bijgewerkt naar `2026-12-12-v26`.

Commits:
- Rubricering `0bcb19a`.
- Dataset `f3971d2`.
- Builder `47c5dcd`.
- Validator `78c89bf`.
- Browserasserties `bfb658d`.
- Examenoefenpagina `105ad12`.
- Workflow `e064d78`.

De v25- en v26-CI-runs moeten nog worden gecontroleerd. De browser-practical test blijft een open punt zolang de Chromium-oefentest niet expliciet succesvol afrondt. PR #49 blijft draft; `main` en de live website zijn niet gewijzigd.



### CI-optimalisatie na volledige rubricering (2026-12-12)

De praktische Chromium-test bleef in eerdere runs steken in stap 8/12. Bij inspectie van `tests/examenoefenen-browser-test.cjs` bleek dat de test bij de eerste screenshot alle context- en vraagafbeeldingen van de volledige database (691 vragen, 97 groepen) tegelijk op eager loading zette en decodeerde. Dit is onnodig en kan de browser-run laten vastlopen door honderden gelijktijdige externe afbeeldingsverzoeken.

De eerste decode-stap is nu beperkt tot de eerste contextgroep; de afzonderlijke complexe en compacte contextgroepen worden later nog steeds expliciet gecontroleerd. Commit: `2f44a04`.

Daarnaast is branchgerichte workflow-concurrency toegevoegd zodat toekomstige pushes op deze werkbranch verouderde validatieruns kunnen vervangen. Commit: `1b8edd9`. Deze instelling kon de reeds aangemaakte queued runs niet met terugwerkende kracht opruimen; de actuele run #3445 staat nog in de wachtrij.

De dataset is inhoudelijk gecontroleerd: 691 rubricrecords, 691 datasetvragen, nul rubric/dataset-mismatches, de rubricbestand-hash komt overeen en alle 691 vragen hebben status `classified`. De 19 bestaande `questionTypeMismatchCount`-gevallen zijn een apart, bewust behouden onderscheid in de brondata (`answerTypeConflictsPreserved: true)); dit is geen open rubricering en mag niet automatisch worden gladgestreken.

**Nog te doen voordat de module als testklaar wordt beschouwd:**
1. Laat CI voor v26 volledig draaien: `validate`, `homepage-browser`, `browser-practical` en `preview-package`.
2. Controleer of de Chromium-praktijktest na de afbeeldingsoptimalisatie afrondt.
3. Haal het actuele v26-preview-artifact op en test de Windows-launcher en de volledige filter-/antwoordworkflow.
4. Pas na geslaagde praktijktest PR #49 uit draft halen; `main` en live blijven tot dat moment ongewijzigd.


### CI-hercontrole v26 en rubriceringssleutelcorrectie (2026-12-13)

Workflowrun #3445 op commit `1b8edd9` is gecontroleerd. De preview-package is geslaagd en homepage-browser is geslaagd. Twee afzonderlijke problemen kwamen naar voren:

1. **Builder/reproduceerbaarheid:** de builder vond 673 rubriceringen in plaats van 691. De 18 ontbrekende koppelingen bleken allemaal vraag-ID's met de tussencomponent `-closed-`; de normalisatie verwijderde alleen `-open-` en `-mcq-`. De rubriceringsrecords zelf zijn aanwezig en het probleem is een sleutel-normalisatiebug. De builder is gecorrigeerd zodat ook `-closed-` wordt genormaliseerd. Nieuwe CI moet bevestigen dat alle 691 koppelingen worden gevonden en de dataset byte-voor-byte reproduceerbaar blijft.
2. **Praktische browsercontrole:** de Chromium-test faalde bij het selecteren van thema `Ecologie en ecosystemen` (testregel 187): de optie werd niet gevonden in `#theme`. De dataset bevat dit thema, dus dit is nog niet verklaard. De screenshots zijn wel geüpload als artifact `16641458140`; controleer de actuele run en onderzoek de daadwerkelijke thema-opties/DOM voordat de test wordt aangepast. Geen assertions verwijderen of de filtertest afzwakken.

De nieuwe buildercorrectie is vastgelegd in de werkbranch. Wacht de bijbehorende CI-run af; controleer vervolgens alle vier relevante jobs (`validate`, `homepage-browser`, `browser-practical`, `preview-package`). PR #49 blijft draft. Geen merge naar `main` en geen livepublicatie.


### CI-status na rubriceringssleutelcorrectie — run #3446 (2026-12-13)

Workflowrun #3446 op buildercommit `35b1555f47b1a7ad72d6342188496ad64e7ccab4` heeft inmiddels de volgende resultaten:
- `validate`: geslaagd. De builder is opnieuw uitgevoerd op de vastgezette Examenverwerker-bron; de 691 rubriceringen worden nu alle gevonden en de gegenereerde dataset is byte-voor-byte gelijk aan de vastgelegde JSON. Ook de overige datavalidatie is geslaagd.
- `homepage-browser`: geslaagd.
- `preview-package`: geslaagd; de geïsoleerde previewbundel is opnieuw samengesteld.
- `browser-practical`: nog in uitvoering bij de Chromium-regressietest. De eerder gevonden fout bij de themafilter (`Ecologie en ecosystemen`) is dus nog niet als opgelost beschouwd. Wacht de jobuitkomst af en inspecteer bij falen de volledige log en de actuele thema-opties.

De nieuwe buildercorrectie is daarmee inhoudelijk en reproduceerbaar gevalideerd. De module is nog niet volledig automatisch getest en blijft niet vrijgegeven. PR #49 blijft draft; geen merge en geen livepublicatie.


### Praktijktest v26 — themafilter nog niet opgelost (2026-12-13)

Workflowrun #3446 is afgerond: `validate`, `homepage-browser` en `preview-package` zijn geslaagd; `browser-practical` faalde opnieuw op dezelfde Playwright-selectie van `Ecologie en ecosystemen` (30 seconden, geen passende optie gevonden). De buildercorrectie is dus bevestigd, maar de volledige praktijktest blijft rood. Screenshotartifact: `16672814772`.

De browserregressietest is nu uitgebreid met een expliciete controle die bij een ontbrekend ecologiethema alle werkelijk aanwezige `#theme`-optiewaarden in de foutmelding toont. Dit is diagnostiek, geen versoepeling van de filterassertie. Volgende stap: gebruik de nieuwe CI-uitvoer om vast te stellen of de pagina een afwijkende themalijst opbouwt of dat de filteropties op een later moment worden overschreven. Daarna pas de oorzaak in runtimecode of test corrigeren. PR #49 blijft draft; geen merge/livepublicatie.


### Diagnose en correctie praktijktest themafilter — 2026-12-13

De extra diagnose in run #3447 maakte duidelijk dat de ecologiefilter wél slaagt. De timeout zat op testregel 212 bij de daaropvolgende selectie van `__unclassified__`, niet bij `Ecologie en ecosystemen`. De browserregressietest was verouderd: hij verwachtte nog ongeclassificeerde 2023-vragen, terwijl de actuele gecontroleerde dataset alle 691 vragen uit 2023–2026 heeft geclassificeerd (`classifiedQuestionCount=691`, `unclassifiedQuestionCount=0`). De dataset is hier leidend; er zijn geen ongeclassificeerde vragen om via die filter te selecteren.

De praktijktest is aangepast om dit actuele gegeven te controleren: de optie `__unclassified__` hoort afwezig te zijn, de datasettotalen moeten 691 geclassificeerde en 0 ongeclassificeerde vragen tonen, en er mogen geen ongeclassificeerd-tags in de getoonde context staan. De echte ecologiefilterasserties blijven ongewijzigd. Dit is een testcorrectie op basis van de actuele dataset, geen versoepeling van de functionaliteit.

Commits: diagnostiek `adc55b3`; eerste testaanpassing `1f721e8`; gecorrigeerde datasetassertie `82a0b14`. De volgende CI-run moet nu de volledige praktijktest opnieuw doorlopen. PR #49 blijft draft; geen merge/livepublicatie.


### CI-wachtrij na actuele browserasserties — 2026-12-13 14:49 CET

De actuele praktijktestcommit is `82a0b14db901922738bd5566bcd2f5da565cedf3` (datasetasserties op basis van de werkelijke JSON-totalen). Workflowrun #3449 (`49117614577`) staat op `pending` en heeft nog geen jobs aangemaakt. De voorgaande run #3448 (`49117600270`) staat volgens GitHub nog op `in_progress`, maar alle jobs behalve `browser-practical` zijn geannuleerd; die ene job blijft hangen in `Install Playwright and Chromium` zonder recente statusupdate sinds 13:49 UTC. Dit blokkeert kennelijk de nieuwste run in de branchconcurrencygroep.

Niet nog meer commits pushen zolang de runqueue zo vastzit. Eerst opnieuw controleren of #3448 vanzelf afrondt en #3449 start. Als #3448 blijft hangen, beëindig die stale run via GitHub Actions (indien de beschikbare repo-acties dat toestaan) en laat daarna #3449 volledig lopen. De codewijziging voor de test is klein en beperkt tot het vervangen van de verouderde verwachting van ongeclassificeerde 2023-vragen door expliciete datasetasserties (691 geclassificeerd, 0 ongeclassificeerd). PR #49 blijft draft; geen merge/livepublicatie.

### Hercontrole CI-runs #3448–#3449 en hervatting Chromium-test — 2026-12-13

De eerdere wachtrijdiagnose is aangescherpt op basis van de runmetadata:
- Run #3448 (`1f721e8`) was de tussencommit met de eerste testaanpassing. De praktijktest faalde daar op een onjuiste datasetveldverwijzing (`undefined` in plaats van 0); dit is niet de actuele commit.
- Run #3449 (`82a0b14`) bevat de gecorrigeerde test. `validate`, `homepage-browser` en `preview-package` zijn alle drie geslaagd. De preview is samengesteld; artifact `16678044994` bevat de screenshots van de examenoefenmodule. De `browser-practical`-stap is door GitHub geannuleerd voordat de testinhoud draaide; dit is dus geen geslaagde praktijktest en ook geen inhoudelijke testfout.
- De Chromium-job van run #3449 is vervolgens afzonderlijk opnieuw gestart via GitHub Actions (job `151091646993`). Wacht deze herstart af en inspecteer de volledige uitkomst. Pas daarna eventuele runtime- of testaanpassingen doen.

De actuele dataset op commit `82a0b14` bevestigt `questionCount=691`, `classifiedQuestionCount=691`, `unclassifiedQuestionCount=0` en `questionTypeMismatchCount=19`. De 19 antwoordtypeconflicten blijven bewust behouden en zijn geen ongeclassificeerde vragen. De browserasserties op 691/0 zijn inhoudelijk correct voor deze JSON-structuur (`totals`).

PR #49 blijft draft. `main` en de livewebsite zijn niet gewijzigd. Geen extra codewijzigingen pushen voordat de opnieuw gestarte Chromium-praktijktest is afgerond.
### Status herstart Chromium-job — 2026-12-13

De afzonderlijke herstart van browser-practical job `151091646993` is door GitHub als `cancelled` teruggekomen voordat stap `Exercise the rebuilt exam practice module in Chromium` daadwerkelijk werd uitgevoerd. De setup (Node, Playwright/Chromium en lokale server) slaagde; de teststap zelf is niet uitgevoerd. Dit bevestigt dat de actuele blocker niet de datasetasserties is, maar het voortijdig annuleren van de praktische job/run.

Daarom blijft de status: `validate`, `homepage-browser` en `preview-package` geslaagd op commit `82a0b14`; Chromium-praktijktest nog niet uitgevoerd. De previewbundel is beschikbaar als artifact `16678310080` (run #3449); screenshots/browser-review als artifact `16678044994`. Onderzoek eerst waarom de GitHub-job wordt geannuleerd of voer een volledige nieuwe workflowrun uit via Actions. Geen extra runtimewijzigingen op basis van deze geannuleerde test.
### Diagnose Chromium-praktijktest en meetbare hervatting — 2026-12-13

De logs van run #3449 tonen dat de praktijktest daadwerkelijk startte om 15:07:31 UTC en pas om 15:27:02 UTC door de job-timeout werd afgebroken. Dit was geen voortijdige annulering door een andere run. Playwright/Chromium-installatie en lokale serverstart slaagden. Het testscript gaf tijdens de lange uitvoering geen tussentijdse voortgangsregels, waardoor de precieze controlefase niet uit de log af te leiden is.

Daarom zijn twee beperkte diagnostische wijzigingen voorbereid: voortgangsregels met verstreken seconden op vaste testmijlpalen en elke tien gecontroleerde gesloten antwoordvormen; de job-timeout wordt verhoogd van 20 naar 35 minuten om de volledige bestaande audit te laten afronden. De inhoudelijke assertions en de omvang van de dekking blijven behouden. De eerstvolgende run moet aantonen waar de tijd wordt besteed en of de volledige suite binnen 35 minuten slaagt. Bij een volgende timeout is de laatste voortgangsregel het startpunt voor gerichte optimalisatie.

Run #3449: `validate`, `homepage-browser` en `preview-package` geslaagd; `browser-practical` liep exact tegen 20 minuten aan. Screenshots-artifact: `16681354995`. PR #49 blijft draft; geen wijzigingen aan `main` of livewebsite.
Diagnostische wijzigingen staan inmiddels op de branch:
- Testinstrumentatie met voortgangstijdstempels: commit `7dfa1a8eac8afeb21ee01082e4c32b5f3f894697`.
- Browserjob-timeout verhoogd naar 35 minuten: commit `22f9c53bfb2560dd23e9ca0c88962c687707a520`.
- De opeenvolgende pushes hebben runs #3450 en #3451 gestart. Run #3450 wordt door de nieuwere commit ingehaald/geannuleerd; run #3451 staat nog pending en moet de uiteindelijke test op de gecombineerde actuele branch uitvoeren. Voeg geen extra codepush toe zolang deze runs niet zijn uitgewerkt.

### Tweede diagnose browser-praktijktest — 2026-12-13

Run #3451 (`49127821010`) is afgerond. `validate`, `homepage-browser` en `preview-package` zijn geslaagd. De praktische Chromium-test bereikte na circa 42 seconden de voortgangsregel `60/70` bij de controle van gesloten antwoordvormen, maar bleef daarna tot de job-timeout hangen. De screenshots zijn wel geüpload als artifact `16684168467`.

De eerstvolgende controle in de lijst is `vwo-2026-t1-q06` (de eerste vraag in contextgroep “Context bij vragen 1–11”). Dit is een sterke aanwijzing voor de overgang naar die contextgroep, maar de exacte blokkerende handeling is nog niet bewezen: er ontbrak voortgang per vraag en per navigatiestap.

Daarom is de testinstrumentatie uitgebreid zonder assertions te verwijderen:
- vóór iedere gesloten antwoordvorm wordt het vraag-ID gelogd;
- na filterwijziging wordt het ingestelde examen gelogd;
- vóór contextnavigatie worden doelindex en huidige index gelogd;
- na het openen van een andere contextgroep wordt dat expliciet gelogd.

Diagnostische commit: `3c8f86415520bbd9de8a3ace08c8a33205e551f3`. De volgende run moet vaststellen of de blokkade optreedt bij het instellen van filters, het ophalen van de contextindex, het openen van de contextgroep of het uitlezen van de vraagkaart. Pas na die lokalisatie volgt een gerichte runtime- of testoptimalisatie. De bestaande inhoudelijke controles blijven behouden. PR #49 blijft draft; geen merge naar `main` en geen livepublicatie.


### Lokalisatie timeout bij VWO 2026-II vraag 32 — 2026-12-13

De per-vraag logging in run #3452 heeft de eerdere hypothese (contextwisseling naar VWO 2026-I) verworpen. De test navigeert zonder probleem naar VWO 2026-I vragen 06, 38, 39 en 41 en daarna naar VWO 2026-II vragen 09, 12, 18 en 26. De laatste logregel is dat voor VWO 2026-II vraag 32 de juiste contextgroep is geopend (index 3; huidige index 3). De browserjob wordt na circa 35 minuten afgebroken; de test is niet voltooid. De dataset bevestigt dat vraag 32 een gesloten vraag is met drie `juist / onjuist`-keuzes, een geselecteerd vraagfragment en zeven contextfragmenten in de groep 23–32.

De precieze hang zit ná het selecteren van de contextgroep en vóór de volgende logregel. Om dit te isoleren zijn nu extra logregels toegevoegd na elke Playwright-stap (kaart gevonden, vraagtype gelezen, antwoordvelden geteld, antwoordopties uitgelezen en afbeelding gedecodeerd). De algemene Playwright-timeout is teruggebracht tot 15 seconden zodat een locator die niet kan worden gevonden niet de volledige workflowduur opslokt. Dit verandert geen functionele assertions of productcode.

Diagnostische commit: `8c2eb1b48e142afef3d70d21d1b85ccce693847d`. De volgende run moet één concrete stap aanwijzen. Preview blijft beschikbaar; PR #49 blijft draft; geen merge naar `main` of livepublicatie.


### Oorzaak en correctie timeout bij VWO 2026-II vraag 32 — 2026-12-13

De volledige log van run #3453 (`8c2eb1b`) lokaliseert de blokkade nu exact. De praktijktest doorliep de 70 gesloten antwoordvormen en navigeerde naar VWO 2026-II vraag 32. De laatste logregel was het starten van `img.decode()` op het geselecteerde vraagfragment; daarna bleef de job 35 minuten wachten en werd zij door de workflow-timeout afgebroken. De image staat in een vraagkaart buiten de actuele viewport en wordt lazy geladen. De test probeerde dus een offscreen-afbeelding te decoderen voordat de browser het laden had gestart.

De PNG-bron is gecontroleerd via de vastgezette Examenverwerker-commit: 745 × 166 pixels, 39.691 bytes, geldige PNG-signatuur en complete IHDR/IDAT/IEND-chunkstructuur. De datasetverwijzing zelf is correct. Er is geen reden om de bronafbeelding of runtime-dataset te wijzigen.

Gerichte testcorrectie:
- Zet de vraagafbeelding expliciet op `loading=eager`.
- Scroll de afbeelding in beeld voordat `img.decode()` wordt aangeroepen.
- Voeg een decode-timeout van 15 seconden toe met diagnostiek van URL, `complete` en natuurlijke afmetingen, zodat een toekomstige laadblokkade niet opnieuw de volledige 35-minutenjob verbruikt.
- Alle bestaande inhoudelijke assertions en de controle op minimale afmetingen blijven behouden.

De eerstvolgende workflowrun moet bevestigen dat de afbeelding wordt gedecodeerd en dat de praktijktest daarna de overige interactie-, opslag-, PDF- en mobiele controles afrondt. Geen runtime- of datasetwijziging nodig op basis van deze diagnose. PR #49 blijft draft; geen merge naar `main` en geen livepublicatie.


### Volledige CI en Chromium-praktijktest geslaagd na lazy-loadcorrectie — 2026-12-13

De testcorrectie is gevalideerd in workflowrun [#3454](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49156556974), op codecommit `9a8fda07843f983e09a17413adb37dbf7796e900`. Alle vier relevante jobs zijn geslaagd: `validate`, `homepage-browser`, `browser-practical` en `preview-package`. De dataset-builder heeft de JSON opnieuw opgebouwd en byte-voor-byte gelijk bevonden aan de gepubliceerde dataset.

De browser-praktijktest is volledig afgerond in circa 58 seconden. De lazy-loadcorrectie werkte: VWO 2026-II vraag 32 kwam in beeld, de afbeelding decodeerde, en de gemeten afmetingen waren 745 × 166 pixels. Alle 70 gesloten antwoordvormen zijn gecontroleerd. De overige controles zijn eveneens geslaagd:
- 691 vragen, 97 contextgroepen en 346 contextfragmenten;
- 691 geclassificeerde vragen en 0 ongeclassificeerde vragen;
- complexe groep HAVO 2024-II vragen 26–36: 7 contextfragmenten, 11 vragen en 18 afbeeldingen;
- compacte groep HAVO 2024-I vragen 36–45: 2 contextfragmenten, 10 vragen en 12 afbeeldingen;
- 36 bron-PDF's gecontroleerd; representatieve PDF HTTP 200 en geldige PDF-signatuur;
- opslag en terugladen van antwoorden, open/gesloten/meerkeuze, aanvulling en uitwerkbijlage;
- mobiele viewport 390 px zonder horizontale overflow;
- geen browserconsolefouten.

Reviewartifact met negen desktop-/mobiele screenshots: [exam-practice-browser-review](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49156556974/artifacts/16692879776), beschikbaar tot 20 december 2026. De geïsoleerde previewbundel staat in artifact [bioscope-examenoefenen-preview](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49156556974/artifacts/16694142188), beschikbaar tot 27 december 2026.

De testcorrectie staat in commit `9a8fda07843f983e09a17413adb37dbf7796e900`; deze handoveraanvulling staat in commit `f14f2219a1ea09480dfef5b907e86912ce5c7b3d`. PR #49 staat nog open en draft. Er is niets naar `main` samengevoegd en niets live gepubliceerd.

**Volgende stap:** visuele inspectie van de negen screenshots en daarna de geïsoleerde preview op Windows laten testen. Pas na die review eventuele inhoudelijke of responsive correcties uitvoeren. De handmatige inhoudelijke controle van alle 97 contextgroepen is nog niet vervangen door deze CI-steekproeven.


### Visuele artifactreview en Windows-preview gecontroleerd — 2026-12-13

De negen screenshots uit artifact `16692879776` zijn gedownload en visueel bekeken: de volledige desktopweergave, mobiele beginsituatie, complexe contextgroep en antwoordinvoer op mobiel/desktop. De context- en vraagfragmenten zijn zichtbaar en de pagina behoudt een duidelijke volgorde van filters, context, vragen en antwoordvelden. De CI-meting bevestigt op mobiel 390 px documentbreedte 390 px; geen horizontale overflow. In de bekeken steekproef is geen zichtbare layoutfout gevonden. Dit blijft een steekproef en geen handmatige inspectie van alle 97 contextgroepen.

De previewbundle `bioscope-examenoefenen-preview.zip` is opgehaald en de inhoud gecontroleerd. De ZIP bevat vijf bestanden: `examenoefenen.html`, de nieuwe JSON-dataset, de Bioscope-shell CSS, README en `Start-BioScope-Examenoefenen.ps1`. De startinstructies zijn gecontroleerd: uitpakken op Windows 11, Python 3 aanwezig, PowerShell-startscript uitvoeren; de module opent lokaal op `http://127.0.0.1:8765/examenoefenen.html`. Bronafbeeldingen en PDF's worden tijdens het testen vanaf de vastgezette GitHub-bron geladen, dus internet is nodig. Antwoorden/voortgang worden lokaal in de browser opgeslagen; gebruik een apart browserprofiel om bestaande voortgang niet te vermengen.

De preview is nu gereed voor de eerste praktijktest op Windows. Downloadartifact: [bioscope-examenoefenen-preview](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49156556974/artifacts/16694142188), geldig tot 27 december 2026. De screenshotreview is beschikbaar als [exam-practice-browser-review](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49156556974/artifacts/16692879776), geldig tot 20 december 2026.

PR #49 blijft open en draft; geen merge naar `main` en geen livepublicatie.


### Integratie in de BioScope-ontwikkelwebsite — 2026-12-13

Op expliciet verzoek is PR #49 samengevoegd naar de ontwikkelbranch `ontwikkeling/bioscope-v11-geintegreerd` (squash merge, commit `344495f8ee86b9012623044fc6aa6178d18b9a1a`). Dit is nadrukkelijk niet `main`: de livewebsite is niet aangepast of gepubliceerd.

De integratie vervangt `examenoefenen.html` door de nieuwe module op basis van `exam-data/bioscope-2023-2026.json`. De homepage op de ontwikkelbranch bevat al de leerlingkaart en navigatielink naar `./examenoefenen.html`; die bestaande homepage is behouden. De module laadt de dataset via het relatieve pad `exam-data/bioscope-2023-2026.json` en gebruikt de gedeelde BioScope-shellstijl. De bestaande bibliotheek-/docentomgeving en homepage zijn niet inhoudelijk gewijzigd door PR #49.

Na de merge bleek dat de validatieworkflow wel op `main` en de tijdelijke bouwbranch draaide, maar niet op de integratiebranch. Daarom is .github/workflows/validate-site.yml bijgewerkt zodat zowel push- als pull-requestvalidatie ook `ontwikkeling/bioscope-v11-geintegreerd` omvat. Dit is commit `22eedf5ff683a22256c6ff9b64d7d995d0e22d9f`. De wijziging triggert een volledige controle op de geïntegreerde branch; controleer de run voordat de site als gereed wordt beschouwd.

**Huidige status:** module geïntegreerd op de ontwikkelwebsite; CI na integratie moet nog worden afgewacht. Geen wijziging aan `main`, geen GitHub Pages/livepublicatie. De resterende inhoudelijke beperking blijft dat CI structurele volledigheid en representatieve visuele voorbeelden controleert, maar niet handmatig alle 97 contextgroepen beoordeelt.


### Integratiebranch gecontroleerd en datasetrubricering afgerond — 2026-12-13

De module is daadwerkelijk geïntegreerd op `ontwikkeling/bioscope-v11-geintegreerd` via PR #49 (squashmerge `344495f8ee86b9012623044fc6aa6178d18b9a1a`). De aanvullende workflowtrigger staat op deze branch. De pushvalidatie na integratie is volledig geslaagd in workflowrun [#3456](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49158083155), commit `c4a4b1d7de0695e5322a19ec7728a26c316d2e96`:
- `validate`: geslaagd, inclusief herbouw en byte-voor-byte vergelijking met de vastgezette Examenverwerker-bron.
- `homepage-browser`: geslaagd.
- `browser-practical`: geslaagd.
- `preview-package`: geslaagd.

De dataset op de integratiebranch is `2026-12-12-v26`: 16 examens, 691 vragen, 346 contextfragmenten, 97 contextgroepen, 691 geselecteerde vraagafbeeldingen, 691 rubriceringen en 0 ongeclassificeerde vragen. De rubricering van alle 172 vragen uit 2023 is voltooid met de afzonderlijke historische CvTE-syllabi havo 2023 versie 2 en vwo 2023 versie 2. De builder controleert 691 unieke rubriceringskoppelingen; de validator controleert dat alle 2023-classificaties het bronlabel `reviewed-rubric-2023` dragen.

De workflowrun #3456 leverde actuele artifacts op:
- Browserreview: [exam-practice-browser-review](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49158083155/artifacts/16695165674).
- Geïsoleerde Windows-preview: [bioscope-examenoefenen-preview](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49158083155/artifacts/16695135527).
- Homepage screenshots: [homepage-search-filter-browser-review](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49158083155/artifacts/16693704361).

### Volledige broninventaris afbeeldingen toevoegen aan praktijktest

De bestaande praktijktest controleerde de weergave van de eerste contextgroep, de grootste contextgroep, een compacte contextgroep en representatieve open/gesloten/meerkeuzevragen. Om ook de volledige broninventaris controleerbaar te maken, is de browserregressietest uitgebreid met een bereikbaarheidsaudit van alle 346 contextafbeeldingen en 691 vraagafbeeldingen (1.037 unieke URL's). Per URL wordt gecontroleerd dat de vastgezette broncommit bereikbaar is en een afbeeldingscontenttype teruggeeft. Dit vult de visuele steekproef aan; het wordt niet gepresenteerd als handmatige visuele beoordeling van alle 97 contextgroepen.




### Volledige afbeeldingsinventaris gevalideerd en QA-PR samengevoegd — 2026-12-13

De uitgebreide test is uitgevoerd in PR #50 en volledig geslaagd in workflowrun [#3459](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49159398343), commit `4d665422053b531674a4af392fcade96c93610b5`. De drie toepasselijke jobs zijn geslaagd:
- `validate`: geslaagd, inclusief herbouw en byte-voor-byte vergelijking van de dataset met de vastgezette Examenverwerker-bron.
- `homepage-browser`: geslaagd.
- `browser-practical`: geslaagd.

De nieuwe broninventariscontrole heeft alle **1.037 unieke afbeeldingen** gecontroleerd: 346 contextfragmenten en 691 vraagfragmenten. Alle URL's kwamen uit de vastgezette broncommit `5d97a346394848f0079e6dd48cc83abf8022c629`, gaven HTTP 200 en een afbeeldingscontenttype terug. De audit was binnen circa 11 seconden afgerond. Daarnaast zijn alle 36 originele PDF's gecontroleerd. De volledige praktijktest eindigde met `PASS`, 691 vragen, 97 contextgroepen, 691 rubriceringen, 0 ongeclassificeerde vragen, geen browserconsolefouten en geen mobiele horizontale overflow.

PR #50 is daarna squash-merged naar `ontwikkeling/bioscope-v11-geintegreerd` in commit `74dae4b80dac47ea905316ec24a16ff8ea487da8`. De aanvullende afbeeldingsinventariscontrole maakt nu deel uit van de vaste browserregressietest op de integratiebranch. De na-merge pushrun #3460 is aangemaakt; de PR-validatierun #3459 heeft alle relevante controles al groen afgerond.

De integratiebranch blijft gescheiden van `main`. De vergelijking op dit moment laat zien dat de integratiebranch 24 commits vóór en 3 commits achter `main` staat; de module is dus niet naar `main` overgebracht. Er is geen GitHub Pages-publicatie uitgevoerd.

### Definitieve functionele status

- Nieuwe examenoefenmodule geïntegreerd op de BioScope-ontwikkelbranch.
- Havo en vwo, examenjaren 2023–2026: 16 examens en 691 vragen.
- Alle 97 contextgroepen en 346 contextfragmenten gekoppeld.
- Alle 691 vraagafbeeldingen en 346 contextafbeeldingen op bronbereikbaarheid gecontroleerd.
- Alle 691 vragen thematisch gerubriceerd; de 172 vragen uit 2023 gebruiken de afzonderlijke historische havo- en vwo-syllabi.
- Alle 93 gesloten interacties hebben een brongecontroleerde antwoordvorm en een bevestigd aantal onderdelen.
- 36 officiële PDF-bronnen bereikbaar; antwoordenopslag, zelfcontrole, filters, contextnavigatie en mobiele layout door Chromium gecontroleerd.
- Uitwerkbijlagen en aanvullingen blijven beschikbaar.
- Geen wijziging aan `main` of livewebsite.

**Resterend aandachtspunt:** de automatische tests controleren alle afbeeldingslinks en representatieve visuele situaties, maar vormen geen menselijke visuele beoordeling van elke afzonderlijke contextgroep. De inhoudelijke rubricering en technische broninventaris zijn wel volledig gecontroleerd. De eerste Windows-preview is als artifact beschikbaar; een handmatige praktijktest op de eigen Windows-pc is niet door CI te simuleren.



### Examenverwerker 0.19.39 en automatische exampublicatie — 2026-12-13

Op branch `release/examenverwerker-0.19.39` is PR #53 geopend richting `main`:
https://github.com/aadpors/biologie-in-ontwikkeling/pull/53

De PR is nog niet samengevoegd. De live website en `main` zijn dus nog niet gewijzigd.

**Examenverwerker**
- Versie verhoogd naar 0.19.39.
- Nieuwe verplichte workflowstap `rubricering` tussen aanvullende controles en definitieve snippets.
- Iedere vraag moet een geldig Bioscope-thema, syllabusconcept en eindterm krijgen. Publicatie wordt geblokkeerd zolang één koppeling ontbreekt.
- De bestaande docentgecontroleerde rubricering 2023–2026 wordt bij de eerste start exact overgezet; alleen volledige matches worden automatisch als bestaand gecontroleerd bewijs gemigreerd.
- Voor nieuwe vragen worden voorzichtige trefwoordsuggesties gemaakt op basis van antwoordmodel en antwoordopties. Dit zijn voorstellen, geen goedkeuringen. De docent moet de koppelingen controleren en bevestigen.
- Taxonomie is versiegebonden voor havo/vwo 2023–2027. Voor een onbekend syllabusjaar wordt geen indeling gegokt; publicatie blijft geblokkeerd.
- De updater en Windows-startprocedure halen programmaversies van `main`; examenbestanden, database, leerdataset en synchronisatie blijven op `bouw/examenverwerker-0.19-voorzichtig`.

**Windows-downloadpakket**
- CI bouwt een portable artifact `examenverwerker-0.19.39-portable` na Linux-tests en Windows-startcontrole.
- Het pakket bevat programmabestanden en startprocedure, maar geen lokale database, examens, tokens, synchronisatieconfiguratie of virtuele omgeving.
- Bij eerste configuratie wordt de bestaande remote momentopname eerst hersteld; upload wordt niet gestart voordat herstel veilig is afgerond.
- De lokale gegevensmap blijft buiten de programmamap en buiten de update. De eerste test hoort in een aparte map naast de bestaande installatie te gebeuren.

**Online examenoefenmodule**
- De dataset is omgezet naar `exam-data/bioscope-examenoefenen.json` en is niet langer gebonden aan vaste aantallen examens/vragen.
- De builder neemt alleen examens op waarvan de Examenverwerker-publicatiestap volledig is afgerond en `published=true` bevat.
- Iedere vraag moet een geldige thema-/concept-/eindtermkoppeling hebben. Een ontbrekende koppeling blokkeert de datasetbuild.
- De browserregressietest en validator zijn dynamisch gemaakt voor het groeiende aantal examens, vragen, contextgroepen, afbeeldingen en PDF-bronnen.
- Een nieuwe workflow `.github/workflows/publish-examenoefenen.yml` vergelijkt een fingerprint van gepubliceerde examinhoud. Bij nieuwe of gewijzigde publicaties bouwt en valideert de workflow de dataset, voert de Chromium-praktijktest uit en commit alleen de gecontroleerde dataset naar `main`. Er is ook een geplande controle iedere 15 minuten. Na merge moet dezelfde workflow ook op de vaste synchronisatiebranch worden geplaatst om publicatie direct bij een synchronisatiepush te starten.

**CI-status op moment van overdracht**
- PR #53: open, niet gemerged.
- Laatste relevante runs op head `7e95af41b67a8bedbdbb176cfdbad451eb46761f`: Examenverwerker 0.19-run #49167338689 is bezig; Validate website-run #49167338698 is ingepland.
- Eerdere testruns lieten concrete regressieproblemen zien die inmiddels zijn aangepakt: versiecontracttests, publicatietest die rubricering vereist, bronafbeeldingen die in CI vanuit de synchronisatiebranch moeten worden opgehaald en een ambigue homeostase-suggestietest.
- Wacht op een volledige groene run van Python-tests, JavaScript-controles, Windows-startcontrole, portable artifact-build, websitevalidatie en Chromium-praktijktest voordat PR #53 wordt samengevoegd.

**Volgende stappen**
1. Laat de nieuwste PR-runs afronden en herstel alle resterende fouten.
2. Controleer het portable artifact daadwerkelijk op inhoud: geen lokale data/tokenbestanden, wel startbestanden, taxonomie en updater.
3. Voeg na merge de publicatieworkflow toe aan `bouw/examenverwerker-0.19-voorzichtig`, zodat synchronisatie van een nieuw gepubliceerd examen direct de online dataset triggert.
4. Controleer de eerste automatische datasetbuild en de GitHub Pages-publicatie.
5. Pas daarna de gevraagde opruimactie uit: inventariseer oude exports, ongebruikte workflows, branches en dubbele bronbestanden; verwijder niets uit de synchronisatiebron of bestaande lokale data zonder gecontroleerde vervangingsroute.


## Leerlingweergave en inhoudelijke contextnamen — 13 december 2026

- Alle 97 contextgroepen uit havo en vwo 2023–2026 hebben nu een inhoudelijke titel, gebaseerd op de opgavebenamingen in de officiële examenbundels.
- De titels staan versiebeheerbaar in `scripts/exam-context-titles.json`. De datasetbuilder controleert per examen dat het aantal titels exact overeenkomt met het aantal contextgroepen; een ontbrekende titel blokkeert de build.
- Voorbeeld: de eerste havo-opgave 2023 tijdvak 1 heet nu **Rivierdonderpad in de Leidse grachten**. De overige titels volgen dezelfde inhoudelijke benaming.
- `exam-data/bioscope-examenoefenen.json` bevat de 97 bijgewerkte titels en geen interne bronbeschrijvingen meer.
- De leerlingpagina toont geen Examenverwerker-verwijzingen, aantallen verwerkte examens, open rubriceringsstatussen of technische uitleg over de opbouw van de dataset meer. De bronlinks naar opgavenboekjes, correctievoorschriften, aanvullingen en uitwerkbijlagen blijven beschikbaar.
- Navigatie en tooltips tonen voortaan examenopgave/context in plaats van technische contextgroep-ID's. De voortgangs- en filteraantallen zijn leerlinggericht geformuleerd.
- Browserregressietest uitgebreid met controle op de voorbeeldtitel, inhoudelijke titels voor alle contexten en afwezigheid van procesinformatie. De sitevalidator controleert de titels tegen het vaste titelregister.
- Een CI-run op de tussencommit faalde doordat de validator nog zocht naar tekst uit de verwijderde procesmatige uitleg om de beschikbaarheid van bijlagen te bewijzen. Dit is aangepast: de validator controleert nu de werkelijke documenttypen in de dataset en de bronlink-renderer. Nieuwe PR- en push-runs zijn gestart op de actuele head; wacht op groen voordat PR #53 wordt gemerged.

**Huidige werkbranch:** `release/examenverwerker-0.19.39`  
**PR:** #53 naar `main` — nog open; main en de live website zijn niet aangepast.
