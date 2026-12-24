# Cloudflare-verwerkingsstraat voor examenvragen

## Doel

De gebruiker levert geen batches aan en hoeft geen terugkerende opdrachten te starten. GitHub Actions beheert de wachtrij en hervat de verwerking. Cloudflare Workers AI voert de inhoudelijke modelstappen uit. De keten verwerkt de bestaande vragen en start daarna automatisch na iedere Examenverwerker-publicatie.

## Voorgestelde opzet

1. De bestaande workflow `.github/workflows/publish-examenoefenen.yml` bouwt de actuele oefendataset en complete bronbundels.
2. Een aparte content-reviewworkflow start na een succesvolle publicatie en periodiek om resterende items te hervatten.
3. `scripts/create-review-batch.mjs` kiest intern de volgende volledige contextgroepen en controleert manifest, fingerprint en bundelhash.
4. Workers AI Gemma 4 maakt een rubricering of BiNaS-kandidaat.
5. Een tweede model, Qwen 3.8, controleert de inhoudelijke redenering, brontrouw, ongeldige codes, hints en uitzonderingen.
6. Een lokale validator controleert de vraag-ID, fingerprint, exacte CE-2028-codes, specificatiereferenties, JSON-schema, tabel-ID's en de aanwezigheid van precies twee hintstappen.
7. Alleen een resultaat dat door beide modelstappen en alle deterministische tests komt, mag naar de volgende verwerkingsstatus. Onenigheid, bronproblemen, twijfel en ontbrekende informatie gaan naar `control_required`. De rest van de wachtrij loopt door.

Modellen mogen nooit zelf hun eigen uitkomst als onafhankelijk gecontroleerd aanmerken. De tweede modelstap ontvangt de eerste beoordeling en moet actief proberen die te weerleggen. Elke beslissing wordt gekoppeld aan modelversie, promptversie, broncommit, sourceFingerprint en bundelhash.

## Modellen en gratis quota

Primaire kandidaat: `@cf/google/gemma-4-26b-a4b-it` (tekst, beeld, Nederlands, structured JSON).
Onafhankelijke controle: `@cf/qwen/qwen3.8-27b` (tekst en beeld, function calling, zero-data-retention).

De Cloudflare-prijsdocumentatie van 23 december 2026 vermeldt 10.000 gratis Workers AI-neurons per dag. Op Workers Free worden nieuwe verzoeken na het bereiken van dat tegoed geweigerd. Op Workers Paid wordt het gebruik boven het tegoed afgerekend. Het dagelijkse tegoed is accountbreed, niet per model of Worker. De workflow moet daarom een conservatief intern budget van maximaal 7.000 geschatte neurons hanteren en nooit billing activeren of upgraden. Cloudflare blijft de uiteindelijke harde quota-grens.

De gratis modelcatalogus is gewijzigd in 2026. De gekozen modellen staan niet in de actuele lijst van modellen die expliciet een Workers Paid-plan vereisen. Controleer hun beschikbaarheid opnieuw vóór activering.

## Geen leerling-AI

Deze workflow is uitsluitend een interne inhoudsverwerker. Hij gebruikt niet de leerling-API, student-authenticatie, Supabase, leerling-ID's of voortgangsgegevens. De bestaande leerling-Worker blijft uitgeschakeld. Een inhoudelijke reviewrun is geen vrijgave van de leerling-AI.

## R2 — bewust buiten de eerste implementatie gehouden

**Er wordt op dit moment geen R2 gebruikt.** De Cloudflare-accountcontrole liet geen R2-buckets zien. Er is geen bucket aangemaakt, geen objectlijst gelezen, geen bestand geüpload of opgehaald, en geen R2-binding of publieke URL aangemaakt.

De volledige BiNaS 7-PDF staat privé in de bestandsbibliotheek van de gebruiker. Het bestand is circa 80 MB en bestaat grotendeels uit scanbeelden. De Cloudflare AI-workflow kan daar niet rechtstreeks bij. Zonder een privébron voor de exacte BiNaS-pagina kan het model uitsluitend werken met de bestaande eigen tabel-ID-index en eerdere BioScope-notities. Een daaruit afgeleide nieuwe tabelkoppeling blijft een **kandidaat**, niet een inhoudelijk geverifieerde BiNaS-koppeling. Een vraag die tabelinhoud nodig heeft, mag daarom niet automatisch de status `validated` krijgen.

Cloudflare vermeldt dat voor het eerste gebruik van R2 een R2-abonnement via de checkout moet worden geactiveerd. De standaard opslagklasse bevat maandelijks 10 GB-maand opslag, 1 miljoen Class-A- en 10 miljoen Class-B-bewerkingen gratis, maar gebruik boven die grenzen kan worden afgerekend. Een gratis tegoed is geen harde bestedingsstop. Omdat de billingstatus met de huidige accountkoppeling niet leesbaar is, wordt geen R2-abonnement geactiveerd en geen BiNaS-PDF geüpload.

Als later afzonderlijk voor R2 wordt gekozen, is de minimale opzet: één private bucket, één bronobject, public access uit, geen custom domain, geen `r2.dev`, geen lifecycle-transities, geen objectreplicatie, geen kopieën in GitHub en alleen gerichte reads van de noodzakelijke pagina-objecten. Eerst moeten abonnement en verwachte kosten afzonderlijk worden bevestigd. Tot dat moment blijft BiNaS-verificatie op indexniveau begrensd.

## Geen geheime sleutels in de repository

Een geautomatiseerde GitHub Actions-run heeft één Cloudflare API-token nodig met uitsluitend Workers AI-toegang (geen R2, DNS, Workers deployment of billing-rechten). Plaats dit als GitHub Actions secret `CLOUDFLARE_API_TOKEN`. De account-ID is een Actions variable `CLOUDFLARE_ACCOUNT_ID`.

De workflow blijft geblokkeerd totdat beide expliciete repository variables zijn ingesteld:
- `BIOSCOPE_CLOUDFLARE_AI_ENABLED=true`
- `BIOSCOPE_CLOUDFLARE_FREE_PLAN_CONFIRMED=true`

De tweede variabele is een bewuste bevestiging dat het account op Workers Free staat en niet op Workers Paid. De huidige connector kan de billingstatus niet uitlezen. Zonder de secret én beide variabelen doet de workflow geen modelaanroep.

## Daglimiet en herstel

- Maximaal 7.000 geschatte neurons per UTC-dag voor deze contentreview; overige 3.000 blijven reserve.
- Sequentiële modelaanroepen, geen parallelle modelcalls.
- Geen automatische retry bij quota-, betaalplan-, capaciteits- of onbekende API-fouten.
- HTTP 429 / quota exhausted / 403 paid-only: run stopt zonder statusgoedkeuring; de volgende geplande run probeert na de reset opnieuw.
- Elke succesvolle vraaguitkomst wordt fingerprint-gebonden opgeslagen voordat de volgende vraag wordt gestart.
- Concurrency lock voorkomt dubbele runs.
- Ongewijzigde fingerprints worden overgeslagen; gewijzigde examenbronnen gaan opnieuw door de queue.

## Publicatie- en kwaliteitsgrenzen

- Syllabus: alleen actieve CvTE havo/vwo 2028 versie 2 voor CE; geen SLO-indeling vanaf 2029.
- Vwo A15/A16-broninconsistentie gaat naar `control_required`; niet automatisch toewijzen.
- Havo P4.4 blijft de officiële P4-specificatie met crosswalk F2; geen verzonnen F2.4.
- BiNaS: alleen tabel-ID's en door BioScope geschreven hints; nooit tabeltekst, scans, afbeeldingen, waarden of PDF-fragmenten in GitHub, modeluitvoer of de oefenmodule.
- Zonder exacte BiNaS-paginabron wordt een tabelkeuze niet als volledig gevalideerd gepresenteerd.
- Bestaande CV's en officiële aanvullingen blijven leidend.
- Leerling-AI blijft losstaan en uitgeschakeld totdat een aparte modelkwaliteits- en vrijgaveprocedure is afgerond.

## Actuele implementatiestatus (24 december 2026)

- GitHub-reviewbatchplanner in draft PR #179 aanwezig; unit- en integratievalidatie op eerdere head geslaagd.
- Workers AI API is bereikbaar getest met uitsluitend een korte synthetische prompt van 11 tokens. Geen examendata en geen afbeeldingen verstuurd.
- De huidige account heeft nog geen Workers-script en geen workers.dev-subdomein; voor de geplande rechtstreekse REST-aanroep is geen Worker-deployment nodig.
- R2-bucketlijst was leeg; geen R2-mutaties uitgevoerd.
- Billingstatus kon via de huidige Cloudflare-koppeling niet worden uitgelezen.
- De content-reviewworkflow, machine-reviewstatussen en automatische toepassing op de registers zijn nog niet geïmplementeerd of geactiveerd.
\n\n### Modelkeuze en EU-voorwaarden\n\nLlama 4 multimodale modelrechten zijn volgens Meta beperkt voor ontwikkelaars die in de Europese Unie gevestigd zijn. Daarom wordt Llama 4 Scout niet gebruikt. De onafhankelijke vision-verifier is Qwen 3.8 (`@cf/qwen/qwen3.8-27b`), waarvan Cloudflare vision en zero-data-retention vermeldt. De interne beeldtokenreserve is 8.192 tokens per afbeelding; de echte tokens/neuron-usage wordt na iedere modelaanroep uit de API-response vastgelegd. De officiële Cloudflare-prijspagina noemt voor Qwen 3.8 40.909 neurons per miljoen inputtokens en 290.909 per miljoen outputtokens.\n