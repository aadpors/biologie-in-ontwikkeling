# AI-examenbundels voor BioScope

Deze map bevat de door BioScope samengestelde bronbundels voor de AI-begeleider. De Examenverwerker wordt hiervoor niet aangepast.

## Publicatieproces

1. De bestaande, definitief gepubliceerde examendataset wordt als bron gebruikt.
2. `scripts/build-ai-exam-bundles.mjs` koppelt per vraag alle contextfragmenten die die vraag daadwerkelijk bevatten, het vraagfragment en het officiële CV-fragment.
3. Het script maakt per bundel een SHA-256-fingerprint over vraag, rubricering, context en afbeeldingsbestanden.
4. Alleen een record in `reviewed-question-ids.json` met dezelfde fingerprint maakt een bundel beschikbaar. Verandert de inhoud, dan vervalt de goedkeuring vanzelf.
5. Cloudflare Workers AI mag alleen bundels gebruiken die in `manifest.json` als `available: true` staan en zelf `review.status: approved` hebben.

De definitieve reviewlijst is de verantwoordelijkheid van BioScope. De AI kan kandidaatbundels en voorlopige observaties voorbereiden, maar mag nooit zelf een bronbundel definitief goedkeuren. Een voorlopige AI-observatie is alleen een aandachtspunt en geldt niet als inhoudelijke goedkeuring. De BioScope-docent controleert zelfstandig de oorspronkelijke opgave, alle toepasselijke contextfragmenten, het officiële correctievoorschrift en eventuele aanvulling. Pas daarna vult de docent zelf de actuele `sourceFingerprint`, `reviewedBy` en `reviewedAt` in. Een ontbrekende of verouderde fingerprint, of een ontbrekend reviewveld, houdt de bundel `pending`; de Worker en leerlingen krijgen die bron dan niet aangeboden.

## Privacy

De bestanden bevatten examenvraag- en correctievoorschriftinformatie. Ze bevatten geen leerlingnamen, leerlingantwoorden, profielen of gesprekshistorie.


## Afbeeldingsbudget

Een kandidaatbundel is alleen volledig als elke afbeelding maximaal 1 MB is en alle afbeeldingen samen maximaal 1 MB innemen. De Worker controleert dezelfde grenzen én vergelijkt de opgegeven bestandsgrootte met de werkelijk opgehaalde bytes. Grotere bundels worden niet beschikbaar gemaakt voor AI-hulp. Dit houdt de beeldverwerking binnen de CPU-marge van het gratis Cloudflare Workers-plan.

## Menselijke bronreview

De acht kandidaten voor de eerste modelbenchmark kunnen worden gecontroleerd met de [AI-bronreviewpagina](https://aadpors.github.io/biologie-in-ontwikkeling/ai-exam-bundles/review.html).

- De reviewpagina haalt uitsluitend de acht vraagbundels op die in `reviewed-question-ids.json` staan. De lijst moet exact overeenkomen met de unieke vraag-ID's van de tien benchmarkgevallen.
- Vóór de review controleert de pagina de manifeststructuur, bundelhash, bronfingerprint, status, toegestane bronhosts en de SHA-256 van iedere context-, vraag-, CV- en aanvullingsafbeelding.
- De oorspronkelijke opgaven-PDF, het correctievoorschrift en een eventuele aanvulling zijn als afzonderlijke PDF-bronnen te openen. De huidige en toekomstige rubricering worden naast de bronbeelden getoond.
- Een kandidaat kan alleen lokaal als goedgekeurd worden gemarkeerd wanneer de reviewer alle vijf inhoudelijke controles bevestigt, een eigen naam/initialen, datum en korte auditnotitie invult en alle bronbeelden hash-gecontroleerd zijn. De export controleert deze voorwaarden opnieuw voordat de approval-patch wordt samengesteld.
- De pagina bewaart de invoer uitsluitend in de lokale browseropslag. De export bevat reviewbeslissingen en een beperkte approval-patch voor expliciet goedgekeurde kandidaten. Er wordt niets naar GitHub of een andere server geschreven.
- Kandidaten die al op `main` zijn goedgekeurd blijven zichtbaar als alleen-lezen en kunnen niet opnieuw worden gewijzigd. Een kandidaat met `controle nodig` blijft pending, maar de reviewer kan het aandachtspunt later herzien. Het is geen vastgestelde fout en levert geen approval-record op.
- De export is geen deployment en geen automatische vrijgave. De projectbeheerder verwerkt uitsluitend de door de docent zelf afgetekende approval-patch in `reviewed-question-ids.json`; daarna bouwt en publiceert de normale workflow de actuele bundels opnieuw.

De reviewpagina kan worden gebruikt zonder account, token of API-sleutel. Er worden geen leerlinggegevens of leerlingantwoorden verwerkt. De acht bundels bevatten uitsluitend openbaar examenmateriaal en bijbehorende curriculumrubricering.


## Brede bronkwaliteit

- De publicatiepipeline herkent de aantoonbaar terugkerende PDF-private-use-code U+F02D als opsommingstreepje. Andere private-use-tekens worden niet generiek vervangen.
- Een gesloten scorekaart bevat één positie voor elk mogelijk aantal juiste onderdelen (inclusief nul). Een kaart 0 / 0 / 1 / 2 hoort dus bij drie te beoordelen onderdelen.
- Meerdere afzonderlijk gemotiveerde curriculumkoppelingen per programma zijn toegestaan. De primaire koppeling blijft behouden voor oudere schermen; alle koppelingen worden afzonderlijk gecontroleerd.
- BiNaS en andere gelicentieerde naslagwerken worden niet in de publieke bronbundels opgenomen. De AI mag niet doen alsof zij een niet-aangeleverde BiNaS-tabel heeft geraadpleegd; ontbrekende noodzakelijke gegevens leiden tot uncertain.
- Officiële aanvullingen worden per vraag uitgesneden. Een meerpagina-aanvulling zonder betrouwbare vraagankering wordt niet als volledige pagina hergebruikt.

### Veilige lokale verwerking van een reviewexport

Na een echte menselijke bronreview:
1. Download de JSON-export vanuit de reviewpagina. De export bevat een approval-patch uitsluitend voor expliciet goedgekeurde kandidaten.
2. Plaats de export buiten de repository of geef het volledige bestandspad op.
3. Voer vanuit de repository-root uit:

   `node scripts/apply-ai-source-review.mjs <review-export.json>`

Het importscript controleert datasetversie, broncommit, vraag-ID's, huidige pending-status, source fingerprint, bundel-SHA-256, bundelinhoud, reviewer, datum, alle vijf checklistwaarden en de aansluiting tussen reviewbeslissing en approval-patch. Bij een afwijking wordt niets geschreven. Controlepunten worden niet als goedkeuring verwerkt. Legacy-exportbeslissingen met `changes_required` blijven leesbaar en worden eveneens uitsluitend als pending aandachtspunt behandeld.

Bij succes wordt uitsluitend `ai-exam-bundles/reviewed-question-ids.json` atomair lokaal bijgewerkt. Het script voert geen commit, push, modelaanroep, Worker-deployment of Supabase-wijziging uit. Controleer daarna de diff en maak een afzonderlijke PR voor de menselijke reviewrecords. De normale publicatieworkflow bouwt vervolgens de fingerprint-gebonden bundels opnieuw; pas als manifest en bundel beide `approved` tonen, kan de evaluatie-Worker de bron gebruiken.
