# BioScope – vraaggebonden leerling-docentgesprekken

Status: implementatie en lokale preview in pull request #180. Niet gemerged en niet uitgerold.

## Functionaliteit

- De docent kan bij iedere oefenset **Leerlingen mogen vragen stellen aan de docent** inschakelen. De standaardwaarde is uit.
- Een leerling met een permanent BioScope-leerlingprofiel en een actieve deelname kan per vraag één blijvend gesprek starten.
- Het gesprek wordt uniek bepaald door oefenset, leerling en canoniek vraag-ID. De berichtgeschiedenis blijft bewaard en gesprekken van verschillende vragen worden nooit samengevoegd.
- Het uitschakelen van de instelling voorkomt nieuwe gesprekken. Bestaande gesprekken blijven leesbaar en beantwoordbaar.
- De rapportage toont per leerling en vraag een link met ongelezenstatus. Een stip achter de kolomkop Gesprekken geeft aan dat er ongelezen leerlingberichten zijn; de docent kan filteren op ongelezen gesprekken, op leerlingcode zoeken en op de kolommen sorteren.
- De zelfstandige gesprekspagina kan de examenvraag en relevante contextfragmenten tonen. Het zwevende leerlingchatvenster toont bewust alleen de berichtgeschiedenis en het invoerveld; de vraag blijft herkenbaar in de balk erboven. Leerlingen zien geen correctievoorschrift; de bevoegde eigenaar-docent ziet op de zelfstandige gesprekspagina ook het correctievoorschrift en het opgeslagen leerlingantwoord.
- Het chatpictogram staat rechts in de kop van het antwoordkader, naast ‘Jouw antwoord’ of ‘Kies je antwoord’. De actierij biedt ruimte voor een latere AI-knop. De tekst ‘Nieuw antwoord’ is vervangen door een kleine stip; het label ‘Vraag aan docent’ of ‘Gesprek met docent’ blijft staan. De knop wordt na iedere contextwissel opnieuw opgebouwd.
- Elk ongelezen gesprek krijgt een eigen melding rechtsonder in de leerlingmodule. Meldingen voor verschillende vragen blijven tegelijk zichtbaar; openen of sluiten van één melding beïnvloedt de andere niet. Bovenaan de oefenset staat bovendien een afzonderlijke link per ongelezen vraag. De geminimaliseerde chat toont daarnaast een ongelezenbadge. Het chatvenster blijft op de exacte vraag gekoppeld.
- De leerling heeft een privé Realtime-kanaal voor de eigen oefenset; de eigenaar-docent heeft een apart privé kanaal voor de oefensetrapportage. Daardoor werken meldingen ook als een ander gesprek wordt bijgewerkt of de chat zelf dicht is. Een periodieke herlaadcontrole blijft als terugval beschikbaar.
- Onder het invoerveld staat bij zowel leerling als docent **Ctrl + Enter om te verzenden**; gewone Enter voegt een regel toe.
- De docentrapportage wordt direct bijgewerkt via Realtime en ververst aanvullend iedere 20 seconden als terugval. De opengeklapte leerlingdetails blijven bij verversen open.
- Chatberichten worden alleen binnen BioScope bijgewerkt via Realtime; de chat verstuurt geen e-mail. Browser-pushmeldingen buiten de geopende website vallen buiten deze wijziging. De voorbereide Edge Function voor e-mailnotificaties wordt niet aangeroepen.

## Lokale testomgeving met twee volledige contextgroepen

De kosteloze lokale preview staat in `preview/practice-set-conversations/`. Op Windows kan deze gestart worden met `Start-BioScope-Preview.ps1`. De preview gebruikt Python 3 uit de standaardbibliotheek; er worden geen Node-, npm- of andere packages geïnstalleerd.

De oefenset in de preview gebruikt de bestaande examendatabase en bevat twee volledige contextgroepen uit HAVO 2021 tijdvak 1:

- **Pas op voor tekenbeten!** – vragen 1 tot en met 7.
- **Groenten telen op Mars** – vragen 8 tot en met 12.

Alle twaalf vraagrecords, contextfragmenten en vraagafbeeldingen komen uit `exam-data/bioscope-examenoefenen.json`. Er is geen losse nepvraag of afgekorte context gebruikt.

In de leerlingomgeving opent het gesprek als een zwevend venster dat rechtstreeks in de oefenpagina is opgebouwd (zonder iframe). Het toont alleen de berichten en het invoerveld; de vraag blijft herkenbaar in de balk erboven. Het chatpictogram staat rechts in de kop van het kader ‘Jouw antwoord’ of ‘Kies je antwoord’, binnen hetzelfde antwoordkader. Een ongelezen antwoord wordt met een stip aangegeven. Als de docent op vraag 3 én vraag 10 reageert, moeten twee afzonderlijke meldingen tegelijk zichtbaar blijven; het openen van de ene melding mag de andere niet verwijderen. De oorspronkelijke oefenpagina blijft staan en de scrollpositie verandert niet. Enter maakt een nieuwe regel en Ctrl+Enter verzendt. Het venster kan worden geminimaliseerd, heropend en gesloten. Het blijft aan de exacte examenvraag gekoppeld, ook wanneer de leerling tussen beide contextgroepen navigeert. In de voorbeeldset kunnen gesprekken bij vraag 3 en vraag 10 afzonderlijk worden gestart en getest.

Wanneer de startpagina in de lokale browser wordt geopend, zet deze een lokale previewschakelaar. De pagina's voor oefensets, leerlingoefenen, rapportage en gesprekken gebruiken dan een lokale Supabase-mock. Berichten, oefensets en ongelezenstatus worden alleen in de lokale browseropslag bewaard. De demo gebruikt fictieve leerling- en docentrollen.

De preview gebruikt geen productie-Supabase, productieaccounts, Mailjet, Cloudflare AI of andere betaalde diensten. Er worden geen echte e-mails verstuurd.

## Wat de lokale preview wel en niet test

De browserproef controleert:
- dat de twee volledige contextgroepen samen twaalf vragen bevatten;
- dat de contextgroepen respectievelijk zeven en vijf vragen tonen;
- dat chat openen niet naar een aparte pagina navigeert en de scrollpositie niet verandert;
- dat het chatpictogram in het antwoordkader naast de kop van het antwoordveld staat en een ongelezen stip toont;
- dat het chatvenster kan worden geminimaliseerd, heropend en gesloten;
- dat docentreacties op vraag 3 en vraag 10 twee gelijktijdige, afzonderlijke meldingen tonen, met aparte links bovenaan de oefenset;
- dat de rapportage een ongelezenstip toont, op ongelezen gesprekken kan filteren, kan sorteren en na een nieuw bericht automatisch bijwerkt;
- dat vraag 3 en vraag 10 ieder hun eigen gesprek houden;
- dat de docent beide gesprekken afzonderlijk in de rapportage ziet en kan beantwoorden;
- dat berichten niet tussen examenvragen lekken en dat de leerling geen correctievoorschrift ziet.

De lokale preview simuleert docent- en leerlingrollen in twee browserpagina's op dezelfde browseropslag. De rapportage luistert naar het privé-kanaal van de eigenaar-docent en heeft daarnaast een verversinterval van 20 seconden. De echte Realtime-aflevering wordt afzonderlijk door de lokale Supabase-integratietest gecontroleerd. Browser-pushmeldingen wanneer de website volledig is gesloten vallen buiten deze wijziging.

## Automatische controles en beveiliging

Pull request #180 bevat ook een Supabase Auth/PostgREST-integratietest op een disposable lokale Supabase-stack, inclusief meerdere berichten, gelezen/ongelezenstatus, privé set-kanalen voor leerling en eigenaar-docent, tweerichtingsaflevering, weigering van een anonieme buitenstaander, afwijzing van nieuwe gesprekken als de instelling uit staat en voortzetting van bestaande gesprekken. Dit test de werkelijke RPC- en RLS-laag zonder productieproject of productiegegevens.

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

## Productiegrenzen

Productiestatus op 25 december 2026:
- De aanvullende migratie `teacher_practice_set_conversations` is toegepast op het bestaande productieproject. De nieuwe private tabellen zijn aangemaakt met RLS ingeschakeld; beide zijn nog leeg.
- De optionele Edge Function voor e-mailnotificaties is niet uitgerold en wordt niet aangeroepen. Er zijn geen Mailjet secrets toegevoegd of gewijzigd.
- De websitecode is nog niet op `main` gepubliceerd; PR #180 blijft open totdat de actuele browser- en integratiecontroles slagen.
- Er is geen nieuw Supabase-project, R2-bucket of betaalde stagingomgeving aangemaakt.

De bestaande productiegegevens zijn niet verwijderd of aangepast. De nieuwe chatfunctionaliteit wordt pas op de live website beschikbaar na samenvoegen en publiceren van de gecontroleerde websitecode.
