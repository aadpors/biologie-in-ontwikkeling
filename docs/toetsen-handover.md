# Handover — BioScope toetsen samenstellen en afnemen

Laatst bijgewerkt: 15 december 2026

## Branch en PR
- Werkbranch: `feature/bioscope-toetsen`.
- PR #56: https://github.com/aadpors/biologie-in-ontwikkeling/pull/56 (draft; niet gemerged).
- Doel: docent stelt toetsen samen uit de genormaliseerde Examenverwerker-database; leerlingen maken die via een afnamecode.

## Databron en selectie
- Bronbestand: `exam-data/bioscope-examenoefenen.json`.
- Vastgelegde datasetversie bij bouw: `2026-12-13-832321a`.
- Op dat moment bevatte de dataset 16 examens, 691 vragen en 97 contextgroepen.
- Filters: niveau, examenjaar, vraagtype, thema, concept en vrije zoekterm.
- Vragen worden in de vraagbank per contextgroep getoond.
- Leerlinginvoer ondersteunt meerkeuze, gesloten antwoordvormen (zoals juist/onjuist en wel/niet, met meerdere onderdelen) en open tekstantwoorden.
- Bij opslag worden vraagafbeeldingen en contextfragmenten als snapshot meegenomen, zodat een gepubliceerde toets niet ongemerkt verandert wanneer de bron later wordt bijgewerkt.

## Workflow
1. Docent meldt zich aan via bestaande Supabase Auth-account (magic link, `shouldCreateUser:false`; geen openbare registratie).
2. Docent selecteert vragen en stelt titel/instructies in.
3. Concepten worden opgeslagen en kunnen opnieuw worden geopend.
4. Publiceren genereert een willekeurige 12-hexadecimale afnamecode.
5. Leerlingen openen `toetsen.html?afname=CODE`, vullen een naam/herkenbare code in en leveren antwoorden in.
6. Meerkeuze wordt automatisch nagekeken wanneer een betrouwbare enkelvoudige antwoordletter beschikbaar is.
7. Open antwoorden blijven beschikbaar voor handmatige punten en feedback door de eigenaar.

## Beveiliging
- Tabellen: `teacher_assessments`, `teacher_assessment_items`, `teacher_assessment_attempts`.
- Alle drie tabellen hebben RLS.
- Docenten kunnen uitsluitend eigen toetsen, vragen en inzendingen lezen/beheren.
- Leerlingen benaderen toets en inzending uitsluitend via beperkte RPC-functies.
- Publieke toetsfunctie geeft alleen de geschoonde vraag-snapshot terug; antwoordmodel staat apart in `answer_key`.
- Inzendingen kunnen niet rechtstreeks door anonieme clients worden ingevoegd; de submit-RPC controleert de actieve afnamecode.
- Geen service-role key in de frontend.

## Validatie
- `scripts/validate-teacher-assessments.mjs`: frontendsyntaxis, aanwezigheid RLS-tabellen, RPC-koppelingen, geen open docentregistratie en geen correctiesleutel in de publieke leesfunctie.
- `scripts/validate-site.mjs` neemt de module mee in de algemene syntaxiscontrole.
- PR-run #49482242370: websitevalidatie en gerichte toetsbeveiligings-/syntaxiscontrole zijn geslaagd. Browser- en overige jobs liepen bij deze handover-update nog.
- Deze controles vervangen geen echte Supabase-integratietest.

## Nog verplicht vóór samenvoegen
- Voer de migratie uit op een geïsoleerde Supabase-testomgeving en controleer alle RLS-policies.
- Test magic-link login met een bestaand docentaccount.
- Test concept opslaan/heropenen/bewerken en publiceren.
- Test een leerlingafname met meerkeuze én open vragen.
- Controleer dat leerlingclients geen antwoordmodel of inzendingen van anderen kunnen lezen.
- Test handmatige beoordeling en controleer dat punten niet boven het resterende maximum kunnen komen.
- Test op desktop en mobiel.
- Pas na deze tests de migratie toe op productie en publiceer de website; merge niet eerder.
