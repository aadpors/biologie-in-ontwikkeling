# BioScope – vraaggebonden leerling-docentgesprekken

Status: preview in pull request #180. Niet gemerged en niet uitgerold.

## Functionele werking

- De docent kan bij het samenstellen van iedere oefenset de instelling **Leerlingen mogen vragen stellen aan de docent** inschakelen. De standaardwaarde is uit.
- Een leerling met een permanent BioScope-leerlingprofiel en een actieve deelname kan per vraag één blijvend gesprek starten.
- Het gesprek wordt uniek bepaald door oefenset, leerling en canoniek vraag-ID. De berichtgeschiedenis wordt niet overschreven.
- Het uitschakelen van de instelling voorkomt nieuwe gesprekken, maar bestaande gesprekken blijven leesbaar en beantwoordbaar.
- De rapportage toont per leerling en vraag een link met ongelezenstatus.
- De gedeelde pagina `oefenset-gesprek.html` wordt geopend vanuit de oefenmodule, de rapportage en de e-mail.
- Leerlingen zien context/vraag en de berichten, maar niet het correctievoorschrift. De bevoegde eigenaar-docent ziet ook het CV en het opgeslagen leerlingantwoord.
- Ongelezen docentberichten worden in de oefenmodule gemeld. De oefenmodule ververst de gespreksstatus bij focus en iedere 30 seconden; de gesprekspagina ververst iedere 20 seconden.
- De docent ontvangt bij ieder leerlingbericht een e-mail via Mailjet. Docentreacties sturen geen e-mail naar de docent zelf.

## Opslag en beveiliging

De gesprekken staan in de private Supabase-schema's tabellen:

- `bioscope_private.teacher_practice_set_conversations`
- `bioscope_private.teacher_practice_set_messages`

De tabellen zijn niet direct toegankelijk via PostgREST. Alle toegang verloopt via beperkte RPC-functies. De server controleert onder meer:

- permanent leerlingprofiel en deelname aan de betreffende oefenset;
- status van de oefenset en aanwezigheid van de examenvraag;
- instelling `allow_teacher_questions` bij het aanmaken van een nieuw gesprek;
- eigenaarschap van de oefenset bij docenttoegang;
- eigenaarschap van het gesprek bij leerlingtoegang;
- maximum 3000 tekens per bericht en maximaal 12 berichten per afzender per vijf minuten.

Er is geen leerling-e-mailadres nodig. De pseudonieme leerlingcode wordt uitsluitend voor de docentweergave opgehaald; e-mailadressen worden niet in de rapportage getoond.

## E-mailnotificaties

De Supabase Edge Function `bioscope-practice-set-message-notification` verstuurt via Mailjet een bericht met leerlingcode, oefensettitel, vraagnummer en directe link naar het gesprek. Vereiste Edge Function secrets voor een afgescheiden previewomgeving:

- `MAILJET_API_KEY`
- `MAILJET_SECRET_KEY`
- `MAILJET_FROM_EMAIL`
- optioneel `MAILJET_FROM_NAME`
- optioneel `BIOSCOPE_SITE_URL` (standaard de GitHub Pages-site; voor een preview expliciet overschrijven)

De functie vereist een geldige JWT van een leerling en haalt ontvangergegevens via een aparte service-role-only RPC op. Als Mailjet niet is geconfigureerd, wordt het bericht wel opgeslagen maar krijgt de afzender een melding dat de e-mail niet bevestigd kon worden.

## Test- en deploymentgrenzen

Pull request #180 draait de volgende automatische controles:

- Browserflow met een gemockte Supabase-client (instelling, leerlinggesprek, interne melding, rapportage-iconen, docentweergave).
- Supabase Auth/PostgREST-integratietest op een disposable lokale Supabase-stack, inclusief meerdere berichten, gelezen/ongelezenstatus, afwijzing van nieuwe gesprekken als de instelling uit staat en voortzetting van bestaande gesprekken.

De integratietest gebruikt geen productieproject en geen productiegegevens.

**Nog niet gedaan:** geen productie-migratie uitgevoerd, geen Edge Function op productie uitgerold, geen Mailjet secrets toegevoegd en geen PR gemerged. Een echte interactieve preview vereist een afgescheiden Supabase-project plus Mailjet-configuratie voor die preview. De bestaande GitHub Pages-bron blijft main en de live site wordt niet aangepast.
