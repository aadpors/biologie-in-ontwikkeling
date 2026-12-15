# Handover — BioScope oefensets

Laatst bijgewerkt: 15 december 2026

## Doel en afbakening
Dit is nadrukkelijk **geen summatief toets- of beoordelingssysteem**. De docent stelt oefensets samen rond een hoofdstuk, thema, concept, context of eindterm en deelt een link/code. Leerlingen oefenen zelfstandig en in hun eigen tempo. Er is geen inlevering, cijfer, puntenregistratie of docentbeoordeling.

## Databron en docentfunctionaliteit
- Bron: `exam-data/bioscope-examenoefenen.json`, de actuele Examenverwerker-dataset. Bij de start van deze bouw bevatte die 16 examens, 691 vragen en 97 contextgroepen.
- Filters: niveau, examenjaar, vraagtype, thema, concept, eindterm en vrije zoekterm.
- Vragen zijn gegroepeerd per context; contextfragmenten en vraagafbeeldingen blijven behouden.
- Docenten kunnen een oefenset benoemen, leerdoel/instructie toevoegen, vragen selecteren, een concept opslaan/heropenen/bewerken en de set publiceren.
- Conceptupdates verlopen via één atomaire, afgeschermde SECURITY DEFINER-RPC (`update_teacher_practice_set`). De functie controleert de server-beheerde docentrol, eigenaar en conceptstatus; een mislukte update laat de bestaande vragen intact.
- Gepubliceerde oefensets krijgen een willekeurige code van 20 hexadecimale tekens en een deelbare leerlinglink. De vraagvolgorde kan per leerling willekeurig worden gemaakt.

## Leerlingervaring
- Geen naamveld, inleverknop, inzendingen of cijfers.
- Meerkeuzevragen geven alleen juist/onjuist-feedback wanneer de antwoordletter betrouwbaar is nagekeken.
- Bij open en gesloten vragen vergelijkt de leerling het eigen antwoord met het beschikbare antwoordmodel/de toelichting.
- Feedback verschijnt na klikken op “Bekijk feedback”.
- Leerlingantwoorden blijven in de browser en worden niet naar Supabase verstuurd of opgeslagen.
- Antwoordmodellen zijn na de poging beschikbaar: dit is formatieve feedback, geen afgeschermde toetsuitslag.

## Beveiliging en opslag
- Tabellen: `teacher_practice_sets` en `teacher_practice_set_items`; beide hebben RLS.
- Alleen bestaande accounts met server-beheerde `app_metadata.role = admin|teacher` kunnen sets maken en beheren.
- Docenten hebben alleen directe leesrechten op de tabellen. Directe INSERT-, UPDATE- en DELETE-rechten zijn ingetrokken.
- Aanmaken, bijwerken en publiceren lopen via SECURITY DEFINER-RPCs met expliciete controle van `auth.uid()`, de server-beheerde docentrol, eigenaarschap en conceptstatus. De functies hebben een lege `search_path`.
- De publieke deelcode-RPC blijft SECURITY INVOKER en roept een SECURITY DEFINER-helper aan in het niet-blootgestelde schema `bioscope_private`. De helper vereist een actieve Auth-sessie en een geldige gepubliceerde deelcode.
- Leerlingen starten bij openen een anonieme Supabase Auth-sessie en halen uitsluitend gepubliceerde sets op via de deelcode-RPC.
- Lokale Data API-configuratie exposeert uitsluitend `public` en `graphql_public`; `bioscope_private` is niet exposed.
- Geen leerlingprofielen, inzendingen, punten of beoordelingsdata. Geen service-role key in frontendcode.
- De migratie is niet op productie toegepast en de gekoppelde productieomgeving is niet aangepast.

## Tests en actuele CI-status
Featurebranch: `feature/bioscope-toetsen`. PR #56 richt zich op `main` en blijft bewust draft.

Op actuele codecommit `d3583432990a6e331263c218c96efbb8d738fdc9`:
- PostgreSQL 16-integratie geslaagd — run `49592657022`. Dit controleert migratie, RLS, privileges, eigenaarschap, atomaire conceptupdates, geweigerde directe tabelschrijfacties en deelcodegedrag.
- Echte lokale Supabase Auth/PostgREST-integratie geslaagd — run `49592657017`. Dit controleert docentlogin, set aanmaken/publiceren, anonieme leerlingauthenticatie, ophalen via deelcode, directe tabelafscherming, geweigerde directe INSERT/UPDATE, private-schema-exposure en weigering om gepubliceerde sets via de concept-RPC te wijzigen.
- Websitevalidator, docent-/leerlingbrowserproef en homepagebrowserproef geslaagd op de voorafgaande codecommit `1aeb4db5b31fada9114c9ebf97f3072171aec52f` (run `49591650055`), inclusief de aanvullende assertions voor SECURITY DEFINER-schrijffuncties, SECURITY INVOKER-deelcode-wrapper en ingetrokken directe schrijftoegang. De enige codewijziging daarna versterkt de Supabase-testfixture; de PostgreSQL- en Supabase-integratietests zijn op de actuele codecommit opnieuw geslaagd.

Op de voorgaande functioneel identieke codecommit `36d2944a5f500c838855bad3df13663f2c15b4ef` zijn ook alle browserproeven geslaagd — run `49591414298`: homepage, docent-/leerling-oefensetflow, bestaande examenmodule en Chromium-browsercontrole van de opnieuw opgebouwde examendataset.

De tijdelijke PostgreSQL- en Supabase-testdiensten worden na afloop verwijderd/gestopt. Er wordt geen betaalde Supabase-branch gebruikt en de workflows gebruiken geen productiecredentials.

## Productievrijgave — nog niet uitgevoerd
Voor een eventuele uitrol zijn nog expliciete handmatige controles nodig:
1. Controleer in de productie-Supabase-instellingen dat `bioscope_private` niet als exposed schema is toegevoegd.
2. Controleer dat anonieme sign-ins zijn ingeschakeld.
3. Beoordeel de migratie en PR-inhoud voordat de PR uit draft wordt gehaald of naar `main` wordt gemerged.
4. Pas de migratie pas na expliciete toestemming toe op productie en publiceer daarna de pagina.

**Huidige status:** PR #56 staat open als draft; niets is samengevoegd naar `main`; er is niets live gepubliceerd en de productiedatabase/configuratie is niet gewijzigd.
