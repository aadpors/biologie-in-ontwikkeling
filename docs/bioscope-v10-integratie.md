# BioScope v11 — geïntegreerde docentbibliotheek

## Paginaopbouw

- `index.html` is de nieuwe BioScope-startpagina op basis van het goedgekeurde ontwerp. De drie pijlers zijn Verdiepen, Verbinden en Oefenen. De leerlingkaart verwijst rechtstreeks naar de bestaande examentrainer; de docentkaart opent de geïntegreerde publicatiebibliotheek.
- `bibliotheek.html` is de BioScope-docentomgeving. De pagina gebruikt de gedeelde BioScope-navigatie, paginakop, typografie, kleuren, ruimteverdeling en voettekst. Het is een gewone zelfstandige pagina, geen iframe.
- `assets/css/bioscope-shell.css` bevat de gedeelde ontwerpregels voor de startpagina en de docentbibliotheek. De specifieke publicatiebediening en kaartweergave blijven in de bibliotheek behouden.

## Wetenschappelijke en pedagogisch-didactische inhoud

De bibliotheek laadt de gegevens nog steeds uit `publicaties.json`. De twee bestaande onderdelen blijven beschikbaar:
- vakinhoudelijke wetenschap, met filters op periode, onderzoekstype, biologisch hoofdthema, niveau, bewijssterkte, curriculumrelevantie, lesrol en thematische cluster;
- pedagogiek en didactiek, met de bestaande filters voor periode, taal, brontype en thema.

Ook behouden:
- de publicatiekaarten met samenvatting, aansluiting op de examenstof en betekenis voor de lespraktijk;
- bronkwaliteit, bewijssterkte en curriculum-/onderwijsrelevantie als afzonderlijke indicatoren;
- artikel-, DOI- en PDF-links;
- anonieme Supabase-authenticatie en gezamenlijke relevantiefeedback, inclusief totalen en doelgroepkeuze;
- de versiecontrole voor het verversen van de gepubliceerde bibliotheek.

## Examentrainer buiten deze wijziging

`examenoefenen.html` is in deze ontwikkelstap niet herontworpen. Het bestand is teruggezet naar exact dezelfde inhoud als op `main`. De bestaande vraagdata, vraag- en contextfragmenten, correctievoorschriften, pdf's en interacties blijven buiten de scope. De startpagina verwijst met de leerlingkaart rechtstreeks naar deze bestaande pagina.

## Gegevens en paden

Geen publicatie- of examendatabase is verplaatst of hernoemd. De bestaande bestanden blijven staan, waaronder:
- `publicaties.json`;
- `exam-open.json`, `exam-mcq.json` en `exam-contexts.json`;
- `scripts/cv-snippets.json`, `exam-snippets/` en `examens/`.

## Validatie

- `scripts/validate-site.mjs`: valideert de gegevensbestanden, afbeeldingsverwijzingen, gedeelde BioScope-opmaak en JavaScript-syntaxis.
- `scripts/audit-library.mjs`: controleert de publicatiefilters en metadata.
- `tests/homepage-browser-test.cjs`: controleert de startpagina, de directe docentroute, publicatieaantallen, filters en desktop-/mobiele weergave.
- `tests/examenoefenen-browser-test.cjs`: bestaande zelfstandige regressietest voor de examentrainer; niet gewijzigd als onderdeel van de bibliotheekintegratie.

De wijzigingen staan op `ontwikkeling/bioscope-v11-geintegreerd` en zijn nog niet gepubliceerd. `main` en de live website blijven ongewijzigd totdat deze versie na succesvolle tests wordt samengevoegd.
