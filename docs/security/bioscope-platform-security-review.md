# BioScope — beveiligingsreview

**Peildatum:** 1 januari 2027  
**Status:** technische review in de ontwikkelbranch; geen productieaanpassingen uitgevoerd.

## Scope en uitgangspunt

Deze review behandelt de meldfunctie en de relevante Supabase-toegangsbeveiliging die bij de controle naar voren kwam. Zij is geen volledige penetratietest van alle BioScope-functies. De meldfunctie blijft uit productie totdat de releasevoorwaarden hieronder zijn afgetekend.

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

De actuele Security Advisor geeft drie soorten waarschuwingen die zorgvuldig moeten worden geïnterpreteerd:

| Melding | Beoordeling |
|---|---|
| Drie SECURITY DEFINER-functies in public zijn aan authenticated beschikbaar | Deze functies zijn bewust de docent-API voor oefensets maken, bijwerken en publiceren. De live definities zijn postgres-owned, hebben een lege search_path, controleren auth.uid() en public.is_bioscope_teacher() en beperken updates/publicaties tot de eigenaar. De waarschuwing blijft terecht zichtbaar omdat een aangemelde gebruiker de functies kan aanroepen. Het is geen reden om ze blind te verwijderen; de autorisatie moet expliciet in lokale en Supabase-integratietests worden bewezen. |
| Negen tabellen in bioscope_private hebben RLS zonder client policies | Dit is bewust deny-by-default. Het schema is niet opgenomen in de Data API-schema's en browserrollen hebben geen directe tabelprivileges. Privileged code gebruikt alleen de bedoelde server/RPC-paden. De RLS-zonder-policy-waarschuwing is op zichzelf geen lek, zolang schema-exposure en privileges zo blijven. |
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

## Releasevoorwaarden

1. Privacyverantwoordelijke bevestigt controller, doelen, grondslagen, retenties en contactgegevens.
2. Privacyverantwoordelijke beoordeelt Supabase, GitHub, Cloudflare en (voor toekomstige notificaties) Mailjet, inclusief subverwerkers en internationale doorgiften.
3. De privacyverklaring is ingevuld en goedgekeurd. De huidige privacyverklaring.html is bewust een concept met placeholders en noindex.
4. Supabase bevestigt de forwarding/overwrite van CF-Connecting-IP; een gehoste spoof-test bevestigt dat de caller de waarde niet kan vervalsen. Zo niet, dan wordt de IP-afhankelijke limiter verwijderd of vervangen door een aantoonbaar betrouwbare methode.
5. De meldingsmigraties, cronjobs en Edge Function worden uitsluitend na aparte vrijgave op productie uitgerold.
6. Een definitieve preview wordt door de gebruiker beoordeeld vóór samenvoegen of publiceren.

## Niet uitgevoerd

- Geen productie-DML of -DDL.
- Geen Edge Function gedeployed.
- Geen Turnstile widget of secret geconfigureerd.
- Geen Supabase Auth- of projectbrede instelling aangepast.
- Geen externe privacyverantwoordelijke benaderd.


### 5. Supabase API Gateway-loginventarisatie (read-only)

In de daadwerkelijke projectlogs van het voorgaande 24-uursvenster zijn via een read-only aggregatie 765 API Gateway-events waargenomen. Er zijn uitsluitend veldnamen en aantallen opgevraagd; geen individuele logregels of waarden zijn bekeken.

Aanwezige veldnamen omvatten:
- client-IP-header, User-Agent en Cloudflare JA4-/netwerksignalen;
- Referer en request-URL/querystring;
- Auth-gebruiker, JWT subject en sessie-ID-metadata.

Van de 765 events hadden alle een client-IP-header, User-Agent en JA4-veld; 735 hadden een Referer, 58 hadden Auth-/subject-/sessievelden en 89 hadden een querystring. Dit zijn aantallen voor alle API Gateway-events in de projectlogperiode, geen tellingen van meldingen. De meld-Edge Function is nog niet gedeployed en maakt dus geen deel uit van deze meting.

**Beveiligingsimplicatie:** behandel API Gateway-URL's en querystrings als potentieel gelogde metadata. Plaats geen toegangscodes, tokens, leerlingantwoorden of andere geheimen in requestqueryparameters. Gebruik POST-body's waar het endpoint dit ondersteunt en log request-/responsebody's nooit in de eigen functie. De API-/databaselogretentie op Free is volgens Supabase één dag; de aparte retentie van Function invocation logs moet nog worden bevestigd.


### 6. Tweede factor voor meldingenbeheer

De inbox verwerkt vrije tekst en interne notities. Een permanente adminrol met alleen een wachtwoordsessie is daarom niet voldoende. De meldingtabel vereist nu AAL2 én een actieve, geverifieerde factor in `auth.mfa_factors` via restrictive RLS-policies voor SELECT en UPDATE. Omdat browserrollen geen directe leesrechten op `auth.mfa_factors` hebben, gebruikt de policy een kleine private, postgres-owned `SECURITY DEFINER`-functie. Die accepteert geen user-ID en controleert uitsluitend de factor van `auth.uid()`; het schema is niet aan de Data API blootgesteld en de helper is alleen uitvoerbaar voor authenticated. Omdat browserrollen geen directe leesrechten op `auth.mfa_factors` hebben, gebruikt de policy een kleine private, postgres-owned `SECURITY DEFINER`-functie. Die accepteert geen user-ID en controleert uitsluitend de factor van `auth.uid()`; het schema is niet aan de Data API blootgesteld en de helper is alleen uitvoerbaar voor authenticated. De beheerinterface gebruikt Supabase Auth TOTP enrollment/challenge/verify en toont de inbox pas nadat Supabase de sessie naar AAL2 heeft opgewaardeerd. Ook als een token tijdelijk nog een oude AAL2-claim bevat nadat de factor is verwijderd, blokkeert de database de toegang omdat de actieve factor ontbreekt. De TOTP-secret wordt tijdens enrollment aan Supabase Auth verstrekt en daar beheerd; BioScope slaat deze niet in eigen applicatietabellen op en logt deze niet.

Dit is beperkt tot de meldingeninbox. Het is geen algemene AAL2-verplichting voor de volledige beheeromgeving. De browserproef test zowel eerste TOTP-inrichting als verificatie met een bestaande factor; de lokale SQL-proef test dat een admin op AAL1, een admin met een stale AAL2-claim zonder actieve factor en een docent geen meldingen kunnen lezen/wijzigen, terwijl een admin op AAL2 met actieve geverifieerde factor wel toegang krijgt.


### 7. Browser-side dependencies and supply-chain scope

- Browser pages load the Supabase JavaScript client from jsDelivr. The previously unpinned `@supabase/supabase-js@2` reference on the scientific library page is now pinned to `2.120.0`, matching the other pages.
- The BioScope shell stylesheet loads DM Sans, Manrope and DM Mono from Google Fonts.
- The admin page calls the public GitHub API for public repository/workflow metadata.
- These resources can receive the visitor's normal IP and browser request metadata. They are listed in the draft privacy statement. They do not receive BioScope learner answers or account passwords by design.
- For a future minimization pass, self-host the JS SDK and use system/local fonts. No such change has been made in this review because it alters asset delivery and typographic rendering.
