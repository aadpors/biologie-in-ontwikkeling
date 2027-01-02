# BioScope — beveiligingsreview

**Peildatum:** 2 januari 2027  
**Status:** technische review in de ontwikkelbranch; geen productieaanpassingen uitgevoerd.

## Scope en uitgangspunt

Deze technische review behandelt de meldfunctie, relevante Supabase-toegangsbeveiliging, de bestaande examen-upload Edge Function en geselecteerde browser-renderpaden. Het is geen volledige penetratietest, broncode-audit van iedere pagina of juridische AVG-beoordeling. De nieuwe functionaliteit blijft buiten productie totdat de releasevoorwaarden hieronder zijn afgetekend.

## Bevindingen en maatregelen

### 1. Meldingen

- Browserinvoer gaat uitsluitend via de Supabase Edge Function. De browser heeft geen rechtstreeks insertrecht op de meldingentabel.
- De server valideert Origin, HTTP-methode, media type, bodygrootte, inhoud, vraag-ID's en de Turnstile-uitkomst. De request-stream wordt begrensd op 8 KiB, ook zonder Content-Length.
- Turnstile wordt server-side gevalideerd; hostname en action moeten kloppen. De optionele remoteip-parameter wordt niet meegestuurd.
- Alleen permanente admins mogen de meldingen lezen en bijwerken. De RLS-policy vereist nu expliciet een is_anonymous=false-claim en app_metadata.role=admin.
- De response bevat no-store, nosniff en no-referrer.
- Foutlogs bevatten geen requestbody, token, IP-adres, vrije tekst of provider-responsebody.
- HMAC-sleutelafleiding gebruikt een eigen domeincontext, zodat de Supabase API-sleutel niet rechtstreeks als HMAC-sleutel wordt gebruikt.
- Het IP-limiet is netwerkbreed. Bij een gedeeld school-IP deelt iedereen achter hetzelfde publieke adres dezelfde limiet. Het is geen gebruikersidentificatie.

**Gehoste controle op de publieke projecthostname (2 januari 2027):** een normale, read-only CORS-preflight bereikte de Supabase API Gateway (HTTP 200). Het bijbehorende Gateway-event bevatte het veld `cf_connecting_ip`, een Cloudflare-Ray-ID en edge-colo-metadata. Dezelfde preflight met een door de client ingestelde `CF-Connecting-IP` werd door Cloudflare geweigerd (HTTP 403 / Error 1000); de unieke spoof-marker kwam niet in de Supabase Gateway-logs voor. Dit bevestigt dat de geteste publieke Supabase-hostname deze client-side spoof-aanvraag aan de Cloudflare-edge blokkeert.

**Beperking en resterend vrijgavepunt:** deze controle bewijst niet dat iedere denkbare alternatieve directe originroute onmogelijk is en bewijst niet hoe Supabase een vervalste header zou verwerken wanneer een aanroeper buiten de geteste publieke route rechtstreeks een origin kon bereiken. Cloudflare waarschuwt dat visitor-IP-headers geen authenticatiebewijs zijn en dat de edge-originverbinding moet worden vertrouwd/geauthenticeerd. Behoud de IP-rate-limiter daarom als vrijgavepunt totdat de managed Supabase-route en afwezigheid van een bruikbare directe-originroute voldoende zijn bevestigd; anders moet de IP-afhankelijke limiter worden verwijderd of vervangen. Een header die door een aanroeper kan worden vervalst, mag niet als betrouwbare rate-limit-identiteit worden behandeld.

### 2. Meldings- en hashretentie

- De HMAC-IP-hash wordt verwijderd zodra deze ouder is dan 24 uur; bij tijdige vijfminuten-cronuitvoering circa 24 uur en 5 minuten in de private attempt-tabel; bij uitval of vertraging kan dit langer zijn. De IP-rate-limit wordt vóór Siteverify toegepast, zodat ongeldige tokens niet onbeperkt externe verificatieverzoeken kunnen veroorzaken. Na geslaagde Siteverify wordt een apart SHA-256-tokenhash atomisch geclaimd in `bioscope_private.problem_report_token_claims` met een transactionele advisory lock en unieke primaire sleutel. Daarmee kan hetzelfde token ook bij gelijktijdige verzoeken of vanaf een ander IP niet tweemaal een melding opslaan. De tokenclaimhash wordt na tien minuten verwijderd (de vijfminuten-cron geeft bij tijdige uitvoering circa vijftien minuten beoogde bewaartijd). Ruwe IP-adressen en ruwe Turnstile-tokens worden niet opgeslagen.
- Voor de meldinginhoud is een technische voorsteltermijn van 180 dagen opgenomen, met dagelijkse verwijdering. De termijn geldt vanaf ontvangst en verwijdert ook meldingen die dan nog openstaan; bij tijdige dagelijkse cronuitvoering kan de feitelijke bewaartijd bijna 181 dagen zijn; bij uitval of vertraging kan deze langer zijn. Dit voorkomt dat open meldingen onbeperkt blijven bestaan.
- De 180-dagentermijn is een voorstel, geen door de school goedgekeurde juridische bewaartermijn. De migratie is niet op productie toegepast.
- De historie-opruiming raakt uitsluitend de drie eigen meldingsbeheerjobs en houdt die historie op zeven dagen.

### 3. Supabase Security Advisor

De actuele Security Advisor geeft drie soorten waarschuwingen (naast één informatieve RLS-melding) die zorgvuldig moeten worden geïnterpreteerd:

| Melding | Beoordeling |
|---|---|
| Drie SECURITY DEFINER-functies in public zijn aan authenticated beschikbaar | Deze functies zijn bewust de docent-API voor oefensets maken, bijwerken en publiceren. De live definities zijn postgres-owned, hebben een lege search_path, controleren auth.uid() en public.is_bioscope_teacher() en beperken updates/publicaties tot de eigenaar. De waarschuwing blijft terecht zichtbaar omdat een aangemelde gebruiker de functies kan aanroepen. Het is geen reden om ze blind te verwijderen; de autorisatie moet expliciet in lokale en Supabase-integratietests worden bewezen. |
| Negen tabellen in bioscope_private hebben RLS zonder client policies | Dit is bewust deny-by-default. Het schema is niet opgenomen in de Data API-schema's en browserrollen hebben geen directe tabelprivileges. Privileged code gebruikt alleen de bedoelde server/RPC-paden. De RLS-zonder-policy-waarschuwing is op zichzelf geen lek, zolang schema-exposure en privileges zo blijven. |
| Anonieme toegangspolicies op twee oefensettabellen en Realtime | Supabase Auth gebruikt voor ingelogde anonieme accounts eveneens de Postgres-rol `authenticated`, waardoor de advisor naar de policy-rol kijkt en niet zelfstandig kan vaststellen of de voorwaarden veilig zijn. De twee docenttabellen vereisen daarnaast `public.is_bioscope_teacher()` (vertrouwde `app_metadata.role` admin/teacher) en eigenaarschap. De Realtime-helper controleert of het onderwerp bij de eigenaar of bij de gekoppelde, niet-anonieme leerling hoort; anonieme sessies worden voor de leerlingroute expliciet geweigerd. De nieuwe PostgreSQL-regressietest controleert dat een ingelogde anonieme Auth-identiteit geen docentsets of items kan lezen en geen docentset kan maken. De Supabase-integratietest controleert dat een buitenstaander geen gespreksbroadcasts ontvangt. De advisor-waarschuwing blijft contextueel zichtbaar omdat de policies op `authenticated` staan; verander die rol niet zonder de bestaande leerling-/chatarchitectuur opnieuw te testen. |
| Leaked Password Protection staat uit | Supabase documenteert deze controle als Pro-plan en hoger. Het project staat op Free; de controle kan dus niet zonder planwijziging worden ingeschakeld. Er wordt geen betaalde upgrade gedaan. Gebruik voor beheeraccounts unieke, lange wachtwoorden en beoordeel MFA binnen de bestaande planmogelijkheden. |

**Niet doen:** alle SECURITY DEFINER-functies in één keer intrekken of alle private RLS-tabellen van algemene policies voorzien. Dat kan de bestaande backend en privacy juist beschadigen.

### 4. E-mailnotificaties bij oefensetgesprekken

De voorbereidende notificatie-Edge Function is aanvullend aangescherpt:
- expliciete Origin-allowlist inclusief de BioScope-hostnaam;
- strikte application/json-controle en bodylimiet van 8 KiB;
- account- en rolcontrole met auth.getUser() en daarna server-side controle van het gesprek en bericht;
- 10 seconden timeout naar Mailjet;
- responseheaders no-store, nosniff en no-referrer;
- geen Mailjet-responsebody of foutobjecten met mogelijk persoonlijke gegevens meer naar platformlogs schrijven.

De databaseclaim voorkomt dat hetzelfde leerlingbericht meerdere e-mails kan triggeren: een notificatieclaim is eenmalig, na een mislukte providerpoging kan na tien minuten opnieuw worden geprobeerd, en na succesvolle aflevering wordt het bericht definitief als verzonden gemarkeerd. De integratietest controleert dubbele claims en replay na aflevering.

Deze functie is niet in het gehoste Supabase-project gedeployed. De e-mailnotificatie blijft dus een preview-codepad.

### 4A. Live Edge Function-inventarisatie

De live projectinventaris bevat vijf actieve functies:

| Functie | Live versie | Platform-JWT | Opmerking |
|---|---:|---|---|
| bioscope-learner-accounts | 3 | uit | Publieke registratie; de handler voert eigen input-, PIN- en accountcontroles uit. |
| bioscope-learner-login | 3 | uit | Inlog op leerlingcode/PIN; de handler valideert credentials en accountkoppeling. |
| bioscope-delete-learner-account | 3 | uit | De handler verifieert het Bearer-token met Supabase Auth en controleert accounttype/eigen gebruiker. |
| inventory-exam-upload | 4 | aan | Permanente-admincontrole in handler; de ZIP-/resourcebeperkingen zijn in de productieversie onvoldoende. |
| analyze-exam-questions | 3 | aan | Broncode geeft HTTP 410 en meldt expliciet dat AI-API-verwerking is uitgeschakeld. |

De meldfunctie (bioscope-submit-problem-report) en de docentnotificatie zijn niet in het live project aanwezig. Ze blijven in deze PR voorbereide code en worden pas beschikbaar na aparte goedkeuring, secrets/configuratie en deployment. Een functie met platform-JWT uit is niet automatisch onbeveiligd: signup is bewust publiek, login doet eigen credentialcontrole en accountverwijdering verifieert zelf de sessie en het eigen leerderaccount. De live learner-functies moeten wel worden bijgewerkt vanwege hun oude SDK, localhost-Origin en ontbrekende bodylimiet (zie hieronder).

### 5. Leerlingaccounts, login en verwijdering

De werkelijk gedeployde leerling-Edge Functions zijn read-only uitgelezen. Alle drie draaien op versie 3 en gebruiken nog `@supabase/supabase-js@2.49.1`:
- `bioscope-learner-accounts`: SHA-256 `9f29175d6dfcb6deeeda1509664d60a1100721be1682b122f728fffa5eed6238`, `verify_jwt=false`;
- `bioscope-learner-login`: SHA-256 `f3a387cd157dce6beed443521e2fff55d96a679ef3f271f7de005be8c6fdfd5e`, `verify_jwt=false`;
- `bioscope-delete-learner-account`: SHA-256 `4f121132a48650077d7a7f4d623744014836c8739c624c7ade9ecef9fd6d7a3b`, `verify_jwt=false`.

`verify_jwt=false` is hier niet op zichzelf een bewijs van ontbrekende authenticatie: signup is bewust publiek, login controleert de leerlingcode en PIN, en delete controleert het Bearer-token met `auth.getUser()`, de niet-anonieme accountstatus en `bioscope_account_type=learner`. De applicatie voert die controles zelf uit. Er zijn wel concrete verschillen tussen live en preview:

| Onderdeel | Live gedeployde code | Previewbranch |
|---|---|---|
| Supabase JS SDK | 2.49.1 | 2.121.0 |
| Origin | GitHub Pages plus localhost/127.0.0.1 | BioScope-domein en GitHub Pages; localhost alleen buiten gehoste runtime |
| JSON-body | `req.json()` zonder streamlimiet bij signup/login | Strikt JSON, maximaal 8 KiB |
| PIN-/loginbeveiliging | Basis-PIN-controle en HMAC-limieten aanwezig | Behouden; HMAC-sleutelafleiding extra domeingescheiden |
| Fouten/headers | Verschillend per endpoint; geen uniforme no-store/nosniff/no-referrer-set | Uniforme, beperkte foutafhandeling en securityheaders |

De productie-originlijsten bevatten nog geen `bioscope.edu.eu.org` en laten localhost ook bij de gehoste functie toe. Een browser-origincheck is geen vervanging voor authenticatie; de server-side accountcontroles blijven noodzakelijk. De bodylimiet voorkomt vooral dat een onbevoegde of geautoriseerde aanroeper grote JSON-documenten laat parsen voordat PIN-/accountcontroles plaatsvinden.

In de preview zijn de drie functies aangepast. Signup en login krijgen de 8-KiB-streamlimiet; alle drie gebruiken in een gehoste runtime alleen de productie-origins. De lokale browserflow blijft voor ontwikkeltests beschikbaar. Er zijn regressietests voor de limits, origins en accountverwijdering toegevoegd.

**IP-forwarding blijft een vrijgavepunt.** Live signup/login gebruiken `CF-Connecting-IP` als bron voor hun eigen HMAC-rate-limit. Login stuurt bovendien `Sb-Forwarded-For` naar Supabase Auth met een geheime API-key. Supabase vereist dat IP-adresdoorgifte voor een project expliciet is ingeschakeld via Authentication → Rate Limits; de status van deze instelling is niet read-only vastgesteld. Zonder die instelling kan Supabase Auth de egress-IP van de Edge Function zien in plaats van het eindgebruikersadres. Zie [Supabase: IP forwarding](https://supabase.com/docs/guides/auth/rate-limits/ip-forwarding) en [Auth rate limits](https://supabase.com/docs/guides/auth/rate-limits). Ook moet worden bevestigd dat de gehoste gateway `CF-Connecting-IP` betrouwbaar overschrijft. De rate-limit mag niet als effectieve bescherming worden beschouwd voordat beide punten gehost zijn getest.

De leerling-PIN is 8–12 cijfers. Supabase geeft voor een willekeurige PIN van acht cijfers circa (2^{27}) mogelijke combinaties; menselijke PIN-keuzes zijn doorgaans voorspelbaarder. De code weigert eenvoudige patronen en rate-limiting is bedoeld als aanvullende bescherming, niet als vervanging voor sterke authenticatie. Supabase Leaked Password Protection gebruikt de HaveIBeenPwned-database maar is volgens de huidige documentatie alleen beschikbaar op Pro en hoger. Het project staat op Free; deze extra controle is daarom niet ingeschakeld en er is geen betaalde upgrade gedaan. Zie [Supabase: Password security](https://supabase.com/docs/guides/auth/password-security).

### 6. Supabase API Gateway-loginventarisatie (read-only)

In de daadwerkelijke projectlogs van het beschikbare 24-uursvenster (1 januari 2027 16:45:50 UTC tot 2 januari 2027 14:39:52 UTC) zijn via een read-only aggregatie 971 API Gateway-events waargenomen. Er zijn uitsluitend veldnamen en aantallen opgevraagd; geen individuele logregels of waarden zijn bekeken.

Aanwezige veldnamen omvatten:
- client-IP-header (`request.headers.cf_connecting_ip`), User-Agent en Cloudflare JA4 (`request.cf.botManagement.ja4`);
- Referer (`request.headers.referer`) en request-URL/querystring (`request.search`);
- Auth-gebruiker (`request.sb.auth_user`), JWT subject en sessie-ID-metadata.

Van de 971 events hadden alle een client-IP-header, User-Agent en JA4-veld; 916 hadden een Referer, 100 hadden Auth-/subject-/sessievelden en 146 hadden een querystring. Dit zijn aantallen voor alle API Gateway-events in de projectlogperiode, geen tellingen van meldingen. De meld-Edge Function is nog niet gedeployed en maakt dus geen deel uit van deze meting.

**Beveiligingsimplicatie:** behandel API Gateway-URL's en querystrings als potentieel gelogde metadata. Plaats geen toegangscodes, tokens, leerlingantwoorden of andere geheimen in requestqueryparameters. Gebruik POST-body's waar het endpoint dit ondersteunt en log request-/responsebody's nooit in de eigen functie. De API-/databaselogretentie op Free is volgens Supabase één dag; de aparte retentie van Function invocation logs moet nog worden bevestigd.


### 7. Tweede factor voor meldingenbeheer

De inbox verwerkt vrije tekst en interne notities. Een permanente adminrol met alleen een wachtwoordsessie is daarom niet voldoende. De meldingtabel vereist nu AAL2 én een actieve, geverifieerde factor in `auth.mfa_factors` via restrictive RLS-policies voor SELECT en UPDATE. Omdat browserrollen geen directe leesrechten op `auth.mfa_factors` hebben, gebruikt de policy een kleine private, postgres-owned `SECURITY DEFINER`-functie. Die accepteert geen user-ID en controleert uitsluitend de factor van `auth.uid()`; het schema is niet aan de Data API blootgesteld en de helper is alleen uitvoerbaar voor authenticated. De beheerinterface gebruikt Supabase Auth TOTP enrollment/challenge/verify en toont de inbox pas nadat Supabase de sessie naar AAL2 heeft opgewaardeerd. Ook als een token tijdelijk nog een oude AAL2-claim bevat nadat de factor is verwijderd, blokkeert de database de toegang omdat de actieve factor ontbreekt. De TOTP-secret wordt tijdens enrollment aan Supabase Auth verstrekt en daar beheerd; BioScope slaat deze niet in eigen applicatietabellen op en logt deze niet.

Dit is beperkt tot de meldingeninbox. Het is geen algemene AAL2-verplichting voor de volledige beheeromgeving. De bestaande docent- en beheerroutes gebruiken hun huidige rol-, sessie- en eigenaarschapscontroles, maar vereisen niet allemaal een tweede factor. Dat blijft een afzonderlijk beveiligingsbesluit: alleen de inbox dwingt in deze preview AAL2 af. Een eventuele uitbreiding naar alle docent-/beheerfuncties moet niet alleen in de browser, maar ook server-side in RLS/RPC/Edge Function-autorisatie worden afgedwongen en met de bestaande leerling-/chatstromen worden getest. De browserproef test zowel eerste TOTP-inrichting als verificatie met een bestaande factor; de lokale SQL-proef test dat een admin op AAL1, een admin met een stale AAL2-claim zonder actieve factor en een docent geen meldingen kunnen lezen/wijzigen, terwijl een admin op AAL2 met actieve geverifieerde factor wel toegang krijgt.


### 8. Browser- en Edge Function-afhankelijkheden

- Browser pages load the pinned Supabase JavaScript client `@supabase/supabase-js@2.121.0` from jsDelivr.
- The five prepared account, report and teacher-notification Edge Functions use `@supabase/supabase-js@2.121.0`; the preview version of `inventory-exam-upload` is pinned to the same version. This describes the repository branch, not the unreadable deployed v4 bundle.
- The admin page calls the public GitHub API for public repository/workflow metadata.
- The BioScope shell stylesheet loads DM Sans, Manrope and DM Mono from Google Fonts.
- These external services receive normal request metadata such as IP address and browser information. This data flow is listed in the draft privacy statement; BioScope does not intentionally send learner answers or account passwords to the font or CDN providers.
- The teacher-notification Edge Function now has separate production and local-development Origin allowlists. Localhost is accepted only when the function detects a non-hosted runtime; it is rejected in the hosted Supabase runtime.
- A future minimization pass could self-host the SDK and use local/system fonts. That has not been done because it changes asset delivery and typographic rendering and needs a separate visual review.

### Aanvullende bevinding: gebruiksmeting

De live tabel `public.site_usage_events` bevat vier velden: numerieke ID, gebeurtenistype, pagina-indeling en tijdstip. Een read-only controle vond 8.293 historische records (eerste record 15 december 2026; laatste record 1 januari 2027). Er staan geen account-ID, naam, cookie-ID, apparaat-ID of IP-adres in deze tabel. De beheerpagina kan de bestaande records lezen.

De live policy noemt een INSERT-pad voor `anon`, maar de werkelijke tabelrechten geven `anon` geen INSERT-privilege. De publieke browsercode probeerde toch rechtstreeks events te schrijven; die verzoeken kunnen daardoor niet als werkende opslagroute worden beschouwd. In de preview zijn die publieke schrijfverzoeken uitgezet. Er is geen publieke INSERT-grant toegevoegd: dat zou de eventtabel zonder afzonderlijke rate-limit en bewaarbeleid openstellen voor spam/volumemisbruik. Historische rijen zijn niet verwijderd; de bewaartermijn moet nog door de verantwoordelijke worden vastgesteld.

### 9. Live RLS- en tabelrechteninventarisatie

Een read-only controle van alle negen gewone tabellen in het `public`-schema liet zien:
- RLS is op alle negen tabellen ingeschakeld;
- de rol `anon` heeft op geen van deze tabellen SELECT-, INSERT-, UPDATE- of DELETE-tabelrechten;
- de leerlingtabellen beperken lezen/schrijven via `auth.uid()`, een bestaand leerlingprofiel, een niet-anonieme sessie en uitsluiting van docent-/adminrollen;
- bibliotheekfeedback is op rijniveau gekoppeld aan de eigen anonieme Auth-identiteit;
- docent-oefensets en items vereisen de docentfunctie en eigenaarschap; itemwijzigingen zijn beperkt tot conceptsets;
- examen- en meldingenbeheer is gekoppeld aan permanente adminrollen; de nieuwe meldingeninbox krijgt aanvullend de AAL2/factorcontrole uit deze PR.

Een aanvullende functie-inventarisatie vond 19 SECURITY DEFINER-functies in bioscope_private en 6 in public. Geen enkele SECURITY DEFINER-functie in public is uitvoerbaar voor de anon-rol. Eén private helper is wel bewust anon-uitvoerbaar: get_public_teacher_practice_set(p_access_code). Deze vereist auth.uid() (dus een actieve Supabase Auth-sessie, eventueel de bedoelde anonieme leerlingauthenticatie), zoekt alleen op de opgegeven deelcode en retourneert alleen een gepubliceerde oefenset. Een verzoek zonder Auth-sessie wordt afgewezen. De drie publieke docentmutatie-RPC's zijn alleen voor authenticated uitvoerbaar en controleren de server-beheerde docentrol plus eigenaarschap. Deze toegangsgrenzen zijn ook onderwerp van de PostgreSQL-integratietests.

Deze inventarisatie is een momentopname van live policies en tabelprivileges. Zij bewijst niet automatisch dat iedere RPC, view, Storage-route of Edge Function dezelfde toegangsgrens heeft; die worden afzonderlijk gecontroleerd. De private `bioscope_private`-tabellen zijn buiten deze negen publieke tabellen beoordeeld en zijn bewust deny-by-default.

### 10. Bestaande examen-upload Edge Function

De werkelijk gedeployde Supabase Edge Function `inventory-exam-upload` is read-only uitgelezen. Zij is actief op versie 4, heeft `verify_jwt=true` en deployed SHA-256 `97b0ac8883b72b2a905e41d695fb13a8d6ccb45768b560a88a7886de223615be`. De volgende bevindingen komen uit de live bundle zelf en zijn dus niet alleen vermoedens op basis van de repository.

De gehoste Supabase Edge Function runtime heeft volgens de actuele [officiële limieten](https://supabase.com/docs/guides/functions/limits) maximaal 256 MB geheugen per worker en maximaal 2 seconden CPU-tijd; het Free-plan heeft een wall-clocklimiet van 150 seconden. Dit maakt de oude 1 GB-uitpaklimiet ongeschikt als geheugenbeveiliging.

De live bundle bevat:
- Supabase JS SDK `2.49.1` en `fflate@0.8.2` voor ZIP-uitpakken;
- CORS `Access-Control-Allow-Origin: *` en geen Origin-allowlist;
- `req.json()` zonder expliciete bodylimiet;
- een permanente-admincontrole via `auth.getUser()`, `is_anonymous=false` en `app_metadata.role=admin`; dat is een relevante beveiligingslaag en de functie vereist ook platform-JWT-verificatie;
- volledige ZIP-uitpakactie met `unzipSync(sourceBytes)` voordat het totale uitgepakte formaat wordt gecontroleerd. De limiet van 1 GiB wordt dus pas na de geheugengebruikende decompressie getoetst;
- geen controle dat de downloadgrootte overeenkomt met de geregistreerde uploadgrootte;
- geen maximum voor PDF-paginatal of geëxtraheerde tekst;
- geen atomische claim: de statuscontrole staat `processing` toe en twee verzoeken kunnen dezelfde job tegelijk opnieuw starten;
- foutmeldingen uit interne uitzonderingen worden teruggeschreven in jobstatus/events en ook in het HTTP-antwoord teruggegeven.

De actuele databasepolicies zijn afzonderlijk read-only gecontroleerd:
- `exam_ingest_jobs` en `exam_ingest_events` hebben SELECT-/beheerpolicies voor `authenticated` met `is_anonymous=false` en `app_metadata.role=admin`;
- `storage.objects` kent voor de bucket `exam-inbox` aparte SELECT/INSERT/UPDATE/DELETE-policies met dezelfde permanente-admincontrole;
- de rol `anon` heeft op de twee job-/eventtabellen geen SELECT-, INSERT-, UPDATE- of DELETE-rechten;
- de bucket `exam-inbox` staat op `public=false`, met een huidige limiet van 500 MiB en MIME-types waaronder PDF én ZIP.

Daarmee zijn de tijdelijke brede policies uit de oorspronkelijke ingest-migratie in de live database aantoonbaar vervangen. De admin-only policies beperken het risico van anonieme of niet-bevoegde toegang. Ze voorkomen niet dat de geautoriseerde functie door een fout, een gecompromitteerd adminaccount of een grote ZIP onbedoeld veel geheugen gebruikt.

De productie-database bevatte tijdens de read-only controle 28 historische uploadjobs. Alle 28 waren PDF's; er waren geen ZIP-jobs. De private bucket bevatte 56 objecten: 28 PDF's en 28 JSON-inventarisbestanden, geen ZIP- of binaire objecten. Het grootste object was 6.818.994 bytes (circa 6,5 MiB); het 95e percentiel van de uploads was circa 6,1 MiB. De meest recente job dateerde van 17 november 2026.

De previewbranch bevat nu een aangescherpte versie:
- exacte allowlist voor de BioScope-productie-origin, met localhost uitsluitend in een niet-gehoste ontwikkelruntime;
- JSON-streamlimiet van 8 KiB, UUID-validatie van de job-ID en permanente admincontrole;
- PDF-limiet 16 MiB, maximaal 250 pagina's en maximaal 2 miljoen tekens aan uitleesbare tekst;
- controle dat de gedownloade bestandsgrootte overeenkomt met de geregistreerde grootte;
- atomische statusclaim, zodat alleen één verzoek een job van `uploaded` of `failed` naar `processing` kan zetten;
- generieke foutmeldingen en no-store/nosniff/no-referrer-headers;
- Supabase-JS SDK vastgezet op versie 2.121.0;
- ZIP-inventarisatie tijdelijk uitgeschakeld. Deze wordt pas opnieuw ingeschakeld nadat streamingdecompressie met harde grenzen op gecomprimeerde én uitgepakte bytes en een test op zip-bombs is geïmplementeerd;
- een nieuwe preview-migratie verkleint de Storage-bucketlimiet van 500 MiB naar 16 MiB, houdt de bucket privé en staat alleen `application/pdf` en `application/json` toe. De 28 bestaande PDF's en 28 JSON-manifesten vallen binnen deze limiet.

De 16 MiB-grens ligt boven alle 28 historische PDF-uploads, maar is een nieuwe functionele limiet die vóór vrijgave moet worden beoordeeld. De ZIP-uitzetting is bewust een tijdelijke beperking in de preview. De live Storage-bucket staat ZIP-bestanden nog toe tot 500 MiB; zolang de deployed functie niet kon worden vergeleken, is niet bewezen dat de live handler ZIP's weigert of veilig begrenst. De combinatie van een private bucket en admin-only policies beschermt tegen anonieme toegang, maar voorkomt geen te grote geheugenbelasting door een geautoriseerde adminupload.

**Vrijgaveblokkade:** de live bundle is nu bekend en de tekortkomingen zijn bevestigd. De aangescherpte functie en bucketlimiet moeten als één gecontroleerde wijziging worden uitgerold, eerst na review van de PDF- en ZIP-beperking en daarna uitsluitend met expliciete toestemming. De nieuwe code in deze PR heeft de actieve functie of bucket in productie niet gewijzigd. De lokale configuratie houdt `verify_jwt=true`.

### 11. Browser-output en XSS

In `bibliotheek.html` werden velden uit de publicatiedataset eerder rechtstreeks in `innerHTML` en linkattributen geplaatst. Dit vormde een potentiële stored-XSS-route wanneer een publicatieveld of URL later onbetrouwbare inhoud zou bevatten; er is tijdens deze review geen exploit vastgesteld. In de previewbranch worden weergegeven tekstvelden HTML-geëscapet en externe bron-/PDF-/DOI-links uitsluitend als HTTPS geaccepteerd. Er zijn regressietests toegevoegd voor kwaadaardige HTML, onveilige URL-schema's en de dynamische kaartvelden. De nieuwe tests moeten nog op de actuele PR-commit slagen.

## Releasevoorwaarden

1. Privacyverantwoordelijke bevestigt controller, doelen, grondslagen, retenties en contactgegevens.
2. Privacyverantwoordelijke beoordeelt Supabase, GitHub, Cloudflare en (voor toekomstige notificaties) Mailjet, inclusief subverwerkers en internationale doorgiften.
3. De privacyverklaring is ingevuld en goedgekeurd. De huidige privacyverklaring.html is bewust een concept met placeholders en noindex.
4. Supabase bevestigt de forwarding/overwrite van CF-Connecting-IP; een gehoste spoof-test bevestigt dat de caller de waarde niet kan vervalsen. Zo niet, dan wordt de IP-afhankelijke limiter verwijderd of vervangen door een aantoonbaar betrouwbare methode. Controleer daarnaast in Authentication → Rate Limits of IP address forwarding is ingeschakeld, omdat de leerlinglogin de header Sb-Forwarded-For gebruikt.
5. De meldingsmigraties, cronjobs en Edge Function worden uitsluitend na aparte vrijgave op productie uitgerold.
6. Een definitieve preview wordt door de gebruiker beoordeeld vóór samenvoegen of publiceren.
7. De school/beheerder beslist expliciet of AAL2 ook voor alle docent- en beheerfuncties verplicht moet worden. De huidige preview verplicht dit alleen voor de meldingeninbox; er is geen globale MFA-policy ingevoerd.

## Niet uitgevoerd

- Geen productie-DML of -DDL.
- Geen Edge Function gedeployed.
- De Cloudflare Turnstile-widget `BioScope meldingen` is aangemaakt en de publieke sitekey staat op de previewbranch. De gebruiker bevestigt dat `CLOUDFLARE_TURNSTILE_SECRET_KEY` rechtstreeks in Supabase Edge Function Secrets is opgeslagen; deze verbinding kan dit niet onafhankelijk uitlezen. De widget is nog niet in productie gebruikt en de meldings-Edge Function is niet gedeployed. Het Turnstile Privacy Addendum (18 juni 2025) beschrijft Cloudflare zowel als verwerker voor botdetectie als zelfstandig verwerkingsverantwoordelijke voor het gebruik van Signals om Turnstile te verbeteren; voor EU/UK noemt het addendum gerechtvaardigd belang. Dit zelfstandige doel en de mogelijke doorgifte buiten de EER zijn afzonderlijke privacyvrijgavepunten, niet iets dat alleen met een verwerkersovereenkomst kan worden afgedekt.
- Geen Supabase Auth- of projectbrede instelling aangepast.
- Geen externe privacyverantwoordelijke benaderd.

