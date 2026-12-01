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



## Export voor externe analyse via GitHub
De JSON-export gebruikt schema 1.1. Elk feedbackrecord bevat een stabiele pseudonieme `exam_key`, een deterministische `record_key` en de SHA-256-bronhash. Daardoor blijven records van hetzelfde examen bij elkaar en kunnen volledige examens als train-, validatie- of testgroep worden toegewezen, zonder de lokale SQLite-examen-ID of bestandslocaties te delen. De bron-PDF's zelf worden niet in de export opgenomen.

**Let op:** de bestaande Bioscope-repository is openbaar. Plaats daar geen examen-PDF's, lokale databanken of exports met examengegevens. Gebruik voor praktijkdata een afzonderlijke private GitHub-repository. De export blijft eerst lokaal; controleer hem voordat je hem naar die private repository kopieert.
