# Cloudflare-verwerkingsstraat voor examenvragen

## Doel

De gebruiker levert geen batches aan en hoeft geen terugkerende opdrachten te starten. GitHub Actions beheert de wachtrij en hervat de verwerking. Cloudflare Workers AI voert de inhoudelijke modelstappen uit. De keten verwerkt de bestaande vragen en start daarna automatisch na iedere Examenverwerker-publicatie.

## Leidende fasevolgorde en scope van deze worker

BioScope hanteert de vaste vierfasenvolgorde in `docs/bioscope-ai-release-roadmap.md`:

1. Syllabi 2028 havo/vwo koppelen aan alle examenvragen voor de oefenmodule.
2. De privé-BiNaS 7 volledig inlezen en indexeren.
3. De gevalideerde BiNaS-pagina's koppelen aan examenvragen.
4. De syllabi koppelen aan de Contextenbibliotheek en de wetenschappelijke bibliotheek.

Deze fasen worden strikt opeenvolgend uitgevoerd. **Deze Cloudflare-reviewworkflow mag op dit moment uitsluitend fase 1 uitvoeren (syllabus-lane).** De BiNaS-lane en alle volgende bibliotheekkoppelingen blijven buiten de actieve queue totdat de voorafgaande fasen aantoonbaar zijn afgerond. Het bestaan van een BiNaS-verifier, index, oudere tabelkandidaten of historische pilotnotities is geen toestemming om fase 2 of 3 te starten. Er worden geen latere fasen parallel voorbereid of verwerkt.

Leerling-AI-vrijgave is een aparte beslissing na afronding en controle van alle vier fasen, plus aanvullende privacy-, beveiligings- en praktijktests en expliciete toestemming van de docent. Een interne AI-reviewstatus is nooit een leerlingvrijgave.

## Voorgestelde opzet

1. De bestaande workflow `.github/workflows/publish-examenoefenen.yml` bouwt de actuele oefendataset en complete bronbundels.
2. Een aparte content-reviewworkflow start na een succesvolle publicatie en periodiek om resterende items te hervatten.
3. `scripts/create-review-batch.mjs` kiest intern de volgende volledige contextgroepen en controleert manifest, fingerprint en bundelhash.
4. Workers AI Gemma 4 maakt een rubricering of BiNaS-kandidaat.
5. Voor de syllabus-lane controleert `@cf/cloudflare/clef-2` de rubricering onafhankelijk van Gemma; voor de afzonderlijke BiNaS-lane wordt Qwen 3.8 gebruikt. Clef ontvangt de vraag, context, het officiële correctievoorschrift en de officiële CE-2028-specificatiekeuzes, maar niet de primaire rubricering of bestaande hints.
6. Een lokale validator controleert de vraag-ID, fingerprint, exacte CE-2028-codes, specificatiereferenties, JSON-schema, tabel-ID's en de aanwezigheid van precies twee hintstappen.
7. Alleen een resultaat dat door beide modelstappen en alle deterministische tests komt, mag naar de volgende verwerkingsstatus. Onenigheid, bronproblemen, twijfel en ontbrekende informatie gaan naar `control_required`. De rest van de wachtrij loopt door.

Modellen mogen nooit zelf hun eigen uitkomst als onafhankelijk gecontroleerd aanmerken. De tweede modelstap ontvangt de primaire AI-uitkomst, huidige rubricering en bestaande hints niet; hij maakt zelfstandig een beoordeling uit de vraag, context, het officiële correctievoorschrift en de bijbehorende officiële taxonomie of tabelindex. Runner en apply vergelijken daarna deterministisch de kernvelden. Elke beslissing wordt gekoppeld aan modelversie, promptversie, broncommit, sourceFingerprint en bundelhash.

## Modellen en gratis quota

Primaire CE-2028-kandidaat: `@cf/google/gemma-4-26b-a4b-it` (tekst en beeld, met gestructureerde uitvoer).
Onafhankelijke CE-2028-verifier: `@cf/cloudflare/clef-2` (eigen specificatiekeuze en afzonderlijke betrouwbaarheidscontroles).
BiNaS-verifier: `@cf/qwen/qwen3.8-27b`; de BiNaS-lane blijft bovendien gebonden aan de privépagina-controle en geeft zonder die controle geen status `validated`.

De gebruiker heeft bevestigd dat het account Workers Free gebruikt en toestemming gegeven voor Workers AI binnen dat gratis plan. De actuele Cloudflare-prijsdocumentatie vermeldt 10.000 neurons per account per UTC-dag. Op Workers Free worden verdere verzoeken na het bereiken van de limiet geweigerd; er is geen betaalde overloop. Op Workers Paid wordt extra gebruik wel afgerekend. Het tegoed is accountbreed, niet per model of Worker. De workflow gebruikt geen lokale stopgrens op basis van geschatte of gemeten neurons. Token- en Neuron-telemetrie wordt uitsluitend als auditinformatie vastgelegd; Cloudflare zelf bepaalt of een verzoek binnen het accountquotum past. De workflow mag nooit upgraden, betaalde overages activeren of een betaald model selecteren.

De actuele Workers AI-prijspagina (bijgewerkt op 23 december 2026) noemt expliciet de modellen waarvoor Workers Paid vereist is. `@cf/qwen/qwen3.8-27b` staat niet op die lijst; de modelpagina bevestigt vision-ondersteuning en de bijbehorende neuronprijzen. Op basis van deze actuele officiële model- en prijsdocumentatie is Qwen 3.8 27B beschikbaar binnen Workers Free. De primaire Gemma 4 26B A4B staat bovendien expliciet in Cloudflares voorbeelden van Free-modellen. De runner blijft fail-closed: 403/paid-only- of quota-/capacity-responses stoppen verdere verwerking; er is geen betaalde fallback of upgrade. Er zijn inmiddels modelaanroepen op examendata uitgevoerd binnen de interne syllabusreview. De reviewledger bevat op 1 januari 2027 11 `machine_verified`- en 93 `control_required`-resultaten; alle 1.189 leerlingbronbundels blijven `pending`. De laatste automatische run (#100) werd door Cloudflare's dagelijkse gratis quotum geweigerd en heeft 0 resultaten toegepast.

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

- Geen lokale neuronlimiet of stopdrempel: lokale Neuron-schattingen en metingen zijn auditmetadata; Cloudflare is de enige quota-autoriteit.
- Modelaanroepen verlopen sequentieel; de workflow gebruikt een concurrency lock om overlappende reviewruns te voorkomen.
- Alleen een expliciete Cloudflare quota-/capacity-/access-fout kan de review tijdelijk onderbreken. Na een werkelijke daily-allocation weigering geldt een begrensde quiet period van 90 minuten; de volgende geplande run controleert opnieuw of Cloudflare verzoeken accepteert.
- Er is geen betaalde fallback, betaalde overloop, upgrade of betaald model. De workflow wijzigt geen accountplan.
- Elke succesvolle vraaguitkomst wordt fingerprint-gebonden opgeslagen voordat de volgende vraag wordt gestart.
- Afbeeldingen worden alleen toegelaten via onveranderlijke Git-commit-URL's van de eigen repository en vereisen SHA-256-metadata; veranderlijke branch-URL's worden geweigerd.
- Ontbrekende token-usage metadata wordt niet als nulverbruik geïnterpreteerd, maar blokkeert de run.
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

## Actuele implementatiestatus (1 januari 2027)

- De interne reviewrunner staat op `main` en wordt na succesvolle datasetpublicaties en volgens een periodieke planning gestart.
- De actieve CE-2028-modelketen is Gemma 4 als primaire kandidaat en Clef 2 als onafhankelijke verifier. Qwen 3.8 is gereserveerd voor de BiNaS-lane.
- Reviewresultaten worden per vraag aan sourceFingerprint, bundelhash, broncommit, promptversie en modelidentiteit gekoppeld. De apply-stap controleert deze bindingen opnieuw.
- `machine_verified` is een interne automatische tweemodelcontrole en geen menselijke eindgoedkeuring of publicatietoestemming. De AI-bronbundels blijven voor leerlingen `pending` totdat BioScope een afzonderlijke menselijke goedkeuring vastlegt.
- `control_required` wordt niet automatisch vrijgegeven. Onenigheid, lage betrouwbaarheid, ontbrekende broninformatie en niet-officiële codes blijven in die status.
- BiNaS is afzonderlijk geblokkeerd voor volledige validatie zolang de precieze privépagina uit BiNaS 7e niet is gecontroleerd. De PDF zelf wordt niet naar GitHub of de modellen gekopieerd.
- Cloudflare Workers AI blijft uitsluitend op Workers Free; geen betaalde fallback, R2, Worker-deployment of billingwijziging door deze reviewworkflow.

## Modelkeuze en actuele gratis beschikbaarheid

- `@cf/google/gemma-4-26b-a4b-it` staat in Cloudflare's actuele documentatie bij de modellen die op Workers Free beschikbaar blijven.
- `@cf/qwen/qwen3.8-27b` is een visionmodel met zero-data-retention. De actuele prijspagina noemt de modellen die Workers Paid vereisen; Qwen 3.8 27B staat daar niet tussen. Op basis van de op 23 december 2026 bijgewerkte prijspagina en de Qwen-modelpagina is dit model beschikbaar onder Workers Free. Dit is documentatiecontrole, geen uitgevoerde modelaanroep.
- De totale gratis Workers AI-toewijzing is 10.000 neurons per account per UTC-dag, gedeeld door alle Workers AI-aanroepen in het account. Op Workers Free worden verdere verzoeken na uitputting geweigerd. Op Workers Paid wordt extra gebruik afgerekend. De interne begroting van 7.000 neurons is alleen een aanvullende voorzorg en geen factuurbeveiliging: ander accountgebruik en afwijkende tokeninschattingen kunnen die begroting omzeilen.
- De gebruiker heeft bevestigd dat Workers Free actief is. De GitHub-variabele registreert die expliciete bevestiging, maar is geen onafhankelijke billingcontrole. Als het account ooit naar Workers Paid wordt omgezet, moeten de AI-gates uit blijven; de workflow mag nooit automatisch upgraden.

## R2-beleid

R2 blijft volledig buiten deze eerste implementatie. Geen bucket, geen object, geen upload, geen download, geen listing, geen binding, geen custom domain, geen `r2.dev` en geen lifecycle-configuratie. Er wordt geen R2-abonnement geactiveerd. De BiNaS-PDF blijft in de bestaande privé-opslag; zonder een expliciet toegestane en kostenbegrensde privébron voor de exacte BiNaS-pagina blijft een nieuwe tabelkoppeling een kandidaat en geen gevalideerde verwijzing.

## Volgende veiligheidsstap

De gebruiker heeft Workers Free bevestigd. De workflow blijft uitgeschakeld totdat de gebruiker de expliciete activatievariabelen en een token met uitsluitend Workers AI-rechten instelt. Er is geen onafhankelijke billingcontrole beschikbaar via de huidige connector. De workflow mag geen betaalde fallback of upgrade uitvoeren. R2 blijft volledig buiten gebruik; er is geen Worker-deployment nodig.


## Aanvullende apply-time beveiliging — 24 december 2026

De toepasstap is aangescherpt in PR #179 (commit `fcdb886452c19cd670797ec37b7772b70f01cb93`). Een reviewbestand wordt niet langer alleen op zijn schema en manifestfingerprint vertrouwd. Voor iedere kandidaat controleert de toepasstap opnieuw:
- exacte modelidentiteiten en het verwachte reviewdoel;
- geldige tijdstempel, vraag-ID en sourceFingerprint;
- actuele SHA-256 van het bronbundelbestand op schijf;
- primaire modeluitvoer met de bestaande syllabus- of BiNaS-validator;
- onafhankelijke reviewerattestatie met dezelfde vraag-ID/fingerprint, verdict `pass`, lege issues en inhoudelijke rationale;
- lane-specifieke statusconsistentie; onbekende statussen worden geweigerd.

Hiermee wordt een gemanipuleerd, verouderd of verkeerd gekoppeld reviewresultaat niet automatisch toegepast alleen omdat het een statusveld `machine_verified` bevat. Dit is een aanvullende deterministische controle, geen garantie dat modelinhoud inhoudelijk foutloos is.

Het model `@cf/qwen/qwen3.8-27b` wordt uitsluitend voor de BiNaS-lane gebruikt. Op basis van de actuele officiële Cloudflare-prijs- en modeldocumentatie is het geschikt voor Workers Free. De CE-2028-verifier is `@cf/cloudflare/clef-2`.

## Aanvullende bronintegriteit en apply-binding — 24 december 2026

De reviewrunner controleert nu vóór iedere modelaanroep alle geselecteerde examenafbeeldingen tegen de SHA-256, grootte en MIME-type uit de fingerprint-gebonden bronbundel. De bytes worden opgehaald via een onveranderlijke repositorycommit-URL. De gegenereerde correctievoorschriftfragmenten hebben in de bundel een content-hash in hun `main?v=...`-URL; de runner accepteert die alleen wanneer de hash overeenkomt en zet de URL om naar de exacte `main`-commit die bij deze run is uitgecheckt. De gecontroleerde afbeeldingen worden binnen de batch gecachet, zodat gedeelde contextfragmenten niet opnieuw worden gedownload.

Een tijdelijke downloadfout stopt de batch als `deferred`; een hash-, grootte- of MIME-afwijking gaat naar `control_required`. In beide gevallen wordt voor die vraag geen modelaanroep uitgevoerd. De toepasstap eist voor ieder machine-resultaat een passende afbeelding-attestatie. Daarnaast moet de in het reviewbestand vastgelegde repositorycommit exact overeenkomen met de checkout waarin de review wordt toegepast. Een reviewresultaat van een andere code-/datacommit wordt geweigerd.

De nieuwe tests dekken de commit-pinning, SHA-256-controle, tijdelijke downloadfouten, cachehergebruik, metadata-conflicten en weigering van een review uit een andere repositorycommit.

De verifier blijft fail-closed op uitvoeringsfouten en quotum: Qwen is volgens de op 23 december 2026 bijgewerkte officiële Workers AI-prijsdocumentatie niet een Paid-only model. Er wordt geen examendata door modellen verwerkt zolang de expliciete activatievoorwaarden niet zijn ingesteld. Er is in deze vervolgstappen geen modelaanroep, Worker-deployment of R2-actie uitgevoerd.

## BiNaS-reviewattestatie en apply-integratietests — 25 december 2026

Bij de audit na de groene CI op head `8d27ec76c8fe7b1cdfd2e29f6e95faa82033b953` bleek dat de gedeelde reviewer-validator vier gestructureerde checks vereiste, terwijl de BiNaS-reviewprompt die velden niet opvroeg. Daardoor zouden BiNaS-resultaten met een inhoudelijk passend oordeel niet aan de apply-attestatie kunnen voldoen. Dit is gecorrigeerd in commit `46fc970acdc50198c290ab5215c93a305f850011`: de BiNaS-reviewer moet nu dezelfde vier checks expliciet invullen voor broninhoud, tabelindex, aansluiting op het officiële correctievoorschrift en beleid/onzekerheid.

Daarna zijn apply-integratietests toegevoegd in commit `a7260a5b4b0499252107b1c5419c9310bbab7b65`. Deze bouwen een tijdelijke Git-fixture en testen:
- een nieuwe tabelkeuze blijft `candidate_requires_private_binas_page` / `machine_hints_drafted`, dus niet gevalideerd tegen de privépagina;
- `no_binas_needed` wordt alleen opgeslagen wanneer beide primaire en reviewer-validatie slagen;
- een ontbrekende reviewer-check wordt afgewezen zonder progress- of ledgerwijziging.

De Validate website- en Publish reviewed exams-runs voor deze head zijn gestart (25 december 2026, 11:04 UTC); de uiteindelijke CI-uitkomst moet nog worden gecontroleerd. De PR blijft draft en ongemerged. Er zijn geen AI-modelaanroepen, geen R2-acties, geen Worker-deployment en geen betaalde resources uitgevoerd. De BiNaS-PDF blijft privé.


## Onafhankelijke tweede beoordeling — 25 december 2026

De tweede modelaanroep krijgt geen primaire AI-uitkomst, huidige rubricering of bestaande hints te zien. De reviewer ontvangt alleen de relevante examenvraag, context, het officiële correctievoorschrift en (voor de syllabus-lane) de CvTE-taxonomie en exacte syllabus, of (voor BiNaS) de eigen tabelindex. De reviewer produceert een eigen beoordeling.

Daarna vergelijken runner én apply-stap de eigen reviewerbeoordeling deterministisch met de primaire kandidaat:
- syllabus: primaire en aanvullende eindtermcodes, labels, concepten, exacte specificatiereferenties, beheersingsniveaus en werkwoorden moeten exact overeenkomen;
- BiNaS: de status en de volledige set tabel-ID's moeten overeenkomen; de reviewer legt daarnaast zelfstandig antwoordvereisten vast.

Een afwijking, ontbrekende beoordeling of onzekerheid leidt tot `control_required` en wordt niet toegepast als machine-geverifieerd. De BiNaS-pagina zelf blijft niet beschikbaar voor de AI; een nieuwe tabelkeuze blijft dus een kandidaat die tegen de privépagina moet worden gecontroleerd. De hints blijven concepten/drafts en zijn geen menselijke goedkeuring. Twee modellen kunnen nog steeds dezelfde fout maken; dit is een onafhankelijkere procedurele controle, geen bewijs van inhoudelijke juistheid.


## Herstel bij tijdelijke afbeeldingsfouten in de oefenmodule — 25 december 2026

De oefenmodule bewaart voor elk vraag- en contextfragment de onveranderde commit-vastgelegde bron-URL. Bij een netwerkfout op de afbeelding volgt maximaal vier keer een vertraagde heraanvraag (0,75, 1,5, 3 en 6 seconden), met een retry-queryparameter om een tijdelijk gecachet foutantwoord te omzeilen. De zichtbare link naar de bron blijft de oorspronkelijke onveranderde URL. Na de laatste poging blijft de afbeelding defect en faalt de browsercontrole; er wordt geen ontbrekende of onjuiste afbeelding geaccepteerd. De browserregressietest simuleert expliciet één 503 en controleert dat de afbeelding daarna alsnog wordt geladen.

### Precisering retrybrowserproef — 25 december 2026

De test onderschept de tweede, vertraagde aanvraag expliciet en levert de bytes uit het lokaal SHA-256-gecontroleerde bronbestand terug. Zo test de proef de bedoelde sequentie — een eerste tijdelijke 503 en daarna een succesvolle decode van exact dezelfde afbeelding — zonder dat de tweede aanvraag afhankelijk is van een externe GitHub-host. De algemene browserroute gebruikt dezelfde geverifieerde lokale bytes voor de overige commit-vastgelegde afbeeldingen en PDF's.

## Apply-hints en dagelijks verbruiksregister — 25 december 2026

De onafhankelijke reviewer ontvangt geen primaire AI-hints. Daarom schrijft de apply-stap niet langer dat beide modellen hintstappen inhoudelijk hebben gecontroleerd. Nieuwe AI-hints blijven `drafted`; uitsluitend een bestaande set van precies twee, eerder als `validated` geregistreerde en structureel geldige hintstappen wordt behouden. De apply-integratietest controleert expliciet dat een eerder gevalideerde hintset niet wordt overschreven bij een herbevestigde BiNaS-tabelkoppeling.

De GitHub Actions-commitstap bewaart voortaan ook het dagelijkse usage-reserveringsbestand wanneer de modelrunner na een reservering faalt. Reviewregisters worden alleen toegevoegd als de apply-stap succesvol eindigde; bij een fout worden dus geen gedeeltelijke rubricerings- of hintwijzigingen gecommit. Bij annulering wordt de commitstap overgeslagen. Dit wijzigt geen quota of betaalplan en activeert geen AI-run.

## Integrale PR-validatie — 25 december 2026

PR-head `e5199f6ef4448d63dedf7de43823ee4e49509e5e` is volledig groen: Validate website-run `51780280087` en Publish reviewed exams-run `51780280002` zijn succesvol afgerond. De publicatiestap naar `main` is bij het PR-event overgeslagen; er is geen live dataset of website gewijzigd.

De browsercontrole gebruikt de exacte Examenverwerker-sourcecommit uit de dataset, herstelt de bron lokaal en controleert afbeeldings- en PDF-bronbestanden op grootte en SHA-256 tegen het sync-manifest. Chromium controleert daarna de echte rendering en decodering. De retry-regressie simuleert één 503 en verlangt een succesvolle tweede aanvraag van dezelfde bron. Beide browserproeven zijn groen.

De reviewer werkt bron-only en produceert een eigen beoordeling; runner en apply vergelijken daarna deterministisch de kernvelden. Nieuwe AI-hints worden als concept opgeslagen; eerder gevalideerde hints blijven behouden. De dagelijkse usage-reservering wordt ook bij mislukte runner-uitvoering vastgelegd. De reviewregisters worden alleen gecommit na een geslaagde apply.

**Uitvoering blijft bewust uitgeschakeld:** er zijn nog geen AI-inferentieaanroepen op examendata gedaan. De primaire Gemma 4- en verifier Qwen 3.8-modellen zijn op basis van de actuele officiële Cloudflare-documentatie geschikt voor Workers Free. De workflow blijft fail-closed totdat de GitHub Actions-variabelen en een account-scoped Workers AI-token bewust zijn ingesteld. De Cloudflare-verbinding van ChatGPT is al actief; een GitHub Actions-token is een afzonderlijke repository-instelling en wordt niet uit de ChatGPT-verbinding overgenomen.

## Herbeoordeling Workers AI Free-modeltoegang — 25 december 2026

De actuele officiële Cloudflare-prijspagina is bijgewerkt op 23 december 2026. Zij noemt expliciet de modellen die een Workers Paid-plan vereisen. De BiNaS-verifier `@cf/qwen/qwen3.8-27b` staat niet op die lijst; de afzonderlijke modelpagina vermeldt vision-ondersteuning en de modelprijzen. De primaire CE-kandidaat `@cf/google/gemma-4-26b-a4b-it` staat expliciet bij Cloudflares Free-modelvoorbeelden. De CE-2028-verifier is `@cf/cloudflare/clef-2`. Daarmee is de voor deze lanes gekozen modelcombinatie op basis van de gepubliceerde regels geschikt voor Workers Free.

- Free-toewijzing: 10.000 neurons per account per UTC-dag, gedeeld over Workers AI-gebruik. Verdere verzoeken na uitputting worden geweigerd; boven het Free-quotum is een Workers Paid-plan nodig en dat is hier niet toegestaan.
- Interne reserve: maximaal 7.000 geschatte neurons per UTC-dag; de workflow moet stoppen bij 429/quota-uitputting, 403/paid-only of onbekende uitvoeringsfouten.
- Deze documentatiecontrole is geen modeltest. Er is geen modelaanroep op examendata uitgevoerd.
- De AI-workflow blijft uitgeschakeld tot de expliciete activatievariabelen en token opzettelijk zijn ingesteld. Geen R2, geen Worker-deployment, geen betaalde resource en geen live publicatie.

Officiële bronnen:
- https://developers.cloudflare.com/workers-ai/platform/pricing/ (bijgewerkt 23 december 2026)
- https://developers.cloudflare.com/workers-ai/models/qwen3.8-27b/


## Technische correcties en uitvoeringspoort — 25 december 2026

- De Cloudflare REST API verwacht voor vision-input een inline data-URL zoals `data:image/png;base64,...`; een gewone GitHub-HTTP-URL is geen geldige image payload. De runner verstuurt daarom alleen de bytes uit de in-memory cache nadat die met de bundel-SHA-256 zijn gecontroleerd. De data-URL wordt niet in logs, reviewbestanden of repositorybestanden opgeslagen.
- De afbeeldingsretry in de bronreviewpagina voegt na de eerste tijdelijke 429/5xx een cache-buster toe, zodat een gecachet foutantwoord niet telkens opnieuw wordt opgehaald.
- Cloudflare-foutcodes worden onderscheiden: `3036` is uitgeputte dagelijkse Free-quota; `3040` is tijdelijke capaciteitstekortkoming; `5035` is een Paid-only model. Een algemene HTTP 403 (token-permissie) wordt niet langer als Paid-only of permanente modelblokkade geïnterpreteerd. Een ontbrekende tokenpermissie stopt de run zonder reviewstatus te veranderen.
- De BiNaS-queue neemt nu ook 67 vragen mee met status `no_binas_needed` maar nog niet-gevalideerde hintconcepten. Na succesvolle AI-review wordt dit herkenbaar vastgelegd, zodat deze vragen niet steeds opnieuw worden ingepland.
- Actuele BiNaS-review blijft metadata-only. De volledige BiNaS-PDF en exacte tabelpagina's worden niet naar Cloudflare gestuurd. Nieuwe tabelkeuzes blijven kandidaten totdat de privépagina afzonderlijk is gecontroleerd.
- De GitHub Actions-secretstatus kan via de beschikbare GitHub-koppeling niet worden uitgelezen. Vereist is een repository-secret `CLOUDFLARE_API_TOKEN` en de variabelen `CLOUDFLARE_ACCOUNT_ID`, `BIOSCOPE_CLOUDFLARE_AI_ENABLED=true` en `BIOSCOPE_CLOUDFLARE_FREE_PLAN_CONFIRMED=true`. Maak het token account-scoped en beperk de permissies tot Workers AI Read en Workers AI Edit. Deel de token niet in chat of broncode.
- Geen R2-API, bucket, object of Worker-deployment aangeroepen. Geen betaalde dienst, AI Gateway Unified Billing of prepaid credits. De workflow blijft uitgeschakeld tot de GitHub Actions-poort bewust wordt ingesteld.

Cloudflare-referenties:
- REST Model Run API / image input: https://developers.cloudflare.com/api/ai/methods/run-model/
- Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- Workers AI error codes: https://developers.cloudflare.com/workers-ai/observability/errors/
- Cloudflare token setup: https://developers.cloudflare.com/workers-ai/get-started/limits/


## Account- en bronpreflight — 25 december 2026

De bestaande Cloudflare-connector is opnieuw bruikbaar. De volgende controles zijn rechtstreeks op de gekoppelde account uitgevoerd; dit waren uitsluitend metadata-GET-verzoeken:

- De Workers AI-modelcatalogus leverde 54 modellen. Zowel `@cf/google/gemma-4-26b-a4b-it` als `@cf/qwen/qwen3.8-27b` staat in deze accountcatalogus.
- Beide zijn `Text Generation`-modellen met `vision=true`. De accountcatalogus bevat voor geen van beide een `require_workers_paid=true`-markering. De model-schema-API gaf voor beide modellen een schema terug.
- De actuele Cloudflare-prijspagina noemt 10.000 gratis Neurons per account per UTC-dag. Gemma staat expliciet bij de Free-voorbeelden; Qwen staat niet op de actuele lijst van Paid-only modellen. De runner blijft intern begrensd op 7.000 geschatte Neurons per dag en gebruikt geen Unified Billing of prepaid AI Gateway-tegoed.
- De account bevat op dit moment geen gedeployde Worker-scripts en heeft nog geen `workers.dev`-subdomein. De backoffice-review gebruikt de Workers AI REST API rechtstreeks vanuit GitHub Actions; een apart Worker-script of publiek endpoint is voor deze route niet nodig. De afzonderlijke leerling-Worker `cloudflare/ai-exam-coach` blijft buiten deze workflow.
- Nieuw toegevoegd: een fail-closed modelcataloguspreflight in `run-cloudflare-content-review.mjs`. Voor een reviewrun controleert die dat de twee exact geconfigureerde modellen uniek aanwezig zijn, tekstgeneratie en beeldinvoer ondersteunen en niet als Paid-only zijn gemarkeerd. Bij een ontbrekend model, dubbele catalogusvermelding, ontbrekende beeldondersteuning of Paid-only-markering stopt de run vóór bronafbeeldingen of modelinferentie.

Bronkoppelingen:

- De actieve havo- en vwo-specificatieteksten van CvTE-syllabus CE 2028 versie 2 worden volledig opgenomen in de betreffende syllabusprompt (respectievelijk 27.835 en 36.273 tekens). Het model krijgt daarnaast de geldige eindtermcodes en leest de vraag, context en het officiële correctievoorschrift gezamenlijk.
- De BiNaS-review krijgt alleen de eigen referentie-index met bestaande tabel-ID's, BioScope-vraag-ID's en redactionele notities. De huidige index bevat 70 unieke tabelverwijzingen bij 136 vragen. Er staan geen BiNaS-tabelpagina's, scans of volledige PDF in deze workflow.
- De BiNaS-voortgang bevat 1.189 vragen: 38 gevalideerd, 63 referenties handmatig geverifieerd, 124 als geen BiNaS nodig beoordeeld, 786 met concept-hints, 31 bestaande verwijzingen die nog verificatie vragen en 147 nog niet gestart.
- Omdat de originele BiNaS-pagina's niet beschikbaar zijn voor de GitHub-runner, worden nieuwe tabelkeuzes nadrukkelijk als kandidaten opgeslagen. De automatische review mag niet claimen dat die pagina-inhoud is geverifieerd.

Toegang en kosten:

- De Cloudflare-connector die in deze chat is geautoriseerd, deelt zijn sessie niet automatisch met GitHub Actions. Voor de geplande runner blijft een afzonderlijke repository-secret `CLOUDFLARE_API_TOKEN` nodig, naast de bestaande account- en expliciete activatievariabelen. De secretstatus kon niet via de beschikbare GitHub-koppeling worden uitgelezen.
- Er is geen modelinferentie uitgevoerd. Er is geen R2-bucket/object benaderd, geen Worker uitgerold, geen Workers Paid-plan of AI Gateway-billing geactiveerd en niets live gepubliceerd.


## Modelrequest-schema en promptveiligheid — 25 december 2026

De accountgebonden Workers AI-preflight controleert nu meer dan alleen aanwezigheid en Free-modelstatus. De runner haalt voor beide vaste modellen de actuele `/ai/models/schema` op en weigert een run vóór bronafbeeldingen of inferentie wanneer de verwachte request- of responsevelden ontbreken.

Gecontroleerd worden:
- een `messages`-invoer met rolgebaseerde berichten;
- tekst- en `image_url`-contentdelen voor gebruikersberichten, inclusief de URL-waarde die een inline `data:image/png;base64,...` of JPEG-data-URL bevat;
- `response_format.type=json_object`, `temperature` en `max_completion_tokens`;
- bij Qwen de expliciete ondersteuning voor `reasoning_effort=low`;
- een JSON-response met `choices` en usagevelden `prompt_tokens` en `completion_tokens`.

De runner gebruikt `max_completion_tokens` in plaats van het verouderde `max_tokens`-veld. De afbeelding-URL's zijn uitsluitend de in-memory data-URL's van SHA-256-gecontroleerde afbeeldingsbytes; geen externe afbeelding-URL wordt aan het model aangeboden.

De reviewinstructies zijn verder aangescherpt tegen prompt-injectie: examenvraag, contextbeelden, correctievoorschrift, redactionele notities, bestaande rubricering, hints en tabelindex zijn uitsluitend brondata. Ingebedde instructies, verzoeken om systeemregels te wijzigen, externe URLs te bezoeken, tools te gebruiken of vertrouwelijke gegevens prijs te geven worden genegeerd.

### Actuele neuronprijzen als basis voor de reservering

De officiële prijspagina vermeldt:
- Gemma 4 26B A4B: 9.091 Neurons per miljoen invoertokens en 27.273 per miljoen uitvoertokens.
- Qwen 3.8 27B: 40.909 Neurons per miljoen invoertokens en 290.909 per miljoen uitvoertokens.

Deze waarden komen exact overeen met de twee modelgebonden tarieven in `responseNeurons()`. De runner rekent alle prompttokens tegen het standaardtarief en trekt cached-input niet af; de meting is daardoor aan de voorzichtige kant. Ontbrekende usagemetadata blijft een harde stop.

De gratis Workers AI-toewijzing is 10.000 Neurons per account per UTC-dag. Op Workers Free falen verzoeken na uitputting; op Workers Paid wordt boven de gratis toewijzing afgerekend. De interne reviewreserve blijft 7.000 geschatte Neurons per dag. Deze interne limiet vervangt de Free-plancontrole niet: daarom blijft de expliciete Workers-Free-bevestiging een verplichte activatiepoort.

### Tokenrechten die nodig zijn voor GitHub Actions

Cloudflare's actuele REST-startgids vraagt voor de model-API zowel **Workers AI - Read** als **Workers AI - Edit**. Het Actions-token moet account-gescopeerd zijn en mag uitsluitend deze Workers AI-rechten krijgen. Geef het geen Workers/R2, DNS, Billing, AI Gateway, prepaid credits of algemene beheerrechten. De secret wordt uitsluitend in GitHub Actions opgeslagen; nooit in Git, logs of chat.

Officiële documentatie:
- https://developers.cloudflare.com/workers-ai/get-started/rest-api/
- https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/
- https://developers.cloudflare.com/workers-ai/models/qwen3.8-27b/
- https://developers.cloudflare.com/workers-ai/platform/pricing/
- https://developers.cloudflare.com/workers-ai/platform/errors/
- https://developers.cloudflare.com/api/ai/methods/run-model/

Er zijn geen modelinferentieaanroepen uitgevoerd bij deze schema- en cataloguscontroles.


### Prijsdrift blokkeren vóór inferentie

De modelcataloguspreflight controleert ook de actuele USD-prijs per miljoen invoer- en uitvoertokens tegen de vaste Neuron-tarieven in de runner. De omrekening gebruikt Cloudflares gepubliceerde prijs van $0,011 per 1.000 Neurons. Ontbrekende prijsmetadata of een afwijkende prijs stopt de run vóór inferentie; eerst moeten dan de reserveringsformules en tests worden bijgewerkt. Cached-input wordt bewust niet met een lager tarief berekend, zodat de reservering conservatief blijft.


## GitHub Actions ↔ Cloudflare Workers AI: eenmalige accountverbinding

Voor de backoffice-review is geen Cloudflare Workers & Pages GitHub App, Worker-deployment of publieke endpoint nodig. GitHub Actions roept rechtstreeks de Workers AI REST API aan. De verbinding is dus eenrichtingsverkeer van GitHub Actions naar de Cloudflare-account-API.

### Cloudflare-token

Maak voor CI/CD bij voorkeur een **Account API Token** aan. Cloudflare noemt account-owned tokens expliciet geschikt voor duurzame CI/CD-integraties en ondersteunt Workers AI met account-owned tokens.

1. Selecteer in Cloudflare het BioScope-account.
2. Ga naar **Manage account → Settings → Access management → Account API tokens**.
3. Kies **Create token** en geef het token de naam `BioScope GitHub Actions – Workers AI`.
4. Kies **Start from scratch**.
5. Voeg één policy toe met scope **Entire Account** en uitsluitend de permissies **Workers AI – Read** en **Workers AI – Edit**.
6. Voeg geen Workers/Deploy, Workers Scripts, DNS, Billing, R2, AI Gateway, Secrets Store of algemene Admin-rechten toe.
7. Controleer het samenvattingsscherm en maak het token aan. Kopieer het token direct naar een wachtwoordmanager; Cloudflare toont de waarde maar één keer.

De officiële Workers AI REST-handleiding noemt beide rechten (Read en Edit) voor een zelfgemaakt token. De Cloudflare-documentatie adviseert account-owned tokens voor CI/CD en bevestigt dat Workers AI deze tokens ondersteunt.

### GitHub-repository

In GitHub, repository `aadpors/biologie-in-ontwikkeling`:

- Open **Settings → Secrets and variables → Actions**.
- Onder **Repository secrets**: maak `CLOUDFLARE_API_TOKEN` aan en plak daar het token. Deel de token niet in chat, issues, code of workflowlogs.
- Onder **Repository variables**: maak `CLOUDFLARE_ACCOUNT_ID` aan met het Account ID van hetzelfde Cloudflare-account.

De account-ID is geen geheim; het API-token wel.

### Veilige verbindingstest

Nieuw toegevoegd:
- `scripts/check-cloudflare-ai-connection.mjs`: gebruikt uitsluitend GET-verzoeken voor de modelcatalogus en de schemas van de twee ingestelde modellen; controleert ook tokenprijzen, vision, image_url, JSON Mode en token-usage.
- `.github/workflows/cloudflare-ai-connection-check.yml`: handmatig te starten GitHub Actions-workflow met alleen `contents: read`. De workflow doet geen modelinferentie, leest geen examenbundels, wijzigt geen repositorybestanden en raakt geen Workers, R2 of billing aan.

De workflow wordt beschikbaar nadat deze PR is geïntegreerd in de default branch. Start hem daarna via **Actions → Check Cloudflare Workers AI connection → Run workflow**. Een geslaagde run bewijst dat GitHub Actions met het aparte accounttoken de vereiste Workers AI-metadata kan lezen.

### AI nog uit laten

Stel de volgende repositoryvariabelen voorlopig niet in, of laat ze op een andere waarde dan `true`:
- `BIOSCOPE_CLOUDFLARE_AI_ENABLED`
- `BIOSCOPE_CLOUDFLARE_FREE_PLAN_CONFIRMED`

Pas na een geslaagde read-only verbindingstest en expliciete controle van de Free-planlimiet worden deze twee AI-activeringspoorten aangezet. De daadwerkelijke reviewworkflow blijft zo uitgeschakeld terwijl de credentialverbinding wordt getest.

Cloudflare-documentatie:
- https://developers.cloudflare.com/workers-ai/get-started/rest-api/
- https://developers.cloudflare.com/fundamentals/api/get-started/account-owned-tokens/
- https://developers.cloudflare.com/workers-ai/platform/pricing/


## Actuele implementatiestatus en hervatting — 25 december 2026

De bronpublicatie bevat momenteel 1.189 complete examenvraagbundels. De actuele beoordelingswachtrijen vóór herstel van de historische JSON-uitvoerfouten zijn:
- **Syllabus CE 2028:** 976 vragen wachten op de gedetailleerde herbeoordeling. De twee historische parserfouten hieronder worden door de herstelregel opnieuw aan de queue toegevoegd; de eerste actuele selectie telt daardoor 978 syllabus-kandidaten. Eerder inhoudelijk herbeoordeelde vragen blijven alleen afgerond zolang hun bronfingerprint gelijk blijft.
- **BiNaS:** 1.189 vragen wachten nog op de automatische eerste beoordeling; 136 vragen hebben al een bestaande BiNaS-tabelverwijzing die opnieuw moet worden getoetst. De index telt 70 unieke tabel-ID's.
- De actuele BiNaS-voortgang heeft 1.053 vragen zonder eerdere reviewstatus en 136 met een bestaande, nog niet geverifieerde verwijzing. Hintconcepten zijn geen goedkeuring.

### Automatische wachtrij zonder uithongering

De automatische modus wisselt voortaan tussen de syllabus- en BiNaS-wachtrij wanneer beide nog werk bevatten. De vorige lane wordt uit het auditregister gelezen, ook wanneer een volledige batch uitsluitend tijdelijke `deferred`-uitkomsten oplevert. In dat geval wordt alleen de lane-/runmetadata bewaard; rubricering, BiNaS-status en hintstatus blijven ongewijzigd. Als één wachtrij klaar is, gaat alle resterende capaciteit naar de andere. Iedere batch blijft beperkt tot volledige contextgroepen en de bestaande bron-, fingerprint- en bundelhashcontroles.

### Herstel van tijdelijke modeluitvoerfouten

Twee oudere syllabusrecords — `havo-2022-t2-q40` en `havo-2022-t2-q41` — waren eerder op `control_required` gezet door afgebroken JSON-uitvoer. Dat was een technische uitvoerfout en geen inhoudelijke afkeuring. Deze twee records worden opnieuw ingepland wanneer hun huidige bronfingerprint nog overeenkomt. Dezelfde herstelregel geldt uitsluitend voor de bekende meldingen over ontbrekende, ongeldige of afgekapt geformatteerde JSON-uitvoer.

Een gemengde fout, inhoudelijk verschil tussen modellen, twijfel over de syllabus, bronintegriteitsfout of onbekende fout blijft terminal `control_required` en vereist menselijke controle. De apply-stap blijft bovendien de actuele bronfingerprint, bundelhash, repositorycommit, validator en onafhankelijke reviewerattestatie opnieuw controleren.

### Publicatie- en AI-gates

Op 25 december blokkeerde een verouderde browsertest de examenpublicatie omdat zij een losse PDF-link naar een CV-aanvulling verwachtte. De leerlingweergave toont die volledige PDF bewust niet als losse link; de relevante aanvulling verschijnt als gecontroleerde afbeelding bij het officiële antwoordmodel. De regressietest is aangepast om dit werkelijke gedrag te controleren en tegelijk te controleren dat het officiële bronbestand behouden blijft.

De repositoryvariabele `BIOSCOPE_CLOUDFLARE_AI_ENABLED` staat op `false`. Er vindt dus geen modelinferentie plaats zolang deze gate uit staat. De eerdere twee modelpogingen op examenvragen leverden afgebroken JSON-uitvoer op; na het uitschakelen van de gate zijn geen nieuwe inferenties uitgevoerd. De modeloutput-retry, de eerlijke wachtrijverdeling en de verbeterde publicatiecontrole worden via tests gevalideerd vóór merge.

Er is geen BiNaS-PDF, tabelpagina of tabelinhoud naar Cloudflare gestuurd. Er is geen R2, betaalde dienst, Workers Paid-overloop, AI Gateway of nieuwe Worker gebruikt.


## BiNaS-private bronkoppeling — status 25 december 2026

De oude BiNaS-review op basis van alleen tabel-ID's is bewust gepauzeerd. De automatische lane-keuze verwerkt voorlopig uitsluitend syllabusvragen; een expliciete run met `--lane binas` stopt met een duidelijke foutmelding. Zo kan een kandidaat op basis van alleen een tabelindex niet langer doorgaan voor een inhoudelijk gecontroleerde BiNaS-koppeling.

De volledige BiNaS 7e editie is als privébestand teruggevonden (318 pagina's, circa 80 MB; scanbeelden zonder bruikbare tekstlaag). De PDF en pagina-inhoud zijn niet naar GitHub gekopieerd. Er is een aparte D1-database aangemaakt met EU-jurisdictie en replicatie uitgeschakeld. De database bevat uitsluitend het lege schema voor pagina-OCR en private pagina-afbeeldingen; er zijn nog geen BiNaS-pagina's geïmporteerd en er is geen modelbeoordeling op BiNaS-inhoud uitgevoerd.

De hervatbare importer staat nu in `scripts/import-private-binas.py` en is lokaal met twee pagina's in dry-run getest. De beheerder moet nog eenmalig de volledige import starten met een D1-token met uitsluitend D1 Edit-rechten. Daarna kan de reviewrunner per examenvraag relevante pagina's opzoeken, de originele scan intern laten controleren en alleen tabel-/onderdeelreferenties met paginabewijs opslaan. Bronbeelden en OCR-tekst blijven uitsluitend in de private D1-opslag; ze worden nooit toegevoegd aan GitHub, leerlingbundels of leerlingantwoorden. Hiervoor is een afzonderlijke D1-toegang voor de import-/reviewworkflow nodig; de bestaande Workers AI-token blijft beperkt tot AI-gebruik.


## Voorrang voor nieuwe examens — 26 december 2026

Nieuwe examens die na deze wijziging door Examenverwerker worden gepubliceerd, krijgen voorrang boven de bestaande syllabusachterstand.

- De eerste uitvoering legt de op dat moment gepubliceerde examencodes vast als uitgangsbestand. Bestaande examens worden daardoor niet achteraf ten onrechte als nieuw aangemerkt.
- Bij iedere volgende publicatie vergelijkt de runner de examencodes in het actuele bronmanifest met de eerder vastgelegde lijst.
- Nieuwe examencodes worden persistent bijgehouden in `examPriority.pendingExamKeys` in `cloudflare-ai-review-ledger.json`.
- Zolang er een nieuw examen in deze lijst staat, selecteert de syllabusplanner uitsluitend vragen uit die examens. De bestaande achterstand wordt dus niet gemengd in dezelfde verwerkingsbatch.
- Een nieuw examen verlaat de voorrangslijst pas wanneer **iedere vraag** van dat examen een `detailed_2028_review.status = complete` heeft met exact dezelfde actuele `sourceFingerprint` als het manifest.
- `control_required`, ontbrekende bronbeelden, een verouderde fingerprint of een onvolledige beoordeling tellen niet als afgerond. Als uitsluitend zulke controlepunten overblijven, pauzeert de runner de oude achterstand en wacht op herstel of inhoudelijke afhandeling.
- Zodra alle vragen van de voorrangsexamens volledig zijn gekoppeld, hervat de normale syllabuswachtrij automatisch.
- De planner blijft volledige contextgroepen bijeenhouden en behoudt de bestaande batchlimiet, bronhashcontroles, modelverificatie en gratis-daglimiet. De BiNaS-lane wordt door deze wijziging niet geactiveerd.
- De prioriteitsstatus is auditmetadata; ze keurt geen rubricering of leerlingbronbundel goed. De leerling-AI blijft uitgeschakeld.

De prioriteitsdetectie loopt na een geslaagde Examenverwerker-publicatie en bij de periodieke hervattingsruns. De wachtrij wordt opgeslagen in de bestaande reviewledger, zodat een nieuwe GitHub Actions-run of een volgende datasetpublicatie de voorrang niet verliest.


## Verbeteringen aan bewijsdekking en herbeoordeling — 1 januari 2027

- Handmatig geselecteerde contextfragmenten behouden hun expliciete `questionNumbers` in de onveranderlijke AI-bronbundel en sourceFingerprint. De planner voegt scopes van dezelfde fragment-ID samen; de reviewer krijgt het fragment uitsluitend bij de vragen die expliciet zijn genoemd. Automatische fragmenten met een herkenbare `before-q`- of `between-p`-grens behouden hun cumulatieve grenssemantiek.
- De bronrunner controleert nog steeds ieder geselecteerd beeld op de verwachte SHA-256, grootte en MIME-type voordat modelbytes worden aangeboden. De Clef-limiet is maximaal vier afbeeldingen per aanvraag. Bij meer beelden herhaalt iedere deelbatch alle niet-contextbeelden (waaronder de vraagafbeelding en, indien aanwezig, het officiële antwoordmodelbeeld) en verdeelt zij alle contextafbeeldingen over de batches. Er wordt niet geresized, stilzwijgend weggelaten of zonder volledige dekking machine-verified.
- Iedere Clef-deelbatch beoordeelt onafhankelijk dezelfde primaire CE-2028-kandidaat. Alleen als alle deelbeoordelingen geldig zijn en de bestaande exacte specificatie-, eindterm-, concept-, beheersingspaar-, bron- en betrouwbaarheidscontroles doorstaan, kan de vraag `machine_verified` worden. Een afgebroken batch blijft onvolledig en wordt niet als goedgekeurd behandeld.
- De primaire Gemma-retrievalkeuzelijst bevat maximaal 50 officiële CE-2028-specificaties in plaats van 30. De keuzes blijven uitsluitend afkomstig uit de juiste havo- of vwo-syllabusversie.
- Prompt v15 heropent uit v14 uitsluitend deze technische dekkingsfouten: `clef_verifier_image_limit_exceeded`, `selection_trace_shortlist_candidate_not_in_longlist` en `selection_trace_final_not_in_longlist`. Zodra een record daarnaast een inhoudelijke onzekerheid, lage confidence, modelverschil of onbekende code bevat, blijft het terminaal voor automatische herbeoordeling.
- Deze wijzigingen veranderen geen inhoudelijke confidence-drempels, exacte reviewer-overeenstemming, officiële CvTE-bronvereisten, BiNaS-privébeleid of menselijke publicatiegoedkeuring.

## Cloudflare-runcontrole — 1 januari 2027, namiddag en avond

De runs van deze dag zijn op resultaatniveau gecontroleerd; een groene GitHub Actions-status betekent niet automatisch dat een syllabusreview is geslaagd.

### Run #102 — 17:39–17:42 CET

- 16 syllabusvragen geselecteerd en 16 primaire Gemma-resultaten opgeslagen.
- 0 `machine_verified`; alle 16 resultaten werden `control_required`. Geen van deze 16 bereikte de onafhankelijke Clef-verifier.
- Oorzaak van de gezamenlijke technische afwijzing: `buildSyllabusCandidateLonglist` mocht 50 officiële kandidaten leveren, maar `validateSyllabusResult` had nog een harde grens van 30. Daardoor werd iedere longlist van 50 ten onrechte afgewezen met `selection_trace_longlist_invalid`.
- De vergelijking van de rubricering vóór en na deze run bevestigt dat de inhoudelijke velden van de 16 bestaande syllabus-koppelingen niet zijn gewijzigd. Voor twee eerder complete detailreviews is alleen de revalidatiestatus teruggezet naar `detail_review_pending_control_required`; de eindterm-, concept- en specificatiecodes zijn gelijk gebleven.
- De foutieve validatorgrens is hersteld in [PR #228](https://github.com/aadpors/biologie-in-ontwikkeling/pull/228). De validator gebruikt nu de centrale limiet van 50 en behoudt de overige controles.

De volgende 11 records hadden uitsluitend deze fout, met een intacte longlist van 50 unieke, oplopend gerangschikte kandidaten en een volledige shortlist:
- havo 2022 tijdvak 3: Q05, Q06, Q07, Q24, Q25, Q26, Q28 en Q31;
- havo 2023 tijdvak 1: Q06, Q10 en Q11.

De overige vijf — havo 2022 tijdvak 3 Q27, Q32 en Q39; havo 2023 tijdvak 1 Q07 en Q08 — bevatten daarnaast selectie- of taxonomyfouten en blijven handmatig geblokkeerd.

[PR #229](https://github.com/aadpors/biologie-in-ontwikkeling/pull/229) voegt een eenmalige, strikt begrensde herstart toe voor uitsluitend de 11 zuivere overflowgevallen. De controle vereist de opgeslagen runner-longlist, 50 unieke opeenvolgend gerangschikte verwijzingen, een valide shortlist van 2–5 kandidaten en de opname van de definitieve keuze in die shortlist. Gemengde fouten blijven terminal. Deze PR start zelf geen Cloudflare-aanroep en keurt niets goed.

### Run #103 — 20:05 CET

- 15 vragen geselecteerd; de eerste modelaanroep werd door Cloudflare geweigerd wegens de werkelijke dagelijkse Workers AI Free-toewijzing van 10.000 Neurons.
- `stoppedReason = cloudflare_free_quota_or_capacity`; 0 geldige reviewresultaten en 0 toegepaste wijzigingen.
- De weigering betrof `havo-2023-t1-q18`; er is geen betaalde fallback of upgrade gebruikt.
- De bestaande quiet period van 90 minuten liep tot 21:35:54 CET.

### Run #104 — 21:12 CET

- 15 vragen geselecteerd, maar 0 modelresultaten.
- De runner stopte vooraf met `cloudflare_quota_cooldown`, omdat de quiet period na de echte quotaweigering nog liep.
- Alleen de metadata-/modelpreflight is uitgevoerd; er is geen modelinferentie gedaan en er zijn geen reviewresultaten of usagewaarden gewijzigd.

### Stand na run #104

- De ledger bevat 25 resultaten met een reviewtijd op 1 januari: 1 `machine_verified` en 24 `control_required`. De enige `machine_verified` kwam uit de eerdere ochtendrun, niet uit run #102.
- Alle 1.189 bronbundels blijven `pending`; 0 zijn formeel goedgekeurd of beschikbaar voor leerlingen.
- De Cloudflare-worker blijft uitsluitend op de syllabusfase (fase 1). De BiNaS-lane en de koppelingen met beide bibliotheken blijven buiten de actieve verwerking.
- Een `machine_verified`-status is een interne dubbele modelcontrole, geen menselijke eindgoedkeuring of vrijgave voor leerlingen.

