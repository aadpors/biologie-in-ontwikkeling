# Handover — BioScope oefensets

Laatst bijgewerkt: 15 december 2026

## Doel en afbakening
Dit is nadrukkelijk **geen summatief toets- of beoordelingssysteem**. De docent stelt oefensets samen rond een hoofdstuk, thema, concept, context of eindterm en deelt een link/code. Leerlingen oefenen zelfstandig en in hun eigen tempo. Er is geen inlevering, cijfer, puntenregistratie of docentbeoordeling.

## Databron en docentfunctionaliteit
- Bron: `exam-data/bioscope-examenoefenen.json`, de actuele Examenverwerker-dataset. Bij de start van deze bouw bevatte die 16 examens, 691 vragen en 97 contextgroepen.
- Filters: niveau, examenjaar, vraagtype, thema, concept, eindterm en vrije zoekterm.
- Vragen zijn gegroepeerd per context; contextfragmenten en vraagafbeeldingen blijven behouden.
- Docenten kunnen een oefenset benoemen, leerdoel/instructie toevoegen, vragen selecteren, een concept opslaan/heropenen/bewerken en de set publiceren.
- Conceptupdates verlopen via één atomaire SECURITY INVOKER-RPC (`update_teacher_practice_set`); een mislukte update laat de bestaande vragen intact.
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
- Leerlingen starten bij openen een anonieme Supabase Auth-sessie en halen uitsluitend gepubliceerde sets op via de deelcode-RPC.
- Docent-RPCs gebruiken SECURITY INVOKER en docent-RLS-policies. De openbare deelcode-RPC is een invoker-wrapper naar een SECURITY DEFINER-helper in `bioscope_private`; die helper eist `auth.uid()` en een geldige gepubliceerde deelcode.
- Lokale Data API-configuratie exposeert uitsluitend `public` en `graphql_public`; `bioscope_private` is niet exposed.
- Geen leerlingprofielen, inzendingen, punten of beoordelingsdata. Geen service-role key in frontendcode.
- De migratie is niet op productie toegepast en de gekoppelde productieomgeving is niet aangepast.

## Tests en actuele CI-status
De featurebranch is `feature/bioscope-toetsen`; PR #56 richt zich op `main` en blijft bewust draft. Actuele branchkop: `be2e1fa7220fcb0e8ddaea3c407e5ffce0718caf`.

Op deze exacte commit zijn de volgende GitHub Actions-runs volledig geslaagd:
- Websitevalidatie — run `49588308134`: algemene validatie, homepagebrowserproef, docent-/leerlingbrowserproef en examenmodulebrowserproef (Chromium).
- PostgreSQL 16-integratie — run `49588308157`: migratie, RLS, privileges, eigenaarschap, deelcode en veilige conceptupdates.
- Lokale Supabase Auth/PostgREST-integratie — run `49588308101`: tijdelijke Supabase-stack, echte GoTrue-login, set aanmaken/publiceren, anonieme leerlingauthenticatie, ophalen via deelcode, directe tabelafscherming, private-schema-exposure en weigering om gepubliceerde sets te wijzigen.

De tijdelijke PostgreSQL- en Supabase-testdiensten worden na afloop gestopt/verwijderd. Er wordt geen betaalde Supabase-branch gebruikt en de workflows gebruiken geen productiecredentials.

## Productievrijgave — nog niet uitgevoerd
Voor een eventuele uitrol zijn nog expliciete handmatige controles nodig:
1. Controleer in de productie-Supabase-instellingen dat `bioscope_private` niet als exposed schema is toegevoegd.
2. Controleer dat anonieme sign-ins zijn ingeschakeld.
3. Beoordeel de migratie en PR-inhoud voordat de PR uit draft wordt gehaald of naar `main` wordt gemerged.
4. Pas de migratie pas na expliciete toestemming toe op productie en publiceer daarna de pagina.

**Huidige status:** PR #56 staat open als draft; niets is samengevoegd naar `main`; er is niets live gepubliceerd en de productiedatabase/configuratie is niet gewijzigd.
