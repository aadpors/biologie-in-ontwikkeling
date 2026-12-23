# Supabase Auth — instellingen voor de centrale docentomgeving

**Laatst bijgewerkt:** 24 december 2026 (EU.org-aanvraag ingediend; DNS-zone en Mailjet-route voorbereid)  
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

## 1A. Gratis domeinroute via EU.org — website en e-mail-DNS samen

### Conclusie
Een gratis domeinnaam kan voor BioScope mogelijk zowel de publieke website als de basis voor e-mailauthenticatie leveren. De meest passende aanvraag is waarschijnlijk:

```
bioscope.edu.eu.org
```

EU.org vermeldt `EDU.eu.org` expliciet als open subdomein voor educatieve sites. De aanvraag is gratis, maar niet automatisch: een medewerker controleert elke aanvraag handmatig. EU.org noemt enkele dagen als gebruikelijke orde van grootte, zonder garantie.

De kortere naam `bioscope.eu.org` is technisch ook denkbaar, maar dat is een directe registratie onder EU.org. EU.org raadt die route af als een bestaande open subdomeincategorie past, en hanteert daarvoor extra voorwaarden. Rechtstreekse registraties krijgen alleen NS-delegatie; alle andere records moeten in een apart beheerde DNS-zone worden geplaatst. De EDU-route past inhoudelijk beter bij BioScope.

Officiële bronnen:
- [EU.org — open domeinen](https://nic.eu.org/opendomains.html)
- [EU.org — registratieprocedure](https://nic.eu.org/register.html)
- [EU.org — algemene policy](https://nic.eu.org/policy.html)
- [EU.org — voorwaarden voor directe registraties](https://nic.eu.org/top-policy.html)

EU.org is een onafhankelijke dienst en heeft geen relatie met de Europese Unie. De registratie geeft een gratis gedelegeerd subdomein, geen betaald top-level domein dat je bij een commerciële registrar bezit. EU.org heeft bovendien beperkte ondersteuning. De policy is vooral gericht op individuen en non-profitorganisaties; kleine commerciële sites worden alleen als laatste redmiddel geaccepteerd. De BioScope-aanvraag moet daarom eerlijk als gratis educatief project worden omschreven zolang dat klopt.

### DNS-hosting is nodig
EU.org verzorgt de delegatie van de naamservers; het is geen websitehost en geen SMTP-provider. Voor `bioscope.edu.eu.org` moet eerst een DNS-zone bij een DNS-host worden aangemaakt. Die host geeft de NS-records die bij de EU.org-aanvraag moeten worden opgegeven.

Een mogelijke gratis DNS-host is [deSEC](https://desec.io/). deSEC ondersteunt DNS-records zoals A, TXT, CNAME en MX en biedt gratis DNS-hosting. Er is wel een extra technische voorwaarde: deSEC verlangt DNSSEC en bij een gedelegeerd subdomein moeten de bovenliggende zone NS- én DS-records kunnen publiceren. Er bestaat een beschreven werkwijze voor EU.org, maar de exacte NS/DS-invoer moet tijdens de aanvraag worden gecontroleerd. Zonder een werkende DNSSEC-delegatie moet een andere geschikte DNS-host worden gekozen.

Bronnen:
- [deSEC FAQ — DNSSEC en gedelegeerde subdomeinen](https://desec.io/faq/)
- [deSEC-community — EU.org met DNSSEC](https://talk.desec.io/t/using-desec-with-eu-org-domain-and-dnssec-solution/635)

### Website op GitHub Pages
GitHub Pages ondersteunt een custom domain ook met GitHub Free voor een openbaar repository. Zodra `bioscope.edu.eu.org` is toegekend en de DNS-zone actief is:
1. Verifieer de domeinnaam in de GitHub-accountinstellingen voor Pages (TXT-record).
2. Stel in repository `aadpors/biologie-in-ontwikkeling` onder **Settings → Pages → Custom domain** `bioscope.edu.eu.org` in.
3. Plaats aan de zone-apex de vier GitHub Pages A-records:
   `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`.
4. Schakel **Enforce HTTPS** in zodra GitHub het certificaat heeft uitgegeven.

Omdat het gedelegeerde DNS-domein zelf de zone-apex is, gebruiken we A-records en geen CNAME op diezelfde apex. Een CNAME kan niet naast de NS/SOA-records van de zone bestaan.

Officiële documentatie:
- [GitHub Pages — custom domain instellen](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)
- [GitHub Pages — domeinverificatie](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages)

**Wat bezoekers zien:** de adresbalk toont dan `https://bioscope.edu.eu.org/` in plaats van de GitHub Pages-URL. Dat haalt de zichtbare GitHub-hostnaam uit de normale website-ervaring. Het maakt de GitHub-repository of broncode niet privé; bezoekers kunnen de projectrepository nog steeds via GitHub vinden. Het domein is dus branding, geen afscherming van de broncode.

### E-mailverzending met hetzelfde DNS-domein
Dezelfde beheerde DNS-zone kan ook de verificatierecords voor een SMTP-provider bevatten:
- Brevo-verificatiecode (TXT);
- DKIM (TXT of CNAME, afhankelijk van wat Brevo uitgeeft);
- DMARC (TXT);
- eventuele SPF-records die de gekozen provider voorschrijft.

Daarmee kan BioScope proberen te verzenden vanaf bijvoorbeeld `noreply@bioscope.edu.eu.org`. Supabase kan op het Free-plan een eigen SMTP-server gebruiken; een Supabase-upgrade is daarvoor niet nodig.

**Belangrijke onzekerheid:** Brevo verlangt dat je de verzenddomeinnaam bezit en beheert. Met een EU.org-subdomein krijg je DNS-delegatie en kun je de vereiste records technisch beheren, maar vóórdat we op deze route vertrouwen moeten we bevestigen dat Brevo deze gratis gedelegeerde naam als voldoende domeincontrole accepteert. De DNS-verificatie kan slagen, maar dat is niet vooraf gegarandeerd. Als Brevo weigert, testen we een andere SMTP-provider die een gedelegeerd subdomein accepteert.

#### Actuele vergelijking van gratis SMTP-opties (24 december 2026)

**Mailjet Free is op dit moment de eerste kandidaat om te testen.**
- Maximaal 6.000 e-mails per maand en 200 per dag.
- SMTP Relay en API zijn inbegrepen; het gratis account vereist volgens Mailjet geen creditcard.
- Een volledige verzenddomeinnaam kan worden gevalideerd via een DNS-TXT-record. Na domeinvalidatie worden nieuwe afzenderadressen onder dat domein automatisch geverifieerd. Vervolgens moeten SPF en DKIM worden ingesteld.
- Mailjet ondersteunt verzending voor transactionele berichten zoals accountmeldingen en wachtwoord-/aanmeldlinks.
- Mailjet meldt dat klantgegevens worden opgeslagen in datacenters in Frankfurt (Duitsland) en Saint-Ghislain (België). Een Data Processing Agreement (DPA) is beschikbaar; die moet vóór productiegebruik worden opgevraagd en beoordeeld.
- De domeinvalidatie gebeurt via DNS. De EU.org-delegatie en het actieve BioScope-webadres zijn nog niet beschikbaar; de daadwerkelijke validatie stellen we daarom uit tot na de goedkeuring van EU.org.
- Het Mailjet-logo verschijnt volgens de documentatie alleen in templates die zijn gemaakt met de Email Editor of Subscription Form Builder. BioScope gebruikt Supabase-e-mailtemplates via SMTP Relay; we gebruiken de Mailjet-editor niet.
- Het gratis plan heeft wel een limiet van 200 berichten per dag. Bij pieken boven de limiet kunnen berichten in de wachtrij komen. Dit moet in de praktijk worden gemonitord.
- **Privacy-instelling gecontroleerd door de eigenaar (24 december 2026):** in Account settings → Account tracking settings zijn de trackingopties uitgeschakeld. Premium-opties blijven op hun standaardinstelling uit; hiervoor wordt niet geüpgraded. Dit is voldoende voor de huidige Free-configuratie; er hoeft geen betaalde API-key-trackingfunctie te worden geactiveerd of aangepast. Zo voorkomt BioScope onnodige tracking van ontvangers en het herschrijven van eenmalige Supabase-aanmeldlinks.

**Andere kandidaten**
- **Brevo Free:** maximaal 300 verzonden e-mails per dag; transactionele e-mail is inbegrepen. Alle e-mails op het gratis plan bevatten echter de zichtbare “Sent with Brevo”-vermelding. Brevo zegt daarnaast dat je het verzenddomein zelf of via je bedrijf moet bezitten en beheren; acceptatie van een gedelegeerd EU.org-subdomein is dus onzeker.
- **SMTP2GO Free:** 1.000 e-mails per maand en maximaal 200 per dag. Zonder geverifieerd verzenddomein geldt 25 e-mails per uur; domeinverificatie heft die uurbeperking op. Aanmelden vereist een werkadres of een adres op een eigen domein. Domeinvalidatie gebruikt CNAME-records.

**Besluit en productiegrens**
- Mailjet is uitsluitend de eerste kandidaat voor een verificatietest, nog geen definitieve providerkeuze.
- Eerst moet EU.org de domeinnaam goedkeuren. Daarna testen we of Mailjet `bioscope.edu.eu.org` als door de gebruiker beheerde DNS-zone accepteert. We kunnen het domein bij Mailjet alvast toevoegen om het verificatie-TXT-record op te vragen; pas na de EU.org-delegatie kan Mailjet de publieke DNS-verificatie afronden.
- Vóór productiegebruik: DPA opvragen/beoordelen, afzender- en DNS-authenticatie testen, SPF/DKIM/DMARC controleren, Supabase-custom-SMTP instellen en magic-linkflows testen.
- De gebruiker heeft het Mailjet-domein `bioscope.edu.eu.org` toegevoegd en het door Mailjet opgegeven ownership TXT-record opgeslagen bij deSEC:
  - Host/subname: `mailjet._bb511333`
  - Waarde: `bb511333db511ee5320a1871a3a86cec`
  - Volledige naam: `mailjet._bb511333.bioscope.edu.eu.org`
- De Mailjet-verificatie is nog niet uitgevoerd, omdat EU.org de zone nog niet publiek heeft gedelegeerd. Na domeingoedkeuring controleren we het ownership-token en halen we de afzonderlijke SPF- en DKIM-records uit Mailjet op.
- Er is nog geen SMTP-credential of Supabase-instelling gewijzigd.

Bronnen:
- [Mailjet — volledige verzenddomein valideren](https://documentation.mailjet.com/hc/en-us/articles/360042561594-How-to-validate-an-entire-sending-domain)
- [Mailjet — SPF en DKIM instellen](https://documentation.mailjet.com/hc/en-us/articles/360049641733-Authenticating-Domains-with-SPF-and-DKIM-A-Complete-Guide)
- [Supabase — custom SMTP](https://supabase.com/docs/guides/auth/auth-smtp)
- [Mailjet — Free-planlimieten](https://documentation.mailjet.com/hc/en-us/articles/19154256993051-Understanding-Mailjet-Free-Plan-Limits)
- [Mailjet — domeinvalidering via DNS](https://documentation.mailjet.com/hc/en-us/articles/360042561594-How-to-validate-an-entire-sending-domain)
- [Mailjet — SMTP Relay-configuratie](https://dev.mailjet.com/docs/smtp-relay/configuration)
- [Mailjet — privacy en DPA](https://documentation.mailjet.com/hc/en-us/articles/360042749974-How-does-Mailjet-protect-my-personal-data)
- [Mailjet — datacenters en privacy](https://www.mailjet.com/legal/security-privacy/)
- [Mailjet — plaats van Mailjet-logo](https://documentation.mailjet.com/hc/en-us/articles/360043179813-Can-I-remove-the-Mailjet-logo-from-my-campaign-footer)\n- [Mailjet — tracking uitschakelen voor opens en clicks](https://documentation.mailjet.com/hc/en-us/articles/51109335532571-Email-Tracking-Pixels-and-Consent-CNIL-and-Garante-Guidance)
- [Brevo — Free-planlimieten](https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan)
- [Brevo — domeinauthenticatie](https://help.brevo.com/hc/en-us/articles/12163873383186-Authenticate-your-domain-with-Brevo-Brevo-code-DKIM-DMARC)
- [SMTP2GO — Free-planlimieten](https://support.smtp2go.com/hc/en-gb/articles/223087947-Free-Plan)
- [SMTP2GO — registratievoorwaarden](https://support.smtp2go.com/hc/en-gb/articles/12747932085145-Quick-Start-Guide)


### Wat hiermee niet automatisch verandert
- De publieke website kan een BioScope-URL krijgen en de e-mail kan een BioScope-afzender gebruiken.
- De magic-link-URL zelf verwijst zonder aanvullend betaalde Supabase Custom Domain nog naar het Supabase Auth-endpoint op `<project-ref>.supabase.co`; de `redirect_to` brengt de docent daarna terug naar BioScope.
- Een branded Supabase Auth/API-hostnaam is een afzonderlijke betaalde Supabase Custom Domain-add-on (ongeveer $10 per maand per project) en is niet nodig om GitHub uit de adresbalk van de website te halen. We voegen die kosten niet toe zonder aparte afweging.

Bron: [Supabase — custom domains en prijs](https://supabase.com/docs/guides/platform/manage-your-usage/custom-domains).

### Volgorde van uitvoering
1. Eerst een DNS-host kiezen en een zone voor `bioscope.edu.eu.org` klaarzetten; de NS/DS-gegevens verkrijgen.
2. De gratis naam aanvragen bij EU.org onder de open categorie `EDU.eu.org`. De aanvraag moet nog door EU.org worden goedgekeurd.
3. Na toekenning DNSSEC/delegatie controleren en GitHub Pages A/TXT-records toevoegen.
4. Custom domain eerst verifiëren bij GitHub, daarna op repository Pages instellen en HTTPS testen.
5. De Supabase Site URL en redirect-allowlist aanpassen naar de BioScope-URL; de oude GitHub Pages-URL tijdelijk als toegestane redirect behouden tijdens de overgang.
6. Een SMTP-provider vragen/verifiëren of `bioscope.edu.eu.org` als verzenddomein wordt geaccepteerd; daarna pas SMTP en e-mailtemplates instellen.
7. Testen van magic link naar bestaand account, nieuwe registratie, sessieherstel, rapportage-redirects, SPF/DKIM/DMARC en bezorging bij verschillende mailboxproviders.

### Status en grenzen (24 december 2026)
- De gebruiker heeft een deSEC-account aangemaakt en de DNS-zone `bioscope.edu.eu.org` toegevoegd.
- Nameservers bij EU.org opgegeven: `ns1.desec.io` en `ns2.desec.org`. EU.org heeft de aanvraag opgeslagen als `20261224000209-arf-11498`; de status is nog `for validation`. De domeinnaam is dus nog niet toegekend of publiek gedelegeerd.
- Bij deSEC zijn de volgende records voorbereid:
  - TXT voor GitHub-verificatie: host `_github-pages-challenge-aadpors`, waarde `adab6aa686b486ddd91eccba3d2fc9`.
  - A op de zone-apex: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`.
  - AAAA op de zone-apex: `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153`.
  - CNAME voor `www`: `aadpors.github.io.`.
- deSEC geeft dit DS-record op: `34788 13 2 9b2f88ca4d8ddf5b345af3ee525774a1014be13e31532b929651f941096d804e`. Het DS-record is nog niet bij EU.org gepubliceerd; dit moet na goedkeuring en via de juiste EU.org DNSSEC-beheerroute gebeuren.
- Omdat EU.org de zone nog niet delegeert, zijn de DNS-records nog niet publiek actief. GitHub-verificatie kan daarom nog niet slagen.
- Een read-only controle van de huidige `main`-branch vond in `index.html`, `toetsen.html`, `bibliotheek.html`, `examenoefenen.html`, `gedeelde-oefenset.html` en `oefenset-rapportage.html` geen hardgecodeerde `/biologie-in-ontwikkeling/`-paden of `aadpors.github.io`-URL's. Dit is een gerichte controle van de belangrijkste pagina's, geen volledige repository-audit.
- Er is nog geen SMTP-provider gekozen of account aangemaakt. Brevo Free en SMTP2GO Free zijn vergeleken; de acceptatie van het EU.org-subdomein als verzenddomein moet na delegatie worden getest.
- Geen GitHub Pages custom domain, Supabase Site URL, redirect-allowlist, Auth-instelling, SMTP-credential of productieconfiguratie gewijzigd.
- PR #158 en de docentlogin blijven op de feature-branch; niets is naar `main` of productie gepubliceerd.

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
