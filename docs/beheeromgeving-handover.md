# Handover — BioScope-beheeromgeving

Laatst bijgewerkt: 14 december 2026

## Werkbranch en review
- Branch: `ontwikkeling/bioscope-beheeromgeving-main`, gestart vanaf `main`.
- PR #54: https://github.com/aadpors/biologie-in-ontwikkeling/pull/54
- PR staat open, is geen draft en is niet gemerged.
- Laatste gevalideerde commit: `368fd6d5b6568eb92d77f2f269e8cdd5e5ac225e`.
- `main` en de livewebsite zijn niet gewijzigd.

## Wat is gebouwd
- `beheer/index.html`: eerste beheerlogin via Supabase Auth en een startdashboard.
- De frontend controleert `app_metadata.role === "admin"`; openbare registratie ontbreekt.
- Alleen de Supabase publishable key staat in de browser; geen service-role key.
- Homepage-footer bevat een link naar `/beheer/`, maar die route staat alleen op de PR-branch en is dus nog niet live.
- Dashboardkaarten voor Examenverwerker, examendatabase, rubricering en publicatie zijn voorlopig alleen structuur/placeholder. Er is nog geen werkende download-, sync-, rubricerings- of publicatiemodule.

## Supabase-beveiliging — uitgevoerd
Supabase-project: `xhlkjruauimxrjyvqiac`.

- Beheerdersaccount `pos@calvijncollege.nl` is uitgenodigd en e-mailadres bevestigd.
- Server-beheerde `auth.users.raw_app_meta_data.role = 'admin'` is toegekend en gecontroleerd. De rol staat niet in `user_metadata`.
- Edge Function `inventory-exam-upload` is gedeployed als versie 3. De functie valideert de gebruiker en weigert anonieme sessies en accounts zonder `app_metadata.role = 'admin'`.
- Migratie `secure_exam_ingest_admin_only` is toegepast.
- Tijdelijke anonieme policies zijn verwijderd voor `exam_ingest_jobs`, `exam_ingest_events` en Storage-bucket `exam-inbox`.
- De bucket blijft privé (`public=false)); de betreffende RLS- en Storage-policies vereisen de admin-claim.
- Dit dekt de genoemde exam-invoerbronnen. Het is geen bewijs dat alle overige tabellen, functies of applicatieonderdelen al volledig op dezelfde manier zijn beveiligd.

## CI en workflowstatus
Laatste websitevalidatie: run #3584, ID `49241482545`, op commit `368fd6d5`.

Geslaagd:
- `validate`: centrale publicatiedata, dataset-/snippetvalidatie, bibliotheekaudit en beheerlogincontrole.
- `homepage-browser`: homepage-interactie en responsive controle in Chromium.
- `browser-practical`: bouwt de oefendataset uit de actuele Examenverwerker-synchronisatiesnapshot en doorloopt de examenoefenmodule in Chromium.
- Dataset in de browserproef: 16 examens, 691 vragen en 97 contextgroepen; alle 691 vragen waren gerubriceerd.

Overige jobs `changes` slaagde; `preview-package` en `reprocess` werden overgeslagen omdat deze PR geen bijbehorende bronwijziging bevatte. De actuele `Validate website`-run is groen.

Historische workflowfouten:
- Runs #380 en #381 van `Render exam snippets` faalden op de oude renderer die `exam-open.json` verwacht. Deze runs dateren van vóór de aanpassing van de triggerpaden. Validatiewijzigingen starten de renderworkflow nu niet meer.
- De renderworkflow bevat nog legacy-stappen. Als die workflow handmatig wordt gestart of opnieuw door een relevante legacy-bronwijziging wordt geactiveerd, moet eerst worden vastgesteld of de oude renderer nog bij de centrale Examenverwerker-dataset past. Niet aannemen dat deze workflow al is gemigreerd.

## Nog te doen — niet door gebruiker uitvoeren tenzij expliciet gevraagd
1. Browserlogin testen op de uiteindelijk gepubliceerde beheerroute; na roltoekenning opnieuw aanmelden zodat de JWT de admin-claim bevat.
2. Autorisatie end-to-end testen met anon, gewone authenticated gebruiker en admin voor jobs, events en de private bucket.
3. Dashboard koppelen aan de ingest-jobs en events.
4. Een reproduceerbaar Windows-downloadpakket voor Examenverwerker maken, met versiebeheer en geautoriseerde synchronisatie van alle benodigde data.
5. Nieuwe examens vanuit de Examenverwerker automatisch laten registreren, valideren en koppelen aan thema's, concepten en officiële eindtermen.
6. Pas na rubriceringscontrole de nieuwe examenvragen publiceren naar de examenoefenmodule.
7. Resterende legacy-renderworkflow beoordelen en migreren of expliciet buiten gebruik stellen.

## Eerstvolgende veilige werkrichting
Werk verder op deze branch. Bouw de dataketen voor Examenverwerker-sync en examenpublicatie vóór het uitbreiden van dashboardkaarten. Houd de centrale dataset `exam-data/bioscope-examenoefenen.json` leidend; maak oude `exam-open.json` en `exam-mcq.json` niet opnieuw tot zelfstandige bronbestanden.

## Grenzen
- Niet mergen naar `main` en niet live publiceren zonder afzonderlijke afrondingsbeslissing.
- Geen service-role key in frontendcode, GitHub Pages of downloadpakket.
- Adminrechten uitsluitend baseren op server-beheerde `app_metadata`.
- Geen examen- of downloadgegevens in de UI tonen zonder passende backendautorisatie.
