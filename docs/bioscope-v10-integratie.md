# BioScope v10-integratie

## Structuur

- `index.html` is de nieuwe BioScope-startpagina en bevat de leerling- en docentomgeving op basis van het goedgekeurde ontwerp v10.
- `bibliotheek.html` bewaart de bestaande wetenschappelijke en pedagogisch-didactische bibliotheek als afzonderlijke module. De inhoud wordt geladen uit `publicaties.json`; de bestaande filters, kwaliteitsindicatoren, DOI-/bronlinks, anonieme Supabase-authenticatie en relevantiefeedback zijn behouden.
- `examenoefenen.html` blijft de bestaande examenomgeving. Deze wordt in de leerlingomgeving ingebed en blijft daarnaast rechtstreeks bereikbaar. Het iframe ontvangt via een same-origin `postMessage` de benodigde hoogte, zodat geen geneste scrollbalk nodig is.

## Gegevens en bestanden

De integratie verplaatst of hernoemt de onderliggende examendata niet. De bestaande routes blijven gelden:

- `publicaties.json`
- `exam-open.json`
- `exam-mcq.json`
- `exam-contexts.json`
- `scripts/cv-snippets.json`
- `exam-snippets/`
- `examens/`

De inhoudelijke examendatabase en de afbeeldingen worden rechtstreeks door de bestaande examenomgeving geladen. De wetenschappelijke bibliotheek blijft haar bestaande Supabase-project gebruiken.

## Nog in ontwikkeling

De volgende onderdelen zijn bewust zichtbaar gebleven als toekomstige onderdelen, zonder te suggereren dat ze al volledig functioneren:

- opgeslagen oefensets en leerlingvoortgang;
- curriculumverkenner en contextkoppelingen;
- docent-opgavenbouwer en het delen van oefensets.

## Validatie

- `scripts/validate-site.mjs` controleert de publicatiedatabase, de examendata, alle gekoppelde afbeeldingen en de JavaScript-syntaxis van de drie pagina's.
- `scripts/audit-library.mjs` controleert filters en metadata op `bibliotheek.html`.
- `tests/homepage-browser-test.cjs` controleert de BioScope-startpagina, de ingebedde examenomgeving en de bibliotheekfilters.
- `tests/examenoefenen-browser-test.cjs` blijft de examenomgeving afzonderlijk testen.

Deze integratie staat op de ontwikkelbranch `ontwikkeling/bioscope-v10-werkend` en is nog niet naar `main` gemerged. Publicatie op GitHub Pages volgt pas na een geslaagde controle en het samenvoegen naar `main`.
