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
