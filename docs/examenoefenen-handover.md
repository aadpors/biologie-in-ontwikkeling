# Handover — BioScope examenoefenen en Examenverwerker

Laatst bijgewerkt: 21 december 2026

## Hoofdstatus

De examenoefenmodule blijft de op `main` gepubliceerde runtime gebruiken. De Examenverwerker-code wordt op dit moment verder ontwikkeld op een afzonderlijke branch; de nieuwste stap-16-wijziging is nog niet naar `main` gemerged en is dus nog geen reguliere productie-update.

- Huidige code-/releasebranch: `bouw/examenverwerker-0.21-erratum-score`. De stap-16-code is vastgelegd in mergecommit `602b0da1e785708cbc36c542c8043da0cd7ae49a`; de branch bevat daarnaast de actuele handoverdocumentatie.
- PR [#116](https://github.com/aadpors/biologie-in-ontwikkeling/pull/116) is op 21 december 2026 samengevoegd in die branch. De wijziging herstelt uitsluitend de oorspronkelijke vraag-voor-vraaginterface van stap 16 en bracht de applicatieversie op **0.21.28**. De daaropvolgende synchronisatiereparatie verhoogt de branchversie naar **0.21.29**.
- PR [#80](https://github.com/aadpors/biologie-in-ontwikkeling/pull/80) staat nog open en heeft `main` als doelbranch. De wijzigingen in `bouw/examenverwerker-0.21-erratum-score`, inclusief 0.21.29, zijn daarom nog niet in `main` opgenomen.
- De Examenverwerker-workflowrun [#50836822870](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50836822870) op codecommit `9b1040b7cc4f1a56217fbbb3d42455f54788bf17` is volledig geslaagd: **626 Python-tests**, stitched-boundary-audit, JavaScript-syntaxcontrole, VWO-examendiagnose, echte Windows-start-/autoupdate-smoketest en portable pakketbouw.
- Portable artifact: `examenverwerker-0.21.29-portable`, artifact-ID `17453288478`, 450.650 bytes. SHA-256: `7a584f3e90a9e9a2cfe05711ce0e8ecbda8f60a0721dfe3526d4b9dc05f20cfc`. Het artifact verloopt op 20 januari 2027. De ZIP is na download gecontroleerd: 41 entries, geen ZIP-fout, versie `0.21.29` aanwezig en geen databasebestanden. Dit is een Actions-artifact, geen afzonderlijke GitHub Release.
- De bijgewerkte stap 16 verandert geen examenbronbestanden of publicatiedataset. De bestaande gegevenssynchronisatie blijft een afzonderlijke route; verwar de codebranch `bouw/examenverwerker-0.21-erratum-score` niet met de synchronisatiebranch.

De eerder gemergde BioScope-integratie en de actuele gepubliceerde examendataset blijven de basis van de live oefenmodule. De datasetcijfers hieronder zijn de laatst vastgelegde datasetcontrole; deze wijziging aan stap 16 heeft die cijfers niet aangepast.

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


## 15 december 2026 — oefenmodule: antwoordbediening en fragmentvolgorde

Werkbranch: `fix/oefenmodule-antwoordbediening-fragmentvolgorde`. De wijzigingen staan in een afzonderlijke PR; `main` is nog niet aangepast.

- Meerkeuzevragen tonen als antwoordbediening alleen de letters A, B, C enzovoort. De antwoordtekst blijft in de originele examenafbeelding en wordt niet dubbel naast de afbeelding getoond.
- Als bij een meerkeuzevraag geen antwoordopties uit de analyse beschikbaar zijn, toont de module vier letterknoppen A–D in plaats van een vrij tekstveld.
- Gesloten vragen met een gestructureerde antwoordvorm gebruiken een matrix: genummerde onderdelen als rijen, antwoordcategorieën als kolommen en radioknoppen per cel. Per rij kan precies één keuze worden gemaakt.
- De matrix bewaart dezelfde antwoordarray als de bestaande keuzelijst. Bestaande lokaal opgeslagen antwoorden blijven daardoor compatibel; de voortgangsindicator en ontgrendeling van het antwoordmodel gebruiken dezelfde ingevulde onderdelen.
- Contextfragmenten worden niet langer allemaal vóór alle vragen geplaatst. Elk contextfragment wordt vóór de eerste vraag ingevoegd waarvan het fragment volgens `questionNumbers` deel uitmaakt. Zo wordt bij een context die over meerdere examenpagina's loopt de bronvolgorde zichtbaar: contextfragment, bijbehorende vragen, volgend contextfragment, volgende vragen.
- Fragmenten zonder expliciete vraagkoppeling blijven behouden en worden vóór de vraagreeks getoond.
- De wijziging raakt niet de herkenning of classificatie van vraagtypen, de automatische vraagdetectie, de bronafbeeldingen of de Examenverwerker. Die detectieaanpassingen zijn afzonderlijk beschikbaar en moeten nog door de gebruiker praktisch worden getest.
- Browserregressietests zijn bijgewerkt voor matrixrijen, antwoordcategorieën, antwoordopslag na verversen, letter-only meerkeuze en de volgorde van een context met fragmenten op twee examenpagina's.

**Validatie nog open:** de volledige GitHub Actions-controles en Chromium-browserproef moeten op de PR-commit slagen voordat samenvoegen of publiceren wordt overwogen.


### 15 december 2026 — mobiele matrixcorrectie

- De eerste volledige Chromium-praktijktest controleerde 70/70 gesloten antwoordvormen succesvol en slaagde voor de opslag-/herstelcontrole tot aan de mobiele viewporttest.
- De test vond dat de container van de drieledige antwoordmatrix buiten de mobiele viewport kon vallen. Dit is een echte layoutfout, geen fout in de antwoordkeuze zelf.
- CSS van `.closed-response-list` aangepast met expliciete `width:100%`, `min-width:0`, `max-width:100%` en `box-sizing:border-box`. De inhoud behoudt horizontaal scrollen als de kolommen meer ruimte nodig hebben; de container zelf hoort niet breder te worden dan de beschikbare kolom.
- Correctiecommit: `7396f6c4f8d64dc1286114e9d8916432d0aaf077`.
- Nieuwe CI/Chromium-run op deze commit moet nog slagen. PR #67 blijft open; niet samenvoegen zolang de volledige mobiele en desktopbrowserproef niet groen is.


### 16 december 2026 — oorzaak mobiele overflow nader begrensd

- De herhaalde Chromium-run liet zien dat de eerste CSS-correctie de fout niet oploste: de test faalde nog steeds op de breedte van de drieledige matrixcontainer.
- De waarschijnlijke oorzaak zit een niveau hoger: een vraagkaart als CSS-grid-item kan door de intrinsieke min-content-breedte van de matrix breder worden dan de mobiele kolom.
- Daarom heeft `.question-item` nu expliciet `min-width:0`, `max-width:100%` en `box-sizing:border-box`. De matrix blijft zelf horizontaal scrollbaar binnen de kaart.
- Correctiecommit: `87e8ae684c654604d0f97e1aea0f2d7c5183774a`.
- De bestaande Chromium-viewportasserties moeten deze hypothese bevestigen; nog geen merge zolang de volledige praktijktest niet groen is.


### 16 december 2026 — beeld-meerkeuze browserassertie bijgewerkt

- De Chromium-run op commit `3cb0e17d9d74b8e53205f0157dc384818c8010ed` slaagde voor de mobiele matrixbreedte, alle 70 gesloten antwoordvormen, en de overige workflowjobs.
- De praktijktest stopte daarna bij HAVO 2026-I vraag 41 omdat de oude test nog een `data-choice-text`-invoerveld verwachtte. De actuele afgesproken bediening voor beeld-meerkeuze zonder tekstopties is echter vier afzonderlijke letterknoppen A–D.
- De test controleert nu de vier radioknoppen, de zichtbare letters `ABCD`, en selecteert letter B via de radioknop. De controle op feedback blijft behouden.
- Alleen de browserregressietest is aangepast; de productiecode, vraagdetectie en fragmentgegevens zijn niet gewijzigd.
- Testcorrectiecommit: `518b5defe0068b8c95d26067ad0b2fe63f038157`.
- Volledige CI/Chromium-validatie op deze nieuwe headcommit moet nog worden afgewacht. PR #67 blijft open en wordt niet samengevoegd zonder groene controles en expliciete toestemming.


### 16 december 2026 — PR #67 samengevoegd: antwoordbediening en fragmentvolgorde

- De gebruiker heeft expliciet toestemming gegeven voor samenvoegen.
- PR [#67](https://github.com/aadpors/biologie-in-ontwikkeling/pull/67) is met squash-merge samengevoegd naar `main`.
- Mergecommit: `04bd653b977999e17c2c375a382d0334c06fd841`.
- De wijziging toont bij meerkeuzevragen uitsluitend de antwoordletters; gesloten vragen gebruiken een antwoordmatrix met één keuze per genummerd onderdeel.
- Context- en vraagfragmenten worden in de bron-/examenvraagvolgorde geplaatst. Contextfragmenten zonder expliciete vraagkoppeling blijven behouden.
- De Chromium-praktijktest en overige relevante PR-controles op de exacte PR-headcommit `fdc411e3b65542e67043c593adbf89011ea22945` zijn volledig geslaagd in workflowrun [#49737475394](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49737475394).
- De wijziging omvatte drie bestanden: `examenoefenen.html`, `tests/examenoefenen-browser-test.cjs` en dit handoverdocument.
- Vraagdetectie, vraagtypeherkenning en Examenverwerker zijn niet aangepast.
- Post-merge websitevalidatie is gestart als workflowrun [#49763084670](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49763084670); bij het vastleggen van deze notitie stond deze run nog in de wachtrij. De post-merge validatie moet nog worden gecontroleerd.


## 2026-12-16 — Examenverwerker 0.20 isolatie en PR #70

- PR [#70](https://github.com/aadpors/biologie-in-ontwikkeling/pull/70) heeft de gevraagde 0.20-aanpassingen rond gesloten antwoordcategorieën en labels-only meerkeuze, maar bevat daarnaast meerdere niet-gerelateerde wijzigingen uit oudere trajecten (37 gewijzigde bestanden, 142 commits). GitHub rapporteert mergeable_state=dirty; er zijn voor de actuele PR-head geen Actions-runs gevonden. **Niet samenvoegen en geen pakket vrijgeven.**
- Als veilige vervolgroute is branch `bouw/examenverwerker-0.20-clean-main` aangemaakt vanaf actuele main (`2b36531d3392ed280692557455245c71ee9d2d19`). Deze branch bevat op dit moment alleen deze handover-aanvulling; de functionaliteit moet nog selectief worden overgezet en opnieuw getest.
- Gewenste functionaliteit: (1) bredere, conservatieve herkenning van gesloten antwoordcategorieën, inclusief korte bold-lijsten zoals stijgen/dalen, met open-vraagbescherming; (2) meerkeuze alleen via volledige opeenvolgende labels en aantal opties (A-C, A-D, A-G enz.), zonder OCR van optie-inhoud of aparte optiebeelden; (3) bestaande vraagafbeelding behouden en docent kan het aantal corrigeren.
- Nog uit te voeren: selectief overzetten van benodigde Examenverwerker- en oefenmodulebestanden op actuele main; tests/CI Python, browser/JS, Windows-start en portable pakket; controleren dat publicatiedataset alleen labels/aantal bevat en geen optie-inhoud; pas daarna nieuwe schone PR en kandidaatpakket.
- Veiligheidsstatus: main, live website, examenbrondata, synchronisatiebranch, opgeslagen fragmentgrenzen, reviews, lokale database en leerdataset zijn niet gewijzigd. Rollback van de werkbranch is verwijderen/sluiten van de branch; bestaande PR #70 blijft ongemerged referentie tot een schone vervanging klaar is.


### 2026-12-16 — vervolg veilig porteren

- Actuele `main` is commit `2b36531d3392ed280692557455245c71ee9d2d19`; de schone werkbranch is daarvan afgeleid.
- Bij vergelijking van PR #70 met actuele `main` blijkt dat de vraaganalyse op de PR-branch labels-only MC en bold-category code bevat, terwijl de actuele `main` de oudere detectie met antwoordoptietekst en visuele uitsneden heeft. De benodigde wijziging moet daarom bewust op functie-/API-niveau worden overgezet; hele modules of PR commits blind kopiëren is onveilig.
- De relevante wijzigingen zijn geïdentificeerd: labelreeksdetectie A-Z, behoud van gesloten classificatieherkenning (incl. stijgen/dalen), bold-spanextractie uit PDF-fragmenten en aanvullende categorieherkenning voor genummerde opdrachten. Bij porteren moet ook de stap-4 opslagvalidatie, docentcorrectie en publicatie-runtime gecontroleerd worden.
- In deze werkstap is nog geen functionele broncode naar de schone branch overgezet. Alleen de eerder vastgelegde handover staat op deze branch. Geen tests zijn als geslaagd gemeld.


### 2026-12-16 — 0.20 codeport, tussenstand

Werkbranch `bouw/examenverwerker-0.20-clean-main` bevat nu selectief aangepaste bestanden, geen merge van de oude PR:
- `question_analysis.py`: meerkeuzeherkenning produceert alleen opeenvolgende labels A-Z; antwoordtekst en optiebeelden worden niet meer als aparte MC-opties opgeslagen. Bold-categorieën kunnen aanvullend uit gescheiden PDF-spans worden voorgesteld; ze wijzigen een open vraag niet zelfstandig in gesloten, behalve bij een genummerde classificatie-instructie met 2-6 korte categorieën.
- `question_fragments.py`: extra extractie van bold PDF-spans als afzonderlijk bewijsveld, zonder gewone tekstlaag of originele vraagafbeelding te veranderen.
- `main.py`: dezelfde bold-spans worden ook voor vraagselecties uit gestitchte bronafbeeldingen meegegeven.
- `static/app.js`: MC-weergave toont een aantalveld (2-26) en labels, optie-inhoud blijft bij de originele vraagafbeelding; gesloten categorieën blijven tekstueel controleerbaar. De optie-uitsnijdknoppen en uitleg zijn uit de stap-4-presentatie gehaald. Bestaande crop-/OCR-functies kunnen nog in code/API staan, maar worden niet meer vanuit deze MC-editor aangeboden; later controleren of onbereikbare code veilig weg kan.
- Nieuwe tests `test_020_label_only_and_bold_categories.py` dekken A-D/A-G labels-only, geen non-consecutive reeks, bold slash/of categorieën, open-instructiebescherming en validatie zonder MC-tekst.

**Nog niet gevalideerd:** Python- en frontendtests, UI-interactie bij vraagtypewissel, oude opgeslagen analysegegevens / docentcorrecties, datasetbuild en Windows portable build. Version bump en changelog volgen pas na deze controles. Geen package of releaseclaim.


### 2026-12-16 — 0.20 eerste implementatie klaar voor CI-review

- Selectieve wijzigingen zijn nu daadwerkelijk op de schone `main`-afgeleide branch aangebracht in `question_analysis.py`, `question_fragments.py`, `main.py` en `static/app.js`. De testsuite `test_020_label_only_and_bold_categories.py`, versie `0.20.0`, changelog, README en workflowlabel zijn toegevoegd/ bijgewerkt.
- MC-analyse geeft labelobjecten zonder `text`; servervalidatie accepteert labels A-Z en controleert een aaneengesloten reeks vanaf A. MC-optie-inhoud/afbeeldingsdata wordt in de validatie niet behouden. UI heeft een 2-26 aantalveld en houdt gesloten categorievelden apart.
- Bold-span extractie toegevoegd voor reguliere PDF-fragmenten en gestitchte selecties; categorieën zijn aanvullend en alleen bij genummerde classificatie-instructies kunnen ze type gesloten ondersteunen.
- Nu eerst GitHub CI laten uitvoeren. Voor echte gereedmelding zijn daarnaast de relevante oude opgeslagen analyse-/reviewrecords, typewissel in stap 4, publicatiebuilder, oefenmodule, regressies en Windows portable package nodig. Er is nog geen pakket uitgebracht.
- Branch bevat geen niet-gerelateerde homepage, beheeromgeving, leerlingaccount of oefensetfeatures; deze zijn bewust niet uit de oude PR overgenomen. PR #70 blijft ongemerged.


### 2026-12-16 — extra bescherming en UI-correcties na eerste CI-trigger

- Automatische visuele antwoordoptie-detectie en opslag van optie-afbeeldingsuitsneden is uit de analyseflow gehaald; de oorspronkelijke vraagafbeelding blijft het complete antwoordmateriaal.
- Oude opgeslagen meerkeuzeopties worden bij het openen van stap 4 in de UI teruggebracht tot alleen letters. Bij het handmatig omzetten van een vraag naar meerkeuze wordt de optie-inhoud direct uit de UI-state verwijderd; backendvalidatie doet dit ook.
- Stap 4 controleert voor MC alleen het aantal (minimaal 2), niet of optie-tekst/afbeelding bestaat. Gesloten categorieën blijven tekst verplicht stellen.
- Genummerde `stijgen/dalen`-classificatie is als conservatieve gesloten antwoordvorm toegevoegd. Regex is gecontroleerd op correcte Python-escape.
- CI is getriggerd via PR #71. Laatste geregistreerde runs (head `adf90b8…`) stonden nog queued/pending; nog geen groene resultaten. Iedere nieuwe commit annuleert oudere runs, dus alleen de nieuwste head-run telt.
- Volgende aandachtspunten: review CI-errors; testen van oude saved option payloads/option_review_state; UI-vraagtypewissel; Python-API regression en website build; vervolgens portable Windows start/packaging. Niet mergen/releasen vóór groene checks en echte pakketcontrole.


### 2026-12-16 — CI eerste foutenanalyse en correctie

- Workflowrun [#49912711578](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49912711578) op head `fad284445d4b09aae4e2a68f69750ce027c98760` is mislukt: 474 tests uitgevoerd, 12 failures en 23 errors. Windows-start-/portable-build-job is daardoor overgeslagen. Website/browser validatie op dezelfde PR-head was afzonderlijk geslaagd.
- Loginspectie vond een echte programmeerfout: `analyse_questions()` verwees nog naar de verwijderde variabele `visual_options_used`, waardoor een groot aantal bestaande vraaganalyse-/API-tests voortijdig faalde.
- Ook bleek dat de nieuwe label-only detectie bij gesloten vragen generieke letters kon laten staan in plaats van de inhoudelijke gesloten categorieën. De analyse is aangepast: gesloten categorieën uit tekst/bold evidence krijgen nu voorrang op generieke letterlabels; de oude verwijzing naar visuele uitsnijdstatus is verwijderd.
- Correctiecommit: `75ccc4256de623e076032992c93844818be28671`.
- De resterende tests omvatten legacy verwachtingen die optie-inhoud/optiebeelden uit de oude MC-route eisen. Die moeten zorgvuldig worden herzien naar de afgesproken labels-only MC-behandeling, terwijl gesloten categorieën, bestaande opgeslagen data en API-validatie intact blijven. De exacte nieuwe CI-run moet eerst aantonen welke fouten nog resteren.
- Geen merge, pakket, main/live wijziging, dataset- of docentreviewmutatie. Volgende stap: nieuwste CI-log lezen, alle test failures/error afzonderlijk beoordelen en test-/compatibiliteitswijzigingen gericht aanbrengen.


### 16 december 2026 — tweede CI-foutenronde en gesloten-vormherstel

- Workflow [#49914172834](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49914172834) op commit `90e803a1eb83b5699409de7f90b567e9f84660ac` faalde nog: 474 tests, 13 failures en 6 errors. Websitevalidatie was groen. De foutlijst is uit de joblog gehaald; hoofdzakelijk tests die de oude MC-tekst-/afbeeldingsopties en crop-editor verwachten, plus gesloten-paarherkenning.
- Regressies rond gesloten vormen ontstonden doordat de nieuwe label-only detector semantische categorieën zoals ja/nee en wel/geen vóór de letterreeks niet meer terugleverde. `detect_options()` roept nu eerst de bestaande gesloten-vormherkenning aan en valt daarna pas terug op opeenvolgende MC-labels. Daarmee blijft labels-only voor echte MC intact, terwijl gesloten categorieën en hun weergave behouden blijven.
- Correctiecommit: `47ddd5ceca7d8c8b66a7e549912fb5107555e46a`.
- Nog open: legacy tests/API die MC-optietekst en optiebeelden eisen moeten worden omgezet naar de afgesproken contracten; tests van crop-/crosshair-editor moeten toetsen dat deze controls uit de nieuwe MC-UI verdwenen zijn en dat het oorspronkelijke vraagbeeld met labels/aantal behouden blijft. Ook oude opslagpayloads, stap-4 typewissel en echte examendiagnose moeten worden gecontroleerd.
- Nieuwe CI-run op de actuele branch-head afwachten; nog geen Windows-pakket of merge.


### 16 december 2026 — legacy tests aangepast aan 0.20 MC-contract

- MC-detectietests aangepast: herkenning van inline/separate A-Z labels blijft, maar tests verwachten niet langer OCR-/PDF-antwoordtekst in option objects. Numerieke en gestapelde breukopties worden eveneens als labels geretourneerd; de volledige antwoordinhoud blijft in de originele vraagafbeelding.
- Examencase voor beeld-MC aangepast: de vraagformulering kan het type meerkeuze bepalen; lokale OCR mag waar nodig alleen de letterreeks herkennen. Er worden geen aparte optie-crops gemaakt. Als geen labels uit tekstlaag/OCR blijken, blijft het aantal opties leeg voor handmatige controle.
- Stap-4 regressietests toetsen nu het count/labels-only UI en de afwezigheid van crosshair-/crop-controls.
- Backend-validatietests aangepast: legacy MC payloads met tekst, afbeelding of ongeldige externe image URL worden genormaliseerd naar alleen labels; lege optie-inhoud is geen fout meer voor MC. Het aantal opeenvolgende labels en de expliciete review blijven wel gevalideerd.
- MC-labelreeks krijgt in `detect_options()` voorrang boven semantische categorieën wanneer de tekst ook echte letteropties bevat, zodat tabellen met A-F-combinaties niet worden teruggebracht tot een antwoordpaar uit de vraagstam. Zonder letterreeks blijven gesloten categorieën herkenbaar.
- Commits op branch: `82ff5d960c957d277c4431654ca9350df5014663` (detectievoorrang), `0b4abb1be2f3619f04d624f791e8676e3613080b` (MC-detectietests), `8eb621a73e2388eab9e0624c96da74878e9e68d3` / `d0ba2fc6a1114ec53a9358b9ab17c46ea04b9c54` (examencase tests), `0b49fe2c7561a3450500a5aa82d2e746e2367560` (step-four UI tests), `fe0ad52106f6badc188afd8b96b202c26ea36752` (legacy payload tests).
- De CI van deze laatste headcommit moet nog worden afgewacht. Geen release/merge; geen main/live of datasetwijziging.

### 16 december 2026 — regexregressie hersteld en afbeeldingsroute volledig verwijderd

- CI-run [#49915676627](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49915676627) op commit cc75dc8295fcf1e4a2ad0e7aacbd63cffbd25ee7 faalde met 15 tests. De belangrijkste oorzaak was dubbele escaping in detect_options(): \\s, \\r en \\n werden als letterlijke backslashpatronen geïnterpreteerd, waardoor letterlabels niet werden gevonden. Dit is gecorrigeerd in commit 8a5b9ede47c92cf54bf695775f1654acd3467ad0.
- De typeherkenning is aangescherpt: een volledige A-B/A-D/A-F-labelreeks zonder categorie-inhoud krijgt voorrang boven een gesloten schaal die alleen in de vraagstam staat. Zo blijft een tabelvraag met A-F-combinaties meerkeuze; de inhoud staat in de bronafbeelding. Genummerde classificatievragen houden hun categorieën bij het gesloten vraagtype en worden niet als letter-MC geïnterpreteerd. Commit e6d2e9043bd39f057a0e5ba727241ebc0ffe53ba.
- Oude testverwachtingen voor MC-antwoordtekst zijn verwijderd of omgezet naar labels-only; de A-F-tabelregressie is expliciet vastgelegd. Beeld-MC zonder uit tekstlaag/OCR herkende labels krijgt geen verzonnen aantal. Testcommits ab81fd6b105bc15dd5e7a7a2c0106476a9242a62, cb3926812011596aae4340b0a1cae23d8dab2580, d391dd3bada8dd738ba465c4771e643081471cbd en 56211c69abdc6d68763ea1cffb78ffe9bff6d28c.
- De stap-4 UI is opgeschoond: automatische afbeeldingsoptiedetectie, handmatige cropselectie, crosshairs, afbeeldingsvelden en bijbehorende CSS zijn verwijderd. Meerkeuze gebruikt uitsluitend het aantal (2–26) en de opeenvolgende labels; gesloten antwoordcategorieën blijven afzonderlijk tekstueel bewerkbaar. UI-commit c72f2dee4508e7842160853d68807313774f73d4, CSS-commit 8fd9cb7f9cd97bdd53224906f61ce805ea1900d1.
- Ook de ongebruikte API-route /question-analysis/image-options en de import van detect_visual_answer_options zijn verwijderd; de losse legacy helper/test blijft geïsoleerd en wordt niet door de applicatie aangeroepen. Commit dd9d9c8e148044d791e72dda6283b71e289d75c8.
- De daaropvolgende CI-run op head 862004ed9d6dc6cfb036321e02d0c5bd085fcf0b is volledig geslaagd; zie de bijgewerkte test- en pakketstatus hieronder.
- Nog niet vrijgegeven: Windows-startcontrole en portable pakket moeten na een groene Python-suite draaien. Daarna pas opgeslagen oude analyses, typewissels en een representatieve set echte examens controleren. Geen merge, release, main/live- of datasetwijziging.

### 16 december 2026 — volledige CI- en Windows-pakketcontrole geslaagd

- De actuele codehead vóór deze handover-update was `862004ed9d6dc6cfb036321e02d0c5bd085fcf0b`. Examenverwerker-run [#49919618554](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49919618554): **completed / success**. Websitevalidatie [#49919618427](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49919618427): **completed / success**.
- Python-suite: **474 tests, OK**. JavaScript-syntaxcheck en importbundletests geslaagd. De diagnose op een echt vwo-examen is geslaagd; de bron-PDF leverde alle 39 verwachte vraagstartnummers op. Diagnose-artifact ID `17055920898`.
- Windows-job: **geslaagd**. De echte `start-test.bat` is gestart op Windows, de herstelprocedure is uitgevoerd, de lokale server en analyse-API zijn gecontroleerd, de testbibliotheek bleef geïsoleerd en de server/console sloten na het afmelden van het laatste browsertabblad.
- Het schone portable pakket is opgebouwd en de inhoudscontrole is geslaagd: versie `0.20.0`, verplichte programmabestanden aanwezig, geen database, examendata, synced-data, testdata, virtuele omgeving of ontwikkeltests in het pakket. Artifact: `examenverwerker-0.20.0-portable`, ID `17052879983`, 30 dagen bewaard.
- Websitevalidatie: alle jobs geslaagd, inclusief homepage-, beheer- en oefenmodulebrowserproeven en de praktijktest van de opnieuw opgebouwde examenmodule.
- Na de laatste CI-ronde is de eerste weergave van stap 4 extra gecontroleerd en verbeterd: bestaande MC-reviews worden direct bij openen van stap 4 genormaliseerd naar labels-only; bij minder dan twee herkende labels blijft het aantalveld leeg. Dit is vastgelegd in commits `12bd966654c9fb2d9b896f290d1a9f8df4d3f78e`, `b92dd2aa9a2a500ec88be29618bd0ed81e178da3` en `862004ed9d6dc6cfb036321e02d0c5bd085fcf0b`; deze actuele head is opnieuw volledig getest.
- PR #71 blijft open en ongemerged; basis is de schone `main`-commit `2b36531d3392ed280692557455245c71ee9d2d19`. Geen merge, release, productie-uitrol, wijziging aan `main`, bronexamens of gebruikerscorrecties. Het portable pakket is een CI-artifact en geen gepubliceerde release.

### 16 december 2026 — aanvullende A-Z-compatibiliteit en definitieve CI-run

- Extra compatibiliteitsreview vond twee A-F-restanten terwijl de nieuwe UI en backend A-Z ondersteunen. De OCR-aanwijzing voor late labels is uitgebreid tot A-Z; ook de samenvoeging van niet-afgeronde oude MC-concepten bewaart nu label-only opties A-Z, inclusief G-Z zonder oude antwoordtekst of afbeelding. Regressietests toegevoegd voor G en label-only concept-heropening. Commits `1f45797a6cd3275f4ca89d4dabe25356d8975465`, `fe9b7689d60a10699a9c78ca9a053073265b84e8`, `d27e92c4eb2f1a2cafdc2ed3ff630dfecfcd3497`, `b80200601689bfbe4d0c238e93ac8b2fd7257469`, `4279bd4469e1a3a14fab0b9997d9d9ced3f32d92` en `70789f5356705c6e2f7a75c3f7296e327ff477ec`.
- Definitieve codehead `70789f5356705c6e2f7a75c3f7296e327ff477ec`: Examenverwerker-run [#49921195574](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49921195574) **completed / success**; **475 tests, OK**, JavaScript-syntaxcheck en echte vwo-examendiagnose geslaagd. Windows-startcontrole met `start-test.bat`, herstelprocedure en automatische serverafsluiting geslaagd; clean portable pakket succesvol opgebouwd en geüpload.
- Nieuw portable artifact: `examenverwerker-0.20.0-portable`, ID `17057135646`, 372.022 bytes, 30 dagen bewaard. Diagnostiek-artifact ID `17057140175`.
- Website-run [#49921195421](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49921195421) **completed / success**: validatie, homepage-, beheer-, oefenmodulebrowser- en praktijktests allemaal geslaagd.
- PR #71 blijft open en ongemerged; head `70789f5356705c6e2f7a75c3f7296e327ff477ec`, base `main` op `2b36531d3392ed280692557455245c71ee9d2d19`. Geen main/live-wijziging, release, productie-uitrol of wijziging van bronexamens/docentcorrecties. Het portable pakket blijft een CI-artifact, geen release.


### 17 december 2026 — stap 4: gesloten categorieën en MC-letterveld

- Screenshotfeedback verwerkt in branch `bouw/examenverwerker-0.20-clean-main`: MC-blok wordt bij gesloten vragen expliciet verborgen via zowel `hidden` als `display:none`, zodat eventuele CSS het niet per ongeluk toont. Bij openen en typewisselen wordt zichtbaarheid per vraagtype ingesteld.
- MC-invoer gewijzigd van numeriek aantal naar tekstveld **Laatste optie (A–Z)**. Voorbeeld `D` genereert labels A, B, C, D; de opgeslagen data blijven labels-only. Bij her-renderen wordt de laatste letter getoond.
- Commit: `27ea9db5046b3bb2109ead7c0d47860d854041b9`. Branchhead bijgewerkt. Nog geen nieuwe Actions-run op deze commit aangetroffen; deze wijziging is dus nog niet CI-geverifieerd. Geen merge/release/main/live-wijziging.
- Nog uit te voeren: CI afwachten/controleren, eventuele regressies rond typewissel en legacy data testen, daarna nieuw portable artifact bouwen. Oude downloadartifact is niet bijgewerkt.


### 17 december 2026 — geen automatische afsluiting bij inactiviteit van open tab

- Gebruikersmelding: start.bat-console werd na een periode van inactiviteit gesloten terwijl het browser-tabblad nog open was. Oorzaak was de sessie-heartbeattimeout (standaard 300 s), die een vertraagde/gesuspendeerde heartbeat ten onrechte als tabbladsluiting behandelde.
- Gewijzigd: standaard wordt een browsersessie niet meer verwijderd op basis van heartbeatleeftijd. De server blijft draaien zolang de sessie geregistreerd is; afsluiten gebeurt op expliciete tabblad-disconnect/pagehide en de bestaande grace-periode. Heartbeats blijven sessies bijwerken. Optionele timeout blijft beschikbaar voor expliciet ingestelde tests/configuraties.
- Regressietest toegevoegd: een open tab blijft na een zeer lange inactiviteitsperiode geregistreerd en de server vraagt geen shutdown.
- Dit kan betekenen dat de server bij een browsercrash of geforceerd beëindigde browser niet vanzelf sluit; dit is bewust gekozen om nooit een nog-open tab wegens inactiviteit af te sluiten. Ctrl+C blijft noodstop.
- Nog CI te draaien en nieuw portable artifact te bouwen; wijziging nog niet vrijgegeven.


### 17 december 2026 — publicatiecorrectie voor gesloten antwoordcategorieën (Examenverwerker 0.21.1)

- Oorzaak A/B-weergave: `scripts/build-examenoefenen-data.mjs` stelde meerkeuze vast zodra er minimaal twee antwoordrecords waren. Daarmee konden gesloten categorieën zoals **stijgen / dalen** ondanks de gesloten analyse als MC in BioScope verschijnen.
- De publicatiekeuze staat nu in `scripts/exam-interaction-type-utils.mjs`. Een expliciete gesloten antwoordvorm krijgt voorrang; herkenbare binaire categorieparen zoals stijgen/dalen blijven gesloten. Bij echte meerkeuzetabellen die door de vraaganalyse ten onrechte als gesloten zijn getagd, herstelt de bevestigde CV-meerkeuzeclassificatie met een aparte bronoptielijst het MC-type.
- Drie bestaande misclassificaties uit de dataset werden zichtbaar bij de integrale herbouw: onder meer HAVO 2024 tijdvak 2 vraag 26 (zes bronopties) en VWO 2023 tijdvak 2 vraag 30 (vier bronopties). Deze zijn echte A–F/ A–D-meerkeuzevragen, geen gesloten antwoordmatrices.
- De publicatiefingerprint heeft een `publication_logic_revision` zodat aanpassingen aan alleen de builderlogica ook opnieuw publiceren. De publicatieworkflow wordt op wijzigingen aan builder en helper getriggerd.
- Stap 5 in de Examenverwerker kreeg daarnaast een runtimefout: `optionReviewState is not defined`. De set wordt voortaan hersteld uit `options_reviewed` voordat de editor zijn opslag- en typewisselhandlers registreert.
- Regressietests toegevoegd voor de herkenningsprioriteit, de specifieke stijgen/dalen-categoriecombinatie en het herstellen van docentcorrecties in stap 5.
- Vrijgaveversie is opgehoogd naar 0.21.1. Nog geen claim op live-publicatie of bijgewerkte download zolang de volledige Windows-packagebuild en PR-vrijgave niet aantoonbaar zijn afgerond.

### 21 december 2026 — Examenverwerker 0.21.28: oorspronkelijke UI van stap 16 hersteld

- De oorspronkelijke interface uit de meegeleverde Examenverwerker 0.21.2 is teruggebracht voor **alleen stap 16: de integrale eindcontrole**. De controle toont weer één vraag tegelijk.
- Het vraagnummerraster toont de status per vraag. De docent kan navigeren met Vorige/Volgende of rechtstreeks via het vraagnummerraster. De voortgangsteller en de afzonderlijke acties **Voortgang opslaan** en **Eindcontrole afronden** zijn hersteld.
- Per vraag staan context, opgave, uitwerkbijlage, volledig correctievoorschrift, CV-aanvulling, antwoordopties en antwoord/beoordelingscriteria bij elkaar. De eindcontrole-API levert daarvoor opnieuw het opgeslagen veld `answer_text`.
- Scoreverschillen vragen om een toelichting. Een ontbrekende scorevergelijking of niet-geverifieerde score blokkeert afronden. De bestaande herstelacties zijn per vraag beschikbaar.
- De voortgang wordt tussentijds opgeslagen; ook bij het verlaten of verbergen van de pagina wordt een openstaande opslagpoging uitgevoerd. Een al afgeronde eindcontrole blijft alleen-lezen.
- De eindcontrole kan pas worden afgerond nadat alle vragen zijn bezocht en de scorecontrolepunten zijn opgelost.
- **Stap 15 is niet aangepast en blijft automatisch.** Er zijn geen wijzigingen aangebracht aan andere workflowstappen, rubricering, bronexamens, examendata of de bestaande gegevenssynchronisatie.
- De codewijziging is via PR [#116](https://github.com/aadpors/biologie-in-ontwikkeling/pull/116) op 21 december 2026 samengevoegd in `bouw/examenverwerker-0.21-erratum-score` (mergecommit `602b0da1e785708cbc36c542c8043da0cd7ae49a`). PR [#80](https://github.com/aadpors/biologie-in-ontwikkeling/pull/80) naar `main` staat nog open.
- CI-run [#50819352476](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50819352476) is volledig geslaagd: **623 Python-tests**, JavaScript-syntaxcontrole, analyse van een echt vwo-examen, stitched-boundary-learning-audit, Windows-startcontrole en schone portable pakketbouw.
- Het portable pakket is gecontroleerd: ZIP-inhoud is geldig, versie `0.21.28` staat in het pakket en er is geen lokale database opgenomen. Artifact-ID `17446232332`, 450.032 bytes, SHA-256 `6dfcd2a9baf42ce4dcf9d26ce12f786f4820aea8118681a4d4bca31eca4528f8`. Vervaldatum artifact: 20 januari 2027.
- Het pakket is een CI-artifact en geen GitHub Release. Totdat PR #80 is samengevoegd, is 0.21.28 niet de reguliere programmaversie die de updater vanaf `main` aanbiedt.

### 21 december 2026 — Examenverwerker 0.21.29: grote GitHub-blobuploads verkleind

- Gebruikersfout: automatische synchronisatie faalde bij `POST /git/blobs` met HTTP 422 en de GitHub-melding `Sorry, your input was too large to process`.
- Oorzaak in de huidige code: bestanden werden pas boven 45 MiB opgesplitst; delen konden 40 MiB groot zijn. De synchronisatie verstuurt blobinhoud als Base64 in een JSON-verzoek, waardoor de werkelijke API-payload ongeveer een derde groter is dan het bronbestand.
- Oplossing: de maximale onbewerkte blob- en chunkgrootte is teruggebracht naar 6 MiB. Grotere PDF's, afbeeldingen en database-snapshots worden nu in kleinere delen opgeslagen. De delen worden via het bestaande manifest en de bestaande SHA-256-controles byte-identiek gereconstrueerd.
- Bestaande remote snapshots blijven compatibel: de herstelroute gebruikt de chunkmetadata in het manifest wanneer die aanwezig is en kan oudere, rechtstreeks opgeslagen blobs blijven lezen. Lokale bronbestanden en de lokale SQLite-database worden niet gewijzigd door de chunking.
- Foutdiagnostiek verbeterd: bij een mislukte blobupload wordt het concrete remote bestandspad en de onbewerkte grootte in de foutmelding opgenomen; inhoud en token worden niet gelogd.
- Versie verhoogd naar **0.21.29**. Regressietests toegevoegd voor de 6 MiB-grens, verliesvrije chunking en foutmelding met bestandsnaam/grootte.
- Deze wijziging betreft alleen de synchronisatielaag en tests/documentatie. Geen wijziging aan rubricering, exameninhoud, stap 15 of stap 16.
- CI-run [#50836822870](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50836822870) is op codecommit `9b1040b7cc4f1a56217fbbb3d42455f54788bf17` volledig geslaagd. De Python-suite rapporteerde `Ran 626 tests ... OK`; de Windows-starttest bevestigde de automatische update van een gesimuleerde 0.20.0-installatie naar 0.21.29 en automatische server-/consoleafsluiting na het laatste tabblad. Het schone portable pakket is vervolgens gebouwd en gecontroleerd.
- Portable artifact `examenverwerker-0.21.29-portable`: ID `17453288478`, SHA-256 `7a584f3e90a9e9a2cfe05711ce0e8ecbda8f60a0721dfe3526d4b9dc05f20cfc`, 450.650 bytes. PR #80 naar `main` blijft open; er is nog geen productie-uitrol van 0.21.29.




### 21 december 2026 — Examenverwerker 0.21.30: grote leerdataset correct chunken

- De nieuwe foutmelding wees op `examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json` met 44.303.900 bytes. Dit was geen probleem in de limiet van de 6 MiB-chunks zelf: dit specifieke bestand omzeilde de chunkhelper volledig.
- Oorzaak: examenbestanden, analysebestanden en de SQLite-snapshot liepen via `_store_snapshot_file`, maar de leerdataset werd rechtstreeks in de uploaddictionary geplaatst. Daardoor probeerde `_commit_batch` de volledige dataset als één Base64-blob te versturen.
- Correctie 0.21.30: de dataset wordt nu met `_store_snapshot_file` in delen van maximaal 6 MiB opgeslagen. Het manifest registreert alle delen, bestandsgrootte en SHA-256. De bestaande herstelroute reconstrueert het originele JSON-bestand en controleert de hash.
- Extra vangnet: `_commit_batch` weigert elke te grote, ongesplitste blob vóór het ophalen van de branch-head of een uploadverzoek. De fout benoemt alleen pad en grootte, niet de bestandsinhoud.
- Regressietests controleren de grote dataset, het aantal en de maximale grootte van de chunks, byte-identieke reconstructie en de preflightweigering van een ongesplitste blob.
- Dit verandert geen lokale examens, fragmentgrenzen, reviews, metadata of SQLite-database. Ook wordt geen bestaande synchronisatiebranch of remote data herschreven.
- Versie opgehoogd naar **0.21.30**. CI, Windows-startcontrole en portable pakket moeten nog op de actuele branch-head slagen voordat de nieuwe build als download wordt gebruikt.


### 21 december 2026 — aanvulling: Examenverwerker 0.21.30 volledig vrijgegeven als portable build

- Push-run [#50841285679](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50841285679) op mergecommit `565520b0fd7ea6c0d10e6c15c1f4dc1b08a80fbc` is volledig geslaagd.
- De Python-suite rapporteerde **628 tests, OK**. De stitched-boundary-learning-audit, JavaScript-syntaxcontrole en diagnose op een echt vwo-examen zijn geslaagd.
- De echte Windows-start-/updatetest is geslaagd. De schone portable packagebuild en pakketinhoudscontrole zijn ook geslaagd.
- Portable artifact: `examenverwerker-0.21.30-portable`, artifact-ID `17455034367`, 451.728 bytes, SHA-256 `0da2fa80e3b9ca5e743ccbd8ecb955acd0ad7eb2e1bc48aaf7fb5a8e0d09462b`.
- Het artifact is gedownload en lokaal gecontroleerd: ZIP-integriteit OK, 41 entries, applicatieversie `0.21.30`, geen lokale databasebestanden. Het artifact vervalt volgens GitHub op 20 januari 2027.
- Dit is de actuele geteste portable build voor de lokale Examenverwerker. Het verandert nog niet de reguliere updaterbron op `main`; PR #80 naar `main` staat nog open en blijft gescheiden van deze data-/synchronisatiebranch.


### 21 december 2026 — branchconsolidatie afgerond

- De parallelle Examenverwerker-ontwikkelstructuur is opgeschoond via opruimworkflow [#50842370520](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50842370520), die volledig is geslaagd.
- **32 oude branches** zijn elk eerst gearchiveerd op hun exacte commit en daarna verwijderd. De 32 bijbehorende tags staan onder `archive/examenverwerker/2026-12-21/`. Het controleerbare auditrapport bevestigt 32 archiveringen en 32 verwijderingen; artifact-ID `17454708721`.
- De Examenverwerker-gerelateerde branchstructuur bevat nu alleen:
  - `bouw/examenverwerker-0.19-voorzichtig` — gegevenssynchronisatie; gescheiden houden van code en `main`.
  - `bouw/examenverwerker-0.21-erratum-score` — actieve codebranch, momenteel versie 0.21.30.
  - `refactor/examenverwerker-0.19.49-option-labels` — behouden voor de nog open gemengde PR #61.
  - `release/examenverwerker-1.0-audit` — audit en releasevoorbereiding.
  - `release/examenverwerker-1.0.0-integration` — schone integratiebasis vanaf `main`.
- `main`, `examen-data`, de bestaande 37 `backup/*` herstelbranches en BioScope-featurebranches zijn niet gewijzigd.
- PR #60, #70 en #71 zijn gesloten als achterhaald door de actuele 0.21-code. PR #80 blijft open naar `main`; door de divergerende geschiedenis is deze niet blind gemerged. PR #61 en de afzonderlijke BioScope-PR's blijven apart te beoordelen.
- De eenmalige cleanup-workflow is na een geslaagde uitvoering van de auditbranch verwijderd. Tags, auditrapport en Actions-run bewaren het herstel- en uitvoeringsbewijs.
- De branchopruiming heeft geen lokale examendatabase, examendata, bron-PDF's, fragmentgrenzen, docentcorrecties of online publicaties gewijzigd.

**1.0-status:** nog niet vrijgegeven. De huidige 0.21.30-build is getest en beschikbaar; de resterende hoofdtaak is de gecontroleerde integratie van de actuele code met de huidige `main`, gevolgd door volledige integratie-, Windows-, synchronisatie-/herstel- en browsercontroles. Pas daarna volgt de 1.0.0-release.


### 21 december 2026 — integratie naar Examenverwerker 1.0.0

De integratie loopt op `release/examenverwerker-1.0.0-integration`, gestart vanaf `main`. `main`, de live oefenmodule, examendata en de vaste synchronisatiebranch zijn nog niet gewijzigd.

**Overgenomen uit de geteste 0.21.30-codebasis**
- De volledige Examenverwerker-backend en browserinterface, inclusief de vraag-voor-vraag eindcontrole in stap 16.
- Alle 0.21.30-regressietests, diagnostiek, stitched-boundary-learning-audit en de correctie voor chunking van de grote leerdataset.
- README, changelog, update- en hersteltests en de volledige 0.21.30-release-informatie.
- De vaste synchronisatiebranch blijft `bouw/examenverwerker-0.19-voorzichtig`; die is niet als code naar de integratiebranch samengevoegd.

**Bewuste drieweg-integratie van bestanden die ook op main zijn gewijzigd**
1. `beheer/index.html`: de nieuwere BioScope-beheerpagina blijft behouden; alleen de releasebron wordt `main` en de artifactversie `1.0.0`.
2. `scripts/build-examenoefenen-data.mjs`: de nieuwere main-versie met dual-programma-rubricering en officiële contexttitels blijft behouden. Daarin is de contextgroep-ID-/vraagbereiklogica uit 0.21.30 toegevoegd. Oudere exports zonder groeps-ID blijven de historische overlapgroepering gebruiken.
3. `tests/admin-browser-test.cjs`: de actuele admin-browserregressies blijven behouden en controleren nu de main-build met artifact `examenverwerker-1.0.0-portable`.

**Automatische updater**
- `examenverwerker/0.19/examenverwerker/auto_update.py` richt de updatecontrole op `main`.
- De bootstrapdownload in `start.bat` en `start.ps1` haalt de updater eerst op uit `main`; een mislukte bootstrap laat de bestaande programmaversie ongemoeid.
- De updaterregressietest controleert expliciet dat beide startbestanden de updater van `main` ophalen.
- Gegevenssynchronisatie en programmaupdates blijven gescheiden.

**Nieuwe regressietest contextgroepen**
- `scripts/lib/context-groups.mjs` bevat de testbare groeperingslogica.
- `examenverwerker/0.19/tests/test_context_groups.mjs` controleert zowel expliciete contextgroep-ID's als de legacy-overlapgroepering en lege invoer.
- De 1.0-CI voert de nieuwe test uit en controleert de syntaxis van de oefendatabouwer en helper.

**Versie en download**
- De integratiebranch gebruikt `examenverwerker.__version__ = 1.0.0`.
- README en changelog documenteren 1.0.0; de historische 0.21.30-sectie blijft behouden.
- De beheerpagina wijst na vrijgave naar de geslaagde artifactbuild van `main`; de integratiebranch is nog geen publieke updatebron.

**Nog te valideren vóór PR naar main**
- Volledige Python-suite (inclusief updater-, sync-, opslag-, context- en stap-16-regressies).
- JavaScript-syntax en de nieuwe contextgroepregressietest.
- Validatie van de nieuwste main-oefendatabase en website-/publicatieworkflows.
- Admin-browser-test, Windows-start-/updatetest en schone portable packagebuild 1.0.0.
- Synchronisatie-/herstelcontrole op een geïsoleerde testkopie; geen live gegevensbranch of docentdatabase als schrijfdoel.
- ZIP-integriteit, inhoudsinventaris en SHA-256 van het 1.0.0-artifact.

Er is nog geen 1.0.0-PR naar `main` gemerged en er is nog geen publieke GitHub Release aangemaakt.
