# Privacyreview — meldingen in BioScope

> **Status: concept voor beoordeling. Niet publiceren en niet als privacygoedkeuring beschouwen.**
>
> Dit document beschrijft de technische verwerking van de meldfunctie. Het stelt geen juridische grondslag, verantwoordelijke, bewaartermijn of verwerkersovereenkomst vast. Die punten moeten vóór activering door de bevoegde privacyverantwoordelijke worden bevestigd.

## 1. Doel en werking

De meldfunctie laat leerlingen en docenten een inhoudelijke of technische fout op een BioScope-pagina of examenvraag melden. Een melding komt in een afgeschermde beheerinbox en wordt daar door een permanente BioScope-beheerder beoordeeld. Een melding leidt niet automatisch tot een wijziging van examenmateriaal of code.

## 2. Gegevensinventaris

| Gegeven | Waarom verwerkt? | Waar opgeslagen? |
|---|---|---|
| Categorie en vrije tekst (10–3000 tekens) | Begrijpen en onderzoeken van de melding | `public.bioscope_problem_reports` |
| Paginatitel en pad, zonder querystring of hash | De gemelde plaats kunnen terugvinden | Dezelfde meldingentabel |
| Vraag-ID, vraagnummer, niveau, examenjaar en tijdvak (alleen bij een examenvraag) | De juiste examenvraag identificeren | Dezelfde meldingentabel |
| Contextlabel | De pagina of context herkennen | Dezelfde meldingentabel |
| Status, interne notitie en tijdstempels | Beoordeling en opvolging | Dezelfde meldingentabel |
| HMAC-SHA-256-hash van het door de Cloudflare-edge aangeleverde IP-adres | Netwerkbrede limiet vóór Siteverify, zodat ook ongeldige tokenpogingen de externe botcontrole niet onbegrensd kunnen aanroepen | Afgeschermde tabel `bioscope_private.problem_report_attempts`; drempel 24 uur, feitelijk maximaal circa 24 uur en 5 minuten door de vijfminuten-cron |
| SHA-256-hash van het na Siteverify geverifieerde Turnstile-token | Ook vrijwel gelijktijdige of cross-IP-tokenreplay atomisch afwijzen | Afzonderlijke afgeschermde tabel `bioscope_private.problem_report_token_claims`; verwijdering na 10 minuten (uiterlijk circa 15 minuten door de vijfminuten-cron) |

De meldingentabel bevat geen afzonderlijk veld voor naam, e-mailadres, leerlingaccount-ID, leerlingantwoord, chatbericht, user-agent of onversleuteld IP-adres. Er is geen uploadfunctie. De private tabellen bewaren geen ruwe IP-adressen of ruwe Turnstile-tokens. Voor elke toegestane, goed gevormde inzendpoging berekent de Edge Function eerst een HMAC-netwerkhash en reserveert daarmee vóór Siteverify een netwerkbrede rate-limitplaats. Ook een later afgewezen of verlopen Turnstile-token telt als poging; dit voorkomt dat ongeldige verzoeken de externe Siteverify-dienst onbegrensd kunnen aanroepen. Het HMAC-record komt na 24 uur in aanmerking voor verwijdering; de vijfminuten-cron verwijdert het daarna, waardoor de beoogde bewaartijd bij tijdige cronuitvoering circa 24 uur en 5 minuten is. Als de opschoontaak niet draait of wordt vertraagd, kan de werkelijke bewaartijd langer zijn; daarom moet de cronuitvoering vóór activering worden gecontroleerd en bewaakt. Pas na succesvolle Siteverify maakt de functie een eenrichtings-SHA-256-hash van het token. De database claimt die hash in een aparte private tabel met een transactionele advisory lock en unieke primaire sleutel, zodat één token maximaal één melding kan opslaan, ook bij gelijktijdige verzoeken of wisseling van IP-adres. De tokenhash wordt na tien minuten verwijderd; door de vijfminuten-cron is de beoogde bewaartijd bij tijdige uitvoering ongeveer vijftien minuten. Bij uitval of vertraging van de cronjob kan de werkelijke bewaartijd langer zijn. De vrije tekst kan desondanks persoonsgegevens bevatten wanneer een melder die zelf invoert; de waarschuwing in het formulier kan dat niet technisch uitsluiten. Interne beheerdersnotities kunnen eveneens persoonsgegevens bevatten en moeten daarom dezelfde zorgvuldigheid krijgen als meldingen.

De HMAC-hash is een afgeleide netwerkidentifier. Of het oorspronkelijke IP-adres en de hash in deze concrete verwerking persoonsgegevens zijn, moet contextueel worden beoordeeld. Een gedeeld extern IP-adres dat uitsluitend aan de school als rechtspersoon is toegewezen, identificeert op zichzelf het schoolnetwerk en niet automatisch een individuele leerling of docent. De Autoriteit Persoonsgegevens geeft aan dat gegevens over rechtspersonen in beginsel geen persoonsgegevens zijn, tenzij zij in de concrete context ook iets over een natuurlijke persoon zeggen ([uitleg AP](https://autoriteitpersoonsgegevens.nl/nl/over-privacy/persoonsgegevens/wat-zijn-persoonsgegevens)). Het Hof van Justitie heeft in de zaak *Breyer* geoordeeld dat een dynamisch IP-adres voor een websitebeheerder persoonsgegevens kan zijn wanneer die beheerder met redelijkerwijs beschikbare juridische middelen de bezoeker met aanvullende informatie kan identificeren ([zaak C-582/14](https://curia.europa.eu/site/upload/docs/application/pdf/2016-10/cp160112en.pdf)). Bij een gedeelde schoolverbinding is daarom relevant of de school of een andere betrokken partij tijdstippen uit de logbestanden redelijkerwijs kan koppelen aan bijvoorbeeld interne netwerk-, DHCP-, firewall- of inlogregistraties. Die koppelmogelijkheid is voor deze BioScope-opzet nog niet vastgesteld; we mogen dus noch automatisch aannemen dat elk school-IP een persoonsgegeven is, noch zonder onderzoek concluderen dat het nooit persoonsgegevens kan zijn. De HMAC-hash maakt de verbinding niet individueel identificeerbaar voor BioScope op zichzelf, maar blijft een herkenbare code voor hetzelfde publieke netwerkadres zolang dezelfde geheime sleutel wordt gebruikt. De Edge Function gebruikt het client-IP voor de HMAC-rate-limit vóór de Siteverify-aanroep, maar stuurt het niet óók als het optionele `remoteip`-veld mee bij Siteverify. Cloudflare's Turnstile Privacy Addendum (laatst bijgewerkt 18 juni 2025) noemt client-IP, TLS-fingerprint, de User-Agent-header, sitekey en origin als signalen die Turnstile verwerkt ([officiële toelichting](https://www.cloudflare.com/turnstile-privacy-policy/)). Het addendum beschrijft twee afzonderlijke rollen: Cloudflare is verwerker wanneer het deze signalen gebruikt om op instructie van de websitebeheerder botdetectie te leveren, maar is zelfstandig verwerkingsverantwoordelijke wanneer het dezelfde signalen gebruikt om Turnstile en de botdetectie te verbeteren. Voor betrokkenen in de EU/UK vermeldt Cloudflare gerechtvaardigd belang als grondslag voor dat eigen verbeterdoel. Dat tweede doel valt dus niet zonder meer onder de rol van verwerker of onder de verwerkersafspraken van de school; de eigen verwerkingsgrondslag, transparantie, bewaartermijn en eventuele bezwaar-/opt-outmogelijkheden moeten apart worden beoordeeld. Het is nog niet vastgesteld of en hoe dit zelfstandige verbeterdoel voor de BioScope-widget kan worden beperkt. Het weglaten van `remoteip` voorkomt dus alleen een extra verzending vanuit de Edge Function; het haalt de client-IP-verwerking door de widget niet weg. Omdat meerdere leerlingen en docenten achter hetzelfde schooladres kunnen zitten, groepeert de huidige limiter die gebruikers als één verbinding en kan hij hen niet onderling onderscheiden. De grens van 40 inzendingen per 15 minuten en 200 per 24 uur geldt dus voor het gedeelde netwerk als geheel, niet per persoon. De Edge Function reserveert vóór Siteverify een rate-limitplaats. Daardoor tellen ook goed gevormde pogingen mee waarvan de Turnstile-token ongeldig blijkt. Een aparte `pg_cron`-taak verwijdert HMAC-attemptrecords ouder dan 24 uur en een tweede taak verwijdert tokenclaimhashes ouder dan tien minuten; beide taken draaien elke vijf minuten. Ze worden pas actief nadat de migratie bewust op een omgeving is toegepast; ze draaien nog niet op productie.

## 2a. Beoordeling IP-adres van een gedeeld schoolnetwerk

Een gedeeld publiek IP-adres van een school moet niet zonder meer als persoonsgegeven worden bestempeld. Als het adres alleen de school als rechtspersoon of het gedeelde schoolnetwerk aanduidt en er geen redelijkerwijs beschikbare koppeling naar een natuurlijke persoon is, betreft de informatie in die context in beginsel gegevens over de organisatie. De beoordeling verandert mogelijk wanneer het IP-adres wordt gecombineerd met een nauwkeurig tijdstip en aanvullende registraties waarmee een specifieke gebruiker of apparaat kan worden teruggevonden. De relevante vraag is dus niet alleen of het IP-adres technisch een gebruiker vertegenwoordigt, maar welke aanvullende informatie beschikbaar is voor de verwerkingsverantwoordelijke, verwerker of andere partij en of identificatie redelijkerwijs mogelijk is.

Voor BioScope moet nog worden vastgesteld:
- of de school voor leerlingen, docenten en gasten één publiek NAT-/gateway-adres gebruikt of meerdere adressen;
- of de school netwerk- of authenticatielogs heeft waarmee een verzoektijdstip aan een persoon of apparaat kan worden gekoppeld;
- welke partijen toegang hebben tot die aanvullende gegevens en of koppeling voor dit doel redelijkerwijs mogelijk is;
- of de Supabase- en Cloudflare-platformlogs dezelfde bron-IP, tijdstippen of aanvullende kenmerken vastleggen.

De HMAC-limiter is in elk geval een **netwerkbrede spamrem**, geen leerlingidentificatie. Hij telt alle inzendingen vanaf hetzelfde publieke egress-IP bij elkaar op. De huidige limieten zijn daarom schoolbreed wanneer de school één gedeeld uitgaand IP-adres gebruikt. Dit moet in de gebruikerstest worden gecontroleerd zodat niet een hele klas of school onbedoeld wordt geblokkeerd.

## 3. Gegevensstroom en partijen

1. De browser verstuurt de melding via de Supabase Edge Function `bioscope-submit-problem-report`. De browser schrijft niet rechtstreeks naar de database.
2. De Edge Function controleert de Origin, valideert de velden en laat de Turnstile-token server-side door Cloudflare controleren.
3. Na een geslaagde botcontrole wordt de verbindingshash gecontroleerd en wordt de melding in Supabase opgeslagen.
4. Een permanente BioScope-beheerder leest en behandelt meldingen via de bestaande beheeromgeving.

Technische configuratie op het moment van schrijven:
- Supabase-project: `biologie-in-ontwikkeling`, primaire projectregio `eu-north-1` (Stockholm). Supabase documenteert dat de primaire database en backups in de gekozen regio staan; dit betekent niet dat alle accountmetadata, telemetrie, logs en supportverwerking uitsluitend daar plaatsvinden.
- Het gekoppelde Supabase-account staat op het Free-plan. De meldtabellen en Edge Function zijn nog niet op productie uitgerold.
- De Cloudflare Turnstile-widget `BioScope meldingen` is aangemaakt in modus `managed` voor `bioscope.edu.eu.org`, `aadpors.github.io`, `localhost` en `127.0.0.1`. De publieke sitekey staat op de previewbranch in `assets/problem-reports-config.js`. De gebruiker bevestigt dat de bijbehorende geheime sleutel rechtstreeks in Supabase Edge Function Secrets is opgeslagen als `CLOUDFLARE_TURNSTILE_SECRET_KEY`; de beschikbare Supabase-verbinding kan de aanwezigheid van de secret niet onafhankelijk uitlezen. De widget is nog niet door de live BioScope-site aangeroepen.
- Een read-only, gehoste controle op 2 januari 2027 heeft de publieke projecthostname paarsgewijs getest. De normale CORS-preflight bereikte de Supabase API Gateway (HTTP 200); het gateway-event bevatte `cf_connecting_ip`, `cf_ray` en `request.cf.colo`. Dezelfde preflight met een door de client ingestelde `CF-Connecting-IP` werd door Cloudflare geweigerd (HTTP 403 / Error 1000) en leverde geen bijbehorend Supabase Gateway-event op. Dit bevestigt dat de geteste publieke hostname deze vervalste header-aanvraag vóór Supabase blokkeert. Het bewijst niet dat iedere alternatieve directe originroute onmogelijk is; dat blijft een vrijgavepunt voor de IP-gebaseerde rate-limit.

### Extra aandachtspunt: logging door Supabase zelf

Ook wanneer de BioScope-code geen IP-adres of user-agent in de meldingentabel opslaat, kan de infrastructuur van Supabase aanvraagmetadata verwerken en loggen. Dit is een afzonderlijke gegevensstroom naast de gegevens die BioScope zelf opslaat.

De actuele Supabase-documentatie maakt onderscheid tussen API Gateway-logs (`edge_logs`), database-/Postgreslogs en afzonderlijke Edge Function-invocationlogs (`function_edge_logs`). De gepubliceerde logreferentie noemt onder meer IP-headers, User-Agent, Referer, request-URL/search, Cloudflare-verbindingssignalen en Auth-gerelateerde metadata.

**Read-only controle van de daadwerkelijke projectlogs:** in het beschikbare 24-uursvenster (van 1 januari 2027 16:45:50 UTC tot 2 januari 2027 14:39:52 UTC) waren 971 API Gateway-events aanwezig. Ik heb uitsluitend aantallen en veldnamen opgevraagd, geen individuele logregels, IP-adressen, gebruikers-ID's, sessie-ID's, querywaarden of refererwaarden bekeken. In alle 971 events waren de velden `request.headers.cf_connecting_ip`, `request.headers.user_agent` en `request.cf.botManagement.ja4` gevuld. Een Referer (`request.headers.referer`) was aanwezig in 916 events. In 100 events waren Auth-gebruiker-, JWT-subject- of sessiemetadata aanwezig (`request.sb.auth_user`, `request.sb.jwt.authorization.payload.subject` of `request.sb.jwt.authorization.payload.session_id`). In 146 events was een request-querystring (`request.search`) aanwezig. Dit bevestigt dat de platformlogs niet alleen netwerk- en browserinformatie kunnen bevatten, maar in sommige gevallen ook pseudonieme account-/sessie-identifiers en querystringmetadata. Daarnaast is op 2 januari 2027 een afzonderlijke gecontroleerde gatewaypreflight uitgevoerd met een unieke audit-User-Agent. De normale preflight verscheen als één HTTP-200-event met Cloudflare-Ray-ID, edge-colo en het veld `cf_connecting_ip`; de poging met een door de client ingestelde `CF-Connecting-IP` verscheen niet in de Gateway-logs, omdat Cloudflare deze al aan de edge met HTTP 403 / Error 1000 had geweigerd. De controle heeft uitsluitend het bestaan van de velden en aantallen vastgesteld; het IP-adres zelf is niet opgevraagd of weergegeven.

De meldfunctie is nog niet gedeployed en komt daarom niet voor in deze meting. Bij toekomstige activering moet worden vastgesteld welke logvelden voor de Functions-route worden vastgelegd. De volledige querystring kan in Gateway-logs voorkomen; gebruik daarom geen geheimen, leerlingantwoorden, toegangscodes of tokens in Supabase API-queryparameters. Houd gevoelige waarden in de POST-body waar het API-contract dat ondersteunt, en log die body niet zelf.

De actuele Supabase-documentatie vermeldt voor het Free-plan één dag retentie voor API- en databaselogs. Bevestig afzonderlijk welke retentie voor `function_edge_logs` geldt; neem niet zonder bewijs aan dat dezelfde termijn van toepassing is. Supabase biedt daarnaast een bèta-instelling **Errors Only**. Deze is projectbreed: ze filtert niet-foutieve Postgres- en API Gateway-events, maar Edge Function-logs blijven volgens de documentatie wel worden verwerkt. Deze instelling is dus geen volledige oplossing en wordt niet zonder beoordeling gewijzigd.

Dit betekent concreet:
- De meldingentabel en de eigen Edge Function kunnen vrij blijven van naam, e-mail, account-ID, ruwe IP-adressen en user-agent.
- Dat betekent niet dat de totale verwerking door de hosting- en API-infrastructuur anoniem is.
- De HMAC-hash in `bioscope_private.problem_report_attempts` is een extra netwerkidentifier binnen BioScope, bovenop eventuele platformlogs. De kwalificatie als persoonsgegeven hangt af van de context en redelijkerwijs beschikbare koppelmogelijkheden. De noodzaak, proportionaliteit en bewaartermijn moeten afzonderlijk worden afgewogen; de hash mag niet zonder die beoordeling als anoniem worden aangeduid.
- Er worden geen headers of requestbody's via eigen debuglogs weggeschreven. Foutmeldingen blijven generiek.
- De privacybeoordeling moet ook de platformlogs, de feitelijke retentie en de toegangsrechten van Supabase omvatten.

Bronnen: [Supabase — Edge Functions logging](https://supabase.com/docs/guides/functions/logging), [Supabase — logbronnen en vastgelegde headers](https://supabase.com/docs/guides/observability/log-field-reference), [Supabase — logretentie](https://supabase.com/docs/guides/observability/logs) en [Supabase — Log Volume Control](https://supabase.com/docs/guides/platform/manage-your-usage/logs-ingest).
### Extra aandachtspunt: Cloudflare en de EER-grens

De openbare [privacyverklaring van Calvijn College](https://www.calvijncollege.nl/privacy-en-cookieverklaring/privacyverklaring/) vermeldt dat de school geen clouddiensten gebruikt waarbij gegevens op servers buiten de EER worden opgeslagen. De online verklaring geeft als laatste wijzigingsdatum 2 juni 2021 aan.

**Cloudflare Turnstile:** de officiële [Turnstile Privacy Addendum](https://www.cloudflare.com/turnstile-privacy-policy/) (laatst bijgewerkt 18 juni 2025) noemt client-IP, TLS-fingerprint, User-Agent-header, sitekey en origin als signalen. Het addendum beschrijft Cloudflare zowel als verwerker voor botdetectie op instructie van de websitebeheerder als zelfstandig verwerkingsverantwoordelijke voor het gebruik van dezelfde signalen om Turnstile te verbeteren. Voor EU/UK-betrokkenen noemt Cloudflare gerechtvaardigd belang voor dat eigen verbeterdoel. Die zelfstandige verwerking moet afzonderlijk worden beoordeeld en wordt niet automatisch gedekt door de verwerkersrol van Cloudflare. Cloudflare's actuele [Data Processing Addendum, versie 6.4 (van kracht sinds 3 april 2026)](https://www.cloudflare.com/cloudflare-customer-dpa/) vermeldt in artikel 6.1 dat Cloudflare en subverwerkers in verband met de dienstverlening persoonsgegevens buiten de EER kunnen verwerken; artikel 6.2 beschrijft onder meer de toepassing van EU Standard Contractual Clauses en artikel 6.4 verwijst naar het EU-U.S. Data Privacy Framework. Dit bewijst niet waar de signalen voor deze BioScope-configuratie feitelijk worden verwerkt of opgeslagen; dat moet met Cloudflare productspecifiek worden bevestigd.

**Supabase:** het project heeft als primaire regio Stockholm (`eu-north-1`). Supabase' [Data Residency and Transfers FAQ](https://supabase.com/legal/privacy-resources/data-residency-and-transfers-faq), versie van 6 oktober 2026, maakt onderscheid tussen de primaire database/backups in de gekozen regio en andere gegevensstromen: accountinformatie, systeemlogs, telemetrie en supportgegevens kunnen elders worden verwerkt; supportmedewerkers werken wereldwijd. Het [Supabase Data Processing Addendum](https://supabase.com/legal/customer-resources/data-processing-addendum) laat bovendien verwerking door Supabase en subverwerkers toe op locaties waar zij faciliteiten hebben, onder de daarin beschreven overdrachtswaarborgen. De regiokeuze Stockholm is daarom geen bewijs dat álle verwerking uitsluitend binnen de EER plaatsvindt.

**Vrijgaveblokkade:** laat de privacy officer expliciet beoordelen of zowel Supabase als Cloudflare Turnstile, inclusief hun signalen, subverwerkers en mogelijke doorgifte/verwerking buiten de EER, verenigbaar zijn met het privacybeleid van de school en de toepasselijke afspraken. Vraag waar nodig beide leveranciers om product- en regio-specifieke bevestiging. De widget is alvast aangemaakt en de previewsitekey is ingesteld, maar de live BioScope-site gebruikt Turnstile nog niet. Totdat dit oordeel er is, mag de widget niet op de live site worden geactiveerd en mag de nieuwe meldverwerking niet op productie worden uitgerold. Als de school geen verwerking buiten de EER toestaat, moet de architectuur of een betrokken dienst worden vervangen door een oplossing die aantoonbaar binnen die randvoorwaarde past.

Deze inventaris is geen verwerkersovereenkomst of juridische beoordeling van internationale doorgifte. Controleer de actuele contracten, subverwerkers, regio-instellingen, bewaartermijnen en eventuele doorgifte buiten de EER voor zowel Supabase als Cloudflare.

## 4. Toegang en beveiliging

- De browserrollen hebben geen rechtstreeks INSERT-recht op de meldingentabel.
- Alleen de serverrol kan via de Edge Function een melding toevoegen.
- Alleen accounts met de permanent door de server ingestelde `app_metadata.role=admin` mogen meldingen lezen of afhandelen.
- De rate-limittabel staat in het niet-blootgestelde schema `bioscope_private`; browserrollen hebben daar geen lees- of schrijfrechten.
- De Edge Function accepteert alleen de expliciete toegestane Origins, controleert Turnstile server-side en weigert bij ontbrekende configuratie of onbetrouwbare verbindingsinformatie (fail closed). Voor de limiter gebruikt de functie `CF-Connecting-IP`. Cloudflare documenteert dat deze header door zijn edge aan de origin wordt toegevoegd, maar waarschuwt ook dat visitor-IP-headers geen authenticatiebewijs zijn en dat de verbinding tussen edge en origin moet worden vertrouwd/geauthenticeerd voordat je ze voor rate limiting gebruikt ([Cloudflare HTTP headers](https://developers.cloudflare.com/fundamentals/reference/http-headers/)). Omdat BioScope de Supabase-hosted gateway gebruikt, moet Supabase bevestigen hoe die header op de volledige hosted route wordt overschreven en doorgegeven; de lokale test kan dit niet bewijzen.
- Foutlogs bevatten generieke foutmeldingen; de inhoud van meldingen en tokens hoort niet in logs terecht te komen.

## 5. Besluiten die vóór activering nodig zijn

| Besluit | Waarom dit nodig is | Huidige status |
|---|---|---|
| Wie is de verwerkingsverantwoordelijke: Calvijn College, de rechtspersoon achter de school, of een andere partij? | Bepaalt wie doel, grondslag en rechtenverzoeken formeel beheert | **Niet bevestigd** |
| Wat is de passende AVG-grondslag en het precieze doel? | Mag niet uit de technische implementatie worden afgeleid | **Niet vastgesteld** |
| Is BioScope-gebruik voor deze meldfunctie opgenomen in het verwerkingsregister en is een verwerkersovereenkomst met de betrokken leveranciers aanwezig? | Nodig voor bestuurlijke en contractuele beoordeling | **Niet gecontroleerd** |
| Welke bewaartermijn geldt voor open meldingen, afgehandelde meldingen en interne notities? | In de conceptmigratie staat een voorstel voor automatische verwijdering na 180 dagen vanaf ontvangst; dat verwijdert dus ook nog openstaande meldingen | **Voorstel staat in code; termijn nog door privacy officer goed te keuren** |
| Welke bewaartermijn geldt voor de HMAC-hashes en hoe wordt die onafhankelijk van nieuw gebruik afgedwongen? | IP-HMAC: drempel 24 uur, feitelijk maximaal circa 24 uur en 5 minuten; afzonderlijke tokenclaimhash maximaal circa vijftien minuten | **Conceptmigratie en lokale CI-controle; nog niet op productie uitgerold** |
| Welke zelfstandige verwerking voert Cloudflare voor eigen productverbetering uit? | Turnstile-addendum beschrijft naast de verwerkersrol ook zelfstandig gebruik van Signals om Turnstile te verbeteren; voor EU/UK noemt Cloudflare gerechtvaardigd belang | **Afzonderlijke beoordeling door privacy officer vereist; reikwijdte en eventuele beperking voor deze widget nog niet vastgesteld** |
| Welke privacyinformatie krijgen leerlingen en docenten en bij wie kunnen zij terecht? | De bestaande formulierwaarschuwing is geen volledige privacyverklaring | **Nog te publiceren na akkoord** |
| Zijn Supabase en Cloudflare Turnstile, inclusief signalen, subverwerkers en mogelijke verwerking buiten de EER, verenigbaar met het gepubliceerde privacybeleid van Calvijn College? | De schoolverklaring zegt geen cloudopslag buiten de EER te gebruiken; beide leveranciers beschrijven aanvullende gegevensstromen en mogelijke verwerking buiten de gekozen regio/EER | **Vrijgaveblokkerend; privacy officer moet dit expliciet beoordelen** |
| Wie behandelt inzage-, verwijder- en andere privacyverzoeken? | Er is nog geen gebruikersgerichte verwijderfunctie | **Nog te beleggen** |

Calvijn College heeft een openbare [privacyverklaring](https://www.calvijncollege.nl/privacy-en-cookieverklaring/privacyverklaring/). Die algemene verklaring mag niet zonder bevestiging worden geïnterpreteerd als een specifieke goedkeuring van deze BioScope-verwerking. Laat de privacyverantwoordelijke beoordelen of een aanvulling of verwijzing nodig is en of BioScope onder de bestaande verwerkingsverantwoordelijke en afspraken valt. De openbare verklaring noemt `privacy@calvijncollege.nl` als contactadres van de privacy officer; omdat de pagina als laatste wijzigingsdatum 2 juni 2021 vermeldt, moet vóór gebruik worden bevestigd dat dit contactadres en de verantwoordelijke functionaris nog actueel zijn.

## 6. Technische retentie — voorstel in de previewmigratie

Voor de meldingsinhoud staat nu een technische voorsteltermijn van **180 dagen vanaf ontvangst** in de conceptmigratie. Een dagelijkse cronjob verwijdert meldingen waarvan de `created_at` ouder is dan 180 dagen. Bij tijdige dagelijkse cronuitvoering kan een melding feitelijk bijna 181 dagen blijven bestaan; bij uitval of vertraging van de cronjob kan dat langer zijn. Dit geldt ook voor nog niet afgehandelde meldingen. De reden voor deze keuze is dat vrije meldtekst en interne notities niet onbeperkt bewaard moeten blijven. De termijn is geen juridische conclusie en blijft een harde goedkeuringsvoorwaarde: de verwerkingsverantwoordelijke/privacy officer moet bevestigen dat 180 dagen passend is of vóór vrijgave een andere termijn kiezen.

Voor de aparte HMAC-limiter is een verwijderdrempel van 24 uur opgenomen. Omdat de cronjob iedere vijf minuten draait, kan een record feitelijk maximaal circa 24 uur en 5 minuten blijven bestaan.

De conceptmigratie installeert Supabase Cron (`pg_cron`) en plant:
- elke vijf minuten: verwijder HMAC-attemptrecords zodra ze ouder dan 24 uur zijn (feitelijke maximale bewaartijd circa 24 uur en 5 minuten) en verwijder afzonderlijk tokenclaimhashes zodra ze ouder dan tien minuten zijn (feitelijk maximaal circa 15 minuten);
- dagelijks: verwijder meldingen ouder dan 180 dagen (voorstel, nog niet goedgekeurd; feitelijke maximale bewaartijd bijna 181 dagen);
- dagelijks: verwijder uitsluitend de uitvoergeschiedenis van deze drie eigen housekeeping-jobs ouder dan zeven dagen.

Andere Cron-jobs in hetzelfde project blijven buiten bereik. De jobs worden pas actief wanneer de migratie bewust op een omgeving wordt toegepast; ze zijn nog niet op productie uitgerold. De lokale CI-controle verifieert de jobs, schema- en rolrechten en de beperkte SQL-scope. Na een formeel besluit over de meldingsretentie kan een afzonderlijke taak worden ingericht die de goedgekeurde termijn toepast. Die taak moet:
- de vastgestelde termijn toepassen op `created_at` (of op een expliciet vastgelegde andere datum);
- afgehandelde en nog openstaande meldingen volgens het goedgekeurde beleid behandelen;
- interne notities samen met de bijbehorende melding verwijderen;
- een aparte korte termijn voor de HMAC-limiter afdwingen, zodat verwijdering niet afhankelijk is van een volgende inzending;
- aantoonbaar getest zijn op grensdatums en op het behoud van recente meldingen.

Supabase-documentatie: [Cron](https://supabase.com/docs/guides/cron) en [installatie](https://supabase.com/docs/guides/cron/install). De extensie `pg_cron` is op het project beschikbaar maar op het moment van schrijven nog niet geïnstalleerd. Er is geen cronjob aangemaakt en er zijn geen databasewijzigingen op productie uitgevoerd.

## 7. Voorstel voor tekst in de privacyinformatie

Onderstaande tekst is uitsluitend een invulconcept. Publiceer hem pas nadat de verantwoordelijke, grondslag, leveranciersafspraken en bewaartermijn zijn vastgesteld.

> **Meldingen in BioScope**
>
> In BioScope kun je een inhoudelijke of technische fout melden. We verwerken de categorie, je toelichting en technische gegevens over de betreffende pagina of examenvraag om de melding te onderzoeken en BioScope te verbeteren. Vul geen namen of andere persoonsgegevens in. Meldingen zijn toegankelijk voor bevoegde BioScope-beheerders. Voor misbruikbeperking wordt tijdelijk een gepseudonimiseerde hash van verbindingsinformatie verwerkt; de botcontrole wordt uitgevoerd met Cloudflare Turnstile. De database wordt gehost door Supabase in [bevestigde regio]. De bewaartermijn is [goedgekeurde termijn]. De verwerkingsverantwoordelijke is [bevestigde rechtspersoon]. Voor vragen of privacyverzoeken kun je terecht bij [bevestigd contactpunt].

## 8. Vrijgavechecklist

- [ ] Verwerkingsverantwoordelijke, doel en AVG-grondslag schriftelijk bevestigd.
- [ ] Verwerkingsregister en leveranciers-/verwerkersafspraken beoordeeld.
- [ ] Leveranciers, subverwerkers, regio's en doorgiften beoordeeld, met expliciete schriftelijke bevestiging van de privacy officer over Supabase, Cloudflare Turnstile en mogelijke verwerking buiten de EER.
- [ ] De zelfstandige controller-verwerking door Cloudflare voor verbetering van Turnstile afzonderlijk beoordeeld: doeleinden, gerechtvaardigd belang, transparantie, bewaartermijn en eventuele bezwaar-/opt-outmogelijkheden voor de BioScope-widget.
- [ ] Supabase-platformlogs beoordeeld: vastgesteld welke logbronnen de Functions-route vastleggen, welke netwerk-/browserheaders daarin staan, de retentie voor elke relevante logbron en wie toegang heeft. De projectbrede instelling Errors Only is alleen aangepast na beoordeling van de gevolgen voor overige BioScope-functies.
- [ ] Bewaartermijnen vastgesteld en goedgekeurd.
- [ ] De voorsteltermijn van 180 dagen voor meldinginhoud is door de privacy officer goedgekeurd of aangepast.
- [ ] De daadwerkelijke uitvoering van de drie cronjobs (IP-attempts, tokenclaims en meldingretentie) is na migratie gecontroleerd; monitoring/alarmering bij uitval of achterstand is ingericht. De lokale CI controleert de configuratie, maar bewijst niet de blijvende uitvoering op productie. De migratie is niet op productie uitgerold.
- [ ] De conceptpagina privacyverklaring.html is volledig ingevuld, gecontroleerd op juistheid en door de verantwoordelijke goedgekeurd.
- [ ] Contactpunt en procedure voor privacyverzoeken aangewezen.
- [ ] Privacy officer heeft de betrokken Supabase- en Cloudflare-verwerkingen, waaronder Turnstile en mogelijke verwerking buiten de EER, expliciet goedgekeurd. De widget is al aangemaakt en de geheime sleutel is volgens de gebruiker in Supabase Edge Function Secrets opgeslagen; pas na akkoord mag de widget op de live site worden gebruikt.
- [ ] Supabase bevestigt de hosted gateway-/proxyroute voor `CF-Connecting-IP`; een gehoste spoof-test toont aan dat een caller de header niet kan vervalsen. Ook Origin en Turnstile-hostname/action zijn getest.
- [ ] Beheerdersrechten en database-RLS in de gehoste omgeving gecontroleerd.
- [ ] De aparte platformbeveiligingsreview (docs/security/bioscope-platform-security-review.md) en de Supabase Security Advisor-bevindingen zijn inhoudelijk afgetekend.
- [ ] Gebruikerspreview opnieuw beoordeeld vóór samenvoegen of publiceren.

**Huidige vrijgavestatus: niet vrijgeven.** De PR is uitsluitend een concept ter beoordeling. De Turnstile-widget is ingericht en de publieke sitekey staat op de previewbranch; de gebruiker bevestigt dat de secret in Supabase is opgeslagen. De meldingsmigraties en Edge Function zijn niet op productie toegepast of gedeployed. De live BioScope-site gebruikt de widget nog niet.


## 9. Relatie met de algemene BioScope-privacyinformatie

Er is een aparte gebruikersgerichte conceptpagina aangemaakt: [privacyverklaring.html](../privacyverklaring.html). Deze pagina is gemarkeerd als concept, bevat noindex en placeholders voor verantwoordelijke, grondslagen, bewaartermijnen en contactgegevens. Zij beschrijft ook de bestaande leerling- en docentverwerkingen en onderscheidt deze van functies die alleen in de ontwikkelbranch bestaan. De pagina mag niet als definitief worden gepubliceerd voordat de verantwoordelijke alle placeholders heeft ingevuld en de tekst heeft goedgekeurd.

De algemene beveiligingsbevindingen staan in [de BioScope-platformbeveiligingsreview](security/bioscope-platform-security-review.md). Die review maakt onderscheid tussen bewust beperkte SECURITY DEFINER-docent-RPC's, private tabellen zonder clientprivileges en de nog niet bewezen betrouwbaarheid van CF-Connecting-IP via de Supabase-hosted gateway.


## 10. Extra authenticatie voor de meldingeninbox

De meldingen kunnen vrije tekst bevatten die mogelijk onbedoeld persoonsgegevens bevat. Daarom is de toegang niet alleen gebaseerd op de permanente adminrol. De database vereist aanvullend AAL2 (een geverifieerde tweede factor) én controleert dat voor het account nog een actieve, geverifieerde factor in Supabase Auth bestaat via een restrictive RLS-policy. Omdat browserrollen de interne Auth-factorentabel niet rechtstreeks mogen lezen, doet een private helper in het niet aan de Data API blootgestelde schema bioscope_private deze controle uitsluitend voor de eigen aangemelde gebruiker; de browser krijgt geen leesrecht op auth.mfa_factors. Ook een verouderde AAL2-token na het verwijderen van de factor is daardoor niet voldoende. De beheerinterface ondersteunt TOTP met een authenticator-app: een beheerder zonder factor kan die eerst instellen; een beheerder met een bestaande factor moet een nieuwe code verifiëren. Bij de inrichting wordt de TOTP-secret aan Supabase Auth verstrekt en daar beheerd; BioScope slaat de secret niet in eigen applicatietabellen op en logt deze niet.

Deze maatregel geldt alleen voor de meldingeninbox; andere onderdelen van de bestaande beheeromgeving vallen niet automatisch onder deze aanvullende AAL2-policy. De Supabase Auth MFA-configuratie en lokale browser-/RLS-tests moeten vóór productieactivering worden geverifieerd.


## 11. Browser-side third-party resources

De actuele broncode bevat naast de Supabase-API de volgende externe browserresources:

- **Google Fonts** (`fonts.googleapis.com`): levert DM Sans, Manrope en DM Mono aan de browser. Google geeft aan dat de Fonts API IP-adressen ontvangt om fonts te leveren en stelt dat die API niet wordt gebruikt voor eindgebruikersprofilering of advertenties ([Google Fonts-privacyuitleg](https://fonts.googleblog.com/2022/11/your-privacy-and-google-fonts.html)). De controller moet de actuele Google-voorwaarden, verwerkingsrol en mogelijke doorgifte beoordelen.
- **jsDelivr CDN** (`cdn.jsdelivr.net`): levert de Supabase JavaScript-client op de browserpagina's. De gepubliceerde privacyverklaring noemt IP-adres, browsertype/-versie, verwijzend domein, CDN-URL en tijdstip; CDN-subproviders Cloudflare, Fastly en Gcore kunnen ook toegang hebben tot IP- en browserinformatie ([jsDelivr-privacyverklaring](https://github.com/jsdelivr/jsdelivr/blob/master/Privacy%20Policy.md), [subprocessors](https://github.com/jsdelivr/jsdelivr/blob/master/Sub-Processors.md)). De Supabase-client is op de bibliotheekpagina en de andere gebruikte browserpagina's vastgezet op versie 2.121.0.
- **GitHub API**: de beheeromgeving haalt openbare repository- en workflowmetadata op via `api.github.com`. Dit valt onder dezelfde leverancier GitHub als de statische hosting, maar is een aparte browserrequest-stroom.

Deze CDN-verzoeken bevatten geen door BioScope meegestuurde leerlingantwoorden, namen of loginwachtwoorden; ze kunnen wel de normale netwerk- en browserheaders van de bezoeker bevatten. De controller moet de leveranciers en doorgiften in de totale leveranciersbeoordeling opnemen. Een toekomstige privacy-optimalisatie kan bestaan uit het lokaal hosten van de Supabase JS-client en het vervangen van Google Fonts door lokaal beschikbare systeemlettertypen; dat is nog niet uitgevoerd omdat het de vormgeving en distributie wijzigt.
