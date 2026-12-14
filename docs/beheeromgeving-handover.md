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


## Workflowdiagnose — 14 december 2026
- Run #3572 (`49235295847`) faalde in zowel `validate` als `browser-practical` doordat `scripts/validate-site.mjs` nog onvoorwaardelijk de verouderde exports `exam-mcq.json`, `exam-open.json` en `exam-contexts.json` inlas.
- De actuele examenoefenmodule wordt inmiddels opgebouwd uit `exam-data/bioscope-examenoefenen.json`, gegenereerd vanuit de vaste Examenverwerker-synchronisatiebranch. In de browserjob leverde dat 16 examens en 691 vragen op; alle 691 waren gerubriceerd, maar de validatiestap stopte daarna op de oude exportbestanden.
- In commit `e386c1f167b7ace8c5486a21e0233550713d1bbf` is de legacyvalidatie conditioneel gemaakt: alleen wanneer alle drie oude exports aanwezig zijn, worden de bijbehorende historische controles uitgevoerd. De controles op de centrale dataset en de website blijven actief.
- Nieuwe workflowrun en volledige validatie moeten nog worden afgewacht. PR #54 blijft open; niet mergen zolang de controles niet groen zijn.


## Aanvullende workflowcorrectie — 14 december 2026
- Bij het nalopen van de resterende validatiestappen bleek dat de workflow nog naar een oude beheerpagina `beheer-7f4d9b2c/index.html` verwees en daar oude tabellen verwachtte. De actuele PR bevat `beheer/index.html`; dit was een tweede, onafhankelijke workflowbreuk.
- De workflow controleert nu de daadwerkelijke beheerpagina: module-script syntaxis, wachtwoordlogin, server-beheerde `app_metadata`-rolcontrole, sessie-instellingen en afwezigheid van een service-role key in frontendcode. Dit valideert de toegangspoort, niet de nog niet gebouwde dashboardmodules.
- Laatste workflowcodecommit: `3953b3654f11802a29058f61de4bf6ec6e92171b`. Nieuwe PR-run moet de correcties nog volledig uitvoeren; PR #54 blijft open en wordt niet gemerged zolang alle relevante jobs niet slagen.


## Validatie examendataset — 14 december 2026
- Run #3578: de browsercontrole van de nieuwe oefenmodule is geslaagd. De actuele dataset is opgebouwd met 16 examens, 691 vragen en 97 contextgroepen; de browserjob is groen.
- De sitevalidator slaagde ook voor de publicatiedata en de nieuwe frontend. De resterende fout zat in `scripts/validate-exam-snippets.py`, dat uitsluitend `exam-mcq.json`, `exam-open.json` en `exam-contexts.json` probeerde te lezen.
- Commit `d428d616baea28e946860ff327aa996873052b09` voegt een validatorpad toe voor `exam-data/bioscope-examenoefenen.json`: aantallen, unieke IDs, examenkoppelingen, rubricering, wederkerige contextgroepkoppelingen en URL-vormen van vraag- en contextafbeeldingen worden gecontroleerd. De afzonderlijke lokale CV-snippetvalidatie blijft behouden. De volledige historische crop-regressiesuite blijft actief wanneer de oude exports aanwezig zijn.
- Nieuwe workflowuitvoering moet nog aantonen dat de validator en alle overige jobs slagen. PR #54 blijft open en wordt niet gemerged voordat alle relevante controles groen zijn.


## Aanpassing renderworkflow — 14 december 2026
- Run #3578 bevestigde dat de Chromium-browsercontrole van de nieuwe oefenmodule slaagt. De validatiejob faalde daarna in de historische afbeeldingsvalidator doordat de oude JSON-exportbestanden ontbreken; die validator is inmiddels uitgebreid met controles op de centrale dataset en CV-snippets.
- Een afzonderlijke `Render exam snippets`-workflow startte onbedoeld mee doordat wijzigingen aan de validator deze legacy-renderworkflow activeerden. Die workflow probeert specifieke oude uitsneden voor Havo 2025-I te regenereren via `exam-open.json`. De renderworkflow is alleen bedoeld voor wijzigingen aan bron-PDF's en de legacy-render-/extractiescripts; wijzigingen aan de validator zelf hoeven geen bronafbeeldingen opnieuw te renderen.
- Daarom zijn de triggerpaden voor `scripts/validate-exam-snippets.py` en de renderworkflow zelf verwijderd uit `.github/workflows/render-exam-snippets.yml`. De CV-snippetgenerator blijft onderdeel van de expliciete renderworkflow; de centrale datasetvalidator controleert de CV-snippets bij websitevalidatie.
- De volgende volledige `Validate website`-run moet nog bevestigen dat de nieuwe centrale datasetvalidator slaagt. PR #54 blijft open en niet gemerged.
