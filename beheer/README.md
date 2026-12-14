# BioScope-beheeromgeving

## Status
De eerste beheerpoort staat op branch `ontwikkeling/bioscope-beheeromgeving-main` en wordt gevolgd in [PR #54](https://github.com/aadpors/biologie-in-ontwikkeling/pull/54). De PR staat open en is niet gemerged; de beheerroute is daarom nog niet live.

De pagina `beheer/index.html` bevat:
- Supabase Auth-login met e-mailadres en wachtwoord;
- controle van de server-beheerde `app_metadata.role === "admin"`;
- geen openbare registratie;
- een eerste dashboardstructuur voor Examenverwerker, examendatabase, rubricering en publicatie.

Supabase JS is vastgezet op versie 2.120.0. Alleen de publishable key staat in de browser; er is geen service-role key opgenomen.

## Beveiliging die al is uitgevoerd
Supabase-project: `xhlkjruauimxrjyvqiac`.

- Beheerdersaccount `pos@calvijncollege.nl` is uitgenodigd en bevestigd.
- De rol `admin` is server-side in `raw_app_meta_data` gezet.
- Edge Function `inventory-exam-upload` versie 3 is gedeployed en weigert anonieme sessies en niet-adminaccounts.
- Migratie `secure_exam_ingest_admin_only` is toegepast.
- Anonieme toegang tot `exam_ingest_jobs`, `exam_ingest_events` en de private Storage-bucket `exam-inbox` is verwijderd.
- De bucket blijft privé en de betreffende policies vereisen de admin-claim.

Deze beveiligingswijzigingen gelden voor de genoemde exam-invoerbronnen; niet alle andere applicatieonderdelen zijn daarmee automatisch afgedekt.

## Nog niet geïmplementeerd
- De dashboardkaarten zijn placeholders; er zijn nog geen dashboardqueries of werkende beheeracties.
- Er is nog geen Examenverwerker-downloadpakket aan de beheeromgeving gekoppeld.
- Er is nog geen volledige end-to-end browser- en autorisatietest met anon, gewone gebruiker en admin uitgevoerd.
- Automatische rubricering en publicatie van nieuwe examens zijn nog niet aangesloten.

## Validatie
De nieuwste websiteworkflow (#3584, commit `368fd6d5`) is geslaagd, inclusief centrale examendatasetvalidatie en Chromium-proeven van de homepage en examenoefenmodule. Zie `docs/beheeromgeving-handover.md` voor de volledige workflowstatus en vervolgstappen.
