# Handover Examenverwerker 0.21.2 — gesloten antwoordvormen als tekstvelden

## Doel en uitgangspunt

Deze release bouwt voort op 0.21.1. In stap 4 worden gesloten antwoordwaarden nu als gewone, bewerkbare tekstvelden opgeslagen, volledig los van A–Z-meerkeuzelabels. De MC-editor blijft ongewijzigd. Bestaande 0.21.1-reviews worden bij het heropenen gemigreerd; de aparte reviewstatus voor gesloten antwoordwaarden voorkomt dat de MC-status automatische herkenning blokkeert.

- Applicatieversie: `0.21.2` in `examenverwerker/__init__.py`.
- Bronmap blijft `examenverwerker/0.19/` om de portable installatiestructuur en bestaande gegevensmap compatibel te houden.
- Werkbranch: `bouw/examenverwerker-0.21-erratum-score`.
- Examen-/leerdatasynchronisatie blijft uitsluitend op `bouw/examenverwerker-0.19-voorzichtig`.
- PR #73 is op 17 december 2026 samengevoegd naar `main` (mergecommit `dfd5228fdade3de5e4622bd5b0095ef4d6435b84`). De releasebranch blijft behouden.
- De openbare beheerpagina bevat in de releasebranch de versiepin 0.21.2; daadwerkelijke deployment wordt pas bevestigd na controle van de websitepublicatieworkflow.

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
- Het pakket haalt de versie rechtstreeks uit `examenverwerker.__version__`; verwachte artifactnaam voor deze patch is exact `examenverwerker-0.21.2-portable`.
- Lokale databases, examendata, gesynchroniseerde leerdata, tests, tokens en gebruikersinstellingen worden niet in het portable pakket opgenomen.
- `beheer/index.html` in deze werkbranch zoekt alleen naar geslaagde runs van `bouw/examenverwerker-0.21-erratum-score` en naar het versiegebonden portable artifact.
- De adminpagina-code staat sinds PR #73 op `main`; de releasebranch wijzigt de vastgepinde artifactversie naar 0.21.2. Controleer na de geslaagde build en merge de Pages-deployment en de openbare downloadknop.

## Validatiestatus

- Branch-head voor deze validatieronde: `5e97a5025b0d2762611f1c6a3fee46e1b38f1ef3`; push-workflowrun `50121997473` is hierop gestart. Controleer of volgende commits na deze head de run hebben ingehaald.
- Controleer de actuele head-run, alle jobs, Python-tests, JavaScript-syntax, echte-examendiagnose en de Windows-job.
- Er mag pas een downloadlink als definitieve 0.21.2-release worden gegeven wanneer de Windows-build voor de exacte actuele branch-head geslaagd is en artifact `examenverwerker-0.21.2-portable` aanwezig is.
- Na build: download het artifact, inspecteer de ZIP-inhoud, controleer `examenverwerker/__init__.py` = 0.21.2, verifieer dat `start.bat`, `start.ps1` en de nieuwe updater aanwezig zijn en dat er geen database, examendata, synchronisatieconfiguratie of tokens in zitten.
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

## Vrijgavevalidatie 0.21.2 — 17 december 2026

- PR #75 is samengevoegd naar `main`; mergecommit: `c07fe155ff4b5579c615de3885dfa2ff497a3774`.
- De vaste updatebranch is naar exact die mergecommit verplaatst.
- Op de PR-commit slaagden de 498 Python-tests, JavaScript-controle, echte VWO-examendiagnose, beheerbrowser, homepagebrowser, practicebrowser en browser-practical.
- De Windows-upgradejob wordt uitsluitend op de vaste releasebranch uitgevoerd. Daarom start na deze handoverwijziging een branch-pushbuild die ook de Windows-startcontrole en portable ZIP-build uitvoert.
