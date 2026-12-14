# Handover — BioScope-beheeromgeving

Laatst bijgewerkt: 14 december 2026

## Werkbranch
`ontwikkeling/bioscope-beheeromgeving-main`, gestart vanaf `main`. Review: [PR #54](https://github.com/aadpors/biologie-in-ontwikkeling/pull/54), draft. `main` en de livewebsite zijn niet gewijzigd.

## Eerste implementatie
- `beheer/index.html`: eerste beheerlogin en dashboardstructuur.
- Supabase Auth via de publishable key en supabase-js 2.120.0.
- Toegangspoort controleert uitsluitend `app_metadata.role === "admin"`.
- Geen openbare registratie en geen service-role key in de browser.
- Homepage-footer bevat een link naar `/beheer/` (alleen op deze PR-branch).
- Dashboardkaarten voor Examenverwerker, examendatabase, rubricering en publicatie.


## Validatie 14 december 2026
- PR #54 staat open voor review, niet gemerged.
- Websitevalidatie is gestart als workflowrun #3569 (run-ID `49230615951`); status bij laatste controle: pending, nog geen jobs beschikbaar.
- De admin-only SQL is in Supabase getest binnen een expliciete transactie die met `ROLLBACK` eindigde. De SQL werd syntactisch geaccepteerd; daarna is gecontroleerd dat alle bestaande tijdelijke policies nog aanwezig zijn. Er zijn dus geen databasewijzigingen uitgevoerd.
- De huidige Supabase policies blijven op dit moment onveilig voor productie. De overgang wordt pas uitgevoerd nadat het eerste geregistreerde admin-account is aangemaakt en de nieuwe Edge Function klaarstaat.
- De Edge Function-bron in deze branch weigert anonieme gebruikers en vereist `app_metadata.role = 'admin'`; de functie is nog niet gedeployed.

## Kritieke beveiligingsbevinding — eerst oplossen
Supabase-project `xhlkjruauimxrjyvqiac`:
- 2.397 Auth-gebruikers, allemaal anoniem; 0 geregistreerde gebruikers en 0 app-admins (14-12-2026).
- Policies `Temporary hidden-admin access to exam jobs/events` geven `anon` volledige `ALL`-toegang op `public.exam_ingest_jobs` en `public.exam_ingest_events`.
- Policies `Temporary hidden-admin ... exam inbox` geven `anon` volledige lees-/schrijf-/verwijdertoegang op Storage-bucket `exam-inbox`.
- Edge Function `inventory-exam-upload` accepteert expliciet `is_anonymous === true`.
- Bucket `exam-inbox` is als private gemarkeerd, maar de anon-policies omzeilen die privacy.

Dit is niet geschikt voor de nieuwe beheeromgeving. De pagina toont daarom nog geen data en geeft geen downloadlinks.

## Eerste beoogde beheeraccount
- E-mailadres door gebruiker bevestigd: `pos@calvijncollege.nl`.
- Er is nog geen uitnodiging verstuurd: de beschikbare Supabase-integratie biedt geen Auth Admin-invite-actie. Verstuur de uitnodiging via Supabase Dashboard → Authentication → Users → Invite user.
- Na acceptatie: ken uitsluitend server-side `app_metadata.role = 'admin'` toe. Controleer daarna de login in `/beheer/` voordat policies of Edge Functions worden omgezet.

## Volgende stappen
1. Vraag de gebruiker om het e-mailadres waarmee het eerste persoonlijke beheeraccount moet worden uitgenodigd.
2. Maak/inviteer dat account via een vertrouwde Supabase Admin-route en stel de rol server-side in `app_metadata` in.
3. Maak een versiebeheerbare migratie voor het verwijderen van de tijdelijke `anon`-policies en het toevoegen van admin-only RLS- en Storage-policies.
4. Deploy de in deze branch aangepaste `inventory-exam-upload` pas nadat de adminrol en RLS-migratie actief zijn.
5. Test toegang als anon, gewone gebruiker en admin; controleer ook signed download URLs.
6. Koppel daarna de dashboardlijst aan `exam_ingest_jobs` en events.
7. Integreer het Windows-downloadpakket via private opslag / geautoriseerde signed URL.
8. Valideer de volledige site en de beheerroute via de PR-workflows.

## Grenzen
- Niet mergen naar `main` en niet live publiceren zonder afzonderlijke afrondingsbeslissing.
- Geen service-role key in frontendcode, GitHub Pages of downloadpakket.
- Geen admin-rol afleiden uit `user_metadata`.
- Geen examen- of downloadgegevens in de nieuwe UI tonen zolang de backendpolicies nog anonieme toegang toestaan.
