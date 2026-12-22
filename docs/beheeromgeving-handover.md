# Handover — BioScope-beheeromgeving en Examenverwerker

Laatst bijgewerkt: 15 december 2026

## Actuele status

- PR #63 is op 15 december 2026 samengevoegd naar main. Mergecommit: 0e0870e7fc0d62881ee4aa6a0ccfbe0f52dc4260.
- Deze vervolgaanpassing staat op de afzonderlijke branch feature/beheer-download-dashboard, gebaseerd op de actuele main.
- De vervolgaanpassing is nog niet live. Main en GitHub Pages zijn door deze branch niet gewijzigd.
- PR #63 is dus niet meer open; oudere statusregels in eerdere handovers zijn achterhaald.

## Release 1.0.1

De beheerpagina controleert de nieuwste geslaagde Examenverwerker-build op de exacte actuele `main`-commit en toont uitsluitend het artifact `examenverwerker-1.0.1-portable`.

## Vastgestelde architectuur

Er is precies één examenverwerkingsroute: de Windows-Examenverwerker.

1. Examens worden uitsluitend in de Examenverwerker geïmporteerd, geanalyseerd, handmatig gecorrigeerd, gerubriceerd, gecontroleerd en gepubliceerd.
2. De Examenverwerker synchroniseert naar de vaste branch data/examenverwerker-sync.
3. De bestaande publicatieworkflow valideert de gegevens en bouwt exam-data/bioscope-examenoefenen.json.
4. De oefenmodule leest uitsluitend de gepubliceerde, gevalideerde dataset.
5. De beheerpagina biedt alleen het actuele portable downloadpakket en een dashboard met sitecijfers.

De beheerpagina mag geen PDF/ZIP-upload, inventarisatie, examendatabase-invoer, ChatGPT-verwerkingspakket, vraaganalyse, rubricering of examenpublicatie aanbieden.

De Examenverwerker-functie Analyseer en synchroniseer automatisch blijft bestaan. Die functie analyseert correcties en terugkerende foutpatronen om de software te verbeteren; zij is geen tweede route voor het verwerken van examenbestanden.

## Wijzigingen in deze branch

### Beheerpagina

- Behouden: Supabase Auth-login en controle op de server-beheerde adminrol.
- Verwijderd uit de interface: upload, ingest-overzicht, inventarisatie, retry/verwijderen, gebeurtenislogboeken en ChatGPT-verwerkingspakket.
- Toegevoegd: dynamisch zoeken naar de nieuwste geslaagde portable Examenverwerker-build op main via de openbare GitHub Actions API. De link opent de bijbehorende workflowrun en toont de buildversie en vervaldatum van het artifact.
- Toegevoegd: dashboard met paginaweergaven per dag, verdeling over start-, leerling- en docentomgeving en de actuele omvang van de examendatabase.
- Wachtwoordherstel: de herstelmail verwijst expliciet terug naar de huidige beheerpagina. Bij een Supabase PASSWORD_RECOVERY-sessie verschijnt een formulier voor een nieuw wachtwoord (minimaal 12 tekens en bevestiging). Na wijziging wordt de herstelsessie beëindigd en de tokenhash uit de adresbalk verwijderd.
- De download is een programmabestandspakket. Het bevat geen lokale examendata, database, synchronisatietokens of gebruikersinstellingen. GitHub-aanmelding is vereist voor het workflow-artifact.

### Examenverwerker

- Versie verhoogd van 0.19.47 naar 0.19.48 om de interfaceverduidelijking als normale, controleerbare update aan te bieden.
- De examenbibliotheek vermeldt expliciet dat alle examenimport, analyse, correctie en synchronisatie uitsluitend via de Examenverwerker lopen.
- De README en changelog leggen dezelfde taakverdeling vast.
- Geen wijziging aan analysemethoden, fragmentselecties, antwoorden, handmatige correcties, leerdata, lokale opslag of GitHub-synchronisatie.
- De vaste synchronisatiebranch data/examenverwerker-sync is niet gewijzigd.

### Privacyvriendelijke gebruiksmeting

Nieuw bestand: assets/site-analytics.js.

De startpagina, leerlingomgeving en docentomgeving registreren beperkte events:
- page_view;
- module_open;
- context_navigate;
- answer_model_open;
- library_tab_open.

De eventtabel bevat geen account-ID's, sessie-ID's, IP-adressen, cookies of apparaat-ID's. De registratie verstuurt alleen eventtype en paginacategorie. De cijfers zijn paginaweergaven en interacties, geen unieke bezoekers. Herhaald openen en verversen telt opnieuw. De beheerpagina zelf wordt niet meegeteld.

Nieuw SQL-bestand: supabase/migrations/20261215205158_site_usage_analytics.sql.

- RLS is ingeschakeld.
- Publieke clients kunnen alleen toegestane eventtypen en paginacategorieën toevoegen.
- Alleen een permanente gebruiker met app_metadata.role=admin kan events lezen.
- Er zijn geen update- of delete-rechten voor clients.
- De identity-sequence heeft afzonderlijke least-privilege rechten: bestaande rechten worden ingetrokken en `anon`/`authenticated` krijgen alleen `USAGE`, zodat event-ID's kunnen worden gegenereerd zonder lees- of wijzigrechten op de sequence.
- Productiemigratie is op 2026-12-15 toegepast en geregistreerd als versie `20261215205158` (`site_usage_analytics`). De repositorybestandsnaam is hierop gelijkgetrokken zodat latere `db push` de migratie niet opnieuw probeert uit te voeren.
- Verificatie na toepassing: tabel bestaat, RLS staat aan, er zijn exact twee policies, tabel bevat 0 events, `anon` heeft geen tabelrechten, `authenticated` heeft alleen SELECT (RLS beperkt tot permanente admins), en beide clientrollen hebben alleen USAGE op de identity-sequence.
- Tijdelijke transactietests zonder blijvende data: een goedgekeurde anonieme INSERT slaagt; een admin kan de testevent lezen; een niet-admin ziet dezelfde testevent niet. De testtransacties zijn teruggedraaid en de tabel bevat daarna nog steeds 0 events.
- De dashboardgrafieken kunnen nu events ontvangen; historische data wordt niet teruggevuld. De inhoudsstatistieken uit de examendataset blijven onafhankelijk beschikbaar.

## Huidige examendataset

De gepubliceerde dataset bevat volgens de gecontroleerde versie:
- 16 examens;
- 691 examenvragen;
- 97 contextgroepen;
- 691 gerubriceerde vragen;
- 691 vraagafbeeldingen.

De bron blijft de Examenverwerker-synchronisatiebranch. De oude exports exam-open.json en exam-mcq.json zijn geen zelfstandige bronbestanden.

## Historische exam-invoer: behouden, niet gebruiken

De eerder gebouwde Supabase-invoerroute bestaat nog:
- tabellen exam_ingest_jobs en exam_ingest_events;
- private Storage-bucket exam-inbox;
- Edge Function inventory-exam-upload.

De beheerpagina gebruikt deze route niet meer. Bestaande records, policies, bucket en Edge Function worden niet verwijderd of opnieuw uitgerold. Behoud bestaand materiaal voor herstel/audit totdat afzonderlijk is vastgesteld dat opruimen veilig is.

De productiebeveiliging blijft zoals eerder gecontroleerd:
- permanente beheerder pos@calvijncollege.nl heeft app_metadata.role=admin;
- Edge Function versie 3 weigert anonieme en niet-adminaccounts;
- RLS op exam_ingest_jobs, exam_ingest_events en exam-inbox vereist een permanente admin;
- de bucket exam-inbox is privé.
Voer historische SQL-bestanden voor deze ingest-route niet opnieuw uit.

## Validatie in deze branch

De bestaande adminbrowserproef is vervangen door controles voor:
- admin-login en rolcontrole;
- dynamische portable build-detectie;
- datasetstatistieken;
- 30-daagse gebruiksgrafiek;
- ontbreken van upload-, inventarisatie- en ChatGPT-verwerkingsfuncties;
- redirect van de oude beheerroute;
- weigering van gewone en anonieme accounts.

De websitevalidator controleert daarnaast:
- adminrol via app_metadata;
- afwezigheid van de tweede exameninvoerroute;
- syntax van de gebruiksmeting;
- RLS- en privacy-eigenschappen van de nieuwe migratie.

De inhoudelijke beheer-/dashboardimplementatie is volledig door CI gecontroleerd op commit e30f65e1b3f62252ec50531ceb7fa45151a79e14. Daarna zijn uitsluitend privacycommentaar/documentatie en de aanvullende wachtwoordherstelstap aangepast. De actuele branch-head wordt door de PR-controles opnieuw gevalideerd; gebruik de meest recente checks van PR #65 als definitieve CI-status.

- Validate website — run 49639470939: geslaagd (publicatie-/frontendvalidatie, admin-browser, homepage-browser, practice-browser en browser-practical).
- Examenverwerker 0.19 — run 49639470926: geslaagd (Python-/JavaScript-tests, examendiagnose, echte Windows-startprocedure, geïsoleerde analysecontrole en portable pakketbouw).
- De browserproef onderschept de analytics-API; CI schrijft geen gebruiksevents naar productie. De productievalidatie van de migratie is afzonderlijk via Supabase gecontroleerd.
- De browserproeven gebruiken mocks; zij vervangen niet de echte Supabase-login-/RLS-test of de Windows-praktijktest op de eigen computer.

## Vrijgavevoorwaarden

1. Volledige CI op de uiteindelijke branch-head geslaagd.
2. Screenshots van de nieuwe beheerpagina en dashboard gecontroleerd.
3. Supabase Auth URL Configuration bevat de exacte redirect-URL `https://aadpors.github.io/biologie-in-ontwikkeling/beheer/`; anders kan Supabase terugvallen op de Site URL (eerder localhost:3000).
4. Echte login en wachtwoordherstel met adminaccount getest; gewone en anonieme toegang geweigerd.
5. Nieuwste portable artifact na merge op main beschikbaar en download getest.
6. Migratie `20261215205158_site_usage_analytics` is toegepast; schema, RLS, policies en minimale rechten zijn via SQL gecontroleerd. Nog uit te voeren: praktijktest met echte anon- en admin-sessies.
7. Windows-test van Examenverwerker 0.19.48 in een aparte map. Bestaande installatie en gegevensmap niet overschrijven voordat herstel en synchronisatie zijn gecontroleerd.

Niet samenvoegen of publiceren voordat de controles zijn afgerond.

## Rollback

- De volledige wijziging staat op feature/beheer-download-dashboard; sluit de PR of revert de branchcommits als de wijzigingen niet worden geaccepteerd. Main is tot merge onaangeroerd.
- De analyticsmigratie is toegepast. Rollback uitsluitend door een afzonderlijke, gecontroleerde vervolg-/down-migratie: verwijder niet handmatig de eventtabel zolang de beheerpagina of dashboards nog in gebruik zijn.
- De bestaande exam-invoerdata en -beveiliging zijn niet verwijderd of gewijzigd.
- Examenverwerker 0.19.48 bevat alleen interface-/documentatiewijzigingen boven op 0.19.47. Bij een onverwacht probleem kan de bestaande rollbackvoorziening van de Examenverwerker worden gebruikt.
- Synchroniseer nooit naar main vanuit de branch data/examenverwerker-sync.
