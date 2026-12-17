# Handover Examenverwerker 0.21.3 — dubbele curriculumrubricering havo 2021/2022

## 0.21.3 — dubbele curriculumrubricering havo 2021/2022

De blokkade voor havo 2021 is opgelost door historische examenvragen niet aan een fictieve jaar-taxonomie te koppelen. Iedere vraag moet twee inhoudelijke koppelingen krijgen:

1. **Huidig examenprogramma havo vanaf CE 2024.** De rubricering gebruikt de huidige CE-specificatie uit de CvTE-syllabus havo 2027, versie 2 (juli 2025). De conceptsyllabus 2028 wordt niet als definitief vastgesteld behandeld.
2. **Nieuw examenprogramma havo, beoogde invoering vanaf 2029.** Hiervoor wordt het SLO-conceptexamenprogramma biologie havo, versie 2 (31 maart 2026), gebruikt. De applicatie toont dit nadrukkelijk als concept, niet als definitief programma.

Technische uitwerking:
- `rubricering-taxonomy.json` heeft schemaVersion 2 en bevat `programmeFrameworks.havo.current` en `programmeFrameworks.havo.from2029`.
- De nieuwe lijst bevat 23 eindtermen die volgens het SLO-raamwerk onder CE of SE-CE vallen. SE-only-eindtermen zijn niet beschikbaar bij centrale examenvragen.
- De docent kiest per vraag een toekomstige eindterm, of kiest “geen directe koppeling” en motiveert dit verplicht. Een leeg veld blokkeert afronding.
- De huidige en toekomstige koppeling worden samen met hun framework-ID, bron, eindterm, concept/subdomein en reviewstatus opgeslagen.
- De API en stapafronding valideren beide koppelingen. De publicatiebouwer controleert opnieuw de huidige thema-/eindterm-/conceptkoppeling, de SLO-eindterm, subdomein, CE/SE-CE-toewijzing en een eventuele motivering voor geen directe match.
- De publicatiebouwer weigert havo 2021/2022 expliciet als de dubbele modus ontbreekt. Dit voorkomt dat oude opgeslagen data de beheerinterface omzeilt.
- De bestaande jaar-taxonomieën 2023–2027 en de 691 legacy-koppelingen blijven ongewijzigd. De dubbele modus geldt alleen voor havo 2021 en 2022.

Bronnen:
- Huidig examenprogramma: https://www.examenblad.nl/system/files/exam-document/2025-07/syllabus-biologie-havo-2027-versie-2.pdf
- SLO-conceptprogramma: https://www.slo.nl/publish/pages/22459/conceptexamenprogramma-biologie-havo-versie-2.pdf
- Conceptsyllabus havo 2028 (niet als vastgesteld gebruikt): https://www.examenblad.nl/system/files/exam-document/2026-02/conceptsyllabus-biologie-havo-2028-versie-1.pdf

## PR #76 — validatie en vrijgave

- PR #76: https://github.com/aadpors/biologie-in-ontwikkeling/pull/76 — samengevoegd op 17 december 2026.
- Werkbranch: `bouw/rubricering-dubbel-programma-havo`.
- Laatste geteste PR-head: `b0b7b56ec9636ec00f56a283805229660bf75c67`.
- Examenverwerker-run `50137281331`: volledig geslaagd, inclusief Python-tests, JavaScript-syntax en echte-vwo-examendiagnose.
- Website-run `50137281487`: alle jobs geslaagd, inclusief validate, homepage-browser, admin-browser, practice-browser en browser-practical.
- Mergecommit: `2ccc3c4e48b615c062f9b46dc8d7403baf3c3fa9`.
- Status: code is geïntegreerd, releasebranch bijgewerkt en Windows-portable build afgerond. Het 0.21.3-pakket is gemaakt en inhoudelijk gecontroleerd.

## Doel en uitgangspunt

Deze release bouwt voort op 0.21.1. In stap 4 worden gesloten antwoordwaarden nu als gewone, bewerkbare tekstvelden opgeslagen, volledig los van A–Z-meerkeuzelabels. De MC-editor blijft ongewijzigd. Bestaande 0.21.1-reviews worden bij het heropenen gemigreerd; de aparte reviewstatus voor gesloten antwoordwaarden voorkomt dat de MC-status automatische herkenning blokkeert.

- Applicatieversie: `0.21.3` in `examenverwerker/__init__.py`.
- Bronmap blijft `examenverwerker/0.19/` om de portable installatiestructuur en bestaande gegevensmap compatibel te houden.
- Werkbranch: `bouw/examenverwerker-0.21-erratum-score`.
- Examen-/leerdatasynchronisatie blijft uitsluitend op `bouw/examenverwerker-0.19-voorzichtig`.
- PR #73 (0.21.2) en PR #76 (dubbele curriculumrubricering) zijn op 17 december 2026 samengevoegd naar `main`. PR #76 mergecommit: `2ccc3c4e48b615c062f9b46dc8d7403baf3c3fa9`.
- `main` en de beheerpagina zijn bijgewerkt naar 0.21.3. De vaste releasebranch moet nog worden bijgewerkt en de Windows-portable build moet voor die branch-head slagen.

## 0.21.2 — gesloten antwoordvormen zijn gewone tekstvelden

De scheiding tussen gesloten vragen en meerkeuzevragen is nu ook in stap 4, de reviewopslag en de API volledig doorgevoerd.

- Gesloten vragen gebruiken het veld `closed_answer_options`: een lijst gewone tekstwaarden, bijvoorbeeld `["juist", "onjuist"]` of `["stijgen", "dalen"]`.
- De editor toont **Gesloten antwoordvorm:** met één bewerkbaar tekstveld per waarde. Er staat geen A/B-label, letterbadge of letterverwijderknop naast gesloten waarden.
- Alle gesloten antwoordvormen gebruiken dezelfde bediening, tot zes waarden. Toevoegen en verwijderen slaan direct op; tekstwijzigingen vallen onder autosave.
- Echte meerkeuzevragen gebruiken alleen `options` met aaneengesloten A–Z-labels en de bestaande invoer voor de laatste optieletter. De MC-reviewstatus en de gesloten-antwoordreviewstatus worden apart bewaard.
- De server migreert oude 0.21.1-gesloten opties met A/B + tekst naar `closed_answer_options` en leegt `options`. Ook oude samengevoegde vormen worden gesplitst als terugval.
- De leerlingpublicatie blijft de samengevoegde `closed_answer_form` gebruiken voor gesloten invulmatrices. De nieuwe aparte tekstwaarden worden daaruit opgebouwd; de bestaande leerlinginteractie verandert niet.
- Regressietests controleren gewone gesloten waarden, migratie van oude A/B-tekst, gescheiden reviewstatus en behoud van echte MC A–D.

## Oorzaak van het eerdere 0.20-probleem

De 0.20-portable build had semantisch versie `0.20.0`, maar de meegeleverde updater haalde code op van `main`. Daar stond nog `0.19.49`. Bij het starten kon de updater dus een nieuwere installatie overschrijven met oudere programmabestanden. Dat verklaart zowel het getoonde versienummer 0.19.49 als het terugkeren van de oude vraagoptie-editor.

Een package-bump zonder aanpassing van de updater en startbootstrap was daarom niet voldoende.

## 0.21-fixes

### Vraagtype en meerkeuze (stap 4)

- Meerkeuzevragen bewaren alleen aaneengesloten labels A-Z.
- In de browser wordt alleen de laatste optieletter ingevoerd, bijvoorbeeld `D` voor A-D.
- Bij meerkeuze worden geen tekstvelden voor antwoordopties opgebouwd. De serializer stuurt uitsluitend labelobjecten, zonder optie-tekst of optie-afbeelding.
- Gesloten classificatievragen houden hun tekstuele categorieën en blijven los van de labels-only meerkeuzeweergave.
- Testdekking: MC zonder optie-inhoud, laatste-letterbediening en opslagpayload met alleen labels.

### Veilige updater en Windows-start

- `auto_update.py` haalt code op van `bouw/examenverwerker-0.21-erratum-score`, niet van `main`.
- Voor het toepassen leest de updater de lokale en remote `__version__` uit `examenverwerker/__init__.py`. Een remote versie die semantisch ouder is, wordt geweigerd. Dit blokkeert expliciet het scenario 0.21.0 lokaal versus 0.19.49 remote.
- De remote versieblob wordt op Git-blobhash gecontroleerd; de bestanden blijven deel van de bestaande transactionele staging/backup/rollbackprocedure.
- `start.bat` en `start.ps1` downloaden bij iedere normale start eerst de actuele updater van de releasebranch naar `auto_update.bootstrap.tmp`. Pas na een geslaagde download wordt de updater vervangen en uitgevoerd.
- Als de bootstrapdownload niet lukt, wordt de lokale oude updater niet uitgevoerd. De bestaande applicatie start dan zonder update, zodat een netwerkstoring geen downgrade kan veroorzaken.
- Testdekking: semantische versieparser, downgradeblokkade, toestaan van een upgrade, en bootstrapbron in beide startbestanden.

### Correcte verwerking van HA-1018-a-19-1-c-A2.pdf

Dit document is een **tweede aanvulling op het correctievoorschrift**, geen opgaven-erratum:
- `-c-A2` → `aanvulling_correctievoorschrift`.
- `-o-E` → `erratum` bij het opgavenbestand.

De bestaande CV-aanvullingsworkflow blijft leidend. De wijziging herkent binnen een afzonderlijk vraagfragment alleen een expliciete formulering die zowel een onvoorwaardelijke toekenning (altijd X scorepunten) als de antwoordonafhankelijke reikwijdte noemt (ongeacht of/het gegeven antwoord).

Verwerkingsroute:
1. De import classificeert het bestand als CV-aanvulling.
2. De bestaande supplement-vraagstarts en fragmentgrenzen bepalen het goedgekeurde vraagfragment.
3. De API toont een suggestie op basis van tekst uit dat fragment; de regel kan niet uit een ander vraagfragment worden overgenomen.
4. De docent kiest expliciet **Onvoorwaardelijke scorecorrectie toepassen** en bevestigt de fragmentreview.
5. De server herleest en valideert de scoreregel zelf. Punten en vraagnummer worden niet uit de browserpayload vertrouwd.
6. De correctie wordt pas actief als de volledige CV-aanvullingsstap als afgerond is opgeslagen én de bronhash nog klopt.
7. De bevestigde score wordt gebruikt in antwoordherkenning, scorevergelijkingen en integrale eindcontrole. De regel sluit de vraag niet uit en wordt niet als detectorfout aan de leerlaag gevoerd.

De oorspronkelijke PDF, het oorspronkelijke CV en de vraagfragmenten blijven ongewijzigd.

## Distributie en beheerpagina

- Workflow: `.github/workflows/examenverwerker-019.yml`, workflownaam **Examenverwerker 0.21**.
- De workflow draait op pushes naar de releasebranch en op PR-controles. De Windows-job voert de bestaande start-smoke-test uit en bouwt daarna het portable pakket.
- Het pakket haalt de versie rechtstreeks uit `examenverwerker.__version__`; verwachte artifactnaam voor deze patch is exact `examenverwerker-0.21.3-portable`.
- Lokale databases, examendata, gesynchroniseerde leerdata, tests, tokens en gebruikersinstellingen worden niet in het portable pakket opgenomen.
- `beheer/index.html` zoekt alleen naar geslaagde runs van `bouw/examenverwerker-0.21-erratum-score` en naar het versiegebonden portable artifact `examenverwerker-0.21.3-portable`.
- De beheerpagina en de vaste releasebranch zijn vastgepind op 0.21.3. GitHub Pages-build en -deployment-run `50139968127` zijn geslaagd. De openbare pagina kon in deze controle niet rechtstreeks worden opgehaald; de broncodepin en het versiegebonden artifact zijn wel gecontroleerd.

## Validatiestatus

- PR #76 is volledig groen voor de geteste head `b0b7b56ec9636ec00f56a283805229660bf75c67`; de samengevoegde code staat in main-commit `2ccc3c4e48b615c062f9b46dc8d7403baf3c3fa9`.
- Vaste releasebranch `bouw/examenverwerker-0.21-erratum-score` staat op `fedbbda5dd8b8c420386cf1bcd8547b1983741af`.
- Releaseworkflowrun `50138852671` op die exacte branch-head is volledig geslaagd; de Python/JavaScript/diagnosejob en de Windows-startcontrole/portable-buildjob hebben beide `success`.
- Windows-smoketest: succes. De test controleert de bestaande installatie-updater en bouwt daarna het portable pakket.
- Artifact `examenverwerker-0.21.3-portable`, ID `17156185436`, grootte 392.956 bytes. Artifact-URL: https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50138852671/artifacts/17156185436.
- Downloadpakket SHA-256: `343a6d50aef03f5b5a6885211900b01cf3da8541ac45842c63ae707eb4f9c813`.
- Lokale ZIP-inspectie: 38 entries; ZIP-integriteit geslaagd; `examenverwerker/__init__.py` is 0.21.3; `start.bat`, `start.ps1`, `auto_update.py`, README en CHANGELOG aanwezig; updater wijst naar de vaste releasebranch; alle 21 Python-modules compileren; geen databases, examendata, synced-data, tests, tokens, syncconfiguratie of gebruikersinstellingen aanwezig.
- De release is dus beschikbaar als portable pakket. De Windows-smoketest is automatisering, geen vervanging van een eigenaarstest met een echte bestaande installatie. Laat bij de eerste echte update de lokale database intact en controleer na start de weergegeven versie en de MC-editor.
- De Windows-smoketest is automatisering, geen vervanging van een eigenaarstest met een echte bestaande installatie. Laat bij de eerste echte update de lokale database intact en controleer na start de weergegeven versie en de MC-editor.

## Veiligheidsgrenzen en vrijgave

- Nooit de synchronisatiebranch met programmabestanden vervangen; die branch blijft datasetbron.
- Geen data, database, PDF's, fragmentgrenzen, reviews of leerdataset aanpassen tijdens een programmaupdate.
- Geen main/live deployment of PR-merge claimen voordat die werkelijk is uitgevoerd en gevalideerd.
- Bij iedere fout: release blokkeren, oorzaak in dit document vastleggen, regressietest toevoegen en de volledige relevante workflow opnieuw laten draaien.


## 0.21.1 — regressiecorrecties op gesloten antwoorden en stap 5

### Stap 5 — vraagtype, punten en opties
- De browsercode gebruikte `optionReviewState` in de wijzigingshandlers en in de opslagpayload zonder de variabele te initialiseren.
- De state wordt nu bij openen opgebouwd uit `options_reviewed` in de opgeslagen vraagreview. Eerder handmatig aangepaste antwoordopties blijven daardoor herkenbaar en worden niet door automatische herdetectie overschreven.
- Regressietest: `test_option_review_state_is_initialized_and_restored_before_step_five_save`.

### Publicatie van gesloten categorieën
- Oorzaak van de A/B-weergave: de publicatiebuilder behandelde elke vraag met twee of meer antwoordrecords als meerkeuze vóórdat de gesloten vraagclassificatie werd beoordeeld.
- De typekeuze is verplaatst naar `scripts/exam-interaction-type-utils.mjs` en krijgt nu expliciete gesloten antwoordvormen voorrang, waaronder `stijgen / dalen`.
- Bij een onjuiste gesloten typeherkenning van een echte meerkeuzetabel krijgen een CV-meerkeuzeclassificatie en de afzonderlijke bronoptielijst voorrang, behalve wanneer de twee antwoordteksten een herkende gesloten binaire categoriecombinatie vormen.
- Regressietests dekken `stijgen / dalen`, echte MC-tabellen, A–F-labels en conflicterende CV-classificaties.
- De publicatiefingerprint bevat een versienummer voor de opbouwlogica, zodat een codewijziging zonder wijziging van bron-PDF of reviewdata toch tot een nieuwe datasetopbouw leidt. De publicatieworkflow wordt ook door wijzigingen aan de builder/helper gestart.

## Vrijgaveversie 0.21.2
- De Windows-portable build moet voor exact de actuele branch-head slagen en artifact `examenverwerker-0.21.2-portable` opleveren.
- Versie in `examenverwerker/__init__.py`, beheerpagina en README moeten alle `0.21.2` tonen.
- Het ZIP-bestand moet na download worden gecontroleerd op startbestanden/updater en op afwezigheid van database, examendata, synchronisatieconfiguratie en tokens.
- De beheerpagina en automatische updatewijzigingen blijven onderdeel van draft PR #73; dit zijn geen live-wijzigingen zolang de PR niet is gemerged en gedeployed.
