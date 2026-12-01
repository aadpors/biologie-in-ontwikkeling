# Leerinfrastructuur Examenverwerker 0.19

Deze map is de centrale, versie-onafhankelijke (binnen 0.19) leerbank voor gecontroleerde docentbeslissingen. De leerbank moet worden opgebouwd vanuit daadwerkelijke correcties, niet vanuit aannames.

## Principes
- Bewaar altijd de oorspronkelijke detectie, de docentcorrectie en de bronverwijzing naast elkaar.
- Leerregels zijn voorstellen/rangschikkingssignalen; ze wijzigen nooit automatisch een bevestigde beslissing.
- Splits voorbeelden per documentsoort (opgaven, uitwerkbijlage, correctievoorschrift, aanvulling) en per detectietaak.
- Gebruik layout-/stijlkenmerken in plaats van absolute pixelcoördinaten.
- Bewaar de ruwe casus en de geanonimiseerde, afgeleide kenmerken waar mogelijk; geen PDF-inhoud dupliceren in deze JSON.
- Bij twijfel: label de casus als onzeker en gebruik hem niet als positieve of negatieve training.
- Test op examens die niet in de leerdata voorkomen. Houd per examen een vaste partitionering (train/validatie/test) bij, niet per losse vraag.

## Voorlopige verdeling van de eerste 16 examens
- De 7 al verwerkte examens: alleen opnemen in train, tenzij ze bewust als regressietest worden vastgelegd.
- De 9 nog te verwerken examens: voorlopig niet als training gebruiken. Kies hiervan enkele als hold-out validatie; houd bij voorkeur minimaal 2 examens volledig apart als test.
- De verdeling is een voorstel; pas deze aan zodra de examens en hun lay-outfamilies bekend zijn.

## Casusregistratie
Een feedbackrecord bevat:
- unieke ID;
- exam-ID, document-ID, documenttype, PDF-pagina en eventueel vraagnummer;
- taak (vraagstart, fragmentgrens, fragmenttype, vraagtype, punten, optieherkenning, CV, bijlagekoppeling etc.);
- detectorvoorstel en docentbeslissing;
- layoutkenmerken en signalen;
- status (gecontroleerd, onzeker, genegeerd);
- herkomst en timestamp.

## Leerstappen
1. Verzamel voorbeelden, zonder automatische aanpassing van de detector.
2. Cluster op layoutkenmerken en taak.
3. Analyseer foutpatronen en bouw tests.
4. Ontwikkel een regel/model in een aparte wijziging.
5. Test op hold-out examens.
6. Pas pas na geslaagde regressietests de hint toe; behoud de docent als beslisser.



## Volledige leerdata-export via GitHub (schema 2.0)

De knop **Volledige leerdata exporteren** in de leerbank maakt een JSON-bestand met:
- alle afgeronde workflowstappen per examen, inclusief de bewaarde automatische voorstellen en de definitief goedgekeurde docentbeslissingen;
- de documentnamen, documenttypen in de documentmetadata en SHA-256-bronhashes om de juiste PDF's terug te vinden;
- de bestaande append-only feedbackrecords voor expliciete vraagstart- en fragmentcorrecties;
- een vaste pseudonieme `exam_key` die is afgeleid van de bronbestanden, zodat hetzelfde examen ook na een herimport herkenbaar blijft;
- een overzicht van onbewerkte examens als `holdout_candidate`.

Niet-afgeronde stappen worden niet als trainingsvoorbeeld geëxporteerd. De negen nog niet verwerkte examens blijven daardoor herkenbaar als mogelijke validatie- of testset. De lokale SQLite-ID's, document-ID's, bestandspaden en tijdelijke afbeeldings- of API-URL's worden verwijderd. De PDF-bestanden zelf zitten niet in de JSON; de bestandsnaam en hash koppelen de gegevens aan de bron-PDF's in de map `examens/`.

**Opslag:** de repository is openbaar. De export bevat examenmetadata en de inhoud van afgeronde workflow-evidence; behandel het bestand dus als openbare praktijkdata wanneer je het hier toevoegt. Zet er geen leerlinggegevens, persoonsgegevens, lokale databasebestanden of wachtwoorden in. Als je de praktijkdata niet openbaar wilt delen, gebruik dan een afzonderlijke private repository. Bewaar iedere export als een nieuwe versie en overschrijf eerdere exports niet.
