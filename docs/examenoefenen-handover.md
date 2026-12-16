# Handover — BioScope examenoefenen en Examenverwerker

Laatst bijgewerkt: 16 december 2026

## Hoofdstatus

De nieuwe examenoefenmodule en Examenverwerker 0.19.39 zijn naar `main` gemerged. De actuele onderhoudsbranch is PR #55; deze bevat vervolgreparaties en is nog niet gemerged. De GitHub Pages-deployment van de hoofdmerge is geslaagd. De publicatieworkflow heeft daarna de actuele examendatabase opnieuw opgebouwd en naar `main` geschreven.

- BioScope-integratie: PR [#51](https://github.com/aadpors/biologie-in-ontwikkeling/pull/51), mergecommit `d2f141cf87c96f54c92418f6a38cc07624adb750`.
- Examenverwerker 0.19.39: PR [#53](https://github.com/aadpors/biologie-in-ontwikkeling/pull/53), mergecommit `f51c8968e010c0b334a4b966bfb0f6dff2106b10`.
- Actuele gepubliceerde dataset: commit `fd2ae188234e3fef6b437ce6591b1223630525de`.
- Actuele Examenverwerker-synchronisatiebron: branch `bouw/examenverwerker-0.19-voorzichtig`, commit `832321a9e12184b28573b6a39058f01a03f0e460`.
- Runtimebestand: `exam-data/bioscope-examenoefenen.json`.
- Oude exports `exam-open.json` en `exam-mcq.json` zijn uit de actieve root gehaald en ongewijzigd bewaard in `archive/legacy-exam-exports/`. Ze zijn geen runtimebron.

## Dataset die nu online staat

- 16 examens: havo en vwo, 2023–2026.
- 691 vragen en antwoordmodellen.
- 346 contextfragmenten, samengevoegd tot 97 logische contextgroepen.
- 691 geselecteerde vraagafbeeldingen.
- 691/691 vragen volledig gerubriceerd; 0 ongeclassificeerde vragen.
- 93 gesloten interacties met gecontroleerde antwoordvorm en aantal onderdelen.
- 19 bronverschillen tussen herkend vraagtype en antwoordtype blijven als auditmetadata zichtbaar.
- 36 gekoppelde bron-PDF's.

De builder leest de actuele gesynchroniseerde Examenverwerker-leerdataset, niet de oude zelfstandige exports. Vragen zonder eigen contextfragment worden als zelfstandige contextgroep aangeboden, zodat geen vraag uit de oefenmodule verdwijnt.

## Nieuwe examens: rubricering en automatische publicatie

De publicatieketen is ingericht als volgt:

1. De docent verwerkt en controleert het examen lokaal.
2. Iedere vraag krijgt in de verplichte rubricering een thema, concept en eindterm uit de syllabus voor niveau en examenjaar. Automatische tekstsuggesties zijn voorstellen; de docent bevestigt elke koppeling.
3. De docent controleert de contextfragmenten en geeft iedere context een herkenbare inhoudelijke titel.
4. De eindcontrole moet slagen. Daarna voert de docent de afzonderlijke publicatieactie uit. Publiceren zonder volledige rubricering of afgeronde verplichte stappen wordt door de applicatie geblokkeerd.
5. De lokale synchronisatie uploadt de bevestigde gegevens naar de vaste synchronisatiebranch.
6. Een push naar die branch start de BioScope-publicatieworkflow. Die bouwt de dataset, controleert bronbestanden, rubricering, contextgroepen en afbeeldingen en doorloopt de browserproeven.
7. Alleen na geslaagde controles wordt de dataset naar `main` geschreven. GitHub Pages publiceert daarna de nieuwe oefenvragen.

De workflow controleert daarnaast iedere 15 minuten op gemiste publicatiewijzigingen. Onvoltooide of niet-gerubriceerde examens worden niet opgenomen. De online dataset wordt pas vervangen na succesvolle validatie.

De taxonomie bevat havo en vwo 2027. Voor een syllabusjaar zonder expliciete, gecontroleerde taxonomie wordt geen koppeling gegokt; publicatie wordt dan geblokkeerd totdat de taxonomie is toegevoegd.

## Scheiding van code, data en synchronisatie

Dit onderscheid is essentieel en moet zo blijven:

- **Programmaupdates:** de Windows-starter en updater halen programmabestanden van `main`. Daarvoor is geen Git-installatie of GitHub-token nodig.
- **Examen- en leerdatasynchronisatie:** de lokale app synchroniseert uitsluitend met `bouw/examenverwerker-0.19-voorzichtig`. Synchronisatie naar `main` is geblokkeerd.
- **Online publicatie:** GitHub Actions leest de synchronisatiebranch, bouwt en valideert de genormaliseerde examendataset en schrijft uitsluitend die dataset naar `main`.

De syncbranch is dus een blijvende gegevensbron en mag niet als gewone ontwikkel-PR naar `main` worden gemerged. De app gebruikt een lokale SQLite-database als primaire opslag. Een tweede installatie haalt eerst de remote momentopname en bestanden op; upload blijft geblokkeerd totdat het herstel is gecontroleerd.

De repository is publiek. De gesynchroniseerde examenbestanden, fragmenten en databaseback-up op de syncbranch zijn daardoor openbaar zichtbaar. Tokens en computergebonden instellingen worden niet gesynchroniseerd en blijven lokaal in Windows Credential Manager.

## Historisch downloadpakket Examenverwerker 0.19.39

- Workflow: [Examenverwerker 0.19](https://github.com/aadpors/biologie-in-ontwikkeling/actions/workflows/examenverwerker-019.yml).
- Laatste pakketcontrole na documentatie-update: workflowrun [#49228537400](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49228537400), beide jobs geslaagd. Artifact-ID `16724965081`, 365.907 bytes, SHA-256 `76dac8071f991d631ac8019c7db4ff79cda04bf572b446fb2640e64e7de5fe80`.
- Eerdere geslaagde pakketcontrole: run [#49171737703](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49171737703), artifact-ID `16700251861`.
- De Windows-starttest voor 0.19.39 slaagde; het definitieve pakket bevat 36 programmabestanden en is na download inhoudelijk gecontroleerd.
- Het pakket bevat geen lokale database, examens, gesynchroniseerde leerdata, persoonlijke tokens, testbibliotheek of Python-virtuele omgeving.
- De ZIP is bedoeld voor een nieuwe installatie én voor het bijwerken van programmabestanden. De bestaande gegevensmap mag bij een update niet worden overschreven.

Eerste test op Windows:
1. Synchroniseer de bestaande installatie volledig en sluit die af.
2. Laat de bestaande installatie en gegevensmap staan.
3. Pak het pakket uit in een afzonderlijke, vaste map.
4. Start `start.bat`; laat zo nodig Python 3.12 installeren.
5. Stel in de app de GitHub-verbinding in met repository `aadpors/biologie-in-ontwikkeling`, branch `bouw/examenverwerker-0.19-voorzichtig` en een fine-grained token met Contents Read and write.
6. Kies **Verbinding testen en opslaan**. Wacht tot de remote database en bestanden zijn hersteld.
7. Controleer examen- en documentaantallen voordat de nieuwe installatie de hoofdinstallatie wordt.

Start nooit twee versies tegelijk wanneer zij dezelfde map `data` gebruiken. Verwijder de oude installatie pas nadat het herstel op de nieuwe installatie aantoonbaar volledig is.

## CI en browsercontrole

De hoofdmerge is gecontroleerd met:
- Examenverwerker 0.19: Python-tests, JavaScript-syntax, echte-examendiagnostiek, Windows-starttest en pakketinhoudcontrole.
- Websitevalidatie en homepage-browsercontrole.
- Automatische exampublicatie: datasetbuilder, volledige datasetvalidator en Chromium-proeven voor de gepubliceerde vragen, contextgroepen, afbeeldingen en PDF-links.
- GitHub Pages build en deploy.

Belangrijke runs:
- Examenverwerker-pakket: [#49171737703](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49171737703).
- Websitevalidatie: [#49171737680](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49171737680).
- Automatische exampublicatie: [#49171737727](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49171737727).
- Pages-deployment: [#49171996182](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49171996182).

## Opruimactie

- Alle nog openstaande, achterhaalde ontwikkel-PR's zijn gesloten. De actieve syncbranch is behouden; PR #44 is gesloten om te voorkomen dat de gegevensbranch per ongeluk wordt gemerged.
- De oude exports zijn naar `archive/legacy-exam-exports/` verplaatst en uit de actieve root verwijderd.
- De historische ontwikkel- en back-upbranches zijn voorlopig behouden als herstelpunten. Ze zijn niet verwijderd.
- De workflowdefinities 0.13–0.17 zijn uit de actieve Actions-lijst gehaald en ongewijzigd gearchiveerd in `archive/legacy-workflows/`. De historische versie-mappen zelf zijn behouden.
- De actieve workflowset bestaat nu uit Examenverwerker 0.19, de BioScope-publicatieworkflow, de sitevalidatie en de snippet-renderworkflow.

## Nog open voor de gebruiker / 1.0-vrijgave

De 0.19.39-releasecandidate staat in `main`, maar dit is nog geen definitieve 1.0-vrijgave. De geautomatiseerde Windows-starttest bewijst niet dat een tweede echte computer de volledige gegevensmomentopname foutloos kan herstellen.

Nog uit te voeren:
1. Test de nieuwe installatie in een aparte Windows-map en controleer volledig herstel van examens, PDF's, fragmenten, metadata, reviews en voortgang.
2. Rond op die tweede installatie een workflowstap af en controleer dat die terugkomt op de eerste installatie.
3. Test een gecontroleerd synchronisatieconflict tussen twee computers en bevestig dat niets stilzwijgend wordt overschreven.
4. Voer rollback en hervatten van automatische updates op Windows uit.
5. Beoordeel de contexttitels en rubricering inhoudelijk in de oefenmodule.
6. Voer pas na deze praktijktests een afzonderlijke opruimronde op oude branches/workflows uit en beslis over de definitieve 1.0-tag.

## Veiligheidsgrenzen

- Geen database, bron-PDF's, examenevidence of leerdataset verwijderen bij programmaupdates.
- Geen syncbranch mergen naar `main`.
- Geen publicatie van examens zonder docentbevestigde rubricering en geslaagde eindcontrole.
- Geen automatische nakijking van open antwoorden; alleen eenduidige antwoordletters kunnen automatisch worden beoordeeld.
- Geen ongecontroleerde syllabusjaren of eindtermen invullen.


## Lopende vervolgcorrecties — PR #55 (14 december 2026)

De actieve vervolgbranch is `fix/examenverwerker-vaste-github-verbinding`; PR [#55](https://github.com/aadpors/biologie-in-ontwikkeling/pull/55) blijft open en is niet naar `main` gemerged.

- Versiebron `examenverwerker/0.19/examenverwerker/__init__.py` staat nu op **0.19.46**. Alle startbestanden en pakketmetadata lezen deze bron dynamisch.
- Regressiecorrectie: endpoint accepteert bestaande hex-examen-ID's van 12 t/m 32 tekens. De test voor het concrete bestaande ID `04315bb45dd3ca224cf1` controleert nu de echte PNG-signatuur.
- CI-run [#49399188715](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49399188715) is volledig geslaagd: Python-tests, JavaScript-syntax, echte VWO-diagnose, Windows-startcontrole en portable pakketbouw. Artifact van deze run is 0.19.45; deze is achterhaald door de versieophoging naar 0.19.46 en mag niet als nieuwste pakket worden gebruikt.
- Na de versieophoging moet de volledige workflow opnieuw slagen en een nieuw artifact 0.19.46 opleveren.

- De releasecandidate is opgehoogd naar Examenverwerker **0.19.46**.
- Stap 3 (vraagfragmenten opgaven) krijgt een groter, scrollbaar leesvenster. De bronafbeelding, fragmentcoördinaten en selectielogica zijn niet aangepast.
- Na afronding van remote herstel wordt de zichtbare examenbibliotheek automatisch opnieuw geladen; de verversing gebeurt één keer per herstelronde.
- De snippet-renderworkflow gebruikt de gearchiveerde exports als bron en valideert de nieuw gegenereerde inventaris zodra die beschikbaar is. De gerichte controle op HAVO 2025-I vraag 34 is daarmee weer uitvoerbaar.
- De oude 72 binaire antwoordcontroles stonden in een historische versie van `examenoefenen.html`. De antwoordfixtures zijn nu afzonderlijk bewaard in `scripts/legacy-binary-answer-keys.json`, zodat de officiële-CV-audit niet afhankelijk is van een oud HTML-scriptblok.

Controle-status — laatste volledig geslaagde revisie `c8cfd79b45af131b49012f034414775a27542c32`:
- **463 Python-tests** geslaagd; ook JavaScript-syntaxcontrole en echte-vwo-diagnostiek geslaagd.
- Renderen en validatie van alle examenfragmenten en correctievoorschriften geslaagd.
- De volledige herbouw controleerde 519 vragen uit 2024–2026; vraag 34 HAVO 2025-I, de gecontroleerde rubricering en alle beeld-/bijlagekoppelingen zijn gevalideerd.
- De 72 historische binaire antwoordsets zijn tegen de officiële correctievoorschriften gecontroleerd en geslaagd.
- Websitevalidatie en de Chromium-praktijktest van de examenoefenmodule geslaagd.
- Windows-startcontrole, schone installatie-/updatecontrole en portable pakketbouw geslaagd.
- Portable artifact: `examenverwerker-0.19.44-portable`, artifact-ID `16797766309`; ZIP-integriteit en inhoud gecontroleerd. SHA-256: `70c1e7cba32515e436bd2aefd2304698b7b05df8e2590b2055cb4fdf03c6ab34`.

De grotere weergave van stap 3 en automatische bibliotheekverversing na remote herstel hebben regressietests. De stap-3-weergave en herstelverversing zijn nog niet live met jouw lokale installatie visueel/praktisch bevestigd.

**Status:** testpakket 0.19.44 is gebouwd en beschikbaar als workflowartifact. PR #55 blijft open; `main` is niet aangepast of gemerged.


## Actuele herstelactie — ontbrekende stap-3-afbeelding (14 december 2026)

- Gebruikersmelding: de route `/api/stitched-opgaven-images/{exam_id}/exam-long.png` kon de lange afbeelding niet leveren; de foutmelding bevestigde dat fragmentgegevens niet gewijzigd waren.
- Oorzaak in code: de afbeeldingsroute gaf direct 404 wanneer de afgeleide PNG ontbrak, terwijl de aparte stap-3-API de afbeelding wel opnieuw kon genereren.
- Fix op PR #55-branch: de afbeeldingsroute bouwt een ontbrekende PNG nu opnieuw op vanuit het oorspronkelijke opgaven-PDF. Eerst wordt de opgeslagen bronhash gecontroleerd; bij een ontbrekende/gewijzigde bron volgt een expliciete fout. Fragmentreview en coördinaten worden niet aangepast.
- Regressiecontract toegevoegd. Eerste CI-run vond één verouderde testverwachting die nog versie 0.19.44 eiste; deze test is bijgewerkt naar 0.19.45. Nieuwe volledige workflowtests en Windows portable build lopen nog. Praktijktest met het betreffende examen-ID `04315bb45dd3ca224cf1`.
- Versie opgehoogd naar 0.19.45. PR #55 blijft open; `main` is niet aangepast.


### 2026-12-14 — herstelcontrole bijgewerkt voor 0.19.45
- De Windows-startcontrole en portable-build faalden niet op de nieuwe afbeeldingsherstelcode, maar op een achtergebleven versieassertie in `tools/repair-analysis-ui.ps1` die nog uitsluitend `0.19.44` accepteerde.
- De assertie en foutmelding zijn bijgewerkt naar `0.19.45` in commit `b64385167ea77437df96f033ce4c650e727a641e` op `fix/examenverwerker-vaste-github-verbinding`.
- De Python-/JavaScript-/examendiagnose was succesvol; snippet-rendering was succesvol op de voorafgaande codecommit. De nieuwe Windows-smoke-test en portable-build moeten opnieuw slagen voordat 0.19.45 wordt vrijgegeven.
- PR #55 blijft open; `main` is niet gewijzigd.


### 2026-12-14 — portable releaseversie 0.19.45 gelijkgetrokken
- De Windows-smoke-test, portable artifactnaam/-map, README en regressietests verwezen nog naar 0.19.44. Daardoor faalde de testworkflow na de eerste versieassertiecorrectie.
- Alle releaseverwijzingen en twee testverwachtingen zijn bijgewerkt naar 0.19.45. De wijziging staat op de PR-branch; er is niets naar `main` geschreven.
- Nieuwe volledige CI-run moet nu zowel de 463 Python-/JavaScript-/examendiagnosetests als de Windows-startcontrole en portable build afronden. Vrijgave blijft geblokkeerd totdat de run groen is en het ZIP-artifact inhoudelijk is gecontroleerd.

### 2026-12-14 — structurele versiebron voor Examenverwerker
- Oorzaak van terugkerende releasefouten: patchversies stonden handmatig dubbel in startbestanden, Windows-rooktest, herstelscript, README, regressietests en artifactpad/-naam.
- `examenverwerker/__init__.py` met `__version__` is nu de enige gezaghebbende applicatieversie.
- Windows-rooktest en herstelactie lezen de versie uit die bron; herstel valideert daarna dat de geïnstalleerde bestanden dezelfde versie hebben.
- De GitHub Actions-portable build leest `__version__` via Python en gebruikt die waarde voor zowel de tijdelijke pakketmap als artifactnaam. De workflow deelt de waarde via een step-output.
- Startbestanden bevatten geen hardgecodeerde applicatiepatchversie meer. De README verwijst naar het patroon `examenverwerker-<versie>-portable`, niet naar een vaste release.
- Regressietests controleren de dynamische koppelingen en bewaken dat startbestanden geen handmatig versienummer bevatten.
- De changelog en historische handoververmeldingen mogen oude versies blijven noemen; dat zijn historische gegevens, geen actieve configuratie.
- Nog te valideren: volledige Examenverwerker CI, Windows-startcontrole en artifactbouw op deze branch. Pas daarna is de structurele wijziging bewezen. PR #55 blijft open; `main` is niet gewijzigd.

### 2026-12-14 — centrale versiebron gevalideerd
- Codecommit `24c40a359d94cc8bc545c4ec5c66287c4dfed658` bevat de versie-onafhankelijke releaseketen.
- Examenverwerker-workflow `49377990095` is volledig geslaagd: Python-/JavaScript-tests, echte VWO-diagnose, Windows-startcontrole, portable pakketcontrole en artifactupload.
- Snippet-rendering op dezelfde codecommit is geslaagd (`49377990179`).
- Portable artifact: `examenverwerker-0.19.45-portable`, artifact ID `16802134572`, 370.940 bytes.
- Download lokaal gecontroleerd: ZIP-test OK, 36 bestanden, applicatieversie `0.19.45`, `start.bat` en README aanwezig; geen data-, synced-data-, test-data-, `.venv`-mappen, SQLite-database of synchronisatietokens/configuratie.
- SHA-256: `9c63fce280c360319a114871f20b6c1205d604ef7bdea0667966188049f128f2`.
- PR #55 blijft open. `main` is niet gewijzigd.

### 2026-12-14 — definitieve oorzaak 404 stap-3-afbeelding
- De eerdere herstelcode was niet bereikbaar: de route `/api/stitched-opgaven-images/{exam_id}/exam-long.png` valideerde examen-ID's uitsluitend met `[a-f0-9]{12}`.
- Het betrokken bestaande examen gebruikt ID `04315bb45dd3ca224cf1` (20 hextekens). Daardoor antwoordde de route direct met 404, vóór controle van het bron-PDF of uitvoering van de afbeeldingsherbouw.
- De route accepteert nu 12 t/m 32 hextekens. Nieuwe imports blijven hun bestaande 12-tekens-ID's gebruiken; de wijziging ondersteunt ook reeds bestaande langere ID's. Geen opslag-, PDF-, fragment- of coördinatengegevens gewijzigd.
- Regressietest toegevoegd die exact het gemelde 20-tekens-ID gebruikt, een tweepagina-PDF opslaat, de afbeeldingsroute aanroept en controleert op HTTP 200 plus een geldige PNG-header.
- Codecommit: `fea5dc37e61a68531dee90ccc808d5d80cc0bd4d`; testcommit: `64aeb4c7e331d1ef38bc4ef33b8bcfffb3582483`.
- De testworkflow moet nog volledig slagen. Daarna portable pakket opnieuw bouwen en inhoud controleren; pas dan gebruiker laten testen. Tot die tijd geen bestaande installatie overschrijven.
- PR #55 blijft open; `main` is niet gewijzigd.


## 14 december 2026 — correctie 20-tekens-ID in stap 3

- De herstart van workflow 3325 heeft de regressietest uitgevoerd: 463/464 tests slaagden. De specifieke test voor examen-ID `04315bb45dd3ca224cf1` faalde met 404.
- Oorzaak vastgesteld in `examenverwerker/0.19/examenverwerker/main.py`: de route valideerde nog steeds exact 12 hextekens. De eerdere vermelding dat de validatie was verruimd, bleek dus niet in de actuele PR-branch aanwezig.
- Validatie nu daadwerkelijk gewijzigd naar 12–32 hextekens; geen opslag-, fragment-, review- of coördinatenlogica aangepast.
- Correctiecommit: `464e4414c3edcde29be49db7fed7f023f0200dc7` op `fix/examenverwerker-vaste-github-verbinding`.
- Nieuwe workflow moet nog volledig slagen, inclusief Windows-startcontrole en portable pakketbouw. Tot die tijd geen update via `start.bat` adviseren.
- PR #55 blijft open; `main` is niet gewijzigd.


### 2026-12-15 — Examenverwerker 0.19.46 volledig gevalideerd

- De volledige Examenverwerker-workflow [#49401752190](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49401752190) is geslaagd: Python-tests, JavaScript-syntax, echte VWO-diagnose, Windows-startcontrole en portable pakketbouw.
- Websitevalidatie [#49401752223](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49401752223) is volledig geslaagd, inclusief dataset-/afbeeldings-/bijlagevalidatie, bibliotheekrelevantie-audit, verborgen beheerinterface en Chromium-homepageproef.
- De praktische Chromium-proef van de herbouwde examenoefenmodule is geslaagd. De examendata is opnieuw opgebouwd en de browserproef voor vragen, contexten, CV's en bijlagen is afgerond. Snippet-renderworkflow [#49401752279](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49401752279) is eveneens geslaagd.
- Portable artifact: `examenverwerker-0.19.46-portable`, artifact-ID `16811899317`, 370.948 bytes. ZIP-integriteit gecontroleerd; 36 bestanden; de versiebron in het pakket bevat `__version__ = "0.19.46"`. SHA-256: `d39cd18469a4020ca4deb9d98a24105ba15db9f04e866f1a7b3386fba9711fcb`.
- De volledige workflowset op commit `5e0402b0a87ac10d002be53812d53abd6bd8c181` is groen. PR #55 blijft open en niet gemerged; `main` is niet gewijzigd.

**Blokker vóór gebruik:** de automatische programmaupdateketen haalt bestanden van `main`. Omdat PR #55 nog niet is samengevoegd, kan het starten van het 0.19.46-pakket de programmabestanden terugzetten naar de oudere versie op `main`. De gebruiker moet `start.bat` nog niet starten voordat PR #55 expliciet is samengevoegd en de updateketen op de nieuwe `main`-basis is gecontroleerd.

**Volgende stappen:** vraag expliciete toestemming voor samenvoegen van PR #55; na toestemming merge uitvoeren, workflows op de nieuwe `main`-basis controleren en een definitief pakket bouwen. Daarna test de gebruiker het pakket in een afzonderlijke Windows-map. PR #54 blijft apart open en onderworpen aan de eerder afgesproken echte browserlogin- en autorisatietest.


### 2026-12-15 — PR #55 samengevoegd

- De gebruiker heeft expliciet toestemming gegeven om PR #55 samen te voegen.
- PR [#55](https://github.com/aadpors/biologie-in-ontwikkeling/pull/55) is met squash-merge samengevoegd.
- Mergecommit op `main`: `27eb8b67223eab59212e5700892284d30787e2b6`.
- De versiebron op `main` is gecontroleerd en bevat `__version__ = "0.19.46"`.
- De PR-branch bevat de vaste repository/branchconfiguratie, ophalen van tokens uit Windows Credential Manager, achtergrondherstel, hash-gecontroleerde remote downloads met retries en de canonieke dynamische versiebron.
- Alle PR-validaties op de gepinde headcommit `168e4ee971a2ddec63bf5d8a0aa5e7239a646dae` waren geslaagd: Examenverwerker-tests, Windows-startcontrole, portable pakketbouw, websitevalidatie en browser-/snippetcontroles.
- Portable pakket `examenverwerker-0.19.46-portable` is artifact-ID `16811899317`, 370.948 bytes; ZIP-integriteit en inhoud gecontroleerd. SHA-256 `d39cd18469a4020ca4deb9d98a24105ba15db9f04e866f1a7b3386fba9711fcb`.
- Op de mergecommit is via de beschikbare workflow-runcontrole nog geen nieuwe push-workflowrun zichtbaar. De groene PR-controles gelden voor de exact gemergde headcommit; een nieuwe post-merge run is nog niet bevestigd.
- `main` bevat nu dus 0.19.46. De gebruiker kan het pakket in een afzonderlijke map testen; behoud de bestaande installatie en databestanden totdat herstel en synchronisatie zijn bevestigd.
- PR #54 (afgeschermde beheeromgeving) blijft afzonderlijk open en mag pas worden samengevoegd na de echte browserlogin- en autorisatietest door de gebruiker.



### 2026-12-15 — PR #61: meerkeuze als labels, gesloten categorieën als tekst

**Ontwikkelbranch:** `refactor/examenverwerker-0.19.49-option-labels`  
**Versie:** Examenverwerker 0.19.49  
**Basis:** PR #60-branch met de afzonderlijke correctie voor genummerde `stijgen/dalen`-vragen. PR #61 vervangt PR #60 en bundelt die correctie met de bredere herziening. `main` is nog niet gewijzigd.

#### Vastgelegde ontwerpkeuzes
- Meerkeuze: alleen een volledige opeenvolgende reeks labels A-Z en het aantal opties vastleggen. Geen OCR van optie-inhoud, geen afbeeldingsextractie en geen handmatige afbeeldingskoppeling per optie.
- Matrixvragen, grafieken en gedeelde tijdassen blijven als één volledige vraagafbeelding behouden.
- Stap 4 toont een aantalveld (2-26) als correctiemogelijkheid wanneer labels niet volledig zijn herkend.
- Gesloten vragen: vraagstelling blijft leidend voor het vraagtype; vetgedrukte PDF-spans worden aanvullend uitgelezen voor gesloten antwoordcategorieën. Deze categorieën blijven tekstueel controleerbaar.
- De eerdere herkenning van genummerde `stijgen/dalen`-opdrachten blijft onderdeel van de branch.
- Oefenmodule: voor meerkeuze worden de letters A, B, C enzovoort als radio-/keuzeknoppen getoond; de volledige vraagafbeelding blijft erboven staan.
- Publicatiedataset schema 2.0: meerkeuzevragen krijgen uitsluitend `optionLabels` en `optionCount`; oude `options`-velden worden bij het laden alleen als tijdelijke compatibiliteitsbron gebruikt en daarna uit het runtime-vraagobject verwijderd.
- De publicatieworkflow wordt gedwongen opnieuw te bouwen bij een schemawijziging, ook als de onderliggende examendatafingerprint niet veranderde.

#### Gewijzigde onderdelen
- `question_analysis.py`: labeldetectie A-Z, meerkeuzevoorrang bij expliciete labels, label-only validatie, geen automatische visuele antwoorduitsneden.
- `question_fragments.py`: aparte extractie van vetgedrukte PDF-spans.
- `main.py`: geeft bold spans door bij gewone en gestitchte vraagselecties; gesloten-optiesherkenning gebruikt die aanvullende tekst.
- `static/app.js`: stap 4 biedt alleen aantalbeheer voor meerkeuze en tekstcategoriebeheer voor gesloten vragen; oude uitsnijdingsbediening verwijderd.
- `scripts/build-examenoefenen-data.mjs`, `examenoefenen.html` en de publicatieworkflow: label-/aantalstructuur en aanklikbare antwoordletters.
- Regressietests voor A-G, matrixvragen, afbeelding- en grafiekvragen, vetgedrukte categorieën, open-vraagbescherming en websitebediening.

#### Gegevensveiligheid en rollback
- Geen database, bron-PDF, opgeslagen fragmentselectie, handmatige grens, reviewstatus of synchronisatiebranch gewijzigd.
- Geen bestaande examenafbeeldingen aangepast of opnieuw uitgesneden.
- PR blijft concept totdat de volledige Python-, JavaScript-, Windows-start-, portable-build-, website- en Chromium-controles slagen.
- Vóór samenvoegen is rollback eenvoudig: PR sluiten; `main` is onaangeroerd.
- Na een eventuele squash-merge: revert de squash-mergecommit via GitHub (of `git revert <merge-commit>`); de publicatieworkflow herbouwt de dataset op basis van de teruggezette code. De synchronisatiebranch en lokale examendata blijven buiten die rollback.
- Bestaande dataset wordt pas na een geslaagde merge door de publicatieworkflow vervangen; schema 2.0 is expliciet in de workflowdetectie opgenomen.

**Nog te valideren:** de tests en de echte browsercontrole moeten bevestigen dat meerkeuzevragen met A-C, A-D, A-G en beeldopties correct renderen, en dat vetgedrukte antwoordcategorieën geen gewone open vragen naar gesloten omzetten.

 
#### Voortgangsnotitie 18:27 CET
- De stap-4-herziening bewaart oude handmatige meerkeuzegegevens in de bestaande opslag, zodat rollback en historische correcties mogelijk blijven. De nieuwe interface gebruikt bij meerkeuze uitsluitend labels en aantallen; nieuwe validatie- en publicatiegegevens bevatten geen optie-inhoud of afbeeldingsuitsneden. De leerlingruntime verwijdert legacy-optie-inhoud uit het runtime-vraagobject.
- De servervalidatie accepteert bij meerkeuze alleen labels A-Z in een aaneengesloten reeks vanaf A. Een onvolledige of niet-aaneengesloten reeks wordt niet stilzwijgend omgezet in een verkeerd aantal.
- Bij grafiek-/diagramvragen wordt OCR zo nodig aanvullend gebruikt om labels te tellen, ook als de PDF-tekstlaag al een gedeeltelijke reeks bevat. OCR wordt niet gebruikt om afzonderlijke antwoordafbeeldingen te knippen.
- Vetgedrukte PDF-spans worden gebruikt als categorievoorstel bij vraagtypen die al als gesloten zijn herkend; bij een gewone open vraag leiden vetgedrukte woorden niet automatisch tot een gesloten vraag. Bij een genummerde classificatie-instructie mogen de bold spans ook een gesloten voorstel ondersteunen.
- Nieuwe regressies controleren het terugbrengen van oude opgeslagen beeld-/tekstopties tot labels, A-G, niet-aaneengesloten reeksen, vetgedrukte categorieën en open-vraagbescherming.
- De website-runtime controleert ook oude schema-1.0-data op een volledige letterreeks voordat knoppen worden getoond; bij twijfel toont hij geen onjuiste A/B-reeks maar een handmatige antwoordletterinvoer.
- Laatste commit op de branch op dit moment: 81998dfe9e254aeebf5154cba2f472dd8ed00155. PR #61 staat open en is niet samengevoegd. Main en de examen-synchronisatiebranch zijn ongewijzigd.
- Volledige CI voor deze laatste commit is gestart maar staat nog in de wachtrij. Geen installatiepakket of publicatie is gemaakt.


#### Voortgangsnotitie — oefenmodule: gesloten selectiebolletjes en contextvolgorde
- Gesloten vragen met een gecontroleerde antwoordvorm tonen nu aanklikbare radioknoppen in plaats van een vrije tekstinvoer of keuzelijst.
- Bij een gesloten vraag met meerdere genummerde onderdelen wordt per onderdeel een eigen radiogroep getoond. De antwoordcategorieën uit `closedAnswerForm` worden als labels gebruikt. Antwoorden blijven per onderdeel in de bestaande lokale voortgangsopslag bewaard; het antwoordmodel wordt pas ontgrendeld als alle onderdelen zijn ingevuld.
- Voor gesloten vragen zonder bruikbare categorieën blijft de bestaande tekstinvoer als terugvaloptie beschikbaar.
- De volgorde van context en vragen is aangepast. De publicatiedataset koppelt elk contextfragment al aan de vraag-/vraagnummers waarvoor het fragment geldt. De leerlingweergave gebruikt die bronkoppeling: contextfragment, bijbehorende vraag of vragen, volgend contextfragment, enzovoort. Een vraag die bij meerdere fragmenten hoort verschijnt pas na het laatste bijbehorende fragment.
- Bij filters worden contextfragmenten zonder relatie met de zichtbare vragen niet onnodig getoond. Losse vragen zonder contextfragment blijven zichtbaar.
- Browserregressies zijn aangepast voor radiogroepen, meerdelige gesloten vragen, bewaren/herstellen van antwoorden, mobiele weergave en de exacte DOM-volgorde uit de bronkoppelingen.
- Laatste inhoudelijke wijzigingen staan op branch `refactor/examenverwerker-0.19.49-option-labels`; PR #61 is open, niet samengevoegd. `main`, de bestaande dataset op de live website en de synchronisatiebranch zijn niet gewijzigd.
- CI voor de nieuwste commits moet nog volledig slagen. Geen portable installatiepakket gemaakt en geen live publicatie uitgevoerd.


#### Gegevensbehoud bij de nieuwe meerkeuze-interface
- De eerdere keuze om oude handmatige meerkeuzeopties bij het heropenen uit de database-/analyse-evidence te verwijderen is teruggedraaid. Bestaande handmatige tekst en afbeeldingsdata blijven opgeslagen; dit is belangrijk voor herstel en rollback.
- De actuele stap-4-interface toont bij meerkeuze alleen labels en een aantalveld. De bestaande option-content wordt daar niet weergegeven of bewerkt.
- Nieuwe gevalideerde meerkeuzeanalyses slaan alleen letterlabels op. De publicatiedataset en leerlingruntime bevatten uitsluitend `optionLabels` en `optionCount`; eventuele legacy-inhoud wordt niet gepubliceerd of gerenderd.
- Laatste correctie: 9a4df9ade159df436795225d689b2be69a036272. De volledige CI voor deze commit loopt.


#### Definitieve voortgangsnotitie — 15 december 2026
- Actuele ontwikkelbranch: `refactor/examenverwerker-0.19.49-option-labels`; PR #61 tegen de actuele `main`-basis `908d58781eaafd6de33fb9eddf502d51950b1b9a`. PR blijft open en is niet samengevoegd. Geen live publicatie uitgevoerd.
- Examenverwerker: versie 0.19.49. Python-testset, JavaScript-syntaxcontrole en diagnose op het bestaande VWO-examen geslaagd. Windows-startcontrole en portable build geslaagd.
- Portable artifact: `examenverwerker-0.19.49-portable`, GitHub Actions run 49621676936, artifact 16919351185, SHA-256 `b8e36662a742a7bc3a891d01f7d745906cb4b95cc2ae1c59f584a2e84f9ae7c7`. Artifact verloopt op 14 januari 2027.
- Oefenmodule: publicatiecontrole en Chromium-test voor de herbouwde examendataset geslaagd. De browserregressie bevestigt de context-/vraagvolgorde, gesloten radiogroepen en de beeldopties A-D bij HAVO 2026-I vraag 41. De volledige websiteworkflow heeft daarnaast nog de algemene homepage- en oefensetbrowserjobs lopen.
- Gesloten antwoordvorm: als geen expliciet `closedAnswerForm` is opgeslagen, leidt de datasetbouwer de antwoordcategorieën af uit de gedetecteerde optie-/vetgedrukte tekst. Per genummerd onderdeel wordt een aparte radiogroep getoond.
- Beeldopties: voor HAVO 2026-I vraag 41 is het aantal A-D expliciet visueel bevestigd omdat de letters niet in de PDF-tekstlaag staan. Deze override is opgenomen in de publicatiefingerprint, zodat een wijziging ervan een herbouw activeert.
- Meerkeuze zonder betrouwbare detectie krijgt `optionCount=0` en een lege labelreeks. De leerlingmodule toont dan een antwoordletterinvoer in plaats van een onjuist aantal knoppen.
- Legacy-gegevens: bij opslaan worden bestaande handmatige meerkeuzeopties met inhoud gearchiveerd in `legacy_multiple_choice_options`. De archiveerfunctie wijzigt de bestaande reviewstatus niet. De actuele analyse, stap-4-interface en publicatiedataset gebruiken uitsluitend labels/aantallen.
- Huidige schema: de live dataset mag tijdelijk nog schema 1.0 zijn; de runtime en validatie blijven daarmee compatibel. De publicatieworkflow dwingt bij de volgende publicatie een rebuild naar schema 2.0 af.
- Recente main-bestanden voor de bestaande docentfunctie voor formatieve oefensets zijn op de ontwikkelbranch gesynchroniseerd; PostgreSQL- en lokale Supabase Auth/PostgREST-integratietests zijn geslaagd.
- Rollback: PR sluiten vóór merge laat `main` onaangeroerd. Na een eventuele squash-merge kan de mergecommit worden teruggedraaid. De examendatabase, bron-PDF's, handmatige fragmentgrenzen en synchronisatiebranch zijn niet gewijzigd.


## Examenverwerker 0.20.0 — gesloten categorieën en labels-only meerkeuze (16 december 2026)

- **Featurebranch:** `bouw/examenverwerker-0.20-gesloten-labels-only`, gestart vanaf de bestaande PR #61-head `16868a2436153f183c8942801e73ed589cc64d70`. PR #60 en #61 blijven onaangeroerd; `main` en de vaste synchronisatiebranch `bouw/examenverwerker-0.19-voorzichtig` zijn niet gewijzigd.
- **Versiebron:** `examenverwerker/0.19/examenverwerker/__init__.py` is opgehoogd naar 0.20.0. De bestaande bronmap `0.19` is behouden om de gevestigde workflow-/portable-buildroute niet onnodig te dupliceren; de CI-workflow noemt het artifact en de run nu Examenverwerker 0.20.
- **Meerkeuze:** de bestaande 0.19.49-implementatie blijft de basis. Alleen een opeenvolgende letterreeks en het aantal opties worden bewaard; antwoordteksten of aparte afbeeldingsuitsneden worden niet gedetecteerd of gepubliceerd. De volledige vraagafbeelding blijft behouden.
- **Gesloten antwoordvormen:** de detectie van genummerde stijgen/dalen-vragen blijft ingebed in de algemene classificatiedetectie. Vetgedrukte categorieën kunnen nu ook als één compacte reeks worden uitgelezen, gescheiden door slash, puntkomma, verticale streep, bullet of het woord 'of', naast de bestaande losse spans. Maximum zes korte categorieën; volledige vetgedrukte instructiezinnen worden niet als opties gebruikt.
- Bij handmatige wijziging naar vraagtype gesloten wordt de bestaande serverherdetectie gebruikt; vraagtekst en bold spans worden opnieuw bekeken. Suggesties blijven voorstellen die de docent moet controleren. Vetgedrukte woorden veranderen een gewone open vraag niet zelfstandig in een gesloten vraag.
- **Nieuwe regressies:** slash-/'of'-scheiding, categorieën met meerdere woorden, gewone open-vraagbescherming en maximumaantal kandidaten. Bestaande stijgen/dalen-regressies en meerkeuze A-G/matrix/grafiekcases blijven onderdeel van de testset.
- **Veiligheid/rollback:** geen examen-PDF's, lokale databases, fragmentselecties, handmatige grenzen, reviewstatussen of remote examendata gewijzigd. Rollback vóór merge: PR sluiten. Na merge: revert de mergecommit; data/synchronisatie blijven los van programmaversie.
- **Validatie:** GitHub CI moet nog draaien op de actuele branch-head, inclusief Python-regressies, JS-check, echte examendiagnose, Windows-starttest en portable build. Geen pakketdownload of live-publicatie als geslaagd aangemerkt zolang die workflow niet klaar is.

- **Vervolgstatus 16 december, 21:32 CET:** PR [#70](https://github.com/aadpors/biologie-in-ontwikkeling/pull/70) is open tegen actuele `main`, niet gemerged. Laatste branchcommit: `32018926082cddd6c8d650c0d57891d1b769b185`. De releasecontracttest controleert `__version__ == "0.20.0"`. GitHub Actions-run/checks voor PR #70 zijn nog niet zichtbaar; geen testresultaat of portable artifact als geslaagd aangemerkt.
