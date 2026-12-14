# Handover — BioScope-beheeromgeving

Laatst bijgewerkt: 14 december 2026

## Werkbranch
`ontwikkeling/bioscope-beheeromgeving`, gestart vanaf `ontwikkeling/bioscope-v11-geintegreerd`. `main` en de livewebsite zijn niet gewijzigd.

## Eerste implementatie
- `beheer/index.html`: eerste beheerlogin en dashboardstructuur.
- Supabase Auth via de publishable key en supabase-js 2.120.0.
- Toegangspoort controleert `app_metadata.role === "admin"` of `app_metadata.roles` met `admin`.
- Geen openbare registratie en geen service-role key in de browser.
- Dashboardkaarten voor Examenverwerker, examendatabase, rubricering en publicatie.

## Kritieke beveiligingsbevinding — eerst oplossen
Supabase-project `xhlkjruauimxrjyvqiac`:
- 2.397 Auth-gebruikers, allemaal anoniem; 0 geregistreerde gebruikers en 0 app-admins (14-12-2026).
- Policies `Temporary hidden-admin access to exam jobs/events` geven `anon` volledige `ALL`-toegang op `public.exam_ingest_jobs` en `public.exam_ingest_events`.
- Policies `Temporary hidden-admin ... exam inbox` geven `anon` volledige lees-/schrijf-/verwijdertoegang op Storage-bucket `exam-inbox`.
- Edge Function `inventory-exam-upload` accepteert expliciet `is_anonymous === true`.
- Bucket `exam-inbox` is als private gemarkeerd, maar de anon-policies omzeilen die privacy.

Dit is niet geschikt voor de nieuwe beheeromgeving. De pagina toont daarom nog geen data en geeft geen downloadlinks.

## Volgende stappen
1. Vraag de gebruiker om het e-mailadres waarmee het eerste persoonlijke beheeraccount moet worden uitgenodigd.
2. Maak/inviteer dat account via een vertrouwde Supabase Admin-route en stel de rol server-side in `app_metadata` in.
3. Maak een versiebeheerbare migratie voor het verwijderen van de tijdelijke `anon`-policies en het toevoegen van admin-only RLS- en Storage-policies.
4. Pas `inventory-exam-upload` aan om uitsluitend niet-anonieme gebruikers met server-beheerde admin-rol te accepteren.
5. Test toegang als anon, gewone gebruiker en admin; controleer ook signed download URLs.
6. Koppel daarna de dashboardlijst aan `exam_ingest_jobs` en events.
7. Integreer het Windows-downloadpakket via private opslag / geautoriseerde signed URL.
8. Voeg de beheerroute toe aan de BioScope-startpagina en valideer de volledige site.

## Grenzen
- Niet mergen naar `main` en niet live publiceren zonder afzonderlijke afrondingsbeslissing.
- Geen service-role key in frontendcode, GitHub Pages of downloadpakket.
- Geen admin-rol afleiden uit `user_metadata`.
- Geen examen- of downloadgegevens in de nieuwe UI tonen zolang de backendpolicies nog anonieme toegang toestaan.
