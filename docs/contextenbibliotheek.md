# Contextenbibliotheek

## Doel

De Contextenbibliotheek is een zelfstandige, redactioneel samengestelde onderwijsbibliotheek voor biologiedocenten. De inhoud wordt niet uit de examencontexten of uit de gepubliceerde examendataset gehaald.

De bibliotheek biedt contexten die kunnen dienen als startpunt voor:
- lesinhoud en klassikale bespreking;
- leerlingopdrachten en praktische onderzoeken;
- formatieve en summatieve toetsvragen.

De contexten bestaan uit twee soorten materiaal:
1. **Zelf ontwikkelde BioScope-casussen.** Dit zijn didactische situaties die door BioScope zijn geformuleerd. Eventuele externe bronnen dienen als inhoudelijke onderbouwing; fictieve gegevens worden altijd als fictief aangeduid.
2. **Onderzoekscontexten.** Dit zijn bestaande onderwerpen, bevindingen of methoden van betrouwbare kennisinstellingen. De oorspronkelijke bron wordt gelinkt en de les-, opdracht- en toetsideeën worden door BioScope toegevoegd.

## Omvang en thematische spreiding

De bibliotheek bevat 50 contexten. De groei van 15 naar 30 en vervolgens 45 contexten is bedoeld om docenten een brede, evenwichtige keuze te geven uit ecologische, evolutionaire, plantaardige, dierkundige, menselijke en natuurwetenschappelijke invalshoeken. De aanvullende onderwerpen omvatten onder meer:

- waterkwaliteit, blauwalgen en invasieve soorten in Zeeuwse sloten;
- evolutie en natuurlijke selectie, symbiose en koraalbleking;
- micro-organismen, fermentatie, spijsvertering en afweer;
- inspanning, bloedsomloop, ademhaling, uitscheiding, zintuigen, bewegen en winterslaap;
- cellen, erfelijkheid, puberteit, menstruatie, soa-preventie, voortplanting en mondgezondheid;
- bodemleven, symbiose, stedelijke biodiversiteit, migratie van dieren, echolocatie en fenologie;
- amfibieëntrek, vogeltrek, palingmigratie, zaadkieming, metamorfose, fossielen en kustduinvorming.

Nieuwe records volgen dezelfde redactionele eisen als de bestaande contexten: een bruikbare centrale vraag, biologische uitleg, lesingang, leerlingopdracht, toetsvraag, onderbouwde kerndoelkoppelingen, bronverwijzingen en zes afzonderlijke leerjaarprofielen. Een bron ondersteunt de biologische achtergrond; ze vervangt niet de didactische uitwerking door BioScope.

## Spreiding over de onderbouw

De omvang van 45 contexten is geen doel op zichzelf. De set is samengesteld om meerdere soorten biologische vragen af te wisselen:
- **Organismen en bouw-functie:** cellen, weefsels, organen, planten, dieren en micro-organismen;
- **Instandhouding en gezondheid:** ademhaling, bloedsomloop, uitscheiding, afweer, voeding, mondgezondheid en voedselveiligheid;
- **Voortplanting en erfelijkheid:** bloem- en zaadvorming, bloedgroepen, puberteit, genetische variatie en levenscycli;
- **Interactie en ecosystemen:** voedselrelaties, bestuiving, symbiose, parasitisme, migratie, invasieve soorten en biodiversiteit;
- **Aarde, water en klimaat:** kwelders, duinen, verzilting, droogte, oceaanverzuring en waterkwaliteit;
- **Onderzoeken en natuurwetenschap:** microscopie, meetgegevens, modellen, fossielen en het beoordelen van onzekerheid.

De spreiding is niet bedoeld als vaste jaarplanning. De docent kiest contexten passend bij de eigen leerlijn. De zes cohortuitwerkingen geven een mogelijke opbouw van concreet waarnemen en eenvoudige verbanden naar mechanistische verklaringen, datagebruik en zelfstandiger onderzoek.

## Curriculumkoppeling

De bibliotheek richt zich op de biologierelevante kerndoelen uit het SLO-leergebied Mens en natuur:
- **29A–29E:** natuurwetenschappelijk perspectief, denkwijzen, werkwijzen, aard van wetenschap en technologie, en veiligheid;
- **32A–32D:** organismen, voortbestaan van leven op aarde, gezond leven, en relationele en seksuele gezondheid;
- **33A–33C:** aarde, weer/klimaat/water, en ecosystemen.

De officiële formuleringen en doelcodes worden ontleend aan *Kerndoelen voortgezet onderwijs*, SLO, derde druk (2026), in het bijzonder de onderdelen Mens en natuur. De primaire bron staat in `docs/bronnen/kerndoelen-voortgezet-onderwijs-slo-2026-derde-druk.pdf`.

Elke context bevat één of meer expliciete koppelingen met een korte inhoudelijke motivering. Dit zijn redactionele aanknopingspunten van BioScope, geen officiële SLO-vertaaltabel. Een context wordt niet aan een kerndoel gekoppeld alleen omdat er een oppervlakkige overeenkomst in onderwerp is. De motivering moet duidelijk maken welk onderdeel van de context bij het betreffende kerndoel past.

De contexten zijn uitgewerkt voor zes cohorten: havo-1, havo-2, havo-3, vwo-1, vwo-2 en vwo-3. Elk cohort krijgt een eigen instapniveau, voorkennisuitgangspunt, inhoudelijke focus, lesaanpak, opdrachtniveau en toetsverwachting. De focus verschilt per onderwerp: zo begint eDNA in leerjaar 1 bij sporen in water en komt de moleculaire analysemethode pas later aan bod; bij antibioticaresistentie wordt natuurlijke selectie pas geïntroduceerd wanneer de leerlingpopulatie daar klaar voor is.

De doorgaande opbouw is een didactisch voorstel van BioScope, geen wettelijke leerjaarindeling. SLO formuleert kerndoelen voor de onderbouw breed en schrijft niet voor in welk leerjaar een school elk onderwerp behandelt. Scholen bepalen hun eigen curriculum en bouwen de doelen om tot een passende leerlijn. Voor havo/vwo is leerjaar 3 bovendien een expliciete overgangsfase met aanvullende kerndoelen die op de aansluiting met de bovenbouw zijn gericht. BioScope houdt daar bij de uitwerking voor leerjaar 3 rekening mee, maar forceert geen koppeling aan een aanvullend doel als de context die inhoud niet werkelijk raakt.

De SLO-uitwerking voor biologie ordent de inhoudelijke doelen langs zes kernen: biologische eenheid, instandhouding, interactie, voortplanting, evolutie en dynamisch evenwicht. Deze kernen zijn gebruikt als inhoudelijke controle op de spreiding van contexten, naast de kerndoelcodes zelf. Dit is geen koppeling aan de CvTE-examensyllabi en vervangt die syllabi niet.

## Gegevensbron en redactioneel beheer

- `assets/data/contextenbibliotheek.json` is de zelfstandige bron voor de inhoud.
- `assets/js/contextenbibliotheek.mjs` valideert en indexeert de contexten en bouwt zoek- en filteropties op.
- `contextenbibliotheek.html` laadt uitsluitend de contextenbibliotheekbron na de bestaande docentauthenticatie en rolcontrole.
- De module leest `exam-data/bioscope-examenoefenen.json` niet en heeft geen koppeling naar examenvragen of de oefensetbouwer.
- Nieuwe contexten worden toegevoegd via redactioneel bijgewerkte records in het JSON-bestand. Het is dus niet de bedoeling dat nieuwe examencontexten automatisch in deze bibliotheek verschijnen.

Een record bevat ten minste een titel, herkomst, niveau, beoogd gebruik, centrale vraag, biologische concepten, contextbeschrijving en beargumenteerde kerndoelkoppelingen. Waar passend worden een lesingang, leerlingopdracht, toetsvraag, niveauverschillen, bronnen en een toelichting op de herkomst toegevoegd.

Fictieve meetreeksen, populatieaantallen of voorbeeldsituaties worden expliciet als fictief vermeld. Bronnen worden alleen opgenomen als ze de biologische achtergrond van de context daadwerkelijk ondersteunen. Een bronlink betekent niet dat BioScope de volledige externe publicatie heeft overgenomen.

## Filters en gebruik

De docent kan filteren op:
1. zoekterm;
2. herkomst (zelf ontwikkeld of bestaande onderzoeksbron);
3. niveau (havo/vwo);
4. toepassing (les, opdracht of toetsvraag);
5. SLO-kerndoel of deeldoel;
6. biologisch concept.

De detailweergave toont de centrale vraag, de context, de biologische concepten, de inhoudelijke kerndoelkoppelingen, didactische gebruiksideeën, differentiatie en eventuele bronnen.

De bibliotheek is bedoeld als inspiratie- en voorbereidingsinstrument. De docent bepaalt zelf welke inhoud, opdracht en toetsvorm passend zijn bij de eigen klas en het onderwijsprogramma. Er wordt geen toetsopgave of oefenset automatisch aangemaakt.

## Onderhoud en kwaliteitscontrole

Bij elke nieuwe context controleert de redactie:
- klopt de biologische inhoud en is de bron actueel genoeg voor het gebruik;
- is de herkomst duidelijk (BioScope-casus of bestaande bron);
- zijn voorbeeldgegevens als fictief of echt herkenbaar;
- zijn de kerndoelkoppelingen inhoudelijk gemotiveerd en niet te ruim;
- zijn toepassingen en differentiatie concreet genoeg om direct bruikbaar te zijn;
- zijn bronlinks geldig en leiden ze naar de oorspronkelijke kennisinstelling of publicatie.

Relevante tests:
- `tests/contextenbibliotheek.test.mjs`: opbouw, filtering, kerndoelkoppelingen en uitsluiting van examendata;
- `tests/contextenbibliotheek-browser-test.cjs`: browsercontrole van laden, zoeken, filters, detailweergave, mobiele breedte en het ontbreken van de oude examenvraagactie.


## Didactische opbouw per leerjaar

De zes cohortprofielen worden in elk contextrecord opgeslagen onder `cohortGuidance`:
- `havo-1`, `havo-2`, `havo-3`;
- `vwo-1`, `vwo-2`, `vwo-3`.

Elk profiel bevat:
- `priorKnowledge`: wat wel en niet als voorkennis mag worden verondersteld;
- `contentFocus`: de vakspecifieke inhoud die in dit leerjaar centraal staat;
- `lessonApproach`: de mate van docentsturing en de passende uitleg/representatie;
- `assignmentDemand`: de complexiteit en zelfstandigheid van de leerlingactiviteit;
- `assessmentExpectation`: de verwachte kwaliteit van een leerlingantwoord.

De opbouw volgt in grote lijnen deze ontwikkeling, maar is per context aangepast:
- leerjaar 1: concreet en herkenbaar, weinig nieuwe vaktermen, observeren en één eerste verband; voorkennis wordt niet verondersteld;
- leerjaar 2: biologische begrippen verbinden, eenvoudige modellen en gegevens interpreteren, verklaringen in twee stappen;
- leerjaar 3: meerdere processen samenbrengen, gegevens onderbouwen, zelfstandiger onderzoeken en waar passend de aansluiting met de bovenbouw verkennen.

Havo en vwo verschillen binnen hetzelfde leerjaar in abstractieniveau, zelfstandigheid, mechanistische diepgang en de eisen aan onderbouwing. Het verschil is niet simpelweg meer tekst of moeilijkere woorden. Per onderwerp wordt ook bepaald welke biologische mechanismen pas later worden geïntroduceerd.