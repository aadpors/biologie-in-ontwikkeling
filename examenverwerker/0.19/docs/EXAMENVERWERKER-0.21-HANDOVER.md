# Handover Examenverwerker 0.21.7 — herstel van Ollama-start op Windows

> **Historisch document.** De hieronder beschreven scheiding tussen programmabranches en `bouw/examenverwerker-0.19-voorzichtig` gold vóór de 1.0.1-migratie van 22 december 2026. De actuele Examenverwerker synchroniseert naar `main`, onder `examenverwerker/0.19/synced-data/`. De oude branch-head blijft via `archief/examenverwerker-sync-2026-12-21` bereikbaar voor bestaande bronlinks.


## Releasekandidaat 0.21.7

- De foutmelding `De lokale Ollama-server is niet bereikbaar` kon blijven optreden wanneer de Windows-achtergrondservice niet actief was. De vorige bootstrap probeerde uitsluitend `ollama.exe serve` te starten.
- De Windows-bootstrap start nu eerst de native achtergrondapp met `ollama app.exe --hide --fast-startup`; daarna wordt de API gecontroleerd. Als dat niet lukt, blijft `ollama.exe serve` beschikbaar als terugvalroute.
- De Python-module kan de achtergrondapp tijdens gebruik opnieuw starten wanneer de server onverwacht wegvalt, en probeert de rubriceringsaanroep daarna één keer opnieuw.
- De bibliotheekcontrole probeert de server zelfstandig te activeren voordat zij een automatische herbeoordeling overslaat.
- Regressietests controleren de achtergrondstarter en de herstartlogica. De echte Windows-installatie en echte Qwen3-inference moeten nog op de gebruikerscomputer worden geverifieerd; CI gebruikt mocks.
- Versie: 0.21.7. PR #72 blijft open en niet samengevoegd. `main`, de live site en de examendata-branches blijven ongemoeid.

---

# Handover Examenverwerker 0.21.6 — automatische AI-curriculumrubricering

## Releasekandidaat 0.21.6 — geïntegreerde Windows-installatie van de lokale AI

- De standaardstart via `start.bat` en `start.ps1` controleert Python, Ollama en Qwen3 8B. Ontbrekende Ollama wordt via het exacte winget-pakket in de gebruikersomgeving geïnstalleerd; ontbrekend Qwen3 8B wordt gedownload. Een aanwezige modelinstallatie wordt hergebruikt.
- De lokale Ollama-server wordt alleen gestart wanneer deze nog niet bereikbaar is. Een ingestelde externe OpenAI-compatibele endpoint slaat de lokale installatie over. CI kan deze stap overslaan met `EXAMENVERWERKER_SKIP_LOCAL_AI=1`.
- Bij een tijdelijke installatiefout start de Examenverwerker wel door met een waarschuwing; een volgende start probeert de AI-installatie opnieuw. Dit voorkomt dat een netwerk- of pakketbeheerprobleem ook het gewone examenbeheer blokkeert.
- De updater voert het nieuwe installatiescript ook direct uit wanneer een bestaande versie wordt bijgewerkt. Een bestaande 0.21.5-installatie heeft dus niet eerst een extra handmatige herstart nodig om de AI-bootstrap te bereiken.
- De Windows-rooktest controleert de geïntegreerde startprocedure, parseert de PowerShell-start- en installatiescripts en bevestigt dat de CI-oversla-instelling wordt gerespecteerd. De runner downloadt geen Ollama-model.
- Versie: 0.21.6. De releaseworkflow voor deze wijziging moet nog volledig groen worden en het nieuwe portable artifact moet daarna worden geïnspecteerd. Tot dat moment is 0.21.5 het laatst gevalideerde downloadpakket.
- PR #72 blijft open en niet samengevoegd; de branchdivergentie met de basisbranch blijft een afzonderlijke integratieblokkade. `main` en de online publicatie worden niet aangepast.

---

## Historische releasegegevens 0.21.5

# Handover Examenverwerker 0.21.5 — automatische AI-curriculumrubricering

## Releasekandidaat 0.21.5 (18 december 2026)

- Releasebranch: `bouw/examenverwerker-0.21-erratum-score`.
- Pull request: [#72](https://github.com/aadpors/biologie-in-ontwikkeling/pull/72). Open, niet samengevoegd. De basisbranch is `bouw/examenverwerker-0.20-clean-main`; deze branch en de releasebranch zijn inmiddels uiteen gelopen. GitHub rapporteert de PR daarom als niet mergeable. **Niet samenvoegen en main niet aanpassen zonder afzonderlijke integratiecontrole.**
- De standaard AI-engine is lokaal Ollama met Qwen3 8B. De eerste installatie vereist éénmalig het PowerShell-installatiescript en circa 5,2 GB modeldownload. Er is geen betaalde API-sleutel vereist. Exameninhoud gaat via de standaardconfiguratie niet naar een externe AI-dienst.
- De lokale standaardroute gebruikt Ollama's native `/api/chat`-endpoint met JSON-modus, `num_ctx=16384` en `num_predict=5000`. De OpenAI-compatibiliteitsroute kan het contextvenster niet via `options.num_ctx` instellen. Aangepaste externe OpenAI-compatibele endpoints blijven zonder Ollama-specifieke opties werken.
- Er gaan maximaal twee examenvragen per AI-aanroep mee. Dat verlaagt het risico dat lange contextfragmenten, vraagtekst en correctiecriteria de invoer plus het benodigde antwoordvenster vullen.
- Per vraag wordt de vraagtekst, gekoppelde context, antwoordopties en correctievoorschrift/beoordelingscriteria inhoudelijk vergeleken met de actuele CvTE-syllabus 2027 versie 2 en het SLO-conceptexamenprogramma versie 2. Dit geldt voor havo en vwo 2021–2027.
- De volledige toekomstige lijst ET1–ET45 is beschikbaar voor beide niveaus; er is geen SE/CE-filter. Meerdere relevante koppelingen zijn toegestaan. Een gemotiveerde uitkomst zonder directe match is toegestaan.
- Strikte normalisatie weigert onbekende of dubbele eindtermen, verkeerde concepten, onvoldoende motivering/bewijs en meer dan vijf matches. Een inhoudelijk ongeldige modeluitvoer krijgt één herstelpoging met concrete validatiefeedback; er wordt niet stilzwijgend weggefilterd.
- De AI-revisie is `rubricering-ai-v3`. De fingerprint omvat bronmateriaal, context, correctievoorschrift, programma-inhoud, thema's, provider/model en AI-revisie. Een wijziging start herbeoordeling; de vorige koppeling blijft als historie bewaard.
- Bij het openen van de examenbibliotheek start een achtergrondscan voor alle reeds verwerkte havo-/vwo-examens 2021–2027 met afgeronde vraaganalyse en documentrelaties. Onvolledige dossiers worden overgeslagen. Een incidentele fout per examen blokkeert latere dossiers niet; bij een niet-beschikbare AI-provider stopt de scan.
- De AI-koppelingen worden read-only getoond. Er is geen handmatige vraag-voor-vraagrubricering of individuele docentbevestiging nodig. Volledige rubricering blijft een vereiste voor publicatie.
- Laatste volledige validatie op releasecommit `6bc800221cff674dca3c0238b70364538399edc3`: 536 Python-tests geslaagd, JavaScript-controle geslaagd, diagnose van een echt vwo-examen geslaagd en Windows-startcontrole geslaagd (bestaande 0.20-installatie automatisch bijgewerkt via `start.bat`).
- Volledige geslaagde workflowrun 4110: https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50368513583. Portable artifact: `examenverwerker-0.21.5-portable`, ID `17259041478` (417.270 bytes, geldig tot 17 januari 2027). De ZIP is gecontroleerd: 40 bestanden, applicatieversie 0.21.5, native Ollama-route met 16k-context en batchgrootte 2 aanwezig; geen databases, examens, testdata, synchronisatiebestanden of tokens.
- De CI test de AI-koppelingen met reproduceerbare gesimuleerde modelantwoorden. De echte Qwen3-inference en inhoudelijke kwaliteit op de bestaande examenbibliotheek moeten na de eenmalige lokale installatie nog op Windows worden beproefd.
- De online publicatiebranch `main` is niet gewijzigd. Examendata blijven via de aparte synchronisatiebranch `bouw/examenverwerker-0.19-voorzichtig` lopen.

---

# Handover Examenverwerker 0.21.4 — herstel automatische rubriceringsupdate

## 0.21.4 — update van curriculumconfiguratie op bestaande installaties (18 december 2026)

- Oorzaak van de foutmelding voor havo 2021: `main.py` bevatte de duale rubriceringslogica, maar de automatische updater nam de rootbestanden `rubricering-taxonomy.json` en `rubricering-legacy-2023-2026.json` niet mee omdat ze niet in de programmabestand-allowlist stonden.
- Daardoor kon een bestaande 0.21.2/0.21.3-installatie de nieuwe API-code krijgen terwijl de oude rubriceringsconfiguratie lokaal bleef staan. De API meldde dan ten onrechte dat de taxonomie voor havo 2021 ontbrak.
- De allowlist bevat nu uitsluitend deze twee expliciete, versiebeheerde rootbestanden extra. Andere willekeurige root-JSON-bestanden blijven uitgesloten; databases, examendata, synchronisatiebestanden en tokens blijven beschermd.
- Een geïntegreerde updater-regressietest begint met oude lokale taxonomiebestanden en een lege oude updaterinventaris, voert de update uit en controleert dat de twee bestanden worden vervangen terwijl lokale examendata byte-identiek blijft.
- Applicatieversie: 0.21.4. De releasebranch en werkbranch zijn bijgewerkt; de volledige GitHub Actions-run 4060 controleert de exacte releasebranch-head. Status en artifact worden hieronder ingevuld zodra de Windows-job is afgerond.

## Vorige release: 0.21.3 — dubbele curriculumrubricering havo en vwo 2021/2022

## 0.21.3 vervolg — contextgroepen, fragmentselectie en CV-aanvullingen (17 december 2026)

### Release-afspraak en uitgangspunt

- De gebruiker stopt met werken in 0.21.2. **0.21.3 is de beoogde release** nadat alle hieronder genoemde wijzigingen en de volledige relevante validatie zijn afgerond.
- Werkbranch: \`bouw/examenverwerker-0.21.3-contextgroepen-fragmentreview\`.
- Releasebranch waarop de workflow de Windows-startcontrole en portable build uitvoert: \`bouw/examenverwerker-0.21-erratum-score\`. De werkbranch is een fast-forward-voortzetting van de releasebranch.
- Een groene Linux-test alleen is niet voldoende voor vrijgave. Controleer de exacte releasebranch-head, Windows-startcontrole, portable artifact en inhoud van het pakket. Pas daarna kan 0.21.3 als vrijgegeven update worden aangeboden.

### Uitgevoerde wijzigingen

1. **Contextgroepen over pagina's heen**
   - De eerste context van een groep koppelt alle vragen vanaf het einde van dat contextfragment tot de volgende als nieuwe contextgroeptitel herkende context.
   - Vervolgfragmenten zonder nieuwe typografische titel erven dezelfde vraagnummers, ook als zij op een volgende PDF-pagina staan.
   - De nieuwe logica is een afzonderlijke associatiestap in \`context_detection.py\`, aangeroepen vanuit \`get_stitched_opgaven\` in \`main.py\`.
   - Ongewijzigde automatisch opgeslagen koppelingen uit oudere dossiers worden ook bij heropenen gemigreerd, maar alleen wanneer zij overeenkomen met de laatst getoonde automatische nulmeting (of met het expliciete legacy-herstelpatroon). Handmatig aangepaste koppelingen blijven behouden.
   - De bestaande context- en vraagfragmenten blijven fysiek op hun PDF-pagina begrensd. Alleen \`question_numbers\` wordt opnieuw gekoppeld.

2. **Fragmentselectie-interface**
   - Het veld Omschrijving en de numerieke velden Bovengrens en Ondergrens zijn uit de editor verwijderd.
   - De bestaande visuele selectie, handmatige invoer van vraagnummers, verwijderen van fragmenten en het verslepen van grenzen blijven bestaan.
   - Backendmetadata zoals labels en pixelgrenzen blijven beschikbaar waar de opslag of leermodule die nodig heeft.
   - Er zijn geen automatische of handmatige \`top\`-/\`bottom\`-coördinaten gewijzigd.

3. **Stap 8: CV en CV-aanvulling als afzonderlijke bronnen**
   - De API geeft de metadata van het aanvullingsdocument afzonderlijk terug.
   - De interface toont het oorspronkelijke correctievoorschrift en de aanvulling in afzonderlijke secties, met de eigen bestandsnaam van elk bronbestand.

4. **VWO 2021 tijdvak 1 — vervangende opmerkingen**
   - De aanvulling schrijft voor dat de opmerkingen bij vraag 22, 25 en 29 worden vervangen; het gaat niet om vervanging van het volledige antwoordmodel.
   - \`cv_supplement.py\` haalt alleen de tekst na "vervangen worden door:" op en vervangt uitsluitend het bestaande blok Opmerking(en). De overige antwoordcriteria en scorepunten blijven staan.
   - Als het oorspronkelijke antwoord geen opmerkingenkop bevat, blijft de originele tekst behouden en wordt het nieuwe opmerkingenblok toegevoegd.
   - Een eerder opgeslagen antwoord dat door de vorige foutieve route de volledige vervangingsinstructie bevat, wordt niet opnieuw als antwoordtekst hersteld; de actuele oorspronkelijke CV-tekst wordt als basis gebruikt.
   - Voor volledige vervangingen die geen expliciet opmerkingenblok zijn, blijft de bestaande volledige-vervangingsroute beschikbaar.

5. **CV-aanvullingen veranderen het vraagtype of antwoordformaat niet**
   - De actie op een aanvullingsfragment beschrijft alleen de verwerking van de aanvullende tekst: vervangen, toevoegen of handmatig beoordelen.
   - Geen van deze acties mag \`answer_kind\` of \`expected_question_type\` aanpassen. Een aanvulling wijzigt uitsluitend de CV-antwoordtekst en, wanneer expliciet van toepassing, de officiële scorecorrectie.
   - Regressietest: een opgave die als meerkeuze is vastgesteld, blijft meerkeuze na supplementacties \`vervangen\`, \`handmatig\` en \`toevoegen\`.

6. **Een eerder opgeslagen type 'onbekend' blokkeert geen nieuwe herkenning**
   - Een opgeslagen review met \`reviewed=true\` en \`question_type=onbekend\` werd voorheen als definitieve docentkeuze behandeld. Daardoor kon een later verbeterd detectievoorstel niet zichtbaar worden.
   - \`onbekend\` wordt nu alleen als behouden waarde behandeld wanneer de actuele detectie ook onbekend blijft. Als de actuele analyse inmiddels \`meerkeuze\`, \`gesloten\` of \`open\` herkent, wordt die actuele herkenning getoond en moet de vraag opnieuw worden gecontroleerd.
   - Eerder handmatig ingevulde, niet-typegebonden gegevens zoals maximumscore blijven behouden. Een expliciet gekozen type \`meerkeuze\`, \`gesloten\` of \`open\` blijft wel docentleidend.

7. **Historische havo- en vwo-examens 2021/2022 — dubbele curriculumrubricering**
   - De historische syllabus uit 2021 is geen rubriceringsdoel. Oude examens worden beoordeeld aan de hand van de actuele en toekomstige curriculumkaders.
   - De huidige koppeling gebruikt voor beide niveaus de officiële CvTE-syllabus 2027, versie 2: havo en vwo afzonderlijk.
   - De toekomstige koppeling gebruikt voor beide niveaus het SLO-conceptexamenprogramma biologie, versie 2 (31 maart 2026): havo en vwo afzonderlijk.
   - Ieder SLO-programma bevat **45 eindtermen (ET1 t/m ET45)**, inclusief domein F. Alle 45 zijn beschikbaar in de keuzelijst. De huidige verdeling tussen SE en CE wordt niet gebruikt om termen te filteren, weer te geven of te valideren.
   - De docent kiest per vraag een toekomstige eindterm of “geen directe koppeling” met een verplichte motivering. Een lege keuze of ontbrekende motivering blokkeert afronding.
   - De publicatiecontrole valideert framework-ID, eindterm-ID en subdomein. Een oude opgeslagen verdeling/allocatie uit eerdere evidence mag een inhoudelijk geldige eindterm niet alsnog blokkeren.
   - Bronnen:
     - Havo huidige syllabus: https://www.examenblad.nl/system/files/exam-document/2025-07/syllabus-biologie-havo-2027-versie-2.pdf
     - Vwo huidige syllabus: https://www.examenblad.nl/system/files/exam-document/2025-07/syllabus-biologie-vwo-2027_versie-2.pdf
     - SLO havo versie 2: https://www.slo.nl/publish/pages/22459/conceptexamenprogramma-biologie-havo-versie-2.pdf
     - SLO vwo versie 2: https://www.slo.nl/publish/pages/22463/conceptexamenprogramma-biologie-vwo-versie-2.pdf

### Analyse vermeende achteruitgang van automatische detectie

De code is statisch vergeleken met de 0.21.2-basis. Vóór de wijzigingen in deze iteratie waren \`question_detection.py\`, \`question_fragments.py\`, \`context_detection.py\`, \`learning.py\`, \`stitched_visual_features.py\`, \`visual_boundary_audit.py\` en \`storage.py\` inhoudelijk identiek aan de 0.21.2-branch. De functies die vraagstarts, automatische fragmentvoorstellen en normalisatie berekenen, waren daarmee niet veranderd. De leerlaag en opslaglaag waren eveneens identiek.

De nieuwe code voegt alleen de aparte contextgroep-associatie toe; hij verandert niet hoe de fragmenten worden gevonden of waar hun boven- en ondergrenzen liggen. Op basis van deze codevergelijking is dus geen detectorregressie aangetoond. Een verschil in zichtbare voorstellen kan nog samenhangen met eerder opgeslagen selecties, de actuele leervoorbeelden of het herstel/resetten van een bestaande werkruimte. Dat is nog niet empirisch vastgesteld op de lokale examendatabase en de handmatige correcties van de gebruiker. De CI-diagnose op de repositoryfixture is aanvullend bewijs, maar vervangt die vergelijking op de lokale werkruimte niet.

### Strikte wijzigingsgrens — verplicht voor vervolgwerk

- De gebruiker heeft expliciet aangegeven dat er tussen 19:49 en de melding over 21.3 geen opdracht was om fragmentgrenzen aan te passen. Dat had dus niet mogen gebeuren.
- In deze iteratie zijn geen fragmentgrenzen aangepast. De contextgroeplogica mag uitsluitend vraagrelaties wijzigen; ze mag nooit \`top\`, \`bottom\`, uitsneden, witte-regelkeuzes of de automatische grensdetectie wijzigen.
- Wijzig geen andere grensdetectie, PDF-crop, vraagfragment-, contextfragment- of leeralgoritmen zonder een afzonderlijke, expliciete opdracht.
- Verwijder of reset geen bestaande handmatige selecties, grenscorrecties, reviewgegevens, leervoorbeelden of lokale examendata.
- Als een volgende vraag een grensprobleem lijkt te tonen, onderzoek eerst dezelfde bronafbeelding en opgeslagen selectie. Pas pas na een concrete opdracht en een gerichte regressietest de grenslogica aan.

### Regressietests toegevoegd

- \`test_context_detection.py\`: contextfragmenten delen de vraagreeks over meerdere pagina's tot aan de volgende titel; de test controleert expliciet dat top/bottom ongewijzigd blijven.
  - Extra test: doelgerichte migratie van automatische koppelingen laat handmatige contextkoppelingen intact.
- \`test_cv_supplement.py\`: vervangende opmerkingen voor de structuur van VWO 2021-I vragen 22, 25 en 29; behoud van het oorspronkelijke antwoordmodel; fallback bij ontbrekende opmerkingenkop; herkenning van echte volledige vervangingen.
- \`test_frontend_bugfix_contracts.py\`: geen ongebruikte omschrijvings- of numerieke grensvelden; visuele grensbediening blijft; CV en aanvulling worden als afzonderlijke brondocumenten gepresenteerd; contextgroepskoppeling blijft gescheiden van fysieke fragmentgeometrie.
- `test_question_detection.py`: eerder beoordeeld type `onbekend` blokkeert geen actuele, herkenbare vraagtypedetectie.
- `test_integrated_review.py`: supplementacties behouden vraagtype/antwoordvorm; havo en vwo 2021/2022 krijgen via de API beide curriculumkaders met alle 45 SLO-eindtermen.

### Validatiestatus en vrijgave — 18 december 2026

De volledige releaseworkflow op de releasebranch is geslaagd:

1. Python-suite: **515 tests geslaagd** (`python -m unittest discover -s tests -v`).
2. JavaScript: `node --check static/app.js`, `node --check static/import-bundles.js` en de importbundle-tests geslaagd.
3. Regressiediagnose op het bestaande vwo-examen geslaagd.
4. Windows-startcontrole geslaagd, inclusief automatische update via de normale startprocedure.
5. Portable pakket gebouwd en gecontroleerd: versie 0.21.3, **38 bestanden**, ZIP-integriteit goed. Startbestanden, updater, rubricering, hersteltool en documentatie aanwezig. Geen database, examendata, testdata, lokale synchronisatieconfiguratie of tokens in het pakket.

De werkbranch `bouw/examenverwerker-0.21.3-contextgroepen-fragmentreview` en releasebranch `bouw/examenverwerker-0.21-erratum-score` zijn gelijkgetrokken. PR #72 staat open voor review, maar is **niet gemerged**. `main`, de online publicatie en bestaande productiegegevens zijn niet gewijzigd.



### Praktische acceptatiecontrole

Laat in een afzonderlijke testinstallatie controleren:
- Een supplementactie `vervangen`, `toevoegen` of `handmatig` verandert het oorspronkelijke vraagtype en antwoordformaat niet.
- Een eerder als `onbekend` opgeslagen type blokkeert geen nieuwe herkenning als open, gesloten of meerkeuze.
- Havo én vwo 2021/2022 openen met twee afzonderlijke curriculumkoppelingen: de actuele CvTE-syllabus en het toekomstige SLO-conceptprogramma.
- De toekomstige keuzelijst toont alle 45 eindtermen (ET1–ET45) voor beide niveaus. SE/CE-verdeling filtert geen termen uit.

De releasebranch en PR #72 blijven de enige releasekandidaat. Niet mergen naar `main` zonder afzonderlijke expliciete releasebeslissing.


## 0.21.3 — dubbele curriculumrubricering havo en vwo 2021/2022

De blokkade voor historische examens is opgelost door de examenvragen niet aan een fictieve of verouderde jaar-taxonomie te koppelen. Voor havo én vwo 2021 en 2022 moet iedere vraag twee inhoudelijke koppelingen krijgen:

1. **Actueel examenprogramma.** Voor havo en vwo wordt de CvTE-syllabus 2027, versie 2 (juli 2025) gebruikt als actuele syllabusbron voor het betreffende niveau.
2. **Toekomstig examenprogramma.** Hiervoor wordt het SLO-conceptexamenprogramma biologie versie 2 (31 maart 2026) gebruikt, afzonderlijk voor havo en vwo. Dit is een conceptversie en kan nog wijzigen; de invoeringsdatum is nog niet definitief vastgesteld.

De volledige toekomstige keuzelijst bevat voor beide niveaus alle **45 eindtermen (ET1 t/m ET45)**, inclusief domein F. Er wordt geen eindterm uitgesloten op basis van de huidige indeling als SE, CE of SE-CE. De rubricering is een inhoudelijke relatie tussen examenvraag en curriculumdoel; een wijziging in de toewijzing aan SE/CE mag deze koppeling dus niet ongeldig maken.

Technische uitwerking:
- \`rubricering-taxonomy.json\` bevat afzonderlijke current- en future-frameworks voor havo en vwo.
- \`_load_rubricering_config\` activeert de dubbele modus voor beide niveaus in 2021 en 2022.
- De reviewopslag bewaart de twee programma's afzonderlijk. De publicatiebouwer controleert framework-ID, eindterm-ID en subdomein opnieuw. De technische validatie is niet afhankelijk van een SE/CE-allocation.
- De docent kiest per vraag een eindterm uit de volledige lijst, of “geen directe koppeling” met een verplichte motivering. Een automatische trefwoordsuggestie is uitsluitend een voorstel voor de huidige syllabus; geen curriculumkoppeling wordt automatisch als gecontroleerd opgeslagen.
- Oude opgeslagen evidence kan nog een allocation of label uit een eerdere versie bevatten. Die velden zijn niet langer leidend voor de inhoudelijke validatie; eindterm-ID en subdomein bepalen de koppeling.
- De bestaande jaar-taxonomieën voor havo/vwo 2023–2027 en de 691 legacy-koppelingen blijven intact. De dubbele modus geldt alleen voor havo en vwo 2021 en 2022.

Bronnen:
- Huidige havo-syllabus: https://www.examenblad.nl/system/files/exam-document/2025-07/syllabus-biologie-havo-2027-versie-2.pdf
- Huidige vwo-syllabus: https://www.examenblad.nl/system/files/exam-document/2025-07/syllabus-biologie-vwo-2027_versie-2.pdf
- SLO-conceptprogramma havo: https://www.slo.nl/publish/pages/22459/conceptexamenprogramma-biologie-havo-versie-2.pdf
- SLO-conceptprogramma vwo: https://www.slo.nl/publish/pages/22463/conceptexamenprogramma-biologie-vwo-versie-2.pdf


## PR #76 — validatie en vrijgave

- PR #76: https://github.com/aadpors/biologie-in-ontwikkeling/pull/76 — samengevoegd op 17 december 2026.
- Werkbranch: `bouw/rubricering-dubbel-programma-havo`.
- Laatste geteste PR-head: `b0b7b56ec9636ec00f56a283805229660bf75c67`.
- Examenverwerker-run `50137281331`: volledig geslaagd, inclusief Python-tests, JavaScript-syntax en echte-vwo-examendiagnose.
- Website-run `50137281487`: alle jobs geslaagd, inclusief validate, homepage-browser, admin-browser, practice-browser en browser-practical.
- Mergecommit: `2ccc3c4e48b615c062f9b46dc8d7403baf3c3fa9`.
- Status: code is geïntegreerd, releasebranch bijgewerkt en Windows-portable build afgerond. Het 0.21.3-pakket is gemaakt en inhoudelijk gecontroleerd.

## Doel en uitgangspunt

Deze release bouwt voort op 0.21.1. In stap 4 worden gesloten antwoordwaarden nu als gewone, bewerkbare tekstvelden opgeslagen, volledig los van A–Z-meerkeuzelabels. De MC-editor blijft ongewijzigd. Bestaande 0.21.1-reviews worden bij het heropenen gemigreerd; de aparte reviewstatus voor gesloten antwoordwaarden voorkomt dat de MC-status automatische herkenning blokkeert.

- Applicatieversie: `0.21.3` in `examenverwerker/__init__.py`.
- Bronmap blijft `examenverwerker/0.19/` om de portable installatiestructuur en bestaande gegevensmap compatibel te houden.
- Werkbranch: `bouw/examenverwerker-0.21-erratum-score`.
- Examen-/leerdatasynchronisatie blijft uitsluitend op `bouw/examenverwerker-0.19-voorzichtig`.
- PR #73 (0.21.2) en PR #76 (dubbele curriculumrubricering) zijn op 17 december 2026 samengevoegd naar `main`. PR #76 mergecommit: `2ccc3c4e48b615c062f9b46dc8d7403baf3c3fa9`.
- `main` en de beheerpagina zijn bijgewerkt naar 0.21.3. De vaste releasebranch moet nog worden bijgewerkt en de Windows-portable build moet voor die branch-head slagen.

## 0.21.2 — gesloten antwoordvormen zijn gewone tekstvelden

De scheiding tussen gesloten vragen en meerkeuzevragen is nu ook in stap 4, de reviewopslag en de API volledig doorgevoerd.

- Gesloten vragen gebruiken het veld `closed_answer_options`: een lijst gewone tekstwaarden, bijvoorbeeld `["juist", "onjuist"]` of `["stijgen", "dalen"]`.
- De editor toont **Gesloten antwoordvorm:** met één bewerkbaar tekstveld per waarde. Er staat geen A/B-label, letterbadge of letterverwijderknop naast gesloten waarden.
- Alle gesloten antwoordvormen gebruiken dezelfde bediening, tot zes waarden. Toevoegen en verwijderen slaan direct op; tekstwijzigingen vallen onder autosave.
- Echte meerkeuzevragen gebruiken alleen `options` met aaneengesloten A–Z-labels en de bestaande invoer voor de laatste optieletter. De MC-reviewstatus en de gesloten-antwoordreviewstatus worden apart bewaard.
- De server migreert oude 0.21.1-gesloten opties met A/B + tekst naar `closed_answer_options` en leegt `options`. Ook oude samengevoegde vormen worden gesplitst als terugval.
- De leerlingpublicatie blijft de samengevoegde `closed_answer_form` gebruiken voor gesloten invulmatrices. De nieuwe aparte tekstwaarden worden daaruit opgebouwd; de bestaande leerlinginteractie verandert niet.
- Regressietests controleren gewone gesloten waarden, migratie van oude A/B-tekst, gescheiden reviewstatus en behoud van echte MC A–D.

## Oorzaak van het eerdere 0.20-probleem

De 0.20-portable build had semantisch versie `0.20.0`, maar de meegeleverde updater haalde code op van `main`. Daar stond nog `0.19.49`. Bij het starten kon de updater dus een nieuwere installatie overschrijven met oudere programmabestanden. Dat verklaart zowel het getoonde versienummer 0.19.49 als het terugkeren van de oude vraagoptie-editor.

Een package-bump zonder aanpassing van de updater en startbootstrap was daarom niet voldoende.

## 0.21-fixes

### Vraagtype en meerkeuze (stap 4)

- Meerkeuzevragen bewaren alleen aaneengesloten labels A-Z.
- In de browser wordt alleen de laatste optieletter ingevoerd, bijvoorbeeld `D` voor A-D.
- Bij meerkeuze worden geen tekstvelden voor antwoordopties opgebouwd. De serializer stuurt uitsluitend labelobjecten, zonder optie-tekst of optie-afbeelding.
- Gesloten classificatievragen houden hun tekstuele categorieën en blijven los van de labels-only meerkeuzeweergave.
- Testdekking: MC zonder optie-inhoud, laatste-letterbediening en opslagpayload met alleen labels.

### Veilige updater en Windows-start

- `auto_update.py` haalt code op van `bouw/examenverwerker-0.21-erratum-score`, niet van `main`.
- Voor het toepassen leest de updater de lokale en remote `__version__` uit `examenverwerker/__init__.py`. Een remote versie die semantisch ouder is, wordt geweigerd. Dit blokkeert expliciet het scenario 0.21.0 lokaal versus 0.19.49 remote.
- De remote versieblob wordt op Git-blobhash gecontroleerd; de bestanden blijven deel van de bestaande transactionele staging/backup/rollbackprocedure.
- `start.bat` en `start.ps1` downloaden bij iedere normale start eerst de actuele updater van de releasebranch naar `auto_update.bootstrap.tmp`. Pas na een geslaagde download wordt de updater vervangen en uitgevoerd.
- Als de bootstrapdownload niet lukt, wordt de lokale oude updater niet uitgevoerd. De bestaande applicatie start dan zonder update, zodat een netwerkstoring geen downgrade kan veroorzaken.
- Testdekking: semantische versieparser, downgradeblokkade, toestaan van een upgrade, en bootstrapbron in beide startbestanden.

### Correcte verwerking van HA-1018-a-19-1-c-A2.pdf

Dit document is een **tweede aanvulling op het correctievoorschrift**, geen opgaven-erratum:
- `-c-A2` → `aanvulling_correctievoorschrift`.
- `-o-E` → `erratum` bij het opgavenbestand.

De bestaande CV-aanvullingsworkflow blijft leidend. De wijziging herkent binnen een afzonderlijk vraagfragment alleen een expliciete formulering die zowel een onvoorwaardelijke toekenning (altijd X scorepunten) als de antwoordonafhankelijke reikwijdte noemt (ongeacht of/het gegeven antwoord).

Verwerkingsroute:
1. De import classificeert het bestand als CV-aanvulling.
2. De bestaande supplement-vraagstarts en fragmentgrenzen bepalen het goedgekeurde vraagfragment.
3. De API toont een suggestie op basis van tekst uit dat fragment; de regel kan niet uit een ander vraagfragment worden overgenomen.
4. De docent kiest expliciet **Onvoorwaardelijke scorecorrectie toepassen** en bevestigt de fragmentreview.
5. De server herleest en valideert de scoreregel zelf. Punten en vraagnummer worden niet uit de browserpayload vertrouwd.
6. De correctie wordt pas actief als de volledige CV-aanvullingsstap als afgerond is opgeslagen én de bronhash nog klopt.
7. De bevestigde score wordt gebruikt in antwoordherkenning, scorevergelijkingen en integrale eindcontrole. De regel sluit de vraag niet uit en wordt niet als detectorfout aan de leerlaag gevoerd.

De oorspronkelijke PDF, het oorspronkelijke CV en de vraagfragmenten blijven ongewijzigd.

## Distributie en beheerpagina

- Workflow: `.github/workflows/examenverwerker-019.yml`, workflownaam **Examenverwerker 0.21**.
- De workflow draait op pushes naar de releasebranch en op PR-controles. De Windows-job voert de bestaande start-smoke-test uit en bouwt daarna het portable pakket.
- Het pakket haalt de versie rechtstreeks uit `examenverwerker.__version__`; verwachte artifactnaam voor deze patch is exact `examenverwerker-0.21.3-portable`.
- Lokale databases, examendata, gesynchroniseerde leerdata, tests, tokens en gebruikersinstellingen worden niet in het portable pakket opgenomen.
- `beheer/index.html` zoekt alleen naar geslaagde runs van `bouw/examenverwerker-0.21-erratum-score` en naar het versiegebonden portable artifact `examenverwerker-0.21.3-portable`.
- De beheerpagina en de vaste releasebranch zijn vastgepind op 0.21.3. GitHub Pages-build en -deployment-run `50139968127` zijn geslaagd. De openbare pagina kon in deze controle niet rechtstreeks worden opgehaald; de broncodepin en het versiegebonden artifact zijn wel gecontroleerd.

## Validatiestatus

- PR #76 is volledig groen voor de geteste head `b0b7b56ec9636ec00f56a283805229660bf75c67`; de samengevoegde code staat in main-commit `2ccc3c4e48b615c062f9b46dc8d7403baf3c3fa9`.
- Vaste releasebranch `bouw/examenverwerker-0.21-erratum-score` staat op `fedbbda5dd8b8c420386cf1bcd8547b1983741af`.
- Releaseworkflowrun `50138852671` op die exacte branch-head is volledig geslaagd; de Python/JavaScript/diagnosejob en de Windows-startcontrole/portable-buildjob hebben beide `success`.
- Windows-smoketest: succes. De test controleert de bestaande installatie-updater en bouwt daarna het portable pakket.
- Artifact `examenverwerker-0.21.3-portable`, ID `17156185436`, grootte 392.956 bytes. Artifact-URL: https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50138852671/artifacts/17156185436.
- Downloadpakket SHA-256: `343a6d50aef03f5b5a6885211900b01cf3da8541ac45842c63ae707eb4f9c813`.
- Lokale ZIP-inspectie: 38 entries; ZIP-integriteit geslaagd; `examenverwerker/__init__.py` is 0.21.3; `start.bat`, `start.ps1`, `auto_update.py`, README en CHANGELOG aanwezig; updater wijst naar de vaste releasebranch; alle 21 Python-modules compileren; geen databases, examendata, synced-data, tests, tokens, syncconfiguratie of gebruikersinstellingen aanwezig.
- De release is dus beschikbaar als portable pakket. De Windows-smoketest is automatisering, geen vervanging van een eigenaarstest met een echte bestaande installatie. Laat bij de eerste echte update de lokale database intact en controleer na start de weergegeven versie en de MC-editor.
- De Windows-smoketest is automatisering, geen vervanging van een eigenaarstest met een echte bestaande installatie. Laat bij de eerste echte update de lokale database intact en controleer na start de weergegeven versie en de MC-editor.

## Veiligheidsgrenzen en vrijgave

- Nooit de synchronisatiebranch met programmabestanden vervangen; die branch blijft datasetbron.
- Geen data, database, PDF's, fragmentgrenzen, reviews of leerdataset aanpassen tijdens een programmaupdate.
- Geen main/live deployment of PR-merge claimen voordat die werkelijk is uitgevoerd en gevalideerd.
- Bij iedere fout: release blokkeren, oorzaak in dit document vastleggen, regressietest toevoegen en de volledige relevante workflow opnieuw laten draaien.


## 0.21.1 — regressiecorrecties op gesloten antwoorden en stap 5

### Stap 5 — vraagtype, punten en opties
- De browsercode gebruikte `optionReviewState` in de wijzigingshandlers en in de opslagpayload zonder de variabele te initialiseren.
- De state wordt nu bij openen opgebouwd uit `options_reviewed` in de opgeslagen vraagreview. Eerder handmatig aangepaste antwoordopties blijven daardoor herkenbaar en worden niet door automatische herdetectie overschreven.
- Regressietest: `test_option_review_state_is_initialized_and_restored_before_step_five_save`.

### Publicatie van gesloten categorieën
- Oorzaak van de A/B-weergave: de publicatiebuilder behandelde elke vraag met twee of meer antwoordrecords als meerkeuze vóórdat de gesloten vraagclassificatie werd beoordeeld.
- De typekeuze is verplaatst naar `scripts/exam-interaction-type-utils.mjs` en krijgt nu expliciete gesloten antwoordvormen voorrang, waaronder `stijgen / dalen`.
- Bij een onjuiste gesloten typeherkenning van een echte meerkeuzetabel krijgen een CV-meerkeuzeclassificatie en de afzonderlijke bronoptielijst voorrang, behalve wanneer de twee antwoordteksten een herkende gesloten binaire categoriecombinatie vormen.
- Regressietests dekken `stijgen / dalen`, echte MC-tabellen, A–F-labels en conflicterende CV-classificaties.
- De publicatiefingerprint bevat een versienummer voor de opbouwlogica, zodat een codewijziging zonder wijziging van bron-PDF of reviewdata toch tot een nieuwe datasetopbouw leidt. De publicatieworkflow wordt ook door wijzigingen aan de builder/helper gestart.

## Vrijgaveversie 0.21.2
- De Windows-portable build moet voor exact de actuele branch-head slagen en artifact `examenverwerker-0.21.2-portable` opleveren.
- Versie in `examenverwerker/__init__.py`, beheerpagina en README moeten alle `0.21.2` tonen.
- Het ZIP-bestand moet na download worden gecontroleerd op startbestanden/updater en op afwezigheid van database, examendata, synchronisatieconfiguratie en tokens.
- De beheerpagina en automatische updatewijzigingen blijven onderdeel van draft PR #73; dit zijn geen live-wijzigingen zolang de PR niet is gemerged en gedeployed.
