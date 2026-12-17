# Handover Examenverwerker 0.21.1 — releasekandidaat

## Doel en uitgangspunt

Deze release brengt de 0.20-functionaliteit voor gesloten antwoordcategorieën en labels-only meerkeuze samen met een veilige updateketen en correcte verwerking van expliciete onvoorwaardelijke scorecorrecties in CV-aanvullingen. Patch 0.21.1 herstelt bovendien de opslagstatus van stap 5 en de publicatieclassificatie van gesloten categorieën.

- Applicatieversie: `0.21.1` in `examenverwerker/__init__.py`.
- Bronmap blijft `examenverwerker/0.19/` om de portable installatiestructuur en bestaande gegevensmap compatibel te houden.
- Werkbranch: `bouw/examenverwerker-0.21-erratum-score`.
- Examen-/leerdatasynchronisatie blijft uitsluitend op `bouw/examenverwerker-0.19-voorzichtig`.
- `main`, de synchronisatiebranch en de live website zijn niet gewijzigd.
- PR #73 is een open draft naar `main`; niet samenvoegen zonder expliciete vrijgave.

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
- Het pakket haalt de versie rechtstreeks uit `examenverwerker.__version__`; verwachte artifactnaam is exact `examenverwerker-0.21.1-portable`.
- Lokale databases, examendata, gesynchroniseerde leerdata, tests, tokens en gebruikersinstellingen worden niet in het portable pakket opgenomen.
- `beheer/index.html` in deze werkbranch zoekt alleen naar geslaagde runs van `bouw/examenverwerker-0.21-erratum-score` en naar het versiegebonden portable artifact.
- De adminpaginawijziging staat nog op de draft PR. Zolang die niet wordt vrijgegeven en gedeployed, verandert de live beheerpagina niet.

## Validatiestatus

- Laatste relevante branchcommit vóór deze handover: `e60537507583dfcbbcae8caba41be6868370df3a` (0.21 changelog) of de latere commit op deze branch; controleer de huidige branch-head en workflowrun vóór vrijgave.
- Recente workflowrun `50074108994` (pull_request) en `50074096515` (push) zijn gestart op commit `370289194117b469365303d6ac52081a542ad134`, maar zijn door vervolgende commits ingehaald/geannuleerd. Deze runs zijn dus niet het definitieve bewijs voor de uiteindelijke broncode.
- Nieuwe workflows worden na de laatste commit automatisch gestart. Controleer de laatste branch-head-run, alle jobs, de Python-tests, JavaScript-syntax, echte-examendiagnose en de Windows-job.
- Er mag pas een pakketlink als definitieve 0.21-release worden gegeven wanneer een volledige Windows-build voor exact de actuele branch-head geslaagd is en het artifact `examenverwerker-0.21.0-portable` aanwezig is.
- Na build: download het artifact, inspecteer de ZIP-inhoud, controleer `examenverwerker/__init__.py` = 0.21.0, verifieer dat `start.bat`, `start.ps1` en de nieuwe updater aanwezig zijn en dat er geen database, examendata, synchronisatieconfiguratie of tokens in zitten.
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

## Vrijgaveversie 0.21.1
- De Windows-portable build moet voor exact de actuele branch-head slagen en artifact `examenverwerker-0.21.1-portable` opleveren.
- Versie in `examenverwerker/__init__.py`, beheerpagina en README moeten alle `0.21.1` tonen.
- Het ZIP-bestand moet na download worden gecontroleerd op startbestanden/updater en op afwezigheid van database, examendata, synchronisatieconfiguratie en tokens.
- De beheerpagina en automatische updatewijzigingen blijven onderdeel van draft PR #73; dit zijn geen live-wijzigingen zolang de PR niet is gemerged en gedeployed.
