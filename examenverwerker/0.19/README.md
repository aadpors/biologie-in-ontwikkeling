# Examenverwerker 0.19.9

Versie 0.19.9 herstelt de herkomsttelling in de leerdiagnostiek: feedbackrecords bevatten nu intern het examen-ID zodat onafhankelijke examens correct worden geteld. De diagnostiek bouwt daarnaast reproduceerbare, inhoudsarme regressiegevallen uit expliciet beoordeelde kenmerken. Examen-ID's, vraag-/paginanummers, bronbestanden en tekstinhoud worden niet in de casusuitvoer opgenomen. Het dashboard toont daarnaast complete layoutfamilies, met aantallen voorbeelden en onafhankelijke examens. Detectoren worden niet automatisch aangepast.

# Examenverwerker 0.19.8

Versie 0.19.8 breidt het leerdiagnostiekdashboard/API uit met een overzicht van het aantal onafhankelijke examens per feedbackfase, naast het aantal feedbackrecords en observaties. Dit is uitsluitend een spreidingsinventaris; detectoren worden niet aangepast.

# Examenverwerker 0.19.8

Versie 0.19.8 voegt inhoudsarme layoutfamilie-analyse en controles op exam-level partitionering toe. Dit is inventarisatie; detectoren worden niet aangepast.


Versie 0.19.5 breidt de leerbank uit met diagnostische tellingen van afwijkingen tussen automatische voorstellen en docentacceptatie, zonder detectoren automatisch te wijzigen.


Versie 0.19.4 voegt een dashboard in de examenbibliotheek toe voor de verzamelde feedback, met aantallen per feedbacktaak en een JSON-exportknop. De leerbank is transparant en verandert geen detector of goedgekeurde review.


Versie 0.19.3 voegt een centrale, inspecteerbare leerfeedback-overview en een JSON-exportendpoint toe. Deze endpoints geven inzicht in de bestaande reviewdata en exporteren gestructureerde voorbeelden zonder bron-PDF-inhoud of exammetadata. De leerlaag blijft uitsluitend ondersteunend: docentbeslissingen zijn leidend en er vindt geen automatische goedkeuring plaats.



Versie 0.19.8 is een zelfstandige voortzetting van de werkende versie 0.18.19. Naast de documentgerichte synchronisatie bevat deze onderhoudsrelease gerichte verbeteringen aan grensbediening, meerregelige antwoordopties, gesloten antwoordvormen, hergebruik van contextbeelden en diagnose van trage of mislukte API-verzoeken.

Deze onderhoudsrelease corrigeert twee problemen die tijdens praktijkgebruik naar voren kwamen: contextfragmenten kunnen worden opgeslagen op pagina's zonder vraagstart, en de afbeelding blijft na het loslaten van een fragmentgrens op dezelfde scrollpositie staan.

## Zelflerende detectie

De applicatie bewaart expliciet gecontroleerde docentbeslissingen als leervoorbeelden. Voor vraagstarts worden kenmerken zoals kandidaatvorm, relatieve nummerkolom, verticale paginazone, lettergrootte en detectiewaarschuwingen vastgelegd. Absolute pixelcoördinaten worden niet als algemene leerregel gebruikt.

Een vraagstartkenmerk wordt pas actief nadat er minimaal vijf gecontroleerde voorbeelden beschikbaar zijn. De geleerde informatie levert uitsluitend een beperkte rangschikkingshint op. De detector blijft conservatief: geen automatische goedkeuring, geen stilzwijgende verwijdering en geen overschrijving van eerder opgeslagen docentbeslissingen.

De leerprofielen zijn per documenttype gescheiden. Zo worden opgaven, uitwerkbijlagen en correctievoorschriften niet zonder bewijs als dezelfde lay-out behandeld. Voor fragmentgrenzen worden docentcorrecties bovendien gegroepeerd naar relatieve verticale paginazone, fragmenthoogte, paginavorm en de breedte van de witte stroken bij de grenzen. Een layoutprofiel wordt pas gebruikt na minimaal drie overeenkomende voorbeelden; anders blijft het algemene profiel de terugvaloptie. De oorspronkelijke, handmatig opgeslagen grenzen blijven leidend.

## Visuele antwoordopties in stap 4

Meerkeuzeopties worden als afzonderlijke records opgeslagen. Een optie kan tekst, een afbeelding of een combinatie bevatten. Wanneer een antwoordmogelijkheid uit een grafiek, schema, stamboom of respirogram bestaat, kan de docent de uitsnede rechtstreeks op de zichtbare vraagafbeelding selecteren.

- Gebruik de knop onder een bronpagina om nieuwe afbeeldingsopties in lettervolgorde A–F toe te voegen.
- Wanneer OCR de antwoordletters al heeft herkend, kan de docent via de betreffende optie een afbeelding toevoegen of vervangen.
- Bij meerpagina-vragen kiest de docent eerst de bronpagina.
- De selectie wordt uit de oorspronkelijke pixels van de gerenderde PDF-pagina gemaakt en als PNG opgeslagen; de bron-PDF verandert niet.
- De uitsnede wordt samen met de overige vraaganalyse in de bestaande examenevidence bewaard en verschijnt opnieuw in de integrale eindcontrole.
- Zodra de docent de antwoordoptielijst zelf wijzigt, wordt die lijst expliciet leidend. Verwijderde OCR-opties keren daardoor niet terug bij het opnieuw openen.
- Een vraag kan pas als gecontroleerde meerkeuzevraag worden goedgekeurd wanneer minimaal twee complete antwoordopties zijn vastgelegd.

De afbeelding wordt niet door OCR geïnterpreteerd. De docent controleert de visuele inhoud en de koppeling met de antwoordletter.

## Gesloten antwoordalternatieven in stap 4

Bij een gesloten vraag kan stap 4 ook twee herkenbare antwoordalternatieven tonen, bijvoorbeeld *wel een conclusie* en *geen conclusie*. De herkenning is een voorstel op basis van de tekstlaag en is geen inhoudelijke beoordeling van het juiste antwoord.

- Kies bij een vraag het type **Gesloten antwoord** om de editor voor antwoordalternatieven te openen.
- Controleer de voorgestelde teksten aan de hand van de vraagafbeelding en pas ze zo nodig aan.
- De opties blijven bewaard wanneer het vraagtype tijdelijk wordt gewijzigd.
- Bestaande docentcorrecties blijven leidend; automatisch herkennen vervangt ze niet.
- Bij een gesloten vraag zijn antwoordopties niet verplicht. Als er wel opties zijn voorgesteld, worden ze meegenomen in de review en gecontroleerd op lege inhoud.

## Technische verankering van contextfragmenten

Een contextfragment wordt technisch verankerd aan de fysieke PDF-pagina waarop de uitsnede staat. Een goedgekeurde vraagstart op diezelfde pagina is niet vereist: context kan immers op een aparte pagina staan. Als er wel een vraagstart op dezelfde pagina staat, wordt die als optioneel technisch anker opgeslagen. De inhoudelijke koppeling (`question_numbers`) blijft een afzonderlijke relatie en mag naar vragen op andere pagina's verwijzen; zij wordt nooit uit het technische anker afgeleid.

## API

- `GET /api/exams/{exam_id}/learning-profile`: transparant overzicht van beschikbare leervoorbeelden en actieve kenmerken.
- Vraagstartreviews worden als leervoorbeeld opgeslagen bij het expliciet afronden van de betreffende detectiestap.

## Uitbreiding

De leerkring omvat vraagstarts, vraagfragmenten en contextfragmenten. Vraagstartkenmerken worden gebruikt als uitlegbare rangschikkingshint en worden pas actief vanaf vijf voorbeelden per kenmerk. Bij de moderne visuele review van opgaven worden handmatig aangepaste boven- en ondergrenzen als pixeloffsets ten opzichte van het automatische voorstel bewaard. Vraaggrenzen en contextgrenzen hebben afzonderlijke profielen en worden vanaf drie expliciet goedgekeurde correcties met de mediaan toegepast. De correctie blijft binnen de beschikbare witte grensrijen; vraagfragmenten kunnen niet over elkaar heen schuiven en contextcorrecties blijven binnen de ruimte tussen gekoppelde vragen. Wanneer een veilige grens ontbreekt, blijft het oorspronkelijke voorstel staan. De oudere tekstgebaseerde contextreview behoudt daarnaast haar eigen vraagbereikprofiel, dat vanaf vijf voorbeelden actief wordt. Handmatig opgeslagen contexten en eerdere docentbeslissingen blijven onaangetast.

 
## Gegevensopslag bij versie-overstap

Versies 0.18 en 0.19 gebruiken bewust dezelfde gegevensmap `examenverwerker/data` via `resolve_shared_data_root`. De bestaande examendatabase en bron-PDF's blijven daardoor in beide versies beschikbaar; examens hoeven niet opnieuw geïmporteerd te worden. Start 0.18 en 0.19 niet gelijktijdig, omdat beide versies dezelfde SQLite-database gebruiken. De aparte `start-test.bat` gebruikt wel een geïsoleerde testmap.

## Veilige testomgeving

- `start.bat` gebruikt de gedeelde gegevensmap van de examenverwerker. Bestaande examens blijven daarin beschikbaar.
- `start-test.bat` start dezelfde applicatie met een **afzonderlijke** gegevensmap (`test-data/` in deze versie-map). Daarmee kunnen nieuwe imports en bugtests worden uitgevoerd zonder de bestaande examendatabase te wijzigen. Stop een eventueel draaiende server eerst met `Ctrl+C`; de testlauncher gebruikt eveneens poort 8000.
- De testbibliotheek is bewust leeg. Importeer er een kopie of nieuw testexamen; de bestaande tweede examenimport staat niet in deze testbibliotheek.
- `test-data/` is uitgesloten van Git.


## Testpakket downloaden

Na een volledig geslaagde GitHub Actions-test bouwt de ontwikkelbranch automatisch
een Windows-testpakket. Open de geslaagde workflowrun bij pull request #44 en
download het artifact **examenverwerker-0.19.9-test**. Pak het artifact één keer
uit in een eigen testmap en start daarna `start-test.bat`.

De testlauncher gebruikt een afzonderlijke gegevensmap. Importeer voor de test
een kopie van een examen; de bestaande examenbibliotheek wordt niet gewijzigd.
Gebruik het pakket niet als productieversie zolang pull request #44 niet is
beoordeeld en samengevoegd.

## Lokale start en versies herkennen

- Start de applicatie vanuit deze map met `start.bat` of `start.ps1`. De scripts tonen bij het starten de versie en de lokale URL.
- De startprocedure zoekt een vrije poort vanaf 8000 tot en met 8010. Als bijvoorbeeld een oudere instantie nog op poort 8000 draait, wordt deze niet afgesloten; de nieuwe instantie start op 8001. De browser wordt naar de nieuwe instantie geleid.
- Controleer na het starten de versievermelding rechts naast de applicatienaam. Voor deze iteratie moet daar **0.19.8** staan.
- Als geen vrije poort wordt gevonden, sluit dan een oude lokale examenverwerker en start opnieuw. Er worden nooit automatisch bestaande processen beëindigd.


### Bestanden verwijderen in fase 1

In een nog niet bevestigde werkruimte kan een bron-PDF met **Verwijderen** worden verwijderd. De werkruimte wordt direct bijgewerkt. Het laatste bestand en bestanden in een bevestigde verwerking zijn beschermd.


## Bibliotheekbeheer

Niet-gepubliceerde examenwerkruimtes kunnen vanuit de examenbibliotheek afzonderlijk worden verwijderd. De app vraagt expliciet om bevestiging en verwijdert daarna de bijbehorende bron-PDF's, afgeleide fragmenten, caches, workflowgegevens en leerfeedback. Gepubliceerde examens zijn vanuit deze lijst beschermd tegen verwijdering.


### Gesloten antwoordvormen opnieuw herkennen

Wanneer een vraag handmatig op **Gesloten antwoord** wordt gezet, vraagt de interface
de server om de antwoordvorm opnieuw te herkennen op basis van het goedgekeurde
vraagfragment. De herkenning ondersteunt zowel binaire vormen (zoals juist/onjuist
en wel/geen) als antwoordschalen met drie of meer alternatieven (zoals
hoger/gelijk/lager en meer/evenveel/minder). Als de PDF-tekstlaag onvoldoende
informatie bevat, wordt lokale OCR op de vraagafbeelding geprobeerd.

De voorgestelde alternatieven blijven gewone, bewerkbare antwoordopties. Een
antwoordlijst die de docent al handmatig heeft aangepast, wordt niet door een
nieuwe automatische herkenning vervangen. De herkenning bepaalt nooit welk
alternatief inhoudelijk juist is.
