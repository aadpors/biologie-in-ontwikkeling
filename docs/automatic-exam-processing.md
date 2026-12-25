# Automatische examenvakverwerking — gewenste en geïmplementeerde route

De gebruiker hoeft nooit zelf batches te maken of aan te leveren. Batches zijn uitsluitend een interne technische maatregel.

## 1. Huidige dataset en doelen

De initiële backfill betreft de 1.189 examenvragen die in de oefenmodule zijn opgenomen. De verwerking moet:
- iedere vraag rubriceren aan de hand van de actuele CvTE-syllabi biologie havo/vwo 2028 versie 2 voor CE;
- bestaande BiNaS 7-verwijzingen en hintstappen controleren en ontbrekende relevante hints opstellen;
- vraag, gedeelde context, afbeeldingen, officieel correctievoorschrift en aanvullingen als één bron beoordelen;
- volledige contextgroepen bijeenhouden;
- uitsluitend nieuwe of gewijzigde bronnen opnieuw verwerken op basis van vraag-ID, sourceFingerprint en bundelhash.

De gebruiker bedient geen batches. De workflow selecteert en hervat ze zelfstandig.

## 2. Automatische triggers

De draft-implementatie staat in .github/workflows/cloudflare-ai-content-review.yml:
- na een succesvolle Publish reviewed exams to BioScope-run op main of data/examenverwerker-sync;
- periodiek iedere zes uur om resterende items te hervatten;
- handmatig via workflow_dispatch voor beheer/herstel.

De workflow gebruikt GitHub Actions als scheduler en wachtrij. Workers AI wordt uitsluitend gebruikt voor interne inhoudsreview; er is geen aparte leerling-Worker nodig.

## 3. Verwerking en kwaliteitscontrole

- scripts/create-review-batch.mjs controleert de identieke vraag-ID-verzamelingen in manifest, rubricering en BiNaS-register.
- Iedere kandidaat wordt gecontroleerd op sourceFingerprint, volledige SHA-256-bundelhash en overeenkomst tussen manifest en bronbundel.
- Gedeelde contextgroepen blijven bijeen; er worden maximaal acht vragen per interne run geselecteerd, zonder groepen te splitsen.
- Tekstuele vragen zonder afbeeldingen mogen gewoon worden beoordeeld. Als een bundel wel afbeeldingen declareert maar die niet veilig bereikbaar zijn vanaf de goedgekeurde GitHub-bron, wordt de vraag control_required; ontbrekend beeldbewijs wordt niet stilzwijgend genegeerd.
- De primaire modeluitvoer wordt deterministisch gevalideerd tegen de actieve syllabus-taxonomie of BiNaS-tabelindex. Rationale, bewijs, tabelmotivering en hintstappen moeten aan minimale inhoudelijke lengtes voldoen; ontbrekende Cloudflare usage metadata blokkeert de run.
- Een tweede model controleert de uitkomst onafhankelijk. Een ontbrekende reviewer-rationale, gemelde onzekerheid, afwijkende vraag-ID/fingerprint of inhoudelijk bezwaar blokkeert automatische verificatie.
- Alleen machine_verified syllabusresultaten en expliciete machine_verified_no_binas_needed-beslissingen kunnen automatisch worden verwerkt. Nieuwe BiNaS-tabelkeuzes blijven kandidaten totdat de exacte privé-BiNaS-pagina afzonderlijk is gecontroleerd.
- Uitzonderingen worden als control_required vastgelegd. Een time-out, quota- of API-fout stopt of stelt de run uit; de bron wordt niet als geslaagd gemarkeerd.

## 4. Publicatie en hervatten

Na een geslaagde review past scripts/apply-cloudflare-content-review.mjs de fingerprint-gebonden registers aan. De workflow commit uitsluitend:
- scripts/exam-programme-rubricering.json;
- ai-exam-bundles/editorial-overrides.json;
- ai-exam-bundles/binas-review-progress.json;
- ai-exam-bundles/cloudflare-ai-review-ledger.json;
- ai-exam-bundles/cloudflare-ai-usage.json.

Als rubricering of hintinhoud verandert, start de publicatieworkflow opnieuw. Als alleen reviewmetadata verandert, hervat de interne wachtrij. De workflow gebruikt een concurrency-lock om gelijktijdige runs te voorkomen. Alleen dezelfde actuele fingerprint kan opnieuw worden overgeslagen; gewijzigde broninhoud wordt opnieuw beoordeeld.

## 5. Cloudflare Workers AI en harde kostenbegrenzing

De gebruiker heeft bevestigd dat zijn Cloudflare-account Workers Free gebruikt en toestemming gegeven voor interne Workers AI-contentreview. De officiële documentatie vermeldt 10.000 neurons per account per UTC-dag. Op Workers Free worden verdere inferenceverzoeken na de limiet geweigerd; er is geen betaalde overloop. Het tegoed is accountbreed.

De code gebruikt Gemma 4 26B A4B als primaire multimodale reviewer en Qwen 3.8 27B als onafhankelijke multimodale controle. Cloudflare noemt Gemma expliciet als beschikbaar op Workers Free. De Qwen-modelpagina vermeldt geen vereiste upgrade naar Workers Paid; de eerste echte modeltoegang moet desondanks fail-closed worden behandeld: bij 401/403, betaalplan- of onbekende toegangsfout stopt de workflow zonder fallback of retry naar een ander model.

De interne reservering is maximaal 7.000 geschatte neurons per UTC-dag. Dit is een aanvullende veiligheidsmarge, geen exacte meter en geen factuurbeveiliging. De harde bescherming is het account op Workers Free houden. Nooit upgraden, betaalde overages activeren, AI Gateway-credits kopen of een model kiezen waarvoor Workers Paid vereist is. Bij quota- of capaciteitsfouten wordt gewacht tot de volgende UTC-dag.

## 6. BiNaS en gegevensgrenzen

De volledige BiNaS 7-PDF blijft privé en wordt niet naar GitHub, Cloudflare, R2 of een publieke URL gekopieerd. Deze eerste AI-reviewroute ontvangt geen BiNaS-pagina's. Ze gebruikt alleen eigen tabel-ID-metadata, bestaande BioScope-notities en vraag-/examensources. Een nieuw voorgesteld tabelnummer blijft candidate_requires_private_binas_page; het mag niet als inhoudelijk gevalideerd worden gepubliceerd. no_binas_needed kan wel automatisch worden vastgelegd als beide modellen dat onderbouwen en de deterministische checks slagen.

Geen leerlingnamen, leerling-ID's, leerlingantwoorden of andere leerlingpersoonsgegevens gaan naar de contentreview.

R2 wordt volledig niet gebruikt: geen bucket, object, listing, upload, download, binding, public URL of abonnement.

## 7. Vrijgave- en activeringsstatus

De implementatie staat in draft-PR #179 (https://github.com/aadpors/biologie-in-ontwikkeling/pull/179) en is nog niet samengevoegd naar main. De workflow is standaard geblokkeerd en vereist alle drie:
- repository variable BIOSCOPE_CLOUDFLARE_AI_ENABLED=true;
- repository variable BIOSCOPE_CLOUDFLARE_FREE_PLAN_CONFIRMED=true;
- secret CLOUDFLARE_API_TOKEN met uitsluitend Workers AI-toegang, plus CLOUDFLARE_ACCOUNT_ID.

Geen modelaanroep, productie-deployment of R2-actie is door deze PR uitgevoerd. Eerst moeten de laatste CI-runs en de volledige publicatie-/toegangslogica slagen. De leerling-AI blijft losstaan en buiten deze vrijgave.