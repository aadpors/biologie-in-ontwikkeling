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


## Validatie en beveiligingsstatus — 14 december 2026
- PR #54 staat open voor review, niet gemerged. `main` en de livewebsite zijn niet gewijzigd.
- Eerste account `pos@calvijncollege.nl` is via de Supabase-uitnodiging aangemaakt en het e-mailadres is bevestigd.
- Server-beheerde `auth.users.raw_app_meta_data.role = 'admin'` is toegekend en gecontroleerd. De rol staat niet in `user_metadata`.
- Edge Function `inventory-exam-upload` is bijgewerkt en gedeployed als versie 3. De functie controleert een geldige gebruiker en weigert anonieme sessies en accounts zonder `app_metadata.role = 'admin'`.
- Migratie `secure_exam_ingest_admin_only` is succesvol toegepast op Supabase-project `xhlkjruauimxrjyvqiac`.
- Verificatie: alleen de nieuwe admin-RLS-policies staan op `exam_ingest_jobs`, `exam_ingest_events` en Storage-objecten voor `exam-inbox`; de bucket blijft `public=false`.
- De oude tijdelijke anonieme policies zijn verwijderd. Anonieme toegang tot deze exam-invoer is daarmee afgesloten.
- De SQL was vooraf binnen een transactie met ROLLBACK getest; de daadwerkelijke migratie is daarna afzonderlijk toegepast.

## Huidige aandachtspunten
- Na het toekennen van de rol moet de beheerder opnieuw aanmelden om een JWT met de nieuwe app_metadata-claim te krijgen.
- De browserlogin en volledige end-to-end autorisatietest moeten nog worden uitgevoerd.
- De beheerpagina is nog een eerste dashboardstructuur; de kaarten zijn nog geen volledig werkende modules. Er is nog geen gevalideerde download-/syncworkflow vanuit deze pagina.
- De websiteworkflow #3569 (run-ID `49230615951`) was bij de eerdere controle pending; controleer de actuele workflowstatus voordat PR #54 wordt gemerged.

## Resterende implementatie
1. Meld opnieuw aan op `/beheer/` zodat de JWT de adminrol bevat en controleer de login.
2. Test expliciet dat anon en een gewone authenticated gebruiker geen toegang hebben tot exam jobs, events of de private bucket; test admin-toegang.
3. Koppel de dashboardlijst aan `exam_ingest_jobs` en events.
4. Integreer het Windows-downloadpakket via private opslag en geautoriseerde download/signed URL.
5. Bouw de verdere beheerfuncties voor rubricering, koppeling aan thema's/eindtermen en publicatie naar de examenoefenmodule.
6. Valideer de volledige site en beheerroute via de PR-workflows.

## Grenzen
- Niet mergen naar `main` en niet live publiceren zonder afzonderlijke afrondingsbeslissing.
- Geen service-role key in frontendcode, GitHub Pages of downloadpakket.
- Geen admin-rol afleiden uit `user_metadata`.
- Geen examen- of downloadgegevens in de nieuwe UI tonen zolang de backendpolicies nog anonieme toegang toestaan.
