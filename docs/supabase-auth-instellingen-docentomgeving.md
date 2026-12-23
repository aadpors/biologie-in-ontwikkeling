# Supabase Auth — instellingen voor de centrale docentomgeving

**Laatst bijgewerkt:** 23 december 2026  
**Supabase-project:** `biologie-in-ontwikkeling` (`xhlkjruauimxrjyvqiac`)  
**GitHub Pages-site:** `https://aadpors.github.io/biologie-in-ontwikkeling/`  
**Status:** voorbereide handleiding; er zijn geen Auth-dashboardinstellingen gewijzigd.

## 1. Eerst de e-mailverzending regelen

De Supabase-organisatie staat op het Free-abonnement. Het project is aangemaakt op 16 november 2026. Volgens de actuele Supabase-regels kunnen Free-projecten die op of na 3 juni 2026 zijn aangemaakt hun Auth-e-mailtemplates niet wijzigen zolang de ingebouwde e-maildienst wordt gebruikt.

De ingebouwde e-maildienst is bovendien niet geschikt voor openbare registratie:
- alleen vooraf geautoriseerde e-mailadressen van teamleden kunnen e-mails ontvangen;
- de actuele limiet is twee berichten per uur;
- er is geen SLA voor bezorging of beschikbaarheid.

Daarom is vóór openstelling van docentregistratie een eigen e-mailafzender nodig. Mogelijke routes:
1. **Custom SMTP** instellen bij een e-mailprovider die SMTP ondersteunt. Dit maakt ook het aanpassen van templates mogelijk.
2. **Supabase Send Email Hook** gebruiken en de e-mailverzending via een eigen endpoint/provider afhandelen.
3. Het Supabase-abonnement upgraden. Ook dan blijft voor betrouwbare openbare verzending een geschikte mailafzender nodig; alleen upgraden heft de beperkingen van de standaardmaildienst niet op.

Kies nog geen provider zonder eerst afzenderdomein, kosten, verzendlimieten en privacy-/verwerkersvoorwaarden te beoordelen. Bewaar SMTP-wachtwoorden/API-sleutels uitsluitend in de Supabase-instellingen of de daarvoor bedoelde secretopslag, nooit in GitHub of frontendcode.

## 1A. Onderzochte verzendroutes en voorkeursroute

### Cloudflare Email Sending — op dit moment niet geschikt voor openbare docentregistratie
De gekoppelde Cloudflare-account is read-only gecontroleerd:
- Er zijn geen domeinzones aanwezig in deze account.
- De Email Sending API geeft `recipient_mode = verified_only` terug en nog geen vastgestelde quota.
- Op Workers Free kan Cloudflare Email Sending alleen naar geverifieerde bestemmingsadressen versturen. Voor willekeurige adressen is Workers Paid nodig.
- Een domein moet bovendien via Cloudflare DNS zijn onboarded voordat Email Sending kan worden gebruikt.

Daarmee is Cloudflare Email Sending in de huidige configuratie geen bruikbare gratis route voor docentregistratie. De account staat op dit moment niet klaar voor verzending naar algemene docentadressen. Hiervoor is geen instelling gewijzigd.

Documentatie:
- [Cloudflare Email Service — Pricing](https://developers.cloudflare.com/email-service/platform/pricing/)
- [Cloudflare Email Service — Send emails](https://developers.cloudflare.com/email-service/get-started/send-emails/)

### Voorkeurskandidaat: Brevo SMTP Free
Voor de huidige omvang lijkt Brevo SMTP de eenvoudigste optie om te onderzoeken:
- De gratis versie vermeldt 300 e-mails per dag; transactionele e-mail is inbegrepen.
- Brevo biedt een SMTP-relay die rechtstreeks met Supabase Auth kan worden gebruikt.
- De vrije limiet is een daglimiet, geen onbeperkte garantie. Na het bereiken ervan worden tot 1.000 extra transactionele e-mails in een wachtrij gezet; berichten daarboven worden niet verzonden.
- Brevo vereist een geauthenticeerd verzenddomein en een aangemaakte transactionele afzender.

Voorgestelde SMTP-parameters zodra een Brevo-account en verzenddomein zijn ingericht:
```
SMTP host: smtp-relay.brevo.com
Port:      587
Encryption: STARTTLS
Username:  de SMTP-login die Brevo toont
Password:  de SMTP key die Brevo genereert
From name: BioScope
From email: noreply@auth.<eigen-domein>
```

Gebruik expliciet de SMTP key en niet de algemene Brevo API key. De SMTP-login is de login die op de SMTP-instellingenpagina van Brevo staat; ga niet automatisch uit van het e-mailadres waarmee het account is aangemaakt.

Officiële documentatie:
- [Brevo Free-planlimieten](https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan)
- [Brevo SMTP instellen](https://help.brevo.com/hc/en-us/articles/7924908994450-Send-transactional-emails-using-Brevo-SMTP)

Resend is een mogelijk alternatief, maar de huidige gratis limiet is 100 berichten per dag (3.000 per maand). Voor de verwachte docentaanmeldingen biedt Brevo op papier meer dagelijkse ruimte.

### Domein is nog nodig
De GitHub Pages-hostnaam is geen verzenddomein dat BioScope als afzender kan beheren. Er is in de gekoppelde Cloudflare-account geen eigen domein aangetroffen; dat sluit niet uit dat er elders een domein wordt beheerd.

Gebruik bij voorkeur een aparte subdomeinnaam voor Auth-mail, bijvoorbeeld `auth.<eigen-domein>`, met een afzender zoals `noreply@auth.<eigen-domein>`. Daarmee blijven transactionele Auth-mails gescheiden van eventuele gewone e-mail en marketing.

Brevo geeft SPF/DKIM-records (en waar nodig aanvullende verificatie) die moeten worden toegevoegd bij de DNS-provider die het domein beheert. Voeg niet blind een tweede SPF-record toe: bestaande SPF-records moeten correct worden samengevoegd. Bestaande DMARC-beleidsregels moeten behouden en gecontroleerd worden.

### Wat is wel en niet gecontroleerd?
- Wel gecontroleerd: de gekoppelde Cloudflare-account heeft geen zones en Email Sending accepteert op het huidige accountniveau alleen geverifieerde ontvangers.
- Wel gecontroleerd: de Supabase-organisatie is Free en het project is aangemaakt op 16 november 2026.
- In de repository staat geen SMTP-configuratie of lokale `send-email`-Edge Function.
- De actuele hosted SMTP- en Auth Hook-instellingen van het Supabase-project konden niet via de beschikbare Supabase-projectkoppeling worden uitgelezen. Een bestaande externe SMTP-configuratie of externe Auth Hook is dus niet uitgesloten; controleer dat in het Supabase-dashboard voordat je iets vervangt.
- Er zijn geen accounts, providers, SMTP-credentials, DNS-records, secrets of productie-instellingen aangemaakt of aangepast.

### Handmatige inrichting zodra het domein en de provider zijn gekozen
1. Maak bij Brevo een account aan en verifieer het verzenddomein.
2. Maak een transactionele afzender aan, bijvoorbeeld `noreply@auth.<eigen-domein>`.
3. Controleer SPF/DKIM en publiceer de records bij de huidige DNS-provider.
4. Test eerst een bericht naar een eigen adres via Brevo.
5. Configureer daarna in Supabase **Authentication → SMTP Settings** de SMTP-gegevens hierboven.
6. Stel daarna in Supabase **Authentication → Email Templates** de twee BioScope-templates uit hoofdstuk 3 en 4 in.
7. Laat **Confirm email** ingeschakeld, zodat nieuwe accounts hun e-mailadres moeten bevestigen. Test zowel een nieuw account als een bestaand account.
8. Controleer de Supabase Auth-limieten voor e-mailverzending. Verhoog limieten alleen als de verwachte piek dit vereist en de providerlimiet dit toestaat.

De providerkeuze is nog niet door de eigenaar bevestigd. Dit document bereidt de route voor, maar autoriseert geen accountregistratie, betaling of configuratiewijziging.

---

## 2. URL Configuration

Open in het Supabase-dashboard:

**Authentication → URL Configuration**

Voorgestelde waarden voor de uiteindelijke GitHub Pages-site:

**Site URL**
```
https://aadpors.github.io/biologie-in-ontwikkeling/
```

**Additional Redirect URLs**
```
https://aadpors.github.io/biologie-in-ontwikkeling/docentomgeving.html**
```

Waarom deze combinatie:
- De Site URL is de algemene fallback voor Auth-redirects en hoort daarom naar de root van de BioScope-site te wijzen, niet naar een loginpagina.
- De portal vraagt de magic link aan met `emailRedirectTo = location.href.split("#")[0]`. Daardoor kan de redirect-URL ook de gevalideerde `next`-querystring bevatten, bijvoorbeeld voor terugkeer naar de oefensetbouwer of rapportage.
- De wildcard staat uitsluitend achter het exacte bestandspad `docentomgeving.html`, zodat de querystring kan variëren. Gebruik geen brede regel zoals `https://aadpors.github.io/**` of `https://**`.
- De docentportal controleert de `next`-bestemming zelf tegen een kleine lijst exacte toegestane pagina's. Externe URL's worden geweigerd.

Controleer de actuele Site URL vóór wijziging. Omdat Site URL ook de fallback voor andere Auth-flows is, moet eerst worden vastgesteld of andere bestaande flows bewust een andere URL gebruiken. Wijzig die fallback niet blind.

De bovenstaande URL's zijn bedoeld voor de uiteindelijke gepubliceerde site. De portal staat nu alleen op de feature-branch; test de echte e-mailflow pas nadat de betreffende frontend op GitHub Pages staat.

Supabase-documentatie: [Redirect URLs](https://supabase.com/docs/guides/auth/redirect-urls).

## 3. Confirm sign up — voorgestelde template

Deze template wordt gebruikt voor nieuwe of nog niet bevestigde e-mailaccounts wanneer **Confirm email** is ingeschakeld. De link gebruikt `{{ .ConfirmationURL }}), zodat Supabase de aangevraagde redirect-URL meeneemt.

**Subject**
```
Bevestig je BioScope-docentaccount
```

**Body (HTML)**
```html
<h2>Bevestig je e-mailadres voor BioScope</h2>

<p>Je hebt gevraagd een BioScope-docentaccount aan te maken.</p>
<p>Klik op de onderstaande link om je e-mailadres te bevestigen en de docentomgeving te openen.</p>

<p><a href="{{ .ConfirmationURL }}">E-mailadres bevestigen en doorgaan</a></p>

<p>Deze link is eenmalig en tijdelijk geldig. Open hem op het apparaat en in de browser waarin je BioScope wilt gebruiken. Is de link verlopen of al gebruikt? Ga dan zelf naar de BioScope-docentomgeving en vraag een nieuwe aanmeldlink aan.</p>

<p>Heb je dit verzoek niet gedaan? Negeer deze e-mail.</p>
```

## 4. Magic link or OTP — voorgestelde template

Deze template wordt gebruikt voor bestaande, al bevestigde accounts.

**Subject**
```
Je BioScope-aanmeldlink
```

**Body (HTML)**
```html
<h2>Inloggen bij BioScope</h2>

<p>Er is een verzoek gedaan om met dit e-mailadres in te loggen bij BioScope.</p>

<p><a href="{{ .ConfirmationURL }}">Eenmalig inloggen bij BioScope</a></p>

<p>Deze link is eenmalig en tijdelijk geldig. Open hem op het apparaat en in de browser waarin je BioScope wilt gebruiken. Is de link verlopen of al gebruikt? Ga dan zelf naar de BioScope-docentomgeving en vraag een nieuwe aanmeldlink aan.</p>

<p>Deel deze link met niemand. Heb je dit verzoek niet gedaan? Negeer deze e-mail.</p>
```

De templates bevatten bewust geen uitleg die accountbestaan bevestigt aan iemand die niet is ingelogd. De website geeft bij alle mislukte Auth-aanvragen dezelfde algemene melding.

## 5. Confirm email en keuze van template

Controleer onder **Authentication → Sign In / Providers → Email** de instelling **Confirm email**:
- Als bevestiging is ingeschakeld, ontvangen nieuwe/niet-bevestigde accounts de template **Confirm sign up**.
- Bestaande, bevestigde accounts ontvangen **Magic link or OTP**.
- Als e-mailbevestiging uit staat, worden nieuwe accounts direct bevestigd en wordt de template **Confirm sign up** niet verstuurd.

Wijzig deze instelling niet zonder de volledige nieuwe-account- en bestaande-accountflow te testen. De bestaande code gebruikt `shouldCreateUser: true` voor accountaanmaak en `false` voor inloggen.

## 6. Testplan vóór vrijgave

Voer pas uit nadat de URL Configuration en de e-mailverzending zijn ingesteld en de portal is gepubliceerd:
1. Vraag een magic link aan voor een bestaand, bevestigd docentaccount.
2. Maak met een nieuw testadres een account aan; controleer dat de e-mail aankomt en dat de server-side trigger `app_metadata.role = teacher` toekent.
3. Open beide links op het apparaat/de browser waarin BioScope gebruikt gaat worden. Controleer dat de portal de sessie herkent.
4. Test terugkeer naar de bibliotheek, oefensetbouwer (`toetsen.html?docent=1`) en rapportage met een `next`-parameter.
5. Test een al gebruikte/verlopen link en vraag daarna een nieuwe aan.
6. Controleer dat een e-mailadres dat geen account heeft en een rate-limitfout dezelfde algemene melding op de website geven.
7. Test uitloggen en opnieuw inloggen op hetzelfde apparaat en op een tweede apparaat.

## 7. Vrijgavegrens

- Geen instellingen in Supabase aangepast.
- Geen SMTP-credentials of API-sleutels in de repository opgenomen.
- De registratieflow is pas geschikt voor openbare docentregistratie nadat een afzender is ingesteld die ook naar niet-teamadressen kan verzenden.
- De nieuwe frontend, publicatiestemmigratie en Auth-instellingen moeten afzonderlijk worden vrijgegeven en getest.
