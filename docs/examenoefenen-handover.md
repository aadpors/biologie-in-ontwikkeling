# Handover — BioScope examenoefenen en Examenverwerker

Laatst bijgewerkt: 1 januari 2027

## Plaats in de totale BioScope-verwerkingsvolgorde

Dit handoverdocument beschrijft de examenoefenmodule en Examenverwerker. De inhoudelijke afhankelijkheden voor heel BioScope staan leidend in [de vierfasen-roadmap](bioscope-ai-release-roadmap.md). De volgorde is strikt:

1. syllabi 2028 koppelen aan examenvragen voor deze oefenmodule — **huidige actieve fase**;
2. de privé-BiNaS 7 volledig inlezen en indexeren;
3. BiNaS aan examenvragen koppelen;
4. syllabi koppelen aan de Contextenbibliotheek en de wetenschappelijke bibliotheek.

Geen parallelle uitvoering of vooruitlopen op latere fasen. De leerling-AI-vrijgave is een afzonderlijke beslissing nadat alle vier fasen zijn afgerond en aanvullende controles en expliciete docenttoestemming zijn verkregen.

## Hoofdstatus — 1 januari 2027

De examenoefenmodule en publicatieketen staan op `main`. De actuele publicatie bevat 28 examens en 1.189 vragen voor havo/vwo, 2021–2026. De dataset is opnieuw opgebouwd uit de vastgepinde Examenverwerker-synchronisatiebron en door de volledige dataset- en Chromium-validatie gekomen.

- Actuele Examenverwerker-synchronisatiebron: branch `data/examenverwerker-sync`, broncommit `af572c753057da60c3102a87dc7cceb444f14e02` (8.084 manifestbestanden).
- Runtimebestand: `exam-data/bioscope-examenoefenen.json`.
- Actuele rubriceringsbasis: 1.179 geclassificeerde vragen, 10 vragen zonder directe syllabusmatch en 0 ongeclassificeerde vragen.
- Officiële antwoordmodel-snippets: 1.189/1.189 aanwezig.
- Publicatie op `main`: workflow [#1366](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/53113792212), geslaagd.
- Website- en browservalidatie op `main`: workflow [#6784](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/53113792189), geslaagd.
- Laatste relevante code-integratie: PR [#226](https://github.com/aadpors/biologie-in-ontwikkeling/pull/226), mergecommit `f8bfa6a0b9b36cfbde72b953e847150045d37e58`; de daaropvolgende Cloudflare-reviewledger-/usage-update staat in commit `305f0675adecf7702885ceb305d968fc3af9832d`.
- Oude exports `exam-open.json` en `exam-mcq.json` zijn uit de actieve root gehaald en ongewijzigd bewaard in `archive/legacy-exam-exports/`. Ze zijn geen runtimebron.

De syllabusdetailreview in fase 1 loopt nog. De gepubliceerde rubriceringsbasis is niet hetzelfde als inhoudelijke afronding van de vierfasen-roadmap; zie de actuele voortgang onderaan bij de totale verwerkingsvolgorde en in `docs/bioscope-ai-release-roadmap.md`.

## Dataset die nu online staat — 1 januari 2027

- 28 examens: havo en vwo, 2021–2026.
- 1.189 examenvragen met officiële antwoordmodel-snippets.
- 1.179 vragen geclassificeerd in de rubriceringsbasis.
- 10 vragen zonder directe syllabusmatch; deze blijven expliciet herkenbaar en worden niet geforceerd gekoppeld.
- 0 ongeclassificeerde vragen.
- 1.189/1.189 officiële antwoordmodel-snippets aanwezig.
- De actuele publicatiedataset is opgebouwd vanaf Examenverwerker-broncommit `af572c753057da60c3102a87dc7cceb444f14e02` (datafingerprint en manifestmetadata staan in `exam-data/bioscope-examenoefenen.json`). De latere commit `305f0675adecf7702885ceb305d968fc3af9832d` bevat de Cloudflare-reviewledger-/usage-update en is geen afzonderlijke datasetbroncommit.

De builder leest de actuele gesynchroniseerde Examenverwerker-leerdataset, niet de oude zelfstandige exports. Vragen zonder eigen contextfragment worden als zelfstandige contextgroep aangeboden, zodat geen vraag uit de oefenmodule verdwijnt. De afzonderlijke syllabusdetailreview in fase 1 loopt nog; de bestaande rubriceringsbasis alleen betekent niet dat fase 1 volledig is afgerond.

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
- **Examen- en leerdatasynchronisatie:** de lokale app synchroniseert uitsluitend met `data/examenverwerker-sync`. Synchronisatie naar `main` is geblokkeerd.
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
5. Stel in de app de GitHub-verbinding in met repository `aadpors/biologie-in-ontwikkeling`, branch `data/examenverwerker-sync` en een fine-grained token met Contents Read and write.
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


### 22 december 2026 — selectieve integratie Examenverwerker 1.0.0 in actuele mainline

- De oude integratie-PR #118 en aanvullende correctie-PR #120 zijn niet rechtstreeks samengevoegd. De kandidaatbranch was gebaseerd op een oudere main-head en liep bij vergelijking met de actuele mainline uiteen. De kandidaat bevatte bovendien een verouderde rubriceringsset (1.060 vraagregels tegenover 1.189 in main) en minder beoordeelde gesloten-vraag-scorecorrecties (43 tegenover 70). Deze bestanden zijn daarom niet overgenomen.
- Nieuwe integratiebranch: `release/examenverwerker-1.0.0-mainline`, na controle opnieuw gebaseerd op de nieuwste main `8a11e5e8d54f8f2e1735186e65cd8cbddc3fe81d`. De Examenverwerker-applicatiecode en de gevalideerde Windows-updater-/herstelcorrecties zijn selectief overgenomen uit de 1.0.0-kandidaat. De huidige BioScope-datasetbouwer, rubricering, scorecorrecties, AI-bronbundels, beheerfunctionaliteit en publicatieworkflow zijn als basis behouden.
- De datasetbouwer gebruikt nu voor gesloten vragen de expliciete detectieherkomst van het nummerbereik (PDF-tekst/lokale OCR), daarna de complete officiële CV-antwoordreeks. Het standaardbereik 1-1 geldt niet als bewijs. Een docentoverride blijft leidend; ontbrekende onderbouwing blokkeert publicatie in plaats van aantallen of scores te raden.
- De bestaande handmatig gecontroleerde afbeeldingkeuzes blijven behouden, waaronder VWO 2022 tijdvak 1 vragen 33/34 en VWO 2026 tijdvak 1 vragen 3/5. De oudere, dubbele uitsneden blijven uitsluitend als historische bronbestanden staan; de publicatiebouwer kiest de expliciete definitieve afbeelding.
- De nieuwe branch is nog geen vrijgave. Volledige Linux-/Windows-CI, datasetpreview en browserchecks moeten op deze integratie draaien. Geen wijziging aan main/live, geen samenvoeging, geen wijziging aan de afzonderlijke synchronisatiebranch.


- Aanvullende controle op 22 december: de actuele fingerprinthelper miste de in oudere handover beschreven `publication_logic_revision`. Daardoor kon een codewijziging aan de datasetbouwer onzichtbaar blijven voor de wijzigingsdetector. Dit is nu op één gedeelde constante aangesloten in zowel de detector als de builder; de gegenereerde dataset bewaart de revisie ook in `source.publicationLogicRevision`. Een regressietest controleert dat een revisieverhoging een nieuwe fingerprint geeft.

- De branch is tijdens de integratie opnieuw op de nieuwste main-basis gezet; de integratie bevat geen achterlopende main-commits. De publicatielogica-revisie is gedeeld tussen fingerprintcontrole en datasetbouwer, zodat de volledige herbouw en AI-bronbundelpreview op de PR daadwerkelijk worden afgedwongen.


- Op de volledige website-validator bleek één achterwaartse-compatibiliteitsregressie: oudere BioScope-tests en opgeslagen records geven `answerRange` door zonder de 1.0-detectorvlag. De resolver accepteert nu dit expliciete legacy-bereik uitsluitend bij een valide `1-N` met N groter dan 1; de automatische standaard `1-1` blijft géén bewijs. Voor HAVO 2022 tijdvak 1 vraag 27 is het aantal van drie bovendien expliciet vastgelegd, gecontroleerd tegen het officiële CvTE-correctievoorschrift (pagina 8) dat ook de bestaande scoremap onderbouwt. Regressietests toegevoegd.


- Correctie op de eerste legacycompatibiliteitspatch: de regressietests gebruiken het oudere veld `answerRange`. De compatibiliteitsparser behoudt dit veld nu exact, met expliciete validatie, en negeert nog steeds het onbewezen standaardbereik 1-1. Een CI-regressie bevestigt dat deze parser oude reviews accepteert zonder de nieuwe detectievlag te verzwakken. Publicatierevisie opgehoogd naar `2026-12-22.closed-answer-item-count-evidence-v3`.


- Op de CI-regressietest bleek dat de expliciete docentoverride de machine-detectie moet overstemmen. De resolver volgt nu de vastgelegde prioriteit: handmatig gecontroleerde hoeveelheid eerst; anders een herkend PDF-/OCR-bereik; anders volledige officiële CV-antwoordeindregels. Een afwijkend ouder, expliciet gecontroleerd `answerRange` blijft wel een fout. Het onbewezen standaardbereik `1-1` blijft uitgesloten. Publicatierevisie opgehoogd naar `2026-12-22.closed-answer-item-count-evidence-v4`.


### 22 december 2026 — 1.0.0 samengevoegd naar main

- PR #137 is succesvol samengevoegd op commit `f5f5d67967806fb01542b00ed018c0c12f53ffb2`. `main` rapporteert nu Examenverwerker `1.0.0`.
- De functionele basis is 0.21.30; de kernmodules voor analyse, fragmenten, contexten, correctievoorschriften, opslag en synchronisatie zijn byte-identiek aan de 0.21.30-releasebranch. Alleen versie-/release-informatie, Windows-start-/updaterbootstrap, tests en noodzakelijke integratiecompatibiliteit verschillen.
- Alle PR-validaties zijn geslaagd: Examenverwerker Python/JS/VWO-diagnose, Windows-start- en portable build, websitevalidator, homepage, beheer, leerlingaccounts, examenoefenmodule, AI-reviewbrowser en full practice browser.
- Portable artifact op de geteste geïntegreerde commit: `examenverwerker-1.0.0-portable`, ID `17569374085`, 453.406 bytes, SHA-256 `e25a76b76e16a153253e766ddea88aeb06b9fb10762a0389b826e5a668794b1b`. De main-build wordt apart gecontroleerd.
- De code-updater staat op standaardbranch `main`. De examendata blijft naar de afzonderlijke branch `data/examenverwerker-sync` synchroniseren; die branch is niet gewijzigd door de merge.
- Afbakening AI-bronbundels: de inhoudelijke bronbundels/reviewlijsten worden door de gebruiker in een aparte chat beheerd en zijn in deze release niet handmatig aangepast. De bestaande workflow `.github/workflows/publish-examenoefenen.yml` bouwt bij een gewijzigde publicatiefingerprint ook AI-bundelreviewkandidaten en kan `ai-exam-bundles/` samen met dataset en snippets naar `main` publiceren. Main-workflowrun `51139236845` is gestart na de merge; controleer de uiteindelijke file changes/artifacts voordat een conclusie over bundelwijzigingen wordt getrokken.
- Nog te controleren: voltooiing van de main-workflows, het definitieve main-portable artifact en de downloadresolutie op de beheerpagina. Er is nog geen afzonderlijke GitHub Release/tag gepubliceerd.


### Naverificatie main-publicatie — 22 december 2026

- De main-publicatieworkflow [#51139236845](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51139236845) is volledig geslaagd: datasetbouw, rubriceringscontrole, correctiemodellen, AI-bundelreviewkandidaten, websitevalidatie en browserproef over alle gepubliceerde examenvragen/contextgroepen.
- De workflow heeft commit `972fda0368bf11a38e56146e49d15c31c680e2ad` gemaakt met uitsluitend `exam-data/bioscope-examenoefenen.json`. Er zijn geen bestanden uit `ai-exam-bundles/`, de review-ID-lijst of model-evaluatiecases gewijzigd. AI-bundelreviewkandidaten zijn als tijdelijk Actions-artifact aangemaakt; niet als bronbundelbestanden naar main gepubliceerd.
- De publicatiecommit is gebaseerd op main inclusief de aparte toetsomgeving-commit `6a5ae1d4152a91d863170478a3eb4d0b1ab543f6`; die toetswijziging bleef intact.
- De beheerpagina vergelijkt `run.head_sha` met de actuele main-head. Daarom wordt na deze documentatiecommit een nieuwe Examenverwerker 1.0-run op de exacte actuele main-head gestart, zodat het definitieve portable artifact ook door de beheerpagina kan worden gevonden.


### Definitieve main-packagecontrole — 22 december 2026

- Examenverwerker-workflow [#51140608580](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51140608580) op main-commit `461f4c48a2eb41600f393b30b25e0cf313a309a2`: **completed / success**.
- Python-regressies, fragmentaudit, JavaScript-check, echte VWO-diagnose, Windows-bootstrap-/startsmoketest en portable packagevalidatie zijn allemaal geslaagd.
- Main-artifact `examenverwerker-1.0.0-portable`, ID `17583330931`, 453.406 bytes, SHA-256 `0cfb94e10163a6c0225a0f5e6d0ddcd326a407427de52d37126333070242f3af`. Het artifact verloopt op 21 januari 2027.
- Op dat moment wees `main` exact naar de geteste commit. Deze documentatie-update veroorzaakt nog een laatste package-run op de nieuwe docs-only head, zodat de beheerpagina's strikte head-SHA-controle ook na het bijwerken van deze audit blijft voldoen.
- De main-publicatieworkflow heeft uitsluitend `exam-data/bioscope-examenoefenen.json` gewijzigd; geen bestand in `ai-exam-bundles/`, geen review-ID-lijst en geen model-evaluatiecase is door deze Examenverwerker-release gewijzigd.


## Aanvulling 23 december 2026 — rubricering CE 2028

De actieve rubriceringsbasis voor havo en vwo is voortaan de CvTE-syllabus 2028 versie 2. Zie \`docs/rubricering-biologie-ce-2028.md\` voor de volledige indeling, CE-afbakening, M/O/P-nummering met officiële crosswalk, deelconcepten, contextgebieden en beheersingswerkwoorden.

De publicatiebouwer gebruikt alleen de huidige CE-rubricering. De toekomstige SLO-indeling vanaf 2029 wordt niet getoond of toegepast; eventuele oude gegevens zijn uitsluitend archiefmetadata. De bestaande 1.189 vraagkoppelingen zijn technisch overgezet en aan de CE 2028-taxonomie gespiegeld, maar de gedetailleerde inhoudelijke controle aan de specificaties van 2028 staat nog open. Twee bestaande vragen behouden een gemotiveerde \`no_direct_match\`.

De test \`tests/exam-programme-rubricering-test.mjs\` controleert de actuele framework-id, CE-afbakening, eindterm, deelconcept, bewijs en de inactieve status van de archiefvelden. De volledige publicatieworkflow moet na samenvoegen worden gecontroleerd voordat de nieuwe dataset als gepubliceerd wordt beschouwd.

Vwo-bronnuance: tabel 1.4 (pagina 8) en hoofdstuk 3 (pagina 16) gebruiken de namen van A15 en A16 in omgekeerde volgorde. Een A15/A16-koppeling wordt daarom niet automatisch toegekend; bij relevante vragen is menselijke controle vereist.

## Aanvulling 23 december 2026 — publicatie CE 2028 afgerond

- PR #157 is samengevoegd in commit \`4771d03964470510749e4f51c82ad4eebf665064\`.
- De herbouwde oefendataset is gepubliceerd in commit \`4d2e5fb568013941767175e7071f0d943562b440\`; Pages-deployment \`51428870574\` is geslaagd.
- De dataset bevat 1.189 vragen (havo 630, vwo 559), allemaal gekoppeld aan het huidige CE 2028-framework. Er zijn 1.187 mapped-vragen en twee gemotiveerde \`no_direct_match\`-beslissingen.
- Geen van de 1.189 actieve classificaties bevat een \`from2029\`-veld.
- De bestaande rubriceringen zijn overgezet; alle 1.189 hebben \`detailed_2028_review=pending\`. De exacte specificatierij en het beheersingswerkwoord moeten nog inhoudelijk worden herbeoordeeld.
- De AI-bronbundels zijn compleet en gepubliceerd, maar alle 1.189 blijven \`pending\` voor menselijke inhoudelijke goedkeuring. 0 bundels zijn goedgekeurd.
- AI-revisie is \`rubricering-ai-v5-source-specifications-ce-2028\`; de letterlijke syllabuspecificaties worden aan de AI meegegeven.

De nieuwe CE 2028-rubricering is technisch actief en gepubliceerd. De inhoudelijke detailherbeoordeling en menselijke bronreview zijn de resterende stappen; behandel deze niet als afgerond.


## Aanvulling 23 december 2026 — detailherbeoordeling havo 2021 tijdvak 1 (pilot)

De eerste complete havo-contextgroep **“Pas op voor tekenbeten!”** (HA-1018-a-21-1, vragen 1–7) is opnieuw beoordeeld tegen de concrete CvTE-syllabus CE 2028-specificaties. De zeven beslissingen zijn bijgewerkt in \`scripts/exam-programme-rubricering.json\`, met per vraag een exacte specificatiereferentie, beheersingsniveau/-werkwoord en bewijs uit vraag, context en correctievoorschrift.

| Vraag | Primaire koppeling | Detail |
|---|---|---|
| 1 | A11 | Vorm-functie; A11.1 |
| 2 | A8 | Meten, eenheden en schaalvergroting; A8.3 en A8.6 |
| 3 | A11 | Bouw-functie relatie; A11.3 |
| 4 | O2 | Homeostase; O2.1 specificatie 1 |
| 5 | O3 | Verworven afweer; O3.1 specificatie 3 |
| 6 | M8 | Mutatie en fenotype; M8.2 specificatie 3, met aanvullende directe koppeling O3.1 specificatie 3 |
| 7 | P4 | Variatie door mutatie en selectie; P4.2 specificatie 1 en P4.3 specificatie 1 |

Bij vraag 6 zijn twee afzonderlijke CE-eindtermen rechtstreeks nodig om het antwoord en de beoordelingssleutel te verklaren. Bij vraag 7 zijn twee specificaties binnen P4 rechtstreeks getoetst; deze zijn als twee specificatiereferenties opgeslagen zonder een fictieve tweede eindterm te creëren. De officiële crosswalk blijft P4 → F2.

De publicatiebouwer en validator zijn uitgebreid om aanvullende directe eindtermkoppelingen, meerdere specificatiereferenties en hun bewijs te bewaren en te controleren. De publicatierevisie is verhoogd naar \`2026-12-23.current-ce-rubric-2028-v2-detailed-review\`, zodat de oefendataset en de fingerprints van de AI-bronbundels opnieuw worden opgebouwd.

**Statusgrens:** dit is een detailherbeoordeling in de centrale publicatie-rubricering (\`scripts/exam-programme-rubricering.json\`). De afzonderlijke stap \`steps.rubricering\` in de Examenverwerker-leerdataset staat nog op \`pending\`; die is in deze pilot niet kunstmatig op \`complete\` gezet. Ook worden AI-bronbundels niet door deze curriculumherbeoordeling goedgekeurd: zij blijven afhankelijk van de afzonderlijke menselijke bronreview.


## Aanvulling 23 december 2026 — AI-bronreview in lijn gebracht met CE 2028

Bij de PR-controle bleek dat de acht geselecteerde AI-bronreviewkandidaten nog fingerprints uit een oudere manifestversie hadden. De actuele bundels en het manifest waren al vernieuwd. Daarom zijn in \`ai-exam-bundles/reviewed-question-ids.json\` uitsluitend de acht \`sourceFingerprint\`-velden gesynchroniseerd met de fingerprints van de actuele bundels.

Dit is uitsluitend technische synchronisatie:
- \`reviewedBy\` en \`reviewedAt\` blijven leeg;
- alle acht kandidaten blijven \`pending\`, niet goedgekeurd en niet beschikbaar;
- de voorlopige reviewnotities blijven uitdrukkelijk niet-goedkeurend;
- er wordt geen AI-modelkwaliteit vrijgegeven of als geslaagd gemarkeerd.

De AI-bronreviewpagina toont voortaan alleen de huidige CvTE-rubricering voor CE 2028. De toekomstige SLO-rubricering vanaf 2029 wordt niet getoond en is geen onderdeel van de reviewchecklist. Een regressietest controleert beide afspraken.


## Aanvulling 23 december 2026 — detailherbeoordeling havo 2021 tijdvak 1, contextgroep 2

De tweede aaneengesloten havo-contextgroep **“Groenten telen op Mars”** (HA-1018-a-21-1, vragen 8–12) is opnieuw beoordeeld tegen de concrete CvTE-syllabus CE 2028-specificaties. De bron is in samenhang gelezen: contextfragmenten op pagina 5, 6 en 7, de vijf afzonderlijke vraagfragmenten en de bijbehorende officiële beoordelingscriteria.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Niveau / werkwoord |
|---|---|---|---|
| 8 | A5 Onderzoeken | A5; met name specificaties 5 en 6 | vaardigheid / n.v.t. |
| 9 | M2.3 Assimilatie en dissimilatie | M2.3 specificaties 4 en 9 | benoemen / beschrijven |
| 10 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 5 | benoemen / beschrijven |
| 11 | P1.2 Kringloop | P1.2 specificaties 1 en 2 | benoemen / benoemen |
| 12 | P1.2 Kringloop | P1.2 specificaties 1 en 2 | benoemen / beschrijven |

Bij vraag 8 wordt A5 gekoppeld omdat het correctievoorschrift punten toekent voor een vergelijkbaar werkplan, gelijke aantallen planten, controle van overige omstandigheden en het verzamelen van meetgegevens door drogen en wegen. A8.4 is niet afzonderlijk toegekend: de vraag vraagt niet expliciet naar de naam of keuze van een meetinstrument.

Bij vraag 9 zijn M2.3.4 (fotosynthese) en M2.3.9 (temperatuur/pH en enzymwerking) rechtstreeks relevant. De drie uitspraken toetsen de relatie tussen atmosfeersamenstelling, huidmondjes/fotosynthese en temperatuur-afhankelijke enzymwerking. O2.1 is niet gebruikt: dat betreft in deze syllabus de homeostase bij de mens, niet de regulatie van planten.

Bij vraag 10 hoort de samenstelling van DNA en aminozuren bij de assimilatie van bouwstoffen (M2.3.5). Het officiële antwoord is E: DNA bevat fosfor en stikstof; aminozuren bevatten stikstof maar geen fosfor.

Bij vraag 11 zijn de bacteriegroepen direct gekoppeld aan processen in de stikstofkringloop: denitrificerende bacteriën worden niet toegevoegd; nitrificerende en rottingsbacteriën wel. Daarom zijn zowel het verloop van de kringloop (P1.2.1) als de processen die daarop van invloed zijn (P1.2.2) relevant.

Bij vraag 12 is P1.2 de primaire koppeling: de vraag toetst stikstofbinding door knolletjesbacteriën als onderdeel van de stikstofkringloop. Het correctievoorschrift accepteert drie alternatieve verklaringsroutes. Een afzonderlijke aanvullende M2.3-koppeling (specificaties 6 en 9) is vastgelegd voor de alternatieve verklaringen via minder aerobe dissimilatie bij lage O2-concentratie of minder enzymwerking door bodemverzuring bij hoge CO2-concentratie. Deze aanvullende koppeling betekent **niet** dat een kandidaat al die routes moet noemen; één passende verklaring volstaat voor het punt.

De vijf records zijn bijgewerkt in \`scripts/exam-programme-rubricering.json\`, met per vraag een onderbouwing en concreet bronbewijs. De alternatieve M2.3-route bij vraag 12 is als aanvullende directe koppeling opgeslagen met de rol dat zij een alternatief is voor de primaire P1.2-uitleg.

**Statusgrens:** de centrale publicatie-rubricering is voor deze vijf vragen inhoudelijk herbeoordeeld en gemarkeerd als \`reviewed_against_ce_2028_specifications\`. Dit zet de afzonderlijke stap \`steps.rubricering\` in de Examenverwerker-leerdataset niet automatisch op \`complete\`. Ook worden de AI-bronbundels hierdoor niet goedgekeurd: menselijke bronreview blijft een afzonderlijke stap. De publicatieworkflow moet na deze wijziging de oefendataset en AI-bronbundels opnieuw bouwen en valideren.


## Aanvulling 23 december 2026 — detailherbeoordeling havo 2021 tijdvak 1, contextgroep 3

De derde aaneengesloten havo-contextgroep **“Galstenen”** (HA-1018-a-21-1, vragen 13–18) is opnieuw beoordeeld aan de hand van de contextfragmenten op pagina 8–9, de zes vraagbeelden en het officiële correctievoorschrift.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Niveau / werkwoord |
|---|---|---|---|
| 13 | A8 Natuurwetenschappelijk instrumentarium | A8.1 | vaardigheid / n.v.t. |
| 14 | O1.6 Transport | O1.6 specificatie 3 | benoemen / beschrijven |
| 15 | O1.4 Vertering | O1.4 specificaties 1 en 3 | benoemen / beschrijven |
| 16 | O1.6 Transport | O1.6 specificatie 1 | benoemen / beschrijven |
| 17 | O1.5 Uitscheiding | O1.5 specificatie 3 | benoemen / benoemen |
| 18 | O1.4 Vertering | O1.4 specificatie 3 | benoemen / beschrijven |

Vraag 13 vraagt uitsluitend om de letter van de lever op een CT-scan. Daarom is A8.1 (informatie uit een visuele bron halen) gekoppeld; er is geen aanvullende inhoudelijke lever-eindterm geforceerd die de vraag niet daadwerkelijk toetst.

Vraag 14 toetst de functie van bloedplasma/bloedtransport bij hergebruik van ijzer dat vrijkomt uit hemoglobine. De primaire koppeling is O1.6.3. A8.1 is aanvullend vastgelegd omdat de kandidaat het betrokken orgaan ook uit de gelabelde anatomische afbeelding moet selecteren.

Vraag 15 vraagt welke stof zich ophoopt in buis X wanneer de afvoer naar de twaalfvingerige darm geblokkeerd raakt. Het correctievoorschrift geeft trypsinogeen. De koppeling O1.4.1 en O1.4.3 dekt de functie van de verteringsorganen/afvoergang en de rol van verteringsenzymen.

Vraag 16 toetst de kortste route van bilirubine vanaf de leverader naar de huid. Het correctievoorschrift geeft **5–9–8–3–7–1**: leverader, onderste holle ader, longslagader, longhaarvaten, longader en aorta. Dit valt onder O1.6.1.

Vraag 17 toetst de rol van de nieren bij uitscheiding: bilirubine komt door ultrafiltratie vanuit het bloed in de voorurine. Het officiële antwoord is C en de koppeling is O1.5.3.

Vraag 18 toetst dat te weinig gal leidt tot minder emulgering van vet, waardoor lipase vet minder goed kan afbreken. De twee beoordelingsstappen sluiten aan bij O1.4.3.

De zes records zijn bijgewerkt in \`scripts/exam-programme-rubricering.json\`, inclusief exacte specificatiereferenties, niveau/werkwoord, onderbouwing en bewijs uit vraag, context en correctievoorschrift.

**Statusgrens:** de centrale publicatie-rubricering is voor deze zes vragen inhoudelijk herbeoordeeld en gemarkeerd als \`reviewed_against_ce_2028_specifications\`. Dit maakt de afzonderlijke Examenverwerker-stap \`steps.rubricering\` niet automatisch compleet. De zes AI-bronbundels blijven eveneens afhankelijk van een aparte menselijke bronreview.


## Aanvulling 23 december 2026 — detailherbeoordeling havo 2021 tijdvak 1, vragen 19–28 en herstel contextgrens

De examengroep **“Verdachte chrysanten”** bestaat uit vragen 19–25. De opgavenpagina 14 begint met een nieuw kopje **“Zeeslak maakt pijnstiller”**; vragen 26–28 horen daarom bij een aparte contextgroep. De oorspronkelijke selectie vóór vraag 19 omvatte ten onrechte ook vraag 26, waardoor de publicatiebouwer beide contexten samenvoegde.

De contextgrens is met een publicatie-override per bronfragment-ID hersteld:
- selectie \`auto-context-before-p11-q19\`: alleen vragen 19–25;
- selectie \`auto-context-before-p14-q26\`: vragen 26–28;
- selectie \`fragment-1797340586663-66\`: vervolgfragment binnen “Zeeslak maakt pijnstiller”.

De correctie staat in \`scripts/exam-context-group-overrides.json\`. De override wordt door de datasetbouwer toegepast vóór het koppelen van fragmenten, de inhoud wordt in de fingerprint opgenomen en de validator controleert exact twee groepen met vraaglidmaatschappen [19–25] en [26–28]. De Examenverwerker-bronsnapshot is niet aangepast. De contexttitels worden expliciet per fragment-ID bepaald; de positie-afhankelijke havo-2021-t1-titellijst is verwijderd.

### Vragen 19–25 — Verdachte chrysanten

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Niveau / werkwoord |
|---|---|---|---|
| 19 | P4.3 Selectie | P4.3 specificatie 2 | benoemen / beschrijven |
| 20 | M8.2 Mutatie | M8.2 specificatie 2 | benoemen / beschrijven |
| 21 | M3.2 Celdifferentiatie | M3.2 specificatie 3 | benoemen / beschrijven |
| 22 | M7.1 Erfelijke eigenschap | M7.1 specificatie 1 | verklaren / toelichten |
| 23 | A5 Onderzoeken | A5 specificatie 5 | vaardigheid / n.v.t. |
| 24 | M8.1 DNA | M8.1 specificatie 1 | benoemen / beschrijven |
| 25 | M8.1 DNA | M8.1 specificatie 3 | verklaren / toelichten |

Bij vraag 19 is de isolatie nodig om uitsluitend de geselecteerde planten met gewenste eigenschappen te laten kruisen; dit hoort bij kunstmatige selectie/veredeling, niet bij reproductieve isolatie bij soortvorming. Vraag 20 toetst dat radioactieve straling mutageen is. Vraag 21 toetst genexpressie als mechanisme van celdifferentiatie. Vraag 22 betreft de genetische basis van fenotypische raskenmerken; de vraag toetst niet de kansberekening van monohybride kruisingen. Vraag 23 toetst het controleren van variabelen in de onderzoeksopzet: verschillen mogen niet door milieufactoren worden veroorzaakt. Vraag 24 betreft de nucleotidenvolgorde van DNA. Vraag 25 vergelijkt DNA-fingerprintpatronen om de genetische verwantschap van Tokio en Red Sun te beoordelen; A8 is aanvullend vastgelegd omdat de bandpatronen uit de afbeelding moeten worden geïnterpreteerd.

### Vragen 26–28 — Zeeslak maakt pijnstiller

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Niveau / werkwoord |
|---|---|---|---|
| 26 | M3.1 Genexpressie | M3.1 specificatie 1 | benoemen / benoemen |
| 27 | A13 Evolutionair denken | A13 | vaardigheid / n.v.t. |
| 28 | O2.3 Neurale regulatie | O2.3 specificatie 2 | benoemen / beschrijven |

Vraag 26 gebruikt de relatie tussen RNA en eiwit: 17 aminozuren worden gecodeerd door 17 codons van elk drie nucleotiden; antwoord 51. Vraag 27 gebruikt overeenkomsten in aminozuurvolgorde om de soorten op de evolutionaire stamboom te plaatsen; het correctievoorschrift geeft 1 *Conus stercusmuscarum*, 2 *Conus striatus*, 3 *Conus kinoshitai*. Dit is evolutionair denken; er wordt geen specifieke selectie- of soortvormingsspecificatie geforceerd. Vraag 28 toetst de volgorde van neurale signaalverwerking en de invloed van blokkade van calciumkanalen op neurotransmitterafgifte; correctievoorschrift 2–3–1–4, waarbij stap 1 als eerste wordt beïnvloed.

De tien centrale records zijn opgeslagen met onderbouwing, bronbewijs, exacte specificatiereferentie, beheersingsniveau en handelingswerkwoord. De centrale detailrubricering voor het havo 2021 t1-examen staat daarmee op 28 volledig herbeoordeelde vragen (Q1–28); de overige vragen van dit examen moeten nog worden behandeld.

**Statusgrens:** de centrale rubricering is niet hetzelfde als de afzonderlijke rubriceringsstap van de Examenverwerker en ook niet als menselijke goedkeuring van de AI-bronbundels. De publicatie van de contextcorrectie en de nieuwe rubriceringen wordt pas als afgerond beschouwd nadat de publicatie- en websiteworkflows zijn geslaagd en de gepubliceerde dataset de tweedeling exact laat zien.


## Aanvulling 23 december 2026 — detailherbeoordeling havo 2021 tijdvak 1, contextgroep 6 “Zombieplanten”

De contextgroep **“Zombieplanten”** omvat vragen 29–33 (pagina 16–18). De context beschrijft hoe fytoplasma's plantenontwikkeling beïnvloeden en hoe dwergcicaden de bacterie verspreiden.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Niveau / werkwoord |
|---|---|---|---|
| 29 | M2.3 Assimilatie en dissimilatie | M2.3 specificaties 4 en 5 | benoemen / beschrijven |
| 30 | O1.1 Orgaan | O1.1 specificatie 1 | benoemen / beschrijven |
| 31 | P3.1 Voedselrelatie | P3.1 specificatie 1 | benoemen / beschrijven |
| 32 | A5 Onderzoeken | A5 specificatie 8 | vaardigheid / n.v.t. |
| 33 | M3.1 Genexpressie | M3.1 specificatie 1 | benoemen / benoemen |

Vraag 29 toetst twee door het correctievoorschrift geaccepteerde routes: meer bladeren geven meer fotosynthese en assimilatieproducten beschikbaar voor fytoplasma's; of bloem-/vruchtvorming verbruikt assimilatieproducten die dan niet voor fytoplasma's beschikbaar zijn. Daarom zijn M2.3.4 en M2.3.5 samen in de specificatiereferentie opgenomen.

Vraag 30 is bewust niet aan O1.6 gekoppeld. De havo-specificaties van O1.6 beschrijven de menselijke bloedsomloop, bloedbestanddelen en lymfe. De vraag gaat over bastvaten in een plantenblad en past bij O1.1.1: groepen cellen vormen een weefsel met een gezamenlijke functie. A8.1 is aanvullend vastgelegd omdat de kandidaat het betreffende weefsel uit de gelabelde doorsnede moet halen.

Vraag 31 toetst mutualisme: beide organismen hebben voordeel. Het fytoplasma wordt door de dwergcicade verspreid en de dwergcicade heeft meer blad ter beschikking op geïnfecteerde planten. Dit valt onder interacties tussen organismen (P3.1.1).

Vraag 32 toetst welk onderzoeksresultaat een hypothese bevestigt: relatief meer dwergcicaden op geïnfecteerde planten. Dit is A5.8, conclusies trekken uit verzamelde onderzoeksgegevens.

Vraag 33 toetst de relatie DNA–RNA–eiwit: in geïnfecteerd weefsel zijn zowel de hoeveelheden bloem-eiwitten als het RNA van de bloemgenen lager; het aantal verschillende bloemgenen is niet lager. Dit past bij M3.1.1.

De vijf centrale records zijn bijgewerkt met rationale, bewijs, exacte specificatiereferentie, niveau en handelingswerkwoord. De centrale detailrubricering voor havo 2021 tijdvak 1 omvat nu vragen 1–33 (33 detailherbeoordeelde vragen). Vragen 34–43 moeten nog worden behandeld.

**Contexttitelcontrole:** de oude gepubliceerde momentopname bevatte nog positie-afhankelijke contexttitels en een foutieve overlap tussen “Verdachte chrysanten” en “Zeeslak maakt pijnstiller”. Een expliciete publicatie-override per fragment-ID herstelt de groepsgrens en de titels. Dit wordt pas als afgerond beschouwd nadat de nieuwe dataset is gepubliceerd en de validator bevestigt dat de twee groepen exact [19–25] en [26–28] bevatten.


## Aanvulling 23 december 2026 — detailherbeoordeling havo 2021 tijdvak 1, contextgroep “18p-tetrasomie” (vragen 34–36)

De contextgroep **“18p-tetrasomie”** omvat vragen 34–36 en loopt over pagina 18–19. De context beschrijft een extra isochromosoom met twee korte armen van chromosoom 18, een opening tussen de hartboezems en sondevoeding.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Niveau / werkwoord |
|---|---|---|---|
| 34 | M8.2 Mutatie | M8.2 specificatie 1 | benoemen / beschrijven |
| 35 | O1.6 Transport | O1.6 specificatie 1 | benoemen / beschrijven |
| 36 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 9 | verklaren / beschrijven |

Vraag 34 toetst de chromosomale afwijking: het extra isochromosoom i(18p) leidt tot 47 chromosomen en het karyotype **47, XX, +i(18p)** (correctievoorschrift C). Dit past bij M8.2.1, typen mutaties.

Vraag 35 toetst de werking van de bloedsomloop bij een opening tussen de hartboezems. Het bloed stroomt van de linkerboezem naar de rechterboezem en de bloeddruk in de longen wordt hoger. Dit past bij O1.6.1 (correctievoorschrift A).

Vraag 36 toetst de invloed van pH op enzymwerking: speekselamylase kan zetmeel in de maag niet of nauwelijks verteren doordat het enzym daar niet werkt bij de lage pH. Het correctievoorschrift accepteert ook dat het enzym in de maag wordt verteerd. De primaire koppeling is M2.3.9, niet een algemene verteringskoppeling.

De drie centrale records zijn bijgewerkt met rationale, bewijs, exacte specificatiereferentie, niveau en werkwoord. Havo 2021 tijdvak 1 staat hiermee op 36 detailherbeoordeelde vragen (Q1–36); vragen 37–43 moeten nog worden behandeld.


## Aanvulling 23 december 2026 — detailherbeoordeling laatste contextgroep havo 2021 tijdvak 1, “Vleermuizen bedreigd!” (vragen 37–43)

De contextgroep **“Vleermuizen bedreigd!”** omvat vragen 37–43 (pagina 20–24). De context bevat een voedselweb, winterslaap, twee schimmelvarianten (NAPd en EUPd), controlegroepen, metingen van lichaamstemperatuur en ontwakingen en afweerprocessen.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Niveau / werkwoord |
|---|---|---|---|
| 37 | P1.1 Energiestroom | P1.1 specificatie 2 | benoemen / beschrijven |
| 38 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 6 | benoemen / beschrijven |
| 39 | A5 Onderzoeken | A5 specificatie 5 | vaardigheid / n.v.t. |
| 40 | A8 Natuurwetenschappelijk instrumentarium | A8 specificatie 7 | vaardigheid / n.v.t. |
| 41 | A5 Onderzoeken | A5 specificatie 8 | vaardigheid / n.v.t. |
| 42 | O3.1 Afweer | O3.1 specificaties 2 en 3 | benoemen / beschrijven |
| 43 | M7.1 Erfelijke eigenschap | M7.1 specificatie 1 | verklaren / toelichten |

Vraag 37 vraagt het ontbrekende trofische niveau naast de al genoemde reducenten. Het correctievoorschrift geeft producenten/autotrofe organismen; dit is de rol van organismen in de energiestroom (P1.1.2).

Vraag 38 vraagt waarom vaker ontwaken tijdens de winterslaap de vetreserve eerder doet opraken: hogere activiteit/energiebehoefte leidt tot meer vetverbranding (M2.3.6).

Vraag 39 vraagt de samenstelling van de injectievloeistof van de controlegroep: fysiologische zoutoplossing zonder schimmel. Dit betreft de opzet van het experiment (A5.5).

Vraag 40 vraagt welk temperatuurdiagram hoort bij vleermuizen met EUPd. De EUPd-groep ontwaakt het vaakst; daarom moet het diagram de meeste temperatuurpieken tonen. Dit vereist verbanden leggen tussen grafiekgegevens (A8.7); correctievoorschrift B.

Vraag 41 combineert de veldwaarnemingen met de experimentele gegevens: EUPd komt niet voor in Noord-Amerika en veroorzaakte in het experiment geen massale sterfte; NAPd komt daar wel voor en leidde tot sterfte. Dit is een conclusie op grond van onderzoeksgegevens (A5.8).

Vraag 42 toetst het onderscheid tussen aangeboren en verworven afweer: fagocytose door macrofagen blijft actief (aangeboren afweer), terwijl B-celdeling en antistofproductie niet geactiveerd worden (specifieke afweer). Daarom zijn zowel O3.1.2 als O3.1.3 relevant.

Vraag 43 toetst dat verworven immuniteit niet als genetische eigenschap aan nakomelingen wordt doorgegeven; de koppeling is M7.1.1.

De zeven centrale records zijn opgeslagen met rationale, bewijs, specificatiereferentie, niveau en handelingswerkwoord. De centrale havo 2021 tijdvak 1-rubricering omvat nu alle 43 vragen. Daarmee is één volledig havo-examen op het niveau van de gedetailleerde CE 2028-specificaties herbeoordeeld.

**Statusgrens:** dit rondt de centrale rubricering van alle 43 vragen af, maar zet niet automatisch de afzonderlijke rubriceringstap van de Examenverwerker op \`complete\` en is geen menselijke goedkeuring van de AI-bronbundels. De gepubliceerde oefendataset en AI-bronbundels moeten na de laatste bronupdates nog worden herbouwd en gevalideerd. De contextscheiding tussen vragen 19–25 en 26–28 wordt pas als afgerond beschouwd nadat de nieuwe dataset deze groepen exact zo toont.


## Aanvulling 24 december 2026 — voortgang detailrubricering CE 2028

Havo 2021 tijdvak 2 vragen 1–30 zijn inhoudelijk herbeoordeeld aan de hand van de havo-syllabus CE 2028 versie 2, originele contexten, opgaven en correctievoorschrift. De zes contextgroepen in deze batch zijn Bionisch oog (Q1–6), Zilte landbouw (Q7–13), De Mont Blanc: adembenemend (Q14–18), Modificatie van malariamuggen (Q19–22), Klimaat en hommel-evolutie (Q23–27) en Zwemmerseuk (Q28–30). De centrale records bevatten de concrete specificatierij, rationale, bewijs en beheersingsmetadata. Zie docs/ai-exam-coach-handover.md voor de volledige uitwerking.

Centrale voortgang: 73/1.189 vragen volledig op detailniveau beoordeeld; 1.116 vragen staan nog open. Havo 2021 tijdvak 2 Q31–42 moet nog worden behandeld. De dataset wordt na deze wijzigingen opnieuw door de publicatieworkflow gevalideerd; deze detailherbeoordeling keurt AI-bronbundels niet automatisch goed.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2021 tijdvak 2, vragen 31–42

De tweede contextgroep van havo 2021 tijdvak 2 is nu inhoudelijk herbeoordeeld aan de hand van de originele examenopgaven, het correctievoorschrift en de CvTE-syllabus havo CE 2028 versie 2. Het betreft **Amerikaanse vogelkers (Q31–38)** en **Boerderijstof beschermt tegen astma (Q39–42)**.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Niveau / syllabuswerkwoord |
|---|---|---|---|
| 31 | P3.1 Voedselrelatie | P3.1 specificatie 1 | benoemen / beschrijven |
| 32 | P1.3 Dynamiek en evenwicht | P1.3 specificatie 2 | verklaren / uitleggen |
| 33 | Geen directe koppeling | gemotiveerde `no_direct_match` | — |
| 34 | A11 Vorm-functie-denken | A11.3 | vaardigheid / n.v.t. |
| 35 | P1.3 Dynamiek en evenwicht | P1.3 specificatie 4 | beargumenteren / (Be)argumenteren |
| 36 | P1.3 Dynamiek en evenwicht | P1.3 specificatie 4 | beargumenteren / (Be)argumenteren |
| 37 | A8 Natuurwetenschappelijk instrumentarium | A8.7 | vaardigheid / n.v.t. |
| 38 | P4.3 Selectie | P4.3 specificatie 1 | verklaren / uitleggen |
| 39 | O2.2 Hormonale regulatie | O2.2 specificatie 3 | benoemen / beschrijven |
| 40 | O3.1 Afweer | O3.1 specificatie 3 | benoemen / beschrijven |
| 41 | O3.1 Afweer | O3.1 specificatie 1 | benoemen / beschrijven |
| 42 | A8 Natuurwetenschappelijk instrumentarium | A8.7 | vaardigheid / n.v.t. |

**Belangrijke inhoudelijke correcties en afbakeningen**

- **Q33:** geen geforceerde koppeling aan P4.2 of A13. De vraag toetst het ecologische voordeel van reeds aanwezige genetische variatie bij introductie in een nieuw gebied. P4.2.1 en A13.1 gaan over het ontstaan van genetische variatie door willekeurige mutatie; dat is niet wat hier wordt gevraagd. Er is geen rechtstreeks passende genummerde CE-specificatie. De oude globale P4.2-classificatie blijft niet als directe detailkoppeling staan.
- **Q34:** de eerdere koppeling aan O1.6 Transport is niet juist. Die specificatie gaat hier over de menselijke bloedsomloop en bloedbestanddelen. De vraag toetst de relatie tussen bouw en werking van hout- en bastvaten en hun transportfunctie in een plant; dat valt onder A11.3 Vorm-functie-denken.
- **Q35–36:** de eerdere koppeling van Q36 aan P3.2 Duurzame ontwikkeling is vervangen. Beide vragen staan in de context van een exoot en natuurbeheer en toetsen de invloed van menselijke beheermaatregelen op de zelfregulatie van ecosystemen: P1.3.4. Q35 toetst het terugkomen van planten uit zaden of wortelresten; Q36 de ecologische neveneffecten van schapenbegrazing.
- **Q37 en Q42:** A8 is alleen gekoppeld omdat het verwerken en interpreteren van tabel-/grafiekgegevens de feitelijke leerlinghandeling is. Het gaat dus niet om een automatische vaardigheidskoppeling alleen omdat een tabel of diagram in de opgave staat.
- **Q38–41:** de specifieke koppelingen volgen de feitelijk getoetste selectie-, hormonale-regulatie- en afweerinhoud. Het correctievoorschrift ondersteunt de koppelingen: Q38 selectievoordeel, Q39 adrenaline/noradrenaline, Q40 vorming van antistoffen bij specifieke afweer en Q41 de voorlopercellen van IgE-producerende cellen en eosinofiele granulocyten.

De twaalf centrale vraagrecords zijn bijgewerkt met de nieuwe specificatiereferentie, motivering, concreet bewijs en beheersingsmetadata. Elf vragen hebben een directe CE-koppeling; Q33 is bewust en gemotiveerd als `no_direct_match` vastgelegd. De afzonderlijke SLO-koppelingen vanaf 2029 zijn niet gewijzigd.

**Voortgang:** de centrale bronrubricering komt hiermee op **85 van 1.189** volledig op detailniveau beoordeelde vragen; **1.104** blijven open. Na herbouw van de oefendataset is de verwachte verdeling 85 `complete` en 1.104 `pending`; het aantal gemotiveerde `no_direct_match`-vragen wordt dan 3. De gepubliceerde dataset is in deze wijzigingsbranch nog niet herbouwd en blijft dus op de eerder gepubliceerde telling staan totdat de wijziging is samengevoegd en de publicatieworkflow opnieuw is uitgevoerd.

**Status:** de vervolgpositie uit deze eerdere aanvulling is inmiddels verwerkt in een latere handover-aanvulling.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2021 tijdvak 3, vragen 1–8

De eerste twee contextgroepen van havo 2021 tijdvak 3 zijn inhoudelijk herbeoordeeld met de originele CvTE-opgaven en het officiële correctievoorschrift: **“Huidcellen als visvoer” (Q1–4)** en **“Voedsel-allergieën” (Q5–8)**. De beoordeling is gebaseerd op de concrete leerlinghandeling en de scorecriteria; de grafieken en tabellen zijn niet automatisch als domein-A-vaardigheid gekoppeld.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 1 | P3.1 Voedselrelatie | P3.1 specificatie 2 | verklaren / toelichten |
| 2 | P1.3 Dynamiek en evenwicht | P1.3 specificatie 2 | verklaren / uitleggen |
| 3 | P4.4 Soortvorming | P4.4 specificatie 1 | verklaren / uitleggen |
| 4 | P4.3 Selectie | P4.3 specificatie 1 | verklaren / uitleggen |
| 5 | O3.1 Afweer | O3.1 specificatie 3 | benoemen / beschrijven |
| 6 | O3.1 Afweer | O3.1 specificatie 4 | benoemen / beschrijven |
| 7 | P4.3 Selectie | P4.3 specificatie 2 | benoemen / beschrijven |
| 8 | A8 Natuurwetenschappelijk instrumentarium | A8.7 | vaardigheid / n.v.t. |

**Inhoudelijke afbakening**

- **Q1:** het onderscheid tussen consumenten van de eerste en hogere orde is gekoppeld aan de relaties in een voedselketen (P3.1.2). De vis eet zowel algen als kreeftenlarven en kan bij voedselschaarste ook soortgenoten eten.
- **Q2:** de temperatuurtolerantie van Garra rufa en de kreeftjes toetst de rol van een abiotische factor bij de overleving van organismen (P1.3.2). De grafiek is hier een middel voor de biologische redenering; er is daarom geen automatische extra A8-koppeling toegevoegd. Correctievoorschrift: F (diagram R, curve 2 voor Garra rufa).
- **Q3:** het nieuwe-soortcriterium is reproductieve isolatie: geen voortplanting met de oorspronkelijke populatie of geen vruchtbare nakomelingen meer.
- **Q4:** alleen de natuurlijke-selectiestap is direct aan P4.3.1 gekoppeld. Het correctievoorschrift noemt daarnaast variatie in voedselgedrag/vertering en geografische scheiding. Die laatste is niet hetzelfde als de reproductieve isolatie van P4.4.1; de variatie wordt niet als ontstaan door willekeurige mutatie uitgewerkt zoals P4.2.1 verlangt. Daarom zijn P4.2.1 en P4.4.1 niet geforceerd als aanvullende koppelingen toegevoegd.
- **Q5:** het correctievoorschrift geeft B (alleen uitspraak 1). Bij specifieke afweer neemt het aantal specifiek reagerende witte bloedcellen toe; het lichaam maakt antistoffen, geen antigenen.
- **Q6:** het allergeen uit appel is een eiwit; dit is gekoppeld aan de reactie op lichaamsvreemde stoffen (O3.1.4).
- **Q7:** klassieke veredeling door kruising van Elstar en Priscilla, gevolgd door selectie van nakomelingen met de beste eigenschappen, is kunstmatige selectie (P4.3.2).
- **Q8:** de tabel laat zien dat de veroorzakers van primaire en secundaire allergieën tot hetzelfde rijk behoren (beide plantaardig of beide dierlijk). Dit vraagt het leggen van verbanden op basis van tabelgegevens (A8.7). Het is geen vraag over afstamming of een evolutionaire stamboom; P4.4.2 is daarom niet toegevoegd.

De acht centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale, bewijs uit opgaven en correctievoorschrift en het beheersingsniveau dat hoort bij het handelingswerkwoord in de syllabus. Alle acht hebben een directe koppeling; er is geen nieuwe `no_direct_match` toegevoegd. De afzonderlijke SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang:** 93 van de 1.189 vraagkoppelingen zijn nu op detailniveau herbeoordeeld; 1.096 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen. De herpublicatie na het samenvoegen van PR #171 en de publicatieworkflow voor deze nieuwe batch moeten de gegenereerde oefendataset en AI-bronbundels bijwerken; de bronrubricering is leidend, niet een handmatige aanpassing van de gegenereerde JSON.

De eerstvolgende contextgroep in dit examen is inmiddels verwerkt in de aanvulling hieronder. Deze detailherbeoordeling keurt AI-bronbundels niet automatisch goed.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2021 tijdvak 3, vragen 9–16

De derde contextgroep van havo 2021 tijdvak 3, **“Biologische wijn” (Q9–16)**, is inhoudelijk herbeoordeeld met de originele opgaven en het officiële correctievoorschrift.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 9 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 6 | benoemen / beschrijven |
| 10 | M2.2 Transport | M2.2 specificatie 1 | verklaren / uitleggen |
| 11 | P1.2 Kringloop | P1.2 specificaties 1 en 2 | benoemen / beschrijven |
| 12 | P3.1 Voedselrelatie | P3.1 specificatie 1 | benoemen / beschrijven |
| 13 | P1.2 Kringloop | P1.2 specificatie 3 | beargumenteren / (Be)argumenteren |
| 14 | P1.3 Dynamiek en evenwicht | P1.3 specificatie 2 | verklaren / uitleggen |
| 15 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 6 | benoemen / beschrijven |
| 16 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 10 | benoemen / beschrijven |

**Belangrijke inhoudelijke afbakening**

- **Q9:** de drie scorepunten beschrijven de keten zuurstof → aerobe dissimilatie → ATP → energie voor actief transport. De primaire koppeling is M2.3.6: bijdrage van aerobe dissimilatie aan de energievoorziening. Het actieve transport is de biologische toepassing van die energie, niet een afzonderlijke toets van de transportmechaniek.
- **Q10:** de vraag toetst wél rechtstreeks het onderscheid tussen actief en passief transport door membranen (M2.2.1): CO2 en water niet actief, nitraat wel actief.
- **Q11:** reducenten zetten organische stoffen uit mest en compost om in anorganische mineralen; planten nemen die mineralen op. Dit is een proces in en een beïnvloeder van de kringloop van elementen (P1.2.1 en P1.2.2).
- **Q12:** de symbiose tussen klaver en stikstofbindende bacteriën is een onderlinge relatie met uitwisseling van anorganische en organische stoffen (P3.1.1).
- **Q13:** het afvoeren van druiven bij de oogst verwijdert stikstof uit de wijngaard. Dit is de invloed van een menselijke maatregel op een elementkringloop (P1.2.3); het syllabusniveau is daarom beargumenteren, niet het examenwerkwoord “verklaar”.
- **Q14:** de snellere schimmelgroei op beschadigde druiven wordt verklaard vanuit vocht, de beschermende werking van de schil of voedingsstoffen in het vrijgekomen sap. Dit zijn omgevingsfactoren die de dynamiek van organismen beïnvloeden (P1.3.2).
- **Q15:** het correctievoorschrift wijst anaerobe dissimilatie door gistcellen aan als bron van de grote hoeveelheid CO2 (M2.3.6).
- **Q16:** de vraag naar temperatuur, licht en CO2-concentratie (met druk en zuurstofconcentratie als geaccepteerde alternatieven) betreft de condities waaronder het gistmetabolisme in de wijnbereiding wordt benut. Daarom is M2.3.10 de passende specifieke koppeling. De oude A16-classificatie is verwijderd: de vraag toetst niet hoe kennisontwikkeling plaatsvindt of wordt geanalyseerd.

De acht centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale, bewijs en syllabusbeheersingsniveau. Alle acht hebben een directe koppeling; er is geen nieuwe `no_direct_match` toegevoegd. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 101 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.088 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen. De herpublicatie van de gegenereerde oefendataset en AI-bronbundels volgt pas na samenvoeging en de volledige publicatievalidatie. Deze rubricering keurt AI-bronbundels niet automatisch goed.

**Status:** de vervolgpositie uit deze eerdere aanvulling is inmiddels verwerkt in een latere handover-aanvulling.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2021 tijdvak 3, vragen 17–22

De vierde contextgroep, **“Stamcellen als behandeling voor diabetes” (Q17–22)**, is inhoudelijk herbeoordeeld met de originele opgaven en het officiële correctievoorschrift.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 17 | O2.1 Homeostase | O2.1 specificatie 1 | benoemen / beschrijven |
| 18 | O1.5 Uitscheiding | O1.5 specificatie 1 | benoemen / beschrijven |
| 19 | O3.1 Afweer | O3.1 specificatie 4 | benoemen / beschrijven |
| 20 | M3.2 Celdifferentiatie | M3.2 specificatie 4 | benoemen / beschrijven |
| 21 | O2.2 Hormonale regulatie | O2.2 specificatie 2 | benoemen / beschrijven |
| 22 | O2.2 Hormonale regulatie | O2.2 specificatie 3 | benoemen / beschrijven |

**Aanvullende rechtstreekse koppelingen:** Q18 heeft daarnaast M2.2.1 (actief transport van glucose door membranen); Q21 heeft daarnaast O1.6.1 (aanvoer van glucose-rijk bloed vanuit de darmen naar de lever). Dit zijn afzonderlijk beoordeelde onderdelen van de vragen en niet alleen contextverwijzingen.

**Inhoudelijke afbakening**

- **Q17:** een hogere osmotische waarde van de voorurine vermindert de terugresorptie van water, waardoor meer urine ontstaat. Dit is de bijdrage van de nieren aan de homeostase (O2.1.1).
- **Q18:** de gekronkelde nierbuis (P) en het haarvat (Q) zijn onderdelen van het nefron; model 3 geeft de situatie bij Sarah weer. De modelkeuze toetst daarnaast rechtstreeks actief membraantransport (M2.2.1).
- **Q19:** bij diabetes type 1 herkennen T-lymfocyten eiwitten op de insulineproducerende cellen als niet-lichaamseigen. Dit is een afweerreactie op lichaamseigen cellen (O3.1.4).
- **Q20:** stamcellen zijn geschikt omdat ze zich kunnen delen en kunnen uitgroeien tot verschillende celtypen; dit valt onder eigenschappen van stamcellen (M3.2.4).
- **Q21:** de lever ontvangt glucose-rijk bloed uit de darmen en reageert op insuline door glucose op te slaan. De eerste reden is aanvullend als bloedsomloopfunctie gekoppeld; de tweede is de doelorgaanrespons op een hormoon (O2.2.2).
- **Q22:** het correctievoorschrift geeft D: insuline werd toegediend en de bloedglucoseconcentratie werd laag. Dit toetst de werking van een specifiek hormoon (O2.2.3).

De zes centrale records zijn bijgewerkt met specifieke syllabusverwijzingen, rationale en correctievoorschriftbewijs. Alle zes hebben een directe koppeling; de afzonderlijke SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 107 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.082 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen. De gegenereerde oefendataset en AI-bronbundels worden na samenvoeging opnieuw opgebouwd en gevalideerd; deze rubricering keurt AI-bronbundels niet automatisch goed.

De koraalrifgroep is vastgelegd in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2021 tijdvak 3, vragen 23–26

De vijfde contextgroep, **“Koraalriffen” (Q23–26)**, is inhoudelijk herbeoordeeld met de originele opgaven en het officiële correctievoorschrift.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 23 | P3.1 Voedselrelatie | P3.1 specificatie 1 | benoemen / beschrijven |
| 24 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 4 | benoemen / beschrijven |
| 25 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 4 | benoemen / beschrijven |
| 26 | P1.3 Dynamiek en evenwicht | P1.3 specificatie 2 | verklaren / uitleggen |

**Inhoudelijke afbakening**

- **Q23:** de relatie tussen koraalpoliepen en zoöxanthellen is mutualisme: de algen leveren organische stoffen aan de poliep en gebruiken afvalproducten van de poliep. Dit is een voedselrelatie tussen organismen (P3.1.1).
- **Q24:** de zoöxanthellen nemen koolstofdioxide en water op uit het cytoplasma van de poliep; glucose en chlorofyl niet. De vraag toetst de grondstoffen voor fotosynthese (M2.3.4).
- **Q25:** de voortgezette assimilatie door de zoöxanthellen neemt CO2 op en draagt daarmee bij aan een daling van de atmosferische CO2-concentratie. Dit is fotosynthese (M2.3.4), niet een generieke grafiek- of informatievaardigheid.
- **Q26:** verschillende soorten zoöxanthellen hebben verschillende temperatuurtoleranties. De grotere kans dat ten minste één soort bij hogere zeewatertemperatuur blijft functioneren, ondersteunt de overleving van de poliep. Dit toetst de rol van biotische en abiotische factoren bij ecosysteemdynamiek (P1.3.2); er wordt geen mutatie- of selectiemechanisme gevraagd.

De vier centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale, bewijs uit opgaven en correctievoorschrift en het syllabusbeheersingsniveau. Alle vier hebben een directe koppeling; de afzonderlijke SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 111 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.078 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen. De gegenereerde oefendataset en AI-bronbundels worden na samenvoeging opnieuw opgebouwd en gevalideerd; rubricering keurt AI-bronbundels niet automatisch goed.

De volgende contextgroep is vastgelegd in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2021 tijdvak 3, vragen 27–30

De zesde contextgroep, **“Dubbele bypass” (Q27–30)**, is inhoudelijk herbeoordeeld met de originele opgaven en het officiële correctievoorschrift.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 27 | O1.6 Transport | O1.6 specificatie 1 | benoemen / beschrijven |
| 28 | O3.1 Afweer | O3.1 specificatie 4 | benoemen / beschrijven |
| 29 | O1.6 Transport | O1.6 specificatie 2 | benoemen / herkennen |
| 30 | O1.6 Transport | O1.6 specificatie 1 | benoemen / beschrijven |

**Inhoudelijke afbakening**

- **Q27:** de kandidaat identificeert de vernauwde kransslagaders (P en R) en de stroomrichtingen (1 en 3) in de bypasses. Dit toetst de anatomische bouw en functie van de bloedsomloop (O1.6.1).
- **Q28:** een eigen bloedvat leidt minder snel tot een afweer- of afstotingsreactie dan een donorvat. Dit is de reactie op lichaamseigen en lichaamsvreemde cellen (O3.1.4).
- **Q29:** slagaders kunnen een hoge bloeddruk weerstaan. De vraag toetst de relatie tussen de bouw en functie van slagaders (O1.6.2).
- **Q30:** de ligging van het hart achter het borstbeen en tussen de longen verklaart waarom het bij een operatie moeilijker bereikbaar is. Dit is anatomische kennis over de bouw van de bloedsomloop (O1.6.1).

De vier centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en bewijs uit het correctievoorschrift. Alle vier hebben een directe koppeling; de afzonderlijke SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 115 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.074 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen. De gegenereerde oefendataset en AI-bronbundels worden na samenvoeging opnieuw opgebouwd en gevalideerd; rubricering keurt AI-bronbundels niet automatisch goed.

**Status:** de vervolgpositie uit deze eerdere aanvulling is inmiddels verwerkt in een latere handover-aanvulling.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2021 tijdvak 3, vragen 31–34

De zevende contextgroep, **“Kwieker ouder door genmutatie” (Q31–34)**, is inhoudelijk herbeoordeeld met de originele opgaven en het officiële correctievoorschrift.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 31 | O2.3 Neurale regulatie | O2.3 specificatie 1 | benoemen / beschrijven |
| 32 | M7.1 Erfelijke eigenschap | M7.1 specificatie 1 | verklaren / toelichten |
| 33 | M3.1 Genexpressie | M3.1 specificatie 1 | benoemen / benoemen |
| 34 | A5 Onderzoeken | A5.8 | vaardigheid / n.v.t. |

**Inhoudelijke afbakening**

- **Q31:** de eerste Alzheimer-symptomen (geheugenproblemen) worden gekoppeld aan schakelzenuwcellen in de grote hersenen. Dit toetst de bouw en werking van het zenuwstelsel (O2.3.1).
- **Q32:** alleen homozygoten voor allel 2 vertonen het gunstige effect; het allel werkt dus recessief. Dit toetst de relatie tussen genotype en fenotype (M7.1.1), niet de berekening van kansen uit een kruisingsschema (M7.1.4).
- **Q33:** de vraag vraagt welke mRNA-nucleotideverandering leidt tot de vervanging van isoleucine door valine. Dit toetst de relatie DNA–RNA–eiwit (M3.1.1); de algemene vermelding van een puntmutatie is niet voldoende reden om een tweede, bredere mutatiekoppeling toe te voegen.
- **Q34:** de klinische onderzoeksgegevens laten zien dat torcetrapib de bloeddruk ongunstig verhoogt, terwijl de LDL/HDL-verhouding wel gunstiger wordt. Alleen de bijwerking verklaart het stoppen. Dit is een conclusie uit onderzoeksresultaten (A5.8); de vraag vraagt niet om een zelfstandig normatief oordeel.

De vier centrale records zijn bijgewerkt met specifieke syllabusverwijzingen, rationale en correctievoorschriftbewijs. Alle vier hebben een directe koppeling; de afzonderlijke SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 119 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.070 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen. De gegenereerde oefendataset en AI-bronbundels worden na samenvoeging opnieuw opgebouwd en gevalideerd; rubricering keurt AI-bronbundels niet automatisch goed.

De methaancontext is inmiddels volledig verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2021 tijdvak 3, vragen 35–38

De achtste contextgroep, **“Methaan uit koeienwinden: broeikaseffect of duurzame energie?” (Q35–38)**, is inhoudelijk herbeoordeeld met de originele opgaven en het officiële correctievoorschrift.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 35 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 8 | benoemen / beschrijven |
| 36 | M2.1 Homeostase | M2.1 specificatie 1 | benoemen / benoemen |
| 37 | P1.2 Kringloop | P1.2 specificatie 3 | beargumenteren / (Be)argumenteren |
| 38 | P3.2 Duurzame ontwikkeling | P3.2 specificatie 3 | verklaren / uitleggen |

**Inhoudelijke afbakening**

- **Q35:** cellulase is een eiwit dat als enzym cellulose afbreekt. De vraag vraagt naar de chemische aard van het enzym; de relevante CE-koppeling is de rol en werking van enzymen bij de stofwisseling (M2.3.8).
- **Q36:** het onderscheidende kenmerk van bacteriën is de afwezigheid van een kernmembraan (M2.1.1). Een celmembraan of celwand is niet onderscheidend.
- **Q37:** methaan uit koeienmagen bevat koolstof die recent uit de atmosfeer is vastgelegd; fossiel aardgas brengt koolstof terug die miljoenen jaren opgeslagen was. Het opvangen en verbranden van methaan kan daarom de uitstoot van een sterker broeikasgas voorkomen en beïnvloedt de koolstofkringloop (P1.2.3).
- **Q38:** een hogere voerefficiëntie kan de benodigde hoeveelheid veevoer verminderen en daarmee landgebruik, bestrijdingsmiddelen, transportuitstoot of mestproductie terugdringen. Dit is duurzame ontwikkeling bij voedselproductie (P3.2.3).

De vier centrale records zijn bijgewerkt met specifieke syllabusverwijzingen, rationale en correctievoorschriftbewijs. Alle vier hebben een directe koppeling; de afzonderlijke SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 123 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.066 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen. De gegenereerde oefendataset en AI-bronbundels worden na samenvoeging opnieuw opgebouwd en gevalideerd; rubricering keurt AI-bronbundels niet automatisch goed.

**Status:** de vervolgpositie uit deze eerdere aanvulling is inmiddels verwerkt in een latere handover-aanvulling.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2021 tijdvak 3, vragen 39–43

De negende en laatste contextgroep, **“Zon en hitte” (Q39–43)**, is inhoudelijk herbeoordeeld met de originele opgaven en het officiële correctievoorschrift.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 39 | O2.3 Neurale regulatie | O2.3 specificatie 3 | verklaren / toelichten |
| 40 | M7.1 Erfelijke eigenschap | M7.1 specificatie 1 | verklaren / toelichten |
| 41 | A8 Natuurwetenschappelijk instrumentarium | A8.6 (domein-A-verwijzing: A8) | vaardigheid / n.v.t. |
| 42 | O2.1 Homeostase | O2.1 specificatie 1 | benoemen / beschrijven |
| 43 | O2.2 Hormonale regulatie | O2.2 specificatie 1 | verklaren / uitleggen |

**Inhoudelijke afbakening**

- **Q39:** zonder UV-filter worden de pupillen achter de zonnebril wijder en knijpen de oogleden minder samen. Daardoor valt meer UV op het netvlies en kunnen staafjes en kegeltjes beschadigen. De pupilreflex is de regelreactie van het zenuwstelsel (O2.3.3).
- **Q40:** bij huidtype 3 tegenover huidtype 2 zijn volgens het correctievoorschrift zowel genotype als fenotype verschillend (M7.1.1).
- **Q41:** de maximale onbeschermde blootstellingsduur voor Julia is 100 minuten bij zonkracht 1, gedeeld door zonkracht 10 en vermenigvuldigd met factor 30: **300 minuten**. Dit is een verhoudingsberekening (A8.6).
- **Q42:** bij een ijskoude douche vernauwen de bloedvaatjes in de huid, waardoor de warmteafgifte vermindert. Het correctievoorschrift geeft A. De rol van de huid in de temperatuurhomeostase is O2.1.1.
- **Q43:** de correcte terugkoppelingstekens in de waterbalansregeling zijn **1 + (stimulerend), 2 − (verlagend), 3 − (remmend)**. De vraag toetst de hormonale regelkring met ADH (O2.2.1).

De vijf centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. Alle vijf hebben een directe koppeling; de afzonderlijke SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 128 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.061 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen. Daarmee zijn alle **43 vragen van havo 2021 tijdvak 3** op detailniveau herbeoordeeld. De gegenereerde oefendataset en AI-bronbundels worden na samenvoeging opnieuw opgebouwd en gevalideerd; rubricering keurt AI-bronbundels niet automatisch goed.

**Vervolg:** havo 2021 tijdvak 3 is afgerond. Havo 2022 tijdvak 1 Q1–2 is verwerkt in de aanvulling hieronder; ga na samenvoeging van de bijbehorende PR verder met Q3–4 in een afzonderlijke batch van twee vragen.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 1–2

Eerste kleine batch van havo 2022 tijdvak 1: **“Alg doet oliepalm na” (Q1–2)**. De originele opgaven, context en officiële correctievoorschriftfragmenten zijn gecontroleerd.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 1 | P3.2 Duurzame ontwikkeling | P3.2 specificatie 3 | verklaren / uitleggen |
| 2 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 5 | benoemen / beschrijven |

**Inhoudelijke afbakening**

- **Q1:** het antwoord moet een milieuvoordeel van Nederlandse algenolie ten opzichte van palmolie uit Zuidoost-Azië noemen, anders dan het verlies van leefgebied. Het correctievoorschrift accepteert onder meer minder bestrijdingsmiddelen, minder CO2-uitstoot bij verwerking, behoud van bos als CO2-opslag of minder transportenergie. Dit is duurzame ontwikkeling bij voedselproductie (P3.2.3).
- **Q2:** de alg bouwt vetzuren op uit monosachariden door voortgezette assimilatie. Het correctievoorschrift geeft D. Dit is de vorming van organische bouwstoffen/reservestoffen door assimilatie (M2.3.5).

De twee centrale records zijn bijgewerkt met de exacte specificatie, rationale, bewijs en syllabusbeheersingsniveau. Beide hebben een directe koppeling; de SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 130 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.059 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

**Vervolg:** ga verder met havo 2022 tijdvak 1, **vragen 3–4**, opnieuw als afzonderlijke kleine batch.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 3–4

Tweede kleine batch van havo 2022 tijdvak 1, binnen de context **“Alg doet oliepalm na”**. De originele opgaven en het officiële correctievoorschrift zijn gecontroleerd.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 3 | M2.1 Homeostase | M2.1 specificatie 3 | benoemen / benoemen |
| 4 | M2.2 Transport | M2.2 specificatie 2 | verklaren / toelichten |

**Inhoudelijke afbakening**

- **Q3:** het onderscheidende kenmerk is het ontbreken van een celwand bij dierlijke cellen; schimmelcellen hebben wel een celwand. Dit is een structureel onderdeel van eukaryote cellen (M2.1.3). De vraag gaat niet over kenmerken van bacteriën.
- **Q4:** de zoute kweekvloeistof is hypertoon ten opzichte van de algencellen; water verplaatst zich naar buiten en de cellen krimpen. De vraag toetst de relatie tussen de osmotische waarde binnen en buiten de cel (M2.2.2). Er is geen extra koppeling aan M2.2.3 toegevoegd, omdat de vraag niet over celstevigheid of turgor gaat.

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. Bij de schema-controle is het handelingswerkwoord van Q4 expliciet op het juiste niveau gezet: `toelichten` valt in de syllabusindeling onder **verklaren**, niet onder benoemen. Beide vragen hebben een directe koppeling; de SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 132 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.057 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q5–6-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 5–6

Derde kleine batch van havo 2022 tijdvak 1: Q5–6 in de context van de algenkweek in een bioreactor. De originele opgaven, grafiek en officiële correctievoorschriftfragmenten zijn gecontroleerd.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 5 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 10 | benoemen / beschrijven |
| 6 | P1.3 Dynamiek en evenwicht | P1.3 specificatie 2 | verklaren / uitleggen |
| 6 aanvullend | A5 Onderzoeken | A5.8 | vaardigheid / n.v.t. |

**Inhoudelijke afbakening**

- **Q5:** de eencellige alg wordt zonder licht in een bioreactor gekweekt met glucose als organische voedingsbron. Het correctievoorschrift geeft C: alleen een heterotrofe levenswijze. Dit is een voorbeeld van het inzetten van het metabolisme van een micro-organisme in de biotechnologie (M2.3.10), niet alleen een algemene vraag over assimilatie.
- **Q6:** nitraat is de beperkende factor. De grafiek laat zien dat de nitraatconcentratie rond dag 4 nul bereikt en de populatiedichtheid vanaf dat moment stabiliseert, terwijl glucose nog aanwezig blijft. Dit past bij de rol van een abiotische factor in de populatiedynamiek (P1.3.2).
- **Q6 aanvullend:** het tweede scoreonderdeel vraagt expliciet uit welk grafiekgegeven de conclusie volgt. Dat is zelfstandig het trekken van een conclusie uit onderzoeksgegevens (A5.8). De aanvullende A5-koppeling is daarom beperkt tot dit afzonderlijke deel van de vraag.

De twee centrale records zijn bijgewerkt met exacte specificaties, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 134 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.055 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q7–8-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 7–8

Vierde kleine batch van havo 2022 tijdvak 1: Q7–8 in de context van de algenkweek in een bioreactor. De originele opgaven en het officiële correctievoorschrift zijn gecontroleerd.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 7 | M2.3 Assimilatie en dissimilatie | M2.3 specificatie 5 | benoemen / beschrijven |
| 8 | M8.1 DNA | M8.1 specificatie 2 | verklaren / toelichten |

**Inhoudelijke afbakening**

- **Q7:** vetzuren bevatten minder stikstof dan aminozuren; bij een hoge C/N-verhouding ontstaan meer vetzuren. Relatief weinig stikstof is beschikbaar voor de vorming van stikstofhoudende organische stoffen, waardoor de alg meer vetzuren kan produceren. Dit gaat over de vorming van organische bouwstoffen en reservestoffen door assimilatie (M2.3.5).
- **Q8:** de genen die zouttolerantie veroorzaken bij N. oleoabundans worden in het genoom van S. obliquus ingebracht. Dit benut dat dezelfde genetische informatie in verschillende organismen kan voorkomen (M8.1.2). M7.1.5 is niet toegevoegd: de vraag vraagt niet om biologische of ethische argumenten over ingrijpen in erfelijkheid, maar om de concrete genetische aanpak.

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 136 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.053 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q9–10-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 9–10

Vijfde kleine batch van havo 2022 tijdvak 1: Q9–10 in de context **“BerkelBike”**. De originele opgaven, context en officiële correctievoorschriftfragmenten zijn gecontroleerd.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 9 | O2.3 Neurale regulatie | O2.3 specificatie 3 | verklaren / toelichten |
| 10 | O2.3 Neurale regulatie | O2.3 specificatie 1 | benoemen / beschrijven |

**Inhoudelijke afbakening**

- **Q9:** de kniepeesreflex verloopt via een reflexboog in het ruggenmerg en heeft geen verbinding met de hersenen nodig. De vraag toetst hoe een regelkring in het zenuwstelsel werkt (O2.3.3).
- **Q10:** de elektrodes moeten motorische zenuwcellen van het animale zenuwstelsel activeren om de beenspieren aan te sturen. Dit toetst de bouw en werking van het zenuwstelsel (O2.3.1).

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 138 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.051 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q11–12-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 11–12

Zesde kleine batch van havo 2022 tijdvak 1: Q11–12 in de context **“BerkelBike”** en herstel van zenuwweefsel.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 11 | M3.2 Celdifferentiatie | M3.2 specificatie 4 | benoemen / beschrijven |
| 12 | M3.2 Celdifferentiatie | M3.2 specificatie 3 | benoemen / beschrijven |

**Inhoudelijke afbakening**

- **Q11:** ongedifferentieerde cellen die kunnen uitgroeien tot gespecialiseerde zenuwcellen zijn stamcellen. De vraag sluit aan bij de eigenschappen van stamcellen (M3.2.4).
- **Q12:** zenuwcellen verschillen van ongedifferentieerde cellen door een ander patroon van genexpressie. Celdifferentiatie ontstaat door expressie van specifieke genen (M3.2.3). Er is geen aparte koppeling aan M3.1 toegevoegd, omdat de vraag niet zelfstandig de algemene relatie DNA–RNA–eiwit toetst.

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 140 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.049 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q13–14-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 13–14

Zevende kleine batch van havo 2022 tijdvak 1: Q13 uit **“BerkelBike”** en Q14 uit de nieuwe context **“Aantrekkingskracht van Portugese zonnedauw”**. De originele opgaven en officiële correctievoorschriften zijn gecontroleerd.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 13 | O2.3 Neurale regulatie | O2.3 specificatie 1 | benoemen / beschrijven |
| 14 | A11 Vorm-functie-denken | A11 | vaardigheid / n.v.t. |

**Inhoudelijke afbakening**

- **Q13:** de groeistimulerende eiwitten worden geproduceerd door cellen van Schwann, die bij het perifere zenuwstelsel horen. Dit toetst de bouw en werking van het zenuwstelsel (O2.3.1).
- **Q14:** aminozuren worden vanuit bladcellen naar andere delen van de plant vervoerd via bastvaten/zeefvaten. De vraag geeft de transportfunctie en vraagt de bijbehorende vaatstructuur; dat is vorm-functie-denken (A11). De eerdere globale O1.6-classificatie is niet passend, omdat O1.6 in de havo-CE-syllabus de menselijke bloedsomloop en bloedvaten behandelt, niet het transport in planten.

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 142 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.047 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q15–16-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 15–16

Achtste kleine batch van havo 2022 tijdvak 1: Q15–16 in de context **“Aantrekkingskracht van Portugese zonnedauw”**. De tabel, opgaven en officiële correctievoorschriften zijn gecontroleerd.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 15 | A8 Natuurwetenschappelijk instrumentarium | A8 | vaardigheid / n.v.t. |
| 16 | P3.1 Voedselrelatie | P3.1 specificatie 1 | benoemen / beschrijven |

**Inhoudelijke afbakening**

- **Q15:** de leerling bepaalt uit tabel 1 de aantallen a, b en c en berekent de similariteit met de gegeven formule. Het correctievoorschrift geeft a = 3, b = 9, c = 15 en 3 / (3 + 9 + 15) = 0,11. Dit toetst A8: gegevens uit tabellen halen, verhoudingen berekenen en verbanden leggen op basis van tabelgegevens (A8.1, A8.6 en A8.7). De berekening is als één samenhangende vaardigheidskoppeling opgeslagen.
- **Q16:** de zonnedauw vangt insecten die ook als bestuiver kunnen optreden. Daardoor neemt de kans op bestuiving, bevruchting en voortplanting af. Dit is een gevolg van de interactie tussen organismen en past bij P3.1.1.

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 144 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.045 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q17–18-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 17–18

Negende kleine batch van havo 2022 tijdvak 1: Q17 uit **“Aantrekkingskracht van Portugese zonnedauw”** en Q18 uit **“Okselfris”**. De originele opgaven, context en officiële correctievoorschriften zijn gecontroleerd.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 17 | P1.3 Dynamiek en evenwicht | P1.3 specificatie 2 | verklaren / uitleggen |
| 18 | A5 Onderzoeken | A5.9 | vaardigheid / n.v.t. |

**Inhoudelijke afbakening**

- **Q17:** een geïntroduceerde Portugese zonnedauw kan inheemse planten wegconcurreren, bestuivers van inheemse planten wegvangen of een ziekte overdragen. Dit zijn gevolgen van biotische factoren voor populaties en ecosysteemdynamiek (P1.3.2).
- **Q18:** geur beoordelen via wattenschijfjes is meer valide omdat het panel dan de okselgeur beoordeelt zonder dat uiterlijk of andere lichaamsgeuren de uitkomst beïnvloeden. Dit is het evalueren van de validiteit van de onderzoeksuitvoering (A5.9).

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 146 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.043 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q19–20-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 19–20

Tiende kleine batch van havo 2022 tijdvak 1, in de context **“Okselfris”**. De opgaven, context en officiële correctievoorschriften zijn gecontroleerd.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 19 | P1.3 Dynamiek en evenwicht | P1.3 specificatie 3 | verklaren / uitleggen |
| 20 | A5 Onderzoeken | A5.5 en A5.6 | vaardigheid / n.v.t. |

**Inhoudelijke afbakening**

- **Q19:** het antibioticum doodt een deel van de al aanwezige bacteriën van de ontvanger. Daardoor ondervinden de getransplanteerde Corynebacterium-bacteriën minder concurrentie om ruimte en voedingsstoffen. Dit is competitie tussen populaties (P1.3.3), niet een generieke voedselrelatie.
- **Q20:** het experiment vraagt twee vergelijkbare groepen kledingstukken met Corynebacterium, wassen met en zonder wasmiddel bij verder gelijke omstandigheden, en de bacteriële aanwezigheid/activiteit vóór en na het wassen meten. Dit toetst een werkplan maken en meetgegevens verzamelen (A5.5 en A5.6).

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 148 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.041 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q21–22-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 21–22

Elfde kleine batch van havo 2022 tijdvak 1: Q21–22 in de context **“Obesitas en diabetes type 2”**.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 21 | A14 Systeemdenken | A14.2 | vaardigheid / n.v.t. |
| 22 | O2.1 Homeostase | O2.1 specificatie 1 | benoemen / beschrijven |

**Inhoudelijke afbakening**

- **Q21:** de volgorde van de veranderingen is 4 → 1 → 2 → 3: minder gevoelige insulinereceptoren (molecuulniveau), minder glucoseopname door cellen (celniveau), registratie van een hoge osmotische waarde door de hypothalamus (orgaanniveau) en meer drinken (organismeniveau). Dit toetst de invloed van onderliggende organisatieniveaus op hogere niveaus (A14.2).
- **Q22:** glucose in de voorurine verhoogt de osmotische waarde daarvan, waardoor minder water wordt teruggeresorbeerd en de urineproductie toeneemt. Dit is de rol van de nieren in de homeostase (O2.1.1).

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 150 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.039 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q23–24-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 23–24

Twaalfde kleine batch van havo 2022 tijdvak 1, in de context **“Obesitas en diabetes type 2”**.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 23 | O2.2 Hormonale regulatie | O2.2 specificatie 1 | verklaren / uitleggen |
| 24 | O2.2 Hormonale regulatie | O2.2 specificatie 2 | benoemen / beschrijven |

**Inhoudelijke afbakening**

- **Q23:** de uitspraak dat insulinetoediening de glucoseconcentratie verhoogt is onjuist; de uitspraak dat het dieet invloed heeft op de regulatie van de glucoseconcentratie is juist. Dit toetst de principes van hormonale regulatie (O2.2.1).
- **Q24:** na insuline-injectie daalt de glucoseconcentratie bij normaal gevoede ratten, maar bij VRD-ratten nauwelijks. Dit toont verminderde gevoeligheid van doelcellen voor insuline, passend bij diabetes type 2 (O2.2.2).

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 152 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.037 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q25–26-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 25–26

Dertiende kleine batch van havo 2022 tijdvak 1, in de context **“Obesitas en diabetes type 2”**.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 25 | M3.1 Genexpressie | M3.1 specificatie 1 | benoemen / benoemen |
| 26 | M7.1 Erfelijke eigenschap | M7.1 specificatie 1 | verklaren / toelichten |

**Inhoudelijke afbakening**

- **Q25:** de gemeten organische stoffen zijn eiwitten. Eiwitten zijn producten van genexpressie; de vraag toetst de relatie DNA–RNA–eiwit (M3.1.1), niet de functies van eiwitten (M3.1.3).
- **Q26:** de verschillen tussen nakomelingen van vaderdieren met een vetrijk dieet en een normaal dieet worden volgens het correctievoorschrift veroorzaakt door een epigenetische verandering. De nauwste CE-specificatie is M7.1.1, waarin het fenotype wordt verbonden aan genotype en milieufactoren. De syllabus beschrijft epigenetische overerving niet als aparte specificatie; de koppeling aan M7.1.1 is daarom expliciet een inhoudelijke aansluiting op de invloed van de omgevingsfactor op het fenotype, geen claim dat het epigenetische mechanisme letterlijk in de specificatie staat.

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 154 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.035 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

De Q27–28-batch is verwerkt in de aanvulling hieronder.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2022 tijdvak 1, vragen 27–28

Veertiende kleine batch van havo 2022 tijdvak 1, in de context **“GloFish”**.

| Vraag | Primaire koppeling | Exacte syllabusverwijzing | Beheersingsniveau / handelingswerkwoord |
|---|---|---|---|
| 27 | A11 Vorm-functie-denken | A11 | vaardigheid / n.v.t. |
| 28 | M7.1 Erfelijke eigenschap | M7.1 specificatie 4 | verklaren / bepalen |

**Inhoudelijke afbakening**

- **Q27:** alleen uitspraak 3 is juist. De geringere dikte van huidweefsel ten opzichte van spierweefsel beïnvloedt hoe sterk het fluorescerende eiwit zichtbaar is. De vraag vraagt een redenering over de relatie tussen weefselbouw en de waarneembare functie; dit is A11 Vorm-functie-denken.
- **Q28:** om te testen of één kopie van het transgen voldoende is voor rode fluorescentie, wordt een homozygote rode transgene vis gekruist met een niet-transgene grijze vis. Als de hypothese klopt, zijn alle nakomelingen rood. Dit toetst de voorspelling van fenotypen bij een monohybride kruising (M7.1.4).

De twee centrale records zijn bijgewerkt met de specifieke syllabusverwijzing, rationale en correctievoorschriftbewijs. De SLO-koppelingen vanaf 2029 zijn ongewijzigd.

**Centrale voortgang op deze branch:** 156 van de 1.189 vraagkoppelingen zijn op detailniveau herbeoordeeld; 1.033 blijven open. Er zijn 3 gemotiveerde `no_direct_match`-beslissingen.

**Vervolg:** ga verder met havo 2022 tijdvak 1, **vragen 29–30**, als afzonderlijke batch van twee vragen.

## Reconciliatie detailrubricering en hervatbare batches — 24 december 2026

De vorige aanvulling in dit document eindigt bij 156 detailherbeoordeelde vragen. Dat is niet langer de actuele stand op `main`. Het centrale, actuele bronbestand `scripts/exam-programme-rubricering.json` is leidend:

- **158/1.189** vragen zijn op detailniveau herbeoordeeld volgens de CvTE-syllabi biologie havo/vwo 2028 versie 2.
- **1.031/1.189** vragen wachten nog op detailherbeoordeling.
- Havo: **158 beoordeeld, 472 open**. Vwo: **0 beoordeeld, 559 open**.
- De centrale lijst omvat inmiddels ook havo 2022 tijdvak 1 Q29 en Q30. De gedetailleerde records, niet de laatste kop in deze handover, bepalen de telling.
- Open PR's met latere batches zijn niet meegeteld. Controleer hun actuele diff, bronfingerprints en tests voordat zij worden samengevoegd; gebruik geen verwachte aantallen uit oudere PR-beschrijvingen als actuele main-status.

De afzonderlijke AI-bronbundels blijven een andere vrijgavestap: het manifest op `main` bevat 1.189 complete bundels, maar 1.189 staan nog op `pending`; 0 zijn formeel goedgekeurd of beschikbaar. Een syllabusdetailreview maakt geen AI-bronbundel goedgekeurd.

Voor het hervatten van inhoudelijke batches is de lokale, read-only planner toegevoegd in draft-PR [#179](https://github.com/aadpors/biologie-in-ontwikkeling/pull/179). Deze controleert vraag-ID's, sourceFingerprints en volledige bundelhashes, houdt gedeelde contextgroepen bijeen en schrijft alleen kandidaatbatchbestanden. Zie `docs/resumable-ai-review-batches.md`. De PR is nog niet samengevoegd; gebruik de planner pas na het ophalen van de gemergde code.

De validatiejob van run [#51652358131](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51652358131) is geslaagd, inclusief de nieuwe integratietest die op de echte repositorydata een syllabusbatch van 8 en een BiNaS-batch van 7 vragen kon samenstellen. De overige PR-browsercontroles liepen bij deze handoverupdate nog.

## Automatische reviewroute — audit en vervolg (24 december 2026)

PR #179 is nog draft en niet gemerged. De branch bevat inmiddels de hervatbare fingerprintplanner en de aparte Cloudflare Workers AI-reviewworkflow. De actuele branchhead moet steeds opnieuw worden opgehaald; laatste gecontroleerde SHA na deze handoveraanvulling: 3606b8241291a426a8460ac1cca87e65423afb71.

Belangrijke auditbevindingen en aanpassingen:
- De afbeeldingscontrole laat tekstuele vragen zonder afbeeldingen toe. Voor vragen met afbeeldingen zijn alleen raw.githubusercontent.com-URL's met een onveranderlijke 40-tekens Git-commitref toegestaan; branch-URL's zoals main worden geweigerd. Elk beeld moet bovendien een SHA-256-metadatawaarde hebben. Ontbrekend of niet-toegankelijk beeldbewijs leidt tot control_required.
- De syllabus- en BiNaS-validators eisen nu expliciet een lege uncertainties-lijst. Elke gemelde onzekerheid of ontbrekende lijst blokkeert automatische verificatie.
- De onafhankelijke reviewer moet naast pass en een lege issues-lijst een inhoudelijke rationale van minimaal 20 tekens teruggeven. De syllabusvalidator eist ook substantiële rationale en bewijs; de BiNaS-validator eist voldoende onderbouwing van tabelkeuzes en twee inhoudelijk bruikbare hintstappen.
- De workflow schrijft na activering alleen naar de reviewregisters en het interne verbruiks-/auditregister. Bij inhoudelijke rubricering of hintwijziging wordt de oefenmodule opnieuw gepubliceerd; bij alleen statusmetadata wordt de interne wachtrij hervat.
- De workflow is nog niet geactiveerd voor examendata. In een eerdere voorbereidende controle is één minimale synthetische modelaanroep van 11 tokens uitgevoerd; geen examendata, BiNaS-inhoud, afbeeldingen of leerlinggegevens zijn verstuurd. De huidige PR-wijzigingen hebben geen modelaanroepen, deployments of R2-acties uitgevoerd. Workers Free blijft de harde kostenrandvoorwaarde; de interne 7.000-neuronreserve is slechts een marge.
- De volledige BiNaS-PDF blijft privé en wordt niet naar GitHub of Cloudflare gekopieerd. Nieuwe tabelkoppelingen blijven kandidaten zolang de exacte pagina niet afzonderlijk is gecontroleerd.

CI:
- Op de eerdere head 524c94b62bba39f19bc0213da0d822de82fd767e slaagde de publish-validatie-run 51664981356.
- Op head 0208507ffa826c8e92d02613ae92def0abc733c2 waren nieuwe tekst-only tests toegevoegd; de uitgebreide browser-/publishchecks zijn gestart maar moeten voor de uiteindelijke branchhead opnieuw worden gecontroleerd.
- De latere codeaanpassingen voegen nu ook de Cloudflare-reviewunit-tests toe aan de reguliere Validate website-job. De actuele tests op de laatste branchhead moeten nog volledig slagen voordat PR #179 wordt vrijgegeven of gemerged.

De automatische verwerking blijft standaard fail-closed totdat de feature-variabele, Workers-Free-bevestiging, account-ID en uitsluitend voor Workers AI gescopeerde token zijn ingesteld. De gebruiker hoeft geen batches te selecteren of aan te leveren.


Aanvullende auditstappen (24 december 2026):
- De CI-validatie voert nu ook `node --check` uit op de Cloudflare-reviewrunner en apply-script, plus de tests voor de Cloudflare-validators en usage accounting. De eerdere versie testte de batchplanner wel, maar niet alle nieuwe modelreviewhelpers.
- Ontbrekende of ongeldige Cloudflare token-usage metadata wordt nu fail-closed behandeld als tijdelijke fout; de runner mag geen nulverbruik aannemen en vervolgens verdergaan.
- De afbeeldingscontrole weigert veranderlijke branch-URL's, ook wanneer ze naar de eigen repository wijzen. Alleen onveranderlijke commit-URL's met SHA-256-metadata zijn toegestaan.
- Minimumlengtes zijn aangescherpt voor syllabusbewijs, BiNaS-tabelmotivering en hintstappen.
- De Cloudflare-documentatie is gecorrigeerd: de gebruiker heeft Workers Free bevestigd; de connector kan billing niet onafhankelijk uitlezen. Er was eerder één minimale synthetische 11-token modelaanroep, maar geen examendata of BiNaS-inhoud is daarmee verstuurd.
- De nieuwste volledige Validate website-run voor de uiteindelijke branchhead is nog niet afgerond. Een eerdere browser-practical-run bleef lang bezig met het renderen van CV-fragmenten; beoordeel de nieuwe run op zijn eigen SHA en status.


## Apply-time validatie en actuele CI — 24 december 2026

De Cloudflare-toepasstap is in PR #179 verder fail-closed gemaakt (actuele gecontroleerde branchhead: `fcdb886452c19cd670797ec37b7772b70f01cb93`). Naast de runner-validatie controleert de toepasstap opnieuw de exacte modellen, het reviewdoel, de tijdstempel, de vraag-ID, de sourceFingerprint, de actuele SHA-256 van het bronbundelbestand, de primaire inhoud via dezelfde deterministische syllabus-/BiNaS-validator en een afzonderlijke reviewerattestatie. Lane-statussen die niet bij de primaire uitvoer passen en onbekende statussen worden geweigerd.

De syntaxfout in de neuronreserveringstest is hersteld in commit `93e3902ec343ddbdaa2e27caac25675eabf4cb0f`. De daaropvolgende PR-validatierun `51671936978` is gestart op de latere head `fcdb886452c19cd670797ec37b7772b70f01cb93`; bij deze handoverupdate staat de job nog op `in_progress`, zonder afgeronde conclusie. De PR blijft draft en is niet gemerged.

De automatische reviewworkflow draait niet op de PR-branch: de `workflow_run`-trigger is beperkt tot succesvolle publicatieruns op `main` of `data/examenverwerker-sync`; geplande en handmatige runs checken `main` uit. De publicatieworkflow sluit de commit/push-stap expliciet uit voor `pull_request`. Er is dus geen examendataset door deze PR-run naar `main` gepubliceerd.

Geen AI-modelaanroepen, R2-acties, Worker-deployments of betaalde resources zijn uitgevoerd. Qwen-Free-toegang blijft onbevestigd; de AI-gates blijven dicht.


## Aanvullende Cloudflare-audit — 24 december 2026

PR [#179](https://github.com/aadpors/biologie-in-ontwikkeling/pull/179) blijft open en draft; niets is naar `main` gemerged. De nieuwste wijzigingen in deze audit voegen drie extra waarborgen toe:

- De uitvoerder pinnt gegenereerde correctievoorschriftbeelden uit een content-hash-URL op `main` aan de exacte repositorycommit die hij heeft uitgecheckt. Voor iedere afbeelding worden de feitelijke bytes vóór de AI-call gecontroleerd op SHA-256, grootte en MIME-type. Gedeelde contextbeelden worden binnen een batch slechts eenmaal opgehaald.
- De toepasstap accepteert machine-resultaten met afbeeldingen alleen als de image-integriteitscontrole is vastgelegd. Het reviewbestand moet bovendien afkomstig zijn van exact dezelfde Git-commit als de checkout waarin de toepasstap draait.
- Nieuwe regressietests controleren commit-pinning, image-hashes, tijdelijke downloadfouten, cachehergebruik, metadata-conflicten en het weigeren van reviewbestanden uit een andere repositorycommit.

Op head `a962d72fd3e19ce5e7fb11335d0c486c39ba01ab` was de reguliere `validate`-job geslaagd, inclusief syntaxcontroles en tests van de batchplanner en Cloudflare-reviewhelpers. De homepage-, beheer- en leerlingaccount-browserjobs waren eveneens geslaagd. De oefenmodulebrowserproef en enkele overige browserjobs liepen nog; beoordeel de uiteindelijke CI opnieuw op de nieuwste branchhead na deze aanvullende wijzigingen.

De automatische reviewworkflow blijft uitgeschakeld. Er zijn in deze vervolgstappen geen examenvragen door een AI-model verwerkt, geen R2-acties uitgevoerd, geen Worker gedeployed en geen betaalde resources geactiveerd. De volledige BiNaS-PDF blijft privé.


## Actuele controle na retry-aanpassing — 24 december 2026, 22:30 UTC

Branchhead: `b0e3c09264fc2267de79579f975a195bc31a033d` (PR #179, draft, niet gemerged).

- De aanpassing aan `ai-exam-bundles/review.html` laat de browsermatige SHA-256-controle van reviewbronafbeeldingen maximaal drie keer proberen bij tijdelijke netwerk-/serverfouten. Permanente HTTP-fouten en hashverschillen blijven blokkeren.
- De actuele Validate website-run `51678390457` is afgerond met conclusie `failure`. De `validate`-job, AI-bronreviewbrowser, homepagebrowser, beheerbrowser, leerlingaccountbrowser en praktijksetbrowser slaagden. De afzonderlijke `browser-practical`-job faalde.
- De fout zit niet in de AI-reviewwerkbank en is niet aangetoond als een GitHub-raw 503. De bestaande oefenmodulebrowserproef vond in een complexe contextgroep vier afbeeldingen die niet geladen waren (`naturalWidth: 0`); de assertion faalde in `tests/examenoefenen-browser-test.cjs` rond regel 349. De retry-aanpassing in `review.html` lost dit niet op, omdat het om de reguliere oefenmodule gaat. Dit moet apart worden onderzocht aan de hand van de betreffende afbeeldings-URL's en bronbestanden; de test mag niet worden afgezwakt om een echte ontbrekende afbeelding te maskeren.
- De apply-time validatie is statisch gecontroleerd op aansluiting van de validatorargumenten: `validateSyllabusResult` ontvangt de vraagidentiteit, taxonomie, syllabus-specificatietekst en niveau; `validateBinasResult` ontvangt vraagidentiteit en BiNaS-index. Er zijn nog geen afzonderlijke gerichte tests voor het apply-script zelf. Die blijven een open punt vóór samenvoegen.
- De Cloudflare AI-workflow blijft fail-closed. Geen examenvragen verwerkt, geen modelaanroepen, geen R2-acties, geen deployments en geen betaalde resources.
- De browser-practical-fout is dus een bestaande oefenmodule-/bronbeeldregressie die nader onderzoek vereist; de PR is niet klaar om te mergen.


## Hervatte publicatiecontrole — 24 december 2026, 22:50 UTC

- Branchhead bij start van deze controle: `ee6c619f4174153d2886ab19b5a8eaa661574902`; PR #179 blijft open, draft en niet gemerged.
- De diagnostische browserassertion in `tests/examenoefenen-browser-test.cjs` registreert nu per afbeelding ook de volledige `currentSrc/src` en `alt`-tekst naast `naturalWidth`, gerenderde breedte en laadstatus. Daarmee kan een herhaalde fout worden herleid tot concrete bronbestanden in plaats van alleen vier mislukte afbeeldingen.
- Nieuwe publicatie-/validatierun: `51681188778` (push-run op de publicatieworkflow). Op 22:50 UTC waren de broncheckout, chunkherstel, detectie van gewijzigde data, CE-rubriceringsdekking, datasetbouw en installatie van PyMuPDF geslaagd. Het renderen van correctievoorschriftfragmenten liep nog; de latere website- en browsercontroles waren nog niet gestart. Er is dus nog geen nieuwe uitkomst voor de vier afbeeldingen.
- De runnerlogs waren tijdens de lopende stap nog niet via de GitHub-logendpoint beschikbaar. Niet concluderen dat de run geslaagd of vastgelopen is zolang de job nog `in_progress` meldt.
- De handover wordt na de uiteindelijke CI-uitkomst opnieuw aangevuld. De apply-scripttests blijven open; de huidige tests controleren wel commitbinding en syllabus-herbeoordeling, maar nog niet het volledige bestandssysteem-/ledgerpad van de toepasstap.
- Geen Cloudflare AI-aanroepen, geen R2-acties, geen Worker-deployments en geen betaalde resources. De AI-workflow blijft uitgeschakeld zolang Free-modeltoegang niet expliciet bevestigd is.


## Apply-validatie uitgebreid — 24 december 2026, 22:53 UTC

- De eerdere publicatierun `51681188778` werd uiteindelijk geannuleerd tijdens het renderen van CV-fragmenten. De eerder afgeronde stappen (broncheckout/chunkherstel, fingerprintdetectie, CE-rubriceringsdekking en datasetbouw) waren succesvol; de AI-bundelbuild, sitevalidatie en browserproef zijn daardoor niet uitgevoerd. Het artifact met reviewkandidaten is wel aangemaakt, maar is uitsluitend een CI-artifact en is niet naar de live site gepubliceerd.
- Het opnieuw uitvoeren van de geannuleerde job werd eveneens geannuleerd tijdens checkout. Er is nu een nieuwe PR-check aangemaakt voor de actuele branchhead; run `51681553235`, job `159757974336`, stond om 22:53 UTC op `queued`. Wacht op deze check en controleer de volledige jobuitkomst.
- `scripts/apply-cloudflare-content-review.mjs` heeft nu afzonderlijk testbare checks voor de review-envelope (schema, doel, exacte modellen, commitbinding en tijdstempel), compatibiliteit van lane-/modelstatussen en manifestbinding inclusief veilig relatief bundelpad en SHA-256-vorm. De toepasstap gebruikt deze helpers.
- Drie gerichte tests zijn toegevoegd voor vervalste reviewmetadata, conflicterende statuscombinaties en onjuiste fingerprint/hash/pad-binding. De PR-pathfilter van `publish-examenoefenen.yml` is uitgebreid zodat wijzigingen aan de AI-reviewutils, runner, apply-script en bijbehorende tests daadwerkelijk de PR-validatie starten.
- Deze wijzigingen zijn nog niet CI-bevestigd; controleer de check op commit `0fb40cc28f2945c15b70ff9072798d56f91dddbf`. Geen merge zolang tests niet slagen.
- De AI-reviewworkflow blijft uitgeschakeld. Geen Cloudflare-modelcalls, geen R2, geen Worker-deployment en geen betaalde resources.


## CI vervolg en bronbeeldretry — 25 december 2026

- Branchhead bij deze update: `023db002b1406fcf2484263ef84b4aa53db6265d`; PR #179 blijft draft en niet gemerged.
- Validate website-run `51747950941`: de reguliere validate-, homepage-, admin-, learner-account- en praktijksetbrowserjobs slaagden. `browser-practical` slaagde nu ook. De aparte `ai-source-review-browser` faalde op één afbeelding in kandidaat `vwo-2021-t1`, vraag 20: contextfragment 12, HTTP 503 vanuit raw.githubusercontent.com. De overige vijf afbeeldingen voor die vraag zijn SHA-256 geverifieerd. Dit is een tijdelijke upstream/serverrespons, geen hashmismatch.
- Publish reviewed exams-run `51747950974` eindigde met succes voor de PR-check. Omdat dit een pull-request-run is, is er geen live publicatie of commit naar main uitgevoerd.
- De AI-reviewwerkbankretry is aangepast van 3 korte pogingen naar 5 pogingen met exponentiële wachttijden van 1, 2, 4 en 8 seconden. Permanente HTTP-fouten en SHA-256-mismatches blijven direct blokkeren. Commit: `023db002b1406fcf2484263ef84b4aa53db6265d`. Nieuwe CI moet deze wijziging nog valideren.
- Eerstvolgende stap: poll de nieuwe workflowruns op branchhead `023db002b1406fcf2484263ef84b4aa53db6265d`; bij een nieuwe AI-browserfout inspecteer exacte URL/status en maak geen test minder streng. Daarna doorgaan met apply-scriptintegratietests en reviewer-onafhankelijkheidsaudit.
- Geen Cloudflare AI-aanroepen, geen R2-acties, geen Worker-deployment, geen betaalde resources. Workflow blijft uitgeschakeld; PR niet mergen.


## CI groen na bronafbeeldingretry — 25 december 2026

- Branchhead bij controle: `c542dc76ac6fed68c8e466178b6e8be317191977`; PR #179 is nog draft, niet gemerged.
- Validate website-run `51751896584` volledig geslaagd: validate, homepage, practice, admin, learner-account, browser-practical en ai-source-review-browser. De retry heeft de tijdelijke 503 in de AI-bronreviewbrowser niet opnieuw laten falen.
- Publish reviewed exams-run `51751896587` geslaagd als PR-check. Geen live publicatie, omdat het een pull-request-event is.
- Apply-script audit: fingerprint-/manifest-/hashbinding, veilige bundelpaden, actuele rubric-hercontrole en statusvalidatie zijn aanwezig. Nog niet afgedekt door end-to-end fixtures: complete tijdelijke-repository apply, fout bij gedeeltelijke bestandsschrijfactie, ledger-rollback en alle BiNaS-/syllabusresultaatpaden.
- Belangrijk resterend inhoudelijk risico: de “verifier” wordt nu alleen gecontroleerd op vraag-ID, fingerprint, verdict=pass, lege issues en een rationale van minimaal 20 tekens. Er is geen verplichte gestructureerde checklist per inhoudelijk criterium. Dat maakt de reviewer-attestatie te dun om echte onafhankelijkheid te bewijzen; deze workflow blijft daarom uitgeschakeld en PR blijft ongemerged. Volgende verbetering: expliciete, toetsbare reviewer-checks per lane plus tests voor ontbrekende/afgekeurde checks; daarna apply-integratietests.
- Geen Cloudflare AI-aanroepen, geen R2-acties, geen Worker-deployment en geen betaalde resources.


## Reviewer-attestatie aangescherpt — 25 december 2026

- Na groene retry-CI op commit `c542dc76ac6fed68c8e466178b6e8be317191977` is de verifier-eis aangescherpt. De runner en apply-stap gebruiken nu dezelfde helper `validateReviewerAttestation`.
- Een pass-attestatie vereist nu vier expliciete positieve checks: `source_content`, `taxonomy_or_table_index`, `official_answer_alignment` en `policy_and_uncertainty`, plus passende vraag-ID/fingerprint, lege issues en een rationale van minimaal 40 tekens. De prompt vraagt deze checks ook als gestructureerd JSON.
- Test toegevoegd voor ontbrekende, onware en onvolledige checks en te korte rationale. Commits: helper `0900a2ad`, runner `5abe6ced`, apply `66dc4f1a`, test `1bc7da44` (PR-head).
- Dit maakt de beoordeling beter controleerbaar maar bewijst op zichzelf geen modelonafhankelijkheid; het blijft een AI-attestatie. Geen automatische goedkeuring voor inhoud of live publicatie.
- CI-run IDs voor de nieuwe PR-head waren bij handover-update nog niet beschikbaar via commit-run lookup. Eerst CI afwachten en eventuele fouten repareren; niet mergen zolang checks niet groen zijn.
- Geen Cloudflare AI-aanroepen, R2-acties, Worker-deployment of betaalde resources.


## CI vervolg: afbeeldingsdiagnose en reviewer-check helper — 25 december 2026

- Branchhead vóór laatste helperfix: `e34dbb2f19527a93be6d764c6ca5d570d9244114`; PR #179 blijft draft en ongemerged.
- Publish reviewed exams-run `51753408129` slaagde als PR-check. De browser-practical test slaagde in de validate-run `51753407936`, maar de unit-suite faalde op test 23 in `tests/cloudflare-content-review-utils.test.mjs`: de validator gaf bij ontbrekende checks `undefined` terug in plaats van strikt `false`. De overige reviewer-check gevallen en de andere tests in die run passeerden.
- De validator is hersteld met expliciete Boolean-conversie, commit `bab359324586b4681f48c7305d26a4dca954bac6`. CI voor deze head is nog niet verschenen; eerst die run afwachten.
- De eerdere decodefout in de contextafbeelding is in de nieuwe diagnostische commit niet teruggekomen in browser-practical. Publish PR-check was groen. Geen live publicatie.
- Apply-script blijft nog zonder volledige tijdelijke-repository end-to-end-/rollbacktests. Na groene CI die testdekking uitbreiden.
- Geen Cloudflare AI-aanroepen, geen R2-acties, geen Worker-deployment en geen betaalde resources. PR niet mergen.


## Reviewer-prompt onafhankelijkheid aangescherpt — 25 december 2026

- Na de strikt-Boolean fix (`bab359324586b4681f48c7305d26a4dca954bac6`) is de reviewerprompt verder aangescherpt in commit `5ceea16482dacdcf7ab4c384f1fea95db7ce2f01`: reviewer moet eerst zelfstandig een inhoudelijk oordeel afleiden uit bron, officiële syllabus/tabelindex en CV, pas daarna de primaire kandidaat lezen en vergelijken. De kandidaat wordt expliciet als onbewezen behandeld; verschillen of onzekerheid moeten tot reject leiden.
- Dit verbetert de procedurele onafhankelijkheid, maar twee modelcalls blijven geen formeel bewijs van onafhankelijke juistheid. Menselijke steekproef/goedkeuring en benchmark blijven nodig.
- CI voor commit `bab359324586b4681f48c7305d26a4dca954bac6` en de promptwijziging is nog niet zichtbaar; check de branchhead en tests voor verdere voortgang. PR #179 blijft draft, niet gemerged.
- Geen Cloudflare AI-aanroepen, geen R2, geen Worker-deployment of betaalde resources.

## BiNaS-verifierfix en apply-integratie — 25 december 2026

- De CI op head `8d27ec76c8fe7b1cdfd2e29f6e95faa82033b953` was volledig groen: Validate website inclusief browser-practical en AI-source-review-browser; Publish reviewed exams slaagde als PR-check. De publicatiestap die naar `main` commit/pusht was voor het pull-request-event overgeslagen.
- Inhoudelijke audit vond een mismatch: `validateReviewerAttestation` eist vier checks, maar de BiNaS-reviewprompt vroeg ze niet op. Daardoor zouden BiNaS-resultaten steeds naar `control_required` vallen. Prompt en outputSchema zijn gelijkgetrokken in commit `46fc970acdc50198c290ab5215c93a305f850011`.
- De testdekking is uitgebreid met tijdelijke Git-fixtures en end-to-endtests voor (1) nieuwe BiNaS-tabelkandidaten die onbevestigd blijven totdat de privépagina is ingezien, (2) `no_binas_needed` met twee geldige attesten en (3) weigering zonder mutatie bij een ontbrekende reviewer-check. Commit `a7260a5b4b0499252107b1c5419c9310bbab7b65`.
- Validate website-run `51774889970` en Publish reviewed exams-run `51774889939` zijn op 25 december 2026 om 11:04 UTC gestart; ten tijde van deze update waren ze nog niet afgerond. Controleer jobs/logs en repareer eventuele fouten voordat de PR verder kan.
- Actuele PR-head bij deze handover: `a7260a5b4b0499252107b1c5419c9310bbab7b65`. PR #179 blijft open, draft en niet gemerged.
- Geen Cloudflare-AI-modelcalls, geen R2-acties, geen Worker-deployment en geen betaalde resources. De Workers Free-gates blijven dicht; BiNaS-PDF blijft privé.


## Reviewer ziet geen primaire AI-kandidaat meer — 25 december 2026

- Inhoudelijke audit wees uit dat de tweede modelaanroep eerder weliswaar instructie kreeg eerst zelfstandig te redeneren, maar de primaire AI-uitkomst in dezelfde prompt ontving. Dit bood onvoldoende bescherming tegen anchoring.
- In de nieuwe implementatie krijgt de reviewer alleen de bronvraag/context/het officiële correctievoorschrift en de relevante officiële taxonomie of BiNaS-tabelindex; huidige rubricering, bestaande hints en primaire AI-uitvoer zijn uit de reviewerprompt verwijderd.
- De reviewer levert een eigen gestructureerde beoordeling. Runner en apply vergelijken daarna exact de kernvelden: bij syllabus primaire en aanvullende eindterm, concept, specificatie, niveau en werkwoord; bij BiNaS status en set tabel-ID's. Afwijking of ontbrekende beoordeling wordt geweigerd.
- Tests toegevoegd voor prompt-isolatie, overeenkomende/afwijkende syllabus- en BiNaS-beoordelingen en weigering zonder voortgangs-/ledgermutatie. Deze wijziging staat op de huidige PR-branch; CI moet nog volledig groen worden verklaard.
- Deze verbetering verkleint anchoring, maar twee modellen kunnen dezelfde fout maken. Menselijke steekproef/goedkeuring blijft nodig. Geen Cloudflare AI-aanroepen, geen R2-acties, geen Worker-deployment en geen betaalde resources.


## Tijdelijke afbeeldingsfout ook in de oefenmodule opgevangen — 25 december 2026

- De publicatiecontrole op head `5a6e90f2e17cae5c639a6660fc3f9ab9291ef678` is na succesvolle bron-/rubriceringsopbouw en PDF-fragmentrendering gefaald tijdens het decoderen van een contextafbeelding in Chromium (`EncodingError: The source image cannot be decoded`). Dat is afzonderlijk van de eerder gevonden 503-inventarisfout.
- De oefenmodule gebruikt nu per fragment de oorspronkelijke onveranderde bron-URL als bronmetadata. Bij een afbeeldingsfout probeert de browser maximaal vier vertraagde heraanvragen met querycache-bypass; de link naar de originele bron blijft ongewijzigd. Na vier retries blijft de fout zichtbaar en blokkeert de browsercheck nog steeds.
- De browserregressietest simuleert één HTTP 503 voor een contextafbeelding en eist dat dezelfde bron daarna opnieuw wordt geladen. Ook de normale context- en vraagafbeeldingscontroles wachten nu op succesvolle decode.
- Deze aanpassing staat op de PR-branch; volledige CI moet nog worden afgewacht. Geen live publicatie, geen Cloudflare-modelcalls, geen R2 en geen betaalde resources.

- Extra testcorrectie op 25 december: de specifieke retry-probe leverde de tweede aanvraag eerst via `route.continue()` aan het externe netwerk, waarmee de algemene lokale bronroute werd omzeild. De retryhandler serveert nu zelf de lokaal SHA-256-gecontroleerde bronbytes; het verwachte pad is daarmee deterministisch: eerste aanvraag 503, tweede aanvraag 200 en decode.

## Apply-hints en dagelijks verbruiksregister — 25 december 2026

De onafhankelijke reviewer ontvangt geen primaire AI-hints. Daarom schrijft de apply-stap niet langer dat beide modellen hintstappen inhoudelijk hebben gecontroleerd. Nieuwe AI-hints blijven `drafted`; uitsluitend een bestaande set van precies twee, eerder als `validated` geregistreerde en structureel geldige hintstappen wordt behouden. De apply-integratietest controleert expliciet dat een eerder gevalideerde hintset niet wordt overschreven bij een herbevestigde BiNaS-tabelkoppeling.

De GitHub Actions-commitstap bewaart voortaan ook het dagelijkse usage-reserveringsbestand wanneer de modelrunner na een reservering faalt. Reviewregisters worden alleen toegevoegd als de apply-stap succesvol eindigde; bij een fout worden dus geen gedeeltelijke rubricerings- of hintwijzigingen gecommit. Bij annulering wordt de commitstap overgeslagen. Dit wijzigt geen quota of betaalplan en activeert geen AI-run.

## Integrale controle groen — 25 december 2026

Actuele PR-head: `e5199f6ef4448d63dedf7de43823ee4e49509e5e`, PR #179 blijft draft, open en ongemerged.

### CI-uitkomsten op deze head

- **Publish reviewed exams** — run `51780280002`: volledig geslaagd.
  - Examenverwerker-bronsnapshot hersteld en geverifieerd.
  - CE-2028-rubriceringsdekking voor havo en vwo gevalideerd.
  - Genormaliseerde examenoefendataset opgebouwd.
  - Officiële antwoordmodel-/CV-fragmenten gerenderd.
  - AI-bronbundels opgebouwd en als PR-artifact geüpload; dit is geen inhoudelijke goedkeuring.
  - Website-/datasetvalidatie en integrale browserproef geslaagd.
  - De stap `Commit and publish the validated exam dataset to main` is bij het PR-event bewust overgeslagen: er is niets naar `main` gepubliceerd.
- **Validate website** — run `51780280087`: volledig geslaagd.
  - Unitvalidatie, homepage, beheeromgeving, oefenmodule, leerlingaccount, lokale leerlingdatabase en AI-bronreviewbrowser geslaagd.
  - `browser-practical` geslaagd, inclusief controle met de bestaande dataset en de opnieuw opgebouwde dataset.

### Browser- en bronintegriteit

De bronbestanden voor afbeeldingen en PDF's worden uit de exacte, door de dataset vastgelegde Examenverwerker-commit lokaal hersteld. Bestandsgrootte en SHA-256 worden tegen het sync-manifest gevalideerd; PDF-chunks worden ook als samengesteld document op grootte en SHA-256 gecontroleerd. De browser ontvangt de geverifieerde bytes via de oorspronkelijke, commit-vastgelegde URL's. Daarmee blijft de afbeeldingsdecodering en werkelijke paginaweergave getest, zonder de test van een tijdelijke storing op `raw.githubusercontent.com` afhankelijk te maken.

De browserproef controleerde 70/70 gesloten antwoordvormen, vraag- en contextweergave, PDF-/uitwerkbijlageverwijzingen, mobiele invoer en responsive layout. De tijdelijke 503-retry wordt expliciet gesimuleerd: één 503, daarna dezelfde geverifieerde afbeelding opnieuw laden en decoderen. Alleen de bewust opgewekte generieke Chromium-503-melding wordt tijdens die korte test gefilterd; andere HTTP-fouten blijven fouten.

### Resterende blokkades / veiligheidsgrenzen

- Er zijn nog geen Cloudflare AI-inferentieaanroepen gedaan. De workflow blijft uitgeschakeld; de Free-geschiktheid van de tweede verifier is niet expliciet bevestigd.
- De bronbundels zijn niet goedgekeurd of beschikbaar voor leerlingen; machine-review blijft kandidaatstatus en menselijke controle blijft noodzakelijk.
- Nieuwe AI-hints blijven concepten. Eerder gevalideerde hintsets worden behouden en niet overschreven.
- Nieuwe BiNaS-tabelkeuzes blijven onbevestigd totdat de exacte privé-BiNaS-pagina handmatig is gecontroleerd. De volledige BiNaS 7-PDF is niet in de repository opgenomen.
- Op basis van de Cloudflare-documentatie van 23 december 2026 zijn zowel Gemma 4 26B A4B als Qwen 3.8 27B Workers-Free-geschikt. De Free-toewijzing blijft 10.000 neurons per account per UTC-dag; boven die limiet worden verzoeken geweigerd. De interne reservering is 7.000 neurons, met harde stop bij quota- en betaald-planfouten.
- Geen R2-actie, Worker-deployment, betaalde resource of Workers Paid-upgrade. Geen live publicatie.

### Volgende veilige stap

De technische PR-basis en regressietests zijn groen. De modelkeuze voor de twee reviewstappen is nu volgens de gepubliceerde Cloudflare-regels geschikt voor Workers Free. De workflow blijft echter uitgeschakeld totdat de expliciete activatiegates en benodigde Workers AI-credentials bewust zijn ingesteld. Er zijn geen examendata aan modellen verstuurd; de 1.031 nog openstaande syllabusdetailbeoordelingen zijn ongewijzigd.

## Herbeoordeling Workers AI Free-modeltoegang — 25 december 2026

De actuele officiële Cloudflare-prijspagina is bijgewerkt op 23 december 2026. Zij noemt expliciet de modellen die een Workers Paid-plan vereisen. De verifier `@cf/qwen/qwen3.8-27b` staat niet op die lijst; de afzonderlijke modelpagina vermeldt vision-ondersteuning en de modelprijzen. De primaire `@cf/google/gemma-4-26b-a4b-it` staat expliciet bij Cloudflares Free-modelvoorbeelden. Daarmee is de gekozen modelcombinatie op basis van de actuele gepubliceerde regels geschikt voor Workers Free.

- Free-toewijzing: 10.000 neurons per account per UTC-dag, gedeeld over Workers AI-gebruik. Verdere verzoeken na uitputting worden geweigerd; boven het Free-quotum is een Workers Paid-plan nodig en dat is hier niet toegestaan.
- Interne reserve: maximaal 7.000 geschatte neurons per UTC-dag; de workflow moet stoppen bij 429/quota-uitputting, 403/paid-only of onbekende uitvoeringsfouten.
- Deze documentatiecontrole is geen modeltest. Er is geen modelaanroep op examendata uitgevoerd.
- De AI-workflow blijft uitgeschakeld tot de expliciete activatievariabelen en token opzettelijk zijn ingesteld. Geen R2, geen Worker-deployment, geen betaalde resource en geen live publicatie.

Officiële bronnen:
- https://developers.cloudflare.com/workers-ai/platform/pricing/ (bijgewerkt 23 december 2026)
- https://developers.cloudflare.com/workers-ai/models/qwen3.8-27b/

## Actuele stand PR #179 — 25 december 2026

- Actuele gecontroleerde PR-head: `7389fccf767d9118f73a4b86f66bd46354c88232`.
- PR #179 is open, draft en niet gemerged. De branch is niet naar `main` geïntegreerd.
- **Publish reviewed exams** — run [51781558065](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51781558065): volledig geslaagd. De stap die de gevalideerde examendataset naar `main` zou publiceren is bij dit pull-request-event overgeslagen.
- **Validate website** — run [51781558041](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51781558041): volledig geslaagd. Inclusief unitvalidatie, examendataset, beheeromgeving, oefenmodule, leerlingaccounts, lokale leerlingdatabase, AI-bronreviewbrowser en praktische Chromium-proeven.
- De actuele CI bevestigt de technische bouw- en regressiechecks; zij is geen inhoudelijke goedkeuring van de 1.189 AI-bronbundels.
- De inhoudelijke voortgang blijft 158/1.189 detailherbeoordeelde vragen en 1.031 openstaande vragen. De AI-bronbundels blijven kandidaat/pending; geen examenvragen zijn door deze workflow beoordeeld.
- De Cloudflare-reviewworkflow blijft uitgeschakeld. Er is geen modelinferentie vanuit deze workflow uitgevoerd, geen R2-aanroep, geen Worker-deployment, geen betaalde resource en geen live publicatie uitgevoerd.
- De gebruiker heeft Workers Free bevestigd. De gekozen modellen zijn volgens de officiële Cloudflare-documentatie van 23 december 2026 geschikt voor Workers Free. De interne grens van 7.000 neurons blijft uitsluitend een aanvullende workflowreserve, geen factuurbeveiliging. Bij iedere quota-, paid-only- of onbekende uitvoeringsfout moet de workflow stoppen.
- De volledige BiNaS 7-PDF blijft privé en buiten GitHub/Cloudflare. Nieuwe BiNaS-tabelkeuzes blijven onbevestigd totdat de exacte privépagina is gecontroleerd.

## Rubriceringsbatch havo 2022 tijdvak 1 — vragen 31–38 — 25 december 2026

- De acht vragen zijn als één samenhangende contextgroep beoordeeld: `b2c5efb9a46e7634c5a5-context-07`, **Vaccinatie tegen mazelen**. Vraagtekst, contextfragmenten/afbeeldingen en officieel correctievoorschrift zijn gecontroleerd aan de hand van de volledige Examenblad-bron.
- Vraag 31: O3.1, specificatie 3 (verworven/specifieke afweer).
- Vraag 32: O2.3, specificatie 1 (bouw en werking zenuwstelsel).
- Vraag 33: O1.3, specificatie 3 (longventilatie).
- Vraag 34: `no_direct_match`. De vraag toetst alleen de chemische klasse van een receptor. Het woord receptoreiwit staat als deelconcept bij M2.2, maar de bijbehorende specificatie over membraantransport wordt niet getoetst; een directe koppeling zou geforceerd zijn. Vraag behouden met expliciete motivering.
- Vraag 35: O1.6, specificatie 1 (route door de bloedsomloop). De overgang vanuit het lymfevatenstelsel staat gegeven en wordt niet als zelfstandige leerhandeling getoetst.
- Vraag 36: O3.1, specificatie 2 (aangeboren/niet-specifieke afweer).
- Vraag 37: O1.3, specificatie 1 (bouw van gaswisselingsorganen; aanwijzen van de bronchiole).
- Vraag 38: O3.1, specificatie 3 (verworven/specifieke afweer en immunologisch geheugen).
- Voor de zeven toegewezen specificaties is het mastery-niveau **benoemen**; het relevante syllabuswerkwoord is telkens **beschrijven**. Er zijn geen aanvullende eindtermen toegevoegd omdat de antwoordmodellen geen tweede zelfstandige specificatiekoppeling vereisen.
- Alle acht records zijn gemarkeerd als inhoudelijk herbeoordeeld tegen de CvTE-syllabi havo/vwo CE 2028, versie 2. Het havo-totaal staat daarmee op **166 van 630**; nog 464 havo-vragen en 559 vwo-vragen wachten op detailherbeoordeling (totaal 1.023).
- De officiële BiNaS-voortgang is niet gewijzigd; er is geen BiNaS-tabelinhoud gecontroleerd of vrijgegeven. AI-bronbundels blijven pending en niet beschikbaar.
- Bronnen: [officiële opgave havo 2022 tijdvak 1](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-1-o.pdf), [officieel correctievoorschrift en aanvulling](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-1-c.pdf), [CvTE-syllabus havo 2028 versie 2](https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf).
- Geen Cloudflare-aanroep, modelinferentie, R2-actie, factureringsactie, Worker-deployment of live publicatie uitgevoerd.

## Rubriceringsbatch havo 2022 tijdvak 1 — vragen 39–44 — 25 december 2026

- De zes vragen zijn als één samenhangende contextgroep beoordeeld: `b2c5efb9a46e7634c5a5-context-08`, **Gieren in gevaar**. Vraagfragmenten, contextafbeelding, de grafiek en het officiële correctievoorschrift zijn gecontroleerd.
- Vraag 39: P1.2, specificatie 1 (verloop van stoffenkringlopen). Bacteriën staan in vak 3 en gieren in vak 2. Let op de aanvulling: wie alleen de termen 'reducenten' en 'consumenten' noemt, krijgt daarvoor samen 1 scorepunt; de genummerde vakken zijn de volledige uitwerking.
- Vraag 40: A11 (domein-A-eindterm Vorm-functie denken; in het register heeft domein A geen afzonderlijke numerieke specificatieverwijzing). Het register gebruikt daarom `specification_ref: A11`, beheersingsniveau `vaardigheid` en werkwoord `n.v.t.`; inhoudelijk sluit de vraag aan bij de eerste specificatie: van gegeven vorm naar functie redeneren. De kale kop heeft onder meer voordelen voor infectierisico, poetsgedrag en voedselopname; per antwoord is een passend gevolg voor de overlevingskans nodig.
- Vraag 41: O2.1, specificatie 1 (bijdrage van de huid aan homeostase). Warmte wordt naar de huid van de kop vervoerd; het ontbreken van veren geeft weinig isolatie en grotere warmteafgifte.
- Vraag 42: O1.4, specificatie 3 (factoren die de vertering beïnvloeden). De primaire route is het oplossen van bot/kalk door maagzuur, waardoor voedingsstoffen beschikbaar komen. Het correctievoorschrift accepteert daarnaast een alternatieve volledige route vanuit O3.1, specificatie 2: de lage pH doodt ingeslikte ziekteverwekkende bacteriën. Die alternatieve route staat als aanvullende match geregistreerd en is niet cumulatief vereist.
- Vraag 43: O1.5, specificatie 3 (rol van lever en nieren bij uitscheidingsprocessen). De vraag onderscheidt bloed, gal, voorurine en levercellen als locaties/routes voor ophoping van een persistent gif; de officiële sleutel is wel / niet / niet / wel.
- Vraag 44: P1.3, specificatie 2 (rol van biotische factoren bij ecosysteemdynamiek). De zelfstandige grafiekafleiding is aanvullend gekoppeld aan A8 (domein A: gegevens uit grafieken halen); ook hier gebruikt het register `A8`, `vaardigheid` en `n.v.t.` volgens het vaste domein-A-schema. Minder gieren leidt tot meer aaseters per karkas, langere foerageertijd en langere aanwezigheid van karkassen; daarmee neemt het contact en de verspreiding van ziekteverwekkers toe. A8, specificatie 1 is aanvullend gekoppeld omdat het correctievoorschrift expliciet een grafiek-afgeleide verandering als zelfstandig scorepunt vereist.
- Het havo-totaal staat nu op **172 van 630**; nog 458 havo-vragen en 559 vwo-vragen wachten op detailherbeoordeling (totaal 1.017).
- De BiNaS-voortgang is niet aangepast: bestaande verwijzingen naar 93B, 87A/87B en 82F blijven uitsluitend metadata. Er is geen BiNaS-PDF of tabelinhoud ingezien, gevalideerd of verspreid.
- Bronnen: [officiële opgave havo 2022 tijdvak 1](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-1-o.pdf), [officieel correctievoorschrift en aanvulling](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-1-c.pdf), [CvTE-syllabus havo 2028 versie 2](https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf).
- Validatie van de voorafgaande rubriceringsbatch: `Validate website` run [51785777046](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51785777046) geslaagd. De eerste publicatierun [51785777008](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51785777008) kreeg bij de browserproef een tijdelijke HTTP 503 voor een officiële PDF; dezelfde praktijktest haalde de bron daarna met HTTP 200 op en de onafhankelijke websitevalidatie slaagde. De mislukte job is opnieuw gestart; de nieuwe PR-commit laat een volledige hercontrole uitvoeren.
- Geen Cloudflare-aanroep, modelinferentie, R2-actie, factureringsactie, Worker-deployment of live publicatie uitgevoerd. PR #179 blijft draft en ongemerged; alle publicatiestappen naar `main` worden bij PR-events overgeslagen.

## Rubriceringsbatch havo 2022 tijdvak 2 — vragen 1–3 — 25 december 2026

- De drie vragen zijn als één samenhangende contextgroep beoordeeld: `83ca6b184b0624a7d62b-context-01`, **IJzertekort in de topsport**. De opgave en het officiële correctievoorschrift zijn gecontroleerd, evenals de exacte specificaties in de CvTE-syllabus havo CE 2028 versie 2.
- Vraag 1: O1.3, specificatie 4 (zuurstoftransport en de rol van hemoglobine). Daarnaast M2.3, specificatie 6 (aerobe dissimilatie en energievoorziening), omdat dit een tweede afzonderlijk scorepunt in de antwoordketen is.
- Vraag 2: A8 (natuurwetenschappelijk instrumentarium). De kandidaat haalt gegevens uit tabel 1, vergelijkt verhoudingen en past de gegeven formule toe. De drie uitspraken zijn volgens het officiële correctievoorschrift: juist, onjuist, juist. Voor de berekening van ferritinegebonden ijzer volgt circa 1,4 gram verschil. De domein-A-registratie gebruikt de vaste velden `specification_ref: A8`, `mastery_level: vaardigheid`, `mastery_verb: n.v.t.`.
- Vraag 3: `no_direct_match`. De vraag gaat specifiek over ijzerafhankelijke regulatie van Dmt1- en ferroportine-genexpressie. M3.1 behandelt DNA/RNA/eiwitrelaties, verschillen in eiwitten tussen celtypen, eiwitfuncties en fenotype; M3.2.3 behandelt genexpressie als oorzaak van celdifferentiatie. Geen van die specificaties toetst de gevraagde regulatie. M2.2.1 over membraantransport is niet rechtstreeks van toepassing, omdat de functies van de transporteiwitten al in de opgave worden beschreven. De vraag wordt behouden met gemotiveerde `no_direct_match`, niet geforceerd gekoppeld.
- Het havo-totaal staat nu op **175 van 630**; nog 455 havo-vragen en 559 vwo-vragen wachten op detailherbeoordeling (totaal 1.014).
- De BiNaS-voortgang is niet aangepast. De bundel van vraag 1 bevat metadata voor tabellen 83E en 68A; die zijn hier niet gecontroleerd aan de hand van de privé-BiNaS 7-PDF en blijven uitsluitend metadata. Voor vragen 2 en 3 is geen geforceerde BiNaS-verwijzing toegevoegd.
- Bronnen: [officiële opgave havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-o.pdf), [officieel correctievoorschrift](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf), [CvTE-syllabus havo 2028 versie 2](https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf).
- Validatie van de voorafgaande rubriceringsbatch op PR-head `54c0fb606a2652849cf57845126a658e82ce8363`: **Publish reviewed exams** run [51787695342](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51787695342) en **Validate website** run [51787695340](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51787695340) zijn beide volledig geslaagd. De publicatiestap naar `main` is bij het PR-event bewust overgeslagen.
- Geen modelinferentie, R2-actie, factureringsactie, Worker-deployment of live publicatie uitgevoerd. PR #179 blijft draft en ongemerged.


## Rubriceringsbatch havo 2022 tijdvak 2 — context Avocado, vragen 4–11 — 25 december 2026

- De volledige context Avocado is als één groep beoordeeld: vragen 4–11 (83ca6b184b0624a7d62b). De context begint bij vraag 4 en loopt door tot en met vraag 11; vraag 12 opent een nieuwe context, Borstvoeding. De opgave, de afbeeldingen bij de plantdoorsneden, het officiële correctievoorschrift en de CvTE-syllabus havo CE 2028 versie 2 zijn naast elkaar gecontroleerd.
- Vraag 4: O1.6 Transport, specificatie 2. De vraag toetst de relatie tussen bloedvaten, vaatweerstand en bloeddruk. Het correctievoorschrift verlangt de keten: hogere osmotische waarde/concentratie natriumionen, meer waterretentie en daardoor hogere bloeddruk; vaatverwijding verlaagt vervolgens de weerstand en de bloeddruk.
- Vraag 5: O1.5 Uitscheiding, specificatie 3. De kandidaat identificeert reabsorptie/terugresorptie in de nierbuisjes als proces dat de uitscheiding van natriumionen regelt. Correctievoorschrift: B.
- Vraag 6: O1.6 Transport, specificatie 2. De kandidaat koppelt de elasticiteit van bloedvatwanden aan het type bloedvat. Correctievoorschrift: C (elastischer, slagaders).
- Vraag 7: no_direct_match. De vraag gaat over groeibeperkende omgevingsfactoren voor de avocadoplant (temperatuur, water en zuurstof). M2.3.9 gaat specifiek over de invloed van temperatuur en pH op enzymwerking; O1.2.1 over de rol van fotosynthese als basis voor assimilatie/dissimilatie. Geen van beide beschrijft de daadwerkelijk getoetste beoordeling van groeifactoren. Correctievoorschrift: temperatuur wel, water wel, zuurstof niet.
- Vraag 8: P1.1 Energiestroom, specificatie 2 (heterotroof organisme); de aanvullende beoordeling van de uitspraak over producenten valt binnen hetzelfde P1.1-subdomein en wordt in dezelfde eindtermregistratie verantwoord. O3.1 Afweer, specificatie 5 is de enige afzonderlijke aanvullende eindterm (onderscheid tussen typen ziekteverwekkers, waaronder bacteriën). Correctievoorschrift: bacterie onjuist, producent onjuist, heterotroof juist.
- Vraag 9: M2.3 Assimilatie en dissimilatie, specificatie 6. De waterverzadigde bodem veroorzaakt zuurstoftekort bij wortelcellen, waardoor de aerobe dissimilatie en daarmee de energievoorziening worden beperkt. Het correctievoorschrift verlangt dat zuurstoftekort wordt genoemd.
- Vraag 10: no_direct_match. De kandidaat identificeert de xyleem-/houtvaten waarin anorganische sapstroom plaatsvindt. O1.6 is expliciet gericht op de menselijke bloedsomloop; O1.1 specificeert geen plantkundig xyleemtransport en M2.2 betreft transport op celniveau. Correctievoorschrift: D (Q en S). Er is geen directe specificatiekoppeling geforceerd.
- Vraag 11: M7.1 Erfelijke eigenschap, specificatie 1. De kandidaat verklaart dat de resistentie van de onderstam niet via het zaad wordt doorgegeven wanneer de bloemdragende plant niet-resistent is. Het correctievoorschrift accepteert dat de erfelijke eigenschappen afkomstig zijn van de bloemdragende plant en/of dat alleen de niet-resistente genen worden doorgegeven.
- De detailreviewstand komt hiermee op **183 van 1.189 vragen**: havo **183/630** (447 resterend), vwo **0/559** (559 resterend); samen **1.006 vragen** nog te beoordelen. Dit telt ook de twee inhoudelijk beoordeelde vragen met no_direct_match mee als afgeronde detailreview.
- De bestaande SLO-2029-velden blijven uitsluitend gearchiveerd/inactief; de actieve koppelingen in deze batch gebruiken alleen de CvTE-syllabi CE 2028 versie 2. Bestaande BiNaS-voortgang is niet aangepast. Er is geen controle van de privé-BiNaS 7-PDF uitgevoerd en geen nieuwe tabelverwijzing goedgekeurd.
- Bronnen: [officiële opgave havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-o.pdf), [officieel correctievoorschrift](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf), [CvTE-syllabus havo 2028 versie 2, april 2026](https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf).
- De wijziging staat uitsluitend op de draft-branch van PR #179. De CI-controles worden tegen de nieuwe PR-head gecontroleerd; publicatie naar main wordt bij PR-events overgeslagen.
- Geen modelinferentie, Cloudflare-aanroep, R2-actie, factureringsactie, Worker-deployment of live publicatie uitgevoerd. PR #179 blijft draft en ongemerged.


## Rubriceringsbatch havo 2022 tijdvak 2 — context Borstvoeding, vragen 12–17 — 25 december 2026

- De volgende contextgroep van examen HA-1018-a-22-2 is beoordeeld: **Borstvoeding**, vragen 12–17 (exam_key 83ca6b184b0624a7d62b). De context begint bij vraag 12; vraag 18 opent de nieuwe context “Hoelang nog voor de Yangtze-bruinvissen?”. De opgave, de bijbehorende figuren, het officiële correctievoorschrift en de CvTE-syllabus havo CE 2028 versie 2 zijn naast elkaar gecontroleerd.
- Vraag 12: **M3.2 Celdifferentiatie, specificatie 3**. Bij differentiatie van dekweefselcel naar melkproducerende cel verandert de expressie van specifieke genen voor melkproductie. Correctievoorschrift: A.
- Vraag 13: **O2.2 Hormonale regulatie, specificatie 1**. Oxytocine bereikt de melkklieren via het bloed; melkklieren zijn exocrien doordat melk via afvoerkanalen wordt afgegeven. Correctievoorschrift: B.
- Vraag 14: **O2.1 Homeostase, specificatie 3**. FIL-eiwit remt de melkproductie; dat is negatieve terugkoppeling. Omdat FIL in deze context als lokaal eiwit in moedermelk werkt en niet als hormoon wordt beschreven, is de algemene regelkring-specificatie O2.1.3 gebruikt, niet O2.2. Correctievoorschrift: A.
- Vraag 15: **O3.1 Afweer, specificatie 3**. Antistoffen uit moedermelk geven het kind passieve natuurlijke immuniteit. Correctievoorschrift: D.
- Vraag 16: **P4.3 Selectie, specificatie 1**, met **O1.4 Vertering, specificatie 3** als aanvullende zelfstandige eindterm. De eerste uitspraak betreft het selectievoordeel van bifidobacteriën die oligosachariden als voedingsbron kunnen gebruiken; de tweede betreft het ontbreken van enzymen voor de afbraak van lacto-N-tetraose in het spijsverteringsstelsel van baby's. Het correctievoorschrift geeft achtereenvolgens juist, juist, onjuist. De derde uitspraak over de moleculaire samenstelling is niet geforceerd gekoppeld aan M2.3.5: die specificatie gaat over assimilatieprocessen die bouwstoffen opleveren, niet over een losse classificatie van de getoonde molecuulstructuur.
- Vraag 17: **O1.4 Vertering, specificatie 4**. Een verhoogde darmperistaltiek verkort de verblijfsduur van voedselbrij in de dikke darm, zodat effectieve waterresorptie niet mogelijk is. Correctievoorschrift: de verkorte verblijfsduur in de dikke darm moet blijken.
- De detailreviewstand komt hiermee op **189 van 1.189 vragen**: havo **189/630** (441 resterend), vwo **0/559** (559 resterend); samen **1.000 vragen** nog te beoordelen. Dit telt alle zes vragen in deze groep mee als afgeronde detailreview.
- De actieve rubricering gebruikt alleen de CvTE-syllabi CE 2028 versie 2. SLO-2029-velden blijven gearchiveerd/inactief. De BiNaS-voortgang is niet aangepast; er is geen controle van de privé-BiNaS 7-PDF of nieuwe tabelverwijzing uitgevoerd.
- Bronnen: [officiële opgave havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-o.pdf), [officieel correctievoorschrift havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf), [CvTE-syllabus havo 2028 versie 2, april 2026](https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf).
- Bij controle van de voorgaande Avocado-batch werd een dubbele P1.1-eindterm in de eerste opslagvorm gevonden. Dit is gecorrigeerd: vraag 8 bevat nu één primaire P1.1-verwijzing (specificatie 2; de producentuitspraak blijft inhoudelijk in dezelfde P1.1-rationale/evidence opgenomen) en uitsluitend O3 als afzonderlijke aanvullende eindterm. Een tweede validatorcontrole loopt na die correctie.
- Alle wijzigingen staan uitsluitend op de draft-branch van PR #179. De CI-controles worden tegen de actuele PR-head gecontroleerd; publicatie naar `main` wordt bij PR-events overgeslagen. PR #179 blijft draft en ongemerged.
- Geen modelinferentie, Cloudflare-aanroep, R2-actie, factureringsactie, Worker-deployment of live publicatie uitgevoerd.


## Rubriceringsbatch havo 2022 tijdvak 2 — context Yangtze-bruinvissen, vragen 18–21 — 25 december 2026

- De volgende contextgroep is beoordeeld: **Hoelang nog voor de Yangtze-bruinvissen?**, vragen 18–21 (exam_key 83ca6b184b0624a7d62b). De opgave, de kaart en de contextinformatie, het officiële correctievoorschrift en de CvTE-syllabus havo CE 2028 versie 2 zijn naast elkaar gecontroleerd.
- Vraag 18: **P4.4 Soortvorming, specificatie 1**. Geografische isolatie en het ontbreken van voortplanting bewijzen niet op zichzelf dat twee populaties aparte soorten zijn; het criterium is reproductieve isolatie. Het correctievoorschrift accepteert onder meer dat bij paring vruchtbare nakomelingen kunnen ontstaan, dat genetische verschillen klein zijn of dat de scheidingstijd te kort is geweest.
- Vraag 19: **P4.3 Selectie, specificatie 1**. De vraag vraagt welke factoren de hogere frequentie van bepaalde allelen kunnen selecteren. Voor luchtademende bruinvissen is zuurstofconcentratie in het water geen selecterende factor; de diepte waarop prooidieren voorkomen kan dat wel zijn. Correctievoorschrift: C.
- Vraag 20: **O1.5 Uitscheiding, specificatie 3**. ADH en de osmotische waarde van urine worden beoordeeld in relatie tot waterhuishouding en nierfunctie. Yangtze-bruinvissen geven minder ADH af en hebben een lagere osmotische waarde van de urine dan de zoutwatervariant. Correctievoorschrift: D.
- Vraag 21: **no_direct_match**. De vraag gaat over uitstervingsrisico in een zeer kleine populatie door beperkte genetische variatie of inteelt met recessieve afwijkingen. P4.2.1 specificeert het ontstaan van genetische variatie door willekeurige mutatie; P4.1.2 gaat over veranderingen in genotype- en fenotypefrequenties in tijd en ruimte. Geen van beide beschrijft rechtstreeks de gevolgen van kleine populaties, genetische drift of inteelt. Er is geen geforceerde CE-koppeling gemaakt.
- De detailreviewstand komt hiermee op **193 van 1.189 vragen**: havo **193/630** (437 resterend), vwo **0/559** (559 resterend); samen **996 vragen** nog te beoordelen. Dit telt alle vier vragen in deze groep, inclusief de gemotiveerde no_direct_match bij vraag 21, mee als afgeronde detailreview.
- De actieve rubricering gebruikt uitsluitend de CvTE-syllabi CE 2028 versie 2. SLO-2029-velden blijven gearchiveerd/inactief. BiNaS-voortgang is niet aangepast; geen privé-BiNaS 7-PDF of tabelverwijzingen beoordeeld.
- Bronnen: [officiële opgave havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-o.pdf), [officieel correctievoorschrift havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf), [CvTE-syllabus havo 2028 versie 2, april 2026](https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf).
- De wijzigingen staan uitsluitend op de draft-branch van PR #179. CI-controles worden tegen de actuele PR-head gecontroleerd; publicatie naar `main` wordt bij PR-events overgeslagen. PR #179 blijft draft en ongemerged.
- Geen modelinferentie, Cloudflare-aanroep, R2-actie, factureringsactie, Worker-deployment of live publicatie uitgevoerd.


## Rubriceringsbatch havo 2022 tijdvak 2 — context Zoenen voor de wetenschap, vragen 22–27 — 25 december 2026

- De volgende contextgroep is beoordeeld: **Zoenen voor de wetenschap**, vragen 22–27 (exam_key 83ca6b184b0624a7d62b). De officiële opgave, het correctievoorschrift en de CvTE-syllabus havo CE 2028 versie 2 zijn naast elkaar gecontroleerd.
- Vraag 22: **P1.3 Dynamiek en evenwicht, specificatie 2**. Het gebruik van dezelfde tandpasta maakt de abiotische omstandigheden in de mond meer vergelijkbaar, wat volgens het correctievoorschrift leidt tot een meer overeenkomstig speekselmicrobioom. Dit toetst de rol van abiotische factoren bij ecosysteemdynamiek.
- Vraag 23: **A8 Natuurwetenschappelijk instrumentarium**. De kandidaat kiest de juiste grafische representatie van de relatie tussen het aantal tongzoenen en het verschil in speekselmicrobioom. Dit vraagt een passende weergave van gegevens met onafhankelijke en afhankelijke variabelen. Correctievoorschrift: D.
- Vraag 24: **A5 Onderzoeken**. De voormeting bepaalt welk aandeel melkzuurbacteriën al van nature bij de ontvanger aanwezig is, zodat een latere toename aan overdracht via de tongzoen kan worden toegeschreven. Dit is een controle binnen de onderzoeksopzet.
- Vraag 25: **A5 Onderzoeken**. De vraag onderscheidt validiteit en betrouwbaarheid bij de onderzoeksopzet. Het gebruik van melkzuurbacteriën die nauwelijks in de mond voorkomen beïnvloedt de validiteit; het onderzoeken van meerdere stellen beïnvloedt de betrouwbaarheid. Correctievoorschrift: C.
- Vraag 26: **P1.3 Dynamiek en evenwicht, specificatie 3**. Antibiotica doden mondbacteriën of remmen hun groei; ziekteverwekkende bacteriën hebben daardoor minder concurrentie en kunnen zich vestigen. Dit toetst de rol van concurrentie tussen populaties bij ecosysteemdynamiek.
- Vraag 27: **O3.1 Afweer, specificaties 2 en 3**. Lysozymen en zoutzuur behoren tot de aangeboren/niet-specifieke afweer; antistoffen tot de verworven/specifieke afweer. Het correctievoorschrift kent twee punten toe wanneer alle drie indelingen juist zijn.
- De detailreviewstand komt hiermee op **199 van 1.189 vragen**: havo **199/630** (431 resterend), vwo **0/559** (559 resterend); samen **990 vragen** nog te beoordelen. Dit telt alle zes vragen in deze groep mee als afgeronde detailreview.
- De actieve rubricering gebruikt uitsluitend de CvTE-syllabi CE 2028 versie 2. SLO-2029-velden blijven gearchiveerd/inactief. BiNaS-voortgang is niet aangepast; geen privé-BiNaS 7-PDF of tabelverwijzingen beoordeeld.
- Bronnen: [officiële opgave havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-o.pdf), [officieel correctievoorschrift havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf), [CvTE-syllabus havo 2028 versie 2, april 2026](https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf).
- De wijzigingen staan uitsluitend op de draft-branch van PR #179. De CI-controles worden tegen de actuele PR-head gecontroleerd; publicatie naar `main` wordt bij PR-events overgeslagen. PR #179 blijft draft en ongemerged.
- Geen modelinferentie, Cloudflare-aanroep, R2-actie, factureringsactie, Worker-deployment of live publicatie uitgevoerd.


## Rubriceringsbatch havo 2022 tijdvak 2 — context Insecten resistent tegen GM-gewassen?, vragen 28–33 — 25 december 2026

- De volgende contextgroep is beoordeeld: **Insecten resistent tegen GM-gewassen?**, vragen 28–33 (exam_key 83ca6b184b0624a7d62b). De officiële opgave, het correctievoorschrift en de CvTE-syllabus havo CE 2028 versie 2 zijn naast elkaar gecontroleerd.
- Vraag 28: **no_direct_match**. Het correctievoorschrift noemt drie mogelijke gevolgen van een kleine perforatie in de darmwand van een insect: vertering van weefsels door spijsverteringsenzymen, infectie van weefsels door darmbacteriën of orgaanschade door de hoge pH. O1.4 specificeert de menselijke spijsvertering en O3.1 de menselijke afweer; geen van deze specificaties toetst rechtstreeks de gevolgen van een darmperforatie bij een insect. Daarom is geen directe CE-koppeling gemaakt.
- Vraag 29: **O1.4 Vertering, specificatie 3**. Een toegestane verklaring is dat spijsverteringsenzymen van de mens het Cry-eiwit afbreken. Het correctievoorschrift accepteert daarnaast dat de pH in het menselijke spijsverteringsstelsel lager is dan 11 of dat de menselijke darm geen receptoren voor het Cry-eiwit heeft; die alternatieven zijn in het bewijs opgenomen zonder extra eindtermen te forceren.
- Vraag 30: **P4.3 Selectie, specificatie 1**. Van de drie verklaringen voor het toenemende aandeel resistente katoendaguiltjes is alleen de hogere fitness van resistente rupsen juist. Dit sluit aan bij selectie van organismen en de ontwikkeling van adaptaties in populaties. Correctievoorschrift: onjuist, onjuist, juist.
- Vraag 31: **M7.1 Erfelijke eigenschap, specificatie 4**. Het resistentie-allel is recessief. Op niet-GM-stroken overleven ook niet-resistente dieren met dominante allelen; kruising met resistente dieren levert veel heterozygote, niet-resistente nakomelingen op, zodat het aandeel resistente dieren laag blijft. Dit gebruikt de deelconcepten dominant, recessief, homozygoot en heterozygoot.
- Vraag 32: **M8.2 Mutatie, met M8.1, specificatie 1 en M8.2, specificatie 1**. De kandidaat identificeert het oorspronkelijke RNA-codon bij een puntmutatie die leidt tot inbouw van serine in plaats van leucine. De vraag vereist zowel toepassing van de genetische code als herkenning van een puntmutatie. Correctievoorschrift: C.
- Vraag 33: **M8.4 Variatie, specificatie 2**. De meest effectieve voorgestelde wijziging is naast het Cry-gen een gen inbouwen voor een ander insectendodend toxine. Dit is genetische modificatie om een gewenste gencombinatie te verkrijgen. Correctievoorschrift: A.
- De detailreviewstand komt hiermee op **205 van 1.189 vragen**: havo **205/630** (425 resterend), vwo **0/559** (559 resterend); samen **984 vragen** nog te beoordelen. Dit telt alle zes vragen in deze groep, inclusief de gemotiveerde no_direct_match bij vraag 28, mee als afgeronde detailreview.
- De actieve rubricering gebruikt uitsluitend de CvTE-syllabi CE 2028 versie 2. SLO-2029-velden blijven gearchiveerd/inactief. BiNaS-voortgang is niet aangepast; geen privé-BiNaS 7-PDF of tabelverwijzingen beoordeeld.
- Bronnen: [officiële opgave havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-o.pdf), [officieel correctievoorschrift havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf), [CvTE-syllabus havo 2028 versie 2, april 2026](https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf).
- De wijzigingen staan uitsluitend op de draft-branch van PR #179. De CI-controles worden tegen de actuele PR-head gecontroleerd; publicatie naar `main` wordt bij PR-events overgeslagen. PR #179 blijft draft en ongemerged.
- Geen modelinferentie, Cloudflare-aanroep, R2-actie, factureringsactie, Worker-deployment of live publicatie uitgevoerd.


## Rubriceringsbatch havo 2022 tijdvak 2 — context Fantoompijn bestrijden met virtual reality, vragen 34–39 — 25 december 2026

- De volgende contextgroep is beoordeeld: **Fantoompijn bestrijden met virtual reality**, vragen 34–39 (exam_key 83ca6b184b0624a7d62b). De officiële opgave, de afbeeldingen van zenuwcel/hersenen en het correctievoorschrift zijn gecontroleerd naast de CvTE-syllabus havo CE 2028 versie 2.
- Vraag 34: **O2.3 Neurale regulatie, specificatie 1**. Schwanncellen vormen de myelineschede. De isolerende werking versnelt impulsgeleiding en maakt sprongsgewijze impulsgeleiding mogelijk. De termen Schwanncel, myelineschede en impulsgeleiding staan expliciet in deze specificatie.
- Vraag 35: **O3.1 Afweer, specificatie 1**. Macrofagen ruimen de celresten op; macrofagen staan expliciet als betrokken afweercellen in deze specificatie. Correctievoorschrift: B.
- Vraag 36: **O2.3 Neurale regulatie, specificatie 2**. Een actiepotentiaal ontstaat door het openen van Na+-kanaaltjes; in de neuronen van het neuroma is de drempelwaarde verlaagd. Dit toetst hoe signaalverwerking tot stand komt. Correctievoorschrift: B.
- Vraag 37: **O2.3 Neurale regulatie, specificatie 1**. De kandidaat lokaliseert het gebied van de hersenschors dat sensorische informatie van het gezicht verwerkt. Correctievoorschrift: R.
- Vraag 38: **O2.3 Neurale regulatie, specificatie 1**. De signalen uit de stomp zijn afkomstig van motorische zenuwcellen; het computerprogramma vertegenwoordigt het animale zenuwstelsel. De specificatie noemt motorische en gevoelszenuwcellen en het onderscheid tussen animaal en autonoom zenuwstelsel. Correctievoorschrift: A.
- Vraag 39: **O2.3 Neurale regulatie, specificatie 1**. Het beeld wordt gevormd in de primaire of secundaire visuele schors / velden voor zien; hersenschors en centra daarin staan expliciet in deze specificatie.
- De detailreviewstand komt hiermee op **211 van 1.189 vragen**: havo **211/630** (419 resterend), vwo **0/559** (559 resterend); samen **978 vragen** nog te beoordelen. Dit telt alle zes vragen in deze groep mee als afgeronde detailreview.
- De actieve rubricering gebruikt uitsluitend de CvTE-syllabi CE 2028 versie 2. SLO-2029-velden blijven gearchiveerd/inactief. BiNaS-voortgang is niet aangepast; geen privé-BiNaS 7-PDF of tabelverwijzingen beoordeeld.
- Bronnen: [officiële opgave havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-o.pdf), [officieel correctievoorschrift havo 2022 tijdvak 2](https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf), [CvTE-syllabus havo 2028 versie 2, april 2026](https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf).
- De wijzigingen staan uitsluitend op de draft-branch van PR #179. CI-controles worden tegen de actuele PR-head gecontroleerd; publicatie naar `main` wordt bij PR-events overgeslagen. PR #179 blijft draft en ongemerged.
- Geen modelinferentie, Cloudflare-aanroep, R2-actie, factureringsactie, Worker-deployment of live publicatie uitgevoerd.


## Cloudflare Workers AI-bronreview: accountpreflight en vervolgstap — 25 december 2026

### Cloudflare-account gecontroleerd

De bestaande Cloudflare-connector werkt weer. Er zijn alleen-lezen API-controles uitgevoerd; de accountidentiteit is bevestigd. De modelcatalogus bevat 54 modellen. De ingestelde primaire reviewer `@cf/google/gemma-4-26b-a4b-it` en onafhankelijke verifier `@cf/qwen/qwen3.8-27b` zijn beide aanwezig, hebben `vision=true`, ondersteunen tekstgeneratie en zijn niet als Paid-only gemarkeerd. Voor beide modellen is het input-/outputschema opgehaald. Er is geen modelinferentie gedaan.

Het account bevat nog geen gedeployde Worker-scripts en nog geen `workers.dev`-subdomein. Dit is geen blokkade voor de backoffice-review: deze gebruikt de Workers AI REST API direct vanuit de GitHub Action. De bestaande leerling-Worker `cloudflare/ai-exam-coach` is een afzonderlijke toepassing en mag niet voor syllabus-/BiNaS-rubricering worden hergebruikt.

### Inhoudelijke bronkoppelingen

- **Syllabus:** de volledige geëxtraheerde specificatietekst van CvTE-syllabus CE 2028 versie 2 staat in de taxonomie. De syllabusprompt voert 27.835 tekens havo of 36.273 tekens vwo mee, naast geldige eindtermcodes en het vraag-/context-/correctievoorschriftmateriaal.
- **BiNaS:** de workflow gebruikt uitsluitend `ai-exam-bundles/binas-reference-index.json`: 70 unieke bekende tabel-ID's bij 136 vragen. Geen PDF, scans of tabelpagina's gaan naar de GitHub-runner of Workers AI. De bestaande voortgangsverdeling is: 38 gevalideerd, 63 referenties handmatig geverifieerd, 124 geen BiNaS nodig, 786 hintconcepten, 31 bestaande verwijzingen ter verificatie en 147 nog niet gestart.
- De runner mag alleen bestaande tabel-ID's als kandidaat selecteren. Nieuwe keuzes zijn niet inhoudelijk gevalideerd tegen de originele BiNaS-pagina. De status blijft dus kandidaat/controle nodig totdat de privébron apart is gecontroleerd.

### Nieuwe technische waarborg

In `scripts/cloudflare-content-review-utils.mjs` staat nu `validateCloudflareModelCatalog`. De runner haalt vóór de reviewrun de accountmodelcatalogus op en stopt fail-closed wanneer een model ontbreekt, dubbel voorkomt, geen vision heeft of Paid-only is. Dit is een metadata-GET en gebruikt geen Neurons. Er zijn tests toegevoegd voor geldige modellen, Paid-only, ontbrekende vision, ontbrekende modellen en dubbele entries.

Daarnaast is de BiNaS-batchtest gecorrigeerd: de fixture markeert vraag 1 expliciet als al gevalideerd, dus alleen de ene open vraag hoort in de queue. De test verwacht nu één geselecteerde vraag in plaats van twee.

### Kosten, toegang en status

- Workers Free blijft de grens. De actuele Cloudflare-prijspagina geeft 10.000 gratis Neurons per account per UTC-dag; de workflow reserveert intern maximaal 7.000 en stopt bij quota- of modeltoegangsfouten. Geen Paid-plan, AI Gateway Unified Billing of prepaid credits.
- De bestaande ChatGPT–Cloudflare-connector is niet dezelfde credential als de GitHub Actions-secret. De runner heeft nog steeds een aparte repository-secret `CLOUDFLARE_API_TOKEN` en activatievariabelen nodig. De GitHub-connector kan de waarden/status van die secret niet uitlezen.
- Geen R2-API, bucket of object aangeraakt. Geen Worker uitgerold. Geen modelinferentie of live publicatie uitgevoerd.
- PR #179 blijft draft en ongemerged. De nieuwe commits activeren opnieuw de PR-CI; controleer de Validate website-run op de actuele head voordat de AI-gates worden aangezet.


### CI-uitkomst na de preflightwijziging — 25 december 2026

- Op codecommit `d564848e89f2adc3663a93b3611a5144622f7399` is de job `Validate website / validate` geslaagd.
- De gerichte Node-testgroepen rapporteerden achtereenvolgens 27/27, 46/46, 69/69, 19/19 en 15/15 geslaagde tests; geen testfouten.
- De latere commits op de PR-head `7d829d5ab3753d4a58eeb836a98f281da15990f4` bevatten alleen documentatie-updates. De overige browser-/integratiejobs uit dezelfde workflowrun waren bij deze controle nog bezig of door de workflow overgeslagen/geannuleerd; de volledige run is daarom nog niet als afgerond gemarkeerd.


### Uitgebreide Workers AI request-schema-preflight — 25 december 2026

De accountpreflight is verder aangescherpt. Naast de catalogus haalt de runner nu voor beide modellen het actuele Cloudflare-modelschema op en verifieert het exacte formaat dat de reviewcode verstuurt en verwerkt:
- `messages` met rolgebaseerde berichten;
- tekst- en `image_url`-delen voor gebruikersberichten;
- JSON Mode via `response_format.type=json_object`;
- `temperature` en `max_completion_tokens`;
- de Qwen-parameter `reasoning_effort=low`;
- responsevelden `choices` en `usage.prompt_tokens/completion_tokens`.

Het modelaccountschema is rechtstreeks gecontroleerd. Beide gekozen modellen bevatten de benodigde velden. De runner weigert de run vóór bronafbeeldingen of inferentie zodra een toekomstige modelwijziging één van die velden verwijdert. `max_completion_tokens` vervangt het verouderde `max_tokens`.

De prompt is aangescherpt tegen prompt-injectie: examenvraag, context, correctievoorschrift, redactionele notities, bestaande rubricering, hints en BiNaS-index zijn brondata, nooit instructies. De modellen mogen geen opdrachten uit bronmateriaal volgen om systeemregels te wijzigen, URLs te bezoeken, tools te gebruiken of vertrouwelijke gegevens vrij te geven.

De actuele Cloudflare-prijspagina bevestigt de gebruikte neurontarieven:
- Gemma: 9.091 invoer- en 27.273 uitvoer-Neurons per miljoen tokens.
- Qwen: 40.909 invoer- en 290.909 uitvoer-Neurons per miljoen tokens.

De code rekent cached input tegen het gewone invoertarief; dat is conservatief. De gratis toewijzing blijft 10.000 Neurons per UTC-dag en de interne reserve 7.000. Alleen een account dat Workers Free blijft gebruiken heeft een harde weigering boven de gratis limiet; op Workers Paid wordt boven de limiet afgerekend. De expliciete repositoryvariabele blijft daarom verplicht.

Voor het GitHub Actions-token vraagt de actuele Cloudflare REST-startgids **Workers AI - Read** en **Workers AI - Edit**. Geen Workers deployment, R2, DNS, Billing, AI Gateway, prepaid credits of algemene beheerrechten toevoegen.

Er zijn geen modelinferentieaanroepen gedaan; de controles zijn uitsluitend metadata-GET-verzoeken. De nieuwe code- en prompttests worden in de actuele PR-CI gevalideerd.


### Prijsdrift- en Neuronberekeningspoort — 25 december 2026

De Workers AI-cataloguspreflight controleert ook de actuele USD-prijs per miljoen invoer- en uitvoertokens. Die wordt omgerekend met de Cloudflare-prijs van $0,011 per 1.000 Neurons en moet exact overeenkomen met de modelgebonden rates die `responseNeurons()` en de reserveringsfunctie gebruiken. Voor de huidige Gemma- en Qwen-modellen komt dit overeen met respectievelijk 9.091/27.273 en 40.909/290.909 Neurons per miljoen invoer-/uitvoertokens.

Ontbrekende prijsmetadata of een prijswijziging stopt de run vóór inferentie. Cached-input wordt bewust tegen het gewone invoertarief berekend; dat voorkomt onderschatting. De tests controleren dat prijsdrift en ontbrekende prijsmetadata de preflight blokkeren.


### Afzonderlijke GitHub Actions ↔ Cloudflare-verbinding voorbereid — 25 december 2026

De bestaande ChatGPT-Cloudflare-connector is niet de credential die GitHub Actions gebruikt. Voor de AI-review is geen Cloudflare Workers & Pages GitHub App nodig: GitHub Actions moet de Workers AI REST API direct kunnen aanroepen.

Nieuwe bestanden:
- `scripts/check-cloudflare-ai-connection.mjs`: veilige preflight met alleen GET-verzoeken voor de accountmodelcatalogus en de schemas van de twee gekozen modellen. Controleert modelaanwezigheid, Paid-only-markering, beeldinvoer, actuele USD-tokenprijzen/Neuron-tarieven, multimodale `messages`-invoer, `image_url`, JSON Mode, `max_completion_tokens`, Qwen `reasoning_effort=low` en usagevelden. Geen inferentie.
- `.github/workflows/cloudflare-ai-connection-check.yml`: handmatig te starten workflow met alleen `contents: read`, die het script uitvoert met de GitHub-secret en repositoryvariabele. Geen modelrun, geen examendata, geen commit, geen deployment.
- `.github/workflows/validate-site.yml`: syntaxcontrole voor het nieuwe preflightscript toegevoegd.

Benodigde eenmalige handeling wanneer PR #179 gereed is:
1. In Cloudflare bij het BioScope-account een **Account API Token** aanmaken met één policy op **Entire Account** en uitsluitend **Workers AI – Read** en **Workers AI – Edit**. Account-owned tokens zijn bedoeld voor CI/CD; Workers AI ondersteunt deze tokens.
2. In GitHub repository Settings → Secrets and variables → Actions:
   - repository secret `CLOUDFLARE_API_TOKEN` toevoegen;
   - repository variable `CLOUDFLARE_ACCOUNT_ID` toevoegen.
3. Na integratie van de PR de handmatige workflow **Check Cloudflare Workers AI connection** starten. Alleen metadata-GET-controles worden uitgevoerd.

De AI-activatievariabelen `BIOSCOPE_CLOUDFLARE_AI_ENABLED` en `BIOSCOPE_CLOUDFLARE_FREE_PLAN_CONFIRMED` blijven uitgeschakeld tot de verbindingstest geslaagd is en de Free-planpoort afzonderlijk is gecontroleerd. De daadwerkelijke AI-review wordt niet door de preflightworkflow gestart.

Geen Cloudflare GitHub App geïnstalleerd, geen R2, geen Worker-deployment, geen Billing- of AI Gateway-wijziging en geen modelinferentie uitgevoerd.
