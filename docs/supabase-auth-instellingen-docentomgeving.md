# Supabase Auth — instellingen voor de centrale docentomgeving

**Laatst bijgewerkt:** 23 december 2026 (bijgewerkt na bevestiging dat er geen eigen domein beschikbaar is)  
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

## 1A. Onderzochte verzendroutes — geen eigen domein beschikbaar

### Cloudflare Email Sending — niet geschikt
De gekoppelde Cloudflare-account is read-only gecontroleerd:
- Er zijn geen domeinzones aanwezig in deze account.
- De Email Sending API geeft `recipient_mode = verified_only` terug en nog geen vastgestelde quota.
- Op Workers Free kan Cloudflare Email Sending alleen naar geverifieerde bestemmingsadressen versturen. Voor willekeurige adressen is Workers Paid nodig.
- Een domein moet bovendien via Cloudflare DNS zijn onboarded voordat Email Sending kan worden gebruikt.

Daarmee is Cloudflare Email Sending in de huidige configuratie geen bruikbare gratis route voor docentregistratie. Er is niets gewijzigd.

Documentatie:
- [Cloudflare Email Service — Pricing](https://developers.cloudflare.com/email-service/platform/pricing/)
- [Cloudflare Email Service — Send emails](https://developers.cloudflare.com/email-service/get-started/send-emails/)

### Brevo en Resend — niet uitvoerbaar zonder domeinbeheer
- Brevo Free biedt volgens de huidige documentatie 300 transactionele e-mails per dag, maar vereist een geauthenticeerd verzenddomein en een transactionele afzender.
- Resend Free biedt 100 e-mails per dag (3.000 per maand) en vereist eveneens verificatie van een eigen verzenddomein.
- Omdat de eigenaar heeft bevestigd geen eigen domein te beheren, zijn deze twee routes op dit moment geen uitvoerbare opties. De eerder genoemde voorkeur voor Brevo vervalt dus.

Documentatie:
- [Brevo Free-planlimieten](https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan)
- [Brevo SMTP instellen](https://help.brevo.com/hc/en-us/articles/7924908994450-Send-transactional-emails-using-Brevo-SMTP)
- [Resend Free-planlimieten](https://resend.com/pricing)

### Mogelijke tussenroute: SMTP2GO met één geverifieerd e-mailadres
SMTP2GO ondersteunt verificatie van één afzonderlijk afzenderadres; daarvoor hoeft niet per se het hele domein via DNS te worden geverifieerd.
- Het Free-plan heeft een limiet van 1.000 berichten per maand en 200 per dag.
- Zonder geverifieerd verzenddomein geldt een aanvullende limiet van 25 berichten per uur.
- Registratie vereist een werkadres of adres op een zakelijk domein; gewone Gmail-, Outlook- en Yahoo-adressen worden niet geaccepteerd.
- Bij verificatie van alleen één e-mailadres sluiten SPF en DKIM niet op dat domein aan. De mail kan daardoor zichtbaar zijn als verzonden 'via smtpcorp.com' en kan in spam of quarantaine belanden.
- Een DMARC-beleid van het gebruikte domein kan deze methode zelfs blokkeren.

Dit is hooguit een te testen tussenoplossing als er een werk-/schooladres beschikbaar is én de eigenaar en de organisatie toestemming geven voor gebruik als BioScope-afzender. Gebruik geen schooladres zonder toestemming van de schoolbeheerder.

Documentatie:
- [SMTP2GO Free-plan en limieten](https://support.smtp2go.com/hc/en-gb/articles/223087947-Free-Plan)
- [SMTP2GO — verificatie van afzonderlijke afzenderadressen](https://support.smtp2go.com/hc/en-gb/articles/9150216032537-Verified-Senders-Sender-Domain-vs-Single-Sender-Emails)
- [SMTP2GO — registratievoorwaarden](https://support.smtp2go.com/hc/en-gb/articles/12747932085145-Quick-Start-Guide)

### Technisch mogelijk, maar niet aanbevolen als permanente oplossing: Gmail SMTP
Supabase accepteert SMTP-servers; Google ondersteunt app-wachtwoorden voor externe apps wanneer tweestapsverificatie is ingeschakeld en het account dit toestaat.
- Een apart, uitsluitend voor BioScope gebruikt Google-account zou technisch als SMTP-afzender kunnen worden getest via `smtp.gmail.com`.
- Google beschouwt app-wachtwoorden als minder veilig dan aanmelden via Google en raadt ze niet aan wanneer een veiligere koppeling beschikbaar is.
- Een standaard Gmail-account heeft een dagelijkse verzendlimiet van maximaal 500 berichten. Supabase heeft met custom SMTP daarnaast een eigen Auth-limiet.
- Dit geeft een persoonlijke mailbox een directe afhankelijkheid van BioScope-authenticatie en is daarom geen goede structurele afzender voor een onderwijsplatform.

Dit alternatief is alleen geschikt voor een beperkte proef, met een afzonderlijk account en zonder het persoonlijke hoofdaccount van de eigenaar te gebruiken. Het is nog niet getest.

Documentatie:
- [Google — app-wachtwoorden](https://support.google.com/mail/answer/185833)
- [Google — Gmail-verzendlimieten](https://support.google.com/mail/answer/22839)
- [Supabase — custom SMTP](https://supabase.com/docs/guides/auth/auth-smtp)

### Mogelijke route via een organisatie
Een bestaand SMTP-relay of een zakelijke Google Workspace/Microsoft 365-mailbox kan alleen worden gebruikt als de organisatie dit toestaat en de beheerder de benodigde SMTP-toegang en afzender toestaat. Dit moet expliciet worden afgestemd; een werkadres gebruiken zonder toestemming is geen optie.

### Structureel zuiverste oplossing
Een eigen domein registreren en alleen het Auth-verzenddomein bij een mailprovider verifiëren blijft de meest betrouwbare en professionele route. De DNS-host hoeft niet Cloudflare te zijn. Dit brengt wel jaarlijkse domeinkosten en DNS-beheer met zich mee.

### Wat is wel en niet gecontroleerd?
- Wel gecontroleerd: de gekoppelde Cloudflare-account heeft geen zones en Email Sending accepteert op het huidige accountniveau alleen geverifieerde ontvangers.
- Wel gecontroleerd: de Supabase-organisatie is Free en het project is aangemaakt op 16 november 2026.
- De eigenaar heeft bevestigd geen eigen domein te beheren.
- In de repository staat geen SMTP-configuratie of lokale `send-email`-Edge Function.
- De actuele hosted SMTP- en Auth Hook-instellingen van het Supabase-project konden niet via de beschikbare Supabase-projectkoppeling worden uitgelezen. Een bestaande externe SMTP-configuratie of externe Auth Hook is dus niet uitgesloten; controleer dat in het Supabase-dashboard voordat je iets vervangt.
- Er zijn geen accounts, providers, SMTP-credentials, DNS-records, secrets of productie-instellingen aangemaakt of aangepast.

### Volgende stap
Eerst vaststellen of de eigenaar een werk-/schooladres beschikbaar heeft dat uitdrukkelijk voor BioScope gebruikt mag worden en of de organisatie SMTP-verzending toestaat. Zonder die toestemming gebruiken we geen institutionele mailbox. Als dat niet kan, is een eigen domein registreren de zuiverste vervolgstap. Pas daarna kiezen en configureren we een provider.

De providerkeuze is nog niet bevestigd. Deze handleiding autoriseert geen accountregistratie, betaling of configuratiewijziging.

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
