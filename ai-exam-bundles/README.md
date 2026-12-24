# AI-examenbundels voor BioScope

Deze map bevat de door BioScope samengestelde bronbundels voor de AI-begeleider. De Examenverwerker wordt hiervoor niet aangepast.

## Publicatieproces

1. De bestaande, definitief gepubliceerde examendataset wordt als bron gebruikt.
2. `scripts/build-ai-exam-bundles.mjs` koppelt per vraag alle contextfragmenten die die vraag daadwerkelijk bevatten, het vraagfragment en het officiële CV-fragment.
3. Het script maakt per bundel een SHA-256-fingerprint over vraag, de actuele CvTE-CE-rubricering (inclusief meerdere onderbouwde eindtermkoppelingen), context, geregistreerde naslagwerkverwijzingen, voorbereide vraaghints, redactionele aandachtspunten en afbeeldingsbestanden.
4. Redactionele aanvullingen voor AI-bronbundels staan uitsluitend in `editorial-overrides.json`; ze wijzigen de Examenverwerker-brondata niet. Wijzigingen aan rubricering, rationale, BiNaS-verwijzingen of officiële antwoordtekst veranderen de fingerprint en maken bestaande reviewrecords ongeldig.
5. Alleen een record in `reviewed-question-ids.json` met dezelfde fingerprint maakt een bundel beschikbaar. Verandert de inhoud, dan vervalt de goedkeuring vanzelf.
6. Cloudflare Workers AI mag alleen bundels gebruiken die in `manifest.json` als `available: true` staan en zelf `review.status: approved` hebben.

De definitieve reviewlijst is de verantwoordelijkheid van BioScope. De AI kan kandidaatbundels en voorlopige observaties voorbereiden, maar mag nooit zelf een bronbundel definitief goedkeuren. Een voorlopige AI-observatie is alleen een aandachtspunt en geldt niet als inhoudelijke goedkeuring. De BioScope-docent controleert zelfstandig de oorspronkelijke opgave, alle toepasselijke contextfragmenten, het officiële correctievoorschrift en eventuele aanvulling. Pas daarna vult de docent zelf de actuele `sourceFingerprint`, `reviewedBy` en `reviewedAt` in. Een ontbrekende of verouderde fingerprint, of een ontbrekend reviewveld, houdt de bundel `pending`; de Worker en leerlingen krijgen die bron dan niet aangeboden.

## Privacy

De bestanden bevatten examenvraag- en correctievoorschriftinformatie. Ze bevatten geen leerlingnamen, leerlingantwoorden, profielen of gesprekshistorie.


## Afbeeldingsbudget

Een kandidaatbundel is alleen volledig als elke afbeelding maximaal 1 MB is en alle afbeeldingen samen maximaal 1 MB innemen. De Worker controleert dezelfde grenzen én vergelijkt de opgegeven bestandsgrootte met de werkelijk opgehaalde bytes. Grotere bundels worden niet beschikbaar gemaakt voor AI-hulp. Dit houdt de beeldverwerking binnen de CPU-marge van het gratis Cloudflare Workers-plan.

## Menselijke bronreview

De acht kandidaten voor de eerste modelbenchmark kunnen worden gecontroleerd met de [AI-bronreviewpagina](https://aadpors.github.io/biologie-in-ontwikkeling/ai-exam-bundles/review.html).

- De reviewpagina haalt uitsluitend de acht vraagbundels op die in `reviewed-question-ids.json` staan. De lijst moet exact overeenkomen met de unieke vraag-ID's van de tien benchmarkgevallen.
- Vóór de review controleert de pagina de manifeststructuur, bundelhash, bronfingerprint, status, toegestane bronhosts en de SHA-256 van iedere context-, vraag-, CV- en aanvullingsafbeelding.
- De oorspronkelijke opgaven-PDF, het correctievoorschrift en een eventuele aanvulling zijn als afzonderlijke PDF-bronnen te openen. Uitsluitend de huidige CvTE-rubricering voor het CE wordt naast de bronbeelden getoond. De SLO-indeling vanaf 2029 is uitgesteld en wordt niet getoond of gebruikt.
- Een kandidaat kan alleen lokaal als goedgekeurd worden gemarkeerd wanneer de reviewer alle vijf inhoudelijke controles bevestigt, een eigen naam/initialen, datum en korte auditnotitie invult en alle bronbeelden hash-gecontroleerd zijn. De export controleert deze voorwaarden opnieuw voordat de approval-patch wordt samengesteld.
- De pagina bewaart de invoer uitsluitend in de lokale browseropslag. De export bevat reviewbeslissingen en een beperkte approval-patch voor expliciet goedgekeurde kandidaten. Er wordt niets naar GitHub of een andere server geschreven.
- Kandidaten die al op `main` zijn goedgekeurd blijven zichtbaar als alleen-lezen en kunnen niet opnieuw worden gewijzigd. Een lokale beslissing `Controle nodig` (exportwaarde `changes_required`) blijft pending en levert geen approval-record op. De reviewer kan de checklist en notitie daarna verder aanpassen op dezelfde fingerprint en pas na afronding expliciet goedkeuren. De exportwaarde `changes_required` betekent dus uitsluitend dat extra controle nodig is; ze is geen goedkeuring, definitieve afkeuring of automatische blokkade.
- De export is geen deployment en geen automatische vrijgave. De projectbeheerder verwerkt uitsluitend de door de docent zelf afgetekende approval-patch in `reviewed-question-ids.json`; daarna bouwt en publiceert de normale workflow de actuele bundels opnieuw.

De reviewpagina kan worden gebruikt zonder account, token of API-sleutel. Er worden geen leerlinggegevens of leerlingantwoorden verwerkt. De AI-bronbundels bevatten examenmateriaal en de actieve rubricering volgens het huidige CvTE-examenprogramma CE 2028. BiNaS wordt uitsluitend als naslagwerkverwijzing (editie en alleen waar bekend tabelnummer) geregistreerd; geen BiNaS-PDF, afbeelding of tabelinhoud wordt gekopieerd, opgeslagen of publiek beschikbaar gemaakt. Leerlingen gebruiken daarvoor uitsluitend een eigen, rechtmatig verkregen exemplaar.


### Veilige lokale verwerking van een reviewexport

Na een echte menselijke bronreview:
1. Download de JSON-export vanuit de reviewpagina. De export bevat een approval-patch uitsluitend voor expliciet goedgekeurde kandidaten.
2. Plaats de export buiten de repository of geef het volledige bestandspad op.
3. Voer vanuit de repository-root uit:

   `node scripts/apply-ai-source-review.mjs <review-export.json>`

Het importscript controleert datasetversie, broncommit, vraag-ID's, huidige pending-status, source fingerprint, bundel-SHA-256, bundelinhoud, reviewer, datum, alle vijf checklistwaarden en de aansluiting tussen reviewbeslissing en approval-patch. Bij een afwijking wordt niets geschreven. Correctieverzoeken worden niet als goedkeuring verwerkt.

Bij succes wordt uitsluitend `ai-exam-bundles/reviewed-question-ids.json` atomair lokaal bijgewerkt. Het script voert geen commit, push, modelaanroep, Worker-deployment of Supabase-wijziging uit. Controleer daarna de diff en maak een afzonderlijke PR voor de menselijke reviewrecords. De normale publicatieworkflow bouwt vervolgens de fingerprint-gebonden bundels opnieuw; pas als manifest en bundel beide `approved` tonen, kan de evaluatie-Worker de bron gebruiken.


## Redactionele broncorrecties — 23 december 2026

- OCR-opsommingstekens uit de private-use-area (onder meer U+F0AD) worden bij bundelbouw omgezet naar een normaal leesbaar bulletteken. De officiële inhoud blijft verder ongewijzigd.
- De actieve bronreview toont uitsluitend de huidige CvTE-rubricering voor het centraal examen (syllabus 2028, versie 2). Per vraag kunnen meerdere rechtstreeks getoetste eindtermen en specificaties binnen dit huidige programma worden vastgelegd, elk met een eigen rol en inhoudelijke onderbouwing. Het SLO-programma vanaf 2029 is uitgesteld en wordt niet getoond of gebruikt; oude koppelingen zijn alleen inactief archiefmateriaal.
- Gesloten scorekaarten worden expliciet geïnterpreteerd als score per aantal correcte antwoordposities. Bij drie posities en scorekaart `[0,0,1,2]` zijn de vier uitkomsten dus 0 correcte = 0 punten, 1 = 0, 2 = 1 en 3 = 2.
- Vraaggerichte uitsneden van officiële aanvullingen worden gebruikt waar de bronbrief meer niet-relevante administratieve tekst bevat. De hele relevante beoordelingsregel blijft behouden.
- Een pending reviewkandidaat mag opnieuw worden geopend met een nieuwe bronfingerprint; alleen eerder goedgekeurde reviewrecords moeten exact overeenkomen. Lokale beslissingen worden uitsluitend hergebruikt bij de actuele fingerprint.
- Voorbereide vraaghints moeten vraag- en contextgebonden zijn, in oplopende stappen zijn genummerd en een rechtstreekse bron- of denkstap ondersteunen. Redactionele aandachtspunten leggen afwijkende officiële alternatieven en essentiële CV-nuances vast.
- `BiNaS` wordt alleen als verwijzing naar een rechtmatig beschikbaar exemplaar opgenomen. BioScope distribueert geen BiNaS-bestand, tabelinhoud of afbeelding. Voorbereide vraaghints zijn eigen, korte aanwijzingen in stappen; zij reproduceren geen BiNaS-tekst, tabellen, waarden of afbeeldingen. Redactionele aandachtspunten kunnen officiële aanvullingen of toegestane antwoordalternatieven expliciet onder de aandacht van de AI brengen.
- Een lokale status `Controle nodig` is een reviewnotitie, geen definitieve blokkade. De kandidaat blijft `pending`; de reviewer kan dezelfde fingerprint verder controleren en pas daarna expliciet goedkeuren.

De actieve redactionele overrides bevatten alleen actuele CvTE-koppelingen. Eerdere SLO-koppelingen vanaf 2029 zijn apart bewaard in \`editorial-overrides-2029-archive.json\`; dit archief wordt niet door de bundelbouwer geladen.


## Doorlopende BiNaS-koppeling en voortgang — 24 december 2026

De voortgang is losgekoppeld van de bundelgoedkeuring: een inhoudelijk onderzochte BiNaS-verwijzing is niet automatisch een goedgekeurde AI-bronbundel.

- `scripts/build-binas-reference-index.mjs` bouwt `binas-reference-index.json` en `binas-review-progress.json` vanuit de actuele manifest- en overridebestanden. De publicatieworkflow voert dit script automatisch uit **na** het opnieuw bouwen van de AI-bronbundels; zo gebruiken voortgang en index de actuele manifestfingerprints.
- Het register groepeert tabelverwijzingen per editie/tabel en toont de BioScope-vraag-ID's die eraan gekoppeld zijn. Per tabel vermeldt `verifiedQuestionIds` welke vraagkoppelingen handmatig zijn gecontroleerd; `verificationStatus` maakt onderscheid tussen geen, gedeeltelijke en volledige controle. Titels blijven bewust leeg zolang ze niet in het eigen BiNaS-exemplaar gecontroleerd zijn.
- De voortgangsregistratie bevat alle manifestvragen. Een bestaande maar nog niet gecontroleerde tabelverwijzing krijgt `existing_reference_needs_verification`; een niet onderzochte vraag krijgt `not_started`. De statustellingen zijn gebaseerd op de hoofdstatus (`reference_verified`, `no_binas_needed`, `hints_drafted`, `validated`), terwijl `hintsStatus` apart bijhoudt of hints ontbreken, zijn opgesteld of gevalideerd.
- Bij opnieuw uitvoeren bewaart de generator de bestaande status, datum, reviewer en notities. Nieuwe vragen worden automatisch aan de queue toegevoegd. Verwijderde manifestvragen verdwijnen uit de gegenereerde queue; controleer de diff bij wijzigingen in de dataset.
- Voor lokale aanpassingen kan vanuit de repository-root handmatig `node scripts/build-binas-reference-index.mjs` worden uitgevoerd. In de normale GitHub-publicatieroute worden index en voortgang samen met de nieuw gebouwde bundels bijgewerkt; geen aparte handmatige commitstap nodig.
- Gebruik voor verificatie het eigen, rechtmatig verkregen BiNaS 7-exemplaar. De repository en deze bestanden bevatten alleen eigen metadata, tabel-ID's, vraag-ID's en hints; geen BiNaS-PDF, afbeeldingen, tabeltekst of overgenomen waarden.
- Verwerk inhoud in afgeronde batches: gedeelde context één keer beoordelen → vraagbeeld en CV per vraag nalopen → alleen een direct passende tabel koppelen → hintstappen opstellen → status en controle-aantekening vastleggen. Stop na een batch; de voortgangsfile is het hervatpunt.
