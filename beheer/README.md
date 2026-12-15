# BioScope-beheeromgeving

## Status
De beheeromgeving wordt opnieuw geïntegreerd vanaf de actuele `main` via [PR #63](https://github.com/aadpors/biologie-in-ontwikkeling/pull/63). Deze PR staat open als concept (draft) en is nog niet samengevoegd. De route `beheer/` is daarom nog niet live. PR #57 is verouderd (148 commits achter en mergeconflicten) en wordt vervangen; PR #54 is historisch en wordt niet gemerged.

## Wat de pagina bevat
- Supabase Auth-login zonder openbare registratie.
- Toegang uitsluitend voor accounts met server-beheerde `app_metadata.role = admin`.
- Overzicht van examenuploads, examenmetadata, status, voortgang en ontvangstdatum.
- Opvraagbaar gebeurtenislogboek en handmatig verversen.
- Gecontroleerde downloadverwijzing naar de portable Examenverwerker-build 0.19.46.

De pagina gebruikt de gewone Supabase-client. Database- en Storage-policies blijven de autorisatie afdwingen. Er staat geen service-role key in frontendcode.

## Live Supabase-beveiliging
Project: `xhlkjruauimxrjyvqiac`.

Op 15 december 2026 gecontroleerd:
- Edge Function `inventory-exam-upload` versie 3 is actief met `verify_jwt=true), weigert anonieme sessies en eist `app_metadata.role = admin`.
- RLS op `exam_ingest_jobs`, `exam_ingest_events` en Storage-bucket `exam-inbox` vereist een permanente niet-anonieme admin.
- Bucket `exam-inbox` is privé.
- Admin kan de bestaande 28 jobs, 140 events en 56 opslagobjecten lezen; gewone en anonieme accounts zien niets.
- Er is één permanent adminaccount; er zijn nog geen aparte docentrollen.
- Voer `docs/security/admin-only-exam-ingest.sql` niet opnieuw uit op productie: de policies bestaan al.
- Security Advisor heeft geen RLS-waarschuwingen. Gelekte-wachtwoordbescherming staat nog uit.

## Examenverwerker-download
De beheerpagina verwijst naar de portable build **0.19.46** in [GitHub Actions-run #49401752190](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49401752190).

- Artifact: `examenverwerker-0.19.46-portable`
- SHA-256: `d39cd18469a4020ca4deb9d98a24105ba15db9f04e866f1a7b3386fba9711fcb`
- GitHub-aanmelding is vereist; het artifact verloopt op 13 januari 2027.
- Dit pakket is nog niet door de gebruiker op Windows als schone installatie getest.

De lokale Examenverwerker synchroniseert gegevens via de vaste branch `bouw/examenverwerker-0.19-voorzichtig`. Deze branch mag nooit naar `main` worden gemerged.

## Historische validatie PR #57
Actuele head: `874d18cc2c5842c681ae1e3262d52a5ed0832dac`.
Workflowrun [#49483302417](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49483302417) is volledig geslaagd:
- websitevalidatie;
- homepage-browserproef;
- praktische Chromium-browserproef.

De CI-controles bewijzen geen echte login of accountautorisatie. Dat moet nog met echte accounts worden getest.

## Nog niet gebouwd / vrijgavevoorwaarden
- Volledige beheerkaarten voor examendatabase, rubricering en publicatiebewaking.
- Automatische verwerking van de 28 bestaande uploads (deze staan op `review_required`).
- Echte browserlogin- en autorisatietest met admin, gewone gebruiker en anonieme sessie.
- Windows-praktijktest van de portable download.

Niet samenvoegen of live zetten voordat de browserlogin en toegangscontrole met echte accounts zijn getest. De live Supabase-policies hoeven niet opnieuw te worden uitgerold.


## Actuele integratie PR #63 — 15 december 2026

- Schone werkbranch `feature/bioscope-admin-current-main`, rechtstreeks gebaseerd op `main` commit `908d58781eaafd6de33fb9eddf502d51950b1b9a`.
- PR #63 staat open als draft; de beheerroute is nog niet live.
- De code is opnieuw geïntegreerd op de actuele dataset, validator en workflowbestanden. De Edge Function-bron vereist nu een permanente adminrol; productie is niet opnieuw gedeployed.
- Geen productie-SQL of Supabase-instellingen gewijzigd. De SQL-bestanden zijn alleen documentatie en mogen niet opnieuw worden uitgevoerd.
- Vrijgave blijft geblokkeerd totdat CI slaagt, echte browserlogin/autorisatie met admin, gewone gebruiker en anonieme sessie is getest, en de portable download op Windows in een aparte map is gecontroleerd.


### CI PR #63 — 15 december 2026
- Workflowrun [#49625551809](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49625551809) is volledig geslaagd op de actuele integratiebranch: `validate`, `homepage-browser`, `practice-browser` en `admin-browser`.
- De Chromium-proef bevestigt dat de beheerder het dashboard, de uploadlijst en het gebeurtenislogboek ziet; een gewone gebruiker en anonieme gebruiker worden geweigerd. De test gebruikt mocks en is geen echte productie-auth/RLS-test.
- De beheerroute is nog niet gepubliceerd. De echte accounttest en Windows-downloadtest blijven vereist.


### Beheerupload en oude route — 15 december 2026
- De beveiligde beheerpagina bevat nu upload van PDF/ZIP (max. 500 MB per bestand), voortgang/status, inventarisatie via de admin-only Edge Function, opnieuw klaarzetten van mislukte uploads, verwijderen en export van een ChatGPT-verwerkingspakket.
- Alle acties lopen via de aangemelde admin-sessie en de bestaande admin-only RLS-/Storage-policies; er is geen anonieme sessie of service-role key in de browser.
- De oude route `beheer-7f4d9b2c/` verwijst nu direct door naar `beheer/` en biedt geen alternatieve toegang meer.
- Chromium-test uitgebreid met uploadmock, zichtbaarheid van de beheeracties en redirect van de oude route. Productie is nog niet gewijzigd; de nieuwe Edge Function-bron is niet gedeployed.
