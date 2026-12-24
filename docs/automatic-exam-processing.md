# Automatische examenvakverwerking — gewenste eindwerking

De gebruiker hoeft nooit zelf batches te maken of aan te leveren. Batches zijn uitsluitend een interne technische maatregel.

## 1. Bestaande oefenvragen automatisch verwerken

Een initiële backfill verwerkt alle vragen die al in de huidige BioScope-oefenmodule staan:
- toets iedere vraag aan de actieve CvTE-syllabi biologie havo/vwo 2028 versie 2;
- controleer bestaande en ontbrekende BiNaS 7-verwijzingen;
- maak waar relevant vraaggerichte hints en registreer waar BiNaS niet nodig is;
- controleer context, vraagbeeld, correctievoorschrift en officiële aanvulling samen;
- verwerk intern in kleine contextgroepen, zonder dat de gebruiker die ooit kiest.

## 2. Nieuwe Examenverwerker-vragen automatisch verwerken

Bij iedere nieuwe of gewijzigde synchronisatie naar `data/examenverwerker-sync`:
1. de bestaande publicatieworkflow bouwt en valideert de nieuwste oefendataset en AI-bronbundels;
2. de reviewwachtrij vergelijkt vraag-ID's en sourceFingerprints met de laatst verwerkte versie;
3. alleen nieuwe of gewijzigde bronnen worden opnieuw beoordeeld;
4. de interne worker verwerkt automatisch volledige gedeelde contextgroepen;
5. onafhankelijke inhoudscontrole en deterministische tests valideren de uitkomsten;
6. machine-verified resultaten komen automatisch in de volgende oefenmodulebuild; uitzonderingen worden apart vastgelegd als `control_required`.

Geen terugkerende opdracht of batchaanlevering door de gebruiker.

## 3. Interne status per vraag

- `pending`: wacht op verwerking.
- `claimed`: tijdelijk opgepakt met lease/timeout, zodat een gecrashte run kan worden hervat.
- `review_candidate`: modeluitvoer gereed, nog niet gevalideerd.
- `machine_verified`: onafhankelijke reviewer en deterministische controles geslaagd.
- `control_required`: bronnen onleesbaar, inhoudelijke onenigheid of onzekere koppeling.
- `published`: machine-verified inhoud zit in de actuele oefenmodule.

Elke beoordeling wordt gebonden aan de sourceFingerprint, bundelhash, broncommit, model- en promptversie. Bij een time-out of quota-fout blijft de vraag open. Alleen gewijzigde vragen worden opnieuw verwerkt. Een model mag nooit op basis van zijn eigen antwoord direct `machine_verified` toekennen.

## 4. Aansluiting op huidige GitHub-workflow

`.github/workflows/publish-examenoefenen.yml` start al bij pushes naar `data/examenverwerker-sync` en controleert iedere 15 minuten of publicatie nodig is. Deze workflow bouwt en publiceert de oefendataset en AI-bronbundels, maar voert nu nog geen inhoudelijke AI-rubricering of BiNaS-review uit.

De nieuwe verwerking moet direct achter deze workflow komen:
- één initiële backfill van de bestaande 1.189 vragen;
- automatisch starten na iedere geslaagde Examenverwerker-sync/publicatie;
- openstaande items periodiek hervatten;
- contextgroepen bijeenhouden, concurrency-locks toepassen en dubbel werk voorkomen;
- uitsluitend machine-verified resultaten publiceren; uitzonderingen blijven buiten de leerlingomgeving.

GitHub Actions standard runners zijn voor deze openbare repository gratis. GitHub Actions kan dus de scheduler/queue-orkestrator zijn, maar bevat zelf geen inhoudelijk AI-model.

## 5. Google: bruikbaar voor inhoud, niet volledig automatisch op Basic

Antigravity Remote Agents zijn op persoonlijke accounts ook gratis beschikbaar en kunnen GitHub en Google Drive als resources koppelen. Ze zijn geschikt voor een omvangrijke backfill terwijl de eigen pc uit staat.

De actuele Remote Agents-documentatie vermeldt echter dat terugkerende cloudautomatiseringen (scheduled automations) Google AI Pro/Ultra of een geschikt zakelijk plan vereisen; ze zijn niet inbegrepen bij Free of Google AI Plus. De gratis Antigravity-route kan dus wel helpen met een gestart langlopend werk, maar levert niet de gewenste gratis automatische GitHub-sync-trigger.

De Gemini Developer API heeft een gratis gebruiksniveau, maar Google verbiedt gebruik van de API als onderdeel van een website/app/service die gericht is op of waarschijnlijk wordt gebruikt door minderjarigen. Omdat BioScope door leerlingen onder 18 kan worden gebruikt, gebruiken we deze API niet zonder expliciete bevestiging dat een strikt interne contentvoorbereidingsroute buiten die beperking valt.

## 6. Afgebakende gratis AI-kandidaat: Cloudflare Workers AI

De gebruiker heeft bevestigd dat zijn Cloudflare-account Workers Free gebruikt en toestemming gegeven om Workers AI voor de interne contentreview te gebruiken. De actuele prijspagina vermeldt 10.000 neurons per account per UTC-dag. Op Workers Free worden verdere inferenceverzoeken na het bereiken van de limiet geweigerd; er is geen betaalde overloop. Het tegoed is accountbreed, dus ander Workers AI-gebruik telt mee. Het model `@cf/google/gemma-4-26b-a4b-it` ondersteunt tekst en beeld.

Een aparte backoffice-reviewworkflow gebruikt GitHub Actions voor events en planning, met Workers AI alleen voor inhoudelijke beoordeling. Geen leerling-Worker-deployment of leerlingverkeer. Een interne reserveringslimiet van 7.000 neurons is een extra voorzichtigheidsmarge, geen exacte garantie voor werkelijk verbruik. De harde kostenbeveiliging is dat het account Workers Free blijft en Cloudflare verdere verzoeken na de gratis limiet weigert. Nooit upgraden, betaalde overages activeren of betaalde modellen gebruiken. Stop bij quota-, betaalplan- of onbekende API-fouten en hervat pas na de UTC-reset.

De gebruiker heeft expliciet verzocht zeer voorzichtig met R2 te zijn. Deze route gebruikt R2 niet.

## 7. BiNaS en kwaliteitsgrenzen

- De BiNaS 7-PDF blijft uitsluitend in privé-opslag. Een worker haalt alleen de voor de actieve vraag benodigde pagina-/tekstfragmenten op; geen volledige PDF of scan in GitHub of modeloutput.
- De actieve syllabusbron is CvTE havo/vwo 2028 versie 2 voor CE; geen uitgestelde SLO-programma-indeling vanaf 2029.
- Geen geforceerde BiNaS-tabel bij vragen waar die niet rechtstreeks helpt.
- Modeluitvoer wordt tegen vraagbeeld, gedeelde context, CV, aanvullingen, syllabusindex en BiNaS-bron gecontroleerd.
- Een onleesbare bron, afwijkende fingerprint of inhoudelijke onenigheid leidt tot `control_required`; de rest van de wachtrij gaat door.
- De leerling-AI blijft losstaan van deze interne contentreview en blijft uitgeschakeld totdat een afzonderlijke vrijgaveprocedure dit toestaat.

## 8. Beslispunt voor volledig automatisch draaien

Google Antigravity Free biedt niet de vereiste gratis cloudplanning. De Gemini API is niet zonder voorwaardenbevestiging geschikt vanwege de minderjarigenrestrictie. De technisch passende kandidaat voor automatisch verwerken op GitHub-sync-events zonder abonnement is daarom een afzonderlijke Workers AI-backofficeworker met een harde gratis daglimiet.

Deze kandidaat wordt niet stilzwijgend aangezet: de gebruiker heeft eerder gevraagd Cloudflare minimaal te belasten.