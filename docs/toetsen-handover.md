# Handover — BioScope oefensets

Laatst bijgewerkt: 15 december 2026

## Doel
Dit is nadrukkelijk **geen summatief toets- of beoordelingssysteem**. De docent stelt oefensets samen rond een hoofdstuk, thema, concept, context of eindterm. De docent deelt een link/code; leerlingen oefenen zelfstandig in hun eigen tempo. Er is geen inlevering, cijfer, puntenregistratie of docentbeoordeling.

## Databron en samenstellen
- Bron: `exam-data/bioscope-examenoefenen.json`, de actuele Examenverwerker-dataset.
- Bij start van deze bouw: 16 examens, 691 vragen en 97 contextgroepen.
- Filters: niveau, examenjaar, vraagtype, thema, concept, eindterm en vrije zoekterm.
- Vragen worden gegroepeerd per context; contextfragmenten en vraagafbeeldingen blijven behouden.
- Docent kan een concept opslaan/heropenen, aanpassen en delen.
- Gepubliceerde oefenset krijgt een willekeurige 20-hexadecimale code en een deelbare leerlinglink. Leerlingen kunnen de link openen of via de link in de leerlingomgeving naar de oefensetpagina gaan en daar de code handmatig invoeren.
- Vraagvolgorde kan per leerling willekeurig worden gemaakt.

## Leerlingervaring
- Geen naamveld, geen inleverknop, geen inzendingen en geen cijfers.
- Meerkeuze: na de poging feedback met het juiste antwoord, als een betrouwbare antwoordletter beschikbaar is.
- Open en gesloten vragen: leerling vergelijkt het eigen antwoord met het beschikbare antwoordmodel/toelichting.
- Feedback verschijnt na klikken op “Bekijk feedback”.
- Leerlingantwoorden blijven in de browser en worden niet naar Supabase verstuurd of opgeslagen.
- Antwoordmodellen zijn in deze oefencontext bewust beschikbaar na de poging: het is formatieve feedback, geen afgeschermde toetsuitslag.

## Beveiliging en opslag
- Tabellen: `teacher_practice_sets` en `teacher_practice_set_items`; beide hebben RLS.
- Alleen bestaande accounts met server-beheerde `app_metadata.role = admin|teacher` kunnen sets maken en beheren.
- Leerlingen starten bij openen een anonieme Supabase Auth-sessie en halen uitsluitend gepubliceerde sets op via de deelcode-RPC.
- Docent-RPCs gebruiken SECURITY INVOKER en de docent-RLS-policies. De openbare deelcode-RPC is een invoker-wrapper naar een SECURITY DEFINER-helper in het niet-blootgestelde schema `bioscope_private`; die helper eist `auth.uid()` en een geldige gepubliceerde deelcode. Controleer vóór uitrol dat `bioscope_private` niet is opgenomen in de exposed schemas van de Data API.
- Geen leerlingprofielen, inzendingen, punten of beoordelingsdata worden bijgehouden.
- Geen service-role key in frontendcode.
- Migratie is nog niet op productie toegepast.

## Validatie en vrijgave
- Gerichte validator controleert syntaxis, docentrol, RLS, anonieme leerlingauthenticatie, private deelcode-helper, feedback en afwezigheid van inlever-/cijferlogica.
- CI valideert de huidige oefensetimplementatie met Chromium-browserproeven, PostgreSQL 16 en een tijdelijke lokale Supabase-stack met echte GoTrue- en PostgREST-diensten.
- De lokale integratietest controleert docentlogin, concept-/publicatie-RPC's, anonieme leerlingauthenticatie, deelcode-ophalen, RLS en private-schema-exposure.
- Controleer desktop en mobiel en dat leerlingclients geen docentbeheer kunnen uitvoeren; deze routes worden in de browserproeven afgedekt.
- Pas pas daarna de migratie toe op productie en publiceer de pagina.

## Aanvullende controle 15 december 2026
- Visuele browserreview van docent- en leerlingweergave uitgevoerd via de CI-screenshots (desktop en mobiel); geen horizontale overflow in de geteste studentweergave.
- Review van de actuele examendataset bracht een schema-afwijking aan het licht: meerkeuzeopties gebruiken `letter`, niet `key`. De leerlingweergave ondersteunt nu beide veldnamen en de browserfixture gebruikt het echte veld `letter`.
- De actuele dataset bevat veel meerkeuze-antwoorden die nog niet expliciet zijn nagekeken. De oefenset bewaart bij die vragen daarom geen antwoordletter of losse letter uit `answerText` als feedback; de browserproef controleert dit met een echte vraag uit de dataset.
- De brede examen-oefenmodulebrowserproef faalde één keer door een tijdelijke `ECONNRESET` bij een GitHub Raw HEAD-request, niet door een ontbrekend bestand. De afbeeldingsinventariscontrole probeert tijdelijke netwerkfouten en HTTP 429/5xx nu maximaal drie keer opnieuw.
- De SQL-RPC valideert nu expliciet eerst dat de itempayload een JSON-array is voordat de arraylengte wordt gelezen.
- De nieuwste volledige CI-run moet opnieuw groen worden na deze wijzigingen. De productiemigratie is niet toegepast; er is nog geen afzonderlijke Supabase-testomgeving beschikbaar in het gekoppelde account.


## Gratis PostgreSQL-integratietest 15 december 2026
- Er wordt geen betaalde Supabase-branch aangemaakt. De gekoppelde Supabase-omgeving blijft productie en is niet aangepast.
- Om de migratie toch echt door PostgreSQL te laten uitvoeren, is workflow `.github/workflows/practice-sets-postgres.yml` toegevoegd. GitHub Actions start hiervoor een wegwerp-PostgreSQL 16-service; deze wordt na de job verwijderd.
- Testscript: `tests/practice-sets-postgres-test.sql`. Het maakt minimale `auth.uid()`/`auth.jwt()`-stubs en controleert migratie-uitvoering, docent aanmaken/publiceren, anonieme leerlingtoegang via deelcode, directe tabelafscherming, eigenaarsscheiding en weigering van een niet-geauthenticeerde anon-rol.
- De eerste twee runs vonden fouten in het testscript zelf (psql-variabele binnen DO-blok; daarna een verkeerd gequote apostrof). Deze zijn hersteld. De PostgreSQL-integratierun is inmiddels geslaagd op commit `35224d9cba3eedbecb07c0914932b330c62194a5` (run 49525210736).
- Deze PostgreSQL-test is nadrukkelijk geen volledige Supabase-integratietest: GoTrue, PostgREST-schema-exposure en de echte JWT-claimsconfiguratie worden hiermee niet nagebootst. Daarvoor is later een gratis lokale Supabase CLI-stack of een aparte handmatige acceptatietest nodig.
- PR #56 blijft draft; niets is samengevoegd en de migratie staat niet op productie.


## Aanvullende verbetering 15 december 2026 — concepten veilig bijwerken
- Visuele review van de CI-screenshots: docentbouwer en leerlingweergave zijn bruikbaar op desktop en mobiel; geen horizontale overflow in de geteste leerlingweergave.
- Bij code-review bleek dat het bijwerken van een bestaand concept drie losse databasebewerkingen uitvoerde (set bijwerken, oude vragen verwijderen, nieuwe vragen invoegen). Bij een netwerkfout tussen verwijderen en invoegen kon een concept zonder vragen achterblijven.
- Dit is vervangen door de nieuwe SECURITY INVOKER-RPC `update_teacher_practice_set`. Titel, instructie, instellingen en volledige vraagselectie worden nu in één PostgreSQL-transactie bijgewerkt. Alleen de eigenaar van een bewerkbaar concept met een server-beheerde docentrol kan dit uitvoeren.
- De wegwerp-PostgreSQL-integratietest controleert nu ook dat een conceptvraag daadwerkelijk atomair wordt vervangen vóór publicatie.
- Productiedatabase en productiepagina zijn niet aangepast. De nieuwe wijziging staat op een aparte branch en moet opnieuw door CI.


## Supabase Data API-controle
- Het gekoppelde project `xhlkjruauimxrjyvqiac` is aangemaakt op 16 november 2026, ná de Supabase-wijziging waarbij nieuwe tabellen niet meer automatisch aan de Data API worden blootgesteld.
- De oefensetmigratie bevat daarom expliciete GRANTs: alleen `authenticated` krijgt tabelrechten; de docent-RPCs zijn alleen voor `authenticated`; de deelcode-RPC is voor `anon` en `authenticated` en controleert zelf op een actieve Auth-sessie. De private helper blijft buiten de Data API.
- Dit volgt de actuele Supabase-richtlijn: GRANTs en RLS zijn afzonderlijke beveiligingslagen. De disposable PostgreSQL-test controleert de databaseprivileges en policies; de echte PostgREST-/Auth-koppeling is inmiddels ook succesvol getest met de lokale Supabase-stack (zie de aanvullende vrijgavecontrole onderaan).


- De Chromium-browserproef controleert nu ook het heropenen en bijwerken van een opgeslagen concept via `update_teacher_practice_set`, inclusief het opnieuw tonen van de bijgewerkte set in de docentlijst.


## Aanvullende vrijgavecontrole 15 december 2026
- De nieuwste volledige GitHub Actions-run op commit `63a64f5a8f35512c14476d5f4a6479fcd3af2579` is groen: websitevalidatie, docent-/leerlingbrowserproef, homepagebrowserproef en PostgreSQL 16-integratietest zijn geslaagd.
- De browserproef test ook concept heropenen en bijwerken, feedback, delen, leerlingcode en desktop-/mobiele weergave.
- Extra regressietest toegevoegd: een reeds gepubliceerde oefenset mag niet meer via de concept-update-RPC worden gewijzigd. De PostgreSQL-test wordt opnieuw uitgevoerd.
- In deze repository staat geen `supabase/config.toml`; een volledige lokale Supabase CLI-stack (GoTrue + PostgREST) is dus nog niet geconfigureerd. De huidige PostgreSQL-test simuleert alleen de relevante Auth-claims en controleert de echte migratie, RLS en databaseprivileges. De Auth/PostgREST-acceptatie blijft een expliciet vrijgavepunt.
- Productieproject en `main` zijn niet gewijzigd.

- De deelcode is aangescherpt van 48 naar 80 bits (20 hexadecimale tekens). De leerlingcode-invoer en browser-/PostgreSQL-tests controleren nu dezelfde lengte; de deelbare URL blijft de voorkeursroute.

- De PostgreSQL-regressietest controleert expliciet dat nieuw gegenereerde deelcodes 20 tekens lang zijn en dat een gepubliceerde set niet meer via de concept-RPC kan worden gewijzigd. De CI draait opnieuw op de actuele branchkop.


## Aanvullende vrijgavecontrole — echte Supabase Auth en PostgREST (15 december 2026)
- Er is nu een lokale Supabase CLI-configuratie toegevoegd in `supabase/config.jsonc`. De exposed Data API-schemas zijn beperkt tot `public` en `graphql_public`; `bioscope_private` is dus niet blootgesteld.
- Workflow `.github/workflows/practice-sets-supabase.yml` start een tijdelijke lokale Supabase-stack op GitHub Actions. De stack wordt na de test altijd gestopt en is niet gekoppeld aan het productieproject.
- Testscript `tests/practice-sets-supabase-smoke.mjs` voert echte GoTrue- en PostgREST-verzoeken uit: docentaccount aanmaken en inloggen, oefenset aanmaken en publiceren, anonieme leerlingauthenticatie, ophalen via deelcode, directe tabeltoegang afwijzen, private-schema-exposure afwijzen en wijziging van gepubliceerde sets afwijzen.
- De eerste uitvoering faalde door een ontbrekende `method: "POST"` bij de wachtwoordlogin in het testscript. Dit is hersteld; de daaropvolgende echte GoTrue/PostgREST-integratietest is geslaagd op commit `8f74dd9af063b6a75bacf361f697ed99cb0ee31e` (workflowrun 49587694239). De lokale stack is na afloop netjes gestopt.
- Dezelfde commit heeft ook een geslaagde PostgreSQL-integratietest (workflowrun 49587694240) en geslaagde websitevalidatie, docent-/leerlingbrowserproeven, homepageproef en examenmodulebrowserproef (workflowrun 49587694232).
- De eerdere vrijgaveopmerking dat een lokale Supabase-stack nog moest worden ingericht en dat Auth/PostgREST nog niet was getest, is hiermee achterhaald. De controle in het productie-dashboard blijft wel handmatig: vóór uitrol controleren dat `bioscope_private` niet als exposed schema is toegevoegd en dat anonieme sign-ins zijn ingeschakeld.
- Nog steeds geen productieconfiguratie of productiedatabase aangepast. PR #56 blijft open als draft; `main` is ongemoeid.
