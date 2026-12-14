# BioScope-beheeromgeving

## Status
Eerste implementatie op branch `ontwikkeling/bioscope-beheeromgeving-main`. De pagina `beheer/index.html` bevat:
- een login met Supabase Auth (email/wachtwoord);
- controle van de server-beheerde `app_metadata.role === "admin"`;
- geen openbare registratie;
- een eerste dashboardstructuur voor Examenverwerker, examendatabase, rubricering en publicatie.

Supabase JS is vastgezet op versie 2.120.0. Alleen de publishable key staat in de browser; er is geen service-role key opgenomen.

## Belangrijke beveiligingsbevinding
De huidige Supabase-projectdatabase heeft uitsluitend anonieme Auth-gebruikers (2.397 op 14-12-2026; 0 geregistreerde gebruikers en 0 beheerders). De tijdelijke policies voor `exam_ingest_jobs`, `exam_ingest_events` en Storage-bucket `exam-inbox` verlenen `anon` volledige toegang. De Edge Function `inventory-exam-upload` accepteert expliciet anonieme sessies. Dit is ontwikkeltoegang, geen afgeschermde beheeromgeving.

Daarom leest de nieuwe pagina nog geen examengegevens en biedt zij nog geen download aan. Eerst moet een echte beheerder worden uitgenodigd/geactiveerd, daarna moeten RLS, Storage en Edge Functions worden omgezet naar `app_metadata`-gebaseerde beheerdersautorisatie. Een frontend-check alleen is nooit voldoende.

## Beoogde overgang
1. Een geregistreerd beheeraccount aanmaken via een vertrouwde Supabase Admin-route.
2. De rol uitsluitend aan serverzijde in `raw_app_meta_data` / `app_metadata` zetten; nooit via `user_metadata`.
3. Policies op examendata en `exam-inbox` beperken tot `authenticated` met expliciete admin-claim.
4. De aangepaste `inventory-exam-upload` uit deze branch gecontroleerd deployen: echte gebruiker valideren met `auth.getUser(token)` en `app_metadata.role` controleren; anonieme gebruikers weigeren.
5. Privé-downloads via een geautoriseerde Edge Function en kortlevende signed URL's aanbieden.
6. RLS-tests uitvoeren voor anon, gewone gebruiker en admin vóór de dashboarddata wordt aangesloten.

## Nog niet geïmplementeerd
- Geen database- of Storage-policywijzigingen.
- De Edge Function-bron is op deze branch aangepast, maar nog niet gedeployed.
- Geen downloadpakket gekoppeld.
- Geen dashboardqueries of publicatieacties.
