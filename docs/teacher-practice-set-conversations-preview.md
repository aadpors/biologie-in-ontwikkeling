# BioScope – vraaggebonden leerling-docentgesprekken

Status: implementatie en lokale preview in pull request #180. Niet gemerged en niet uitgerold.

## Functionaliteit

- De docent kan bij iedere oefenset **Leerlingen mogen vragen stellen aan de docent** inschakelen. De standaardwaarde is uit.
- Een leerling met een permanent BioScope-leerlingprofiel en een actieve deelname kan per vraag één blijvend gesprek starten.
- Het gesprek wordt uniek bepaald door oefenset, leerling en canoniek vraag-ID. De berichtgeschiedenis blijft bewaard.
- Het uitschakelen van de instelling voorkomt nieuwe gesprekken. Bestaande gesprekken blijven leesbaar en beantwoordbaar.
- De rapportage toont per leerling en vraag een link met ongelezenstatus.
- De gesprekspagina toont de examenvraag en relevante contextfragmenten. Leerlingen zien geen correctievoorschrift; de bevoegde eigenaar-docent ziet ook het correctievoorschrift en het opgeslagen leerlingantwoord.
- Ongelezen docentberichten worden in de oefenmodule gemeld. De oefenmodule ververst de gespreksstatus bij focus en iedere 30 seconden; de gesprekspagina ververst iedere 20 seconden.
- De Edge Function voor e-mailnotificaties is voorbereid, maar niet uitgerold en niet geconfigureerd. De lokale preview verstuurt nooit e-mail.

## Opslag en beveiliging

De gesprekken staan in de private Supabase-schema-tabellen:

- `bioscope_private.teacher_practice_set_conversations`
- `bioscope_private.teacher_practice_set_messages`

De tabellen zijn niet direct toegankelijk via PostgREST. Alle toegang verloopt via beperkte RPC-functies. De server controleert onder meer:

- permanent leerlingprofiel en deelname aan de betreffende oefenset;
- status van de oefenset en aanwezigheid van de examenvraag;
- instelling `allow_teacher_questions` bij het aanmaken van een nieuw gesprek;
- eigenaarschap van de oefenset bij docenttoegang;
- eigenaarschap van het gesprek bij leerlingtoegang;
- maximum 3000 tekens per bericht en maximaal 12 berichten per afzender per vijf minuten.

Er is geen leerling-e-mailadres nodig. De pseudonieme leerlingcode wordt uitsluitend voor de bevoegde docentweergave opgehaald; e-mailadressen worden niet in de rapportage getoond.

## Kosteloze lokale preview

De lokale preview staat in `preview/practice-set-conversations/`. Op Windows kan deze gestart worden met `Start-BioScope-Preview.ps1`. De preview gebruikt Python 3 uit de standaardbibliotheek; er worden geen Node-, npm- of andere packages geïnstalleerd.

Wanneer de startpagina in de lokale browser wordt geopend, zet deze een lokale previewschakelaar. De pagina's voor oefensets, leerlingoefenen, rapportage en gesprekken gebruiken dan een lokale Supabase-mock. Berichten, oefensets en ongelezenstatus worden alleen in de lokale browseropslag bewaard. De demo gebruikt fictieve gegevens voor HAVO 2023 tijdvak 1, vraag 23.

De preview gebruikt geen productie-Supabase, productieaccounts, Mailjet, Cloudflare AI of andere betaalde diensten. Er worden geen echte e-mails verstuurd.

## Automatische controles

Pull request #180 bevat:

- Browserflows met een gemockte Supabase-client voor oefensetinstellingen, leerlinggesprekken, interne meldingen, rapportage en docentweergave.
- Een Supabase Auth/PostgREST-integratietest op een disposable lokale Supabase-stack, inclusief meerdere berichten, gelezen/ongelezenstatus, afwijzing van nieuwe gesprekken als de instelling uit staat en voortzetting van bestaande gesprekken.

De integratietest gebruikt geen productieproject en geen productiegegevens.

## Productiegrenzen

Nog niet uitgevoerd:

- geen migratie naar de productie-Supabase-database;
- geen Edge Function op productie uitgerold;
- geen Mailjet secrets toegevoegd of gewijzigd;
- geen PR gemerged en geen productie-deploy uitgevoerd.

Voor eventuele latere productie-invoering is een afzonderlijke, gecontroleerde wijziging aan het bestaande productieproject nodig. Er is geen nieuw Supabase-project, R2-bucket of betaalde stagingomgeving nodig of aangemaakt. De bestaande GitHub Pages-site blijft ongewijzigd.
