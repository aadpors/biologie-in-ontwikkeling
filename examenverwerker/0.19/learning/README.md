# Leerinfrastructuur Examenverwerker 0.19

Deze map is de centrale, versie-onafhankelijke (binnen 0.19) leerbank voor gecontroleerde docentbeslissingen. De leerbank moet worden opgebouwd vanuit daadwerkelijke correcties, niet vanuit aannames.

## Principes
- Bewaar altijd de oorspronkelijke detectie, de docentcorrectie en de bronverwijzing naast elkaar.
- Leerregels zijn voorstellen/rangschikkingssignalen; ze wijzigen nooit automatisch een bevestigde beslissing.
- Splits voorbeelden per documentsoort (opgaven, uitwerkbijlage, correctievoorschrift, aanvulling) en per detectietaak.
- Gebruik layout-/stijlkenmerken in plaats van absolute pixelcoördinaten.
- De regressiecasussen bevatten alleen afgeleide kenmerken. De volledige leerdata-export kan daarnaast geëxtraheerde vraag-/antwoordteksten en antwoordopties uit afgeronde workflowstappen bevatten; de PDF-bestanden en beeldpixels zelf worden niet opgenomen.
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



## Volledige leerdata-export via GitHub (schema 2.1)

De knop **Volledige leerdata exporteren** in de leerbank maakt een JSON-bestand met:
- alle afgeronde workflowstappen per examen, met automatische voorstellen en definitieve docentbeslissingen waar beide zijn vastgelegd; nieuwe vraaganalyses bewaren die vergelijking expliciet;
- de documentnamen, documenttypen in de documentmetadata en SHA-256-bronhashes om de juiste PDF's terug te vinden;
- de bestaande append-only feedbackrecords voor expliciete vraagstart-, fragment- en nieuwe vraaganalysecorrecties, inclusief revisievolgorde;
- een vaste pseudonieme `exam_key` die is afgeleid van de bronbestanden, zodat hetzelfde examen ook na een herimport herkenbaar blijft;
- een overzicht van onbewerkte examens als `holdout_candidate`.

Niet-afgeronde stappen worden niet als trainingsvoorbeeld geëxporteerd. De negen nog niet verwerkte examens blijven daardoor herkenbaar als mogelijke validatie- of testset. De lokale SQLite-ID's, document-ID's, bestandspaden en tijdelijke afbeeldings- of API-URL's worden verwijderd. De PDF-bestanden en beeldpixels zitten niet in de JSON; de bestandsnaam en hash koppelen de gegevens aan de bron-PDF's in de map `examens/`. Afgeronde workflow-evidence kan wel geëxtraheerde tekst bevatten, zoals antwoordteksten en antwoordopties. Omdat de repository openbaar is, moet de export als openbare inhoud worden behandeld.

**Opslag:** de repository is openbaar. De export bevat examenmetadata en de inhoud van afgeronde workflow-evidence; behandel het bestand dus als openbare praktijkdata wanneer je het hier toevoegt. Zet er geen leerlinggegevens, persoonsgegevens, lokale databasebestanden of wachtwoorden in. Als je de praktijkdata niet openbaar wilt delen, gebruik dan een afzonderlijke private repository. Bewaar iedere export als een nieuwe versie en overschrijf eerdere exports niet.


## Eerste analyse van de praktijkexport (1 december 2026)

De export in `examenverwerker/examenverwerker-leerdataset.json` bevat 16 examens:
- 7 examens met afgeronde, bruikbare workflowstappen;
- 9 examens zonder afgeronde inhoudelijke stap, voorlopig geschikt als holdout-kandidaten.

De bron-PDF's die in de export worden genoemd, zijn teruggevonden in de repositorymap `examens/`. De bestandsnamen en SHA-256-hashes maken controle op de juiste bron mogelijk.

De 38 feedbackrecords zijn historische momentopnamen, geen 38 onafhankelijke beoordelingen. Eén examen bevat bijvoorbeeld vier momentopnamen voor elk van de twee stitched-fragmenttaken. Daarom geldt vanaf deze wijziging:
- gebruik per examen, taak en bron-PDF alleen de laatst opgeslagen beoordeling voor het actuele leerprofiel;
- bewaar de volledige append-only historie;
- tel onafhankelijke examens afzonderlijk;
- activeer een vraagstartkenmerk pas bij minimaal vijf labels uit minimaal drie examens;
- activeer een fragmentgrensprofiel pas bij minimaal vijf correcties uit minimaal drie examens;
- pas dezelfde spreidingseis toe op layoutgebonden fragmentprofielen.

De huidige export bevat nog geen tijdstempels of revisienummers. Daardoor kan uit die oude export niet worden vastgesteld welke momentopname van een herhaald beoordeeld examen de laatste was. De aangepaste export neemt voortaan `reviewed_at` en een oplopend `revision`-nummer op. Maak na installatie van de bijgewerkte versie een nieuwe export om de historische volgorde te herstellen.

### Waar de huidige gegevens wel en niet voor geschikt zijn

- **Vraagstarts opgaven en correctievoorschrift:** bruikbare positieve en negatieve labels met layoutkenmerken; dit is de best gevulde leerbron.
- **Aanvulling correctievoorschrift:** slechts twee gelabelde voorbeelden uit twee examens; nog niet gebruiken om detectiegedrag te beïnvloeden.
- **Uitwerkbijlage:** twee voorbeelden uit één examen; onvoldoende onafhankelijke dekking.
- **Stitched-vraag- en contextgrenzen:** bruikbare correctie-offsets uit vijf examens. Oudere records missen nog layoutkenmerken, waardoor ze alleen een algemeen profiel kunnen ondersteunen.
- **Vraagtype, punten en antwoordopties:** de bestaande export bevat alleen definitief beoordeelde uitkomsten. Vanaf 0.19.12 bewaart een nieuwe review ook het oorspronkelijke automatische voorstel apart, zodat correcties op veldniveau kunnen worden geanalyseerd. De bestaande zeven verwerkte examens krijgen hun oorspronkelijke voorstel niet achteraf terug; daarvoor zou een herbeoordeling nodig zijn.

De negen onbewerkte examens blijven buiten de leerprofielen. Gebruik ze later als onafhankelijke validatie- en testset; verwerk ze niet alvast als trainingsdata.


## Automatische GitHub-diagnostiekexport

Bij iedere synchronisatie wordt naast `learning/examenverwerker-leerdataset.json` ook `learning/diagnostics.json` opgebouwd. Dit compacte bestand bevat:
- aantallen examens en afgeronde workflowstappen;
- aantallen feedbackrecords en onafhankelijke examens per taak;
- inhoudsvrije regressiecasussen met alleen toegestane detectorfeatures en uitkomsten;
- layoutfamilies en hun onafhankelijke dekking.

De diagnostiek bevat geen vraag- of antwoordtekst, lokale paden of lokale database-ID's. Losse TXT-bestanden worden niet gesynchroniseerd; JSON-caches worden vóór upload recursief ontdaan van lokale paden, tijdelijke afbeeldings-URL's en base64-previewdata. De volledige leerdata-export kan wél geëxtraheerde exameninhoud bevatten; de synchronisatie kan bovendien originele PDF's en afgeleide afbeeldingen bevatten. De repository is openbaar. Controleer daarom vóór synchronisatie of het delen van dit examenmateriaal is toegestaan. Gebruik geen leerlinggegevens of persoonsgegevens.
