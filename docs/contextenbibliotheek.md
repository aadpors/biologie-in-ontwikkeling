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

## Curriculumkoppeling

De bibliotheek richt zich op de biologierelevante kerndoelen uit het SLO-leergebied Mens en natuur:
- **29A–29E:** natuurwetenschappelijk perspectief, denkwijzen, werkwijzen, aard van wetenschap en technologie, en veiligheid;
- **32A–32D:** organismen, voortbestaan van leven op aarde, gezond leven, en relationele en seksuele gezondheid;
- **33A–33C:** aarde, weer/klimaat/water, en ecosystemen.

De officiële formuleringen en doelcodes worden ontleend aan *Kerndoelen voortgezet onderwijs*, SLO, derde druk (2026), in het bijzonder de onderdelen Mens en natuur. De primaire bron staat in `docs/bronnen/kerndoelen-voortgezet-onderwijs-slo-2026-derde-druk.pdf`.

Elke context bevat één of meer expliciete koppelingen met een korte inhoudelijke motivering. Dit zijn redactionele aanknopingspunten van BioScope, geen officiële SLO-vertaaltabel. Een context wordt niet aan een kerndoel gekoppeld alleen omdat er een oppervlakkige overeenkomst in onderwerp is. De motivering moet duidelijk maken welk onderdeel van de context bij het betreffende kerndoel past.

De contexten kunnen op havo, vwo of beide niveaus worden gebruikt. Waar zinvol bevat de uitwerking een afzonderlijke differentiatie voor havo en vwo. Dit is geen koppeling aan de CvTE-examensyllabi en vervangt die syllabi niet.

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
