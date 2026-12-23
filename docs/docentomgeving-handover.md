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


## EU.org-domeinaanvraag en DNS-voorbereiding (24 december 2026)

### EU.org-aanvraag
- De gebruiker heeft de DNS-zone `bioscope.edu.eu.org` bij deSEC aangemaakt en daarna bij EU.org de domeinnaam aangevraagd.
- EU.org-aanvraagnummer: `20261224000209-arf-11498`.
- EU.org heeft de nameservers geaccepteerd zonder foutmelding: `ns1.desec.io` en `ns2.desec.org`. De aanvraag is opgeslagen voor handmatige validatie. Goedkeuring is nog niet ontvangen.
- EU.org noemt handmatige beoordeling als onderdeel van de procedure; volgens de eigen registratiepagina kan dit enkele dagen duren. Geen domeinwijziging uitvoeren voordat de toekenning bevestigd is.

### deSEC-zone — records voorbereid, nog niet publiek actief
De volgende records zijn in de zone `bioscope.edu.eu.org` opgeslagen:
- TXT voor GitHub-domeinverificatie:
  - Host: `_github-pages-challenge-aadpors`
  - Waarde: `adab6aa686b486ddd91eccba3d2fc9`
- A-recordset op de zone-apex:
  - `185.199.108.153`
  - `185.199.109.153`
  - `185.199.110.153`
  - `185.199.111.153`
- AAAA-recordset op de zone-apex:
  - `2606:50c0:8000::153`
  - `2606:50c0:8001::153`
  - `2606:50c0:8002::153`
  - `2606:50c0:8003::153`
- CNAME: `www` → `aadpors.github.io.`

### DNSSEC
- deSEC toont het volgende DS-record:
  - Key tag: `34788`
  - Algorithm: `13`
  - Digest type: `2`
  - Digest: `9b2f88ca4d8ddf5b345af3ee525774a1014be13e31532b929651f941096d804e`
- Volledige DS-waarde: `34788 13 2 9b2f88ca4d8ddf5b345af3ee525774a1014be13e31532b929651f941096d804e`.
- Dit DS-record is nog niet bij EU.org ingevoerd. Eerst domeintoekenning afwachten en daarna vaststellen welke EU.org-interface/route voor DS-publicatie beschikbaar is. DNSSEC pas als compleet beschouwen nadat parent DS en child DNSSEC-keten publiek gecontroleerd zijn.
- Omdat de EU.org-delegatie nog niet actief is, zijn de in deSEC opgeslagen A-, AAAA-, TXT- en CNAME-records nog niet publiek zichtbaar. GitHub TXT-verificatie is nog niet uitvoerbaar.

### Voorbereidende controle GitHub Pages
- De huidige hoofdbranch `main` is read-only gecontroleerd op hardgecodeerde verwijzingen naar `/biologie-in-ontwikkeling/` en `aadpors.github.io`.
- Geen dergelijke verwijzingen gevonden in `index.html`, `toetsen.html`, `bibliotheek.html`, `examenoefenen.html`, `gedeelde-oefenset.html` en `oefenset-rapportage.html`.
- Dit is een beperkte controle van de belangrijkste webpagina's; aanvullende scripts, CSS, assets, overige pagina's en de feature-branch moeten voor de uiteindelijke domeinwissel nog worden gecontroleerd.
- Er is geen CNAME-bestand op de huidige `main`-branch aangetroffen. Het custom domain is nog niet in GitHub Pages ingesteld. Bij instelling via repository Settings → Pages moet de publishing source worden gecontroleerd; GitHub schrijft alleen automatisch een CNAME-bestand wanneer vanaf een branch wordt gepubliceerd, niet bij een custom GitHub Actions workflow.

### SMTP-verzendroute — actuele opties (bijgewerkt 24 december 2026)
- Supabase Auth ondersteunt een externe SMTP-provider; de standaard Supabase-maildienst is niet geschikt voor openbare docentregistratie omdat die alleen vooraf geautoriseerde teamadressen bedient en een lage volumelimiet heeft.
- **Mailjet Free is de eerste kandidaat om te testen:** maximaal 6.000 e-mails per maand, 200 per dag, SMTP Relay/API inbegrepen en geen creditcard vereist voor het gratis plan. Het domein kan via een DNS-TXT-record worden gevalideerd; daarna worden afzenderadressen van dat domein automatisch gevalideerd. SPF en DKIM moeten vervolgens worden ingesteld.
- Mailjet ondersteunt transactionele e-mails. Het Mailjet-logo verschijnt volgens de documentatie alleen in templates die via de Email Editor of Subscription Form Builder worden gemaakt. BioScope zal Supabase-e-mailtemplates via SMTP Relay gebruiken en niet de Mailjet-editor.
- Mailjet zegt gegevens op te slaan in datacenters in Frankfurt en België. Er is een DPA beschikbaar; die moet vóór productiegebruik worden opgevraagd en beoordeeld. Dit is geen vervanging voor de eigen privacybeoordeling van BioScope.
- **Brevo Free:** maximaal 300 berichten per dag, maar alle e-mails op het gratis plan bevatten de zichtbare “Sent with Brevo”-vermelding. Brevo vereist dat de gebruiker het domein bezit en beheert; acceptatie van een gedelegeerd EU.org-subdomein is onzeker.
- **SMTP2GO Free:** 1.000 berichten per maand en 200 per dag. Zonder geverifieerd verzenddomein geldt 25 per uur; domeinverificatie heft dat op. Accountregistratie vereist een werkadres of een adres op een eigen domein.
- Mailjet is alleen een testkandidaat, niet definitief gekozen. De EU.org-aanvraag moet eerst worden goedgekeurd; daarna testen we of Mailjet de DNS-delegatie bij deSEC accepteert.
- **Privacy-/linkveiligheidsinstelling vóór gebruik:** Mailjet account tracking settings moeten zowel open tracking als click tracking op Disabled hebben. Dit geldt ook voor transactionele berichten; kliktracking herschrijft links en kan de eenmalige Supabase-magiclink verstoren. Controleer ook dat de API-key geen afwijkende trackinginstellingen heeft.
- Nog geen Mailjet-account, SMTP-provider, e-mail-DNS-record, credential of Supabase-instelling aangemaakt/gewijzigd.
- Bronnen: [Supabase custom SMTP](https://supabase.com/docs/guides/auth/auth-smtp), [Mailjet Free-planlimieten](https://documentation.mailjet.com/hc/en-us/articles/19154256993051-Understanding-Mailjet-Free-Plan-Limits), [Mailjet DNS-verificatie](https://documentation.mailjet.com/hc/en-us/articles/360042561594-How-to-validate-an-entire-sending-domain), [Mailjet SMTP Relay](https://dev.mailjet.com/docs/smtp-relay/configuration), [Mailjet privacy/DPA](https://documentation.mailjet.com/hc/en-us/articles/360042749974-How-does-Mailjet-protect-my-personal-data), [Brevo Free-limieten](https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan), [SMTP2GO Free-plan](https://support.smtp2go.com/hc/en-gb/articles/223087947-Free-Plan).


### Mailjet-account — status 24 december 2026
- De gebruiker heeft een Mailjet-account aangemaakt.
- Account tracking settings zijn door de gebruiker uitgeschakeld. Premium-opties die betaald zijn, blijven standaard uit; geen upgrade en geen betaalde API-key-functies geactiveerd.
- Het verzenddomein `bioscope.edu.eu.org` is bij Mailjet toegevoegd. Het ownership-verificatietoken staat als TXT-record in de deSEC-zone:
  - Host: `mailjet._bb511333`
  - Waarde: `bb511333db511ee5320a1871a3a86cec`
  - Volledige naam: `mailjet._bb511333.bioscope.edu.eu.org`
- Mailjet-verificatie is nog niet uitgevoerd, omdat de EU.org-delegatie nog niet actief is. Na goedkeuring moeten we het token verifiëren en de apart gegenereerde SPF- en DKIM-records ophalen en beoordelen.
- Er is nog geen afzenderadres toegevoegd, geen API-key/secret aangemaakt of uitgelezen en geen mail verzonden.
- Volgende voorbereidende handeling: in Mailjet onder Account settings → Senders & Domains → Add a domain `bioscope.edu.eu.org` invoeren om het validatie-TXT-record te laten genereren. DNS-validatie niet uitvoeren voordat EU.org de delegatie heeft goedgekeurd.
- Mailjet-documentatie: [Quick Start](https://documentation.mailjet.com/hc/en-us/articles/37251169295003--Quick-Start-with-Mailjet), [domeinverificatie](https://documentation.mailjet.com/hc/en-us/articles/360042561594-How-to-validate-an-entire-sending-domain).

### Mailjet SPF/DKIM-melding — 24 december 2026
- De gebruiker heeft in Mailjet de melding gezien: “Your SPF record is missing. There seems to be an error with your DomainKey record.”
- De gebruiker heeft bevestigd dat alle voorbereide DNS-records nu bij deSEC zijn opgeslagen: GitHub-TXT, A, AAAA, www-CNAME, Mailjet ownership-TXT, SPF-TXT en DKIM-TXT. Op basis van de laatst bekende status is de EU.org-aanvraag nog niet goedgekeurd/gedelegeerd. Daardoor zijn de records nog niet via de publieke delegatie beschikbaar voor Mailjet of GitHub. De eerdere Mailjet-waarschuwing is daarom op dit moment te verwachten en bewijst geen fout in de opgeslagen waarden.
- Bedoelde SPF-zone-apex: leeg subname-veld bij deSEC; waarde exact zoals door Mailjet opgegeven: `v=spf1 include:spf.mailjet.com ?all`. Mailjets API-documentatie noemt `?all` als standaardwaarde. Niet vervangen door `~all` zonder dat Mailjet dit specifiek voor het account voorschrijft.
- Bedoelde DKIM-record: TXT-subname `mailjet._domainkey`; waarde is de volledige door Mailjet gegenereerde `k=rsa; p=...`-sleutel. Niet de volledige domeinnaam achter het subname-veld zetten; deSEC voegt de zonenaam toe.
- deSEC vereist dat TXT-recordwaarden in DNS-presentatienotatie tussen dubbele aanhalingstekens staan. TXT-tokenstrings langer dan 255 tekens worden automatisch in meerdere DNS-strings gesplitst.
- Na de EU.org-delegatie controleren we eerst publieke NS- en DS/DNSSEC-resolutie, daarna publieke TXT-resolutie voor SPF, DKIM en het Mailjet ownership-token. Pas als de publieke records correct zichtbaar zijn, wordt Mailjet opnieuw op Validate/Check gezet.
- Bronnen: [Mailjet SPF/DKIM-handleiding](https://documentation.mailjet.com/hc/en-us/articles/360049641733-Authenticating-Domains-with-SPF-and-DKIM-A-Complete-Guide), [Mailjet SPF/DKIM API-documentatie](https://dev.mailjet.com/docs/email-api/senders-domains/spf-dkim-validation), [deSEC TXT-records](https://desec.readthedocs.io/en/latest/dns/rrsets.html).


### DNS-zone compleet bij deSEC — bevestiging gebruiker
- De gebruiker bevestigt dat alle DNS-records zijn ingevoerd en opgeslagen in deSEC, inclusief GitHub Pages-records, Mailjet ownership-token, SPF en DKIM.
- Geen verdere recordwijzigingen bij deSEC nodig zolang er geen foutieve publieke DNS-resolutie is vastgesteld.
- Wacht op EU.org-validatie/delegatie. Na goedkeuring voeren we publieke DNS-tests uit voordat we opnieuw op Mailjet Verify klikken of GitHub Pages omzetten.


### Vervolg zodra EU.org goedkeurt
1. Lees de goedkeuringsmail en controleer de status van aanvraag `20261224000209-arf-11498`.
2. Publiceer het juiste DS-record bij EU.org indien de interface dit ondersteunt; controleer daarna NS-, DS-, DNSKEY- en A/AAAA/TXT/CNAME-resolutie van buiten de deSEC-zone.
3. Voltooi GitHub-domeinverificatie met het al opgeslagen TXT-record.
4. Stel `bioscope.edu.eu.org` in bij repository `aadpors/biologie-in-ontwikkeling` → Settings → Pages. Controleer eerst de publishing source en voorkom dat de custom-domaininstelling de bestaande website onderbreekt.
5. Wacht op GitHub HTTPS-certificaat en test zowel apex als `www`; stel waar nodig de gewenste canonical redirect in.
6. Kies/verifieer een SMTP-provider, voeg alleen de door die provider opgegeven records toe, configureer daarna pas Supabase custom SMTP, Auth Site URL, redirect-allowlist en e-mailtemplates.
7. Test de magic-linkflows vóór openbare docentregistratie.

### Productiegrens
- EU.org-aanvraag is ingediend maar nog niet goedgekeurd.
- Geen GitHub Pages custom domain ingesteld; bestaande GitHub Pages-website blijft ongewijzigd.
- Geen Supabase Auth-instellingen, SMTP-credentials, e-mailtemplates, secrets of productiegegevens gewijzigd.
- PR #158 blijft draft; de Auth- en privacywijzigingen staan nog op `feature/docentomgeving-auth-privacy` en zijn niet naar `main` gepubliceerd.
