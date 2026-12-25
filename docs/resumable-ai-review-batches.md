# Hervatbare AI-reviewbatches — BioScope

Laatst gecontroleerd: 24 december 2026  
Status: eerste lokale batchplanner toegevoegd; nog geen modelautomatisering of vrijgave ingeschakeld.

## Doel

De inhoudelijke beoordeling van de 1.189 examenbundels moet kunnen doorgaan zonder dat een lange chatsessie de voortgang vasthoudt. Elke batch moet zelfstandig hervatbaar zijn, aan een vaste bronfingerprint hangen en bij een fout niets gedeeltelijk als afgerond markeren.

De planner in **scripts/create-review-batch.mjs** is daarvoor de eerste bouwsteen. Hij leest de drie centrale registers, controleert dat alle 1.189 vraag-ID's overeenkomen, controleert iedere BiNaS-fingerprint tegen het manifest en leest de benodigde bestaande vraagbundels. Daarna maakt hij een batch met gedeelde contextfragmenten één keer opgenomen. Hij wijzigt geen bronbestand, rubricering, voortgang of goedkeuring en doet geen modelaanroep.

## Actuele uitgangspositie op main

Bron: **main**, manifestbundelversie **2026-12-24-af572c7**, BiNaS-voortgang gegenereerd op 24 december 2026 om 19:04 UTC.

| Proces | Status | Aantal |
|---|---|---:|
| CE 2028-detailrubricering | Volledig op specificatieniveau herbeoordeeld | 158 |
| CE 2028-detailrubricering | Nog te herbeoordelen | 1.031 |
| BiNaS | Gevalideerd: tabel, hints en aansluiting CV gecontroleerd | 38 |
| BiNaS | Geen BiNaS nodig, inhoudelijk beoordeeld | 124 |
| BiNaS | Tabelverwijzing en relevantie gecontroleerd | 63 |
| BiNaS | Concept-hints, nog inhoudelijk te controleren | 786 |
| BiNaS | Bestaande verwijzing moet nog worden geverifieerd | 31 |
| BiNaS | Nog niet gestart | 147 |
| AI-bronbundels | Technisch compleet | 1.189 |
| AI-bronbundels | Menselijk goedgekeurd en beschikbaar | 0 |

De BiNaS-queue telt daarmee 1.027 nog niet afgeronde records. De 786 concept-hints zijn geen 786 gevalideerde hints. De 63 gecontroleerde tabelverwijzingen zijn evenmin automatisch een validatie van de bijbehorende hinttekst. De 124 no_binas_needed-beslissingen zijn inhoudelijke beoordelingen en mogen niet opnieuw als open werk worden ingepland.

De manifest-, BiNaS- en syllabusregisters bevatten op dit meetmoment dezelfde 1.189 vraag-ID's. Voor de BiNaS-records is de sourceFingerprint vergeleken met het manifest; er zijn geen verschillen gevonden.

**Vrijgave blijft apart:** alle 1.189 AI-bronbundels in manifest.json staan nog op pending; 0 zijn goedgekeurd of beschikbaar. Een syllabusreview of BiNaS-review is geen menselijke bronvrijgave.

## Batchplanner lokaal gebruiken

Voer dit uit vanuit de repository-root in PowerShell. De planner groepeert vragen per examen en gedeelde context. Een contextgroep wordt nooit over twee batches geknipt; de batch kan daardoor iets groter zijn dan de ingestelde limiet.

~~~powershell
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
node scripts/create-review-batch.mjs --lane syllabus --limit 8 --out ".bioscope-review/syllabus-$stamp.json"
node scripts/create-review-batch.mjs --lane binas --limit 8 --out ".bioscope-review/binas-$stamp.json"
~~~

De map .bioscope-review is lokaal en wordt genegeerd door Git. Het resultaat is een kandidaatbatch met:
- vraag-ID's en exacte sourceFingerprints;
- de huidige rubricering en/of bestaande BiNaS-status;
- vraagbeelden, gedeelde contextbeelden en officiële CV-/aanvullingsbeelden als bron-URL's met hashes;
- al aanwezige hints, tabelverwijzingen en redactionele notities;
- de broncommit en hash van de gebruikte registers.

De batchplanner weigert te werken als een register een vraag mist, fingerprints verschillen, een bronbundel ontbreekt of de bronbundel bij een andere datasetversie hoort. Het uitvoerbestand wordt met exclusieve aanmaak geschreven en overschrijft dus nooit een eerdere batch.

Gebruik één lane per run. Voor syllabusreview is de uitgangsbasis uitsluitend CvTE-syllabus biologie havo/vwo 2028 versie 2, voor het centraal examen. Het uitgestelde SLO-programma vanaf 2029 is geen actieve rubriceringsbasis.

Voor BiNaS reviewt de worker eerst bestaande concepten en verwijzingen. Alleen een rechtstreeks relevante tabel mag worden behouden of toegevoegd. Bij twijfel, onduidelijke bronweergave of onzekere koppeling is de uitkomst control_required, niet een gok.

## Privé-BiNaS als Google Drive-resource

De gebruiker heeft toestemming gegeven om de BiNaS 7-PDF in zijn eigen Google-omgeving te gebruiken. De huidige voorkeursroute is om de PDF door de gebruiker zelf in een privé Google Drive-map te bewaren en die Drive-file rechtstreeks als resource aan een Antigravity Remote Agent-project te koppelen. De agent kan een gekoppeld Drive-bestand op aanvraag lezen. De volledige PDF blijft buiten GitHub, BioScope en openbare opslag.

Upload of koppel de PDF alleen als de gebruiksrechten van het eigen exemplaar cloudopslag en verwerking toestaan. De toestemming van de gebruiker bewijst op zichzelf niet dat de licentie dit toestaat. Deel geen leerlingnamen, leerling-ID's of leerlingantwoorden. Behandel Drive-toegang als expliciet verleende projecttoegang, niet als een publieke bron.

Gemini Notebook kan optioneel handmatig in de browser worden gebruikt voor naslag. De Gemini Notebook API/MCP is geen automatische Q&A-verbinding: de gepubliceerde MCP-toolset biedt notebook- en bronbeheer, maar geen tool om inhoudelijke vragen aan notebookbronnen te stellen of notebookantwoorden terug te halen.

## Antigravity Remote Agents — voorkeursroute

Gebruik een Remote Agent-project met zowel de BioScope GitHub-repository als de privé BiNaS-PDF uit Google Drive als resources. De agent draait in Google's cloud en kan blijven werken wanneer de eigen pc slaapt of de browser sluit. De gratis persoonlijke accountlaag biedt Remote Agents met een wekelijkse quota; Google One Basic verhoogt die AI-quota niet.

Terugkerende cloudautomatiseringen die op vaste tijden draaien terwijl de gebruiker offline is, vereisen Google AI Pro/Ultra of een geschikt zakelijk plan. Die mogelijkheid gebruiken we niet. Start een Remote Agent-sessie handmatig en laat hem één afgebakend doel uitvoeren met de /goal-opdracht. Hervat wanneer de gratis quota of een veilige controlegrens wordt bereikt. Geen belofte van onbeperkt, permanent of volledig zelfstandig nachtelijk werk.

Beveiliging:
1. Kies voor de Remote Agent expliciet **Request Review**; laat de ruimere Turbo/Always proceed-instelling niet ongemerkt actief.
2. Geef de agent uitsluitend rechten die nodig zijn voor een aparte branch en draft-PR.
3. Geen push naar main, geen merge, geen productiepublicatie, geen Worker-deployment en geen wijziging van AI-bronvrijgave.
4. Geen API-key of betaalde AI-credits gebruiken; betaalde overages blijven uit.
5. De batchplanner blijft vóór iedere inhoudelijke beoordeling verplicht: vraag-ID's, sourceFingerprints en volledige bundelhashes moeten overeenkomen.
6. Bij quota-uitputting, ontbrekende bron, afwijkende fingerprint of ongeldige JSON stopt de agent zonder statuswijziging.

## Reviewresultaat en statusregels

Een model levert uitsluitend een kandidaatresultaat op. Het mag:
- een bestaande tabelverwijzing als direct, indirect of niet-relevant beoordelen;
- twee eigen hintstappen voorstellen of een concept aanpassen;
- uitleggen waarom geen BiNaS-tabel nodig is;
- ontbrekende visuele broncontrole of een onduidelijke CV-nuance markeren als control_required.

Een model mag niet:
- validated, approved of available toekennen;
- een bronfingerprint aanpassen of een andere fingerprint accepteren;
- een ontbrekende BiNaS-tabel invullen op basis van alleen algemene kennis;
- BiNaS-tekst, tabellen, waarden, afbeeldingen of scans in de kandidaatuitvoer opnemen;
- de Examenverwerker-stap of de bronvrijgaveprocedure automatisch als afgerond markeren.

Een afzonderlijke import-/validatiestap moet later de kandidaatbatch toetsen op vraag-ID, fingerprint, tabelcodes, hintstructuur, CV-aansluiting en verplichte controles. Daarna volgt inhoudelijke controle. De bestaande expliciete menselijke review en scripts/apply-ai-source-review.mjs blijven de enige route voor formele brongoedkeuring.

## Openstaande wijzigingen die vóór inhoudelijke samenvoeging moeten worden gereconcilieerd

Op 24 december 2026 stonden onder meer deze relevante PR's nog open:
- #160: exacte CvTE CE 2028-specificatie-index en hardere validatie. Eerst inhoudelijk/technisch controleren; toekomstige rubricering moet deze strengere validatie gebruiken.
- #177: havo 2022 tijdvak 1 Q31–34; de PR verwacht 162 detailbeoordelingen na samenvoeging.
- #178: vwo 2024 tijdvak 2 Q17–24.
- #175: oudere havo 2022 tijdvak 1 Q1–13-PR met een inmiddels achterhaalde verwachte totaaltelling; niet zonder diff-/fingerprintcontrole samenvoegen.
- #167, #170 en #174: afzonderlijke BiNaS-/hintwijzigingen in editorial overrides en tests.
- #159: private BiNaS-opslag via Cloudflare R2. Deze is nog niet samengevoegd of gedeployed. De Gemini Notebook-route kan de noodzaak van die opslag veranderen; laat deze PR daarom open totdat de gekozen privébronroute definitief is.

Deze batchplanner verandert geen van die PR's. Verwerk overlappende wijzigingen eerst door de actuele diffs te vergelijken; merge geen verouderde reviewbatch alleen op basis van de PR-beschrijving.

## Hervatstrategie

- Syllabuslane: één gedeelde contextgroep per batch; begin met 8 vragen als richtwaarde, maar splits een contextgroep nooit.
- BiNaSlane: controleer bestaande concept-hints en tabelverwijzingen per contextgroep. Grotere contextgroepen mogen als geheel worden verwerkt.
- Per batch: bronfingerprints controleren → context één keer inspecteren → vraag en CV per vraag nalopen → BiNaS alleen bij directe relevantie controleren → conceptresultaat genereren → deterministic validation → menselijke controle.
- Alleen een volledig gevalideerde batch mag in een afzonderlijke bron-PR worden vastgelegd. Houd de statusgenerator en manifestbouw als afzonderlijke laatste stap.
- Een time-out of lege/quota-geweigerde modeluitvoer betekent: batch opnieuw plannen vanaf het onveranderde register; nooit een halve batch als gereed tellen.

## Voorkeursroute herzien — Antigravity Remote Agents + Drive + GitHub (24 december 2026)

De actuele voorkeursroute voor de inhoudelijke batchverwerking is gewijzigd na verificatie van de Google-documentatie. Gebruik niet langer de aanname dat een lokale Antigravity CLI-runner op zichzelf de beste route is.

### Waarom deze route beter past

Google Antigravity Remote Agents draaien in een door Google beheerde cloudomgeving. Een lopende agenttaak kan doorgaan wanneer de browser wordt gesloten of de eigen pc slaapt. Een Remote Agent-project kan drie soorten bronnen koppelen:
- de BioScope GitHub-repository (voor de bronbundels, scripts, tests en review-PR's);
- een bestand of map uit de eigen Google Drive (voor de privé BiNaS 7-PDF);
- aanvullende projectinstructies en scripts.

De agent leest gekoppelde Drive-bestanden op aanvraag. Gebruik daarom voor de BiNaS-PDF een privé Drive-bestand als projectresource, niet een publieke URL, GitHub-bestand of openbare R2-bucket. De upload naar Google Drive en de toegang voor het Remote Agent-project moeten door de gebruiker zelf worden ingesteld. Verifieer vóór cloudverwerking dat de gebruiksrechten van het eigen BiNaS-exemplaar dit toestaan.

### Wat het gratis account wel en niet biedt

- Remote Agents zijn beschikbaar voor persoonlijke Google-accounts, ook op het gratis niveau. Er is een beperkte agentquota die wekelijks wordt vernieuwd.
- Google One Basic is geen Google AI Pro-abonnement en verhoogt deze agentquota niet.
- De terugkerende cloudautomatiseringen (scheduled automations die doorlopen als de gebruiker offline is) vereisen Google AI Pro/Ultra of een daarvoor geschikt zakelijk plan. Die route gebruiken we dus niet.
- De gratis werkwijze is: één Remote Agent-sessie starten, deze een afgebakend doel geven met het commando /goal, batches laten verwerken en de sessie hervatten wanneer de quota of een veilige controlegrens wordt bereikt. Geen belofte van onbeperkt of volledig zelfstandig nachtelijk werk.
- Geen API-key of AI-credits gebruiken. Zet betaalde overages uit en controleer de account-/quotaweergave vóór grotere runs.

### Beveiligde uitvoeringsinstellingen

1. Maak in Antigravity een Remote Project aan en koppel de BioScope-repository via de persoonlijke GitHub-koppeling.
2. Voeg de BiNaS-PDF vanuit Google Drive als privé Resource toe. Upload niet naar een openbare repo of publieke opslag.
3. Kies voor Remote Agents expliciet de permission preset Request Review. De standaardinstelling kan ruimer zijn (Turbo/Always proceed); laat die niet ongemerkt actief voor dit project.
4. Geef de agent alleen de taak om kandidaatresultaten in een aparte branch of PR te maken. Geen wijzigingen op main, geen merge, geen productiepublicatie, geen Worker-deployment en geen wijziging van AI-bronvrijgave.
5. Houd de reeds gebouwde batchplanner als eerste stap: vraag-ID's, bronfingerprints en volledige bundelhashes moeten kloppen voordat inhoudelijke beoordeling start.
6. Laat de agent per contextgroep werken, resultaten als JSON-kandidaat opslaan en daarna een aparte verifier draaien. Als een vraagbeeld, correctievoorschrift, aanvulling of BiNaS-pagina niet aantoonbaar is gecontroleerd, is de status control_required.
7. Stop zonder statuswijziging bij quota-uitputting, ontbrekende bron, afwijkende fingerprint of ongeldige uitvoer. Geen automatische goedkeuring, ook niet wanneer de AI-verifier akkoord geeft.

### Gemini Notebook API: aanvullende functie, geen primaire reviewworker

De Gemini Notebook API is sinds november 2026 in Early Access Public Preview en kan gratis notebooks en bronnen beheren. De MCP-server biedt acht tools voor notebookbeheer, toevoegen/uploaden van bronnen en het lezen van bronmetadata. Deze API/MCP-interface biedt op dit moment geen tool om inhoudelijke vragen aan de notebook te stellen of notebookantwoorden op te halen. Hij is daarom géén directe vervanging voor de reviewworker.

Gemini Notebook kan desgewenst door de gebruiker in de browser worden gebruikt voor handmatige bronraadpleging. Voor batchautomatisering gebruiken we liever de BiNaS-PDF als privé Google Drive-resource in Antigravity Remote Agents, zodat dezelfde agent zowel repository als naslagbron kan zien. De Notebook API kan later nog nuttig zijn voor bronbeheer, maar is nu geen vereiste.

De API-preview kent aparte project- en gebruikerslimieten en accountlimieten voor aantal notebooks en bronnen. De limieten die Google publiceert noemen Free/Plus/Pro/Ultra; ga er niet vanuit dat Google One Basic extra notebook- of AI-capaciteit geeft. Gebruik de API dus niet tenzij daar een concrete noodzaak voor ontstaat.

### Eerstvolgende test

Voer één pilot uit met één contextgroep van maximaal 8 vragen:
- koppel de repository en BiNaS-PDF als Remote Project-resources;
- laat de agent eerst uitsluitend bronbeschikbaarheid en het lezen van één relevante BiNaS-pagina testen;
- voer daarna één BiNaS-reviewbatch uit in kandidaatmodus;
- controleer vraagbeeld, context, CV, tabelrelevantie, hints, sourceFingerprint en bundelhash;
- laat de agent uitsluitend een draft-PR openen; geen merge.

Pas na een geslaagde pilot schalen we op naar grotere contextgroepen en de syllabuslane. De PDF blijft in de privé Drive-resource en wordt niet naar de repository gekopieerd.

## Gewenste eindwerking — gebruiker levert geen batches aan

De batchplanner is uitsluitend een intern onderdeel van een automatische verwerkingsstraat. De gebruiker hoeft geen vraagnummers, contextgroepen, batchgroottes of vervolgopdrachten aan te leveren. De bestaande achterstand wordt via een eenmalige backfill afgewerkt; daarna start verwerking vanzelf na iedere nieuwe of gewijzigde Examenverwerker-sync. De bestaande publicatieworkflow detecteert syncs en bouwt nu al de dataset, maar voert nog geen inhoudelijke AI-rubricering of BiNaS-review uit. De volledige gewenste keten, inclusief statusmodel, publicatiegrenzen en de beperking van de gratis Google-route, staat in `docs/automatic-exam-processing.md`.


## Actuele uitvoeringsroute — Cloudflare Workers AI (25 december 2026)

De eerdere secties over Antigravity Remote Agents, Google Drive en Gemini Notebook zijn historische ontwerpopties en **niet** de gekozen uitvoeringsroute. De gebruiker heeft Cloudflare gekozen; werk vanaf hier niet verder aan de Google-route.

### Wat in PR #179 is gebouwd
- Een fingerprint-gebonden batchplanner voor de huidige achterstand en toekomstige Examenverwerker-syncs.
- Een Cloudflare Workers AI-reviewrunner met twee onafhankelijke modellen: Gemma 4 als primaire reviewer en Qwen 3.8 als verifier.
- Aparte syllabus- en BiNaS-lanes. De syllabuslane gebruikt uitsluitend de CvTE-havo/vwo-CE-syllabi 2028 versie 2. De BiNaS-lane gebruikt alleen de beperkte metadata-index van bestaande tabelverwijzingen.
- Een apply-stap die bronfingerprints en bundelhashes opnieuw controleert, de onafhankelijke modellen deterministisch vergelijkt en alleen kandidaatstatussen opslaat. Nieuwe hints blijven concepten; BiNaS-tabelkandidaten blijven onbevestigd totdat de exacte privépagina is gecontroleerd.
- Quotareservering, foutclassificatie en hervatbare verwerking. De interne reserve is 7.000 geschatte neurons per UTC-dag binnen het officiële Free-quotum van 10.000. 3036 betekent dagelijkse quota-uitputting; 3040 is tijdelijke capaciteitstekortkoming; 5035 is een Paid-only model. Een onbekende fout stopt de run.

### Grenzen die niet mogen verschuiven
- De Cloudflare AI-runner krijgt geen leerlingen-ID's, namen of leerlingantwoorden.
- De volledige BiNaS 7-PDF, scans en tabelinhoud blijven privé en worden niet naar GitHub of de Workers AI-prompt gekopieerd. De huidige BiNaS-lane claimt niet de exacte privépagina te hebben gezien.
- Geen R2-gebruik of R2-configuratie/deployment; PR #159 is een afzonderlijk, ongemerged voorstel en blijft buiten deze uitvoering.
- Geen Workers Paid, billing upgrade, AI Gateway Unified Billing, credits of betaalde fallback.
- Geen automatische brongoedkeuring: machine review is kandidaatbeoordeling, niet menselijke vrijgave.
- Geen merge, live publicatie of Worker-deployment zonder expliciete vrijgave.

### Uitvoeringsstatus en resterende activatie
De technische runner is gebouwd, maar er zijn nog geen AI-inferentieaanroepen op examendata uitgevoerd. De workflow staat fail-closed. Voor GitHub Actions is een afzonderlijke repository-secret nodig: `CLOUDFLARE_API_TOKEN`. De repositoryvariabelen `CLOUDFLARE_ACCOUNT_ID`, `BIOSCOPE_CLOUDFLARE_AI_ENABLED` en `BIOSCOPE_CLOUDFLARE_FREE_PLAN_CONFIRMED` moeten eveneens bewust worden ingesteld. Dit staat los van de al bestaande Cloudflare-verbinding van ChatGPT; de verbinding hoeft niet opnieuw te worden gemaakt. Het GitHub-token moet account-scoped zijn met alleen Workers AI Read en Workers AI Edit. De beschikbare GitHub-verbinding kan de secretinhoud niet inspecteren.

### Runner-eisen die al zijn aangescherpt
- Bronafbeeldingen worden eerst byte-voor-byte op SHA-256 gecontroleerd. De Workers AI REST API verwacht voor image parts een inline data-URL; de runner gebruikt alleen de geverifieerde bytes in het geheugen.
- Tijdelijke bronbeeld-503's worden opnieuw geprobeerd met cache-busting.
- Een 403 door onvoldoende tokenrechten wordt niet als Paid-only model geïnterpreteerd en blokkeert de volledige queue niet permanent.
- No-BiNaS-records met nog niet-gevalideerde hints worden niet overgeslagen: 67 dergelijke records zijn weer in de BiNaS-queue opgenomen en worden na een AI-reviewmarker niet dubbel ingepland.

Officiële Cloudflare-bronnen:
- https://developers.cloudflare.com/api/ai/methods/run-model/
- https://developers.cloudflare.com/workers-ai/platform/pricing/
- https://developers.cloudflare.com/workers-ai/observability/errors/
