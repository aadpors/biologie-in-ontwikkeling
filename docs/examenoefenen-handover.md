# Handover — BioScope examenoefenen en Examenverwerker

Laatst bijgewerkt: 15 december 2026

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

- Geen database, bron-PDF's, examenevidence of leerdataset verwijderen bij programmupdates.
- Geen syncbranch mergen naar `main`.
- Geen publicatie van examens zonder docentbevestigde rubricering en geslaagde eindcontrole.
- Geen automatische nakijking van open antwoorden; alleen eenduidige antwoordletters kunnen automatisch worden beoordeeld.
- Geen ongecontroleerde syllabusjaren of eindtermen invullen.

## Lopende vervolgcorrecties — PR #55 (14 december 2026)

De actieve vervolgbranch is `fix/examenverwerker-vaste-github-verbinding`; PR [#55](https://github.com/aadpors/biologie-in-ontwikkeling/pull/55) blijft open en is niet naar `main` gemerged.

- Versiebron `examenverwerker/0.19/examenverwerker/__init__.py` staat nu op **0.19.46**. Alle startbestanden en pakketmetadata lezen deze bron dynamisch.
- Regressiecorrectie: endpoint accepteert bestaande hex-examen-ID's van 12 t/m 32 tekens. De test voor het concrete bestaande ID `04315bb45dd3ca224cf1` controleert nu de echte PNG-signatuur.
- De portable release is gebouwd uit commit `5e0402b0a87ac10d002be53812d53abd6bd8c181` op de PR-branch. De ZIP bevat 36 bestanden, heeft een geldige ZIP-integriteit en bevat in `examenverwerker/__init__.py` expliciet `__version__ = "0.19.46"`.
- Portable artifact: [workflowrun #49401752190](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49401752190), artifact-ID `16811899317`, naam `examenverwerker-0.19.46-portable`, 370.948 bytes. SHA-256: `d39cd18469a4020ca4deb9d98a24105ba15db9f04e866f1a7b3386fba9711fcb`.
- De volledige Examenverwerker-workflow is geslaagd: Python-tests, JavaScript-syntax, echte VWO-diagnose, Windows-startcontrole en portable pakketbouw.
- Websitevalidatie is volledig geslaagd, inclusief publicatiedata, dataset-/afbeeldings-/bijlagevalidatie, bibliotheekrelevantie-audit, verborgen beheerinterface en Chromium-homepageproef.
- De volledige praktische Chromium-proef van de herbouwde examenoefenmodule is eveneens geslaagd; de examendata is opnieuw opgebouwd en alle vraag-, context-, CV- en bijlagekoppelingen zijn gecontroleerd. De snippet-renderworkflow is ook geslaagd.
- De workflowstatus is daarmee groen. Er is geen fout of lopende CI-controle meer op deze commit.
- PR #55 blijft open en niet gemerged. `main` is niet gewijzigd.

### Belangrijke gebruiksbeperking vóór samenvoegen

Het portable pakket is technisch gebouwd en gecontroleerd, maar nog niet veilig te starten zolang de PR niet is samengevoegd: de bestaande automatische programmaupdateketen haalt bestanden van `main`. Bij direct starten kan de oudere versie op `main` de 0.19.46-programmabestanden terugzetten. De gebruiker moet daarom wachten met `start.bat` totdat PR #55 bewust is samengevoegd en de eerste updateketen opnieuw is gecontroleerd.

### Nog open

1. Gebruiker beslist expliciet of PR #55 naar `main` mag worden samengevoegd. Geen merge zonder die toestemming.
2. Na eventuele merge: controleer de mergecommit, start de volledige CI opnieuw op de nieuwe `main`-basis en bouw/controleer het definitieve pakket.
3. Laat de gebruiker de nieuwe installatie in een aparte Windows-map testen; controleer daarna herstel, synchronisatie en behoud van bestaande data.
4. PR #54 (afgeschermde beheeromgeving) blijft afzonderlijk open en mag pas worden gemerged na de echte browserlogin- en autorisatietest door de gebruiker.
