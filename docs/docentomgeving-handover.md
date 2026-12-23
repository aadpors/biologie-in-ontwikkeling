# Handover — centrale docentomgeving en privacyverklaring

**Laatst bijgewerkt:** 23 december 2026  
**Werkbranch:** feature/docentomgeving-auth-privacy  
**Basis:** main  
**Status:** stap 1 (inventarisatie) en stap 2 (server-side automatische docentrol) afgerond. De roltrigger is in productie toegepast en getest; de frontendregistratie, centrale login en privacyverklaring zijn nog niet gebouwd.

## Doel

BioScope krijgt één centrale docentomgeving met:
- een openbare landingspagina die uitlegt wat de docentomgeving biedt;
- inloggen met e-mailadres en een eenmalige magic link;
- account aanmaken;
- één blijvende sessie per browser/apparaat, gedeeld door alle docentpagina's;
- centrale rolcontrole voor alle docentfunctionaliteit;
- stemmen op publicaties die aan het docentaccount zijn gekoppeld en daardoor tussen apparaten synchroniseren;
- een openbare, begrijpelijke privacyverklaring en waar nodig een aparte korte uitleg voor leerlingen.

De openbare startpagina en de leerlingomgeving blijven zonder docentlogin toegankelijk. De beheeromgeving blijft afzonderlijk afgeschermd voor admin.

## Stap 1 — bestaande situatie geïnventariseerd

### Pagina's en auth

- toetsen.html: docentlogin via Supabase Auth signInWithOtp, met shouldCreateUser=false; de pagina accepteert app_metadata.role met waarde teacher of admin. De Supabase-client heeft persistSession=true, autoRefreshToken=true en detectSessionInUrl=true.
- oefenset-rapportage.html: eigen aanmeldformulier, maar dezelfde Supabase-authenticatie en dezelfde rollen teacher/admin.
- bibliotheek.html: nog publiek toegankelijk. De stemfunctie maakt via signInAnonymously() anonieme Supabase-sessies aan. De stemtotalen komen uit publication_feedback_totals().
- beheer/index.html: afzonderlijke controle op de serverbeheerde rol admin; dit blijft een beheerfunctie en wordt niet opengesteld voor gewone docentaccounts.
- examenoefenen.html: publieke leerlingomgeving met eigen leerlingauthenticatie en eigen Supabase-storage key. Deze leerlinglogin mag niet worden verward met de docentlogin.
- De repository bevat nog geen openbare privacyverklaring.

### Rollen en beveiliging

- De databaserolcontrole leest app_metadata.role; user_metadata of browserinput mag nooit als autorisatiebron worden gebruikt.
- Oefenset-RLS en de rapportagefuncties controleren het eigenaarschap van de docent. Deze server-/databasecontroles moeten behouden blijven.
- Nieuwe docentaccounts mogen niet door clientcode zelf de rol teacher kunnen toekennen.
- Besluit van de eigenaar: elke nieuwe, permanente e-mailregistratie wordt automatisch docent. Een leerling die zich als docent registreert, wordt geaccepteerd; de docentrol geeft geen toegang tot beheerfuncties, andere docentenaccounts of andermans oefensets.
- De server-side roltoekenning is geïmplementeerd in migratie 20261223202448_auto_assign_teacher_role. De trigger slaat anonieme gebruikers, accounts met bioscope_account_type=learner, het synthetische learners.bioscope.invalid-domein en bestaande admin-/teacherrollen over.
- De trigger is in productie toegepast. Tijdelijke databasetests voor e-maildocent, anoniem, leerling en admin zijn geslaagd; testaccounts zijn verwijderd. De functie is niet rechtstreeks uitvoerbaar door anon, authenticated of service_role.
- De frontend gebruikt op dit moment nog shouldCreateUser=false; gebruikers kunnen zich dus nog niet via de website registreren. De volgende stap is de docentlandingspagina met afzonderlijke knoppen voor inloggen en account aanmaken (shouldCreateUser=true bij registratie).
- Een geverifieerde magic link is eenmalig. De docent bewaart het e-mailadres waarmee het account is aangemaakt, niet een oude link.
- Bij persistSession=true bewaart Supabase de sessie in localStorage. Op hetzelfde browserprofiel blijft de docent ingelogd, ook na opnieuw openen; een nieuw apparaat heeft een nieuwe magic link nodig.

### Publicatiestemmen

- publication_feedback bevat per account, publicatie en doelgroep de stem en tijdstempels.
- De huidige RLS-policies en aggregate RPC zijn expliciet beperkt tot anonieme Auth-gebruikers.
- De bestaande anonieme rijen zijn niet betrouwbaar aan een nieuw docentaccount te koppelen. Behoud de bestaande data. Ontwerp de migratie zo dat oude gezamenlijke totalen niet ongemerkt verdwijnen en nieuwe docentstemmen over apparaten heen terugkomen.
- Voer geen migratie uit die anonieme stemmen verwijdert of ze aan willekeurige docenten toewijst.

### Privacydata

De volledige feitelijke inventaris staat in privacyverklaring-inventarisatie.md. Belangrijke categorieën:
- docent e-mailadres, Auth-ID, rol en persistente sessie;
- leerlingcode (door BioScope gegenereerd), pincode-authenticatie, antwoorden, zelfbeoordelingen en voortgang;
- in gedeelde oefensets: antwoorden en eerste pogingen, punten, voortgang en pseudonieme leerlingcode;
- publicatiestemmen;
- generieke gebruiksevents zonder account-, IP-, sessie- of apparaat-ID in de eigen eventtabel;
- tijdelijke lokale browseropslag;
- HMAC-gehashte IP-/logincombinaties voor misbruikbeperking;
- beperkte beheer-/exameninvoerloggegevens;
- voorbereid AI-gebruik alleen als metadata; de BioScope AI-Worker is nog niet uitgerold.

## Ontwerpafspraken voor de volgende stappen

1. **Eén gedeelde Supabase-clientconfiguratie en auth-helper.** Alle docentpagina's moeten dezelfde projectconfiguratie gebruiken, dezelfde persistente sessie herkennen en dezelfde teacher/admin rolcontrole toepassen. Houd de SDK-versie consistent en gepind.
2. **Centrale docentlandingspagina.** Beschrijf oefensets, leerlingrapportage, bibliotheek/publicaties en docentvoorkeuren. Toon opties om in te loggen en een account aan te maken. Bewaar na login de beoogde bestemming zodat een docent terugkeert naar de opgevraagde pagina.
3. **Toegang per paginatype.** Bibliotheek en docentgereedschap worden docent-only; leerlingpagina's blijven publiek/leerlinggericht; beheer- en AI-bronreview blijven admin-only.
4. **Accountaanmaak.** Besluit is genomen: iedere nieuwe permanente e-mailregistratie wordt automatisch teacher. De database-trigger is al toegepast; bouw nu de registratie-interface met Supabase magic link en shouldCreateUser=true. Geef nooit vanuit browsercode app_metadata.role uit.
5. **Stemmen migreren.** Maak de bestaande stemmen geschikt voor ingelogde docenten met RLS die alleen de eigen stemmen laat lezen/wijzigen. Aggregate totalen moeten veilig blijven. Behoud oude anonieme stemmen; bepaal hoe deze als historische totalen worden meegeteld. Geen verlies of automatische identiteitstoewijzing.
6. **E-mailtemplate.** Leg expliciet uit: de link is eenmalig; bewaar het e-mailadres waarmee het account is aangemaakt; op een nieuw apparaat vraag je via de docentomgeving een nieuwe link aan; een reeds ingelogde browser onthoudt de sessie. De exacte Supabase Auth e-mailtemplate moet in het Dashboard worden gecontroleerd/aangepast.
7. **Privacyverklaring.** Maak pas een publieke pagina nadat de verwerkingsverantwoordelijke, contactgegevens, rechtsgronden, bewaartermijnen, verwerkers/subverwerkers, doorgiften en procedure voor privacyverzoeken zijn vastgesteld. Link de verklaring vanaf docentlogin, landingspagina, bibliotheek en leerlingomgeving. Schrijf ook een korte, begrijpelijke leerlinguitleg.
8. **Tests.** Test loginlink op dezelfde en nieuwe browser, meerdere apparaten, refresh en sessievernieuwing, logout, rolweigering, directe URL-toegang, stem lezen/wijzigen/verwijderen, behoud van oude stemtotalen, leerlinglogin en rapportage-isolatie. Test alle bestaande browser- en Supabase/RLS-tests.

## Openstaande besluiten / informatie

- Wie is formeel verwerkingsverantwoordelijke voor BioScope: een zelfstandige BioScope-aanbieder of Calvijn College / een andere rechtspersoon?
- Wat is het formele privacycontactadres en postadres? Is er een FG/privacyfunctionaris?
- Bestaande, oudere Auth-accounts zonder teacher/adminrol worden niet automatisch gepromoveerd; identificeer en beoordeel zo'n account alleen wanneer de eigenaar daar aanleiding toe geeft.
- Welke bewaartermijnen zijn passend en worden technisch uitgevoerd?
- Hoe moeten historische anonieme stemmen na de omzetting worden meegeteld?
- Welke afspraken en subverwerkers gelden voor GitHub en Supabase?

## Wijzigingen in stap 1 en 2

- Nieuw: docs/privacyverklaring-inventarisatie.md.
- Nieuw: dit handoverdocument.
- Nieuw: supabase/migrations/20261223202448_auto_assign_teacher_role.sql.
- Productiemigratie toegepast en geregistreerd als 20261223202448 (auto_assign_teacher_role).
- Tijdelijke SQL-smoketest: nieuwe e-mailaccount krijgt teacher; anonieme sessie krijgt geen rol; gemarkeerde leerlingaccount krijgt geen rol; bestaande adminrol blijft behouden. Alle vier testaccounts zijn in de test verwijderd.
- Directe EXECUTE-rechten op de triggerfunctie gecontroleerd: anon, authenticated en service_role hebben geen EXECUTE.
- Geen bestaande accounts, rollen, stemmen, oefensets of leerlinggegevens gemigreerd of gewijzigd. Geen frontend gewijzigd; accountregistratie is nog niet bereikbaar via de website.
- Security Advisor vertoonde geen nieuwe melding voor deze private triggerfunctie. De al bestaande meldingen over oefenset-RPC's, RLS/no-policy in private tabellen en auth-instellingen zijn niet aangepast.
