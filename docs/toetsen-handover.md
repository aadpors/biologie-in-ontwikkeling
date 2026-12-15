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
- De volledige SQL-migratie is op het gekoppelde Supabase-project in een expliciete transactie uitgevoerd en daarna teruggedraaid. De database accepteerde de DDL, functies, grants en policies; een controle daarna bevestigde dat geen van de drie toetstabellen is achtergebleven. Er is dus niets op productie geïnstalleerd.
- PR-run #49482502254 op een eerdere iteratie: alle jobs geslaagd, inclusief algemene websitevalidatie, gerichte toetscontrole, homepagebrowserproef en Chromium-proef van de bestaande examenoefenmodule.
- De daaropvolgende verbeteringen (concept heropenen, inzendingsreview en gesloten antwoordvormen) zijn lokaal statisch gecontroleerd; actuele PR-run #49483085852 was bij de laatste controle nog in de wachtrij.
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


## Actuele CI-status — 15 december 2026

- Actuele PR #56-head vóór deze documentatieaanvulling: `7320b8abe03992d99c407a596926945409fa7a7e`.
- Workflowrun [#49483409087](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49483409087) is volledig geslaagd: `validate`, `homepage-browser` en `browser-practical`; wijzigingsdetectie eveneens geslaagd. Preview-package en reprocess zijn terecht overgeslagen.
- PR #56 staat open als draft, is mergeable en is niet samengevoegd. De toetsomgeving is nog niet live.
- De SQL-migratie is uitsluitend in een transactie op het gekoppelde Supabase-project gevalideerd en teruggedraaid. Geen toetstabellen zijn op productie aangemaakt.
- Nog niet uitgevoerd: echte docentlogin, toets samenstellen/publiceren, leerlingafname en inzendingsbeoordeling in een geïsoleerde Supabase-testomgeving. Deze end-to-endtests blijven verplicht vóór samenvoegen en productie-uitrol.
- De vragenbank is gebaseerd op de actuele dataset met 691 vragen uit 16 examens en 97 contextgroepen; bron is `exam-data/bioscope-examenoefenen.json`, niet de legacy exports.


## Aanvulling: antwoordmodellen in docentenbeoordeling — 15 december 2026

- Bij de review van de eerste implementatie bleek dat het antwoordmodel wel uit de brondata werd verwijderd voordat de vraag naar leerlingen ging, maar nog niet beschikbaar was in het docentbeoordelingsscherm.
- Dit is gecorrigeerd: de volledige antwoord-/beoordelingsinstructie (`answerText`) en bronpuntenvelden worden opgeslagen in de afgeschermde kolom `answer_key`. Het docentenscherm haalt deze kolom op en toont het correctiemodel naast de leerlingantwoorden.
- De publieke leerling-RPC retourneert uitsluitend `question_snapshot` en nooit `answer_key`; de correctiesleutel blijft dus buiten de leerlingresponse.
- De gerichte validator controleert nu expliciet dat het correctiemodel voor docenten wordt opgeslagen/getoond en niet via de publieke RPC uitlekt.
- Statische controle op de nieuwste code: modulesyntaxis, aanwezigheid RLS en scheiding tussen docentcorrectiemodel en leerlingresponse geslaagd. CI voor de nieuwe commit moet nog afronden.
