# Handover — centrale docentomgeving en privacyverklaring

**Laatst bijgewerkt:** 23 december 2026, 22:37 uur  
**Werkbranch:** feature/docentomgeving-auth-privacy  
**Basis:** main  
**Status per 23 december 2026:** stappen 1 tot en met 4 zijn gebouwd op de feature-branch. De roltrigger uit stap 2 staat in productie. De volledige CI-runs #5415, #5416 en #5419 zijn succesvol afgerond voor alle zeven actieve jobs. CI-run #5425 op de toenmalige branch-head `bef8ad8bf2cd3ea3908f5225b2c63d2fdf9eca96` is inmiddels volledig geslaagd. De nieuwe stemmigratie en frontendwijzigingen zijn niet naar `main` gemerged of live gepubliceerd.

## Doel

BioScope krijgt één centrale docentomgeving met:
- een openbare landingspagina die uitlegt wat de docentomgeving biedt;
- inloggen met e-mailadres en een eenmalige magic link;
- account aanmaken;
- één blijvende sessie per browser/apparaat, gedeeld door alle docentpagina's;
- centrale rolcontrole voor alle docentfunctionaliteit;
- stemmen op publicaties die aan het docentaccount zijn gekoppeld en daardoor tussen apparaten synchroniseren;
- een openbare, begrijpelijke privacyverklaring en waar nodig een aparte korte uitleg voor leerlingen.

De openbare startpagina en de leerlingomgeving blijven zonder docentlogin toegankelijk. De beheeromgeving blijft afzonderlijk afgeschermd voor admin.

## Stap 1 — bestaande situatie geïnventariseerd

### Pagina's en auth

- toetsen.html: docentlogin via Supabase Auth signInWithOtp, met shouldCreateUser=false; de pagina accepteert app_metadata.role met waarde teacher of admin. De Supabase-client heeft persistSession=true, autoRefreshToken=true en detectSessionInUrl=true.
- oefenset-rapportage.html: eigen aanmeldformulier, maar dezelfde Supabase-authenticatie en dezelfde rollen teacher/admin.
- bibliotheek.html: nog publiek toegankelijk. De stemfunctie maakt via signInAnonymously() anonieme Supabase-sessies aan. De stemtotalen komen uit publication_feedback_totals().
- beheer/index.html: afzonderlijke controle op de serverbeheerde rol admin; dit blijft een beheerfunctie en wordt niet opengesteld voor gewone docentaccounts.
- examenoefenen.html: publieke leerlingomgeving met eigen leerlingauthenticatie en eigen Supabase-storage key. Deze leerlinglogin mag niet worden verward met de docentlogin.
- De repository bevat nog geen openbare privacyverklaring.

### Rollen en beveiliging

- De databaserolcontrole leest app_metadata.role; user_metadata of browserinput mag nooit als autorisatiebron worden gebruikt.
- Oefenset-RLS en de rapportagefuncties controleren het eigenaarschap van de docent. Deze server-/databasecontroles moeten behouden blijven.
- Nieuwe docentaccounts mogen niet door clientcode zelf de rol teacher kunnen toekennen.
- Besluit van de eigenaar: elke nieuwe, permanente e-mailregistratie wordt automatisch docent. Een leerling die zich als docent registreert, wordt geaccepteerd; de docentrol geeft geen toegang tot beheerfuncties, andere docentenaccounts of andermans oefensets.
- De server-side roltoekenning is geïmplementeerd in migratie 20261223202448_auto_assign_teacher_role. De trigger slaat anonieme gebruikers, accounts met bioscope_account_type=learner, het synthetische learners.bioscope.invalid-domein en bestaande admin-/teacherrollen over.
- De trigger is in productie toegepast. Tijdelijke databasetests voor e-maildocent, anoniem, leerling en admin zijn geslaagd; testaccounts zijn verwijderd. De functie is niet rechtstreeks uitvoerbaar door anon, authenticated of service_role.
- De frontend gebruikt op dit moment nog shouldCreateUser=false; gebruikers kunnen zich dus nog niet via de website registreren. De volgende stap is de docentlandingspagina met afzonderlijke knoppen voor inloggen en account aanmaken (shouldCreateUser=true bij registratie).
- Een geverifieerde magic link is eenmalig. De docent bewaart het e-mailadres waarmee het account is aangemaakt, niet een oude link.
- Bij persistSession=true bewaart Supabase de sessie in localStorage. Op hetzelfde browserprofiel blijft de docent ingelogd, ook na opnieuw openen; een nieuw apparaat heeft een nieuwe magic link nodig.

### Publicatiestemmen

- publication_feedback bevat per account, publicatie en doelgroep de stem en tijdstempels.
- De huidige RLS-policies en aggregate RPC zijn expliciet beperkt tot anonieme Auth-gebruikers.
- De bestaande anonieme rijen zijn niet betrouwbaar aan een nieuw docentaccount te koppelen. Behoud de bestaande data. Ontwerp de migratie zo dat oude gezamenlijke totalen niet ongemerkt verdwijnen en nieuwe docentstemmen over apparaten heen terugkomen.
- Voer geen migratie uit die anonieme stemmen verwijdert of ze aan willekeurige docenten toewijst.

### Privacydata

De volledige feitelijke inventaris staat in privacyverklaring-inventarisatie.md. Belangrijke categorieën:
- docent e-mailadres, Auth-ID, rol en persistente sessie;
- leerlingcode (door BioScope gegenereerd), pincode-authenticatie, antwoorden, zelfbeoordelingen en voortgang;
- in gedeelde oefensets: antwoorden en eerste pogingen, punten, voortgang en pseudonieme leerlingcode;
- publicatiestemmen;
- generieke gebruiksevents zonder account-, IP-, sessie- of apparaat-ID in de eigen eventtabel;
- tijdelijke lokale browseropslag;
- HMAC-gehashte IP-/logincombinaties voor misbruikbeperking;
- beperkte beheer-/exameninvoerloggegevens;
- voorbereid AI-gebruik alleen als metadata; de BioScope AI-Worker is nog niet uitgerold.

## Ontwerpafspraken voor de volgende stappen

1. **Eén gedeelde Supabase-clientconfiguratie en auth-helper.** Alle docentpagina's moeten dezelfde projectconfiguratie gebruiken, dezelfde persistente sessie herkennen en dezelfde teacher/admin rolcontrole toepassen. Houd de SDK-versie consistent en gepind.
2. **Centrale docentlandingspagina.** Beschrijf oefensets, leerlingrapportage, bibliotheek/publicaties en docentvoorkeuren. Toon opties om in te loggen en een account aan te maken. Bewaar na login de beoogde bestemming zodat een docent terugkeert naar de opgevraagde pagina.
3. **Toegang per paginatype.** De bibliotheekinhoud blijft openbaar leesbaar; stemmen op publicaties zijn alleen beschikbaar voor ingelogde docent-/beheeraccounts. Oefensetbouwer en rapportage vereisen de centrale docentaanmelding. Leerlingpagina's blijven publiek/leerlinggericht; beheer- en AI-bronreview blijven admin-only.
4. **Accountaanmaak.** Besluit is genomen: iedere nieuwe permanente e-mailregistratie wordt automatisch teacher. De database-trigger is al toegepast; bouw nu de registratie-interface met Supabase magic link en shouldCreateUser=true. Geef nooit vanuit browsercode app_metadata.role uit.
5. **Stemmen migreren.** Op de feature-branch is de nieuwe stemarchitectuur uitgewerkt: nieuwe stemmen zijn gekoppeld aan de Auth-ID van de docent; RLS laat alleen eigen docentstemmen lezen, toevoegen, wijzigen en intrekken. De bestaande vijf anonieme stemmen blijven ongewijzigd in de tabel en blijven meetellen in uitsluitend geaggregeerde totalen. Geen verlies of automatische identiteitstoewijzing. De migratie is nog niet op productie toegepast.
6. **E-mailtemplate.** Leg expliciet uit: de link is eenmalig; bewaar het e-mailadres waarmee het account is aangemaakt; op een nieuw apparaat vraag je via de docentomgeving een nieuwe link aan; een reeds ingelogde browser onthoudt de sessie. De exacte Supabase Auth e-mailtemplate moet in het Dashboard worden gecontroleerd/aangepast.
7. **Privacyverklaring.** Maak pas een publieke pagina nadat de verwerkingsverantwoordelijke, contactgegevens, rechtsgronden, bewaartermijnen, verwerkers/subverwerkers, doorgiften en procedure voor privacyverzoeken zijn vastgesteld. Link de verklaring vanaf docentlogin, landingspagina, bibliotheek en leerlingomgeving. Schrijf ook een korte, begrijpelijke leerlinguitleg.
8. **Tests.** Test loginlink op dezelfde en nieuwe browser, meerdere apparaten, refresh en sessievernieuwing, logout, rolweigering, directe URL-toegang, stem lezen/wijzigen/verwijderen, behoud van oude stemtotalen, leerlinglogin en rapportage-isolatie. Test alle bestaande browser- en Supabase/RLS-tests.

## Openstaande besluiten / informatie

- Wie is formeel verwerkingsverantwoordelijke voor BioScope: een zelfstandige BioScope-aanbieder of Calvijn College / een andere rechtspersoon?
- Wat is het formele privacycontactadres en postadres? Is er een FG/privacyfunctionaris?
- Bestaande, oudere Auth-accounts zonder teacher/adminrol worden niet automatisch gepromoveerd; identificeer en beoordeel zo'n account alleen wanneer de eigenaar daar aanleiding toe geeft.
- Welke bewaartermijnen zijn passend en worden technisch uitgevoerd?
- Historische stemmen: besluit genomen — de vijf bestaande anonieme stemmen blijven als historische records bestaan en tellen mee in de aggregate totals; ze worden niet aan individuele docentaccounts gekoppeld.
- Welke afspraken en subverwerkers gelden voor GitHub en Supabase?

## Wijzigingen in stap 1 en 2

- Nieuw: docs/privacyverklaring-inventarisatie.md.
- Nieuw: dit handoverdocument.
- Nieuw: supabase/migrations/20261223202448_auto_assign_teacher_role.sql.
- Productiemigratie toegepast en geregistreerd als 20261223202448 (auto_assign_teacher_role).
- Tijdelijke SQL-smoketest: nieuwe e-mailaccount krijgt teacher; anonieme sessie krijgt geen rol; gemarkeerde leerlingaccount krijgt geen rol; bestaande adminrol blijft behouden. Alle vier testaccounts zijn in de test verwijderd.
- Directe EXECUTE-rechten op de triggerfunctie gecontroleerd: anon, authenticated en service_role hebben geen EXECUTE.
- Geen bestaande accounts, rollen, stemmen, oefensets of leerlinggegevens gemigreerd of gewijzigd. Geen frontend gewijzigd; accountregistratie is nog niet bereikbaar via de website.
- Security Advisor vertoonde geen nieuwe melding voor deze private triggerfunctie. De al bestaande meldingen over oefenset-RPC's, RLS/no-policy in private tabellen en auth-instellingen zijn niet aangepast.


## Stap 3 — centrale docentlandingspagina en registratie-interface (23 december 2026)

### Gebouwd op de feature-branch
- Nieuwe pagina: `docentomgeving.html`.
- De startpagina verwijst met de kaart **Ik ben docent** naar deze centrale landingspagina (de bestaande openbare bibliotheek wordt in deze stap nog niet afgeschermd).
- De pagina beschrijft wetenschap volgen, onderwijs verbinden, oefensets samenstellen en leerlingvoortgang bekijken.
- De bezoeker kan kiezen tussen **Inloggen** en **Account aanmaken**; beide gebruiken e-mail en een magic link, zonder wachtwoord.
- Inloggen gebruikt `signInWithOtp` met `shouldCreateUser: false`; accountaanmaak gebruikt dezelfde methode met `shouldCreateUser: true`. De server-side trigger uit stap 2 kent bij een nieuwe permanente e-mailregistratie de rol `teacher` toe. De browser stelt geen rol of `app_metadata` in.
- De callback keert terug naar `docentomgeving.html`. Na openen wordt de bestaande Supabase-sessie opgehaald en met `getUser()` door Auth gecontroleerd; alleen `app_metadata.role = teacher|admin` toont de ingelogde omgeving.
- Bij een bestaande sessie verschijnt **Welkom terug** en worden de docentfuncties getoond. Uitloggen beëindigt de sessie op het huidige apparaat.
- De pagina vermeldt dat de link eenmalig is, dat het e-mailadres de vaste aanmeldidentiteit is en dat een bekende browser de sessie bewaart.
- De pagina gebruikt dezelfde Supabase-projectconfiguratie en de standaard auth-storage key als de bestaande docentpagina's. Daardoor kan een bestaande geldige sessie worden herkend zonder tweede inlogsysteem.
- `scripts/validate-site.mjs` controleert nu de nieuwe pagina en de centrale auth-eigenschappen. De homepagebrowserproef controleert accountaanmaak, login, sessieherkenning en uitloggen met een gemockte Auth-client; er worden geen echte testaccounts aangemaakt.

### Afbakening en resterende werkzaamheden
- Deze stap voegt de centrale toegangspagina toe, maar schakelt de bestaande eigen loginpanelen van `toetsen.html` en `oefenset-rapportage.html` nog niet uit. Ook `bibliotheek.html` is nog niet docent-only. Dat volgt in de volgende stap, pagina voor pagina, met behoud van bestaande RLS-controles.
- De e-mailtemplates in het Supabase-dashboard zijn niet aangepast. Nieuwe, niet-bevestigde e-mailaccounts kunnen afhankelijk van de projectinstelling de template **Confirm sign up** ontvangen; bestaande accounts krijgen de template **Magic link or OTP**. Beide templates moeten later dezelfde heldere uitleg bevatten over eenmalig gebruik, het bewaren van het e-mailadres en het opnieuw aanvragen op een ander apparaat.
- Controleer vóór livegang of `docentomgeving.html` op de Supabase Auth URL allowlist staat. De huidige flow gebruikt `emailRedirectTo` naar dezelfde pagina.
- De pagina en tests staan uitsluitend op `feature/docentomgeving-auth-privacy`. Er is nog niets gemerged naar `main`, niets live gepubliceerd en geen productie-Supabase-instelling of account aangepast.

### Implementatiebestanden
- Nieuw: `docentomgeving.html`.
- Gewijzigd: `scripts/validate-site.mjs`, `tests/homepage-browser-test.cjs`.


## Stap 4 — centrale sessie voor docentgereedschap en accountgebonden publicatiestemmen (23 december 2026)

### Centrale aanmelding op bestaande docentpagina's
- `toetsen.html?docent=1` gebruikt geen eigen e-mailformulier of `signInWithOtp` meer. Zonder geldige sessie of docentrol verwijst deze route naar `docentomgeving.html` met `next=toetsen.html?docent=1`. Een bestaande geldige docent-/beheersessie geeft direct toegang tot de bouwer.
- De oude route `toetsen.html` zonder docentparameter blijft de leerlingroute naar de gedeelde-oefensetcode-invoer; gedeelde oefencodes blijven doorsturen naar de leerlingoefenmodule.
- `oefenset-rapportage.html?id=...` controleert de bestaande sessie met `getSession()` en `getUser()`. Zonder docent-/beheerrol wordt de docent naar de centrale ingang gestuurd met behoud van het rapportage-ID. De rapportage-RPC en eigenaarscontrole blijven ongewijzigd actief.
- De centrale docentpagina valideert return-bestemmingen op een exacte toegestane bestandspadnaam. Een externe URL of een ander pad wordt niet als terugkeerbestemming geaccepteerd.

### Openbare bibliotheek en publicatiestemmen
- `bibliotheek.html` blijft publiek toegankelijk; wetenschap, didactiek, publicaties en filters zijn zonder docentlogin leesbaar.
- De bibliotheek maakt niet langer automatisch een anoniem Supabase Auth-account aan voor stemmen. Een bezoeker zonder docentrol ziet een verwijzing naar de centrale docentlogin en kan geen stem uitbrengen.
- Oude anonieme Supabase-sessies die door de eerdere bibliotheekversie in dezelfde browseropslag zijn achtergelaten, worden bij een bezoek aan bibliotheek of centrale docentpagina uitgelogd. Dit verwijdert geen Auth-account of historische stemrij; alleen de lokale sessie wordt beëindigd. Een permanent leerlingaccount wordt niet automatisch uitgelogd of omgezet.
- Een geverifieerd account met serverbeheerde `app_metadata.role = teacher|admin` kan een stem per publicatie en doelgroep vastleggen. De stem wordt aan de Auth-ID gekoppeld en synchroniseert daardoor tussen apparaten waarop met hetzelfde account is ingelogd.
- De frontend gebruikt dezelfde persistente Supabase-sessie en SDK-versie als de centrale docentomgeving. Een leerlingaccount of anonieme sessie krijgt geen stemrechten.
- Gezamenlijke totalen blijven beschikbaar in de openbare bibliotheek. De RPC geeft uitsluitend aantallen per publicatie en doelgroep terug; geen individuele gebruikers-ID's of stemrijen.
- De actuele productie-inventaris vóór deze migratie bevatte vijf stemmen, alle van anonieme sessies. Geen van deze rijen is verwijderd of aan een docentaccount toegewezen.

### Nieuwe database-migratie — nog niet uitgevoerd op productie
- Nieuw: `supabase/migrations/20261223213000_publication_feedback_teacher_votes.sql`.
- De migratie vervangt de bestaande anonymous-only RLS-policies door eigen-stem policies voor niet-anonieme accounts met `app_metadata.role = teacher|admin`.
- De private aggregate-helper telt historische en nieuwe stemmen samen, maar retourneert alleen totalen. De publieke wrapper blijft SECURITY INVOKER.
- De tabel houdt RLS aan; de migratie geeft geen publieke toegang tot individuele stemrijen.
- Productie-Supabase is alleen-lezen onderzocht. De migratie is niet toegepast; bestaande rijen, Auth-accounts, rollen en stemtotalen zijn niet gewijzigd.

### Tests toegevoegd / uitgebreid
- `scripts/validate-site.mjs`: controleert centrale authenticatie op bouwer en rapportage, ontbreken van anonieme bibliotheeksessies en aanwezigheid van de docent-RLS-migratie.
- `tests/homepage-browser-test.cjs`: controleert dat de bibliotheek publiek leesbaar blijft, bezoekers zonder docentrol niet kunnen stemmen en een docentstem aan de juiste Auth-ID wordt gekoppeld.
- `tests/practice-sets-browser-test.cjs`: controleert centrale doorsturing vanaf bouwer en rapportage, behoud van de oorspronkelijke bestemming en weigering van een leerlingaccount.
- Nieuw: `tests/publication-feedback-supabase-e2e.mjs`: lokale Supabase-integratietest voor automatische docentrol, leerlinguitsluiting, eigen stemrechten, openbare aggregate totals en bescherming van individuele stemrijen.
- `.github/workflows/validate-site.yml`: voert de nieuwe stem/RLS-integratietest uit in de geïsoleerde lokale Supabase-job.

### Publicatie- en productiegrens
- Alle stap-4-wijzigingen staan op `feature/docentomgeving-auth-privacy` en vallen binnen draft-PR [#158](https://github.com/aadpors/biologie-in-ontwikkeling/pull/158).
- Niet samengevoegd naar `main`; niet gepubliceerd op GitHub Pages.
- De nieuwe stemmigratie is niet op productie toegepast. De productieomgeving gebruikt dus nog de oude anonieme stempolicies totdat de feature na review afzonderlijk wordt vrijgegeven.
- Geen productieaccounts, rollen, oefensets, leerlinggegevens of historische stemmen gewijzigd.

### Nog te valideren
- CI-run #5415 (`51439109328`, commit `089ae4cdfb72ad9cff8c01ffeba1f41eb2eed847`): volledig geslaagd. Alle zeven actieve jobs zijn succesvol afgerond: `changes`, `admin-browser`, `validate`, `homepage-browser`, `learner-account-browser`, `practice-browser` en `learner-supabase-local`. De vijf conditionele jobs zijn overgeslagen omdat ze niet van toepassing waren.
- De actuele `homepage-browser`-job bevat de regressietests voor de neutrale loginfout bij zowel een onbekend e-mailadres als een rate-limitfout. De lokale Supabase-job heeft de nieuwe test voor docentrollen, eigen stemmen, leerlinguitsluiting en openbare aggregate totals succesvol uitgevoerd.
- Eerdere tussentijdse runs #5413 en #5414 zijn tijdens opvolgende branchupdates geannuleerd en tellen niet mee als eindvalidatie.
- Controleer de Supabase Auth URL allowlist en de beide e-mailtemplates (**Confirm sign up** en **Magic link or OTP**) vóór een uiteindelijke livegang.
- Een echte productie-smoketest met een bestaand of expliciet aangemaakt docentaccount pas na afzonderlijke vrijgavebeslissing; tijdens deze stap is geen account gebruikt of aangemaakt.


## Nacontrole — account-enumeratie en CI-status (23 december 2026)

### Beveiligingsverbetering op de feature-branch
- Bij een mislukte login via de centrale docentpagina kon een specifieke Auth-fout (`User not found`, `Email not found` of een e-mailrate-limit) accountbestaan verraden. Alle mislukte Auth-aanvragen krijgen nu dezelfde generieke melding; er is geen aparte account- of rate-limitmelding.
- De normale succesmelding voor login blijft bewust neutraal: alleen wanneer er een account bij het e-mailadres hoort, wordt een eenmalige aanmeldlink bezorgd.
- `tests/homepage-browser-test.cjs` simuleert zowel een `User not found`-fout als `over_email_send_rate_limit` en controleert dat beide exact dezelfde algemene melding opleveren.
- Gewijzigd: `docentomgeving.html` en `tests/homepage-browser-test.cjs`.
- Commits van de eerste gerichte wijziging: `591fff1f5f37375584ffaee5333ccb4bf3ecbd01` (frontend) en `d0988945ef4c55e1ca0b35ffceb6742e61c2859e` (regressietest). De aanscherping die ook rate-limitfouten neutraliseert, staat in de daaropvolgende commits `28f88355533781f75e01a34eab2ab8379d494f55` (frontend) en `5b34d6eb87c8dcfa615b2ac331f5bf3296240c50` (regressietest).

### Laatste status en vervolgstappen
- De volledige actuele workflow-run #5415 is geslaagd op commit `089ae4cdfb72ad9cff8c01ffeba1f41eb2eed847`. Alle zeven actieve jobs zijn succesvol; geen relevante testjob is mislukt of overgeslagen.
- De Supabase-dashboardinstellingen voor Auth URL-allowlist en e-mailtemplates (**Confirm sign up** en **Magic link or OTP**) blijven een handmatige controle. De beschikbare GitHub/Supabase-connector kan deze Auth-dashboardinstellingen niet aanpassen; er is niets aan die instellingen gewijzigd.
- PR #158 blijft draft. Niet samenvoegen, niet deployen en de nieuwe stemmigratie niet op productie toepassen zonder afzonderlijke vrijgavebeslissing.


## Supabase Auth-voorbereiding — URL Configuration en e-mailverzending (23 december 2026)

### Nieuwe bevinding: beperking standaard e-maildienst op Free
- De gekoppelde Supabase-organisatie is gecontroleerd: abonnement `free`.
- Het Supabase-project `xhlkjruauimxrjyvqiac` is aangemaakt op 16 november 2026.
- Volgens de actuele Supabase-documentatie kunnen Free-projecten die op of na 3 juni 2026 zijn aangemaakt geen Auth-e-mailtemplates wijzigen zolang de ingebouwde e-maildienst wordt gebruikt.
- De standaardmaildienst kan alleen berichten sturen naar vooraf geautoriseerde teamadressen en is op het moment van controle gelimiteerd tot twee berichten per uur. Dit is niet geschikt voor openbare docentregistratie.
- Niet vastgesteld of dit project momenteel al een eigen SMTP-server of Send Email Hook heeft; deze status moet in het Dashboard worden gecontroleerd. De nieuwe handleiding behandelt dit daarom als een voorwaarde en niet als een vastgestelde afwezigheid.

### Nieuwe voorbereide handleiding
- Nieuw: `docs/supabase-auth-instellingen-docentomgeving.md`.
- De handleiding bevat de voorgestelde GitHub Pages Site URL, een smalle redirect-allowlist-regel voor `docentomgeving.html` inclusief de toegestane querystring, de concepten voor **Confirm sign up** en **Magic link or OTP**, de rol van **Confirm email** en een testplan.
- De voorgestelde Site URL is `https://aadpors.github.io/biologie-in-ontwikkeling/`.
- De voorgestelde Additional Redirect URL is `https://aadpors.github.io/biologie-in-ontwikkeling/docentomgeving.html**`. Deze smalle suffix-wildcard is nodig omdat de huidige portal de gevalideerde `next`-querystring in `emailRedirectTo` behoudt. Er wordt geen brede wildcard voor de hele website voorgesteld.
- Controleer de bestaande Site URL vóór wijziging, omdat dit de algemene fallback voor Auth-redirects is en dus ook andere Auth-flows kan raken.

### Vereiste vervolgstap en productiegrens
- Eerst vaststellen of custom SMTP of een Send Email Hook al is ingericht. Zo niet, moet een verzendroute worden gekozen en ingesteld voordat niet-teamadressen zich kunnen registreren.
- Mogelijke routes: custom SMTP, Supabase Send Email Hook, of een betaald Supabase-abonnement. Een abonnementupgrade alleen maakt de standaard SMTP-dienst niet geschikt voor openbare verzending; die blijft beperkt tot vooraf geautoriseerde adressen en een lage volumelimiet.
- De e-mailtemplates mogen pas in de hosted projectinstellingen worden aangepast nadat de verzendroute hiervoor geschikt is.
- Er zijn geen Auth-instellingen, SMTP-gegevens, secrets, accounts of productiegegevens gewijzigd.
- PR #158 blijft draft; de redirect-URL en templates zijn voorbereid, maar niet ingesteld of live getest.


## Nacontrole mailverzending — Cloudflare, SMTP en ontbreken eigen domein (23 december 2026)

### CI na Auth-runbook
- CI-run #5419 (`51442863154`) is volledig geslaagd op commit `4dc31f65c9a3ecd16582f588012bc0f142931ace`. Alle zeven actieve jobs zijn succesvol afgerond; de conditionele jobs die niet van toepassing waren zijn overgeslagen.
- CI-run #5425 (`51444595961`) is volledig geslaagd op de branch-head `bef8ad8bf2cd3ea3908f5225b2c63d2fdf9eca96`.
- PR #158 bleef open als draft; er is niets gemerged of gepubliceerd.

### Cloudflare-account read-only gecontroleerd
- De gekoppelde Cloudflare-account is opgehaald via de account- en zone-API's.
- Deze account bevat op het moment van controle geen domeinzones.
- Cloudflare Email Sending meldt `recipient_mode = verified_only` en `quota = null`.
- De huidige Free-capaciteit kan dus alleen naar geverifieerde bestemmingsadressen versturen. Voor willekeurige ontvangers is Workers Paid vereist; het domein moet bovendien via Cloudflare DNS beschikbaar zijn.
- Er is geen domein naar Cloudflare toegevoegd en er is geen plan gewijzigd.

### Bevestiging eigenaar: geen eigen domein
- De eigenaar heeft bevestigd geen eigen domein te beheren.
- Daarmee vervalt Brevo SMTP Free als voorkeursroute: Brevo vereist een geauthenticeerd verzenddomein. Resend vereist dat eveneens.
- De handleiding `docs/supabase-auth-instellingen-docentomgeving.md` is aangepast en beschrijft nu ook alternatieven die zonder eigen DNS-beheer kunnen worden onderzocht.

### Alternatieven zonder eigen domein
- **SMTP2GO:** kan een afzonderlijk e-mailadres verifiëren zonder domeinverificatie. Het Free-plan laat 1.000 berichten per maand en 200 per dag toe; zonder geverifieerd domein geldt bovendien 25 per uur. Aanmelden vereist een werk-/zakelijk adres. SPF/DKIM sluiten bij single-sender-verificatie niet aan, waardoor bezorging minder betrouwbaar kan zijn; een DMARC-beleid kan de route blokkeren.
- **Gmail SMTP:** technisch te testen met een afzonderlijk Google-account en een app-wachtwoord als tweestapsverificatie en accountbeleid dit toestaan. Google waarschuwt dat app-wachtwoorden minder veilig zijn en vermeldt voor standaard Gmail een daglimiet van maximaal 500 berichten. Dit is niet als structurele BioScope-afzender aanbevolen.
- **Bestaande organisatie-SMTP:** mogelijk alleen met expliciete toestemming van de organisatie en SMTP-toegang van de beheerder. Geen school-/werkadres gebruiken zonder toestemming.
- **Eigen domein registreren:** blijft de structureel zuiverste oplossing, maar brengt jaarlijkse kosten en DNS-beheer met zich mee. DNS hoeft niet bij Cloudflare te staan.

### Niet vastgesteld / niet gewijzigd
- Het is niet mogelijk gebleken de hosted Auth SMTP-configuratie en Auth Hook-instellingen uit te lezen via de beschikbare Supabase-projectkoppeling. Een al bestaande externe SMTP-configuratie of externe hook is dus niet uitgesloten.
- De repository bevat geen SMTP-configuratie en er staat geen lokale `send-email`-Edge Function in de Supabase-configuratie.
- Geen SMTP-account, API-key, SMTP-key, DNS-record, domein, Auth Hook of Supabase-instelling aangemaakt of aangepast.
- Eerst moet worden vastgesteld of er een werk-/schooladres beschikbaar is dat uitdrukkelijk voor BioScope gebruikt mag worden en of de organisatie SMTP-verzending toestaat. Zo niet, dan moet de eigenaar kiezen of een eigen domein wordt geregistreerd.
- PR #158 blijft draft. Providerkeuze, SMTP-inrichting, Auth URL-configuratie en e-mailtemplates zijn nog niet live ingesteld.


## Onderzoek gratis EU.org-domein voor BioScope (23 december 2026)

### Antwoord op voorstel bioscope.eu.org
- Ja: een gratis EU.org-subdomein kan in beginsel zowel de zichtbare GitHub Pages-URL als een DNS-zone voor mailauthenticatie opleveren.
- EU.org vermeldt `EDU.eu.org` expliciet voor educatieve websites. Daarom is `bioscope.edu.eu.org` de voorkeursaanvraag, in plaats van `bioscope.eu.org` rechtstreeks onder EU.org.
- EU.org vraagt om namenservers vooraf te configureren en bevestigt aanvragen na handmatige controle. De aanvraag kan enkele dagen duren; goedkeuring of beschikbaarheid is nog niet bevestigd.
- EU.org staat los van de Europese Unie. De algemene policy richt zich op individuen en non-profitorganisaties; kleine commerciële sites worden slechts als laatste redmiddel geaccepteerd. Beschrijf BioScope daarom eerlijk als educatief project en controleer de regels voordat aanvraag wordt ingediend.

### Website en GitHub Pages
- GitHub Pages ondersteunt een custom domain op GitHub Free wanneer de repository openbaar is.
- Met `bioscope.edu.eu.org` kunnen bezoekers de BioScope-URL in de adresbalk zien, zonder `github.io`.
- Het maakt de GitHub-repository of de broncode niet privé. De repository blijft via GitHub te vinden.
- De naam wordt als gedelegeerde DNS-zone beheerd. Voor GitHub Pages wordt de zone-apex met de vier A-records van GitHub Pages ingericht (niet met een CNAME op dezelfde apex). Een TXT-record verifieert het domein bij GitHub; daarna wordt HTTPS ingeschakeld.
- De huidige site gebruikt grotendeels relatieve links. Voor de omschakeling moet nog een volledige zoekactie naar hard-coded GitHub Pages-URL's en externe callback/redirect-paden worden gedaan.

### E-mail
- Dezelfde DNS-zone kan Brevo-verificatie, DKIM en DMARC-records bevatten; daarmee kan een afzender zoals `noreply@bioscope.edu.eu.org` worden geprobeerd.
- Brevo vereist dat de verzender het domein bezit en beheert. Omdat EU.org een gratis gedelegeerde subdomeinnaam biedt in plaats van een betaald registrar-domein, moet worden bevestigd dat Brevo deze vorm van controle accepteert. Dit is technisch aannemelijk met volledige DNS-delegatie, maar niet gegarandeerd vóór verificatie.
- Supabase ondersteunt custom SMTP op het Free-plan. De SMTP-provider blijft dus de enige aanvullende maildienst; er is geen Supabase-upgrade nodig voor SMTP.
- De magic link gebruikt zonder de betaalde Supabase Custom Domain-add-on nog het Supabase Auth-hostadres. De gebruiker keert na verificatie wel terug naar de BioScope-URL. De add-on kost momenteel ongeveer $10 per project per maand en is niet nodig voor de branded website-URL.

### DNS-hosting en uitvoering
- EU.org levert de domeindelegatie en vraagt vooraf ingestelde NS-records. Er is dus een externe DNS-host nodig voor A-, TXT-, CNAME- en eventuele MX-records.
- deSEC is onderzocht als gratis DNS-host. deSEC ondersteunt DNSSEC en gedelegeerde zones, maar vereist een werkende DNSSEC-keten en NS/DS-records bij de bovenliggende zone. De EU.org-aanvraaginterface en DS-ondersteuning moeten tijdens voorbereiding worden gecontroleerd.
- EU.org noemt daarnaast gratis primaire/secundaire DNS-hosting via Granite Canyon; dit is een ouder alternatief en moet eerst op actuele beschikbaarheid en ondersteuning van alle benodigde recordtypen worden gecontroleerd.

### Niet gewijzigd
- Geen EU.org- of deSEC-account aangemaakt.
- Geen domein aangevraagd of geclaimd.
- Geen DNS-record, GitHub Pages custom domain, Supabase Site URL, redirect-allowlist, SMTP-instelling of e-mailtemplate gewijzigd.
- PR #158 blijft draft. Domein- en DNS-werk zijn een afzonderlijke voorbereidende fase vóór de SMTP-configuratie en uiteindelijke vrijgave.
