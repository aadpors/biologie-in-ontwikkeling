# BioScope — beveiligingsreview

**Peildatum:** 1 januari 2027  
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

**Nog niet bewezen:** Supabase moet bevestigen dat de hosted gateway de CF-Connecting-IP-header betrouwbaar overschrijft en doorgeeft. Cloudflare waarschuwt dat IP-headers geen authenticatiebewijs zijn en dat de edge-originroute moet worden vertrouwd/geauthenticeerd. Een lokale test met een zelf ingestelde header kan dit niet bewijzen. Zolang dit niet is bevestigd met een gehoste spoof-test, is de IP-rate-limiter een vrijgaveblokkade. Een header die door een aanroeper kan worden vervalst, mag niet als betrouwbare rate-limit-identiteit worden behandeld.

### 2. Meldings- en hashretentie

- HMAC-records worden voorgesteld voor verwijdering na 24 uur; een cronjob voert dat iedere vijf minuten uit.
- Voor de meldinginhoud is een technische voorsteltermijn van 180 dagen opgenomen, met dagelijkse verwijdering. De termijn geldt vanaf ontvangst en verwijdert ook meldingen die dan nog openstaan. Dit voorkomt dat open meldingen onbeperkt blijven bestaan.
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

### 5. Leerlingaccounts, login en verwijdering

De bestaande leerlingaccount-Edge Functions zijn in de ontwikkelbranch verder afgebakend:
- registratie en login accepteren uitsluitend een exact JSON-mediatype en lezen de request-stream met een maximale grootte van 8 KiB;
- de productie-origins zijn beperkt tot `https://bioscope.edu.eu.org` en `https://aadpors.github.io`; localhost en 127.0.0.1 worden alleen toegelaten wanneer de functie niet in een gehoste Supabase-runtime draait;
- registratie weigert zwakke/patroonmatige PIN's, maakt een niet-anoniem Auth-account met een willekeurige leerlingcode en rolt een gedeeltelijk aangemaakt account terug als het leerlingprofiel niet kan worden opgeslagen;
- login valideert de leerlingcode en PIN, voert een HMAC-gebaseerde rate-limit per IP/leerlingcode uit en verifieert daarna server-side de Auth-identiteit, accountsoort en het gekoppelde leerlingprofiel;
- het verwijderendpoint accepteert alleen een geldig, niet-anoniem leerlingtoken voor een account met `bioscope_account_type=learner` en verwijdert uitsluitend dat eigen account;
- de endpointtests controleren onder meer ongeldige Origin's, zwakke PIN's, rate-limits, te grote bodies en verwijderpogingen zonder geldig token.

**Resterend risico:** de rate-limit gebruikt `CF-Connecting-IP`. De betrouwbaarheid van die header bij de gehoste Supabase-origin is niet bevestigd. Login stuurt daarnaast `Sb-Forwarded-For` naar Supabase Auth met een geheime API-key. Supabase vereist dat IP-adresdoorgifte voor een project expliciet is ingeschakeld via Authentication → Rate Limits; de status van deze instelling kon niet read-only worden vastgesteld. Zonder die instelling kan Supabase Auth de egress-IP van de Edge Function zien in plaats van het eindgebruikersadres. Zie [Supabase: IP forwarding](https://supabase.com/docs/guides/auth/rate-limits/ip-forwarding) en [Auth rate limits](https://supabase.com/docs/guides/auth/rate-limits). Deze twee IP-afhankelijke beveiligingen blijven vrijgavepunten totdat de instelling en headers in een gehoste test zijn geverifieerd.

De leerling-PIN is 8–12 cijfers. Supabase geeft voor een willekeurige PIN van acht cijfers circa (2^{27}) mogelijke combinaties; menselijke PIN-keuzes zijn doorgaans voorspelbaarder. De code weigert eenvoudige patronen en rate-limiting is bedoeld als aanvullende bescherming, niet als vervanging voor sterke authenticatie. Supabase Leaked Password Protection gebruikt de HaveIBeenPwned-database maar is volgens de huidige documentatie alleen beschikbaar op Pro en hoger. Het project staat op Free; deze extra controle is daarom niet ingeschakeld en er is geen betaalde upgrade gedaan. Zie [Supabase: Password security](https://supabase.com/docs/guides/auth/password-security).

### 6. Supabase API Gateway-loginventarisatie (read-only)

In de daadwerkelijke projectlogs van het voorgaande 24-uursvenster zijn via een read-only aggregatie 765 API Gateway-events waargenomen. Er zijn uitsluitend veldnamen en aantallen opgevraagd; geen individuele logregels of waarden zijn bekeken.

Aanwezige veldnamen omvatten:
- client-IP-header, User-Agent en Cloudflare JA4-/netwerksignalen;
- Referer en request-URL/querystring;
- Auth-gebruiker, JWT subject en sessie-ID-metadata.

Van de 765 events hadden alle een client-IP-header, User-Agent en JA4-veld; 735 hadden een Referer, 58 hadden Auth-/subject-/sessievelden en 89 hadden een querystring. Dit zijn aantallen voor alle API Gateway-events in de projectlogperiode, geen tellingen van meldingen. De meld-Edge Function is nog niet gedeployed en maakt dus geen deel uit van deze meting.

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

### 9. Live RLS- en tabelrechteninventarisatie

Een read-only controle van alle negen gewone tabellen in het `public`-schema liet zien:
- RLS is op alle negen tabellen ingeschakeld;
- de rol `anon` heeft op geen van deze tabellen SELECT-, INSERT-, UPDATE- of DELETE-tabelrechten;
- de leerlingtabellen beperken lezen/schrijven via `auth.uid()`, een bestaand leerlingprofiel, een niet-anonieme sessie en uitsluiting van docent-/adminrollen;
- bibliotheekfeedback is op rijniveau gekoppeld aan de eigen anonieme Auth-identiteit;
- docent-oefensets en items vereisen de docentfunctie en eigenaarschap; itemwijzigingen zijn beperkt tot conceptsets;
- examen- en meldingenbeheer is gekoppeld aan permanente adminrollen; de nieuwe meldingeninbox krijgt aanvullend de AAL2/factorcontrole uit deze PR.

Deze inventarisatie is een momentopname van live policies en tabelprivileges. Zij bewijst niet automatisch dat iedere RPC, view, Storage-route of Edge Function dezelfde toegangsgrens heeft; die worden afzonderlijk gecontroleerd. De private `bioscope_private`-tabellen zijn buiten deze negen publieke tabellen beoordeeld en zijn bewust deny-by-default.

### 10. Bestaande examen-upload Edge Function

De read-only inventarisatie van het Supabase-project laat zien dat `inventory-exam-upload` actief is (versie 4) en dat Supabase JWT-verificatie voor deze functie vereist. De deployed bundel kon via de Supabase-beheerinterface niet worden opgehaald: de API retourneerde een interne fout. De precieze live broncode en hash kunnen daarom niet met de repository worden vergeleken. De onderstaande codebevindingen gelden voor de repositoryversie die in deze reviewbranch stond, niet als bewezen beschrijving van de live bundle.

De gehoste Supabase Edge Function runtime heeft volgens de actuele [officiële limieten](https://supabase.com/docs/guides/functions/limits) maximaal 256 MB geheugen per worker en maximaal 2 seconden CPU-tijd; het Free-plan heeft een wall-clocklimiet van 150 seconden. Dit maakt de oude 1 GB-uitpaklimiet ongeschikt als geheugenbeveiliging.

In die repositoryversie:
- was CORS ingesteld op `*`;
- werd JSON gelezen zonder expliciete bodylimiet;
- werd ZIP-inhoud volledig met `unzipSync` in geheugen uitgepakt voordat de limiet op de uitgepakte omvang werd gecontroleerd;
- stond een limiet van 1 GB voor uitgepakte bestanden, terwijl een Supabase Edge Function-worker een veel lagere geheugenlimiet heeft;
- ontbrak een atomische claim op de verwerkingsstatus, waardoor meerdere verzoeken dezelfde job gelijktijdig konden verwerken;
- ontbrak een limiet op het aantal PDF-pagina's.

De actuele databasepolicies zijn afzonderlijk read-only gecontroleerd:
- `exam_ingest_jobs` en `exam_ingest_events` hebben SELECT-/beheerpolicies voor `authenticated` met `is_anonymous=false` en `app_metadata.role=admin`;
- `storage.objects` kent voor de bucket `exam-inbox` aparte SELECT/INSERT/UPDATE/DELETE-policies met dezelfde permanente-admincontrole;
- de rol `anon` heeft op de twee job-/eventtabellen geen SELECT-, INSERT-, UPDATE- of DELETE-rechten;
- de bucket `exam-inbox` staat op `public=false`, met een huidige limiet van 500 MiB en MIME-types waaronder PDF én ZIP.

Daarmee zijn de tijdelijke brede policies uit de oorspronkelijke ingest-migratie in de live database aantoonbaar vervangen. Het resterende risico zit niet in een anonieme tabeltoegang, maar in de niet-geverifieerde inhoud van de actieve v4 Edge Function en de toegestane ZIP-upload/afhandeling.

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

**Vrijgaveblokkade:** de actuele deployed bundel van `inventory-exam-upload` moet eerst via een betrouwbare route worden opgehaald en met de repository worden vergeleken. Daarna moet de aangescherpte functie apart worden gereviewd en pas na expliciete toestemming worden gedeployed. De nieuwe code in deze PR heeft de actieve functie in productie niet gewijzigd. De lokale configuratie houdt `verify_jwt=true`.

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
- Geen Turnstile widget of secret geconfigureerd.
- Geen Supabase Auth- of projectbrede instelling aangepast.
- Geen externe privacyverantwoordelijke benaderd.

