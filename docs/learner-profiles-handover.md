# Handover — leerlingprofielen en voortgang in BioScope

Laatst bijgewerkt: 19 december 2026 — productie-RLS, accountcyclus en hosted browser-/voortgangssynchronisatie geverifieerd


## Huidige integratiestatus — 19 december 2026

- De learner-integratie staat op branch `feature/leerlingprofielen-mainline`, rechtstreeks gebaseerd op de actuele `main`. De examenmodule op `main` is behouden, inclusief de nieuwe dataset (17 examens, 730 vragen), meervoudig correcte antwoorden en CV-scorecorrecties.
- [PR #83](https://github.com/aadpors/biologie-in-ontwikkeling/pull/83) is op 19 december 2026 squash-merged naar `main` (mergecommit `6d531a532c86e7ea597629bd59c32ddb04734136`). De oudere, conflicterende [PR #69](https://github.com/aadpors/biologie-in-ontwikkeling/pull/69) is gesloten als vervangen.
- Volledige PR-validatie [Actions 50503788225](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50503788225): **success**. Website- en datasetvalidatie, leerlingbrowser, docentbeheer, oefensets, praktische examenmodule, lokale Supabase Auth/RLS/Edge Function-E2E en hosted niet-destructieve smoke-test zijn groen.
- Afzonderlijke Auth/PostgREST-integratie [Actions 50503788251](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50503788251): **success**. De branch-push-validatie [Actions 50503782139](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50503782139) is eveneens **success**.
- De volledige hosted accountcyclus en voortgangssynchronisatie via de echte learner-UI zijn geslaagd in [Actions 50505009093](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50505009093). De test gebruikte één tijdelijke leerling, twee afzonderlijke Chromium-browserprofielen en de live productie-Auth/PostgREST. Browser twee herstelde het antwoord van browser één, wijzigde het, waarna browser één na herladen de nieuwere cloudversie terugkreeg. Ook zelfscore en antwoordmodelstatus zijn via onafhankelijke sessies getest. De testaccount is daarna via de normale deletefunctie verwijderd; productiecontrole bevestigde 0 profielrecords, 0 voortgangsrecords en 0 learner-Auth-accounts.
- De hosted UI-synchronisatie is getest met twee geïsoleerde Chromium-browserprofielen op de GitHub-runner. Een aanvullende controle met twee fysieke apparaten in een praktijksituatie kan na publicatie nog nuttig zijn; de workflow raakt bij normale website-/PR-wijzigingen geen productieaccounts aan.
- De learner-integratie staat nu op `main`; GitHub Pages is na de merge succesvol opnieuw gebouwd en gepubliceerd in [Actions 50505834020](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50505834020). De leerlinginterface is daarmee publiek beschikbaar.

## Laatste productie-update — 19 december 2026

Na expliciet akkoord is uitsluitend de additieve vervolgmigratie voor de twee private rate-limit-tabellen uitgevoerd op het bestaande productieproject. Supabase heeft de migratie geregistreerd als versie **20261219140427**. Beide tabellen hebben nu RLS aan. Er zijn bewust geen policies aangemaakt en geen grants gewijzigd: `anon` en `authenticated` hebben geen directe tabelrechten, `service_role` behoudt SELECT/INSERT/DELETE en de drie backend-RPC's blijven uitsluitend uitvoerbaar door `service_role`. De verificatie is uitgevoerd met een read-only catalogusquery en de migratiehistorie. Er zijn geen tabellen, leerlinggegevens, Edge Functions, API-sleutels of Postgres-instellingen gewijzigd.

## Volledige hosted leerling-accountcyclus — 19 december 2026

Na expliciet akkoord is één tijdelijke testleerling tegen het bestaande productieproject aangemaakt en volledig door de gehoste functies geleid. GitHub Actions-run [50502038558](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50502038558) is **completed / success**.

- Registratie leverde een tijdelijke leerlingcode op.
- Login leverde access- en refresh-tokens; de access-token is daarna met `/auth/v1/user` door Supabase Auth gevalideerd en de user bleek als learner gemarkeerd.
- De delete-Edge Function bevestigde verwijdering.
- Een nieuwe loginpoging met dezelfde accountgegevens werd na verwijdering afgewezen met HTTP 401.
- De testlog bevat geen leerlingcode, PIN of tokens.
- De aansluitende read-only productiequery bevestigde: **0** rijen in `bioscope_learner_profiles`, **0** rijen in `bioscope_learner_progress` en **0** Auth-users met het learner-e-mailadresdomein. De tijdelijke testaccount is dus verwijderd; er is geen testdata achtergebleven.
- De testfout bleek een onterechte vaste minimumlengte-eis voor de tokens. Die is vervangen door controle op niet-lege tokenwaarden en echte Auth-validatie van de access-token. Tokenlengtes zijn geen vast contract.
- De aparte workflow `.github/workflows/hosted-learner-lifecycle.yml` start handmatig via `workflow_dispatch`, of bij een expliciet gemarkeerde commit (`[run-hosted-lifecycle]`) waarin juist het lifecycle-testscript is gewijzigd. Gewone pushes en PR-updates maken geen productieaccounts aan; de normale hosted smoke-test blijft niet-destructief.

## Live Supabase-uitrol — 19 december 2026

Na expliciet akkoord is de leerlingbackend uitgerold naar het bestaande gehoste Supabase-project `biologie-in-ontwikkeling` (`xhlkjruauimxrjyvqiac`, regio `eu-north-1`). Dit is de bestaande productieomgeving; er is geen aparte testomgeving of betaald project aangemaakt.

- Database-migratie toegepast: `bioscope_learner_profiles`; de remote migratieversie is `20261219100220`. Het GitHub-migratiebestand is hernoemd naar `20261219100220_bioscope_learner_profiles.sql` zodat de lokale bestandsversie overeenkomt met de remote migratiehistorie.
- Edge Functions `bioscope-learner-accounts`, `bioscope-learner-login` en `bioscope-delete-learner-account` zijn op 19 december 2026 bijgewerkt naar **actieve versie 2**. Alle drie lezen nu de nieuwe platforminjecties `SUPABASE_SECRET_KEYS.default` en `SUPABASE_PUBLISHABLE_KEYS.default`; legacy sleutels zijn alleen nog een lokale CLI-fallback. `verify_jwt=false` is bewust behouden omdat registratie/login nog geen gebruikers-JWT hebben en verwijderen de Bearer-token zelf met Auth `getUser()` valideert.
- De tabellen `public.bioscope_learner_profiles` en `public.bioscope_learner_progress` bestaan, hebben RLS aan en bevatten nog geen leerlingrecords.
- Gecontroleerd: anon/authenticated kunnen de interne rate-limit-tabellen niet lezen; alleen `service_role` kan de interne rate-limit-RPC's uitvoeren; authenticated kan geen profielrecord invoegen; voortgangstoegang blijft onder de eigen-user RLS-policy.
- De gebruiker heeft bevestigd dat **Authentication → Rate Limits → Enable IP address forwarding** aanstaat en dat er een Secret API key aanwezig is. De sleutel is niet opgevraagd of gekopieerd.
- **Productiestatus rate-limit-tabellen:** de RLS-vervolgmigratie is op 19 december 2026 na expliciet akkoord op het bestaande productieproject toegepast. De remote migratiehistorie registreert `20261219140427_secure_learner_rate_limit_tables`. Nacontrole bevestigde RLS aan op beide tabellen, nul policies, geen directe tabelrechten voor `anon`/`authenticated`, behoud van SELECT/INSERT/DELETE voor `service_role`, `BYPASSRLS` voor `service_role` en `postgres`, en de drie postgres-owned SECURITY DEFINER rate-limit-RPC's uitsluitend uitvoerbaar door `service_role`. De waarschuwing dat RLS uitstaat is verholpen. Supabase toont wel de informatieve melding `rls_enabled_no_policy` (severity `info`), omdat de gekozen beveiliging bewust geen policies bevat; directe browsertoegang blijft bovendien door ontbrekende tabelrechten geblokkeerd.
- De drie functies zijn als `ACTIVE` teruggelezen en op 19 december 2026 ook rechtstreeks vanaf een GitHub Actions-runner tegen de gehoste Supabase-endpoints getest. De smoke test controleert de OPTIONS/CORS-respons voor alle drie de functies, afwijzing van een zwakke registratie-PIN (400), een ongeldige leerlingcode (401) en verwijderen zonder sessie (401). Supabase `function_edge_logs` bevestigt deze aanroepen en statuscodes. Er is geen testaccount aangemaakt en er zijn geen leerlinggegevens opgeslagen. Deze niet-destructieve test bewijst dat de gehoste runtimes draaien en de verwachte afwijzingen uitvoeren; een succesvolle echte registratie/login/sessie en de Auth-forwarded-IP-limiet zijn hiermee nog niet bewezen. De ChatGPT-uitvoeringsomgeving zelf kan de projecthost via DNS niet resolven; de runner wel.
- De learner-UI en clientintegratie zijn via [PR #83](https://github.com/aadpors/biologie-in-ontwikkeling/pull/83) geïntegreerd in `main` op 19 december 2026. De bijgewerkte Edge Function-code is lokaal met de nieuwe API-sleutels getest en staat op productie als actieve versie 2. GitHub Pages is succesvol opnieuw gepubliceerd in [Actions 50505834020](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50505834020); de leerlinginterface is nu publiek beschikbaar.
- De bestaande Postgres-versie is niet geüpgraded.

## Actuele status

- Ontwikkelbranch: `feature/leerlingprofielen-mainline`; de integratiebranch is opnieuw gebaseerd op de actuele `main` van 19 december 2026. De actuele oefenmodule, examendataset, VWO 2021 TV2-meerkeuzeaanvulling en CV-scorecorrecties zijn behouden; de learner-interface, backend, migraties en tests zijn daarop geïntegreerd.
- PR #83 is gesloten na succesvolle squash-merge naar `main`; PR #69 is als verouderde conflicterende variant gesloten. De branch-validatie op de voorlaatste head en de PR-validatie op de definitieve head zijn beide volledig geslaagd.
- De nieuwste volledige PR-validatie [50497810419](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50497810419) op head `0c54fee` is **completed / success**: websitevalidatie, homepage-, beheer-, leerlingaccount-, oefenset- en praktische examenmodulebrowsercontroles, gehoste niet-destructieve smoke-test en lokale Supabase Auth/RLS/Edge Function-E2E zijn geslaagd. De lokale Edge Function-E2E gebruikt de nieuwe `sb_secret`- en `sb_publishable`-sleutels voor registratie, login, rate limiting en verwijdering. De afzonderlijke Auth/PostgREST-integratieworkflow [50497810441](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50497810441) is eveneens **completed / success**.
- De validatie omvat homepage-, admin-, leerlingaccount-, oefenset- en volledige examenmodule-browsercontroles, lokale Supabase Auth/PostgreSQL/PostgREST- en Edge Function-E2E én de niet-destructieve live HTTP-smoketest van de drie gehoste leerlingfuncties. De lokale RLS-vervolgmigratie en de aparte catalogus-/privilegecheck zijn op dezelfde commit getest.
- Leerlinglogin wordt server-side beschermd: maximaal 10 mislukte pogingen per combinatie van IP en leerlingcode binnen 15 minuten. Na een geslaagde login wordt de teller gewist. De loginfunctie verifieert bovendien Auth-user, leerlingmarkering en profielrecord vóórdat sessietokens aan de browser worden teruggegeven; anonymous-, teacher-, admin- en niet-geprovisioneerde accounts krijgen geen leerlingtoken.
- De loginproxy gebruikt voor upstream Auth de Supabase secret API key en `Sb-Forwarded-For`, zodat Auth na inschakeling van de projectinstelling het werkelijke leerling-IP kan gebruiken voor rate limiting. In een hosted Edge Function leest de code de standaard platforminjectie `SUPABASE_SECRET_KEYS.default`; de platforminjectie wordt door Supabase beschikbaar gesteld en hoeft niet als eigen `BIOSCOPE_AUTH_SECRET_KEY`-secret te worden gekopieerd. Als het project nog geen secret API key heeft, moet een eigenaar die via Settings → API Keys aanmaken. De functie weigert in hosted runtimes login als geen secret API key aanwezig is. De lokale CI test de secret-key-/headerroute met een tijdelijke key die alleen op de GitHub-runner bestaat; de lokale CLI zet de Auth-forwardingflag niet aan, dus daadwerkelijke IP-attributie moet na inschakeling in de hosted omgeving nog worden gecontroleerd.
- De echte lokale tests bevestigen migratie-uitvoering, RLS en cross-user-isolatie, anonymous/teacher/admin-uitsluiting, constraints, signup-limieten, loginlimieten, provisioning, tokenuitgifte en accountverwijdering/cascade.
- Twee afzonderlijke Auth-sessies voor hetzelfde leerlingprofiel zijn zowel lokaal als op de gehoste productieomgeving getest. De live browsercontrole [50505009093](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50505009093) gebruikte twee geïsoleerde Chromium-browserprofielen; browser B las het door browser A opgeslagen antwoord, wijzigde het, waarna browser A het antwoord na herladen uit hosted opslag herstelde. De API-test controleerde daarnaast dat `self_score` en `answer_model_revealed` tussen sessies synchroniseren.
- Offline herstel en accountisolatie blijven aanvullend in Chromium getest: lokaal pending bewaren/herstellen na herladen, reconnect, accountwissel, meerdere leerlingprofielen in dezelfde browser en het voorkomen dat een oudere lokale snapshot een nieuwer cloudantwoord overschrijft.
- De reguliere browserregressietest gebruikt een Supabase-mock voor offline herstel en accountisolatie; database- en Edge Function-tests gebruiken daarnaast een echte, tijdelijke lokale Supabase-stack. Aanvullend is een echte hosted UI-sync-test uitgevoerd met twee aparte browserprofielen en de productie-Auth/PostgREST (run `50505009093`). Dit zijn twee onafhankelijke browsersessies, niet twee fysieke apparaten.
- Er zijn op 19 december 2026 met expliciet akkoord twee leerlingmigraties en drie leerling-Edge Functions uitgerold naar het bestaande productieproject (zie releaseblok hierboven). Geen apart Supabase-project of productiegeheimen gewijzigd. De tijdelijke lokale CI-sleutels blijven beperkt tot de runner en staan niet in repository of hosted project opgeslagen.
- De lokale Supabase-configuratie gebruikt databasepoort `55432` en shadowpoort `55433`. Voor deze featurebranch loopt validatie via de PR-trigger; de aparte push-trigger is verwijderd om dubbele CI-runs te vermijden.
- De instelling **Authentication → Rate Limits → Enable IP address forwarding** en de aanwezigheid van de Secret API key zijn door de projecteigenaar in het dashboard bevestigd. Beide leerlingmigraties en de drie Edge Functions staan als actieve versie 2 op het bestaande productieproject. De nieuwe keyroute is lokaal getest. De post-deploy smoke-verificatie, de echte hosted registratie-/login-/sessie-/verwijdercyclus en de hosted voortgangssynchronisatie via twee geïsoleerde Chromium-browserprofielen zijn afgerond. De integratie is via PR #83 samengevoegd en de GitHub Pages-deployment is succesvol voltooid. Eventueel nog nuttig: een praktijktest met twee fysieke apparaten in een klasomgeving.

- De builder voor de live examenoefenmodule selecteert uitsluitend gepubliceerde examens vanaf 2023. De leerdataset bevat ook een oudere, als gepubliceerd gemarkeerde havo-2021-registratie zonder volledige rubricering; die valt buiten de eerder vastgelegde datasetperiode 2023–2026 en wordt daarom niet in de live oefendatabase opgenomen. De CI-browsercontrole bevestigt opnieuw **16 examens, 691 vragen en 97 contextgroepen**.
- De test `tests/learner-profiles-test.mjs` verwijst nu naar de remote migratieversie `20261219100220_bioscope_learner_profiles.sql`; het bestand en de migratiehistorie zijn daarmee gelijk.
- De live smoke test is vastgelegd in `tests/learner-functions-hosted-smoke.mjs` en draait in de PR-workflow voor branch `feature/leerlingprofielen-mainline`. De test gebruikt de reeds openbare publishable key uit de leerlingpagina, maakt geen Auth-user aan en schrijft geen profiel- of voortgangsrecords.

## CI- en reviewhistorie

### 19 december 2026 — Supabase forwarded-IP, lokale secret-key E2E en volledige validatie

- Commit `0cd158557f4cf03e64239ff2dcd0d0a3fe71a49c` voegde de officiële Auth IP-forwardingroute toe: upstream password-login gebruikt de secret API key als `apikey` en het vertrouwde client-IP in `Sb-Forwarded-For`. Hosted runtime weigert login fail-closed als geen secret key aanwezig is.
- De lokale CI is uitgebreid om de Edge Runtime afzonderlijk te starten met een tijdelijke secret API key die door de lokale Supabase CLI wordt uitgegeven. De key wordt gemaskeerd, uitsluitend in een tijdelijk env-bestand aan `supabase functions serve` gegeven en na de test verwijderd.
- De readiness-check wacht nu op HTTP 403 van de loginfunctie zelf (zonder Origin), niet op een willekeurige gatewayrespons. Daarmee wordt voorkomen dat de Edge E2E begint voordat de functie is geladen.
- De eerste starttest vond een timingprobleem: een gateway-503 werd ten onrechte als gereed gezien. Dit is gecorrigeerd door expliciet op de verwachte 403 te wachten. Ook is de secret API key verwijderd uit `GITHUB_ENV` en blijft hij alleen beschikbaar binnen de Edge-teststap.
- Een testassertion controleerde aanvankelijk ook de lokale fallbackheaders en had daardoor een foutieve branchgrens. De assertion is aangescherpt zodat uitsluitend de hosted secret-keytak wordt gecontroleerd.
- Run [50469814211](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50469814211): Auth/PostgREST-integratie **success** op head `abc5344`.
- Run [50469814198](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50469814198): volledige PR-validatie **success** op dezelfde head. Alle browserjobs, de complete examenmodulecontrole, lokale Auth/RLS/twee-sessietests en provisioning/login/delete-Edge-Function-E2E zijn geslaagd.
- De learner-UI bevat vóór registratie de uitleg dat geen naam/e-mailadres nodig is en dat herstel zonder leerlingcode én pincode niet mogelijk is. De code wordt één keer getoond en kan worden gekopieerd.
- Geen hosted Supabase-testproject gebruikt; alleen geïsoleerde lokale Supabase-services en Edge Runtime in CI. Geen productie-API/migratie/function gebruikt, geen merge of deployment.

## Functioneel ontwerp

- Oefenen zonder account blijft beschikbaar.
- Leerlingen kunnen zelf een profiel aanmaken; er is geen vooraf aangemaakte klas of docentaccount nodig.
- Bij registratie genereert de server een willekeurige code van 10 tekens. De leerling kiest een pincode van 8–12 cijfers.
- De code wordt direct na succesvolle accountaanmaak getoond, ook als automatisch inloggen daarna mislukt. Er is geen e-mailadres nodig.
- De combinatie leerlingcode + pincode werkt als inlogmethode op een ander apparaat.
- Antwoorden, zelf scores en de status van het antwoordmodel worden per vraag opgeslagen.
- Wijzigingen worden na een korte debounce gesynchroniseerd. Mislukte uploads blijven in een lokale wachtrij staan voor een volgende poging.
- Bij wisselen van profiel wordt de gedeelde lokale oefenstatus eerst leeggemaakt. Zo worden antwoorden van de vorige gebruiker niet naar het nieuwe profiel gekopieerd.
- De bestaande docent- en beheertabellen worden niet aangepast.

## Technische inrichting

### Database

Migratie: `supabase/migrations/20261216100000_bioscope_learner_profiles.sql`

- `public.bioscope_learner_profiles`: koppelt een Auth-user aan een leerlingprofiel.
- `public.bioscope_learner_progress`: antwoorden en voortgang per vraag.
- Beide tabellen hebben RLS.
- Leerlingen kunnen alleen hun eigen voortgang lezen en wijzigen.
- Anonieme sessies en accounts met de app-rollen `admin` of `teacher` worden door de leerlingpolicies uitgesloten.
- Profielrecords kunnen niet rechtstreeks door de browser worden aangemaakt; alleen de provisioningfunctie met service role doet dit.
- `bioscope_private.learner_signup_attempts` en een security-definer RPC beperken accountaanmaak tot maximaal 100 profielen per uur per gehashte IP-identificatie. Het IP-adres zelf wordt niet opgeslagen.

### Edge Functions

- `supabase/functions/bioscope-learner-accounts/index.ts` maakt Auth-accounts aan via de service role.
- `supabase/functions/bioscope-learner-login/index.ts` verwerkt leerlingcode/pincode-login vóór Supabase Auth. De functie controleert Origin/methode/content-type, gebruikt de door de infrastructuur aangeleverde `cf-connecting-ip` (niet de door de client te vervalsen eerste `x-forwarded-for`-waarde), en beperkt mislukte pogingen tot **10 per combinatie van IP en leerlingcode per 15 minuten**. Na een geslaagde login wordt de teller voor die combinatie gewist.
- Voor de upstream Auth-aanroep gebruikt een hosted runtime de Supabase **secret API key** als `apikey` en stuurt hij het IP door met `Sb-Forwarded-For`. De hosted Edge Function leest de platforminjectie `SUPABASE_SECRET_KEYS.default`; een eigen productiesecret met de naam `BIOSCOPE_AUTH_SECRET_KEY` is niet nodig. Nadat de projectinstelling **Authentication → Rate Limits → Enable IP address forwarding** aanstaat, kan Auth hiermee de leerling-IP-limiet toepassen in plaats van de gedeelde Edge Function-egress-IP. Een hosted runtime zonder secret API key weigert login fail-closed.
- De lokale CI verifieert de requestroute: een tijdelijke `sb_secret_`-key uit de lokale Supabase CLI wordt alleen in de Edge Function-teststap ingeladen, gemaskeerd, en via een tijdelijk env-bestand aan `supabase functions serve` doorgegeven. De test verifieert de secret-keytak en `Sb-Forwarded-For`-header en voert een echte lokale Auth-login uit. **Beperking:** de huidige Supabase CLI-configuratie zet `GOTRUE_SECURITY_SB_FORWARDED_FOR_ENABLED` niet via `config.jsonc`; de lokale test bewijst dus niet dat lokale Auth de doorgestuurde IP daadwerkelijk voor rate limiting gebruikt. Dat moet na inschakeling van de hosted projectinstelling apart worden bevestigd. De readiness-check wacht op de verwachte HTTP 403 van de functie zelf; hij beschouwt een algemene gatewayrespons niet als gereed. Het tijdelijke env-bestand wordt na de test verwijderd en de lokale stack wordt gestopt.
- De loginfunctie geeft pas access- en refresh-tokens terug nadat Supabase Auth de uitgegeven access-token met `getUser()` heeft gevalideerd, `app_metadata.bioscope_account_type = learner` is vastgesteld, anonymous-, teacher- en adminaccounts zijn geweigerd en een bijbehorend record in `bioscope_learner_profiles` is gevonden. Een account zonder profiel krijgt dus geen bruikbare leerlingensessie. Bij fouten in de profielquery wordt fail-closed gehandeld.
- De loginlimiet bewaart alleen een HMAC van IP + genormaliseerde leerlingcode in `bioscope_private.learner_login_attempts`; IP-adres, leerlingcode en pincode worden niet als rate-limitgegevens opgeslagen. Auth-fouten geven een generieke melding; de eigen loginlimiet, upstream Auth-rate-limit en tijdelijke server-/Auth-storing krijgen verschillende tijdelijke foutmeldingen. Session-responses hebben `Cache-Control: no-store`.
- De browser roept de login-Edge Function aan en slaat de ontvangen sessie op met `supabase.auth.setSession`; er is geen rechtstreekse `signInWithPassword`-route meer die de eigen throttling kan omzeilen.
- `supabase/functions/bioscope-delete-learner-account/index.ts` verwerkt verwijderverzoeken alleen met een geldige JWT, controleert dat de gebruiker een leerlingaccount met profielrecord is en verwijdert daarna het Auth-account. Gekoppelde profiel- en voortgangsrecords worden door `ON DELETE CASCADE` verwijderd.
- `supabase/config.jsonc` is de enige actieve CLI-configuratie (Supabase CLI 3.1.0+). Voor registratie, login en verwijderen staat `verify_jwt = false`: registratie en login hebben nog geen gebruikers-JWT; de deletefunctie verwerkt CORS-preflight en valideert vóór elke privileged actie zelf de Bearer-token met Auth `getUser()`. De registratie- en loginfuncties voeren hun eigen requestchecks uit. De oude, door JSONC overschaduwde `supabase/config.toml` is verwijderd.
- De registratie-functie controleert de toegestane website-origin en hanteert server-side een aanmaaklimiet per IP. Voor de IP-identificatie wordt `cf-connecting-ip` gebruikt; de eerste waarde van `x-forwarded-for` wordt niet vertrouwd omdat die door de aanvrager kan zijn vervalst. Origincontrole is CORS-bescherming, geen zelfstandige authenticatie.
- De leerlingcode wordt cryptografisch willekeurig gegenereerd; de pincode wordt door Supabase Auth als wachtwoord verwerkt.
- Het accounttype `learner` staat in server-beheerde `app_metadata`, niet in door gebruikers wijzigbare `user_metadata`.
- Service-role secrets en secret API keys blijven uitsluitend server-side.
- **Supabase API-keymigratie — productie-uitrol voltooid:** alle drie de leerling-Edge Functions zijn op 19 december 2026 uitgerold naar actieve versie 2 en lezen de platforminjecties `SUPABASE_SECRET_KEYS.default` en `SUPABASE_PUBLISHABLE_KEYS.default`. De `sb_secret`-sleutel wordt gebruikt voor backendacties en HMAC-rate-limit-hashes; de `sb_publishable`-sleutel voor Auth-gebruikersvalidatie. De nieuwe secret key wordt bij upstream password-login uitsluitend als `apikey` verstuurd, samen met `Sb-Forwarded-For`, niet als handmatig Bearer-token. Legacy `SUPABASE_SERVICE_ROLE_KEY` en `SUPABASE_ANON_KEY` blijven alleen een lokale CLI-fallback wanneer `SB_REGION` ontbreekt; gehoste runtimes weigeren legacy-only configuratie. De lokale CI-E2E heeft registratie, login, rate limiting, profielvalidatie en verwijdering met de nieuwe sleutels doorlopen. De drie productie-Edge Functions zijn actief teruggelezen als versie 2 met `verify_jwt=false`; de live post-deploy smoke-test wordt in de actuele PR-validatie uitgevoerd. Er zijn geen productiegeheimen of API-sleutels gewijzigd of uitgeschakeld. Bron: https://supabase.com/docs/guides/getting-started/migrating-to-new-api-keys.

### Oefenmodule

`examenoefenen.html`

- Profiel aanmaken en inloggen via leerlingcode/pincode.
- Afzonderlijke Supabase-authopslag voor de leerlingmodule.
- Voortgang per vraag wordt gesynchroniseerd.
- Offline wijzigingen blijven tijdelijk lokaal in een accountgebonden wachtrij staan.
- Bij uitloggen wordt de lokale weergave leeggemaakt; cloudvoortgang blijft bij het profiel.
- Bij registratie kan gastvoortgang worden overgezet; bij gewoon inloggen wordt gastdata niet automatisch vermengd.
- Geen profiel is nodig om de bestaande oefenmodule te gebruiken.
- Accountverwijderen is beschikbaar met bevestiging.

## Omgevingscontrole en actuele beveiligingsbevindingen

- Supabase toont project `xhlkjruauimxrjyvqiac` (`biologie-in-ontwikkeling`) als bestaande productieomgeving. Er is geen betaald Supabase-testproject of development branch aangemaakt.
- De remote migratiehistorie bevat `20261219100220_bioscope_learner_profiles`. De drie learner Edge Functions staan `ACTIVE`, versie 1, met `verify_jwt=false`; de handlers voeren zelf de benodigde request- en gebruikerscontroles uit.
- `public.bioscope_learner_profiles` en `public.bioscope_learner_progress` hebben RLS aan en bevatten bij de laatste productiecontrole geen records.
- **Productie — RLS-vervolgmigratie toegepast:** de private rate-limit-tabellen hebben op het gehoste project RLS aan. De migratie staat als `20261219140427_secure_learner_rate_limit_tables` in de remote migratiehistorie. De nacontrole bevestigde nul policies, geen browserrechten en behoud van backendtoegang.
- **Lokale CI — RLS-vervolgmigratie getest:** de migratie schakelt RLS in voor `bioscope_private.learner_signup_attempts` en `bioscope_private.learner_login_attempts`, maakt bewust géén RLS-policies aan en verandert geen grants. De aanvullende check `tests/learner-rate-limit-rls-check.sql` bevestigt op de lokale Supabase-stack: beide tabellen bestaan met RLS aan; er zijn nul policies; `anon` en `authenticated` hebben geen SELECT/INSERT/UPDATE/DELETE/TRUNCATE/REFERENCES/TRIGGER-rechten; `service_role` behoudt SELECT/INSERT/DELETE; `postgres` en `service_role` behouden `BYPASSRLS`; en de drie postgres-owned SECURITY DEFINER rate-limit-RPC's zijn alleen uitvoerbaar door `service_role`.
- Dezelfde lokale CI-run heeft daarna de bestaande Auth/RLS/ownership-, constraints-, signup/login-rate-limit- en provisioning/login/delete-Edge Function-E2E-tests uitgevoerd; alle zijn geslaagd. De lokale Supabase-stack is na de tests verwijderd. Geen remote migratie of productieconfiguratie gewijzigd.
- Overige actuele advisories betreffen bestaande docent-oefensetpolicies/RPC's en uitgeschakelde gelekte-wachtwoordbescherming. Die vallen buiten deze learner-feature en zijn in deze ronde niet aangepast.

## Reviewbevindingen en resterende vrijgavecontroles

- **Private rate-limit-tabellen — productie-RLS geverifieerd:** de additieve migratie `20261219140427_secure_learner_rate_limit_tables.sql` is toegepast. De productiecatalogus bevestigt RLS aan op beide private tabellen, nul policies, geen directe rechten voor `anon`/`authenticated` en behoud van de service-role-only SECURITY DEFINER RPC-route.
- **Login-throttling geïmplementeerd en lokaal bewezen:** maximaal 10 mislukte pogingen per combinatie van IP en leerlingcode in 15 minuten. Een geslaagde login wist de teller. De Edge Function-E2E test de elfde poging (429), reset na succes en een tweede IP. De limiet is aanvullend op de globale Supabase Auth-limieten; de effectieve projectinstelling van productie is niet uitgelezen of gewijzigd.
- **Client-IP wordt in de loginproxy aan upstream Supabase Auth doorgegeven:** de hosted code gebruikt de secret API key als `apikey` en `Sb-Forwarded-For`; de gebruiker heeft bevestigd dat IP address forwarding in het Dashboard aanstaat en dat een Secret API key aanwezig is. Lokale CI bewijst de header-/keyroute en lokale Auth-login, maar niet dat hosted Auth de uiteindelijke forwarded-IP-limiet feitelijk toepast. Dat blijft onderdeel van de succesvolle hosted logincontrole.
- **Server-side accountautorisatie geïmplementeerd:** na Auth-passwordcontrole valideert de loginfunctie de gebruiker opnieuw met Auth `getUser()`, eist de server-beheerde leerlingmarkering en een bestaand leerlingprofiel, en weigert anonieme, docent- en beheeraccounts voordat tokens worden uitgegeven. Lokale Edge Function-E2E test role-marked teacher/admin-accounts en een learner-marked Auth-account zonder profiel.
- Upstream Auth-rate-limit (429) en tijdelijke Auth-/serverfouten (5xx) worden niet als een verkeerde pincode gepresenteerd. De browser toont daarvoor een tijdelijke beschikbaarheidsmelding; een overschreden eigen IP/code-limiet krijgt de afzonderlijke melding van 15 minuten.
- **Twee onafhankelijke sessies op hetzelfde profiel zijn lokaal getest:** twee afzonderlijke password-login sessies ontvangen verschillende Auth-tokens voor dezelfde leerling. Sessie B leest het antwoord dat sessie A opsloeg, werkt het bij, waarna sessie A de nieuwe cloudwaarde terugleest. Dit gebruikt echte lokale Supabase Auth/PostgREST en is meer dan een browsermock, maar het is geen test met fysieke apparaten of een gehoste omgeving.
- De loginlimiet voorkomt geen aanvallen vanaf veel verschillende IP-adressen en is geen vervanging voor algemene abuse-protectie. Een eventuele CAPTCHA-aanpak vereist providerkeuze, sitekey/secret en aanvullende tests van alle relevante Auth-flows; er is geen CAPTCHA geconfigureerd.
- De accountaanmaak weigert herhaalde korte cijferpatronen en eenvoudige oplopende/aflopende cijferreeksen als PIN. Een numerieke PIN blijft relatief zwak; leerlingcode én PIN moeten geheim worden gehouden.
- Leerlingvoortgang accepteert alleen JSON-objecten en begrenst de tekstuele payload per vraag tot 16 KiB. RLS controleert user ownership, profielbestaan en rol/anonymous uitsluiting; lokale Postgres/PostgREST-E2E test deze regels.
- Offline pending-rijen zijn direct accountgebonden lokaal opgeslagen. Writes per vraag worden geserialiseerd; late responses worden na accountwissel genegeerd; herstel verkiest een nieuwere cloudversie boven een oudere pending snapshot. De browsertests simuleren offline/herstel en multi-accountgedrag; echte offline/cross-device tests tegen een gehoste Supabase-omgeving zijn niet uitgevoerd.
- De registratie- en loginfuncties gebruiken de door infrastructuur aangeleverde `cf-connecting-ip`. Dit moet bij eventuele hosting-/proxywijziging opnieuw worden gecontroleerd; vertrouw nooit rechtstreeks een door de browser aangeleverde `x-forwarded-for`-waarde.
- De leerlinguitleg is aanwezig vóór registratie: er is geen naam/e-mailadres nodig, de code wordt één keer getoond en zonder leerlingcode én pincode kan het profiel niet worden hersteld. De code heeft een kopieerknop; bij verlies is er geen herstelroute.
- De technische backend en beide leerlingmigraties zijn op 19 december 2026 met expliciet akkoord uitgerold naar het bestaande productieproject. De private rate-limit-tabellen zijn nu aanvullend met RLS afgeschermd. Een betaald testproject is niet aangemaakt. De learner-UI is op 19 december 2026 via PR #83 samengevoegd en GitHub Pages is daarna succesvol gepubliceerd. Hosted registratie/login/verwijdering en synchronisatie tussen twee geïsoleerde browserprofielen zijn tegen productie getest.
- **Niet uitvoeren zonder afzonderlijk akkoord:** PR #69 samenvoegen/publiceren, de Postgres-versie upgraden of verdere productieconfiguratie-/databasemutaties uitvoeren.

## Voorstel benchmark (nog niet geïmplementeerd)

Privacy-uitgangspunt: vergelijkingen blijven pseudoniem en geaggregeerd; geen namen, leerlingnummers, individuele codes of herleidbare ranglijsten. Alleen passende, beperkte safeguards en begrijpelijke uitleg zijn nodig.

- Vergelijking uitsluitend met geaggregeerde scores voor dezelfde havo/vwo-categorie en dezelfde oefenstof; geen openbare individuele ranglijst.
- Een benchmark wordt pas getoond bij een voldoende grote groep. Voorlopig ontwerpcriterium: minimaal 10 profielen in de aggregate; dit is een technische startwaarde, geen definitief privacybeleid.
- Toon een begrijpelijke referentie (bijvoorbeeld gemiddelde score en/of bandbreedte), met toelichting op aantal deelnemers en beperkte vergelijkbaarheid wanneer oefenstof of zelfbeoordeling verschilt.
- Geen leerlingcode, account-ID, antwoorden van individuele deelnemers of exacte individuele posities aan anderen beschikbaar stellen.
- Eerst bepalen hoe scores valide vergelijkbaar zijn (zelfbeoordeling versus automatisch beoordeelbare antwoorden) en een passende eenvoudige bewaartermijn.

## Rollback en huidige scheiding

- De learner-UI en clientintegratie zijn via PR #83 geïntegreerd in `main`; GitHub Pages is na de merge succesvol gepubliceerd. De backendmigraties en drie learner Edge Functions staan op het bestaande productieproject.
- De Supabase-backend staat op de bestaande productieomgeving: migraties `20261219100220` en `20261219140427` en de drie learner Edge Functions zijn uitgerold. De RLS-status van beide private rate-limit-tabellen is na uitrol afzonderlijk in de productiecatalogus geverifieerd.
- De leerlingprofiel- en voortgangstabellen bevatten bij de laatste productiecontrole geen records. Verwijder de migratie, tabellen of functies niet automatisch; een latere accountaanmaak maakt een rollback potentieel gegevensdestructief.
- Een backendrollback of uitrol van de RLS-vervolgmigratie vereist afzonderlijke beoordeling van de productieomgeving en expliciete goedkeuring. De Postgres-upgrade en andere niet-gerelateerde Supabase-instellingen blijven buiten scope.

- Extra accountisolatie-review: een vertraagde cloud-read tijdens het wisselen van profiel kon na terugkomst oude voortgang in de gedeelde lokale state plaatsen. In commit `65d7cb374268430f2edffe334627c94a1bdf2849` is herstel nu gebonden aan de oorspronkelijke user-id en stopt het na elke asynchrone stap zodra die sessie niet meer actief is. Regressieasserties toegevoegd in `def2cc4eb1dc404f2ce02ec8be3a038e3899c046`. CI-run `49917561358` op de daaropvolgende handover-head is **completed / success**.

- Security-review accountaanmaak en verwijdering: code/PIN-fouten worden in de browser generiek weergegeven; leerlingcodes worden cryptografisch willekeurig gemaakt; accountverwijdering vereist een geldige JWT, server-side controle van `app_metadata` en een bestaand leerlingprofiel. De registratie-RPC beschermt alleen aanmaak, niet inloggen. Er is geen eigen login-proxy/throttle geïmplementeerd; standaard Supabase Auth-limieten moeten in een testproject worden gecontroleerd, met bijzondere aandacht voor gelijktijdige klaslogins vanaf één school-IP. Geen productie-instellingen aangepast.


## Voortgang 17 december 2026

- Huidige branch-head `341fc2657bacdb3df00a2d46b79ac1628439638d`; PR #69 blijft draft/open en base `main` blijft `2b36531d3392ed280692557455245c71ee9d2d19`.
- GitHub Actions-run `49994118005` op de huidige head: **completed / success**. Hiermee is ook de laatste handover-update door de repository-workflow gevalideerd.
- Extra code-review van accountgebonden sync: per-vraag writes blijven geserialiseerd, offline queue-items zijn aan de oorspronkelijke user-ID gekoppeld en late restore-responses worden na profielwissel genegeerd. De test bewaakt deze invarianten statisch; netwerk-/Supabase-E2E blijft open.
- Geen productie-Supabase migratie of function deployment uitgevoerd. Volgende belangrijke grens blijft echte Auth/RLS/synchronisatietests in een afzonderlijk Supabase-testproject, plus toetsing van login-throttling bij gelijktijdige klaslogins.


## Handover opschoning 17 december 2026

- Laatste handovercommit `c6de93e919b3ab5bd1932fe70179e5fa9c89f658` is gevalideerd door Actions-run `50014891620` (**completed / success**). De branch-head is na deze run documentatie-only; geen codewijzigingen sinds de laatst geslaagde codevalidatie `18f9db7fd0ccd3bba2a93b26350f37dee6d49843` / run `49991892220`.
- Bij het aanvullen van dit document zijn oudere CI-notities niet verwijderd; de bovenste Status-sectie en dit laatste blok geven de actuele stand. Oudere regels over CI die nog “moet terugkomen” slaan op de toenmalige head en zijn historische context.
- PR #69 blijft draft/open. `main` en productie-Supabase zijn niet aangepast.


## CI en review 17 december 2026 — vervolg

- Branch-head `6dcb8ee120064bb21f170934eb3bccd87748bc62` is door GitHub Actions-run `50016052787` gevalideerd: **completed / success** (`Validate website`).
- Gecontroleerd: migratie-RLS policies, server-side profielprovisioning, learner-role in `app_metadata`, origin allowlist, signup-limiet en delete-flow. Geen productieconfiguratie of productie-Supabase aangepast.
- Browsercode en statische tests bewaken de account-/sessiebinding bij sync, per-vraag serialisatie, pending writes en late restore. Dit blijft regressiedekking op code-niveau, geen echte Auth/RLS/cloud E2E.
- Open risico's blijven: Supabase Auth rate-limit voor PIN-login vanaf gedeeld school-IP verifiëren; code-enumeratie en foutieve PIN-aanvallen in een geïsoleerde omgeving testen; SQL-migratie en Edge Functions daar werkelijk uitvoeren; cross-device/offline/accountwissel/deletion E2E testen.
- Volgende stap: uitsluitend in een aparte Supabase-testproject de migratie en functions deployen en de genoemde flows testen. Productieproject `xhlkjruauimxrjyvqiac` blijft ongemoeid; PR #69 blijft draft/open en `main` ongewijzigd.


## Auth-limieten nader gecontroleerd 17 december 2026

- Supabase Auth-documentatie bijgewerkt 4 december 2026 noemt voor `/auth/v1/token` (password-login inbegrepen) standaard **150 verzoeken per 5 minuten per IP**, met burst-capaciteit tot 30; de instelling is aanpasbaar. Dit is dus niet de eerder genoteerde 30 per 5 minuten voor deze tokenroute. De effectieve productieprojectinstelling is nog niet uit het Dashboard geverifieerd. Bron: https://supabase.com/docs/guides/auth/rate-limits
- Dit is een gedeelde IP-limiet voor directe browserlogin. Een klas met veel gelijktijdige loginpogingen kan de burst-limiet raken, en een aanvaller kan codes/PINs proberen binnen de projectlimiet. Supabase noemt ook CAPTCHA-ondersteuning voor signup/signin; dat kan worden onderzocht als mitigatie, maar is nog niet geconfigureerd. Bron: https://supabase.com/docs/guides/auth/auth-captcha
- Dit verandert niets aan de registratie-Edge-Functionlimiet (100 accountaanmaken per uur per IP-hash); die beschermt de login niet.


## Loginlimiet en gratis plan — vervolg 17 december 2026

- De gebruiker wil de Supabase Auth-limiet zo hoog mogelijk instellen binnen de gratis mogelijkheden, om te voorkomen dat een klas bij gelijktijdige loginpogingen wordt geblokkeerd.
- De actuele Supabase-documentatie bevestigt dat de `/auth/v1/token`-limiet (150 verzoeken per 5 minuten per IP als standaard) instelbaar is via **Authentication → Rate Limits** of de Management API. De documentatie noemt geen expliciet maximum per plan; het maximum moet daarom door de Dashboard-validatie/API op het project worden vastgesteld. Bron: https://supabase.com/docs/guides/auth/rate-limits en https://supabase.com/docs/guides/auth/rate-limits/change
- De limiet verhogen helpt gedeelde school-IP's, maar maakt PIN/code-raden ook makkelijker. De code is willekeurig en PIN's worden op eenvoudige patronen gecontroleerd, maar dit is geen volwaardige bescherming tegen brute force. Login-throttling per leerlingcode (naast de globale IP-limiet) en misbruiktests blijven aanbevolen.
- Er is geen Supabase-instelling gewijzigd: de enige zichtbare omgeving is productieproject `xhlkjruauimxrjyvqiac`, terwijl leerlingprofielen/registratie nog niet zijn uitgerold. De wijziging wordt vóór productie in een testomgeving of via de projectconfiguratie gecontroleerd; productieconfig blijft onaangeroerd totdat de feature klaar is.
- Gratis plan: op basis van de geraadpleegde documentatie is geen afzonderlijke Auth-rate-limit-toeslag genoemd. Wel moet de exacte toegestane waarde en eventuele planbeperking in het Dashboard worden bevestigd; geen ongedocumenteerd maximum aannemen.


## Auth-rate-limit vervolgcheck 17 december 2026

- De actuele Auth-rate-limit-tabel bevestigt: password login via `/auth/v1/token` staat standaard op 150 requests per 5 minuten per IP, burst tot 30; de limiet is instelbaar. Dit is niet de 30/5-minutenlimiet voor signup/OTP-gerelateerde routes. Bron: https://supabase.com/docs/guides/auth/rate-limits
- Supabase beschrijft het wijzigen via Dashboard → Authentication → Rate Limits of Management API. De documentatie geeft geen algemeen maximum of gratis-plan cap voor deze instelling; de projectconfig/Dashboard moet de toegestane waarde bevestigen. Bron: https://supabase.com/docs/guides/auth/rate-limits/change
- Free-planoverzicht noemt 50.000 MAU en onbeperkt totaal aantal Auth-users, maar geen afzonderlijk Auth rate-limit maximum. Dat betekent niet dat onbeperkt hoge requestlimieten zonder misbruik- of stabiliteitsrisico zijn toegestaan. Bron: https://supabase.com/pricing
- Gewenste aanpak: vóór productie, in Dashboard/API de hoogste door Supabase geaccepteerde limiet voor token/login bepalen en zo instellen als passend voor klassikaal gebruik. Geen limiet wijzigen op de enige zichtbare productieomgeving zolang leerlingprofielen nog niet uitgerold zijn.
- Verhoogde globale IP-limiet lost klaslogin-burst-problemen op, maar verlaagt de drempel voor brute-force op leerlingcode/PIN. CAPTCHA op sign-in en een aanvullende accountgerichte throttling moeten worden beoordeeld; geen van beide is nu geconfigureerd of als getest te beschouwen.


## CAPTCHA-implementatie nader onderzocht — 17 december 2026

- Supabase ondersteunt CAPTCHA (hCaptcha of Cloudflare Turnstile) voor sign-in, signup en password reset. De projectinstelling wordt in Dashboard → Authentication → Bot and Abuse Protection aangezet en vereist de provider-secret.
- De JavaScript Auth-client ondersteunt expliciet `options.captchaToken` bij `signInWithPassword`; dus CAPTCHA kan aan de huidige code/PIN-login worden toegevoegd zonder de leerlingcode-authflow om te bouwen.
- Daarvoor zijn wel een zichtbare CAPTCHA-widget/sitekey, tokenstate, token meesturen en challenge reset/afhandeling nodig. De sitekey en secret zijn project-/providerconfiguratie en moeten nog door de eigenaar worden aangemaakt; geen sleutels of instelling zijn nu beschikbaar of geconfigureerd.
- Belangrijke deployment-waarschuwing: zodra CAPTCHA op Supabase Auth wordt ingeschakeld, moeten alle getroffen Auth-flows worden getest en van tokens worden voorzien. Alleen login aanpassen kan registratie/reset of andere auth-flows blokkeren. De huidige leerlingregistratie maakt users server-side via Admin API, maar automatische login doet daarna direct `signInWithPassword`; die login moet dus CAPTCHA-token kunnen krijgen.
- Geen codewijziging of productieconfiguratie uitgevoerd. Volgende veilige stap is eerst keuze van provider en sitekey/secret regelen, daarna widget + token in de learner login integreren en alle betrokken Auth-routes testen in een geïsoleerde omgeving. Bron: https://supabase.com/docs/guides/auth/auth-captcha en https://supabase.com/docs/reference/javascript/auth-signinwithpassword


## Review vervolg 17 december 2026 — login- en accountflows

- Code opnieuw nagekeken op branch `feature/leerlingprofielen-voortgang`: leerling-auth gebruikt een aparte Supabase client storageKey (`bioscope-learner-auth`), login geeft voor onjuiste code/PIN één generieke fout, en de delete-Edge Function verifieert de Bearer-JWT met Auth `getUser()`, controleert server-beheerde `app_metadata` + profielrecord en verwijdert daarna uitsluitend het ingelogde user-ID. Service-role key komt niet in browsercode of responses terecht.
- Registratie maakt eerst een server-side Auth user aan en daarna het profielrecord; bij profielinsert-fout wordt het aangemaakte Auth user verwijderd. De codecollision retry is begrensd tot vier pogingen. De signup-slot wordt vóór provisioning verbruikt, dus mislukte provisioning telt ook mee in de IP-limiet (veilig tegen onbeperkt retries, mogelijk enkele false throttles bij backendstoring).
- De leerlinglogin heeft geen CAPTCHA-token ondersteuning in de huidige UI. CAPTCHA kan technisch via Supabase JS `signInWithPassword({email,password,options:{captchaToken}})` worden aangeleverd, maar zonder gekozen provider/sitekey en bijbehorende Dashboard-secret kan dit niet correct of veilig worden geactiveerd. Geen provider kiezen namens de gebruiker, geen placeholder-key in code zetten.
- Code-review en statische tests zijn geen dynamische securitytest. Nog nodig: in aparte testomgeving verkeerde PIN, accountenumeratie, login burst vanaf gedeeld IP, CAPTCHA flow, delete van eigen versus ander profiel, en RLS direct via client testen.
- Deze reviewronde heeft geen applicatiecode gewijzigd; handover-only commit. PR #69 blijft draft, main en productie-Supabase ongemoeid. CI op de nieuwste handovercommit is nog niet teruggekomen.


## Account deletion race review — 17 december 2026

- Review vond dat de definitieve verwijderactie bestaande debounce-timers of voortgangswrites niet eerst stopte. Een timer/write kon daardoor na accountverwijdering alsnog een lokale pending-rij aanmaken of een mislukte upload melden.
- In de browserflow zijn nu alle uitgestelde sync-timers geannuleerd en actieve write-ketens afgewacht vóór de server-side accountverwijdering. De actieve user-ID wordt na het wachten opnieuw gecontroleerd; bij sessiewissel wordt de verwijderactie afgebroken. Lokale pending data blijft behouden als de serververwijdering mislukt.
- Statische regressieasserties toegevoegd voor deze volgorde. Dit is code-/CI-validatie, geen echte Auth- of cloud-sync E2E-test.


## Direct local queue durability — 17 december 2026

- Review vond dat de cloud-sync 500 ms debounce pas daarna een accountgebonden pending-rij op localStorage zette. Bij tab sluiten/netwerkverlies vóór het aflopen van die timer kon een verse wijziging lokaal in de oefenstate staan, maar nog niet in de herstelqueue voor cloudsync.
- `queueLearnerProgressSync` schrijft nu direct een snapshot van het antwoord, de zelfscore en het tonen van het antwoordmodel naar de pending queue van de actieve user-ID; alleen de netwerk-upsert blijft 500 ms gedebounced. Daardoor kan een volgende login de wijziging alsnog synchroniseren als de tab vroeg wordt gesloten of de verbinding uitvalt.
- Statische regressieasserties controleren dat snapshot lokaal vóór de timer wordt gezet en accountgebonden is. Geen echte browser-close/offline E2E-test uitgevoerd.


## Uitloggen en lopende sync — review 17 december 2026

- Uitloggen cancelt nu de nog uitgestelde 500ms-sync timers en wacht de reeds gestarte voortgangswrites af voordat de lokale Auth-sessie wordt beëindigd. De lokale accountgebonden pending-queue blijft intact; mislukte of nog niet gesynchroniseerde wijzigingen kunnen dus bij een volgende login opnieuw worden aangeboden.
- De handler controleert na het wachten of hetzelfde leerlingprofiel nog actief is, en gebruikt `signOut({scope:"local"})` zodat alleen de huidige browser-/apparaatsessie wordt beëindigd. Foutmeldingen tijdens uitloggen worden afgehandeld en de knop wordt altijd weer vrijgegeven.
- Statische regressieasserties toegevoegd voor timerannulering, writes afwachten, sessie-ID-check en lokale sign-out. Dit is geen echte Supabase/Auth E2E-test.


## Auth-sessie opruimen bij verkeerd accounttype — review 17 december 2026

- Wanneer password-login lukt maar het account niet als BioScope-leerlingprofiel wordt geaccepteerd, wordt de Auth-sessie nu lokaal beëindigd (`signOut({scope:"local"})`) in plaats van de standaard globale sign-out. Zo wordt niet onbedoeld de sessie op andere apparaten ingetrokken.
- Statische regressiecheck toegevoegd. Auth-flow blijft ongetest tegen een geïsoleerde Supabase-omgeving.


## Concurrente login en profielactivatie — 17 december 2026

- Review vond een resterende race: bij twee overlappende async profielactivaties kon een oudere Auth-/profielquery later terugkomen en de lokale leerlingstatus opnieuw instellen, ondanks een nieuwere activatie.
- activateLearnerSession() gebruikt nu een oplopend activatietoken. Na elke Auth- en profielquery wordt gecontroleerd of de activatie nog de nieuwste is; verouderde resultaten wijzigen de sessiestatus niet. Ook na voortgangsherstel wordt de activatie alleen als geldig gerapporteerd als dezelfde token en user nog actief zijn.
- signInLearner() heeft nu een eenvoudige exclusieve aanmeldlock, zodat gelijktijdige password-login requests niet parallel de gedeelde Supabase Auth-sessie kunnen veranderen. De lock wordt via finally altijd vrijgegeven.
- Statische regressieasserties toegevoegd voor tokeninvalidatie, check vóór sessie-mutatie en de loginlock. Geen dynamische Auth/E2E-test; hiervoor blijft een geïsoleerd Supabase-project nodig.
- Codecommit: f840acdab40fca2fdf4cdcbd39f8cb3e7a325f61; testcommit: b8efe2324220efcc8bac64747ba5636177e57bd6. PR #69 blijft draft; main en productie-Supabase zijn niet gewijzigd.


## Stale activatie en lokale Auth-signout — 17 december 2026

- Vervolgcontrole vond een kleine maar relevante nevenrace: een profielactivatie die door een nieuwere activatie ongeldig was geworden, kon `false` teruggeven; de login-handler deed daarop onvoorwaardelijk lokale sign-out. Daardoor kon een oudere flow de nieuwere Auth-sessie opruimen.
- De login-handler bewaart nu de activatiegeneratie vóór de profielcontrole en voert lokale sign-out alleen uit als precies die activatie zelf ongeldig werd en er geen nieuwere activatie is gestart. Bij een verouderde flow wordt de actuele sessie niet aangeraakt.
- Statische regressiecheck toegevoegd. Geen dynamische Auth-test uitgevoerd.
- Codecommit: 3334c166b08638417fe9d1cf48910b9d962bff31; testcommit: 45d2abbb0612569a3c6207458001e54dcc365aab.


## Sync-status correctie (2026-12-17)
- `persistLearnerQuestion()` geeft nu `false` terug bij een Supabase-upsertfout (pending lokale kopie blijft behouden) en `true` bij een geslaagde write.
- `restoreLearnerProgress()` telt mislukte pending-queue writes en toont dan expliciet dat een deel lokaal bewaard is maar nog niet cloud-synced. Voorheen meldde de restore aan het eind onvoorwaardelijk dat alles gesynchroniseerd was, ook als een upsert faalde.
- Regression assertions toegevoegd in `tests/learner-profiles-test.mjs`.
- Commit(s): `9eb04c843a715b4b783e67fd9a2b88bff3e7764f` (app), `ad31ef7368d2b471dc629400ad455951df5fc81b` (test).
- Nog uit te voeren: CI resultaat op deze branch-head controleren; echte Supabase/RLS/Auth- en multi-device tests blijven geblokkeerd totdat een geïsoleerde testomgeving beschikbaar is. Productieproject niet gewijzigd.


## Late queued write account-isolation guard (2026-12-17)
- `persistLearnerQuestion()` now checks that its captured learner ID is still the active session immediately before a queued upsert and again after its response. A write that waited in the per-question chain can no longer accidentally send/update UI after an account switch.
- Added static regression assertions in `tests/learner-profiles-test.mjs`.
- Commits: app `8ce3ff097c38dac59942f1985449bc93cd95d10a`; tests `2c24a0c992c3dfdba533fc09f3bea57d1121a411`.
- No production Supabase changes; isolated end-to-end account-switch and network-race tests still required.


## Gastvoortgang import: gedeeltelijke sync en sessie-isolatie — 17 december 2026

- Review vond dat het importeren van gastvoortgang na profielaanmaak weliswaar iedere vraag naar de cloud probeerde te schrijven, maar de resultaten negeerde en daarna geen foutstatus gaf. Een mislukte upload bleef in de accountgebonden lokale pending queue staan, maar kon stilzwijgend als volledig geïmporteerd worden ervaren.
- `mergeGuestPracticeIntoLearner()` bewaart nu de user-ID waarmee de merge begon, stopt vóór/na iedere async write zodra de actieve sessie verandert, en telt mislukte writes. Gastantwoorden blijven lokaal in de actieve profielstate en de pending queue behouden; de functie rapporteert nu expliciet een gedeeltelijke sync.
- Na registratie met gastvoortgang toont de UI bij cloudfouten een duidelijke melding dat de voortgang lokaal is overgenomen en later opnieuw kan worden gesynchroniseerd. De gastback-up wordt niet automatisch verwijderd, zodat een mislukte sync geen herstelbron kwijtraakt.
- Statische regressieasserties toegevoegd voor accountbinding, stop bij profielwissel, foutteller en de statusmelding. Dit is geen browser-/Supabase E2E-test.
- Codecommit: `e9a2d2b7c6ce477ad6724fdc2a2b8ece20ec1764`; testcommit: `3d8639ad7a4d3b27b93107584de998873e107932`. Handover bijgewerkt; PR #69 blijft draft/open, `main` en productie-Supabase zijn ongemoeid.


## Loginstatus na voortgangsherstel — 17 december 2026

- Review vond dat de login-submit-handler na `signInLearner()` altijd de status “Je voortgang wordt opgehaald” zette. `activateLearnerSession()` had op dat moment het herstel al uitgevoerd en de eindstatus (volledig gesynchroniseerd of gedeeltelijk lokaal) ingesteld; de handler overschreef die juiste uitkomst dus met een verwarrende tussenstatus.
- De onterechte statusoverride is verwijderd. De eindstatus van het voortgangsherstel blijft nu zichtbaar na login. Regressieassertie toegevoegd.
- Appcommit: `00fcc79eb7f30fba4ae50bf089df28419a0b27aa`; testcommit: `b9f1b78b6784f59f499de64adeb727af2756708f`. Geen browser-/Supabase E2E-test uitgevoerd; PR #69 blijft draft, main en productie-Supabase ongemoeid.


## Provisioning rollback foutafhandeling — 17 december 2026

- Review van de registratie-Edge Function vond dat een mislukte profielinsert wel een Auth-user-delete startte, maar het resultaat van die opruimactie negeerde. Bij een dubbele backendfout kon daardoor een Auth-account zonder profiel achterblijven zonder operationele melding.
- De rollback controleert nu expliciet de delete-fout. Bij mislukte cleanup wordt een beperkte foutmelding teruggegeven (zonder backenddetails) en wordt de user-ID plus foutoorzaak server-side gelogd voor onderzoek. Bij geslaagde cleanup blijft de bestaande generieke foutmelding gelden.
- Statische regressieasserties toegevoegd voor gecontroleerde cleanup, logging en veilige foutrespons.
- Codecommit: `9d4cd66ebee1f75235a21ef2c2599c33ca50803c`; testcommit: `f7f52330ad88028e431ef24205229021a017882d`.
- Branch-head gecontroleerd: `f7f52330ad88028e431ef24205229021a017882d`. Voor deze push is nog geen Actions-run teruggekomen. Geen productie-Supabase wijziging; PR #69 blijft draft/open en `main` blijft onaangeroerd.


## Registratie rollback logging verfijnd — 17 december 2026

- De regressietest controleert aanvullend dat een mislukte provisioning-rollback zowel de oorspronkelijke profielinsert-fout als de Auth-cleanup-fout server-side vastlegt, zodat beheerdiagnose mogelijk is zonder gevoelige PIN-informatie.
- Testcommit: `bc14bd863fc022fbe5a1cb3caecc831dbcb29978`; handover bijgewerkt.
- Branch-head: `bc14bd863fc022fbe5a1cb3caecc831dbcb29978`. CI-resultaat nog niet teruggekomen; geen productie- of main-wijziging.


## Signup request validation review — 17 december 2026

- De registratie-Edge Function weigert nu verzoeken met een niet-JSON Content-Type vóór het parsen of aanmaken van een Auth-account, met HTTP 415 en een generieke Nederlandstalige melding. Dit maakt het API-contract explicieter en voorkomt dat niet-passende payloads het provisioningpad bereiken.
- Statische regressieasserties toegevoegd voor de content-typecontrole en foutrespons.
- Codecommit `f71f656b5dd5a28608440fd132cc3d4f5510da84`; testcommit `76dd856b49659041b5e0e6db197e6cf8c91b6fb7`. CI op deze nieuwe head nog niet bevestigd.
- Geen productie-Supabase wijzigingen; PR #69 blijft draft/open en `main` blijft onaangeroerd. Dit is geen vervanging voor dynamische Auth-/RLS-tests in een aparte testomgeving.


## Signup Content-Type regression assertion correction — 17 december 2026

- Bij controle van de nieuwe testasserties bleek de regexnotatie voor `application/json` te complex/overescaped. De asserts zijn vereenvoudigd naar een directe controle op de `includes("application/json")`-guard en HTTP 415, zodat de testbron syntactisch robuust blijft.
- Testcommit `8c83513c6c7b738a746022d3f142cd71dcedf2a6`. CI op deze head nog niet bevestigd.
- Geen applicatiegedrag of productieconfig aangepast; PR #69 draft, `main` en productie-Supabase ongemoeid.


## SQL/RLS regressietest uitbreiding — 17 december 2026

- De statische tests bewaken nu expliciet dat beide leerlingtabellen RLS aan hebben, publieke/anon toegang is ingetrokken, profielrecords niet client-side aangemaakt of aangepast kunnen worden, voortgang alleen door de eigen geauthenticeerde leerling met een bestaand profiel toegankelijk is, en anonieme/admin/teacher sessies worden uitgesloten.
- Ook worden service-role-only rechten op de signup-limiter-RPC, de transactionele advisory lock en de databasegrens van 100 registratiepogingen per IP-hash per uur gecontroleerd.
- Testcommit: `ed8af75c96444a31bc7a21dccbc15a45c23d2c7e`. Dit zijn source-level regressieasserties; geen live PostgreSQL/RLS exploit- of Auth-test.
- Review blijft: globale Auth password-login limiter is gedeeld per IP; leerlingcode/PIN-login heeft geen aparte accountgerichte lockout of CAPTCHA. Dat vraagt om geïsoleerde Auth-tests en zorgvuldig afwegen van klassikale burst tegen PIN-raden. Geen production rate-limit instelling gewijzigd.


## Loginfoutmelding en account-enumeratie — 17 december 2026

- Statische regressietest bevestigt nu dat onjuiste leerlingcode en pincode dezelfde generieke foutmelding tonen, en dat ruwe Supabase Auth-foutdetails niet rechtstreeks aan leerlingen worden getoond.
- Testcommit: `e6c8cbfe543cde06ee19c79cebe2d12006116032`.
- GitHub Actions `Validate website` op handovercommit `451c924d5364172adeecffbe948979eed9c92f57` startte (run 50104957365) met jobs queued; bij laatste controle nog geen resultaat. Nieuwe testcommit heeft eigen CI-run nodig.
- Deze asserties controleren UI-broncode, niet of Supabase Auth zelf dezelfde response-/timingkarakteristiek heeft voor onbekende code versus fout PIN. Dat blijft een testpunt in geïsoleerde Auth-omgeving.


## Login met gastvoortgang: undefined user-referentie — 17 december 2026

- In een code-review van de registratie-/loginflow vond ik een fout in `signInLearner()`: na succesvolle profielactivatie controleerde de optionele gastvoortgangsmerge `learnerUserId!==user.id`, terwijl `user` daar niet in scope was. Registratie kon daardoor het profiel wel aanmaken en de leerlingcode tonen, maar automatisch inloggen met gastvoortgang kon eindigen in een ReferenceError.
- Opgelost door het actieve learner-ID vóór de merge vast te leggen en daarna tegen die vastgelegde ID te controleren. Dit bewaart de sessie-isolatie en gebruikt geen Auth-user object buiten scope.
- Appcommit: `da6df177d9606b87bc1d4d51c3dd5f7546f26ef9`; regressietestcommit: `0882331271c2aeae3e71115de92029792a6b9596`.
- Nog niet door CI of een browser-E2E bevestigd; de statische assert controleert dat de foutieve referentie weg is en de ID-guard aanwezig blijft.


## Delete-account endpoint: JWT target binding — 17 december 2026

- Statische regressietests uitgebreid: delete endpoint moet eerst Bearer-token via Auth `getUser()` valideren, profiel lookup en Admin delete uitsluitend op het door Auth geleverde `user.id` uitvoeren, en anonieme/non-learner/admin/teacher accounts afwijzen.
- Test controleert ook dat de endpoint geen request-body/user-ID accepteert en het user-ID niet terugstuurt in de response; zo blijft de delete-target uitsluitend de server geverifieerde sessie.
- Testcommit: `73ed67fa7a3e3bc38734c5d9893c4ffdb679f7ab`. Source-level tests, geen daadwerkelijke tokenmanipulatie-/Auth E2E.
- PR #69 blijft draft/open. Geen main, deployment of productie-Supabase-config aangepast.


## Regressietest syntaxfix — 17 december 2026

- Bij vervolgcontrole van `tests/learner-profiles-test.mjs` bleek `const signInSource` tweemaal in hetzelfde top-level script gedeclareerd. Dit veroorzaakt een JavaScript SyntaxError vóórdat de assertions worden uitgevoerd; eerdere beschrijvingen van die tests mogen dus niet als geslaagd uitvoeringsbewijs worden gelezen.
- De dubbele declaratie is verwijderd; de aanvullende assertions voor de registratie-/gastvoortgangslogin zijn behouden.
- Testfixcommit: `276c457dd05860d80eb3222b106dde0d33ca6e92`. CI op deze commit moet nog worden gecontroleerd. Geen applicatiecode, main of productie-Supabase gewijzigd.


## CI vervolg: verouderde pending-queue assertie — 17 december 2026

- Actions-run `50124979673` op handover-head `d9ec3488630ed9c7753bce035f46c71982bccd23` is afgerond. Browserjobs `practice-browser`, `admin-browser`, `homepage-browser` en `browser-practical` zijn **success**; job `validate` faalde in `tests/learner-profiles-test.mjs` op een verouderde regex die restore-code verwachtte zonder `pendingSyncFailed`-tracking.
- De actuele implementatie bevat `const pending=readLearnerPending(); let pendingSyncFailed=false; for (...)` en is inhoudelijk uitgebreider dan de assertion. De test is bijgewerkt om die actuele vorm te controleren.
- Testfixcommit `41f3315e626e505fc258230b36369db8a7dcce80`; CI op deze nieuwe head is nog niet teruggekomen. Geen appcode, `main`, PR-merge of productie-Supabase wijziging.
- Eerstvolgende actie: CI op deze head controleren; bij volgende mismatch de assertion toetsen aan actuele implementatie, niet de functionaliteit terugzetten naar oude code om testregex te laten slagen.


## Extra review — registratiecode-collision en actuele CI (17 december 2026)

- Extra review ontdekte dat registratiecode-collision retry eerder op een breed tekstfragment `already` vertrouwde. Dat kon een andere Auth-fout ten onrechte als codebotsing classificeren en vier keer opnieuw proberen. Dit is aangescherpt in commit `73762b965c3a3159593617e69c2c7e72276f00d4`: alleen Auth-code `email_exists` of expliciete duplicate-email foutteksten triggeren nu een retry; overige Auth-fouten geven direct een generieke provisioningfout.
- Statische regressieassertie toegevoegd in commit `80ad52a7333bb7d517f04955f5e9e53f9b500b69`.
- De vorige learner CI-run `50126400128` was geannuleerd en valideerde de feature niet. De actuele branch-head na deze reviewwijzigingen moet opnieuw volledig door Actions worden gevalideerd; succes is nog niet vastgesteld.
- PR #69 blijft open/draft. `main` en productie-Supabase zijn niet aangepast.

- De CI op commit `3d4977f` haalde alle site-, oefenset- en vier browser/praktijkchecks, maar de learner-test stopte op een syntaxfout in de nieuw toegevoegde assert (literal `\\n` in testbron). Deze testregel is hersteld in `04b6f0d7359a9ea2bbdef3111204b3ce21f713e2`; opnieuw uitvoeren is noodzakelijk. De mislukking was in de regressietest zelf, niet een runtime- of Auth-integratiefout.


## Learner-regressietest newlinefix — 17 december 2026

- CI-run `50132495797` op branch-head `72dd80fd1add14be6db00df31c3aff069dbbe423` faalde nog steeds bij het parsen van `tests/learner-profiles-test.mjs`: de eerdere fixcommit had de letterlijk ingevoegde `\\n`-tekens niet omgezet naar echte regels. Site-/oefensetvalidatie en alle vier browser-/praktijktests slaagden; alleen de learner-test stopte vóór uitvoering.
- Testbestand nu opnieuw gecorrigeerd in commit `643bc2ca10ee6a8e373533545c8d6354c0c4feba`; de vier duplicate-email assertions staan als afzonderlijke geldige JavaScript-regels. CI op deze commit moet nog worden gecontroleerd.
- Geen applicatiecode gewijzigd; PR #69 blijft draft, `main` en productie-Supabase ongemoeid. Auth/RLS/cloud E2E blijft open.


## Learner test regex assertion correction — 17 december 2026

- CI-run `50136176869` op head `0f2a23b726b5aabb5a731bcea8e0618be5f02693`: site-/oefensetvalidatie en homepage-, admin-, practice- en praktische browserchecks slaagden. Learner-test faalde bij parsing van de nieuwe assert met `SyntaxError: Invalid regular expression flags`; dit was testregex-syntax, niet een falende account-runtimecheck.
- De fragiele regexassertie is vervangen door een directe `edge.includes(...)`-controle op de exacte duplicate-email retry-regel in commit `9520907d8be21a5a58d3251558ff207909fe0efe`. CI op deze commit moet nog worden gecontroleerd.
- Geen applicatiecode gewijzigd; PR #69 blijft draft, `main` en productie-Supabase ongemoeid. Auth/RLS/cloud E2E blijft open.


## CI vervolg: verouderde sign-out regressieassertie — 17 december 2026

- Actions-run `50138175926` op head `76617184620106fe18cec00253b14d4ce1b3a3a3`: alle sitevalidatie, oefensetvalidatie en vier browser-/praktijktests geslaagd. Alleen learner-regressietest faalde op een verouderde assertion die nog de eerdere onvoorwaardelijke lokale sign-out verwachtte.
- De actuele loginflow gebruikt `activationBefore` en voert `signOut({scope:"local"})` alleen uit wanneer de mislukte activatie zelf de nieuwste generatie is; zo raakt een oudere concurrent niet de nieuwere sessie. Testassertie bijgewerkt naar de actuele guarded flow.
- Testcommit `eb115ff1e76171d9ff18d19595bbcbd124bc49e4`. CI op deze commit moet nog worden gecontroleerd. Dit was test/assertion mismatch, geen bewezen Auth-runtimefout.
- PR #69 blijft draft/open. `main` en productie-Supabase ongemoeid; Auth/RLS/cloud E2E blijft open.


## CI vervolg: tweede verouderde assertion — 17 december 2026

- PR-run `50146424388` op `7deb9942` is mislukt in de learner-test; alle overige validatie en browserjobs slaagden. De test faalde op nog één regexassertion die letterlijk `error\\?\\.code` probeerde te matchen, terwijl de edge-functie geldige optional chaining `error?.code` bevat. Dit was testsyntax/escaping, geen runtimefout.
- Assertion vervangen door een eenvoudige exacte source-check (de expliciete duplicate-email check was al elders in de test afgedekt). Fix commit `7fd1c6222ca3cfabb2a4267c4c93d50719f82e68`.
- CI opnieuw afwachten op de actuele branch-head. PR #69 draft; geen merge, main of productie-Supabase wijziging.


## Extra regressiedekking formulieren — 17 december 2026

- Learner-test uitgebreid met statische checks voor numerieke 8–12-cijferige PIN-invoer en herhaling, password/autofill-attributen, vaste 10-karakter leerlingcode, toegankelijke live-status en verborgen one-time code notice.
- Testcommit `7006a2cfb7e239f9697c99c4a8ca5bfc696ed110`. CI op deze wijziging nog controleren.
- Geen productcode, Supabase-migratie of productieconfiguratie aangepast in deze stap.


## CI vervolg: RLS assertion haakjes — 17 december 2026

- Actions-run `50154141493` op head `722bb46d` faalde alleen in learner-test. De SQL-migratie bevatte de juiste RLS-expressie; de testregex miste de sluitende haak na `auth.jwt()` en matchte daardoor de geldige expressie niet.
- Regex in `tests/learner-profiles-test.mjs` gecorrigeerd in commit `48ecd8efc9002c89ff8a1d694f1977680070f3cc`. Dit is opnieuw een testassertiecorrectie; geen applicatiecode of migratie gewijzigd.
- Nieuwe CI op deze branch-head moet nog worden gecontroleerd. PR #69 blijft draft; `main` en productie-Supabase ongemoeid. Auth/RLS/cloud E2E blijft open.


## CI vervolg: verouderde activatietoken assertion — 17 december 2026

- Run `50156974076` op commit `2746b4ea` faalde in learner-regressietest; de overige sitevalidatie, oefensetvalidatie en browser-/praktijktests slaagden.
- De assertion eiste letterlijk `learnerActivationToken=0`, terwijl de bron de tokenincrement als `++learnerActivationToken` gebruikt. De test checkt nu alleen dat de generatie-token aanwezig is; de daaropvolgende assertions controleren de increment en stale-activation guards.
- Testfix commit `33c7fa023f287801179b9ac3656fbe909b8dc807`. CI opnieuw controleren. Geen productcode, SQL of productieconfiguratie gewijzigd; PR #69 blijft draft en Auth/RLS/cloud E2E is nog niet uitgevoerd.


## CI vervolg: verouderde repository scriptchecks — 17 december 2026

- Actions-run `50166466770` op `a6c1263d` heeft learner-regressietest en alle browser-/praktijktests groen. De validate-job faalt daarna bij `node --check` voor drie scriptpaden die niet bestaan in de huidige branch: `scripts/exam-score-override-utils.mjs`, `scripts/exam-interaction-type-utils.mjs` en `scripts/exam-publish-content.mjs`.
- Huidige branch-workflow `.github/workflows/validate-site.yml` controleert de aanwezige scripts; de workflow die in de PR-run is uitgevoerd bevat nog de oude extra checks (lijkt de workflowversie van base/main te gebruiken). `main` is niet aangepast. Dit CI-configuratieprobleem moet apart op main worden opgelost of na expliciete toestemming.
- Geen learner-appcode, migratie of Supabase-configuratie gewijzigd. PR #69 blijft draft. Auth/RLS/cloud E2E blijft open.


## Delete endpoint request-boundary review — 17 december 2026

- Vervolgreview van `bioscope-delete-learner-account`: de endpoint weigert niet-toegestane origins en methodes vóór privileged verwerking, accepteert alleen een Bearer-token als authenticatie, valideert de JWT via Supabase Auth `getUser()`, en bepaalt het deletetarget uitsluitend uit de geverifieerde `user.id`. Er is geen request-body of clientgestuurd target-account.
- Regressietest uitgebreid met source-level checks voor Origin-allowlist, POST-only contract, Bearer-header, beperkte CORS-methodes, `Vary: Origin` en minimale succesvolle delete-response.
- Testcommit: `6683da7200fa2c0c7ae93d080c639cdb7bf4b750`. Actions-resultaat op deze head moet nog worden gecontroleerd; dit zijn statische assertions, geen live JWT-/CORS-/delete-E2E.
- PR #69 blijft draft/open. `main` en productie-Supabase zijn ongemoeid. Volgende grens blijft testen op een aparte Supabase-omgeving.


## CI vervolg: delete-endpoint Bearer-regex assertion syntax — 17 december 2026

- Actions-run `50168724694` op commit `9f2cc7b791a165554a4d313cd1ae44f1699f17d8`: sitevalidatie, oefensetvalidatie en alle browser-/praktijktests slaagden. Learner-regressietest stopte vóór uitvoering op een ongeldige regexflagsyntax in de nieuwe Bearer-token assertion.
- Assertion omgezet naar eenvoudige source-stringchecks in testcommit `d1e6b1c6dcd4430e018379381f52d1a6fbe51cac`. CI op deze fix-head opnieuw controleren.
- Dit betreft uitsluitend de regressietestparser, niet een endpoint-runtimefout. Geen appcode, SQL, main of productie-Supabase gewijzigd; PR #69 blijft draft/open.


## CI resultaat na Bearer-assertion fix — 17 december 2026

- Run `50170374571` op commit `0fdd257477766719e7db5571254d4492238e9e98`: learner-regressietest slaagt nu volledig (`Learner profiles: UI, module syntax, RLS isolation and account provisioning checks passed.`). Websitevalidatie, oefensetvalidatie, homepage-, admin-, practice- en Examenverwerker-browserchecks zijn eveneens groen.
- Totale workflow blijft rood door de eerder beschreven stale `node --check`-lijst uit de base-workflow: `scripts/exam-score-override-utils.mjs` ontbreekt in de branch en geeft `MODULE_NOT_FOUND`. Dit staat los van de leerlingprofielwijzigingen. Niet op main aangepast.
- Aanvullende review: create/delete Edge Functions, SQL grants/RLS, PIN/code generatie, signup-IP-cap en voortgangsqueue gecontroleerd op source-niveau. Geen nieuwe concrete fout gevonden; echte Auth/JWT/RLS/database- en cross-device E2E blijven onbeproefd.
- Geen productieconfiguratie of migratie uitgevoerd. PR #69 blijft draft/open.


## CI op handover-head 4376fd3 — 17 december 2026

- Actions-run [50171349147](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50171349147) op exacte branch-head `4376fd3f04e5dcf0ba8bdeceac6495afd0a25b1f`: learner-regressietest **success**; websitevalidatie, oefensetvalidatie, homepage-, admin-, practice- en Examenverwerker-browserchecks **success**.
- Totale workflow **failure** in stap `node --check scripts/exam-score-override-utils.mjs`: dat bestand ontbreekt in deze PR-branch. De daarna volgende checks werden overgeslagen.
- De actuele branchversie van `.github/workflows/validate-site.yml` bevat alleen syntaxchecks op `scripts/build-examenoefenen-data.mjs` en `scripts/exam-erratum-utils.mjs`, niet de drie verouderde scriptpaden. De PR-run voert dus kennelijk de workflowdefinitie van de base-branch `main` uit. Dit is een workflow-/branchvalidatieprobleem, geen learner-test failure. `main` blijft onaangepast; fix pas na expliciete toestemming.
- Huidige branch-head op dit moment: `4376fd3f04e5dcf0ba8bdeceac6495afd0a25b1f`. PR #69 open/draft; geen merge of productie-Supabase-wijziging.
- Functionele beperking blijft: geen geïsoleerde Supabase-testomgeving beschikbaar, dus echte Auth-, JWT-, PostgreSQL/RLS- en cross-device/offline-sync-E2E zijn niet aangetoond.


## Zelfstandige feature-branch CI en vervolgcheck — 18 december 2026

- Workflow is op feature-branch ingesteld om bij push op `feature/leerlingprofielen-voortgang` zelf te starten, inclusief wijzigingen aan learner-test, Supabase-config en handover.
- Run [50172179700](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50172179700) op exacte head `41530861fddbbd9f90dc8bfdcd477c9b9ea9c71e` is **completed / success**: validate, practice-browser, admin-browser en homepage-browser alle groen. Dit is nu een branch-push run met branch-workflow, geen PR-run die alleen de base-workflow uitvoert.
- De vorige stale-scriptcheck is hiermee niet op `main` opgelost, maar de featurebranch heeft zijn eigen groene workflow. Geen merge of productie-deploy.

## Delete-flow en signup-provisioning herreview — 18 december 2026

- Registratie endpoint: origin allowlist, POST-only, JSON-only, PIN-validatie, servergegenereerde code, service-role provisioning en gecontroleerde rollback zijn in de actuele bron nagelopen. Signup rate cap werkt via service-role-only RPC, advisory lock per IP-hash en maximaal 100 slots per IP-hash per uur.
- Delete endpoint: Auth `getUser()` verifieert de Bearer-token; accounttype en profielrecord worden geverifieerd; delete-target is uitsluitend de geverifieerde Auth-user-ID. Frontend vraagt expliciete bevestiging, stopt sync-timers, wacht op lopende write chains en verwijdert daarna lokaal de accountgebonden pending queue.
- Voortgangsrestore controleert account/session-identiteit vóór en na async stappen en behoudt lokale pending data bij sync-fouten.
- Geen nieuwe bewezen source-level fout gevonden in deze onderdelen. Statische regressietests en browserchecks zijn geen bewijs van echte Auth/JWT/RLS/database- of multi-device/offline-E2E; die blijven open.
- PR #69 staat open/draft. `main` en productie-Supabase zijn ongemoeid. Geen migratie of Edge Function uitgerold.


## Signup-rate-limit cleanup index — 18 december 2026

- Source review found the signup-rate RPC deletes expired attempts (`created_at < now() - 24 hours`) on each account creation. The existing composite index starts with `ip_hash`, so it does not efficiently support this global expiry cleanup as the attempt table grows.
- Added `learner_signup_attempts_created_at_idx` on `created_at` in the learner migration and a regression assertion in `tests/learner-profiles-test.mjs`. This is a small DB-maintenance/performance safeguard; it does not alter the 100/hour/IP policy or expose the table.
- Commits: migration `8767ca0a695f03e259456b27a9083b6cf3b81672`, test `f094f9d5678f1b112732dbd8305a779f9c3d9d0a`. CI on current head must be checked. No migration deployed, no main merge, PR #69 remains draft.


## CI en review voortgezet — 18 december 2026

- Branch-head `de3c80d31ff75bda3d52ff62b7b4ff57364c58c7` is gevalideerd door Actions-run [50241772239](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50241772239): `validate`, `practice-browser`, `admin-browser` en `homepage-browser` alle **success**. Preview-package, changes, reprocess en browser-practical zijn overgeslagen volgens workflowvoorwaarden.
- Migratie opnieuw nagezien: leerlingprogressie heeft RLS, ownership-checks op `auth.uid()`, profielvereiste, uitsluiting van anonieme en admin/teacher accounts; profielinsert/update/delete is niet beschikbaar voor authenticated clients. Signup RPC is service-role-only, gebruikt advisory lock en heeft een aparte `created_at`-index voor vervallen pogingen.
- Signup- en delete-Edge-Functions opnieuw nagezien: server-side provisioning en rollback, gecontroleerde code/PIN, delete uitsluitend op JWT-gevalideerde eigen user. Geen nieuwe concrete source-level fout gevonden.
- Teststatus blijft begrensd: Actions en statische checks valideren code-invarianten, maar geen live Supabase Auth/JWT/SQL-RLS, cross-device of offline synchronisatie. Een geïsoleerd Supabase-testproject ontbreekt; productie blijft onaangeroerd.
- PR #69 blijft draft/open. Branch `feature/leerlingprofielen-voortgang`; `main` niet aangepast en niets uitgerold.


## Pull-request CI controle op handovercommit — 18 december 2026

- PR-triggered run [50242819217](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50242819217) op commit `3340e69025bff82d2d3d1045fcee327987204295`: learner security/progress regression test **success**; practice-browser, homepage-browser, admin-browser en browser-practical **success**.
- Totale PR-run **failure** in validate-job bij `node --check scripts/exam-score-override-utils.mjs`: dit bestand ontbreekt op de featurebranch. Log bevestigt dat de PR-run een verouderde workflowcheck uit de base-branch `main` uitvoert; de branch-eigen push-workflow op de vorige code-head was volledig groen.
- Dit is een bestaande workflow-integratie-/base-branch mismatch, niet een learner-profieltestfout. `main` niet aangepast; geen merge of productie-deploy. PR #69 blijft draft/open.


## Browserisolatie tussen leerlingprofielen — 18 december 2026

- Browserregressietest uitgebreid met een tweede permanent leerlingprofiel in dezelfde Chromium-browser.
- Test controleert dat de tweede leerling geen antwoorden van de eerste ziet, dat na uitloggen de eerste leerling weer zijn eigen cloudantwoord terugkrijgt, en dat verwijdering van het eerste profiel het tweede account en diens lege voortgang niet verwijdert of blokkeert.
- De mock maakt afzonderlijke unieke leerlingcodes en afzonderlijke profiel-/voortgangsrecords aan.
- Commit: `fb72dcbe8bea93cdae1b4a65818205a4be5185f1`.
- Branch-CI-run [50380002266](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50380002266): **completed / success**; learner-account-browser en alle overige uitgevoerde checks zijn groen.
- Dit blijft een browsermocktest: Supabase Auth, JWT-validatie, RLS en cloudopslag zijn hiermee niet live getest.
- Geen Supabase-developmentbranch aangemaakt en geen kosten gemaakt.



## Offline conflict met nieuwer cloudantwoord — 18 december 2026

- Review vond een conflictgeval: een lokale pending-queue kan na een eerdere geslaagde upload blijven staan als lokale opruiming niet lukt. Wanneer een ander apparaat daarna een nieuwer antwoord opslaat, kon restore de oudere lokale snapshot opnieuw uploaden.
- De restore-query haalt nu ook `updated_at` uit de cloud op. Bij herstel wordt een pending-regel verwijderd wanneer de cloudversie nieuwer is dan de lokale snapshot; gelijke cloudinhoud wordt eveneens als reeds gesynchroniseerd herkend. Alleen een lokale wijziging die niet door een nieuwere cloudversie is ingehaald wordt opnieuw gesynchroniseerd.
- Regressietest simuleert twee apparaten: de cloud bevat een nieuwer antwoord, de browser heeft nog een oudere pending snapshot. De test controleert dat de nieuwere cloudinhoud na login behouden blijft en niet wordt overschreven.
- Commits: applicatiecode `84df7b77513499fa44ba9eb025ba0d83e8c76743`, statische test `741f04e6239f3b20297819237860bc5a9c56285f`, browserregressie `15bba3c1d444fa143589ecca1b8486934d8975fb`, assertioncorrectie `e8baec3b8451d90ab24e243f3bd12ecb7cc5496d`.
- Branch-CI-run [50380628872](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50380628872): **completed / success**; statische validatie en learner-, practice-, admin- en homepage-browserchecks zijn groen.
- Geen live Supabase-database gebruikt; geen kosten, productie-aanpassing of merge.



## Actieve Supabase-configuratie en lokale Auth/RLS/Edge E2E — 18 december 2026

- Review ontdekte dat de repository tegelijk `supabase/config.toml` en `supabase/config.jsonc` bevatte. Supabase CLI 3.1.0+ gebruikt JSON/JSONC met voorrang op TOML; de TOML-instellingen voor de learner Edge Functions werden dus genegeerd.
- De actieve `config.jsonc` bevat nu `verify_jwt = false` voor registratie en verwijderen. Beide handlers doen eigen Origin-/methodechecks; de delete-handler valideert de Bearer-token zelf met Auth `getUser()` voordat hij een privileged actie uitvoert.
- De overschaduwde TOML-config is verwijderd om dubbelzinnigheid te voorkomen. CI draait `supabase config validate` met Supabase CLI 3.4.0.
- GitHub Actions start een geïsoleerde lokale Supabase-stack, inclusief PostgreSQL, Auth, PostgREST en Edge Runtime. De stack wordt na de tests verwijderd. Er is geen hosted Supabase-project of productiegegeven nodig.
- Database/Auth-test: `tests/learner-profiles-supabase-e2e.mjs`. Edge Function-test: `tests/learner-profiles-edge-functions-e2e.mjs`. Workflowjob: `learner-supabase-local`.
- CI-run [50385382803](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50385382803) is **completed / success** op codehead `ae1bb18aa2906dd141554c2a0e5bf932b45815bd`. Zowel database/Auth/RLS- als Edge Function-E2E zijn geslaagd, inclusief expliciete cross-user-read- en voortgangscascadeasserties.
- De tests gebruiken alleen tijdelijke lokale services op een GitHub Actions-runner. Geen Supabase-developmentbranch, project, secret of remote koppeling aangemaakt; geen kosten voor een gehoste Supabase-omgeving.
- Supabase Auth documenteert standaard 150 requests per 5 minuten per IP voor `/auth/v1/token`, waaronder password grants. De signupfunctie heeft daarnaast de eigen limiet van 100 profielen per uur per gehashte IP-identificatie. Voor productie moeten de actuele Auth-rate-limits en eventuele CAPTCHA-instelling van het gehoste project nog worden gecontroleerd; die projectinstellingen zijn niet aangepast. Zie [Supabase Auth rate limits](https://supabase.com/docs/guides/auth/rate-limits).
- De lokale tests bewijzen niet de Auth-configuratie van het gehoste productieproject en simuleren geen echte gebruikers op verschillende apparaten. Dat blijft een afzonderlijke vrijgavecontrole.

