# Handover — leerlingprofielen en voortgang in BioScope

Laatst bijgewerkt: 16 december 2026

## Status

- Ontwikkelbranch: `feature/leerlingprofielen-voortgang`.
- Basis: huidige `main`; hoofdbranch is niet aangepast.
- Nog geen PR gemerged en geen Supabase-migratie of Edge Function op productie uitgevoerd.
- Eerste implementatie staat in de branch en moet door CI en functionele tests worden gevalideerd.

## Functioneel ontwerp

- Oefenen zonder account blijft beschikbaar.
- Leerlingen kunnen zelf een profiel aanmaken; er is geen vooraf aangemaakte klas of docentaccount nodig.
- Bij registratie genereert de server een willekeurige code van 10 tekens. De leerling kiest een pincode van 8–12 cijfers.
- De code wordt alleen na registratie getoond. Er is geen e-mailadres nodig.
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
- `bioscope_private.learner_signup_attempts` en een security-definer RPC beperken accountaanmaak tot maximaal 100 profielen per uur per gehashte IP-identificatie. De limiet is bewust ruim genoeg voor een klas of schoolnetwerk met één gedeeld IP-adres. Het IP-adres zelf wordt niet opgeslagen.

### Edge Function

`supabase/functions/bioscope-learner-accounts/index.ts`

- `supabase/functions/bioscope-delete-learner-account/index.ts` verwerkt verwijderverzoeken alleen met een geldige JWT, controleert dat de gebruiker een leerlingaccount met profielrecord is en verwijdert daarna het Auth-account. De gekoppelde profiel- en voortgangsrecords worden door `ON DELETE CASCADE` verwijderd.

- `supabase/config.toml` zet voor deze publieke registratie-endpoint expliciet `verify_jwt = false`: er is vóór registratie nog geen gebruikers-JWT. De functie controleert zelf de toegestane website-origin en hanteert server-side een aanmaaklimiet per IP. De origincontrole is CORS-bescherming, geen zelfstandige authenticatie.

- Maakt via Supabase Auth een bevestigd account met een intern, niet-bezorgbaar e-mailadres aan.
- De leerlingcode wordt cryptografisch willekeurig gegenereerd.
- De pincode wordt door Supabase Auth gehasht opgeslagen; nooit als profielveld. Het accounttype `learner` staat in server-beheerde `app_metadata`, niet in door gebruikers wijzigbare `user_metadata`.
- Service-role secrets blijven uitsluitend server-side.
- Alleen bekende BioScope- en lokale ontwikkelorigins worden toegelaten.

### Oefenmodule

`examenoefenen.html`

- Profiel aanmaken en inloggen via leerlingcode/pincode.
- Afzonderlijke Supabase-authopslag voor de leerlingmodule.
- Voortgang per vraag wordt gesynchroniseerd.
- Offline wijzigingen blijven tijdelijk lokaal in een accountgebonden wachtrij staan. Bij opnieuw verbinden krijgen nog niet gesynchroniseerde lokale wijzigingen voorrang op de cloudversie; zo gaat een wijziging niet verloren door een afwijkende klok op het apparaat.
- Bij uitloggen wordt de lokale weergave leeggemaakt; cloudvoortgang blijft bij het profiel.
- Geen profiel is nodig om de bestaande oefenmodule te gebruiken.

## Nog te doen vóór productie

1. CI laten slagen; de browserproef controleert nu ook dat registratie en inloggen afzonderlijk openen/sluiten en dat gastgebruik beschikbaar blijft. De echte Auth-, RLS- en synchronisatieflows moeten nog tegen een geïsoleerde Supabase-testomgeving worden getest.
2. Edge Function en migratie op een aparte testomgeving toepassen; registratie, verkeerde pincode, inloggen op tweede browser, RLS en cross-account-isolatie testen.
3. Zelf verwijderen is inmiddels beschikbaar via een bevestigde actie in het leerlingprofiel; de Edge Function controleert de actieve Auth-sessie en het profielrecord en verwijdert het Auth-account (waarmee de gekoppelde voortgang door foreign-key-cascades verdwijnt). Zonder leerlingcode én pincode is er geen account-herstel; dit wordt vóór publicatie duidelijk vermeld.
4. Privacytekst en bewaartermijn vaststellen. Leerlingcode is pseudoniem, maar voortgang blijft persoonsgegevens-gerelateerd.
5. Pas na akkoord migratie en Edge Function op de productieomgeving toepassen.
6. Daarna benchmarkfunctie ontwerpen: uitsluitend geaggregeerde resultaten, minimum groepsgrootte en geen individuele openbare ranglijst.

## Rollback

- De wijziging is geïsoleerd in deze featurebranch.
- Voor productie is nog niets uitgerold.
- Bij afwijzing kan de branch/PR worden gesloten; `main` en de productie-Supabase-database blijven ongewijzigd.
- Na een eventuele testmigratie kan de migratie op de testomgeving worden teruggedraaid door de twee publieke tabellen, de RPC en de private rate-limit tabel/functie te verwijderen. Doe dit niet op productie zolang leerlingaccounts bestaan.
