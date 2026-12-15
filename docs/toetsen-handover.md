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
- Gepubliceerde oefenset krijgt een willekeurige 12-hexadecimale code en een deelbare leerlinglink. Leerlingen kunnen de link openen of via de link in de leerlingomgeving naar de oefensetpagina gaan en daar de code handmatig invoeren.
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
- Docent-RPCs gebruiken SECURITY INVOKER en de docent-RLS-policies. De openbare deelcode-RPC is een invoker-wrapper naar een SECURITY DEFINER-helper in het niet-blootgestelde schema `bioscope_private`; die helper eist `auth.uid()` en een geldige gepubliceerde deelcode. Controleer vóór uitrol dat `private` niet is opgenomen in de exposed schemas van de Data API.
- Geen leerlingprofielen, inzendingen, punten of beoordelingsdata worden bijgehouden.
- Geen service-role key in frontendcode.
- Migratie is nog niet op productie toegepast.

## Validatie en vrijgave
- Gerichte validator controleert syntaxis, docentrol, RLS, anonieme leerlingauthenticatie, private deelcode-helper, feedback en afwezigheid van inlever-/cijferlogica.
- Eerdere CI-runs betroffen de oude toetsimplementatie; na deze omzetting moet CI opnieuw volledig slagen.
- Test in een aparte Supabase-omgeving: docentlogin, concept opslaan/heropenen, delen en leerlingoefening met contexten, afbeeldingen, meerkeuze-feedback en open antwoordmodellen.
- Controleer desktop en mobiel en dat leerlingclients geen docentbeheer kunnen uitvoeren.
- Pas pas daarna de migratie toe op productie en publiceer de pagina.
