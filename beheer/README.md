# BioScope-beheeromgeving

## Status
De beheerpoort wordt opnieuw geïntegreerd vanaf de actuele `main` via [PR #57](https://github.com/aadpors/biologie-in-ontwikkeling/pull/57). PR #54 blijft als historische werkbranch bestaan; deze branch wordt de nieuwe integratiebasis. De PR staat open en is niet gemerged; de beheerroute is nog niet live.

De pagina `beheer/index.html` bevat:
- Supabase Auth-login en controle op de server-beheerde adminrol;
- geen openbare registratie;
- een overzicht van bestaande examenuploads uit Supabase;
- status, voortgang, examenmetadata en ontvangstdatum per upload;
- een opvraagbaar gebeurtenislogboek;
- verversen van de actuele uploadstatus;
- wissen van getoonde gegevens bij uitloggen.

De beheerpagina gebruikt de gewone Supabase-client. De database- en Storage-policies blijven de autorisatie afdwingen. Er staat geen service-role key in de frontend.

## Supabase-beveiliging
Project: `xhlkjruauimxrjyvqiac`.

- Beheerdersaccount `pos@calvijncollege.nl` is bevestigd en heeft een server-beheerde `app_metadata.role = admin`.
- Live gecontroleerd op 15 december 2026: Edge Function `inventory-exam-upload` versie 3 is actief en vereist `is_anonymous = false` plus `app_metadata.role = admin`.
- De RLS-policies voor `exam_ingest_jobs`, `exam_ingest_events` en de privébucket `exam-inbox` zijn al actief en controleren dezelfde twee claims. De bucket is `public=false`.
- Er is één permanent account met de serverrol `admin`; de overige bestaande Auth-sessies zijn anoniem. Er zijn nog geen aparte docentrollen aangemaakt.
- De SQL-bestanden in `docs/security/` zijn historische implementatie-/referentiebestanden. Voer `admin-only-exam-ingest.sql` niet opnieuw uit op productie: de policy bestaat al. De aanvullende permanent-user policy is in een rollback-transactie syntactisch gevalideerd; de live policies bevatten de juiste `is_anonymous`-controle.
- RLS-tests: admin ziet 28 jobs, 140 events en 56 opslagobjecten; gewone gebruiker en anonymous Auth-user zien niets.
- Security Advisor heeft geen RLS-waarschuwingen; Performance Advisor geen waarschuwingen.
- Alleen gelekte-wachtwoordbescherming staat nog uit. Deze functie is volgens Supabase beschikbaar op Pro en hoger.

## Relatie met Examenverwerker 0.19.39
Examenverwerker 0.19.39 is al naar `main` gemerged via PR #53. Het portable pakket is beschikbaar als artifact in [workflowrun #3216](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49228537400).

De lokale app synchroniseert alle benodigde examen- en workflowgegevens naar/van de vaste branch `bouw/examenverwerker-0.19-voorzichtig`. Bij eerste installatie stelt de gebruiker repository, branch en een fine-grained GitHub-token in. De app slaat het token op in Windows Credential Manager en herstelt daarna de remote database en bestanden.

PR #44 is bewust gesloten; de data-synchronisatiebranch moet blijven bestaan en mag niet naar `main` worden gemerged.

## Automatische exampublicatie
Na volledige docentcontrole, rubricering en expliciete publicatieactie synchroniseert de Examenverwerker de nieuwe gegevens. De publicatieworkflow controleert elke 15 minuten op wijzigingen, bouwt de centrale dataset `exam-data/bioscope-examenoefenen.json`, valideert en test de oefenmodule in Chromium, en publiceert daarna de dataset naar `main`.

De eerste publicatierun na PR #53 is geslaagd. De actuele dataset bevat 16 examens, 691 vragen en 97 contextgroepen; alle 691 vragen zijn gerubriceerd.

## Nog niet af
- De beheerkaarten voor downloadpakket, examendatabase, rubricering en publicatiebewaking zijn nog niet volledig als aparte beheerfuncties gebouwd.
- De bestaande 28 uploads hebben status `review_required`; de beheerpagina toont ze, maar verwerkt ze niet automatisch door tot examenvragen.
- Browserlogin en autorisatie moeten vóór samenvoegen met echte accounts worden getest.
- De oude renderworkflow bevat nog legacy-stappen.

Zie `docs/beheeromgeving-handover.md` voor de volledige technische status, checks en vervolgstappen.


## Download Examenverwerker
Na een geslaagde admin-login staat de gecontroleerde portable build **0.19.46** beschikbaar via de GitHub Actions-run [Examenverwerker 0.19](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49401752190). De artifactnaam is `examenverwerker-0.19.46-portable`; SHA-256: `d39cd18469a4020ca4deb9d98a24105ba15db9f04e866f1a7b3386fba9711fcb`. GitHub-aanmelding is vereist voor het downloaden. Het artifact verloopt op 13 januari 2027. Dit is een testbuild; de praktijktest op Windows moet nog worden uitgevoerd.
