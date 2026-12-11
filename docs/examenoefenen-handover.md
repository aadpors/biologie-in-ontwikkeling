# Handover — nieuwe BioScope-examenoefenmodule

Laatst bijgewerkt: 11 december 2026

## Doel en status

De nieuwe examenoefenmodule wordt als zelfstandige BioScope-module gebouwd. De bestaande oude oefenomgeving en de exports `exam-open.json` en `exam-mcq.json` zijn geen runtimebron voor deze herbouw. De wetenschappelijke bibliotheek en BioScope v11 blijven behouden.

- Werkbranch: `bouw/examenoefenen-v13-brondata-clean`
- Review: [PR #49 — Herbouw examenoefenmodule op Examenverwerker 0.19](https://github.com/aadpors/biologie-in-ontwikkeling/pull/49)
- PR-status: draft; niet samenvoegen en niet live publiceren vóór volledige validatie en visuele beoordeling.
- Vastgezette Examenverwerker-broncommit: `5d97a346394848f0079e6dd48cc83abf8022c629`
- Runtimebestand: `exam-data/bioscope-2023-2026.json`
- Datasetversie na correctie: `2026-12-11-v10`

## Gecontroleerde dataset

- 16 examens: havo en vwo, 2023–2026.
- 691 vragen en antwoordmodellen.
- 346 contextfragmenten samengevoegd tot 97 logische contextgroepen.
- 691 definitieve vraagafbeeldingen.
- 519 vragen thematisch ingedeeld; 172 vragen uit 2023 blijven expliciet ongeclassificeerd.
- 93 van de 93 gesloten interacties hebben een brongecontroleerde antwoordvorm en een bevestigd aantal onderdelen.
- 19 bronverschillen tussen vraagtype en antwoordtype blijven als auditmetadata behouden.
- 16 opgaven-PDF's, 16 correctievoorschriften, 2 aanvullingen en 2 uitwerkbijlagen.

## Laatste wijziging: VWO 2026-II vraag 32

De eerdere geselecteerde afbeelding `selected-question-32.png` bevatte alleen de instructie en niet de drie uitspraken. In dezelfde vastgezette broncommit is de complete variant `selected-question-32-f9ffffbe536a.png` gevonden en visueel gecontroleerd. De builder-override en runtime-dataset zijn aangepast. De browserregressietest controleert nu de exacte bestandsnaam en een minimale afbeeldingshoogte.

Deze wijziging raakt de brondata of officiële antwoordmodellen niet; alleen de geselecteerde afbeeldingsvariant is gecorrigeerd.

## Validatie

De vorige versie v9 is op workflowrun #3296 volledig gevalideerd: reproduceerbare builderbytevergelijking, sitevalidator, homepage-Chromium en module-Chromium. De v10-correctie is nog niet door CI gevalideerd. Wacht op de nieuwe workflowrun en controleer de desktop-/mobiele screenshots en de test van VWO 2026-II vraag 32.

## Volgende stappen

1. Controleer de nieuwe CI-run voor builderreproduceerbaarheid, sitevalidator en beide Chromium-tests.
2. Bekijk de desktop- en mobiele screenshots als artifact; controleer expliciet VWO 2026-II vraag 32.
3. Voer een bredere visuele controle uit van contextgroepen, afbeeldingsselecties, filters, PDF-links, antwoordopslag en zelfcontrole.
4. Maak een afzonderlijke preview beschikbaar die niet de live BioScope-site vervangt.
5. Werk dit bestand en de PR-beschrijving bij na iedere relevante wijziging of validatieronde.

## Veiligheidsgrenzen

- Geen merge naar main en geen livepublicatie zonder afzonderlijke expliciete afrondingsbeslissing.
- Geen wijzigingen aan de vastgezette Examenverwerker-broncommit.
- Geen automatische nakijking van open of gesloten antwoorden; alleen eenduidige antwoordletters worden automatisch beoordeeld.
- Ongeclassificeerde vragen uit 2023 niet voorzien van gegokte thema's of concepten.
