# Handover — BioScope-beheeromgeving

Laatst bijgewerkt: 15 december 2026

## Branch, PR en live-status
- Actuele werkbranch: `feature/bioscope-admin-current-main`.
- Actuele integratie-PR: https://github.com/aadpors/biologie-in-ontwikkeling/pull/63.
- PR #63 staat open als **draft**, is niet gemerged en richt zich op de actuele `main`; de beheerroute is nog niet live.
- PR #54 is historisch en wordt niet gemerged.
- De code-head `874d18cc2c5842c681ae1e3262d52a5ed0832dac` is volledig gevalideerd in workflowrun [#49483302417](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49483302417): validate, homepage-browser en browser-practical zijn geslaagd.
- Latere commits corrigeren alleen documentatie; voor de nieuwste head loopt een afzonderlijke CI-run.
- `main` en de live beheerroute zijn niet gewijzigd door PR #63.
## Wat de beheeromgeving nu doet
- `beheer/index.html`: Supabase Auth-login, controle op server-beheerde adminrol en dashboard.
- Na admin-login leest de pagina de examenuploads rechtstreeks uit Supabase.
- Overzicht toont bestandsnaam, herkende examenmetadata, status, voortgang en ontvangstdatum.
- Per upload is het gebeurtenislogboek opvraagbaar.
- Verversen haalt de actuele status opnieuw op.
- Bij uitloggen worden de getoonde gegevens uit de pagina gewist.
- Queries gebruiken uitsluitend de ingelogde Supabase-client; RLS blijft de daadwerkelijke autorisatie afdwingen.
- De beheerder ziet nu ook een concrete downloadverwijzing naar het portable Examenverwerker 0.19.46-artifact in GitHub Actions. GitHub-aanmelding is vereist; het artifact verloopt op 13 januari 2027.
- De volledige examendatabase, rubricering en publicatiebewaking zijn nog niet als aparte beheerfuncties gebouwd.

## Supabase-beveiliging
Project: `xhlkjruauimxrjyvqiac`.

- Beheerdersaccount `pos@calvijncollege.nl` is uitgenodigd, bevestigd en heeft `auth.users.raw_app_meta_data.role = 'admin'`.
- Edge Function `inventory-exam-upload` versie 3 weigert anonieme sessies en niet-adminaccounts.
- Migratie `secure_exam_ingest_admin_only` is toegepast.
- Aanvullende migratie `restrict_exam_ingest_to_permanent_admins` is toegepast en staat in `docs/security/admin-only-exam-ingest-permanent-users.sql`.
- Policies voor `exam_ingest_jobs`, `exam_ingest_events` en Storage-bucket `exam-inbox` vereisen zowel `is_anonymous = false` als `app_metadata.role = admin`.
- Bucket `exam-inbox` is privé.
- RLS is met gesimuleerde JWT-claims getest: admin ziet 28 jobs, 140 events en 56 storage-objecten; gewone gebruiker en anonymous Auth-user zien 0.
- Supabase Security Advisor geeft geen RLS-waarschuwingen meer. Performance Advisor geeft geen waarschuwingen.
- Enige resterende Security Advisor-waarschuwing: gelekte-wachtwoordbescherming staat uit. Supabase documenteert dat deze functie alleen op Pro en hoger beschikbaar is. Er is geen projectinstellingstool beschikbaar in deze koppeling; dit vraagt zo nodig een keuze/handeling in Supabase Auth-instellingen.

Dit beveiligt de genoemde exam-invoerbronnen. Het is geen bewijs dat alle overige tabellen, functies en applicatieonderdelen al volledig zijn afgedekt.

## Bestaande examenuploads
Op 14 december 2026 bevat Supabase:
- 28 examenuploads, alle met status `review_required`;
- 140 gebeurtenissen in de logboeken;
- 56 objecten in de private `exam-inbox`-bucket.

De Edge Function inventariseert bestanden en maakt metadata/logboekrecords. Hij voert geen volledige vraag-/contextanalyse, rubricering of publicatie uit. De nieuwe beheerpagina maakt de bestaande uploads en logs zichtbaar, maar voert die vervolgstappen nog niet uit.

## Examenverwerker 0.19.39 en exampublicatie — al op main
- PR #53 (`release/examenverwerker-0.19.39`) is op 13 december 2026 naar `main` gemerged; mergecommit `f51c8968e010c0b334a4b966bfb0f6dff2106b10`.
- PR #44 is bewust gesloten zonder merge. De branch `bouw/examenverwerker-0.19-voorzichtig` blijft de vaste data-/synchronisatiebranch. Nooit naar `main` synchroniseren of PR #44 opnieuw mergen.
- Portable Windows-artifact `examenverwerker-0.19.39-portable` is gebouwd in geslaagde workflowrun #3216: https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49228537400
- Het pakket bevat programmabestanden, startprocedure en rubriceringstaxonomie; het bevat geen lokale database, examens, synchronisatieconfiguratie of tokens.
- Eerste installatie: uitpakken in een aparte map, `start.bat` uitvoeren, in de app GitHub-synchronisatie instellen met repository `aadpors/biologie-in-ontwikkeling`, branch `bouw/examenverwerker-0.19-voorzichtig` en een fine-grained token met Contents Read and write. De token wordt in Windows Credential Manager opgeslagen. Daarna herstelt de app de remote SQLite-momentopname en examenbestanden.
- De bestaande installatie en gegevensmap niet overschrijven voordat de testinstallatie volledig is hersteld en gecontroleerd.

### Automatische publicatie
- Workflow `.github/workflows/publish-examenoefenen.yml` controleert elke 15 minuten en bij nieuwe synchronisatiecommits.
- Alleen examens met afgeronde workflow, expliciete publicatiestatus en geldige rubricering worden meegenomen.
- De builder koppelt vragen aan BioScope-thema's, syllabusconcepten en eindtermen; ontbrekende syllabus-taxonomie wordt niet geraden en blokkeert publicatie.
- De workflow bouwt de centrale dataset `exam-data/bioscope-examenoefenen.json`, valideert de website en dataset, doorloopt de volledige Chromium-oefenproef en commit daarna alleen de gecontroleerde dataset naar `main`.
- Eerste publicatierun #1 (`49171737727`) na PR #53 is volledig geslaagd.
- Actuele gepubliceerde dataset: 16 examens, 691 vragen en 97 contextgroepen; alle 691 vragen zijn gerubriceerd.
- De bron blijft de Examenverwerker-synchronisatiebranch. De oude exports `exam-open.json` en `exam-mcq.json` zijn geen zelfstandige bronbestanden.

## CI voor PR #54
Run #3591 (`49252257408`) op `410a094e`:
- `validate`: geslaagd, inclusief centrale datasetvalidatie, snippetcontrole, bibliotheekaudit en beheerlogin-/JavaScriptcontrole.
- `homepage-browser`: geslaagd.
- `changes`: geslaagd.
- `browser-practical`: overgeslagen omdat de PR geen examendata of examenoefenmodulecode wijzigt.
- `preview-package` en `reprocess`: overgeslagen omdat de bijbehorende bronwijzigingen ontbreken.

De browserproef van de examenoefenmodule was eerder al volledig geslaagd in run #3584 (`49241482545`), met dezelfde centrale dataset. De path-filter is aangepast zodat wijzigingen aan beheerbackend en validator niet onnodig de lange Chromium-examenproef starten.

Historische renderworkflowruns #380 en #381 faalden op de oude renderer die `exam-open.json` verwachtte. Validatiewijzigingen starten deze workflow niet meer; de resterende legacy-renderworkflow moet nog worden gemigreerd of buiten gebruik gesteld.

## Nog te doen
1. Gebruiker test het portable pakket 0.19.39 in een afzonderlijke map en controleert herstel van examens, documenten en voortgang.
2. Gebruiker voert na publicatie van PR #54 de eerste browserlogin uit; na roltoekenning opnieuw aanmelden zodat de JWT de adminclaim bevat.
3. End-to-end test met echte sessies: anoniem, gewone gebruiker en admin; controleer database- en Storage-toegang.
4. Beheerpagina uitbreiden met werkelijke ingest-acties en koppeling naar het lokale download-/syncproces.
5. Beheerfuncties bouwen voor inhoudelijke controle, rubricering en publicatiebewaking.
6. Oude renderworkflow beoordelen en migreren of uitfaseren.
7. Indien projectplan het ondersteunt: gelekte-wachtwoordbescherming in Supabase Auth activeren.

## Veiligheidsgrenzen
- PR #54 niet mergen of live publiceren voordat de gebruiker de eerste browserlogin en autorisatietest heeft uitgevoerd.
- PR #44 niet opnieuw mergen; de vaste data-synchronisatiebranch blijft bestaan.
- Geen service-role key in frontendcode, GitHub Pages of downloadpakket.
- Adminrechten uitsluitend baseren op server-beheerde `app_metadata`.
- Geen examen online publiceren vóór volledige docentcontrole, rubricering en eindcontrole.


## Aanvulling 14 december 2026 — downloadkoppeling
- Beheerpagina uitgebreid: na succesvolle admin-login verschijnt een downloadverwijzing voor `examenverwerker-0.19.45-portable`.
- Gekoppelde workflowrun: https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49377990095 (run #3323, geslaagd).
- Artifact-ID `16802134572`, SHA-256 `9c63fce280c360319a114871f20b6c1205d604ef7bdea0667966188049f128f2`, vervaldatum 13 januari 2027.
- Het artifact is gebouwd op PR #55-branch `fix/examenverwerker-vaste-github-verbinding`, commit `24c40a359d94cc8bc545c4ec5c66287c4dfed658`; het is nog geen definitieve release en moet eerst op Windows worden getest.
- De koppeling opent de GitHub Actions-run; downloaden vereist een GitHub-aanmelding. Geen ZIP of token wordt in de openbare website opgenomen.
- Supabase Security Advisor is opnieuw gecontroleerd: geen RLS-waarschuwingen; alleen `auth_leaked_password_protection` staat nog op WARN. Dit vraagt een afzonderlijke instelling in Supabase Auth en is niet automatisch aangepast.

## Eerstvolgende stappen
1. Workflowvalidatie van deze beheeraanpassing afwachten.
2. Gebruiker test de beheerlogin en opent de downloadlink; daarna de portable 0.19.46-build in een aparte Windows-map installeren en gegevensherstel controleren.
3. Vervolgens de examendatabase-, rubricerings- en publicatiebewakingsschermen bouwen, zonder automatische publicatie van ongecontroleerde uploads.


## Statusupdate 15 december 2026

- Examenverwerker PR #55 is met expliciete toestemming samengevoegd naar `main`; mergecommit `27eb8b67223eab59212e5700892284d30787e2b6`. De actuele programmaversie op `main` is 0.19.46.
- De post-merge push-workflows op deze commit zijn alle drie geslaagd: websitevalidatie #49478326496, snippet-rendering #49478326484 en Examenverwerker #49478326532.
- De actuele portable build 0.19.46 staat in workflowrun [#49401752190](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49401752190), artifact-ID `16811899317`, SHA-256 `d39cd18469a4020ca4deb9d98a24105ba15db9f04e866f1a7b3386fba9711fcb`.
- PR #54 blijft open en niet gemerged. De branch loopt twee commits achter op `main`; de integratie en eventuele conflicten moeten eerst worden opgelost. De beheerlogin en autorisatie zijn nog niet door de gebruiker in een echte browser getest. Niet mergen of live publiceren voordat die test is afgerond.


## Integratie vanaf actuele main — 15 december 2026

- De oorspronkelijke PR #54 liep achter op `main` en had conflicterende wijzigingen in de websitevalidatie en workflowbestanden. De beheerpagina en beveiligingswijzigingen worden daarom als schone wijzigingsset vanaf de actuele `main` opnieuw aangeboden.
- Examenverwerker 0.19.46 is de actuele portable release; beheerpagina en README verwijzen naar workflowrun #49401752190 en SHA-256 `d39cd18469a4020ca4deb9d98a24105ba15db9f04e866f1a7b3386fba9711fcb`.
- De live Supabase-configuratie is gecontroleerd: Edge Function `inventory-exam-upload` v3 is actief en weigert anonieme en niet-adminaccounts. De RLS-policies voor exam jobs/events en Storage vereisen `is_anonymous=false` plus `app_metadata.role=admin`; de bucket `exam-inbox` is privé.
- Er is één permanent adminaccount. Er zijn nog geen aparte docentrollen aangemaakt.
- De admin-only SQL-bestanden zijn historische implementatie-/referentiebestanden. De eerste policyset bestaat al op productie en mag niet opnieuw worden uitgevoerd. De aanvullende permanent-user policy is in een transactie getest en teruggedraaid; de live policies zijn al correct.
- Vereiste vrijgavecontrole: login met `pos@calvijncollege.nl`, server-side adminrol, gewone gebruiker geweigerd, anonymous Auth-user geweigerd, admin kan 28 jobs/140 events lezen, uitloggen wist het dashboard. Pas daarna SQL-/Storage-beveiliging toepassen en de beheerroute live zetten.


## Live Supabase-controle — 15 december 2026

- `inventory-exam-upload`: actief, versie 3, `verify_jwt=true`. De gedeployde code controleert een geldige gebruiker, weigert `is_anonymous=true` en eist `app_metadata.role=admin`.
- `pg_policies`: `exam_ingest_jobs` en `exam_ingest_events` zijn alleen toegankelijk voor `authenticated` met `is_anonymous=false` en `app_metadata.role=admin`.
- `storage.objects`: upload/read/update/delete voor bucket `exam-inbox` vereisen dezelfde claims.
- `storage.buckets`: `exam-inbox` heeft `public=false`.
- Er is één permanent account met rol `admin`; geen aparte teacher-rol.
- De admin-only SQL is dus niet nogmaals op productie uitgevoerd. De eerste scriptset botste in een rollback-test op de al bestaande `BioScope admins manage exam jobs`-policy; de tweede scriptset is afzonderlijk in een rollback-transactie syntactisch gevalideerd. Geen policywijziging is door deze tests vastgelegd.


## Correctie actuele integratiestatus — 15 december 2026

Deze sectie vervangt eerdere historische vermeldingen hierboven over PR-status, releaseversie, artifact en workflowvalidatie:
- Actuele integratie-PR is **#57**, branch `feature/bioscope-admin-mainline`, gericht op `main`. PR #54 is historisch en wordt niet gemerged.
- PR #57 staat open als **draft**, is mergeable en is niet live.
- Actuele head na de documentatiecorrectie: `1f8163b25f757c720e04d19099772c1bc8b9ab8a` (de daaropvolgende CI-run wordt door de push gestart).
- De actuele Examenverwerker-release is **0.19.46**, niet 0.19.39 of 0.19.45. Portable artifact: [workflowrun #49401752190](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49401752190), SHA-256 `d39cd18469a4020ca4deb9d98a24105ba15db9f04e866f1a7b3386fba9711fcb`.
- De CI-run voor de voorafgaande code-head `874d18cc2c5842c681ae1e3262d52a5ed0832dac`, run [#49483302417](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49483302417), is volledig geslaagd: `validate`, `homepage-browser` en `browser-practical`.
- De README is bijgewerkt om oude releaseverwijzingen en de onjuiste PR-status te corrigeren.
- Productie-Supabase is al afgeschermd; de SQL-bestanden niet opnieuw uitvoeren. Nog verplicht vóór samenvoegen: echte browserlogin- en autorisatietest met admin, gewone gebruiker en anonieme sessie, plus Windows-praktijktest van de download.


## Browsercontrole toegevoegd — 15 december 2026

- Er is een geïsoleerde Playwright-browserproef toegevoegd in `tests/admin-browser-test.cjs`.
- De test gebruikt een gemockte Supabase-client en controleert dat een admin het dashboard, uploadlijst en gebeurtenislogboek ziet.
- Dezelfde proef controleert dat een gewone gebruiker en een anonieme gebruiker de ingest-gegevens niet te zien krijgen.
- Workflowjob `admin-browser` draait deze proef in Chromium en bewaart een screenshot als artifact.
- Dit is een UI-/rolweergavetest met mocks, geen vervanging van de verplichte echte Supabase-login- en RLS-test met de drie accounttypen.
- De beheermodulekaarten zijn bijgewerkt: de portable build 0.19.46 staat als beschikbaar en de upload-/logboekkoppeling als aangesloten.
- Code-head vóór deze documentatiecorrectie: `4fb9d86c60d7415cb06ed0942c2107f4100258c4`. Workflowrun [#49489641681](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49489641681) is volledig geslaagd: `validate`, `homepage-browser` en `admin-browser`; `browser-practical` is terecht overgeslagen omdat geen examenbronbestanden zijn gewijzigd.


## Correctie integratiestatus — 15 december 2026

- PR #57 is verouderd: branch `feature/bioscope-admin-mainline` staat 148 commits achter op `main`, is diverged en GitHub rapporteert `mergeable_state=dirty`. Niet samenvoegen.
- De beheeromgeving is daarom opnieuw opgebouwd op een schone branch vanaf de actuele `main`: `feature/bioscope-admin-current-main`.
- Nieuwe integratie-PR: [#63](https://github.com/aadpors/biologie-in-ontwikkeling/pull/63), draft. De oorspronkelijke PR #54 blijft historisch.
- De huidige PR #63 bevat de beheerpagina, README, handover, historische SQL-documentatie, admin-browserproef, aangepaste websitevalidator, beheerlink op de startpagina en de admin-only controle in de Edge Function.
- De CI- en browsercontroles voor PR #63 moeten nog volledig slagen. De browserproef gebruikt mocks en vervangt geen echte login-/RLS-test.
- De live Supabase-configuratie is niet gewijzigd; de bestaande productie-Edge Function versie 3 en admin-only policies blijven leidend. De broncodewijziging in deze PR is niet gedeployed.
- Resterend voor vrijgave: echte browserlogin met adminaccount `pos@calvijncollege.nl`, gewone gebruiker geweigerd, anonieme sessie geweigerd, admin kan alleen de bedoelde uploads/logboeken zien; daarnaast portable 0.19.46 op Windows in aparte map testen. Niet mergen vóór deze controles.


### CI-resultaat actuele PR #63 — 15 december 2026
- Actuele integratiebranch: `feature/bioscope-admin-current-main`.
- Actuele head: `f550973f03acc94712ccd19a397c7e8926d91562`.
- Workflowrun [#49625551809](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49625551809) volledig geslaagd: websitevalidator, homepage-browser, practice-browser en admin-browser.
- Admin-browsercontrole: PASS voor dashboard, uploadlijst, gebeurtenislogboek, weigering gewone gebruiker en weigering anonieme gebruiker; geen JavaScript-paginafouten.
- De test gebruikt een gemockte Supabase-client en bewijst niet dat echte productieaccounts via Auth/PostgREST correct zijn geautoriseerd.
- PR #63 blijft draft en is niet samengevoegd. `main`, GitHub Pages en productie-Supabase zijn niet gewijzigd.
- Nog nodig voor vrijgave: echte browserlogin met adminaccount `pos@calvijncollege.nl`, test dat gewone en anonieme gebruikers geen gegevens kunnen zien, controle van uitloggen/gegevens wissen, en een Windows-installatie-/hersteltest van portable Examenverwerker 0.19.46 in een aparte map.


### Afbakening functionaliteit — 15 december 2026
- De huidige beheerpagina is een beveiligd monitoringsdashboard: login, adminrolcontrole, lijst van reeds ontvangen `exam_ingest_jobs`, voortgang/status en bijbehorende `exam_ingest_events`.
- Er zit nog geen bestandsuploadformulier in de beheerpagina. Ook opnieuw starten/herstellen van mislukte uploads, verwijderen, handmatige herverwerking, rubricering en publicatie zijn nog niet geïmplementeerd.
- De statuszin in het dashboard is daarom aangescherpt: alleen reeds ontvangen uploads worden weergegeven. Uploadbeheer volgt.
- De Edge Function is in deze PR-bron aangescherpt tot permanente, niet-anonieme `app_metadata.role=admin`; dit is nog niet naar productie gedeployed. Productie blijft ongewijzigd.


### Uploadbeheer opnieuw aangesloten — 15 december 2026
- De upload- en inventarisatieworkflow uit de oude beheerpagina is overgezet naar de beveiligde `beheer/`-omgeving: PDF/ZIP-selectie en drag/drop, maximaal 500 MB per bestand, opslag in privébucket `exam-inbox`, jobregistratie, inventarisatie, opnieuw klaarzetten van mislukte jobs, verwijderen en export van opgaven/uitwerkbijlagen plus inventarisaties als ChatGPT-verwerkingspakket.
- De nieuwe UI gebruikt alleen de bestaande ingelogde Supabase Auth-sessie. Er is geen `signInAnonymously()` meer in de beheerinterface; de bestaande productie-RLS en Storage policies beperken toegang tot permanente `app_metadata.role=admin`-accounts. De Edge Function versie 3 valideert die adminrol ook server-side.
- `exam_ingest_events` is client-side alleen-lezen; de UI schrijft daarom geen browser-events. De inventarisatie-Edge Function blijft de verwerkingsgebeurtenissen met service role schrijven.
- De oude route `beheer-7f4d9b2c/` is vervangen door een vaste redirect naar `beheer/`; de oude pagina met anonieme toegangscode en anonieme sessie is verwijderd.
- Chromium-test uitgebreid om de uploadinterface, gesimuleerde PDF-upload, inventarisatie-/exportknoppen, logboek en oude-route-redirect te testen. Gewone en anonieme accounts blijven geweigerd.
- Dit is uitsluitend branchcode. Geen SQL-migratie, productie-RLS, Storage-policy, Auth-instelling of Edge Function deployment uitgevoerd.


## Gecontroleerde afronding — 15 december 2026

- Actuele branch-head: `5da6c5b216220f59597cdc8428f5d6521f047c44`.
- CI-run [#49628525952](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49628525952) volledig geslaagd: `validate`, `homepage-browser`, `practice-browser`, `admin-browser` en `changes`.
- De Chromium-proef doorloopt nu ook een gesimuleerde PDF-upload, de inventarisatieactie, het maken van het ChatGPT-verwerkingspakket, het gebeurtenislogboek en de redirect van de oude beheerroute. Gewone en anonieme accounts krijgen geen toegang. Screenshot-artifact: `bioscope-admin-browser-review` (run #49628525952).
- De browserproef gebruikt een gemockte Supabase-client; dit is geen echte productie-auth-/RLS-acceptatietest.
- Productie is uitsluitend read-only gecontroleerd: `exam_ingest_jobs` en `exam_ingest_events` hebben geen table privileges voor `anon`; de actieve RLS-policies beperken reads/writes tot permanente `authenticated` gebruikers met `app_metadata.role=admin`; de Storage-bucket `exam-inbox` is privé en heeft een limiet van 500 MiB; `inventory-exam-upload` is actief op versie 3 en controleert eveneens `is_anonymous` en `app_metadata.role=admin`.
- De bestaande Examenverwerker 0.19.46 portable artifact is aanwezig in workflowrun [#49401752190](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49401752190), SHA-256 `d39cd18469a4020ca4deb9d98a24105ba15db9f04e866f1a7b3386fba9711fcb`.
- PR [#63](https://github.com/aadpors/biologie-in-ontwikkeling/pull/63) blijft **draft** en is niet samengevoegd. `main` heeft inmiddels twee commits extra (docentnavigatie + handover); GitHub rapporteert de PR als mergeable. Geen productie-SQL, Storage-policy, Auth-instelling of Edge Function deployment uitgevoerd.
- Nog nodig vóór vrijgave: echte browserlogin met het adminaccount, weigering van een gewoon account en anonieme sessie op echte Supabase, plus installatie-/hersteltest van portable 0.19.46 in een aparte Windows-map. Pas daarna PR #63 uit draft halen en samenvoegen.


### Laatste codecontrole — 15 december 2026
- Laatste branch-head: `dc40162a9b39cce2ef0234e60a38df37768384e6`.
- CI-run [#49628947858](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49628947858) volledig geslaagd op deze head: `validate`, `homepage-browser`, `practice-browser`, `admin-browser` en `changes`.
- Extra veiligheidsmaatregel: verwijderen is geblokkeerd zolang een upload wordt verwerkt of nadat deze is gepubliceerd.
- PR #63 is open als draft en GitHub markeert de merge als mogelijk (`mergeable=true`); de branch loopt twee commits achter op `main`, zonder mergeconflict. Niet samenvoegen voordat de echte account- en Windows-acceptatietests zijn uitgevoerd.


### Herstel beheerderswachtwoord — 15 december 2026
- Probleem gemeld: herstelmail linkte naar `http://localhost:3000`, waardoor de link niet bereikbaar was vanaf de gepubliceerde beheeromgeving. De oorzaak in de code was `redirectTo: location.origin + location.pathname`; de URL hing dus af van de oorsprong waarop de beheerpagina werd geopend.
- Featurebranch `fix/admin-password-recovery-redirect`: herstelmail verwijst nu expliciet naar `https://aadpors.github.io/biologie-in-ontwikkeling/beheer/`; de beheerpagina herkent een Supabase `type=recovery`-sessie en toont een formulier om een nieuw wachtwoord in te stellen via `auth.updateUser({password})`.
- Vereiste Supabase-configuratie: voeg de exacte productie-URL `https://aadpors.github.io/biologie-in-ontwikkeling/beheer/` toe aan Authentication → URL Configuration → Redirect URLs. Zonder allowlist-vermelding kan Supabase terugvallen op de ingestelde Site URL. Deze dashboardinstelling is nog niet gewijzigd of geverifieerd.
- De herstel-link die in de chat is gedeeld bevatte tijdelijke tokens; deze wordt als gecompromitteerd beschouwd en mag niet opnieuw worden gebruikt. Vraag pas na publicatie/configuratie een nieuwe herstelmail aan.
- Nog uit te voeren: browser-/CI-test van recovery-hash en wachtwoordupdate, Supabase Redirect URL allowlist controleren, PR openen en productieacceptatietest uitvoeren. Geen productie-instelling of `main` gewijzigd.
