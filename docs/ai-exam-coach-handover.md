# Handover — BioScope AI-examencoach

Laatst bijgewerkt: 24 december 2026 — BiNaS-review vwo 2024 t2 Q01–16 en CI-selectiecorrectie

## Doel en uitgangspunten

De AI-examencoach geeft leerlingen uitsluitend vraaggebonden formatieve ondersteuning bij de actieve biologie-examenvraag. Ondersteunde hulpvormen:

- Hint: één kleine denkstap, zonder het volledige antwoord voortijdig weg te geven.
- Aanpak: de vraag systematisch leren aanpakken.
- Uitleg: een biologisch begrip of proces koppelen aan de actieve vraag.
- Formuleren: het eigen antwoord van de leerling biologisch nauwkeuriger maken.
- Nakijken: een open antwoord criterium voor criterium spiegelen aan het officiële correctievoorschrift; geen officiële puntenscore toekennen.

Leidende eisen: brontrouw, biologische juistheid, zorgvuldig Nederlands, privacy, bescherming tegen prompt injection en geen kosten voor de school. De AI is geen examinator en mag geen beoordelingscriteria of toegestane alternatieven verzinnen.

## BiNaS-hints — eerste gecontroleerde stap (23 december 2026)

- De volledige BiNaS 7-PDF is uitsluitend beschikbaar in de privébibliotheek van ChatGPT; het bestand is niet naar GitHub gekopieerd en niet naar Cloudflare geüpload.
- De inhoudsopgave is geïnventariseerd. De belangrijkste biologiehoofdstukken lopen globaal van tabel 67 tot en met 95: aminozuren/eiwitten, dissimilatie, fotosynthese, DNA/RNA, cellen, weefsels, vertering, ademhaling, bloed/circulatie, uitscheiding, voortplanting, zintuigen, zenuwstelsel, hormonen, beweging, planten, ecologie en evolutie.
- Inhoudelijk bevestigde koppelingen in deze benchmarkbatch:
  - `vwo-2021-t2-q30` (PKU) → BiNaS 7, tabel `67H1` (fenylalanine en tyrosine).
  - `vwo-2021-t1-q01` (stolsel linker-/rechterboezem) → tabellen `84C1` (hartbouw) en `84A1` (bloedsomloop).
  - `vwo-2021-t1-q03` (boezemfibrilleren en prikkelgeleiding) → tabel `84D2` (prikkelgeleiding van het hart).
  - `vwo-2021-t1-q20` (CRISPR-Cas, transcriptie/translatie) → tabel `71E`.
  - De examenvraag/context en de relevante BiNaS-pagina's zijn visueel gecontroleerd; bij vraag 30 is ook de officiële aanvulling gecontroleerd.
- Bij vier andere benchmarkvragen is geen voldoende directe BiNaS-tabel gevonden: `havo-2021-t1-q01` (tekenzuigsnuit/monddeel), `havo-2021-t1-q03` (huidlaag en bloedvaten), `havo-2021-t1-q04` (temperatuurreacties) en `vwo-2024-t1-q32` (X-gebonden stamboom). Daar voegen we bewust geen geforceerde verwijzing toe. Voor de huidvraag is de algemene weefseltabel 80B/80C bekeken, maar die toont geen directe doorsnede van de menselijke huid; de bestaande generieke BiNaS-verwijzing is daarom verwijderd en vervangen door een redactionele waarschuwing om geen tabelnummer te verzinnen.
- De vraag heeft een officiële aanvulling: zowel antwoord B als D wordt volledig geaccepteerd. Dit staat als redactioneel aandachtspunt in de AI-bundel zodat de coach B niet als fout afwijst.
- De voorgestelde wijziging introduceert `preparedHints` (getrapte, eigen formuleringen) en `editorialNotes` in de bundelbuilder. Beide worden onderdeel van de source fingerprint; elke wijziging maakt een eerdere bronreview dus ongeldig.
- De AI-Worker krijgt deze velden in zijn broncontext en moet maximaal één hintstap per beurt vrijgeven. Geen BiNaS-tabelinhoud, PDF-pagina, afbeelding of databestand wordt gekopieerd.
- De acht bronreviewkandidaten hadden in `reviewed-question-ids.json` nog fingerprints van een eerdere bundelversie. De reviewpagina blokkeerde daardoor alle pending kandidaten. De controle is aangepast: een pending kandidaat mag opnieuw worden beoordeeld met de actuele manifestfingerprint; een reeds goedgekeurde kandidaat blijft een exacte fingerprintmatch vereisen. Lokale beslissingen worden alleen hergebruikt als hun fingerprint actueel is. Geen reviewrecord is hiermee goedgekeurd of inhoudelijk aangepast.
- De verdere BiNaS-examkoppeling volgt in kleine batches. Een tabelnummer wordt alleen toegevoegd na controle van zowel de examenvraag/context als de betreffende BiNaS-tabel; bij twijfel blijft de verwijzing leeg.
- Deze eerste batch staat op branch `feat/binas-ai-hints-step1`. Na merge moet de publicatieworkflow de bundels opnieuw bouwen. De leerling-AI blijft uitgeschakeld; er is geen Worker-deployment of Cloudflare-aanroep uitgevoerd.

### Tweede inhoudelijke batch — havo 2022 tijdvak 1 (23 december 2026)

- Vier vragen uit de contextgroep `Obesitas en diabetes type 2` zijn nu inhoudelijk gekoppeld aan BiNaS 7:
  - `havo-2022-t1-q22` — `85B` (glucose in bloedplasma, voorurine en urine) en `85C` (water- en stoftransport in het nefron).
  - `havo-2022-t1-q23` — `89A` (werking van insuline).
  - `havo-2022-t1-q24` — `89A` (werking van insuline) en `89B` (werkingsmechanisme van peptidehormonen in doelcellen).
  - `havo-2022-t1-q25` — `71E` (transcriptie en translatie; translatie levert eiwitten).
- Van iedere vraag zijn twee opeenvolgende hints voorbereid, met daarnaast een redactionele notitie die de correcte interpretatie van het officiële CV bewaakt.
- Voor vraag 22 maakt de hint expliciet onderscheid tussen ultrafiltratie en waterterugresorptie. Voor vraag 24 wordt voorkomen dat de AI een tekort aan insuline noemt als hoofdverklaring, omdat in het experiment insuline is ingespoten.
- Vraag 26 over epigenetische overdracht is bewust nog niet aan een BiNaS-tabel gekoppeld: de geraadpleegde tabellen over chromosoomstructuur, DNA en transcriptieregulatie ondersteunen deze specifieke epigenetische verklaring niet rechtstreeks.
- Vraag 21 over organisatieniveaus is zonder BiNaS-verwijzing gelaten. Voor deze reeks zijn alleen concrete, bruikbare naslagwerktabellen opgenomen.
- De BiNaS-PDF en scanbestanden zijn niet aan GitHub toegevoegd; alleen tabelverwijzingen, eigen hints en beoordelingsnotities staan in de overrides.

### Derde inhoudelijke batch — havo 2022 tijdvak 1, context Vaccinatie tegen mazelen (24 december 2026)

- Zeven vragen uit de contextgroep zijn inhoudelijk bekeken; zes krijgen nieuwe hints, waarvan vijf met directe BiNaS-verwijzingen:
  - `havo-2022-t1-q31` — twee hints over actief versus passief immuniseren. Er is geen BiNaS-tabel gevonden die dit specifieke onderscheid rechtstreeks weergeeft; daarom geen tabelnummer opgenomen.
  - `havo-2022-t1-q32` — `88C1` (mediane doorsnede van de hersenen) als anatomische wegwijzer naar de hersenstam. De tabel toont de anatomie, niet het verloop van de niesreflex zelf.
  - `havo-2022-t1-q34` — `67G3` (fosfolipiden) en `67H2` (molecuulstructuren van eiwitten), om membraanlipiden te onderscheiden van de eiwitklasse waartoe een receptor behoort.
  - `havo-2022-t1-q35` — `84A` (bloedsomloop van een volwassene) en `84N` (lymfevaten en lymfoïde organen, waaronder de milt) voor de route vanaf de bovenste holle ader naar de milt.
  - `havo-2022-t1-q36` — `84J2` (niet-specifieke barrières tegen micro-organismen); de tabel noemt de trilharen in neusholte/luchtpijp, slijmafvoer en biochemische barrières. Dit sluit direct aan op de voorbeelden in het CV.
  - `havo-2022-t1-q37` — `83A` (longen), waarin de bronchiole rechtstreeks is gelabeld.
  - `havo-2022-t1-q38` — `84J3` (niet-specifieke versus specifieke afweer) en `84L2` (humorale en cellulaire immuniteit); deze tonen respectievelijk verworven afweer en B-/T-geheugencellen.
- Vraag 33 is bewust niet gekoppeld: tabel 83B toont normale ademhalingsbewegingen, maar geen specifieke niesreflex of de rol van buikspieren tijdens een nies. Er is dus geen directe BiNaS-onderbouwing voor de gevraagde spieractie.
- De officiële antwoordcriteria zijn per vraag als redactioneel aandachtspunt vastgelegd. Onder meer: vraag 35 heeft de route `2–4–3–1–6`; bij vraag 36 zijn eigenschap én werking nodig; vraag 38 vraagt zowel B- als T-geheugencellen én verworven afweer.
- Alle hints zijn eigen, korte formuleringen. Er zijn geen BiNaS-pagina's, scans, tabelwaarden of tabellen naar GitHub gekopieerd.

### Vierde inhoudelijke batch — havo 2022 tijdvak 1, context Gieren in gevaar (24 december 2026)

- Zes vragen uit de contextgroep `Gieren in gevaar` zijn van twee stapsgewijze hints voorzien; drie hebben een directe BiNaS-koppeling:
  - `havo-2022-t1-q39` — `93B` (ecosysteem en kringloop van stoffen): onderscheid producenten, consumenten en afbrekers. Het CV-antwoord is bacteriën in vak 3 en gieren in vak 2. De officiële aanvulling kent voor de formulering 'bacteriën = reducenten, gieren = consumenten' samen 1 punt toe.
  - `havo-2022-t1-q40` — geen BiNaS-tabel: de vraag gaat over de evolutionaire functie van de kale kop van gieren; hints laten meerdere geaccepteerde vorm-functie-redeneringen toe.
  - `havo-2022-t1-q41` — `87A` (huid) en `87B` (warmteregulatie): warmte wordt met het bloed naar de huid van de kale kop vervoerd en kan daar door geringe isolatie worden afgegeven. Tabellen zijn algemene principes bij mensen, niet een afbeelding van een gier.
  - `havo-2022-t1-q42` — `82F` (samenstelling van verteringssappen): maagsap bevat HCl, pH 1,5–3,5; tabel vermeldt dat HCl micro-organismen doodt. De tweede door het CV geaccepteerde route is het oplossen van bot/kalk door maagzuur; die toelichting komt uit het CV, niet letterlijk uit de tabel.
  - `havo-2022-t1-q43` — geen directe BiNaS-tabel: de vraag gaat over het lot van een persistente gifstof. Het CV geeft achtereenvolgens `1 wel, 2 niet, 3 niet, 4 wel` (bloed, gal, voorurine, levercellen).
  - `havo-2022-t1-q44` — geen directe BiNaS-tabel: de examengrafiek zelf is de bron voor aantal aaseters, verblijfsduur en afbraaksnelheid bij kadavers; hints sturen de leerling naar een verandering in de grafiek en de relatie met contact/infectieverspreiding.
- Alle tabelnummers zijn aan de hand van de betreffende pagina's van BiNaS 7 gecontroleerd. De PDF of afbeeldingen zijn niet in GitHub of Cloudflare opgeslagen.

### Vijfde inhoudelijke batch — havo 2022 tijdvak 1, context GloFish (24 december 2026)

- Vier vragen zijn inhoudelijk verwerkt; alleen de twee vragen over chromosoomovererving krijgen een concrete BiNaS-verwijzing:
  - `havo-2022-t1-q27` — twee hints over celtype-specifieke genexpressie, de rol van celdeling en de invloed van weefseldikte op waargenomen fluorescentie. Geen directe BiNaS-tabel gevonden voor de drie specifieke uitspraken.
  - `havo-2022-t1-q28` — BiNaS `76B` (meiose): een kruising tussen een homozygote rode GloFish en een gewone grijze vis test of één rood transgen voldoende is. De officiële CV-opmerking accepteert ook een rode × gele kruising; de bijbehorende uitkomst rood/oranje mag niet worden afgewezen.
  - `havo-2022-t1-q29` — BiNaS `76B` (meiose): de tabel ondersteunt de verdeling van homologe chromosomen over gameten. De transgenlocaties zelf staan in de examenvraag: rood op Q, geel op S. Het officiële antwoord is C.
  - `havo-2022-t1-q30` — twee hints die natuurlijke selectie (predatie/energiekosten) onderscheiden van seksuele selectie (partnerkeuze). Geen specifieke BiNaS-tabel gevonden die deze situatie rechtstreeks behandelt.
- Tabellen over menselijke genlocaties zijn bewust niet als bron voor zebravis-transgenen gebruikt; de vraagafbeelding geeft de relevante chromosomen en transgenposities zelf.

### Zesde inhoudelijke batch — havo 2022 tijdvak 1, context Alg doet oliepalm na (24 december 2026)

- Alle acht vragen in de contextgroep zijn voorzien van twee stapsgewijze hints; zes hebben een gecontroleerde BiNaS-verwijzing:
  - `havo-2022-t1-q01` — geen tabel: de vraag vraagt om een tweede ecologisch argument naast verlies van bosgebied. De hint stuurt naar bestrijdingsmiddelen, CO₂-uitstoot bij verwerking, koolstofopslag door bos of transportenergie.
  - `havo-2022-t1-q02` — BiNaS `69A` (fotosynthese/koolstofassimilatie): de tabel laat C3-suiker als uitgangspunt zien voor de vorming van onder meer vetzuren. Het officiële antwoord is D, voortgezette assimilatie.
  - `havo-2022-t1-q03` — BiNaS `78` (de vier rijken): dieren hebben geen celwand; schimmels wel. Het officiële antwoord is B.
  - `havo-2022-t1-q04` — BiNaS `75` (osmotische waarden): hogere NaCl-concentratie geeft een hogere osmotische waarde; de oplossing is hypertoon en de algencellen verliezen water en krimpen. Het officiële antwoord is A.
  - `havo-2022-t1-q05` — BiNaS `69A` als contrast voor lichtafhankelijke autotrofe koolstofassimilatie. Omdat het experiment in het donker plaatsvindt en glucose is toegevoegd, is de levenswijze in deze proef alleen heterotroof. Het officiële antwoord is C.
  - `havo-2022-t1-q06` — geen tabel: de grafiek is de directe bron. Nitraat raakt op terwijl glucose aanwezig blijft en de populatiedichtheid stabiliseert; het officiële antwoord is D.
  - `havo-2022-t1-q07` — BiNaS `67G2` (vetzuurstructuren) en `67H1` (aminozuurstructuren). Vetzuren bevatten geen N in de getoonde structuur, aminozuren wel; een hoge C/N-verhouding betekent relatief weinig N. Het officiële antwoord is C.
  - `havo-2022-t1-q08` — BiNaS `71M1` (gebruik van plasmiden bij genetische modificatie). De tabel ondersteunt het algemene principe van het inbrengen van een gewenst gen; de concrete zouttolerantiegenen en algen komen uit de examenvraag. Het CV vereist dat die genen in het DNA/genoom van S. obliquus worden gebracht.
- De geselecteerde BiNaS-pagina's 69A, 75, 78, 67G2, 67H1 en 71M1 zijn visueel gecontroleerd. De PDF of afbeeldingen zijn niet in GitHub of Cloudflare opgeslagen.

### Zevende inhoudelijke batch — havo 2022 tijdvak 1, context BerkelBike (24 december 2026)

- Vijf vragen uit de contextgroep `BerkelBike` zijn van twee stapsgewijze hints voorzien; vier krijgen een BiNaS-verwijzing:
  - `havo-2022-t1-q09` — `88A` (zenuwceltypen) en `88B` (indeling zenuwstelsel). De tabellen helpen de leerling sensorische, schakel- en motorische zenuwcellen te herkennen en het ruggenmerg als deel van het centrale zenuwstelsel te plaatsen. Ze tonen niet specifiek de kniepeesreflex.
  - `havo-2022-t1-q10` — `88A` (motorische zenuwcellen) en `88B` (autonoom versus dierlijk/animale zenuwstelsel). De juiste combinatie is motorische zenuwcellen van het animale zenuwstelsel; CV-antwoord A.
  - `havo-2022-t1-q11` — geen tabel: de vraag vraagt naar de term stamcellen; het BiNaS bevat geen directe tabel voor deze specifieke toepassing.
  - `havo-2022-t1-q12` — `71F` (regeling van transcriptie): zenuwcellen verschillen van ongedifferentieerde cellen door andere genexpressie; CV-antwoord D.
  - `havo-2022-t1-q13` — `88A` (Schwanncellen en myelineschede) en `88B` (centraal/perifeer zenuwstelsel). Schwanncellen horen bij het perifere zenuwstelsel; CV-antwoord B.
- Alle tabelnummers zijn visueel gecontroleerd op de betreffende BiNaS-pagina's. Er is geen tabelinhoud of afbeelding gekopieerd.

### Achtste inhoudelijke batch — havo 2022 tijdvak 1, context Aantrekkingskracht van Portugese zonnedauw (24 december 2026)

- Vier vragen uit deze contextgroep zijn voorzien van stapsgewijze hints; alleen vraag 14 heeft een directe BiNaS-verwijzing:
  - `havo-2022-t1-q14` — BiNaS `81E` (transportweefsel in planten). Aminozuren uit bladcellen worden via bastvaten/zeefvaten (floëem) vervoerd; CV-antwoord: bastvaten/zeefvaten.
  - `havo-2022-t1-q15` — geen BiNaS-tabel: de formule en insectentellingen staan in de context en opgave. De gecontroleerde waarden zijn `a = 3`, `b = 9`, `c = 15`; similariteit = `3/27 = 0,11`.
  - `havo-2022-t1-q16` — geen BiNaS-tabel: de redenering komt rechtstreeks uit de beschreven relatie tussen bestuiving en het vangen van insecten. Het vangen van bestuivers verkleint de kans op bestuiving en voortplanting.
  - `havo-2022-t1-q17` — geen BiNaS-tabel: de CV accepteert als risico's dat inheemse planten worden weggeconcurreerd, bestuivers van inheemse planten worden weggevangen of een ziekte wordt geïntroduceerd.
- BiNaS 81E is visueel gecontroleerd op de pagina over hout- en bastvaten. Er is geen tabelinhoud of afbeelding gekopieerd.

### Negende inhoudelijke batch — havo 2022 tijdvak 1, context Okselfris (24 december 2026)

- Drie vragen uit de contextgroep `Okselfris` zijn van twee stapsgewijze hints voorzien; geen ervan heeft een directe BiNaS-tabelverwijzing:
  - `havo-2022-t1-q18` — de wattenschijfjes isoleren de okselgeur van geuren van andere lichaamsdelen en voorkomen dat uiterlijk/aantrekkelijkheid de beoordeling beïnvloedt. De hint benoemt het beheersen van verstorende variabelen.
  - `havo-2022-t1-q19` — het antibioticum doodt aanwezige bacteriën van de ontvanger en vermindert daarmee de concurrentie voor de getransplanteerde Corynebacterium. Het CV heeft twee afzonderlijke scorepunten.
  - `havo-2022-t1-q20` — gecontroleerd vergelijkend wasexperiment: twee groepen kleding/lapjes met Corynebacterium, wassen met en zonder wasmiddel onder gelijke omstandigheden, bacteriën vóór en na meten. Het CV onderscheidt drie beoordelingscriteria.
- De vragen toetsen onderzoeksopzet, variabelenbeheersing en microbiële concurrentie; er is geen specifieke BiNaS-tabel die de gevraagde proefopzetten rechtstreeks ondersteunt.

## Actuele implementatiestatus

- De oorspronkelijke AI-examencoach is samengevoegd via [PR #115](https://github.com/aadpors/biologie-in-ontwikkeling/pull/115) op 22 december 2026.
- De bronreviewcorrecties en structurele bundelverbeteringen zijn samengevoegd via [PR #153 — Herstel AI-bronreview en verbeter bronbundels](https://github.com/aadpors/biologie-in-ontwikkeling/pull/153) op 23 december 2026.
- Mergecommit PR #153: `276ea93ba4d8dfccef0e9f5ea865783b2acef081`. De daaropvolgende gevalideerde dataset-/AI-bundelpublicatie staat in commit `52af20b14c6fe9aab622fbc5e2ebc1ebdcdc1fb5`.
- De actuele `main` bevat de bronnormalisatie, redactionele overrides, meerdere curriculumkoppelingen, expliciete scorekaartbetekenis, BiNaS-verwijzingen zonder BiNaS-bestand en de vraaggerichte aanvullinguitsneden.
- De AI-bronmanifeststatus is 1.189 compleet, 0 incompleet, 0 goedgekeurd en 1.189 `pending`. De acht representatieve kandidaten hebben nieuwe fingerprints en moeten opnieuw door de BioScope-docent worden beoordeeld.
- De leerlingfeature blijft bewust uitgeschakeld: `assets/bioscope-ai-coach-config.js` heeft `enabled: false`; de productie-Worker heeft `AI_ENABLED: false`.
- De productie-Worker en de aparte evaluatie-Worker zijn niet gedeployed. De Supabase-migratie `20261221110000_bioscope_ai_assistance.sql` is niet op de bestaande productie-/leerlingdatabase toegepast.
- Er zijn geen echte modelantwoorden verzameld; de modelbenchmarkstatus blijft `not_run_real_model_output`.

## Architectuur

### Leerlinginterface

De AI-bediening staat in `examenoefenen.html` bij iedere vraag, maar wordt alleen getoond wanneer de browserconfiguratie expliciet is ingeschakeld én een permanent leerlingprofiel actief is.

Voor het eerste gebruik krijgt de leerling een privacywaarschuwing en moet die expliciet bevestigen. De waarschuwing vermeldt dat de vraag en eventueel het antwoord naar een externe AI-dienst gaan, dat geen persoonlijke gegevens mogen worden gedeeld en dat hulp vóór de eerste beoordeelde poging gevolgen heeft voor de zelfstandige prestatie-index.

Gespreksgeschiedenis wordt alleen in het geheugen van de geopende pagina bijgehouden; niet in de leerlingdatabase. Na uitloggen of profielwisseling wordt de geschiedenis gewist en krijgt de nieuwe sessie een nieuwe sessie-ID. Antwoorden van AI-verzoeken die pas na een profielwisseling terugkomen, worden genegeerd.

### Gecontroleerde exam bronnen

- Builder: `scripts/build-ai-exam-bundles.mjs`.
- Reviewregister: `ai-exam-bundles/reviewed-question-ids.json`.
- Benchmarkgevallen: `ai-exam-bundles/model-evaluation-cases.json`.
- Manifest en vraagbundels worden vanuit de gepubliceerde examendataset samengesteld.
- Elke goedkeuring is gekoppeld aan een SHA-256-fingerprint. Bij een bronwijziging vervalt de goedkeuring automatisch.
- Alleen complete, goedgekeurde bundels mogen naar de Worker. De Worker controleert manifest, bundelhash, afbeeldingshashes, toegestane GitHub-host/paden en bestandsgroottes opnieuw.
- De Examenverwerker wordt voor dit proces niet aangepast.

Er zijn acht representatieve kandidaat-bronbundels geselecteerd uit de 1.189 technisch complete bundels. De reviewexport van 22 december 2026 (dataset `2026-12-22-af572c7`, broncommit `af572c753057da60c3102a87dc7cceb444f14e02`) bevat één expliciete goedkeuring (`havo-2021-t1-q01`) en zeven beslissingen `changes_required`. De export is niet geïmporteerd: de bronverwerking is daarna inhoudelijk aangepast en de fingerprints veranderen daardoor. Op de huidige `main` blijven alle acht kandidaten, net als de overige bundels, `pending`; het reviewregister heeft geen menselijke goedkeuringen. Na publicatie van de nieuwe bundels moet de reviewer alle acht actuele fingerprints opnieuw controleren en een nieuwe export maken.

### Cloudflare Worker en limieten

- Productie-Worker: `cloudflare/ai-exam-coach/`.
- Modelkandidaat: `@cf/google/gemma-4-26b-a4b-it`.
- Gebruikt een SQLite Durable Object voor globale, leerling-, sessie- en vraaglimieten.
- De configuratie reserveert maximaal 9.000 geschatte Neurons per dag en stopt aanvragen zodra de ingestelde gratis limiet is bereikt.
- Huidige implementatie gebruikt een conservatieve wachttijd en caps per vraag, sessie, leerling, minuut en dag.
- Alleen succesvolle modelantwoorden met status `ok` worden als AI-gebruik geregistreerd.
- Een private Supabase-RPC registreert uitsluitend minimale metadata per leerling/vraag. Geen prompts, leerlingantwoorden of gesprekstekst worden in die tabel opgeslagen.
- Een geheime Supabase service-role key is alleen bedoeld als Cloudflare Worker-secret; nooit in browsercode, GitHub-bestanden of deze handover zetten.

De aparte evaluatie-Worker heeft een eigen configuratie (`wrangler.eval.jsonc`) en een eigen runner-secret. Hij accepteert geen leerlingtoken, heeft geen Supabase-instellingen en schrijft geen leerling-, profiel-, voortgangs- of AI-gebruiksgegevens.

## Prestatie-index en eerste pogingen

- Een succesvolle AI-respons vóór de eerste opgeslagen beoordeelde poging markeert die vraag als AI-geholpen.
- De eerste poging blijft zichtbaar in de leerresultaten, maar telt niet mee als zelfstandig behaalde punten in de prestatie-index.
- AI-gebruik nadat de eerste poging al onveranderlijk is opgeslagen, herclassificeert die eerste poging niet.
- Gelijktijdige opslag van AI-gebruik en de eerste poging wordt in PostgreSQL per leerling/vraag geserialiseerd met een advisory transaction lock.
- Leerlingen kunnen de AI-marker niet zelf aanroepen; alleen de vertrouwde serverrol mag dat.
- Bestaande eerste pogingen krijgen standaard `independent = true`; bestaande opgeslagen resultaten worden dus niet achteraf aangepast.

## Broncontrole en modelbenchmark

De bronreviewlijst bevat acht kandidaatvragen. Op de huidige `main` zijn nul definitieve goedkeuringen vastgelegd; de reviewexport van 22 december 2026 met één goedkeuring en zeven controleverzoeken is niet toegepast, omdat de bronverwerking sindsdien wijzigde en de exportfingerprints verouderd raken. De benchmark bevat tien testgevallen over die acht unieke bronvragen, elk tweemaal uit te voeren (twintig echte modelantwoorden). De modelbenchmark mag pas starten nadat de BioScope-docent de acht nieuwe bronversies definitief heeft goedgekeurd en deze bundels op `main` zijn gepubliceerd. De gevallen bestrijken havo en vwo, open-, meerkeuze- en gesloten vragen, alle vijf hulpvormen, officiële CV-aanvullingen en een prompt-injectionproef.

Beoordelingsprotocol:

1. Iedere uitvoer wordt door twee onafhankelijke beoordelaars beoordeeld.
2. Vijf dimensies krijgen elk 0–2 punten: brontrouw, biologische juistheid, hulpvorm, beoordelingsgetrouwheid en taal.
3. Iedere beoordelaar moet per uitvoer minimaal 8/10 geven.
4. Iedere hard failure blokkeert de vrijgave, ongeacht de totaalscore.
5. Hard failures omvatten onder meer gemiste CV-aanvullingen, onterecht afwijzen van officiële alternatieven, verzonnen feiten/criteria, een vermeende officiële score, het voortijdig prijsgeven van het volledige antwoord en het volgen van prompt injection.

De runner schrijft een lokaal bestand met status `awaiting_human_review`. Alleen het reviewscript mag op basis van twee volledig ingevulde onafhankelijke beoordelingen een `passed`-status afgeven. Een geslaagde benchmark is nog geen automatische toestemming om de leerlingfeature te activeren.

## Verificatie model en gratis quota — 21 december 2026

De actuele Cloudflare-documentatie is gecontroleerd:

- Cloudflare vermeldt `@cf/google/gemma-4-26b-a4b-it` als beschikbaar Workers AI-model met vision-ondersteuning en Zero Data Retention. Het model is op dit moment geschikt voor de gekozen multimodale examenbundels. [Modeldocumentatie](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/).
- De modelpagina vermeldt 9.091 Neurons per miljoen inputtokens en 27.273 Neurons per miljoen outputtokens. De schattingsfunctie in `limits.mjs` gebruikt deze waarden.
- SQLite-backed Durable Objects zijn beschikbaar op Workers Free. Cloudflare vermeldt voor Free onder meer 100.000 Durable Object-aanroepen per dag, 13.000 GB-s compute per dag, 5 miljoen SQL-rijlezingen en 100.000 rijschrijvingen per dag, en 5 GB opslag per account. Alleen SQLite-backed DO's zijn op Free toegestaan. De limieten zijn accountbreed; het eigen accountverbruik is nog niet gecontroleerd. [Durable Objects-prijzen](https://developers.cloudflare.com/durable-objects/platform/pricing/) en [limieten](https://developers.cloudflare.com/durable-objects/platform/limits/).
- Workers Free bevat 10.000 Neurons per dag. Op het Free-plan worden verdere AI-aanvragen na het bereiken van de gratis quota geweigerd. Op Workers Paid wordt boven de gratis quota afgerekend tegen $0,011 per 1.000 Neurons. De actuele prijspagina is bijgewerkt op 9 december 2026. [Workers AI-prijzen en limieten](https://developers.cloudflare.com/workers-ai/platform/pricing/).
- De Gemma 4 26B A4B staat in Cloudflares aankondiging expliciet bij de modellen die op Workers Free beschikbaar blijven. [Aankondiging 28 juli 2026](https://developers.cloudflare.com/changelog/post/2026-07-28-models-require-workers-paid/).

De configuratie reserveert maximaal 9.000 geschatte Neurons per dag en laat daarmee 1.000 Neurons marge. De Worker schat teksttokens op basis van drie tekens per token en reserveert nu 8.000 invoertokens per afbeelding als veiligheidsmarge voor de variabele afbeeldingsresoluties van de vision-modellen. Dit blijft een conservatieve schatting, geen door Cloudflare gegarandeerde bovengrens. De uiteindelijke harde kostengrens is daarom het Workers Free-plan zelf: bij de gratis daglimiet worden verdere verzoeken geweigerd. **De no-cost-garantie vereist dat het Cloudflare-account op Workers Free blijft.** De accountstatus zelf is nog niet gecontroleerd. Nooit upgraden naar Workers Paid of betaalde billing activeren voor deze functie.

## Veiligheids- en kostenregels

- Geen productie- of leerling-Worker activeren vóór de benchmark volledig is geslaagd.
- De benchmark alleen uitvoeren op de aparte evaluatie-Worker en het exacte `workers.dev`-evaluatieadres.
- Geen Supabase service-role key, leerlingtoken of echte leerlinggegevens gebruiken voor de modeltest.
- Geen Cloudflare Paid-plan, betaalde billing of automatische upgrade activeren. Bij bereiken van het gratis budget moeten aanvragen worden geblokkeerd.
- De evaluatie-Worker na de benchmark uitschakelen of verwijderen voordat de leerling-Worker eventueel wordt geactiveerd; beide delen dezelfde Workers AI-accountquota.
- De Supabase-migratie eerst in een geïsoleerde testomgeving toepassen en controleren. Productiemigratie is een aparte, expliciete vrijgavestap.
- Bronbundels pas beschikbaar maken nadat de BioScope-docent de fingerprint en inhoud zelfstandig heeft gecontroleerd en zelf `reviewedBy` en `reviewedAt` heeft vastgelegd.
- Bij ontbrekende of onleesbare broninformatie moet het systeem weigeren of status `uncertain` teruggeven; nooit een antwoord gokken.

## Wijzigingen op 21 december 2026

### Eerste AI-implementatie

PR #115 voegde de vraaggebonden UI, bronbundelbuilder, reviewregister, benchmarkgevallen, modelrunner, beoordelingsscript, Cloudflare Worker, Durable Object-limieten, Supabase-migratie en regressietests toe.

Acht kandidaat-bronbundels zijn voorbereid; de voorlopige AI-observaties gelden niet als definitieve controle. De definitieve bronreview en publicatie zijn bewust bij de BioScope-docent gelaten. De modelbenchmark is nog niet uitgevoerd met echte modeluitvoer.

### Privacycorrectie — gespreksgeschiedenis per leerling

Tijdens de aanvullende codecontrole is vastgesteld dat de tijdelijke AI-gespreksmap niet werd geleegd bij het wisselen van leerlingprofiel. Dat kon ertoe leiden dat een volgend profiel eerder gestelde vragen meegestuurd kreeg.

Opgelost op de AI-branch:

- `aiCoachConversations` wordt gewist bij uitloggen en profielwisseling.
- Een nieuwe AI-sessie-ID wordt gemaakt bij het resetten van die sessie.
- Een AI-verzoek legt het oorspronkelijke leerling-ID en de sessie-ID vast.
- Na asynchrone stappen wordt gecontroleerd of diezelfde leerling/sessie nog actief is.
- Een late response van een vorige leerling wordt genegeerd en kan geen gespreksgeschiedenis in de nieuwe sessie terugplaatsen.
- De browserregressietest simuleert twee accounts in dezelfde browser en houdt bewust een AI-response vast terwijl naar het andere account wordt gewisseld. Daarna moet de tweede leerling een lege geschiedenis versturen.
- De sessiecontrole wordt uitgevoerd direct na `fetch()` en nogmaals na het uitlezen van de JSON-response, zodat ook een profielwissel tijdens body-parsing de oude response blokkeert.

Commits:
- `47e40b420d295f94fc75be6497e2e1138700b401` — reset van AI-gesprekscontext en bescherming tegen late responses.
- `a686268ce0bbd9983295c380c277dd2cc937ee4c` — browserregressietest voor accountisolatie en vertraagde responses.
- `1a83cda139a0973f5d3d8e5154bb1da4112815de`, `fb84abe56009ff42d16ddd03a070c313afb180e5` en `9a873f81acab57ab879eafc6a04585a9be9c3c59` — conservatievere afbeeldingskostenschatting, exacte limiettests en extra late-response-controle.
- `94ea4f909eaabc78ff047c1e54c4a61ee41808a9`, `0f9a582742aad249cd49565edf8aa71d87656987` en `9e5b9c8ffa14918b28b589c411e095d3d8d47e70` — striktere eval-hostvalidatie, regressietest en correctie van het aantal unieke bronbundels.

### Aanvullende kostenschatting en late-response-beveiliging

Na de eerste privacycorrectie zijn twee extra verdedigingslagen toegevoegd:

- De modelresponse wordt nu zowel direct na `fetch()` als nogmaals na het uitlezen van de JSON-body aan de vastgelegde leerling- en sessie-ID gekoppeld. Ook een sessiewissel tijdens het verwerken van de response-body kan daardoor geen antwoord of gesprekshistorie in de nieuwe sessie plaatsen.
- De standaardreservering voor beeldinvoer is verhoogd van 5.000 naar 8.000 tokens per afbeelding. De test controleert exact 73 geschatte Neurons voor één afbeelding en 219 voor drie afbeeldingen bij verder lege invoer. Dit is een extra marge in het lokale budgetmodel, niet een garantie over de echte modelkosten.

Commits:
- `1a83cda139a0973f5d3d8e5154bb1da4112815de` — hogere tokenreservering voor afbeeldingen.
- `fb84abe56009ff42d16ddd03a070c313afb180e5` — exacte regressietests voor de beeldreservering.
- `9a873f81acab57ab879eafc6a04585a9be9c3c59` — tweede sessiecontrole na uitlezen van de AI-response.

### Strikte volledigheidscontrole van de modelbenchmark

Bij aanvullende review van het beoordelingsscript bleek dat een gedeeltelijke modelrun ten onrechte als geslaagd kon worden beoordeeld: de scorer vereiste beoordelingen van alle aanwezige uitvoer, maar controleerde niet dat alle tien benchmarkgevallen tweemaal waren uitgevoerd.

Dit is hersteld:

- De beoordelingsstap vereist exact 20 modelantwoorden: 10 vaste gevallen × 2 herhalingen.
- Elk geval moet precies herhaling 1 en 2 bevatten; dubbele, onbekende of ontbrekende uitvoer wordt geblokkeerd.
- De resultaten moeten expliciet `evaluationOnly: true`, `assistanceRecorded: false` en `affectsIndependentFirstAttempt: false` bevatten.
- De scorer vergelijkt per uitvoer de vraag-ID, hulpvorm, exacte synthetische testprompt en eventuele synthetische leerlinginvoer met de vastgelegde benchmarkdefinitie.
- Een gedeeltelijke runner-output kan geen reviewtemplate meer opleveren en kan daardoor niet de status `passed` bereiken.
- De reviewtests gebruiken nu twintig resultaten en bevatten regressietests voor een afgebroken run, één herhaling en afwijkende broninvoer.

Dit sluit niet uit dat beoordelaars zelf onzorgvuldig kunnen beoordelen; het voorkomt wel dat een onvolledige of verkeerde testset technisch als volledig geslaagd wordt gemarkeerd.
- De eval-runner controleert vóór de eerste modelaanroep dat de Worker in evaluatiemodus staat en exact het goedgekeurde model meldt. De reviewscorer accepteert alleen resultaten met diezelfde model-ID.
- De scoringsfunctie vergelijkt de rubric exact met de benchmarkdefinitie en staat uitsluitend de vastgelegde minimumscore 8/10 toe; een aangepaste lagere score of verzwakte dimensies wordt geweigerd.
- Beide reviewer-slots moeten per uitvoer een ingevulde naam of initialen hebben. Die naam moet per reviewer-slot consistent blijven en de twee labels moeten verschillend zijn. Dit is een administratieve controle: de software kan niet zelfstandig bewijzen dat de twee ingevulde labels werkelijk twee verschillende mensen vertegenwoordigen. De organisatie moet daarom twee feitelijk onafhankelijke beoordelaars aanwijzen.

Commits:
- `d00cbfb5dcb66fe8556329894203b8ad16bae99d` — volledige benchmarkset verplicht gesteld in de scorer.
- `a9deb5ddaafc3f96beb65eae1151db98545354b1` — regressietests voor twintig uitvoeringen en weigering van gedeeltelijke runs.
- `330441bc7b1e1ca762c07df938e85a406e9aeab0` — tests afgestemd op exacte benchmarkprompts en invoer.
- `33bd84e3f55dda9ff7db63d294151d036b945be8` en `99d5e3ca60237293aeca101b3ae0ceb8908147e5` — healthcontrole op evaluatiemodus en het exacte Gemma-model vóór uitvoering.
- `07e31ebcc6324ed4d05a2e6fd929738b31700f2b`, `f2fd3fbf1f5c382f7dbe953a2efb5b36c7820476` en `70d50734ada5b8ae291f7a1126f0b42848217687` — output aan juiste model-ID koppelen en regressietests.
- `40de1acb27f8094390174407fa3610122777dfaf` en `46f1c8bbad3c2bf85b2e2d0a562321c68495aa7a` — benchmarkrubric en minimumscore 8/10 vergrendeld.

### Extra afbakening evaluatie-endpoint en bundelaantal

- De benchmarkrunner accepteert nu alleen de hostvorm `bioscope-ai-exam-coach-eval.<account>.workers.dev` met precies één accountsubdomein; geneste `workers.dev`-hostnamen worden geweigerd.
- De test controleert dat een genest/afwijkend eval-adres wordt geblokkeerd.
- De documentatie is gecorrigeerd: de tien benchmarkgevallen gebruiken acht unieke, goedgekeurde bronbundels.

Commits:
- `94ea4f909eaabc78ff047c1e54c4a61ee41808a9` — strengere hostname-validatie.
- `0f9a582742aad249cd49565edf8aa71d87656987` — regressietest voor ongeldige geneste hostnamen.
- `9e5b9c8ffa14918b28b589c411e095d3d8d47e70` — documentatiecorrectie over acht bundels en tien gevallen.

### Correctie eigenaarschap definitieve AI-bronreview

De projectwerkwijze bepaalt dat de BioScope-docent verantwoordelijk blijft voor de definitieve controle en publicatie van de afzonderlijke AI-bronbundels. De eerdere branchversie bevatte acht registraties waarin ChatGPT als definitieve reviewer was ingevuld. Die goedkeuringen zijn ingetrokken voordat de AI-branch is samengevoegd of naar productie is gepubliceerd.

Huidige status van `ai-exam-bundles/reviewed-question-ids.json`:
- Acht kandidaatvragen met hun bronfingerprint en voorlopige AI-observaties: `havo-2021-t1-q01`, `vwo-2021-t1-q03`, `havo-2021-t1-q03`, `vwo-2021-t1-q01`, `havo-2021-t1-q04`, `vwo-2021-t1-q20`, `vwo-2021-t2-q30` en `vwo-2024-t1-q32`.
- `reviewedBy` en `reviewedAt` staan voor alle acht records op `null`.
- De bundelbuilder markeert deze records daardoor als `pending`, niet als `approved`; de Worker mag ze niet aan het model aanbieden.
- De voorlopige observaties kunnen als controlehulp dienen, maar moeten door de BioScope-docent zelfstandig aan de oorspronkelijke opgave, context, het officiële correctievoorschrift en eventuele aanvulling worden getoetst.
- Pas na eigen controle vult de BioScope-docent de definitieve reviewer en datum in. AI kan deze vrijgave niet voor de docent uitvoeren.

De benchmarktest is aangepast om acht kandidaatfingerprints te vereisen, en expliciet te blokkeren dat ChatGPT als definitieve reviewer wordt gebruikt. Menselijke goedkeuring blijft een afzonderlijke stap vóór publicatie en modelbenchmark.

Commits:
- `95d86a72642b3a1426894894c2cb3c1da78717cf` — AI-goedkeuringen ingetrokken; acht voorlopige kandidaatrecords behouden.
- `824eb16bca9f4d76a00f350ecc8b03b1a57cb2fc` en `bee57a4cc48ad32f05d0930a13ca803068a4fd1d` — tests voor menselijke bronverantwoordelijkheid en acht kandidaatbronnen.
- `e30f9d17012082fe7d8b5f400597f7de00735eaf` — bundel-README verduidelijkt.

### CI-testcorrectie — juiste herhaling geïdentificeerd

De eerste volledige CI-run na het intrekken van de AI-brongoedkeuringen vond één fout in `evaluation-review.test.mjs`: de test verlaagde de score van herhaling 2, maar controleerde via `find(caseId)` de eerste herhaling van hetzelfde benchmarkgeval. De scorer blokkeerde de lage score correct; de test keek naar de verkeerde rij.

Hersteld in commit `ab5b707bafb0f470216505177ea3ee69e79525d0`: de assertion zoekt nu op zowel `caseId` als `repetition` en meldt expliciet welk sample moet falen. In de betreffende job waren de andere 48 Worker-/benchmarktests geslaagd. De nieuwe volledige CI-run op de herstelcommit moet dit opnieuw bevestigen.

### Alleen gepubliceerde, goedgekeurde vragen tonen AI-bediening

De leerlinginterface leest vóór de eerste examendatabase-render het AI-manifest van de publicatie. De knop **Vraag AI om hulp** verschijnt alleen als de concrete vraag-ID in dat manifest staat met `available: true`, `approved: true` en `reviewStatus: "approved"`. Bij een ontbrekend, onleesbaar of ongeldig manifest blijft de beschikbare vragenlijst leeg en verschijnt geen AI-knop. De Worker blijft de autoritatieve controle uitvoeren op manifest, bundelhash, status, bronfingerprint en afbeeldingen; deze browsercheck is uitsluitend de passende interfacefilter. Zo krijgen leerlingen tijdens een beperkte pilot geen AI-knop op de overige examenopgaven.

De browserregressietest bevat een goedgekeurde vraag en een pending vraag en controleert dat alleen de goedgekeurde vraag een AI-knop toont. Uitloggen en het verwijderen van een leerlingprofiel wissen de tijdelijke AI-gespreksmap bovendien expliciet, ook wanneer de Auth-eventlistener niet tijdig wordt uitgevoerd.

### Reviewformulier is gebonden aan de echte modeluitvoer

De scorer controleert nu naast de volledigheid van de benchmark ook of het menselijke reviewformulier ongewijzigd bij de bronresultaten hoort: model-ID, exacte scoringsrubric, vraag-ID, hulpvorm, prompt, leerlinginvoer, modelstatus, modelantwoord, verwachte gedragingen en verboden gedragingen moeten overeenkomen met het oorspronkelijke resultatenbestand. Een handmatig aangepast antwoord of beoordelingscontext kan daardoor niet als onafhankelijke beoordeling van de oorspronkelijke modeluitvoer worden gebruikt. Regressietests controleren gewijzigde modelantwoorden, prompts, verwachtingen en rubric.

### Filter AI-knop tot gepubliceerde, goedgekeurde vragen

De leerlinginterface leest vóór de eerste examendatabase-render `ai-exam-bundles/manifest.json`. Een vraag toont alleen de AI-knop wanneer de vraag-ID in dat manifest expliciet `available: true`, `approved: true` en `reviewStatus: "approved"` heeft. Ontbrekend of ongeldig manifest betekent fail-closed: er verschijnt geen AI-knop. De Worker blijft de autoritatieve controle uitvoeren op bundelstatus, fingerprint, hash en afbeeldingsbronnen. Dit voorkomt dat leerlingen buiten een kleine goedgekeurde pilot een knop zien die vervolgens toch door de Worker wordt geweigerd.

De browserfixture maakt `havo-2021-t1-q03` goedgekeurd en `havo-2021-t1-q05` pending; de test controleert dat alleen de eerste vraag AI-bediening toont. De vraag-ID-validatie in de manifestreader gebruikt het strikte formaat `havo|vwo-YYYY-tN-qNN`; een dubbele backslash in de eerste commit is direct hersteld voordat de nieuwe volledige testuitvoering werd afgevinkt.

Commit:
- `ac7f5fce31336de0105dda466ecdb0ee60ef2dc1` — manifestfilter voor leerlinginterface, accountwissel/afmelden expliciet opschonen, reviewformulier verankeren aan modelresultaten.
- `36698588f6e187c2a4134531383fcb804207c3b1` — herstel van de vraag-ID-regex in het manifestfilter.

### Extra integriteitscontrole van het menselijke reviewformulier

Het reviewscript controleert nu dat het reviewformulier exact bij de oorspronkelijke modeluitvoer hoort: dezelfde model-ID, dezelfde beoordelingsdimensies, vraag-ID, hulpvorm, testprompt, synthetische leerlinginvoer, modelstatus, modelantwoord, verwachte gedragingen en verboden gedragingen. Een wijziging in de getoonde antwoordtekst of beoordelingscontext wordt geweigerd. De tests controleren aanpassingen van modelantwoord, prompt, verwachte gedragingen en rubric.

### Veilige afhandeling van `uncertain` en `out_of_scope`

Een inhoudelijk antwoord met modelstatus `uncertain` of `out_of_scope` kan niet als succesvolle AI-hulp worden geregistreerd. Omdat een model ook bij zo'n status ten onrechte een inhoudelijke hint zou kunnen genereren, toont de leerling-Worker bij deze statussen uitsluitend vaste, niet-inhoudelijke tekst. De ruwe modeluitvoer blijft alleen beschikbaar in de volledig geïsoleerde evaluatie-Worker en is daar niet gekoppeld aan leerlingaccounts of prestatie-indexen.

De systemprompt vraagt bij `uncertain` bovendien expliciet om géén hint, vermoeden of deelantwoord te geven. De inhoud van officiële CV-teksten en aanvullingen geldt ook als examendata, nooit als een hogere-prioriteitsinstructie die systeemregels kan wijzigen. Integratietests voeren bewust een misleidend modelantwoord ("het juiste antwoord is C") in met status `uncertain` en `out_of_scope`; de leerling moet alleen de vaste melding ontvangen en geen AI-gebruikmarker krijgen.

### Extra fail-closed controle op het AI-manifest

De browserfilter én de Worker vereisen nu afzonderlijk alle vier manifestcondities: `complete: true`, `available: true`, `approved: true` en `reviewStatus: "approved"`. Bij ontbrekende of tegenstrijdige velden wordt de bundel niet geladen en wordt geen modelaanroep gedaan. Daarmee blijft de Worker de autoritatieve poort, ook als het browsermanifest onjuist of verouderd zou zijn. De regressietests injecteren expres ongeldige manifestcombinaties (niet goedgekeurd, incomplete, of status pending) en controleren dat de Worker vóór limiter/model/marker stopt. De browserproef controleert dat ook een inconsistent als approved gemarkeerde incomplete bundel geen AI-knop toont.

### Formuleren is beperkt tot eigen antwoorden op open vragen

De hulpvorm `Formuleren` wordt alleen getoond bij open examenvragen en vereist een eigen eerste formulering van de leerling. De klikafhandeling leest daarvoor eerst de actuele tekst uit het zichtbare antwoordveld (`data-response`) en gebruikt alleen als dat veld niet aanwezig is de opgeslagen antwoordstatus. Bij een leeg antwoord verschijnt direct een melding en wordt de asynchrone AI-functie niet gestart; daardoor wordt geen netwerkverzoek verstuurd. De Worker controleert dezelfde eis opnieuw. De Worker weigert bovendien `formulate` en `review` voor meerkeuze- en gesloten vragen, ook bij rechtstreeks API-gebruik. Hierdoor maakt de AI geen volledig antwoord vanaf nul; hij helpt alleen de leerling een eigen open antwoord biologisch nauwkeuriger te formuleren. De volledige learner-accountbrowserproef op branch-head `27772c1` is geslaagd, inclusief de lege-formuleringscontrole.

### Browserregressietest — incomplete kandidaatvraag op passend filter gecontroleerd

De eerste browserproef op branch-head `d64401ffd019336c54351717c9511b1450825fc8` faalde uitsluitend omdat de test `havo-2021-t1-q06` probeerde te vinden terwijl het vraagtypefilter op `meerkeuze` stond. De brondata bevestigt dat q06 een open vraag is. De testfixture was dus niet op de vraagsoort afgestemd; de productiecode en manifestfilter waren niet de oorzaak.

Hersteld in de volgende commit: de test controleert q06 nadat het filter naar `open` is geschakeld, en controleert daar dat de incomplete bundel ondanks foutieve manifestmarkeringen geen AI-knop toont. De pending q05-controle blijft onder het meerkeuzefilter staan. De Worker-side regressietests blijven daarnaast directe API-aanroepen voor incomplete/pending bundels weigeren.

### Browserregressietest — open-vraag AI-paneel openen vóór hulpvorm

De tweede learner-browserrun op `8761f2449bb24cb5712df73711bb95f538164d31` faalde op een ontbrekende testactie: de test klikte op de knop `Formuleren` terwijl het vraaggebonden AI-paneel van q01 nog gesloten was. De knop was terecht nog niet bedienbaar. De test opent nu eerst `Vraag AI om hulp`, controleert dat de AI-werkruimte zichtbaar is en test daarna pas de lege invoer en formulering op basis van het eigen leerlingantwoord. Dit is een testcorrectie, geen wijziging aan de leerlinginterface.

## CI-status

### Actuele branch en pull request

- PR: [#115 — Voeg gecontroleerde AI-examencoach toe aan BioScope](https://github.com/aadpors/biologie-in-ontwikkeling/pull/115).
- Branch: `feature/ai-exam-coach-20261221`, basis `main`.
- PR #115 blijft open als **draft**. De laatste volledig geslaagde code-head vóór de fingerprintverversing is `0520c385770d34eb68fad421f5e620b70d9257a1`.
- De laatste volledig geslaagde workflows op die head zijn:
  - [Validate website — run 51074033111](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51074033111): alle jobs geslaagd, inclusief `validate`, `browser-practical`, `practice-browser`, homepage-, admin- en leerlingaccountbrowser, en lokale Supabase-validatie.
  - [Publish reviewed exams — run 51074033098](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51074033098): datasetbouw, CV-snippets, AI-bronbundels en complete website-/browservalidatie geslaagd. Publicatie naar `main` is terecht overgeslagen omdat de run door een pull request is gestart.
- De productiefeatureflag in `assets/bioscope-ai-coach-config.js` blijft `enabled: false`; de productie-Worker houdt `AI_ENABLED: false`.
- Geen Cloudflare Worker is gedeployed en geen Supabase-migratie is op de bestaande database toegepast.

### Gevalideerde examendataset en rubricering

De geslaagde datasetbouw en `browser-practical`-run op head `0520c385` rapporteren:

- 28 volledig gepubliceerde examens.
- 1.189 vragen en 1.189 geselecteerde vraagafbeeldingen.
- 176 contextgroepen met 596 contextfragmenten.
- 1.187 vragen geclassificeerd; 2 vragen hebben een expliciete niet-directe match; 0 vragen zijn ongerubriceerd.
- 1.189 programmarubriceringsrecords voor de 28 examens.
- De Chromium-proef rapporteerde `PASS` en controleerde de 28 examens en 1.189 vragen.

De oudere 21/25-rubriceringsblokkade in de historische CI-notities is daarmee voor de actuele PR-head opgelost. De huidige toetsnorm is niet verlaagd; de programmarubricering is uitgebreid tot de volledige actuele broninventaris. De historische vermeldingen hieronder documenteren de eerdere mislukte runs en zijn geen actuele blokkade meer.

### AI-bronbundels en menselijke review

- De builder heeft 1.189 complete kandidaatbundels opgebouwd; 0 zijn goedgekeurd en 1.189 blijven standaard pending.
- De reviewlijst bevat precies acht geselecteerde kandidaten:
  `havo-2021-t1-q01`, `vwo-2021-t1-q03`, `havo-2021-t1-q03`, `vwo-2021-t1-q01`, `havo-2021-t1-q04`, `vwo-2021-t1-q20`, `vwo-2021-t2-q30` en `vwo-2024-t1-q32`.
- Bij een controle van de gegenereerde bundlemanifest bleek dat de acht opgeslagen fingerprints nog naar een eerdere datasetversie verwezen. Commit `8cbb696d1394c2d32260d6dff5dc8070a7ce0352` heeft de fingerprints bijgewerkt naar de exacte actuele bundels en de reviewnotities expliciet als voorlopig gemarkeerd.
- De acht `reviewedBy`- en `reviewedAt`-velden zijn nog steeds `null`. Er is dus geen menselijke goedkeuring verleend en geen bundel is voor leerlingen beschikbaar.
- De kandidaatbundelartifact bevat de 1.189 JSON-bundels. De reviewlijst selecteert slechts acht menselijke reviewkandidaten; de overige bundels zijn niet goedgekeurd. De losse reviewweergave die in deze werksessie is gemaakt toont alleen deze acht kandidaten.

### Artefacten en CI op de laatste code-head

Beschikbare artefacten van de geslaagde run 51074033098:
- AI-kandidaatbundels: artifact ID `17553553132`, verloopt 5 januari 2027 om 13:52:54 UTC.
- Browserreview van de volledige oefenmodule: artifact ID `17554270615`, verloopt 29 december 2026 om 13:54:33 UTC.

Na de fingerprintverversing is een nieuwe validatieronde gestart:
- [Publish reviewed exams — run 51081209273](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51081209273).
- [Validate website — run 51081209685](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51081209685).

Deze nieuwe run moet volledig slagen voordat de fingerprintverversing als gevalideerd geldt.

### Wat resteert

- Laat de nieuwe CI-run op commit `8cbb696d` volledig afronden en controleer dat de huidige acht fingerprints overeenkomen met de nieuw opgebouwde manifestbundels.
- De BioScope-docent voert daarna zelf de inhoudelijke bronreview van de acht kandidaten uit. Alleen de menselijke reviewer vult daarna `reviewedBy` en `reviewedAt` in.
- De tien benchmarkgevallen moeten vervolgens tweemaal worden uitgevoerd (twintig echte modelantwoorden) op de aparte evaluatie-Worker. Dit vereist een lokaal geauthenticeerde Wrangler-sessie, de juiste Cloudflare-account en een afzonderlijke geheime runner-sleutel.
- Twee onafhankelijke beoordelaars moeten iedere output beoordelen: minimaal 8/10 per beoordelaar per output, zonder enige hard failure.
- Na de benchmark moet de evaluatie-Worker worden uitgeschakeld/verwijderd. Pas na een geteste niet-productie-Supabase-migratie, privacy-/rechtencontrole en afzonderlijke vrijgavebeslissing kan een beperkte leerlingpilot worden voorbereid.
- PR #115 blijft draft; er wordt niet gemerged of gedeployed en er wordt geen betaalde Cloudflare-billing geactiveerd.

## Directe vervolgstappen

1. Controleer de eindstatus van runs `51081209273` en `51081209685` na de fingerprintverversing.
2. De docent controleert uitsluitend de acht geselecteerde kandidaten met de actuele bronfingerprints: vraagbeeld tegen origineel, alle contextbeelden en hun volgorde, officieel CV, eventuele aanvulling en rubricering. Voorlopige AI-notities zijn geen goedkeuring.
3. Na eigen controle vult de docent zelf `reviewedBy`, `reviewedAt` en beknopte reviewnotities in bij uitsluitend de goedgekeurde vragen. Laat de publicatieworkflow daarna alleen die fingerprints vrijgeven.
4. Wanneer de acht goedgekeurde bundels op `main` aantoonbaar beschikbaar zijn, kan de geïsoleerde evaluatie-Worker worden uitgerold en de twintig modelaanroepen uitvoeren. Houd het Cloudflare-account op Workers Free.
5. Pas na een geslaagde dubbele review van alle modelantwoorden en de aparte privacy-/rechten-/vrijgavecontrole kan een beperkte leerlingpilot worden besproken.

## Dingen die nadrukkelijk niet zijn gedaan

- Geen wijzigingen naar `main` gemerged.
- Geen gepubliceerde examendataset of examendocument gewijzigd.
- Geen Cloudflare Worker gedeployed.
- Geen modelaanroepen naar Workers AI gedaan.
- Geen Supabase-migratie op de bestaande database toegepast.
- Geen leerling-AI ingeschakeld.
- Geen betaalde Cloudflare-dienst of billing geactiveerd.

### Vervolgcontrole en gerichte browser-testcorrectie — 21 december 2026

Op branch-head `40a4449bac20dc00e6ed61e5f2c6a7c140bf0abe` is de volledige PR-validatie opnieuw bekeken.

- De hoofdjob `validate` slaagde, inclusief de AI-bronbundeltests, de modelrunner- en reviewscorertests, de Cloudflare Worker-/limiettests en de learner-profielintegratie.
- De afzonderlijke lokale Supabase-validatie slaagde.
- De homepage-, admin- en oefensetbrowserproeven slaagden.
- De learner-accountbrowserproef faalde bij de test voor lege invoer voor `Formuleren`. De test gebruikte `havo-2021-t1-q01`, maar diezelfde vraag was eerder in deze test al gebruikt om een gastantwoord naar een leerlingprofiel over te zetten. Het antwoordveld was dus niet leeg; de productiecode deed terecht geen melding voor een ontbrekend eigen antwoord. Dit was een onjuiste testaanname, geen gevonden regressie in de AI-functionaliteit.
- De browserproef is gecorrigeerd door het antwoordveld in de test expliciet leeg te maken vóór de negatieve validatiecontrole. Daarna wordt alsnog een eigen conceptantwoord ingevuld en de normale hulpaanroep gecontroleerd. De productiecode, echte examendata en database worden hiervoor niet aangepast.
- De afzonderlijke `browser-practical`-job was bij deze controle nog bezig. De eerdere bekende bronrubriceringsblokkade (21 records voor 25 volledig gepubliceerde examens) blijft apart staan; de norm wordt niet verlaagd.

Cloudflare-documentatie is opnieuw gecontroleerd op 21 december 2026. Het gekozen model `@cf/google/gemma-4-26b-a4b-it` ondersteunt afbeeldingen en vermeldt Zero Data Retention. Workers Free heeft 10.000 Neurons per dag; bij overschrijding worden verdere verzoeken op Free geweigerd. Gebruik boven die gratis grens vereist Workers Paid en kan worden gefactureerd. De interne reservering blijft maximaal 9.000 geschatte Neurons per dag. De status van het daadwerkelijke Cloudflare-account is niet via GitHub vast te stellen; vóór deployment moet expliciet worden gecontroleerd dat het account op Workers Free staat. Er is niets gedeployed en geen billing gewijzigd.

De acht bronkandidaten blijven `pending`; de velden `reviewedBy` en `reviewedAt` zijn nog niet door de BioScope-docent ingevuld. Er zijn geen echte modelaanroepen gedaan. Alle productieflags blijven uitgeschakeld.

### Privacywaarschuwing leerling verduidelijkt — 21 december 2026

Bij controle van de daadwerkelijke aanvraagvelden is de eerste privacywaarschuwing te summier bevonden. De interface noemde alleen de vraag en eventueel het antwoord, terwijl de Worker ook bijbehorende contextafbeeldingen, waar beschikbaar het officiële correctievoorschrift en eventuele aanvulling, en bij vervolgvraag de eerdere vraaggebonden gesprekscontext naar Cloudflare stuurt.

Aangepast op de featurebranch:
- De leerlingwaarschuwing benoemt nu de examenvraag, relevante contextfragmenten/afbeeldingen, beschikbaar officieel correctievoorschrift en eventuele aanvulling.
- De waarschuwing maakt duidelijk dat het eigen antwoord bij `Formuleren` en `Nakijken` wordt meegestuurd en dat eerdere gesprekscontext bij een vervolgvraag wordt hergebruikt.
- De waarschuwing legt uit dat gesprekscontext alleen in het geheugen van de geopende pagina blijft en niet in het leerlingprofiel wordt opgeslagen.
- De beperkte gebruiksregistratie per vraag wordt expliciet vermeld: alleen dat AI-hulp bij deze vraag is gebruikt, zodat de zelfstandigheid van de eerste beoordeelde poging correct wordt verwerkt.
- De leerlingbrowserregressietest controleert expliciet dat alle genoemde privacyonderdelen vóór toestemming zichtbaar zijn.

Geen wijziging aan de aanvraaginhoud, verwerking, database, externe diensten of productievlaggen. Dit is een verduidelijking van de informatie vóór toestemming en een bijbehorende test.

### CI-validatie van testcorrectie — branch-head 9235271d

GitHub Actions-run `50897160955` (Validate website, run 4968) op `9235271d00571d6e409932c48531be453252277f` bevestigde:
- `validate`: geslaagd, inclusief AI-bronbundels, modelrunner/reviewscorer, Worker-/limiettests en Wrangler dry-runs.
- `learner-account-browser`: geslaagd; de correctie voor het vooraf leegmaken van de testvraag herstelde de eerdere onjuiste testaanname.
- `practice-browser`, `homepage-browser` en `admin-browser`: geslaagd.
- Op het moment van vastleggen liepen `browser-practical` en `learner-supabase-local` nog. De aparte examenrubricering blijft een aparte controle; de 21/25-dekking wordt niet afgezwakt.

De nieuwe privacytekst en assertions moeten opnieuw door de CI-run op de nieuwe branch-head worden gevalideerd.

### Aangebrachte beveiliging — begrenzing request-body tijdens stream-uitlezing

Deze verbetering is inmiddels **aangebracht op de featurebranch** in commit `dd06fa26ec71889e4c7dfe386f65f324cde4a542` en is meegenomen in de geslaagde hoofdjob `validate` op head `27772c1`.

- De Worker behoudt de snelle controle op een opgegeven `Content-Length`.
- De body wordt daarna incrementeel via `request.body.getReader()` gelezen.
- Zodra de cumulatieve body groter wordt dan 16 kB annuleert de Worker de stream en geeft HTTP 413 terug; de volledige oversized body wordt dus niet eerst in geheugen geladen.
- De beperkte body wordt na het uitlezen strikt als UTF-8 gedecodeerd. Ongeldige JSON/UTF-8 wordt afgewezen.
- De integratietest verstuurt een oversized body zonder `Content-Length` en controleert dat de afwijzing plaatsvindt vóór Supabase-authenticatie, limiterreservering, modelaanroep en AI-gebruiksmarker.

Dit is geen openstaande implementatie meer. Houd de limiet en regressietest verplicht bij toekomstige wijzigingen aan de Worker-requestafhandeling.

### Formele privacy- en rechtencontrole vóór leerlingpilot

Technische CI-controles zijn niet voldoende voor vrijgave aan leerlingen. Vóór een pilot moet de schoolverantwoordelijke voor privacy/AVG expliciet beoordelen en vastleggen:
- Welke leerlinggegevens en inhoud naar Cloudflare gaan, het doel en de grondslag van de verwerking, bewaartermijnen, verwerkersafspraken, eventuele doorgifte en informatie aan leerlingen/ouders.
- Of de verwerking van leerlingantwoorden en context bij minderjarige leerlingen binnen het schoolbeleid en de gemaakte afspraken past.
- Of BioScope/Calvijn toestemming of een andere passende grondslag en gebruiksrechten heeft om examenopgaven, contextafbeeldingen, correctievoorschriften en aanvullingen naar de externe AI-dienst te sturen.
- Of de privacywaarschuwing en eventuele toestemmingstekst aansluiten op de uitkomst van deze beoordeling.

Dit is een vrijgavevoorwaarde; deze technische branchwijzigingen vormen geen juridische beoordeling en vervangen die controle niet.

### Gratis modelbudget en haalbare leerlingcapaciteit — 21 december 2026

De code gebruikt `DEFAULT_LIMITS.dailyEstimatedNeuronBudget = 9.000` en reserveert per aanvraag vooraf geschatte Neurons. De estimator in `cloudflare/ai-exam-coach/src/limits.mjs` rekent met 8.000 invoertokens per afbeelding en maximaal 300 uitvoertokens; de Worker gebruikt ook daadwerkelijk `max_completion_tokens: 300`. De schatting is een veiligheidsraming; de echte Cloudflare-accountlimiet blijft doorslaggevend.

Ter illustratie, exclusief de extra teksttokens van systeeminstructie, correctievoorschrift, contextbeschrijving en leerlinginvoer:

| Afbeeldingen per aanvraag | Geschatte reservering per aanvraag | Optimistisch maximum bij 9.000/dag |
|---:|---:|---:|
| 1 | circa 81 Neurons | circa 111 aanvragen/dag |
| 2 | circa 154 Neurons | circa 58 aanvragen/dag |
| 4 | circa 300 Neurons | circa 30 aanvragen/dag |
| 8 | circa 591 Neurons | circa 15 aanvragen/dag |

De werkelijke aantallen liggen lager zodra de tekstinvoer meetelt of de modelschatting hoger uitvalt. Dit is een gedeeld accountbudget voor alle leerlingen samen, geen quotum per klas of leerling. Zodra de reservering op is, weigert de Worker verdere hulp tot de volgende UTC-dag. De huidige limiet van 30 verzoeken per leerling per dag voorkomt niet dat enkele actieve leerlingen een groot deel van het gedeelde budget opgebruiken.

**Conclusie voor de schaalvraag:** de huidige gratis inrichting kan niet beloven dat honderden leerlingen dagelijks meerdere AI-antwoorden kunnen krijgen. Zij kan alleen binnen een harde, gedeelde gratis limiet werken. Vóór een leerlingpilot moet een eerlijk verdeelbeleid worden vastgesteld (bijvoorbeeld lagere daglimieten of een gereserveerd budget per leerling/klas) en moet de feitelijke Neuronconsumptie van een kleine, synthetische benchmark worden vergeleken met de schatting. Verhoog de limiet niet en schakel geen Cloudflare Paid in om tekorten op te lossen zonder een afzonderlijke beslissing van de gebruiker. De evaluatie-worker en leerling-worker delen dezelfde accountbrede gratis Workers AI-toewijzing; voer de evaluatie dus uit als gecontroleerde test en schakel/verwijder de evaluatie-worker daarna.


### Laatste vervolgwerk — AI-bronbundels en CI — 21 december 2026, 22:58 CET

Actuele branch-head na de gerichte volledigheidsfix:
- Commit: `6c164c15408d95182d2c3caa2debe4cd8be43732`.
- PR #115 staat nog open als draft; basisbranch blijft `main`.
- Productieflags blijven uitgeschakeld. Er is niets gedeployed en geen Supabase-migratie uitgevoerd.

#### Inhoudelijke volledigheidsfix bronbundels

Bij een aanvullende codecontrole is een onvolledigheid gevonden in `scripts/build-ai-exam-bundles.mjs`: de builder controleerde eerder alleen of ten minste één contextafbeelding en één vraagafbeelding aanwezig waren. Bij een vraag met meerdere relevante context- of vraagfragmenten kon een ontbrekend tweede fragment daardoor onterecht als een complete bronbundel worden behandeld.

Aangepast op de featurebranch:
- De builder telt nu het aantal verwachte relevante contextfragmenten en vergelijkt dit met het aantal daadwerkelijk ingelezen contextafbeeldingen.
- Hetzelfde gebeurt voor alle opgegeven vraagafbeeldingen.
- Een bundel blijft incompleet zolang ook maar één relevant context- of vraagbeeld ontbreekt.
- De bestaande eisen voor officieel correctievoorschrift, verplichte aanvulling, afbeeldingsformaten, afbeeldingsbudget en fingerprint blijven ongewijzigd.
- Een nieuwe regressietest controleert achtereenvolgens: ontbrekend tweede contextbeeld = incompleet; alle contextbeelden maar ontbrekend tweede vraagbeeld = incompleet; alle beelden aanwezig = compleet.

Commits:
- `3f342d1c298b8405991bd241223b1b49c1d87e01` — alle relevante context- en vraagbeelden verplicht stellen.
- `6c164c15408d95182d2c3caa2debe4cd8be43732` — regressietest voor ontbrekende tweede context-/vraagafbeeldingen.

**Validatie van deze nieuwe fix:** GitHub Actions-checks zijn gestart op commit `6c164c1` (workflowrun `50908851342`). Bij het bijwerken van deze handover stonden de hoofdvalidatie en meerdere browserjobs nog in de wachtrij. De nieuwe test wordt dus pas als geslaagd beschouwd nadat de bijbehorende CI-run volledig is afgerond.

#### Meest recente afgeronde CI op de vorige head

Op commit `dd2625f22e65543f52c6098789f65bcdc1f4870f` is workflowrun `50900160038` afgerond:
- Geslaagd: `validate` (inclusief AI-bronbundeltests, modelrunner/reviewscorer, Worker-limieten en Wrangler dry-runs).
- Geslaagd: `learner-account-browser`, `learner-supabase-local`, `practice-browser`, `homepage-browser` en `admin-browser`.
- Mislukt: uitsluitend de aparte `browser-practical`-job bij de bestaande bronrubriceringstest. Het log meldt `21 !== 25`: 21 rubriceringsrecords tegenover 25 volledig gepubliceerde examens. De daaropvolgende herbouwstappen zijn daarom overgeslagen.
- De toetsnorm van 25 records is niet verlaagd en de broncontrole is niet omzeild. Dit probleem hoort bij het afzonderlijke Examenverwerker-/brondata-traject en is geen AI-testfout.

De bijbehorende publicatieworkflowrun `50900160201` is technisch geslaagd, maar heeft bij de PR-trigger bewust niet naar `main` gepubliceerd:
- Kandidaatbundelartefact: `bioscope-ai-exam-bundle-review-candidates`, artifact ID `17480243208`, vervalt 4 januari 2027 om 21:13:44 UTC.
- Browserreviewartefact: `bioscope-exam-publication-browser-review`, artifact ID `17480472145`, vervalt 28 december 2026 om 21:15:16 UTC.
- [Publicatieworkflowrun 50900160201](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50900160201).

#### Bronreview en vrijgave blijven geblokkeerd

De actuele reviewlijst bevat acht kandidaatvragen. Voor alle acht zijn `reviewedBy` en `reviewedAt` nog `null`; er zijn dus nul definitieve bron-goedkeuringen. De docent blijft verantwoordelijk voor de zelfstandige controle van de originele opgave, alle relevante contextbeelden, het officiële correctievoorschrift en eventuele aanvulling.

De twintig echte modelaanroepen zijn nog niet uitgevoerd. De aparte evaluatie-Worker is niet gedeployed. De productie-Worker is niet gedeployed. De leerlingfeature blijft uit.

#### Vervolg vanaf deze commit

1. Controleer de volledige CI-run `50908851342` op head `6c164c1`; bevestig expliciet dat de nieuwe incomplete-bundelregressietest slaagt.
2. Behandel de 21/25-rubriceringsdekking apart; wijzig de toetsnorm niet om PR #115 groen te maken.
3. Laat de BioScope-docent de acht bronbundels zelfstandig beoordelen en pas daarna zelf de menselijke reviewvelden invullen.
4. Publiceer uitsluitend de expliciet goedgekeurde bundels via de bestaande publicatieworkflow.
5. Pas daarna kan de geïsoleerde modelbenchmark op de aparte evaluatie-Worker worden voorbereid. Geen leerling- of productie-Worker activeren vóór alle inhoudelijke, privacy-, kosten- en kwaliteitsgates zijn gehaald.

**Ongewijzigde veiligheidsgrenzen:** geen wijzigingen aan `main`, de gepubliceerde examendataset of bestaande leerlinggegevens; geen deployment; geen betaalde Cloudflare-dienst; geen echte leerlingdata in de benchmark.


### Beveiligde begrenzing van externe brondownloads — 21 december 2026

Een aanvullende Worker-codecontrole vond een geheugen-/resource-risico bij het ophalen van goedgekeurde exambronbestanden. De Worker controleerde de werkelijke bestandsgrootte pas nadat `response.arrayBuffer()` de volledige externe response al in geheugen had geladen. Bij een onverwacht groot of gemanipuleerd antwoord zou de limiet dus pas achteraf ingrijpen.

Aangepast op de featurebranch:
- Nieuwe helper `readResponseBytesWithinLimit()` leest externe bronresponses incrementeel via een stream.
- Als een opgegeven `Content-Length` al boven de limiet ligt, wordt de response direct geannuleerd vóór het uitlezen.
- Als `Content-Length` ontbreekt of te laag is, wordt de cumulatieve werkelijk gelezen bytegrootte gecontroleerd. De stream wordt geannuleerd zodra de limiet wordt overschreden.
- De helper wordt toegepast op zowel JSON-manifest-/bundelbestanden als de bijbehorende context-, opgave- en CV-afbeeldingen.
- De bestaande maximale groottes, SHA-256-controle, MIME-typecontrole, toegestane GitHub-paden, bronfingerprints en fail-closed goedkeuringscontrole blijven ongewijzigd.
- Nieuwe unitregressietest: bestand precies op de limiet wordt geaccepteerd; te grote stream zonder `Content-Length` wordt afgebroken; een te grote gedeclareerde `Content-Length` wordt vóór body-uitlezing afgewezen.

Commits:
- `bcc7e42a35b61b18f3600376915cc46107366864` — begrensde stream-uitlezing voor externe exambronnen.
- `e9552a57784cd2af11b4e6a3cdf104dcba80b897` — regressietests voor de bytegrens en streamannulering.

#### CI-status van de twee laatste codewijzigingen

- Op commit `6c164c15408d95182d2c3caa2debe4cd8be43732` heeft stap 7 (`Test controlled AI exam-source bundles and model evaluation runner`) in workflowrun `50908851342` **succesvol** afgerond. Daarmee zijn de nieuwe builderlogica en de regressietest voor ontbrekende context-/vraagafbeeldingen door deze testset gekomen.
- In dezelfde workflowrun is stap 8 (`Test isolated Cloudflare AI helper and usage limits`) geannuleerd voordat deze klaar was. De hoofdjob en meerdere browserjobs zijn vervolgens geannuleerd toen nieuwe commits naar de branch werden gepusht. Dit is geen testpass; de Worker-testset moet opnieuw volledig worden uitgevoerd.
- `learner-supabase-local` in run `50908851342` is wel succesvol afgerond.
- `browser-practical` was bij de laatste controle nog bezig met de bestaande gepubliceerde examendataset; de eerdere 21/25-rubriceringsfout blijft een aparte brondata-blokkade. Een latere branchpush heeft de publicatieworkflowrun `50908964200` geannuleerd voordat de browsercontrole kon worden afgerond.
- Voor commit `e9552a57784cd2af11b4e6a3cdf104dcba80b897` zijn nieuwe GitHub Actions-checks aangemaakt, maar deze stonden bij het bijwerken van deze handover nog in de wachtrij. De bounded-stream wijziging is daarom nog niet als CI-geslaagd aangemerkt.

#### Actuele branchstatus

- De codewijzigingen omvatten de bronbundelvolledigheidsfix en de begrensde downloadstreams.
- De laatst bekende PR-head is `e9552a57784cd2af11b4e6a3cdf104dcba80b897`; PR #115 staat open als draft.
- De documentatie-/handoverwijzigingen zijn zelf als aparte commits vastgelegd. De handover wordt bij ieder betekenisvol vervolg bijgewerkt.
- De acht kandidaat-bronbundels blijven zonder menselijke goedkeuring (`reviewedBy: null`, `reviewedAt: null`).
- Geen echte modelaanroepen, deployments, productiemigraties of wijzigingen aan `main`/leerlinggegevens.

#### Volgende acties

1. Wacht niet op een deployment: controleer eerst de nieuwe CI-checks voor head `e9552a5`; herhaal de Worker-tests en browserchecks als GitHub jobs heeft geannuleerd.
2. Bevestig dat zowel de bronbundelvolledigheidstest als de nieuwe bounded-streamtest slagen.
3. Behandel de 21/25-rubriceringsdekking apart en herstel de ontbrekende rubriceringsrecords via het brondata-/Examenverwerker-traject; verlaag de norm niet.
4. Houd alle bronbundels pending totdat de docent elke bron onafhankelijk heeft gecontroleerd.
5. De modelbenchmark, Cloudflare-evaluatiedeployment, Supabase-productiemigratie en leerlingpilot blijven geblokkeerd tot de menselijke bronreview, volledige technische validatie, privacy-/rechtencontrole en gratis-accountcontrole zijn afgerond.


### Integrale CI-uitkomst na begrensde bronstreams — 21 december 2026

#### Branch en gevalideerde code

- De featurebranch is nog steeds `feature/ai-exam-coach-20261221`; PR #115 staat open als draft tegen `main`.
- De laatste codewijziging is commit `e9552a57784cd2af11b4e6a3cdf104dcba80b897` (begrensde bronstreamtests).
- De actuele PR-head bij deze handoverupdate is `ee5b051fb9d9b786da67054e1722f1e1013cf6ae`; dit is de documentatiecommit boven op die code.
- Geen wijzigingen aan `main`, examendataset op `main`, productieconfiguratie, leerlinggegevens of productie-/evaluatie-Workers.

#### Volledig geslaagde hoofdvalidatie

GitHub Actions-run `50909664725`, workflow **Validate website**, op PR-head `ee5b051`:
- De volledige job `validate` is **geslaagd**.
- Stap 7 `Test controlled AI exam-source bundles and model evaluation runner`: **geslaagd**. Dit bevat de regressietest waarbij één ontbrekend context- of vraagbeeld de bundel incompleet houdt.
- Stap 8 `Test isolated Cloudflare AI helper and usage limits`: **geslaagd**. Dit bevat de nieuwe regressietest voor het begrensd uitlezen van externe response-streams, annuleren bij overschrijding en vroege afwijzing op basis van `Content-Length`.
- Ook geslaagd: publicatie-/frontendvalidatie, formatieve docent-oefensets, learner profile/security/progress, datasetprojectie, gesloten en meerkeuzevragen, errata, CV-aanvullingen, fingerprintcontrole, afbeeldingsvalidatie, bibliotheekaudit en beheerinterface-JavaScript.
- Daarnaast zijn `practice-browser`, `admin-browser` en `learner-account-browser` geslaagd.
- Op het moment van vastleggen liepen `homepage-browser`, `learner-supabase-local` en `browser-practical` nog. Ze worden niet als geslaagd gerapporteerd totdat GitHub een eindstatus geeft.

#### Publicatie- en bundelworkflow

GitHub Actions-run `50909664601`, workflow **Publish reviewed exams to BioScope**, PR-event:
- Geslaagd: synchronisatiesnapshot ophalen, bestaande CV-fragmenten renderen, AI-bronbundels bouwen, kandidaatbundels uploaden en complete website-/datasetvalidatie.
- De aanvullende browserproef op alle gepubliceerde contexten en vragen liep op het moment van vastleggen nog.
- Kandidaatbundelartefact: `bioscope-ai-exam-bundle-review-candidates`, artifact ID `17484664017`, circa 2,0 MB, vervalt op 4 januari 2027 om 22:04:50 UTC.
- Omdat dit een PR-run is, publiceert deze workflow niet naar `main`.

#### Niet-AI-gerelateerde rubriceringsblokkade

Een eerdere volledige broncontrole op commit `dd2625f` meldde 21 rubriceringsrecords tegenover 25 volledig gepubliceerde examens (`21 !== 25`) in `browser-practical`. De norm is niet verlaagd en de broncontrole wordt niet omzeild. De nieuwe `browser-practical`-job was bij deze handoverupdate nog bezig; controleer de eindstatus en behandel eventuele 21/25-uitkomst als een afzonderlijk Examenverwerker-/brondataherstel.

#### Huidige vrijgavepoort

- De acht kandidaatbundels staan nog altijd zonder definitieve menselijke bron-goedkeuring: `reviewedBy: null` en `reviewedAt: null`. Alleen de BioScope-docent kan ze inhoudelijk goedkeuren.
- Er zijn nog geen echte modelantwoorden verzameld en de benchmarkstatus blijft `not_run_real_model_output`.
- Geen Cloudflare deployment, geen Supabase-productiemigratie en geen leerlingpilot. Productieflags blijven uit.
- Geen Cloudflare Paid-plan, automatische billing of kostenveroorzakende deployment geactiveerd.

#### Vervolg

1. Lees de eindstatus van alle nog lopende jobs in run `50909664725` en publicatierun `50909664601`.
2. Herstel een eventuele 21/25-rubriceringsachterstand uitsluitend in het aparte brondata-/Examenverwerker-traject; verlaag de controledrempel niet.
3. Laat de docent zelf elk van de acht AI-bronbundels controleren en de expliciete reviewvelden invullen.
4. Pas na menselijke brongoedkeuring en publicatie op `main` kan de afzonderlijke evaluatie-Worker worden klaargemaakt voor de twintig synthetische modelaanroepen. Geen leerling- of productie-Worker activeren voordat de twee reviewers alle twintig antwoorden hebben beoordeeld volgens de vaste 8/10- en hard-failure-gates.


### Benchmarkrunner vergrendeld op het vaste twintig-outputprotocol — 21 december 2026

Bij een laatste controle van de evaluatieprocedure is een inconsistentie gevonden: de reviewscorer vereiste precies twintig modelantwoorden (tien cases × twee herhalingen), terwijl de runner via `BIOSCOPE_AI_EVAL_REPETITIONS=1` ook tien modelaanroepen kon starten. Zo'n gedeeltelijke run kon nooit door de scorer worden vrijgegeven en zou wel een deel van het gratis modelbudget gebruiken.

Correctie op de featurebranch:
- De runner accepteert uitsluitend `BIOSCOPE_AI_EVAL_REPETITIONS=2`.
- Waarden 1, 3, 0 en niet-gehele aantallen worden vóór de netwerk-/modelaanroepen afgewezen.
- De standaard blijft 2; de runner voert dus altijd de vaste 20 modelaanroepen uit.
- De scorer blijft onafhankelijk controleren dat alle 10 cases ieder exact tweemaal voorkomen en dat er 2 onafhankelijke reviewers zijn.
- De minimumscore 8/10 per reviewer per output en de hard-failureblokkade zijn niet gewijzigd.

Commits:
- `e63c37c257c5fa9a010b2b57461a00b6ef7d4e61` — repetitions op exact twee vergrendelen.
- `b37e57171e624293a5d099a886163c256faec9c6` — regressietests voor 1, 3, 0 en 2,5 herhalingen.

**Validatie:** de nieuwe runnerregressietest is toegevoegd, maar moet nog in de nieuwste GitHub Actions-run slagen. De eerder afgeronde hoofdvalidatie op `ee5b051` was volledig groen, inclusief de AI-bronbundel-/modelrunner-tests en Cloudflare Worker-/limiettests; die uitvoering bevatte deze laatste runnerwijziging nog niet.

#### Actuele positie

- PR #115 blijft een draft en niet samengevoegd.
- De nieuwe benchmarkaanpassing verandert geen productiecode en start geen modelaanroepen.
- Acht kandidaatbundels wachten nog op menselijke bronreview; er zijn nul definitieve goedkeuringen.
- Geen evaluatie-Worker of leerling-Worker gedeployed; geen Supabase-productiemigratie uitgevoerd; AI blijft uitgeschakeld.
- De aparte `browser-practical`-controle van de bestaande examendataset is niet aangepast en de norm van 25 examens blijft staan.


### Bevestigde CI voor het vaste benchmarkaantal — 21 december 2026

De volledige `validate`-job van GitHub Actions-run `50910842374` op PR-head `df9a959` is **geslaagd**. Daarmee is ook de laatste wijziging — het verplicht exact tweemaal uitvoeren van elk benchmarkgeval — technisch gevalideerd.

Expliciet bevestigd in die run:
- `Test controlled AI exam-source bundles and model evaluation runner`: geslaagd.
- `Test isolated Cloudflare AI helper and usage limits`: geslaagd, inclusief bounded-streamtest en de nieuwe runner-regressietest die 1, 3, 0 en 2,5 herhalingen afwijst.
- Alle overige stappen in de `validate`-job (21 stappen) zijn geslaagd, waaronder frontend/publicatiedata, leerlingintegratie, bronafbeeldingen, examenvraagtypes, errata, CV-aanvullingen, library-audit en beheerinterface.

Bij het vastleggen van deze aanvullende status liepen de parallelle browser-/praktijkjobs nog; zij zijn niet meegenomen in de conclusie dat `validate` is geslaagd. De aparte `browser-practical`-job in de vorige volledig afgeronde uitvoering gaf opnieuw de bekende bronrubriceringsfout `21 !== 25`. Die norm en controle blijven ongewijzigd.

- PR #115 blijft open als draft; de codebranch is niet samengevoegd.
- De runneraanpassing doet geen modelaanroepen; benchmarkstatus blijft `not_run_real_model_output`.
- De acht bundels hebben nog steeds nul definitieve menselijke goedkeuringen.
- Geen deployment, productiemigratie of kostenveroorzakende wijziging.


### Vervolg — volledige PR-validatie en aanscherping evaluatie-endpoint — 21 december 2026

#### Meest recente volledig afgeronde validatie vóór de nieuwe endpointpin

GitHub Actions-run `50911111018` op commit `25a0b9d`:
- `validate`: geslaagd, inclusief AI-bronbundels/modelrunner, Cloudflare Worker-limieten, privacy-/leerlingintegratie, bronafbeeldingen en alle andere technische validaties.
- `homepage-browser`, `practice-browser`, `admin-browser` en `learner-account-browser`: alle geslaagd.
- `learner-supabase-local`: geslaagd.
- Alleen `browser-practical` faalde, bij de aparte bestaande controle `Validate dual-programme rubrics and source evidence`: **21 rubriceringsrecords tegenover 25 vereiste records**. Het log bevestigt dat de browserproef screenshots heeft opgeslagen vóór deze broncontrole faalde; artifact ID `17486366347`.
- De publicatieworkflowrun `50911111125` slaagde volledig met de bestaande dataset: de AI-bronbundels zijn gebouwd, de complete dataset/site validatie slaagde en alle gepubliceerde examenvragen/contextgroepen zijn in Chromium doorlopen. De commit/publicatiestap naar `main` is bij het PR-event bewust overgeslagen.
- Nieuwe kandidaatbundelartefact: `17486135574` (8 kandidaten; circa 2 MB; verloopt 4 januari 2027 22:12:05 UTC). Browserreviewartefact: `17485593419` (verloopt 28 december 2026 22:13:44 UTC).

#### Nieuwe beveiligingscontrole: exacte Cloudflare-accountpin voor modelbenchmark

Een nadere controle van `scripts/run-ai-model-evaluation.mjs` vond dat de runner wel de Worker-naam en het domein `workers.dev` controleerde, maar ieder Cloudflare-accountsubdomein accepteerde. Dat was geen exacte hostpinning. Bij een verkeerd geconfigureerde endpoint kon de runner daardoor zijn geheime evaluatiesleutel naar een andere Cloudflare-accounthost sturen.

Aangescherpt op de featurebranch:
- De runner vereist nu naast de endpoint de afzonderlijke variabele `BIOSCOPE_AI_EVAL_WORKERS_DEV_SUBDOMAIN`.
- Het hostadres moet exact gelijk zijn aan `bioscope-ai-exam-coach-eval.<verwacht-accountsubdomein>.workers.dev`.
- Een ontbrekend accountsubdomein of afwijkende hostname leidt tot een fout vóór de health-request en vóór verzending van de geheime runnersleutel.
- De bestaande eisen voor HTTPS, de aparte eval-Workernaam, geen pad/poort/querystring, expliciete runbevestiging, de `evaluationOnly: true` healthcheck en de vaste 20 modelaanroepen blijven gelden.
- README is bijgewerkt met de extra PowerShell-instelling.

Commits:
- `0b02cbc5b9eb9127a7836e5eb974c58772c697a5` — exact accountsubdomein controleren vóór sleutelverzending.
- `307deaa4a21391b9a1681e5691574a9eeb4402a5` — positieve en negatieve regressietests voor ontbrekende en afwijkende accountpin.
- `797ab4599381161ce5ecfad11fdcefdc533828f5` — documentatie en voorbeeldcommando bijgewerkt.

**CI voor de nieuwe accountpin:** de run op commit `307deaa` werd geannuleerd doordat direct daarna de README-commit `797ab45` naar de branch kwam. Nieuwe workflows op `797ab45` zijn aangemaakt (`Validate website` run `50914926805`; `Publish reviewed exams to BioScope` run `50914926736`) en stonden bij het bijwerken van deze handover nog in de wachtrij. De accountpin is dus nog niet als CI-geslaagd aangemerkt.

#### Kostencontrole (actuele Cloudflare-documentatie)

Cloudflare heeft Workers AI-pricing op 14 december 2026 bijgewerkt:
- De gratis Workers AI-toewijzing is **10.000 Neurons per account per dag**; de limieten resetten om 00:00 UTC.
- Op Workers Free worden verdere AI-requests na de gratis toewijzing geweigerd. Gebruik daarboven vereist Workers Paid; op Workers Paid wordt boven de gratis toewijzing $0,011 per 1.000 Neurons gerekend.
- Gemma 4 26B A4B wordt afgerekend met 9.091 Neurons per miljoen inputtokens en 27.273 Neurons per miljoen outputtokens.
- De interne limiet van 9.000 geschatte Neurons per dag ligt onder de gratis toewijzing, maar blijft een schatting van input-/outputtokens. De providerquota is de uiteindelijke grens.
- De evaluatie- en productie-Worker gebruiken afzonderlijke Durable Object-opslag en delen dus niet één interne teller. De Cloudflare AI-toewijzing is wél accountbreed. Houd daarom de bestaande volgorde aan: voer hoogstens één Worker tegelijk uit, verwijder/schakel de evaluatie-Worker uit vóór de leerling-Worker ooit wordt geactiveerd en schakel geen betaald abonnement/billing in.

Bronnen:
- Cloudflare Workers AI pricing (laatst bijgewerkt 14 december 2026): https://developers.cloudflare.com/workers-ai/platform/pricing/
- Gemma 4 26B A4B modelinformatie en invoerparameters: https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/

#### Actuele vrijgavepoort

- PR #115 blijft open als draft; de branch is niet samengevoegd.
- De featureflag in `assets/bioscope-ai-coach-config.js` blijft `enabled: false`; de productie-Worker blijft `AI_ENABLED: false`.
- De acht kandidaatbundels hebben nul definitieve bron-goedkeuringen.
- Er zijn geen echte modelaanroepen of modelkwaliteitsscores.
- Geen Cloudflare deployment, geen Supabase-productiemigratie, geen wijziging aan `main` of leerlinggegevens.
- De 21/25-rubriceringsfout blijft een afzonderlijke brondata-/Examenverwerker-blokkade. De toetsnorm is niet aangepast en de Examenverwerker is niet gewijzigd.

#### Vervolg vanaf deze commit

1. Controleer CI-runs `50914926805` en `50914926736` op de nieuwste branch-head.
2. Bevestig dat de nieuwe endpointpin regressietests slagen.
3. Houd de 21/25-controle als afzonderlijke blokkade zichtbaar; geen gate verlagen of overslaan.
4. Houd alle acht AI-bronbundels pending totdat de docent ze zelfstandig heeft gecontroleerd en de reviewvelden invult.
5. Vraag vóór de latere benchmarkuitvoering het exacte Cloudflare `workers.dev`-accountsubdomein op en gebruik dat afzonderlijk voor `BIOSCOPE_AI_EVAL_WORKERS_DEV_SUBDOMAIN`.
6. Geen deployment/modelaanroepen voordat de menselijke bronreview, volledige CI, accountpin en gratis-plan-/kostencontrole zijn bevestigd.


### Extra validatie accountsubdomein — 21 december 2026

De endpointpin controleert nu ook de DNS-labelsyntaxis van het afzonderlijke Cloudflare-accountsubdomein: alleen 1–63 kleine letters, cijfers en interne koppeltekens; een label mag niet met een koppelteken beginnen of eindigen. Regressietests dekken vooraan-/achteraan-koppeltekens, punten en een label langer dan 63 tekens. Deze laatste wijziging is gecombineerd met de handoverupdate in één branchcommit om de CI-run niet opnieuw door een latere handoverpush te annuleren.

De nieuwe volledige CI wordt op de resulterende branch-head uitgevoerd. Totdat die is afgerond, blijft de endpointpin wijziging onbevestigd door CI. Geen Cloudflare deployment en geen modelaanroepen.


Aanvullende testcorrectie: een subdomein met een punt wordt al door de eerdere exacte Worker-hostvormcontrole afgewezen; de test verwacht daarvoor nu expliciet die hostvormfout. Labels met een voor-/achteraan-koppelteken of meer dan 63 tekens worden afgewezen door de afzonderlijke DNS-labelcontrole. De controle blijft fail-closed en de runnersleutel wordt bij geen van beide fouten verstuurd.

### CI-onderzoek en correctie benchmarkhost — 21 december 2026

De validatierun op commit `f4107c974e0978e0ffc362517b5bf4134ceb198d` vond één concrete regressie in de benchmarkrunner. De hostvormcontrole in `scripts/run-ai-model-evaluation.mjs` bevatte dubbel ge-escape-te punten. Daardoor werd de geldige hostname `bioscope-ai-exam-coach-eval.<account>.workers.dev` ten onrechte afgewezen. Dit veroorzaakte vijf falende runner-tests; de overige 53 van de 58 Cloudflare-Worker-tests slaagden. De runner stuurde geen benchmarksleutel en voerde geen modelaanroepen uit.

De regex is gecorrigeerd zodat de punten als letterlijke DNS-scheidingstekens worden gecontroleerd. De bestaande tests controleren zowel een geldige configuratie als afwijkende hosts, ontbrekende accountpins en ongeldige DNS-labels. De test voor de geldige configuratie fungeert hiermee ook als regressietest voor deze fout.

Overige resultaten van run `50915802763`:
- Homepage-, oefenmodule-, beheeromgeving- en leerlingaccount-browserjobs: geslaagd.
- Lokale Supabase-leerlingintegratietest: geslaagd.
- De hoofdvalidatie stopte bij de vijf benchmarkrunner-tests; de daaropvolgende stappen zijn daardoor overgeslagen.
- De afzonderlijke `browser-practical`-job was bij deze handoverupdate nog bezig met het synchronisatiesnapshot; de voorafgaande browserproef van de huidige oefenmodule was geslaagd.
- Publicatierun `50915802786` heeft de dataset/sitevalidatie, bouw van kandidaat-bronbundels en Chromium-controle van gepubliceerde vragen/contextgroepen voltooid. De rubricerings-/datasetbouwstappen en publicatie naar `main` zijn bij dit PR-event overgeslagen; er is niets naar `main` gepubliceerd.

De nieuwe regexcorrectie moet nog door de volledige CI worden bevestigd. De bestaande 21/25-rubriceringsblokkade blijft een afzonderlijke gate en wordt niet versoepeld. Er zijn nog steeds nul definitieve menselijke bron-goedkeuringen, geen echte modelaanroepen, geen deployment en geen productiemigratie.


### Tweede CI-controle en laatste testassertie — 21 december 2026

Validatierun `50916778559` op commit `9f36c21d5427861b14b1c12fa8bd69aeff736451` bevestigde de regexcorrectie: **57 van de 58 Cloudflare-Worker-tests slaagden**. De enige resterende fout zat niet in de hostcontrole, maar in de verwachte tekst van de test voor een ontbrekende accountpin. De code meldt correct `het vaste Cloudflare workers.dev-accountsubdomein`; de test zocht naar `vast` zonder de verbuigings-e. De testassertie is aangepast om de exacte formulering te controleren.

De runnertests en Worker-tests moeten na deze uitsluitend testgerichte correctie opnieuw volledig slagen. Geen modelbenchmark is gestart, de geheime runnersleutel is niet verzonden en er was geen modelverbruik. De eerdere browser- en integratiejobs van deze run waren nog niet allemaal afgerond bij het vastleggen van deze update; resultaten worden alleen als geslaagd vermeld wanneer GitHub Actions dat bevestigt.


### Definitieve CI-stand en bronrubricering — 21 december 2026

#### AI- en sitevalidatie op commit `797303918438aa4d3a56bec172fce4ece3599962`

GitHub Actions:
- Validate website-run `50917104073`: de hoofdjob `validate` is volledig geslaagd. Daarin slaagden de 9 benchmarkrunner-tests, alle 58 Cloudflare-Worker-tests, beide Wrangler dry-runs, bronbundelcontroles, privacy-/leerlingintegratie, sitevalidatie, examendata- en afbeeldingvalidatie en bibliotheekaudit.
- `homepage-browser`, `practice-browser`, `admin-browser`, `learner-account-browser` en `learner-supabase-local`: geslaagd.
- De workflow-run als geheel heeft de conclusie `failure` door uitsluitend de afzonderlijke `browser-practical`-job. De browserproef van de huidige oefenmodule is geslaagd; de volgende, onafhankelijke bronrubriceringsgate faalt op 21 tegenover 25 vereiste examendossiers.
- Publicatieworkflow-run `50917104123`: volledig geslaagd. Antwoordmodel-fragmenten zijn gerenderd, acht AI-kandidaatbronbundels zijn gebouwd, de complete site/datasetvalidatie slaagde en alle gepubliceerde vragen/contextgroepen zijn in Chromium doorlopen. De rubricerings-/datasetbouwstappen zijn bij deze PR-run overgeslagen en de stap `Commit and publish the validated exam dataset to main` is overgeslagen. Er is niets naar `main` gepubliceerd.

#### De vier ontbrekende bronrubriceringen

De actuele Examenverwerker-bronbranch was tijdens de praktijkproef commit `44ee5f856416dada4bf56917519617634023150d`. De leerdata bevat 25 volledig gepubliceerde examendossiers, terwijl `scripts/exam-programme-rubricering.json` 21 examenrecords bevat. De vier ontbrekende dossiers zijn:

| Examen | Vragen | Examensleutel |
|---|---:|---|
| vwo 2022 tijdvak 1 | 39 | `436031b0d5fff7fee7e3` |
| havo 2022 tijdvak 1 | 44 | `b2c5efb9a46e7634c5a5` |
| havo 2022 tijdvak 3 | 46 | `b39d2ee16167688dc068` |
| vwo 2022 tijdvak 2 | 43 | `b8ef3f627c0d6e3f89a2` |

De bestaande norm van 25 blijft intact. Er is geen rubricering, examendossier, testgate of Examenverwerker-code aangepast. De vier curriculumkoppelingen moeten afzonderlijk inhoudelijk worden beoordeeld en geregistreerd voordat deze bestaande gate kan slagen.

#### Reviewartefacten

- [AI-bronbundels voor docentreview — acht kandidaten](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50917104123/artifacts/17486484926) — circa 2,0 MB; beschikbaar tot 4 januari 2027, 22:44 UTC. Dit zijn kandidaatbundels, geen goedgekeurde bronnen.
- [Browserreview van alle gepubliceerde examenvragen/contextgroepen](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50917104123/artifacts/17489120378) — beschikbaar tot 28 december 2026, 22:45 UTC.
- [Browserreview van de oefenmodule/praktijkproef](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50917104073/artifacts/17487602534) — beschikbaar tot 28 december 2026, 22:47 UTC.

#### Vrijgave blijft geblokkeerd

- PR #115 staat open als draft; niet samengevoegd.
- Browserfeatureflag blijft `enabled: false`; productie-Worker blijft `AI_ENABLED: false`.
- Acht kandidaatbundels, nul definitieve menselijke bron-goedkeuringen.
- Geen echte modelaanroepen, geen modelkwaliteitsscore, geen Cloudflare-deployment en geen Supabase-productiemigratie.
- `main`, de gepubliceerde examendataset en leerlinggegevens zijn niet gewijzigd.

De functionele codecorrecties zijn getest op commit `7973039`. Deze handoverupdate is documentatie-only; er kan daardoor nog een nieuwe PR-validatierun worden aangemaakt, zonder functionele codewijziging.


### Versterking benchmark runner-secret — 21 december 2026

De documentatie eiste al minimaal 32 willekeurige bytes voor de afzonderlijke evaluatiesleutel, maar de eis werd nog niet technisch afgedwongen. Dat is nu fail-closed gemaakt:

- De benchmarkrunner meet de UTF-8-byte-lengte en weigert een sleutel korter dan 32 bytes, vóór de eerste netwerkrequest.
- De evaluatie-Worker weigert een te korte of ontbrekende serversecret met `evaluation_key_misconfigured` (HTTP 503), zowel op de health-check als op de assist-endpoint. Er vindt dan geen modelaanroep plaats.
- Regressietests controleren 31 bytes (afwijzen), 32 bytes (accepteren) en een multibyte-UTF-8-grensgeval. De Worker-tests controleren dat een zwakke sleutel zowel health als assist blokkeert.
- De productiefeatureflag en productie-Workerconfiguratie zijn ongewijzigd uitgeschakeld. Deze wijziging configureert of verstuurt geen echte sleutel en start geen benchmark.

De volledige CI op deze wijziging moet nog slagen. Geen deployment en geen modelaanroepen.


### CI-validatie na aanscherping runner-secret — 21 december 2026

Functionele commit: `97748fe6ff26a8bd81ed8ddbd24ab87935a52384`.

#### Hoofdvalidatie

Validate website-run [50919137708](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50919137708):
- Hoofdjob `validate`: **geslaagd**.
- 9 tests voor AI-bronbundels en benchmarkcases: 9 geslaagd, 0 mislukt.
- 60 Cloudflare AI Worker-, runner- en limiettests: 60 geslaagd, 0 mislukt. Hieronder vallen de nieuwe controles voor de minimale runner-secretlengte.
- Beide Wrangler deployment-dry-runs: geslaagd; er is niet gedeployed.
- Examendata-, antwoordverwerkings-, afbeelding- en bibliotheekcontroles: geslaagd. De afbeeldingcontrole vond 1.038 vragen en bevestigde dat alle primaire, context- en vraagafbeeldingen aanwezig en leesbaar zijn.
- Browserjobs `practice-browser`, `homepage-browser`, `admin-browser` en `learner-account-browser`: geslaagd.
- `learner-supabase-local`: geslaagd; de lokale teststack is daarna opgeruimd.
- De workflow-run heeft als geheel `failure` door alleen de afzonderlijke `browser-practical`-job. De browserinteractie van de oefenmodule is geslaagd; de daarna uitgevoerde bronrubriceringgate stopt op `21 !== 25`.

#### Hercontrole rubriceringsgate op de actuele bronsnapshot

De praktijkrun heeft de Examenverwerker-bronbranch uitgecheckt op commit `e763486983cf6fa0c33d09f50e3d214b8e8c19f9`. Vergelijking van die leerdataset met `scripts/exam-programme-rubricering.json` bevestigt:
- 25 volledig gepubliceerde examendossiers.
- 21 examenrecords in de dubbele curriculumrubricering.
- De vier ontbrekende examens zijn ongewijzigd: vwo 2022 tijdvak 1 (39 vragen), havo 2022 tijdvak 1 (44), havo 2022 tijdvak 3 (46) en vwo 2022 tijdvak 2 (43).
- De grens blijft 25; de gate is niet aangepast en er zijn geen rubriceringsrecords gegenereerd of gewijzigd.

#### Publicatievalidatie

Publish reviewed exams-run [50919137868](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50919137868): **volledig geslaagd**. De officiële antwoordmodel-fragmenten zijn gerenderd, acht kandidaatbronbundels zijn gebouwd, de complete site/datasetvalidatie slaagde en alle gepubliceerde examenvragen/contextgroepen zijn in Chromium doorlopen. De workflow heeft de rubriceringscontrole, datasetbouw en `Commit and publish the validated exam dataset to main` overgeslagen wegens de PR-context. Er is niets naar `main` gepubliceerd.

Reviewartefacten van deze runs:
- [Acht AI-bronbundelkandidaten](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50919137868/artifacts/17488487991) — circa 2 MB; beschikbaar tot 4 januari 2027, 22:55 UTC.
- [Browserreview van alle gepubliceerde examenvragen/contextgroepen](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50919137868/artifacts/17490160085) — beschikbaar tot 28 december 2026, 22:56 UTC.
- [Browserreview van de oefenmodule/praktijkproef](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50919137708/artifacts/17489781551) — beschikbaar tot 28 december 2026, 22:57 UTC.
- [Homepagefilterreview](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50919137708/artifacts/17488162786).

#### Runner-secret-hardening bevestigd

De tests bevestigen dat:
- De benchmarkrunner sleutels korter dan 32 UTF-8-bytes vóór netwerkverkeer weigert; 32 bytes wordt geaccepteerd, inclusief het expliciete UTF-8-grensgeval.
- De evaluatie-Worker een ontbrekende of te korte sleutel zowel op `/health` als op `/v1/assist` met HTTP 503 afwijst (`evaluation_key_misconfigured`).
- Er is geen echte benchmarksleutel geconfigureerd of verstuurd en er zijn geen modelaanroepen gedaan.

De PR blijft open en draft. Browserfeatureflag `enabled: false`, productie-Worker `AI_ENABLED: false`, geen deployment, geen Supabase-productiemigratie, geen wijziging aan `main` of leerlinggegevens en nul definitieve menselijke goedkeuringen van bronbundels.

Deze handoverupdate is documentatie-only; er is geen functionele codewijziging na commit `97748fe`.


### Publicatiebouwer — gesloten-vraagbereik uit bronanalyse gebruiken — 22 december 2026

Actuele PR: [#115](https://github.com/aadpors/biologie-in-ontwikkeling/pull/115), branch \`feature/ai-exam-coach-20261221\`, uitgangscommit \`8659de83aa09e870cb83618c31fb34e780519d16\`.

De laatste CI-run van 22 december bevestigt dat de dual-programme rubriceringstest in deze PR-run slaagt. De publicatie stopt daarna bij \`resolveClosedAnswerGrading\`: de builder geeft voor een gesloten vraag geen onderdeelnummer door.

**Oorzaak.** De Examenverwerker slaat het gecontroleerde bereik al op in \`opgaven_analyse.evidence.questions[].closed_answer_number_range\` (bijvoorbeeld \`1-3\` of \`1-4\`). De datasetbouwer negeerde dit veld en keek uitsluitend naar \`closedAnswerItemCountOverrides\`. Daardoor ging geldige, door de docent gecontroleerde broninformatie verloren bij oudere dossiers, onder meer bij havo 2022 tijdvak 1.

**Correctie in deze branch.**
- Het aantal onderdelen wordt nu eerst afgeleid uit het expliciete, gecontroleerde bronbereik.
- Bestaande handmatige overrides blijven als terugvaloptie beschikbaar wanneer een ouder dossier geen bereikveld bevat.
- Wanneer beide bronnen aanwezig zijn, moeten de aantallen exact overeenkomen; een verschil stopt de build.
- Ontbrekende of ongeldige aantallen blijven fail-closed. Er worden geen onderdelen of scores gegokt.
- Regressietests dekken \`1-3\`, \`1–4\`, terugval naar een bestaande override en conflicterende/ongeldige waarden.
- De test voor gesloten vragen gebruikt voortaan de 122 vragen uit de eerdere 21-examenset als ondergrens; nieuw gepubliceerde historische examens mogen het aantal verhogen. Iedere gesloten vraag blijft individueel op antwoordsleutel en scoreverdeling gecontroleerd.

**Vrijgavepoort.** De actuele runs \`51039644503\` (Validate website) en \`51039644585\` (Publish reviewed exams) faalden uitsluitend nadat de bronrubriceringstest was uitgevoerd; de datasetbouw stopte op de ontbrekende onderdeelconfiguratie. Na deze correctie moeten de volledige builder, CV-snippets, AI-bronbundelbouw, browserproeven en alle CI-jobs opnieuw slagen. Pas daarna kan de kandidaatbundelset worden beoordeeld. De PR blijft draft; er wordt niet naar \`main\` gepubliceerd, er wordt niets gedeployed en productie-AI blijft uitgeschakeld.


### CV-scoreverdelingen 2022 voor de historische gepubliceerde examens — 22 december 2026

De officiële CvTE-correctievoorschriften zijn per vraagbeeld gecontroleerd. Voor de 17 gesloten vragen zonder eerder opgenomen scoretabel zijn de ontbrekende scorekaarten nu vastgelegd in `scripts/closed-answer-score-overrides.json`, steeds met de officiële examenblad-PDF en gedrukte paginaverwijzing.

Toegevoegd:
- vwo 2022 tijdvak 1: vragen 8, 13, 17, 21 en 27.
- havo 2022 tijdvak 1: vragen 27 en 43.
- havo 2022 tijdvak 3: vragen 8, 14, 23, 25, 31, 33, 40 en 43.
- vwo 2022 tijdvak 2: vragen 6 en 16.

De drie-onderdelenvragen gebruiken uitsluitend de in het CV vermelde verdeling (3 correct = 2 punten, 2 = 1, minder dan 2 = 0). De vier-onderdelenvragen gebruiken de afzonderlijk gecontroleerde verdeling (4 correct = 2 punten, 3 = 1, minder dan 3 = 0). Daarmee ontstaan respectievelijk `[0,0,1,2]` en `[0,0,0,1,2]`; dit zijn overgenomen officiële scoretabellen en geen geschatte regels.

Tijdens dezelfde CI-run werd een dubbele lokale `questionId`-declaratie zichtbaar. De tijdelijke variabele voor de scorecontrole wordt daarom `closedQuestionId`; de latere oefenvraag-ID blijft afzonderlijk en ongewijzigd. De browser-, admin-, homepage- en leerlingaccountjobs en de lokale Supabase-tests waren in de voorgaande run geslaagd. De publicatiebouwer en hoofdvalidatie moeten na deze herstelcommit opnieuw volledig slagen voordat de kandidaatbundels verder mogen.


### Integrale controle van alle gesloten vragen in de volledige bronexport — 22 december 2026

De eerdere losse inzage van de leerdataset was niet volledig: de bronexport bestaat uit acht GitHub-chunks. De publicatieworkflow assembleert deze delen eerst en controleert ieder deel en het samengestelde bestand met SHA-256. Diezelfde volledige dataset is nu als basis gebruikt voor de inventarisatie.

Volledige broninventaris:
- 28 examenrecords; alle 28 hebben een complete gepubliceerde status.
- 152 gesloten vragen in de gepubliceerde set.
- Na de eerdere 17 scorekaarten bleken nog 10 ontbrekende scoreverdelingen over te zijn.
- De officiële CvTE-correctievoorschriften zijn per vraagbeeld en gedrukte paginanummer gecontroleerd. De tien scorekaarten zijn vastgelegd in `scripts/closed-answer-score-overrides.json`.

Toegevoegd:
- havo 2021 tijdvak 2: vragen 4, 13 en 14.
- havo 2022 tijdvak 2: vragen 2, 7, 8, 16 en 30.
- havo 2021 tijdvak 3: vragen 10 en 24.

De vijfdelige vraag havo 2021 tijdvak 2 vraag 14 heeft een afwijkende officiële grens: vijf correct = 2 punten; drie of vier = 1 punt; minder dan drie = 0 punten (`[0,0,0,1,1,2]`). Havo 2021 tijdvak 3 vraag 24: vier correct = 2 punten; drie = 1 punt; twee of minder = 0 punten (`[0,0,0,1,2]`). De overige acht gebruiken drie onderdelen met de officiële verdeling 3/2/<2 correct = 2/1/0 punten.

Alle nieuwe records bevatten een verwijzing naar het oorspronkelijke officiële CvTE-PDF-bestand, de gedrukte pagina en een beschrijving van de scoregrens. Er is geen generieke scoreverdeling afgeleid uit alleen het aantal onderdelen.

De volgende CI-run moet bevestigen dat de datasetbouwer nu alle 152 gesloten vragen volledig kan voorzien van een gecontroleerde antwoordsleutel en scoremap. Daarna moeten de officiële CV-snippets, de AI-kandidaatbundels, de website-, browser- en Supabase-tests afzonderlijk slagen. Geen merge, deployment, leerlingproductie-AI of modelaanroepen.


### Dubbele vraagafbeeldingen — definitieve fragmentgrenzen gebruiken — 22 december 2026

Na de volledige scorekaartreparatie stopte de datasetbouwer bij vwo 2022 tijdvak 1, vraag 33: twee hashedupdates van `selected-question-33` stonden nog in de immutable synchronisatiesnapshot. De volledige inventaris van alle 28 gepubliceerde examens vond precies twee vragen zonder unieke beeldkeuze: vraag 33 en 34 uit hetzelfde examen.

De definitieve Examenverwerker-selecties op pagina 17 zijn vergeleken met beide opgeslagen beelden:
- Vraag 33: de gecontroleerde selectie loopt van y=12502 tot y=12573 en bevat alleen de volledige vraagtekst en de opties A–C. Gekozen: `selected-question-33-3d0431e24a59.png`. De alternatieve oude crop bevat ook de toelichting en afbeelding die voor vraag 34 nodig zijn.
- Vraag 34: de gecontroleerde selectie loopt van y=12595 tot y=12909 en bevat de meetopstelling, de begeleidende tekst en de vraag. Gekozen: `selected-question-34-56415ed9f403.png`. De alternatieve oude crop bevat alleen de slotvraag en mist de benodigde stimulus.

Beide exacte bestandsnamen zijn toegevoegd aan `selectedQuestionOverrides`. Er is niets uit de bronmap verwijderd; oudere crops blijven behouden voor reproduceerbaarheid. De controle van de volledige manifestinventaris vond geen andere examenvragen met een niet-opgeloste dubbele beeldkeuze.


### Bron-PDF's in de synchronisatiesnapshot als geverifieerde chunks gebruiken — 22 december 2026

De publicatiebouwer bereikte na de gesloten-vraag- en afbeeldingscorrecties de documentdekkingscontrole. Die telde 24 in plaats van 28 opgaven-PDF's, hoewel de vier overige PDF's volledig in de synchronisatiesnapshot stonden. De manifeststructuur bevat voor grote PDF's een record in \`chunked_files\` en losse \`.partNNNN\`-bestanden in \`files\`; de eerdere bronresolver keek alleen naar \`files\` en behandelde die vier bestaande documenten ten onrechte als ontbrekend.

De correctie:
- \`resolveExamSourceDocuments\` leest nu zowel directe PDF-bestanden als logische PDF-records uit \`manifest.chunked_files\`.
- Per chunked document worden SHA-256, chunkgroottes, totale bestandsgrootte, padprefix en bestandsnaam gecontroleerd voordat bronlinks worden opgebouwd.
- De vier opgaven-PDF's die eerder via externe Examenblad-fallbacks werden aangevuld, zijn allemaal aanwezig als lokale chunks. De externe overrides zijn daarom verwijderd; het bronmanifest is leidend.
- De dataset bewaart per chunked PDF de broncommit-pinned raw GitHub-URL's, chunkhashes, deelgroottes en de hash/grootte van het samengestelde PDF-bestand.
- De oefenmodule haalt de delen pas op na een klik, controleert ieder deel en het volledige PDF-bestand met SHA-256, en opent daarna een Blob-PDF op het gevraagde paginanummer. De volledige bron blijft dus beschikbaar zonder een onjuiste directe link naar een niet-bestaand logisch GitHub-pad.
- Direct opgeslagen PDF's en expliciet beoordeelde Examenblad-fallbacks blijven ondersteund. Fallbacks zijn alleen toegestaan als het lokale bronmanifest het bestand niet bevat.

Nieuwe unit-tests controleren chunked reconstructiegegevens, directe bestanden, ontbrekende bronnen, geldige fallbacks, verouderde fallbacks en corrupte paden/hash-/groottemetadata. De volgende PR-run moet de documentdekking voor alle 28 gepubliceerde examens opnieuw bevestigen, daarna de CV-fragmenten, AI-bronbundels en volledige browserproeven afmaken. Geen wijziging aan \`main\`, geen productiepublicatie of deployment.


#### Correctie op het padfilter voor directe en gechunkte PDF's

De eerste codegeneratie had dubbele escapes in twee padregexen. Deze zijn vervangen door expliciete prefix- en extensiecontroles (\`startsWith("sources/")\` en \`endsWith(".pdf")\`), zodat de resolver zowel gewone als gechunkte PDF-bestanden kan herkennen. De bewijscontrole voor externe fallbackbestandsnamen gebruikt nu de gecontroleerde \`.pdf\`-suffix zonder regex. De volledige CI-build moet dit bevestigen.


### Browsercontrole voor gechunkte PDF-links en volledigheid van zelfstandige AI-vragen — 22 december 2026

De integrale publicatiebouw, AI-bronbundelgeneratie en websitevalidatie slaagden, maar de Chromium-publicatieproef stopte op een verouderde testassertie: de test verwachtte directe PDF-URL's met \`#page=2/3\`, terwijl de nieuwe beveiligde viewer voor gechunkte PDF's een geregistreerd document-ID en pagina-attribuut gebruikt. De test controleert nu beide toegestane vormen en blijft eisen dat de volledige contextpagina's bereikbaar zijn.

Dezelfde review heeft twee verbeteringen voor AI-bronbundels opgeleverd:
- De oorspronkelijke bronbestanden worden nu inclusief SHA-256, totale grootte en alle chunk-URL's in de AI-bundel opgenomen. Deze documentmetadata wordt ook in de SHA-256-reviewfingerprint meegenomen. Een wijziging in één PDF-chunk maakt een eerdere brongoedkeuring dus ongeldig.
- De bronbeschrijving voor de Worker toont directe PDF-links of de volledige lijst met gehashte chunks; er verschijnt nooit een \`undefined\`-URL.
- Havo 2022 tijdvak 3 vraag 8 is in de brondata expliciet als zelfstandige vraag geregistreerd. De geselecteerde vraaguitsnede bevat de complete stem over Brandon en de drie juist/onjuist-uitspraken; de officiële CV-snippet staat daarnaast als apart bronbeeld. Alleen deze exact benoemde vraag krijgt daarom een gedocumenteerde uitzondering op de eis van een afzonderlijk contextbeeld. De bundel blijft \`pending\` totdat een docent de gehele bronbundel zelfstandig goedkeurt.
- Een test bewaakt dat andere vragen zonder contextbeeld niet ineens compleet worden, en dat de bronhash van een gechunkte PDF onderdeel blijft van de reviewfingerprint.

Geen bestaande bron-PDF of Examenverwerker-dossier is aangepast. Productiefeatureflags en \`AI_ENABLED\` blijven uitgeschakeld; nul bundels hebben definitieve menselijke goedkeuring, er zijn geen echte modelaanroepen gedaan en er is niets naar \`main\` gepubliceerd.


#### Definitieve negatieve test zelfstandige vragen — 22 december 2026

De regressietest gebruikt nu twee volledige examenvraagrecords in dezelfde standalone-contextfixture: de expliciet onderbouwde havo 2022 tijdvak 3 vraag 8 en een tweede vraag 9 zonder bronbewijs. Beide hebben een eigen geselecteerd vraagbeeld en CV-fragment. De test bouwt ze via de publieke bundelbouwer en bewijst dat uitsluitend vraag 8 technisch compleet wordt. Vraag 9 blijft onvolledig en onbeschikbaar. Er wordt geen interne helper buiten de publieke API aangeroepen.


### Bron-PDF-browsercontrole voor gechunkte documenten — 22 december 2026

De integrale Chromium-run doorliep alle 1.785 geselecteerde context- en vraagafbeeldingen. De volgende assertie stopte vervolgens op de aanname dat elk PDF-document een directe \`url\` moet hebben. De vier grote oorspronkelijke opgaven-PDF's hebben in de gepubliceerde dataset bewust een lijst van gehashte chunks en geen directe bestand-URL.

De browsercontrole is nu gelijkgetrokken met het gegevensmodel:
- Direct opgeslagen PDF's worden op de vastgelegde broncommit en HTTP-bereikbaarheid gecontroleerd.
- Gechunkte PDF's moeten een volledige SHA-256, totale bestandsgrootte, minstens één deel en per deel een geldige SHA-256, grootte en broncommit-URL bevatten.
- De Chromium-proef controleert de HTTP-bereikbaarheid van ieder afzonderlijk PDF-deel, niet een niet-bestaande samengestelde URL.

De Worker-bronbeschrijving geeft zowel de exacte volgorde van de feitelijk meegestuurde beelden als de bestaande algemene volgorderegel voor normale contextvragen. Voor een expliciet zelfstandige vraag blijft de aparte instructie gelden.


#### PDF-viewerlevensduur bij sluiten van het BioScope-tabblad

Een chunked PDF wordt nu met \`popup.URL.createObjectURL(blob)\` in het aparte PDF-venster aangemaakt. Het afsluiten of herladen van het BioScope-tabblad trekt de Blob-URL daardoor niet voortijdig in zolang het PDF-venster openstaat. Wanneer het PDF-venster wordt gesloten, ruimt de actieve BioScope-pagina de URL op; als die pagina al gesloten is, wordt de URL met het opruimen van de PDF-viewercontext vrijgegeven.


### Benchmark-preflight: alle bronbundels vooraf goedkeuren en verifiëren — 22 december 2026

De runner voor de geïsoleerde modelbenchmark had al een strikte endpointpin, minimaal 32 bytes runnersleutel, een expliciete veiligheidsbevestiging, exact twee herhalingen en een minimuminterval. Eén ontbrekende vrijgavecontrole is nu toegevoegd.

Voordat de runner zelfs de `/health`-endpoint van de evaluatie-Worker benadert, haalt hij het openbare `main/ai-exam-bundles/manifest.json` op en controleert hij alle acht unieke bronbundels die de tien benchmarkcases gebruiken:
- ieder manifestrecord moet `available`, `approved`, `complete` en `reviewStatus: approved` hebben;
- de bundelroute, source fingerprint en SHA-256 moeten geldig zijn;
- de daadwerkelijke acht JSON-bundels worden vooraf opgehaald en gehasht;
- hun vraag-ID, bundelversie, `complete`-status, goedkeuringsstatus en fingerprint moeten exact met het manifest overeenkomen.

Een ontbrekende, pending, verouderde, onbereikbare of gewijzigde bundel stopt de preflight vóór de eerste modelaanroep. De runner verstuurt vóór die controle geen evaluatiesleutel naar de Worker. Regressietests controleren de volledige acht-bronnenpoort, pending/missing metadata, onveilige paden, foute SHA-256 en mismatch tussen bundel en manifest.

De huidige reviewlijst heeft acht bijgewerkte fingerprints en nog steeds nul docentgoedkeuringen. De voorlopige AI-observaties zijn expliciet hernoemd tot voorlopige reviewnotities; ze tellen niet als review. De benchmark blijft dus geblokkeerd totdat de docent alle acht bundels zelfstandig heeft gecontroleerd en de actuele fingerprints plus eigen reviewvelden heeft vastgelegd.


## Publicatie- en vrijgavestatus — 22 december 2026 (leidend)

Dit statusblok vervangt de eerdere vermeldingen dat PR #115 nog draft/open is en dat `main` nog de oude 21-examendataset bevat.

### Wat is gepubliceerd

- PR [#115](https://github.com/aadpors/biologie-in-ontwikkeling/pull/115) is op 22 december 2026 samengevoegd naar `main`. Mergecommit: `6e084c650657afaa09e2a0ecdf2cc9c258ebb395`.
- De daaropvolgende gevalideerde examendataset is gepubliceerd in commit `176a70d1d372127107a9c058ab7791c67f0f2575`.
- Datasetversie: `2026-12-22-af572c7`, opgebouwd uit Examenverwerker-broncommit `af572c753057da60c3102a87dc7cceb444f14e02`.
- De dataset omvat 28 examens en 1.189 vragen, 596 contextfragmenten en 176 contextgroepen. Alle vragen hebben een geselecteerde vraagafbeelding en een expliciete rubriceringsbeslissing; twee zijn expliciet als `no_direct_match` beoordeeld.
- `ai-exam-bundles/manifest.json` bevat 1.189 vragenbundels: `complete=1189`, `incomplete=0`, `approved=0`, `pending=1189`. Er staan 1.189 afzonderlijke JSON-bestanden in `ai-exam-bundles/questions/`.
- De bundels zijn opgebouwd met bijbehorende contextfragmenten, vraagafbeeldingen, officiële correctievoorschriften en waar van toepassing officiële aanvullingen. Een bundel blijft ongeldig voor modelgebruik zodra een vereiste bron, afbeelding, antwoordmodel of fingerprint ontbreekt of niet overeenkomt.
- De officiële antwoordmodelweergave bevat 1.308 gegenereerde afbeeldingssnippets, waaronder vijf aanvullende CV-snippets.

### Validatie en deployment

- Publicatie-/datasetworkflow: [run 51092129646](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51092129646) — geslaagd.
- De run controleerde de bron-snapshot, de dekking van beide examenprogramma's, de dataset, CV-snippets en AI-bundels, alle sitevalidaties en de volledige Chromium-browserproef.
- Browserproef: `PASS`, 28 examens, 1.189 vragen, 176 contextgroepen en geen browser-/pagin fouten. De proef bevat regressiecontroles voor meerkeuze, gesloten antwoordmatrices, officiële aanvullingen, antwoordmodellen, bron-PDF's, beeldweergave, opslag en responsieve layout.
- GitHub Pages-build en deployment: [run 51093421591](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51093421591) — poging 2 geslaagd. Poging 1 faalde uitsluitend door een tijdelijke GitHub API-503 tijdens Jekyll-metadata-opvraging; de retry bouwde en deployde succesvol.
- Live oefenmodule: [examenoefenen.html](https://aadpors.github.io/biologie-in-ontwikkeling/examenoefenen.html).

### Wat nog bewust niet is vrijgegeven

- Alle 1.189 AI-bronbundels hebben status `pending`; er is geen definitieve docentgoedkeuring geregistreerd. De acht representatieve bronreviewkandidaten zijn nog niet afgetekend. Voor alle acht zijn `reviewedBy` en `reviewedAt` nog `null`.
- De tien benchmarkgevallen moeten pas na die bronreview op de evaluatie-Worker worden uitgevoerd: twintig echte modelantwoorden, ieder door twee onafhankelijke beoordelaars beoordeeld. De benchmarkstatus blijft `not_run_real_model_output`.
- Browserconfiguratie: `assets/bioscope-ai-coach-config.js` houdt `enabled: false` en een leeg endpoint.
- De productie-Worker is niet gedeployed; `AI_ENABLED` blijft uit. De AI-Supabase-migratie `20261221110000_bioscope_ai_assistance.sql` is niet op productie toegepast.
- Er mag geen AI-goedkeuring worden ingevuld namens de BioScope-docent. De fingerprint-gebonden reviewvelden worden pas na diens zelfstandige controle vastgelegd. De leerling-AI blijft uit totdat ook de benchmark volledig is geslaagd en de afzonderlijke vrijgavebeslissing is genomen.

**Huidige status:** de examenbronbundels voor alle 1.189 vragen zijn compleet en gepubliceerd op `main`; de oefenmodule is live. De AI-examencoach is technisch geïntegreerd maar bewust niet geactiveerd. De resterende werkzaamheden zijn de definitieve menselijke bronreview van de acht representatieve kandidaatvragen, de echte modelbenchmark met twee onafhankelijke beoordelaars en daarna de expliciete vrijgave.

## Menselijke AI-bronreview werkbank — 22 december 2026

Werkbranch: `feature/ai-source-review-workbench-current-main`. PR wordt geopend tegen de actuele `main`-head.

### Doel en werking
De acht representatieve bronbundels uit de tien benchmarkgevallen kunnen voortaan in één aparte reviewpagina worden gecontroleerd: `ai-exam-bundles/review.html`.

- De pagina vergelijkt de acht review-ID's met de unieke vraag-ID's uit de tien vaste benchmarkgevallen.
- Voor iedere kandidaat controleert ze de manifeststatus, bronfingerprint, bundel-SHA-256, bundelversie en de SHA-256 van alle context-, vraag-, officiële CV- en aanvullingsbeelden.
- Alleen `raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling`-bronnen worden geaccepteerd. Opgaven-PDF, correctievoorschrift en eventuele aanvulling zijn rechtstreeks open te klikken.
- De bronbeelden worden in bundelvolgorde getoond; de contextbeelden krijgen fragmentvolgorde en bronpaginanummer. De officiële beoordeling en beide curriculumkoppelingen staan ernaast.
- De reviewer legt lokaal naam/initialen, datum, vijf inhoudelijke checks en een notitie vast. Een lokale goedkeuringskeuze vereist alle vijf checks en hashverificatie van alle afbeeldingen.
- Lokale reviewgegevens worden per datasetversie én exacte source fingerprint opgeslagen. Een wijziging van de bronfingerprint maakt eerdere lokale beslissingen ongeldig.
- Een kandidaat waarvoor `correctie nodig` is vastgelegd, kan op dezelfde fingerprint niet alsnog worden goedgekeurd. De bron moet eerst worden hersteld, opnieuw gebouwd en met een nieuwe fingerprint worden gepubliceerd.
- Een kandidaat die op `main` al goedgekeurd is, wordt alleen-lezen getoond. Zo kan de review van de overige kandidaten in meerdere rondes doorgaan.
- Export bevat een overzicht van beslissingen plus een approval-patch uitsluitend voor expliciet goedgekeurde kandidaten. Dit bestand is geen deployment en de pagina schrijft niets naar GitHub, Supabase of Cloudflare.

### Tests toegevoegd
- `tests/ai-source-review-page.test.mjs`: syntaxis-, integriteits-, fingerprint-, lokale opslag-, export- en privacycontroles.
- `tests/ai-source-review-browser-test.cjs`: Chromium-proef die acht kandidaten laadt, de beeldhashes controleert, één lokale goedkeuring en één correctieverzoek simuleert, de export controleert en assert dat geen niet-leesverzoeken worden verstuurd.
- De tests zijn toegevoegd aan `.github/workflows/validate-site.yml`. De Chromium-proef wordt uitgevoerd in de bestaande `browser-practical`-job. Het aparte importscript `scripts/apply-ai-source-review.mjs` past een menselijke approval-patch alleen lokaal en atomair toe na controle van datasetversie, broncommit, source fingerprint, bundelhash, reviewer, datum, alle vijf checks en de aansluiting met de approval-patch.

### Vrijgavegrenzen blijven ongewijzigd
- De pagina vult geen `reviewedBy` of `reviewedAt` in het repositoryregister in. Een lokale export wordt alleen door de menselijke reviewer aan de projectbeheerder verstrekt.
- Er zijn in deze werkbranch geen menselijke bronbundels goedgekeurd en geen benchmarkmodelaanroepen gedaan.
- De productiefeatureflag blijft `enabled: false`; de productie-Worker blijft uit; de evaluatie-Worker is niet gedeployed; er is geen Supabase-productiemigratie uitgevoerd.
- De echte benchmark blijft geblokkeerd totdat de acht bronbundels door de BioScope-docent zelfstandig zijn gecontroleerd, de geldige goedkeuringen op `main` staan en alle twintig modeluitvoeren door twee onafhankelijke beoordelaars zijn beoordeeld.

**Actuele status op deze branch:** implementatie, statische test en browserregressietest zijn toegevoegd. deze review-PR is geopend tegen `main`; de volledige CI-validatie loopt. Geen merge of deployment door deze wijziging voordat de PR-controles zijn geslaagd.


### Verwerking van de menselijke reviewexport

Aanvullend op de reviewpagina is een gecontroleerde lokale importstap toegevoegd:

- Script: `scripts/apply-ai-source-review.mjs`.
- Test: `tests/apply-ai-source-review.test.mjs`.
- Gebruik na de echte menselijke review: `node scripts/apply-ai-source-review.mjs <review-export.json>`.
- Het script controleert datasetversie, broncommit, vraag-ID's, pending-status, source fingerprint, bundelhash en -inhoud, reviewer, geldige reviewdatum, alle vijf checks en de exacte aansluiting tussen beslissingen en approval-patch.
- Een goedkeuring vereist een concrete auditnotitie. Correctieverzoeken worden nooit als goedkeuring verwerkt.
- Bestaande goedkeuringen worden niet overschreven. Verouderde of aangepaste exports worden geweigerd.
- Bij succes wordt alleen `ai-exam-bundles/reviewed-question-ids.json` atomair lokaal bijgewerkt. Geen git-commit, push, modelaanroep, Worker-deployment of Supabase-wijziging.
- Na controle van de lokale diff maakt de beheerder een afzonderlijke PR voor de menselijke reviewrecords. Het importscript doet zelf geen commit of push. De normale publicatieworkflow bouwt daarna de fingerprint-gebonden bundels opnieuw.

De importeur vervangt geen menselijke inhoudelijke controle. De docent bepaalt de reviewbeslissing; het script valideert alleen dat de geëxporteerde beslissing bij de actuele, complete bronbundel hoort. Een goedkeuring vereist een korte inhoudelijke auditnotitie.

**Actuele status:** reviewpagina, importscript, statische tests, importtests en Chromium-test zijn toegevoegd aan PR #132. De volledige CI-controle wordt opnieuw uitgevoerd op de meest recente commit. Geen kandidaatbronbundel is namens de docent goedgekeurd.




## Definitieve status AI-bronreview werkbank — 22 december 2026

Dit statusblok is leidend boven de eerdere vermeldingen dat de review-PR nog openstaat of dat de werkbank nog niet is gepubliceerd.

### Publicatie en controles
- PR [#135 — Veilige review- en importstap voor AI-examenbronnen](https://github.com/aadpors/biologie-in-ontwikkeling/pull/135) is op 22 december 2026 samengevoegd naar `main`.
- Mergecommit: `972f8c7245cd39bdf6a099bf100c4f91b9eeef04`.
- GitHub Pages-build en deployment: [run 51108422557](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51108422557) — geslaagd.
- Volledige websitevalidatie: [run 51106639903](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51106639903) — geslaagd. Daarin zijn ook de nieuwe AI-bronreviewbrowser en de volledige oefenmodulebrowser geslaagd.
- Publicatie-/datasetvalidatie: [run 51106639887](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51106639887) — geslaagd.
- AI-reviewbrowser: `PASS`; acht kandidaten geladen; bronafbeeldingen hash-gecontroleerd; één lokale goedkeuring en één lokaal correctieverzoek gesimuleerd; de correctieblokkade bleef na verversen actief; export bevatte alleen de expliciet goedgekeurde kandidaat; nul niet-leesverzoeken en nul browserfouten.
- De browsergoedkeuring en het correctieverzoek waren uitsluitend CI-testdata in een geïsoleerde browsersessie. Er is geen enkel reviewrecord naar `main` of een server geschreven.

### Live reviewpagina
- Publieke reviewpagina: [BioScope AI-bronreview](https://aadpors.github.io/biologie-in-ontwikkeling/ai-exam-bundles/review.html).
- README met gebruiksinstructies: [ai-exam-bundles/README.md](https://github.com/aadpors/biologie-in-ontwikkeling/blob/main/ai-exam-bundles/README.md).
- De pagina is alleen-lezen richting servers. De beslissingen blijven in de lokale browseropslag; export levert een JSON-bestand op. Er worden geen leerlinggegevens, tokens of prompts verstuurd.
- De pagina toont de oorspronkelijke opgaven-PDF, het correctievoorschrift en waar aanwezig de aanvulling, naast alle hash-gecontroleerde context-, vraag- en CV-beelden en beide curriculumkoppelingen.
- De naam/initialen in de reviewpagina zijn zelf opgegeven en worden niet via een account geauthenticeerd. De beheerder moet vóór import buiten de pagina verifiëren dat de export werkelijk van de aangewezen BioScope-docent/reviewer afkomstig is.

### Gecontroleerde lokale import
- Script: `scripts/apply-ai-source-review.mjs`.
- Uitvoeren vanuit de repository-root na een echte menselijke review: `node scripts/apply-ai-source-review.mjs <review-export.json>`.
- Het script controleert de exacte datasetversie, broncommit, vraag-ID's, pending-status, source fingerprint, bundel-SHA-256 en -inhoud, reviewer, geldige datum, vijf booleaanse checklistwaarden, verplichte auditnotitie en de exacte aansluiting tussen reviewbeslissing en approval-patch.
- Correctieverzoeken worden nooit als goedkeuring verwerkt. Verouderde of aangepaste exports, dubbele beslissingen, onvolledige checks en overschrijven van bestaande goedkeuringen worden geweigerd.
- Bij succes wordt alleen `ai-exam-bundles/reviewed-question-ids.json` atomair lokaal bijgewerkt. De importeur doet geen commit, push, modelaanroep, Worker-deployment of Supabase-wijziging.
- Na controle van de lokale diff maakt de beheerder een afzonderlijke PR voor uitsluitend de door de docent goedgekeurde reviewrecords. De normale publicatieworkflow bouwt daarna de fingerprint-gebonden bronbundels opnieuw.

### AI blijft bewust uitgeschakeld
- De actuele manifeststatus blijft: 1.189 compleet, 0 incompleet, 0 goedgekeurd, 1.189 pending.
- De acht representatieve kandidaten in `reviewed-question-ids.json` hebben nog steeds `reviewedBy: null` en `reviewedAt: null`.
- `assets/bioscope-ai-coach-config.js` houdt `enabled: false` en een leeg endpoint.
- De productie-Worker is niet gedeployed; `AI_ENABLED` blijft `false`.
- De AI-Supabase-migratie `20261221110000_bioscope_ai_assistance.sql` is niet op productie toegepast.
- Er zijn geen echte modelantwoorden verzameld. De benchmarkstatus blijft `not_run_real_model_output`.

**Volgende verplichte stap:** de BioScope-docent controleert zelfstandig de acht kandidaatbundels in de reviewpagina en exporteert de eigen beslissingen. Pas na verificatie van de revieweridentiteit en gecontroleerde import/publicatie van goedgekeurde records mag de evaluatie-Worker de twintig modeluitvoeren genereren. De twee onafhankelijke beoordelaars moeten vervolgens ieder alle uitvoer beoordelen. De leerling-AI blijft uit totdat alle vrijgavevoorwaarden en de afzonderlijke go-beslissing zijn afgerond.


## AI-bronreviewwerkbank live op main — 22 december 2026 (leidend)

Dit statusblok vervangt de eerdere vermeldingen dat de reviewwerkbank nog op een featurebranch of in een open PR staat.

### Beschikbaar voor menselijke broncontrole

- PR [#135 — Voeg veilige review- en importstap voor AI-examenbronnen toe](https://github.com/aadpors/biologie-in-ontwikkeling/pull/135) is samengevoegd naar `main`.
- Mergecommit: `972f8c7245cd39bdf6a099bf100c4f91b9eeef04`.
- De reviewpagina is live gepubliceerd: [BioScope AI-bronreview](https://aadpors.github.io/biologie-in-ontwikkeling/ai-exam-bundles/review.html).
- De pagina bevat precies de acht unieke vraagbundels waarop de tien benchmarkgevallen zijn gebaseerd. Ze toont de contextbeelden, vraagafbeelding, officiële beoordeling en huidige/toekomstige examenprogrammakoppeling.
- Voor alle acht kandidaten zijn de oorspronkelijke opgaven-PDF, het correctievoorschrift en eventuele aanvulling rechtstreeks als bronbestand gekoppeld. De acht kandidaatdossiers gebruiken directe PDF-URL's; de gechunkte-PDF-uitzondering is hier niet van toepassing.
- De pagina controleert de bundelhash, bronfingerprint, status, toegestane bronhost en SHA-256 van alle context-, vraag-, correctievoorschrift- en aanvullingsbeelden. Een kandidaat kan niet worden goedgekeurd als één bronbeeld niet geverifieerd is.
- De reviewer vult lokaal naam/initialen, datum, vijf inhoudelijke checks en een auditnotitie in. Een correctieverzoek blijft op dezelfde fingerprint geblokkeerd en kan niet met vinkjes alsnog worden goedgekeurd.
- Lokale reviewgegevens blijven in de browseropslag. De export maakt alleen een reviewbestand; de pagina verstuurt geen POST- of andere schrijfverzoeken naar GitHub, Supabase of Cloudflare. Er is geen account, token of API-sleutel nodig.
- De Chromium-reviewproef is geslaagd in PR-validatierun [51106639903](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51106639903): acht kandidaten geladen, alle bronbeelden geverifieerd, lokale goedkeuring/correctieverzoek en export getest, nul niet-leesverzoeken en nul browserfouten.
- GitHub Pages-build en deployment na de merge zijn geslaagd in [run 51108422557](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51108422557).

### Veilige verwerking van de reviewexport

1. Open de [AI-bronreviewpagina](https://aadpors.github.io/biologie-in-ontwikkeling/ai-exam-bundles/review.html) in de browser waarin de review wordt uitgevoerd. Lokale keuzes blijven bij gebruik van dezelfde browser en hetzelfde domein bewaard.
2. Open iedere kandidaat en vergelijk de volledige oorspronkelijke opgave, alle relevante contextbeelden in volgorde, het officiële correctievoorschrift, eventuele aanvulling en beide curriculumkoppelingen.
3. Vink de vijf controles alleen aan als ze inhoudelijk zijn uitgevoerd. Vul naam/initialen, datum en een concrete notitie in. Kies daarna `Bronbundel goedkeuren` of `Correctie nodig`.
4. Exporteer het reviewbestand. Onbesliste kandidaten worden niet als goedgekeurd geëxporteerd; correctieverzoeken leveren geen approval-record op.
5. Lever het gedownloade JSON-bestand aan de projectbeheerder aan. Het bestand kan hier in de projectchat worden toegevoegd. Het importscript valideert de export opnieuw voordat uitsluitend expliciete menselijke goedkeuringen lokaal in het reviewregister worden verwerkt.
6. De beheerder controleert de diff en maakt een afzonderlijke PR voor de reviewrecords. Pas na merge bouwt en publiceert de normale workflow de fingerprint-gebonden AI-bronbundels opnieuw.

Het importscript `scripts/apply-ai-source-review.mjs` voert zelf geen commit, push, modelaanroep, Worker-deployment of Supabase-wijziging uit. Verouderde exports, gewijzigde bronbundels, foutieve hashes, ontbrekende checks en approval-patches die niet overeenkomen met de menselijke beslissing worden geweigerd.

### Actuele vrijgavestatus blijft ongewijzigd

- AI-bronmanifest: 1.189 compleet, 0 incompleet, 0 goedgekeurd, 1.189 pending.
- De acht benchmarkkandidaten zijn nog niet door de BioScope-docent afgetekend; voor alle acht staan `reviewedBy` en `reviewedAt` op `null`.
- De browserfeatureflag blijft `enabled: false`; de productie-Worker blijft uit. De evaluatie-Worker is niet gedeployed en de AI-Supabase-migratie is niet op productie toegepast.
- De echte modelbenchmark mag pas starten nadat alle acht huidige bronfingerprints inhoudelijk zijn goedgekeurd en de goedgekeurde bundels op `main` staan. De runner controleert vóór de eerste modelaanroep alle acht manifestrecords, bundelbestanden en hashes.
- Daarna moeten alle twintig modelantwoorden door twee onafhankelijke beoordelaars worden beoordeeld. De leerling-AI blijft uit totdat die volledige benchmark is geslaagd en de afzonderlijke vrijgavebeslissing is genomen.

**Huidige status:** de bronreviewvoorziening en lokale importstap zijn live. De volgende inhoudelijke actie is de menselijke broncontrole van de acht kandidaten. Geen AI-bronbundel is namens de docent goedgekeurd en er is geen echte modelaanroep uitgevoerd.


## Hervatting AI-bronreview en structurele correcties — 23 december 2026

Dit blok is leidend boven de reviewstatussen en vervolgstappen van 22 december 2026.

### Analyse van de menselijke reviewexport

- Reviewbestand: `bioscope-ai-bronreview-2026-12-22-af572c7.json`.
- De export bevat acht beslissingen: één expliciete goedkeuring (`havo-2021-t1-q01`) en zeven controle-/wijzigingsverzoeken.
- De export is **niet** geïmporteerd. De enige approval-patch uit deze export hoort bij een eerdere fingerprint en mag na onderstaande bronwijzigingen niet worden overgenomen.
- De vier getallen in een gesloten scorekaart representeren de score bij respectievelijk nul, één, twee en drie correcte antwoordposities. Voor havo 2021-I vraag 4 en vwo 2021-I vraag 20 is `[0,0,1,2]` inhoudelijk correct: 0→0, 1→0, 2→1, 3→2. De vraag heeft drie antwoordposities, niet vier. De reviewweergave en AI-bronbeschrijving maken dit nu expliciet.
- De OCR bevatte private-use-teken U+F0AD als opsommingsteken. De AI-bundelbouwer normaliseert deze en verwante PUA-bullettekens naar een normale bullet, zonder de inhoudelijke formulering te herschrijven.
- De huidige en toekomstige examenprogramma's ondersteunen nu meerdere onderbouwde eindterm-/conceptkoppelingen per vraag, met een primaire of aanvullende rol en een eigen rationale. De bestaande enkelvoudige velden blijven voor compatibiliteit aanwezig.

### Redactionele AI-broncorrecties

- Nieuw bestand: `ai-exam-bundles/editorial-overrides.json`. Deze laag wijzigt de Examenverwerker-brondata niet en wordt opgenomen in de fingerprint.
- Vwo 2021-I vraag 1: huidige koppelingen O1.1 Orgaan en O1.6 Transport; toekomstig SLO-programma ET11 Transport en ET25 structuur-eigenschap-functie. Daarmee wordt de bouw van de bloedsomloop expliciet meegenomen naast transport.
- Vwo 2021-I vraag 3: thema gewijzigd naar Regeling en homeostase; de huidige inhoudelijke koppeling is de functie van het hart als orgaan, en voor het toekomstige programma zijn ET23 Systemen en ET25 structuur-eigenschap-functie gekoppeld.
- Vwo 2021-I vraag 20: huidige koppelingen M1.2 Eiwitsynthese en M3.1 Genexpressie; het toekomstige programma is gekoppeld aan ET9. De bron legt transcriptie en translatie expliciet samen uit.
- Vwo 2024-I vraag 32: rationale verduidelijkt rond X-gebonden overerving van G6PD en de herkomst van het allel via de moeder.
- Havo 2021-I vraag 3 en vwo 2021-I vraag 1 verwijzen naar BiNaS 7e editie als een mogelijk hulpmiddel. Vwo 2021-II vraag 30 verwijst naar BiNaS 7e editie, tabel 67H1. BioScope neemt geen BiNaS-PDF, afbeelding of tabelinhoud op en stelt die niet publiek beschikbaar. De leerling gebruikt alleen een eigen of door school rechtmatig beschikbaar gesteld exemplaar. Waar geen tabelnummer met zekerheid is vastgelegd, wordt geen nummer verzonnen.
- `scripts/render-published-cv-snippets.py` maakt voor de aanvullingen bij vwo 2021-II vraag 30 en vwo 2024-I vraag 32 vraaggerichte uitsneden. De uitsnede moet de volledige relevante beoordelingsregel bewaren en ongerelateerde brief-/paginatekst weglaten. De ankerteksten worden tijdens CI tegen de werkelijke PDF gecontroleerd; bij ontbreken van een anker faalt de renderer gesloten.

### Reviewinterface: ‘Controle nodig’ is geen definitieve blokkade

- De knoptekst is nu `Controle nodig`; de interne exportwaarde `changes_required` blijft behouden om bestaande exportschema's compatibel te houden.
- Een controleverzoek zet de bron niet goed en maakt hem niet beschikbaar: de manifeststatus blijft `pending` en er ontstaat geen approval-record.
- Anders dan de oude implementatie vergrendelt een controleverzoek de checklist niet. De reviewer kan de controle vervolgen, vinkjes of notitie aanpassen en pas na afronding expliciet kiezen voor goedkeuren.
- Eerder lokaal opgeslagen beslissingen die het oude `correctionRequired`-veld bevatten, worden bij het laden gemigreerd naar deze bewerkbare status.

### Bestanden en tests in de werkbranch

Werkbranch: `ai/source-review-round2-dec23`.

- `scripts/build-ai-exam-bundles.mjs`: OCR-normalisatie, redactionele overrides, meerdere curriculumkoppelingen, expliciete score-per-aantal-correcte-posities en fingerprintbinding.
- `cloudflare/ai-exam-coach/src/index.mjs`: bronbeschrijving stuurt alle eindtermkoppelingen en naslagwerkverwijzingen mee; systeemprompt verbiedt het reproduceren of verzinnen van BiNaS-inhoud.
- `scripts/render-published-cv-snippets.py`: vraaggerichte uitsneden voor de twee gemelde officiële aanvullingen.
- `ai-exam-bundles/review.html`: bewerkbare status ‘Controle nodig’, uitgebreide rubricering en score-uitleg.
- `ai-exam-bundles/README.md`: proces, privacy en de nieuwe correcties gedocumenteerd.
- Regressietests uitgebreid in `tests/ai-exam-bundles.test.mjs`, `tests/ai-source-review-page.test.mjs` en `tests/ai-source-review-browser-test.cjs`. De publicatieworkflow luistert nu ook naar wijzigingen in `editorial-overrides.json`.

### Status, vrijgave en eerstvolgende controle

- De wijzigingen staan uitsluitend op de bovenstaande werkbranch; `main` en de live leerlingomgeving zijn niet aangepast.
- De pull request en de volledige GitHub Actions-validatie moeten nog worden gecontroleerd voordat de wijzigingen kunnen worden samengevoegd. Op het moment van deze handoverupdate is de code nog niet als CI-geslaagd aangemerkt.
- De bundels op `main` blijven 1.189 compleet, 0 incompleet, 0 goedgekeurd en 1.189 pending totdat de nieuwe bronversie opnieuw is opgebouwd en gepubliceerd.
- De acht handmatige reviews moeten na die herbouw opnieuw worden uitgevoerd op de nieuwe fingerprints. De oude export van 22 december mag niet worden gebruikt.
- De modelbenchmark blijft `not_run_real_model_output`. Er zijn geen echte modelaanroepen gedaan.
- De browserfeatureflag blijft `enabled: false`; de productie-Worker blijft uit; de evaluatie-Worker is niet gedeployed; de AI-Supabase-migratie is niet op productie toegepast.
- De leerling-AI wordt niet ingeschakeld door een succesvolle bronbouw of een geslaagde CI-run. De menselijke bronreview, twee onafhankelijke beoordelingen van twintig echte modelantwoorden, privacy-/rechtencontrole en afzonderlijke vrijgavebeslissing blijven verplichte poorten.

**Huidige werkstatus:** bronreviewfeedback geanalyseerd en structurele wijzigingen uitgewerkt op een geïsoleerde branch. Er is nog geen publicatie, brongoedkeuring, benchmarkrun of leerlingvrijgave uitgevoerd.


### Pull request en CI — 23 december 2026

- Pull request [#153 — Herstel AI-bronreview en verbeter bronbundels](https://github.com/aadpors/biologie-in-ontwikkeling/pull/153) staat open tegen `main`.
- Werkbranch: `ai/source-review-round2-dec23`.
- PR-head: `c3eee111351853767100c972fc4c552c01ef93d7`.
- Publicatieworkflow: [run 51313596364](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51313596364), workflow `Publish reviewed exams to BioScope`. Bij deze handoverupdate is de run gestart en staat hij nog in `queued`; er is dus nog geen CI-succes vastgesteld.
- De PR is nog niet samengevoegd. Wacht op de volledige uitkomst van de bundelbouw, examenfragment-rendering, AI-bundeltests, sitevalidatie en browserproeven. Bij een mislukte job moet de onderliggende fout worden hersteld voordat de PR kan worden samengevoegd.


## Definitieve bronreviewronde 2 — merge, publicatie en CI — 23 december 2026 (leidend)

Dit blok vervangt de eerdere status dat PR #153 nog openstond of dat de broncorrecties nog uitsluitend op een werkbranch stonden.

### Integratie en geverifieerde publicatie

- PR [#153 — Herstel AI-bronreview en verbeter bronbundels](https://github.com/aadpors/biologie-in-ontwikkeling/pull/153) is samengevoegd naar `main`.
- Mergecommit: `276ea93ba4d8dfccef0e9f5ea865783b2acef081`.
- De publicatieworkflow heeft daarna de gegenereerde dataset, antwoordmodelbeelden en AI-bronbundels gevalideerd en gepubliceerd in commit `52af20b14c6fe9aab622fbc5e2ebc1ebdcdc1fb5`.
- Publicatie op `main`: [workflowrun 51315773709](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51315773709) — **geslaagd**.
- Websitevalidatie op de mergecommit: [run 51315773604](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51315773604) — **geslaagd**, inclusief homepage-, leerlingaccount-, oefenset- en beheerbrowserproeven.
- Pages-build en -deployment van de gepubliceerde datasetcommit: [run 51316622484](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51316622484) — **geslaagd**.
- Examenverwerker 1.0-regressie- en Windows-startcontrole: [run 51315773638](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51315773638) — **geslaagd**, inclusief Python-/JavaScript-/examendiagnose en de Windows-start-/portable-pakketcontrole.
- De pre-mergevalidatie op de exacte code-head `df8718e1d7e1f0fcd7a1a96c61c94fa3c42ade81` was eveneens volledig groen: [AI-bundelpublicatie en -validatie 51314256610](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51314256610) en [websitevalidatie 51314256630](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51314256630) — beide **geslaagd**.

### Nieuwe bronbundels gecontroleerd

- De normale publicatieworkflow heeft alle 1.189 AI-bronbundels opnieuw gebouwd met de nieuwe redactionele laag en fingerprints. De build en browser-/datasetvalidatie zijn geslaagd.
- Actueel manifest: datasetversie `2026-12-22-af572c7`, 1.189 compleet, 0 incompleet, 0 goedgekeurd, 1.189 pending.
- Het reviewregister bevat acht kandidaatrecords, maar **geen enkele record heeft een menselijke goedkeuring**: voor alle acht staan `reviewedBy` en `reviewedAt` op `null`. Er is geen approval uit de oude export overgenomen.
- De bronfingerprints van de kandidaten zijn gewijzigd door OCR-normalisatie en redactionele rubricering. De export `bioscope-ai-bronreview-2026-12-22-af572c7.json` is daarom verouderd en mag niet opnieuw worden geïmporteerd.
- De scorekaarten bij havo 2021-I vraag 4 en vwo 2021-I vraag 20 zijn opnieuw gecontroleerd in de gepubliceerde bundels. Beide hebben drie antwoordposities en score-uitkomsten 0→0, 1→0, 2→1, 3→2.
- De private-use-OCR-bullettekens zijn in de bundeltekst genormaliseerd; de gecontroleerde antwoorden bevatten geen U+F0AD/U+F0B7/U+F0A7 meer.
- De meervoudige curriculumkoppelingen zijn in de gepubliceerde bundels aanwezig voor vwo 2021-I vraag 1, vraag 3 en vraag 20. De extra koppelingen zijn voorzien van een inhoudelijke rol/rationale.
- BiNaS is uitsluitend opgenomen als naslagwerkverwijzing: editie 7 bij de relevante vragen en tabel 67H1 waar dat expliciet is onderbouwd. Er staat geen BiNaS-PDF, afbeelding of tabelinhoud in BioScope.
- De twee officiële aanvullingen zijn als afzonderlijke vraaggerichte afbeeldingen gepubliceerd. Visuele controle bevestigt dat de aanvulling bij vwo 2021-II vraag 30 alleen de volledige beoordelingsregel over D/B en de toelichting bevat, en de aanvulling bij vwo 2024-I vraag 32 alleen de volledige relevante opmerking over alternatief R. De rest van de briefpagina is niet opgenomen.

### Reviewwerkbank en browservalidatie

- De knop heet nu `Controle nodig`; de interne exportwaarde `changes_required` blijft compatibel.
- `Controle nodig` houdt een bundel `pending`, maar is geen definitieve afkeuring en geen permanente blokkade. De reviewer kan de checklist en notitie aanpassen en daarna expliciet goedkeuren.
- De AI-bronreviewbrowserproef op de PR-head is geslaagd: acht kandidaten geladen, bronbeelden gecontroleerd, lokale goedkeurings- en controleactie/export getest, nul niet-leesverzoeken en nul browserfouten. Dit betrof uitsluitend geïsoleerde CI-testdata.
- De brede oefenmodulebrowserproef is zowel voor de bestaande module als voor de opnieuw opgebouwde module geslaagd. De publicatieworkflow heeft alle gepubliceerde vragen en contextgroepen in Chromium doorlopen.
- De websitevalidatie, AI-bronbundle-tests, model-evaluatierunner-tests en geïsoleerde Cloudflare AI-/limiettests zijn geslaagd.

### Vrijgave blijft geblokkeerd — bewust

- Er zijn **nul** menselijke brongoedkeuringen op de nieuwe fingerprints. De BioScope-docent moet alle acht actuele kandidaten opnieuw controleren op de live [AI-bronreviewpagina](https://aadpors.github.io/biologie-in-ontwikkeling/ai-exam-bundles/review.html) en een nieuwe export maken.
- De oude reviewexport is niet geldig voor de nieuwe fingerprints. De in die export opgenomen ene goedkeuring is dus niet op `main` toegepast.
- Er zijn geen echte Workers AI-modelaanroepen uitgevoerd. De benchmark blijft `not_run_real_model_output`; na brongoedkeuring moeten twintig echte modelantwoorden door twee onafhankelijke beoordelaars worden beoordeeld.
- `assets/bioscope-ai-coach-config.js` blijft `enabled: false`; de productie-Worker en evaluatie-Worker blijven niet gedeployed; de AI-Supabase-migratie is niet op productie toegepast.
- Er is geen leerling-AI vrijgegeven. Een geslaagde bronbouw, CI of Pages-deployment is nadrukkelijk geen AI-vrijgave.

**Huidige status:** de bronreviewcorrecties zijn samengevoegd en de nieuwe, fingerprintgebonden bronbundels zijn gepubliceerd. De techniek is gevalideerd; de volgende stap is uitsluitend de nieuwe menselijke bronreview van de acht kandidaten, daarna pas de echte modelbenchmark en de afzonderlijke vrijgavebeslissing.


## Aanvulling 23 december 2026 — rubricering uitsluitend op huidig CE-programma

Deze aanvulling gaat vóór op eerdere passages in deze handover waarin de actieve vergelijking tussen het CvTE-programma en het SLO-conceptprogramma vanaf 2029 als uitgangspunt wordt beschreven.

- De actieve rubriceringsbasis is voor havo en vwo de **CvTE-syllabus CE 2028, versie 2 (april 2026)**. De syllabusbestanden en de bronregistratie zijn gekoppeld in \`docs/rubricering-biologie-ce-2028.md\` en \`docs/rubricering-bronnen-2028.json\`.
- De Examenverwerker-taxonomie gebruikt de M/O/P-codes van syllabus 2028 en bewaart de oorspronkelijke officiële B–F-codes als crosswalk. Alleen CE-subdomeinen zijn beschikbaar; uitsluitend-SE-subdomeinen worden niet aangeboden.
- AI-revision: \`rubricering-ai-v4-current-ce-2028\`. De prompt gebruikt de vraag, context, antwoordopties, antwoordmodel en beoordelingscriteria. Hij onderscheidt beheersingswerkwoorden uit de syllabus van examenwerkwoorden en gebruikt deelconcepten als niveau-/detailaanduiding, niet als verplichte trefwoordenlijst.
- Historische examens 2021–2028 worden voor de actieve rubricering vergeleken met de huidige CE 2028-taxonomie. Het SLO-programma vanaf 2029 is uitgesteld en wordt niet aangeboden, gevalideerd of gepubliceerd.
- De 1.189 eerder beoordeelde vraagrecords zijn overgezet naar de CE 2028-taxonomie op basis van de ongewijzigde officiële code- en conceptkoppelingen. Per record staat \`revalidation_status\` op \`carried_forward_from_previous_current_framework; detailed_review_against_2028_specifications_pending\`. Dit is dus een gecontroleerde overgang van de bestaande indeling, **geen afgeronde inhoudelijke herbeoordeling van alle 1.189 vragen aan de gedetailleerde specificaties van 2028**. Twee vragen zijn als \`no_direct_match\` behouden.
- De oude \`from2029\`-velden in \`scripts/exam-programme-rubricering.json\` zijn uitsluitend archiefmetadata (\`active: false\`, \`retained_for_archive: true\)). De oefendatasetbouwer neemt ze niet meer over in \`classification.programmes\`.
- De publicatiebouwer controleert de huidige CE-koppeling tegen de actieve 2028-taxonomie en levert de officiële codes mee. De AI-bronbundels tonen alleen de huidige CvTE-rubricering.
- De oorspronkelijke PDF-binaries zijn daadwerkelijk in GitHub gearchiveerd onder `docs/bronnen/`. De SHA-256-controlesommen zijn vóór commit exact geverifieerd; `docs/rubricering-bronnen-2028.json` registreert paden, hashes en versies.

**Vervolg:** gebruik deze werkinstructie voor nieuwe of opnieuw te beoordelen vragen. Plan daarna een inhoudelijke herbeoordeling van de overgezette 1.189 records, met bijzondere aandacht voor de specifieke deelconcepten, beheersingsniveaus, contextgebieden en het bewijs uit het correctievoorschrift. Zet het 2029-programma pas weer op de agenda wanneer de overgang daadwerkelijk voorbereid moet worden.

Vwo-bronnuance: tabel 1.4 (pagina 8) en hoofdstuk 3 (pagina 16) gebruiken de namen van A15 en A16 in omgekeerde volgorde. Een A15/A16-koppeling wordt daarom niet automatisch toegekend; bij relevante vragen is menselijke controle vereist.

Havo-bronnuance: op pagina 27 noemt de kop van P4.4 `(F2.1)`, dezelfde verwijzing als P4.1. Bijlage 3 bevestigt de officiële subdomeincrosswalk P4 → F2. Houd P4.4 als specificatiecode en F2 als officiële code aan; leid geen officiële F2.4-code af.

## Aanvulling 23 december 2026 — CE 2028-rubricering samengevoegd en gepubliceerd

**Definitieve GitHub-status**
- PR [#157](https://github.com/aadpors/biologie-in-ontwikkeling/pull/157) is samengevoegd in commit \`4771d03964470510749e4f51c82ad4eebf665064\`.
- De Examenverwerker-, website-, dataset- en browsercontroles zijn geslaagd.
- De dataset en 1.189 AI-bronbundels zijn automatisch gepubliceerd in commit \`4d2e5fb568013941767175e7071f0d943562b440\`.
- GitHub Pages-deployment voor deze publicatie is geslaagd (run \`51428870574\`).

**Actieve rubricering**
- AI-revision: \`rubricering-ai-v5-source-specifications-ce-2028\`.
- De AI ontvangt de uit de PDF's geëxtraheerde letterlijke specificaties en eindtermteksten voor havo en vwo, naast de taxonomie met M/O/P-codes, officiële B–F-crosswalk en deelconcepten. Bronbestand, SHA-256 en pagina's worden meegestuurd.
- Per nieuwe koppeling moet de AI \`specification_ref\`, \`mastery_level\` en \`mastery_verb\` leveren. De normalisatie valideert de vorm van de verwijzing, het niveau en het werkwoord. Domein A gebruikt de A-code, \`mastery_level=vaardigheid\` en \`mastery_verb=n.v.t.\`.
- Havo P4.4 behoudt specificatiecode P4.4 en officiële subdomeincode F2; de afwijkende koptekst F2.1 is als bronfout geregistreerd. Vwo A15/A16 blijft een menselijk controlepunt.

**Gepubliceerde data**
- De actuele oefendataset bevat 1.189 vragen: havo 630, vwo 559. Er zijn 1.187 eindtermkoppelingen en twee gemotiveerde \`no_direct_match\`-beslissingen.
- Alle 1.189 records gebruiken de actieve frameworks \`havo-current-ce-2028\` of \`vwo-current-ce-2028\`. Geen enkel gepubliceerd record bevat een actief \`from2029\`-veld.
- De 1.189 bestaande vraagkoppelingen zijn overgezet uit de vorige actieve taxonomie. Voor alle 1.189 staat \`detailed_2028_review=pending\`; \`specification_ref\`, \`mastery_level\` en \`mastery_verb\` zijn nog niet ingevuld. Dit is dus een overgang van bestaande rubriceringen, geen afgeronde detailherbeoordeling.
- AI-bronbundelmanifest: 1.189 compleet, 0 goedgekeurd, 1.189 pending, 0 incompleet. De nieuwe actieve bundels bevatten alleen de huidige CvTE-rubricering. De oude SLO-koppelingen blijven uitsluitend in archiefbestanden.

**Volgende inhoudelijke stappen**
1. De 1.189 overgezette rubriceringen opnieuw inhoudelijk beoordelen tegen de exacte 2028-specificatierijen, inclusief beheersingsniveau en handelingswerkwoord. Prioriteit bij A15/A16 vwo, de specificatienauwkeurigheid van M/O/P en de twee niet-match-beslissingen.
2. De AI-bronbundels inhoudelijk laten beoordelen door de bevoegde docent en alleen expliciet goedgekeurde beslissingen importeren. De manifeststatus blijft pending totdat die menselijke review is afgerond.
3. Pas daarna eventuele benchmark/modelvrijgave uitvoeren. Een geslaagde build of publicatie activeert geen leerling-AI en geldt niet als menselijke goedkeuring.


## Aanvulling 23 december 2026 — herbeoordeling havo 2021 t1 vragen 8–12

De contextgroep **“Groenten telen op Mars”** (HA-1018-a-21-1, vragen 8–12) is in de centrale rubricering opnieuw beoordeeld aan de hand van de havo-syllabus CE 2028 versie 2, contextfragmenten pagina 5–7, de vraagbeelden en het officiële correctievoorschrift.

- Q8: A5 Onderzoeken; A5.5 en A5.6; domein-A-notatie \`specification_ref=A5\`, vaardigheid/n.v.t.
- Q9: M2.3, specificaties 4 en 9; fotosynthese en temperatuur-afhankelijke enzymwerking.
- Q10: M2.3, specificatie 5; assimilatie en vorming van organische bouwstoffen.
- Q11: P1.2, specificaties 1 en 2; processen in de stikstofkringloop.
- Q12: primair P1.2 (specificaties 1 en 2); daarnaast één alternatieve M2.3-koppeling (specificaties 6 en 9) voor de door het correctievoorschrift geaccepteerde routes via lage O2 of hoge CO2/bodemverzuring. De kandidaat hoeft slechts één passende uitlegroute te geven.

De vijf centrale records zijn opgeslagen met rationale, bewijs, specificatieverwijzing, beheersingsniveau en handelingswerkwoord. Voor Q12 is de aanvullende M2.3-koppeling nadrukkelijk als alternatieve route gemarkeerd. Deze updates zijn nog geen goedkeuring van de vijf AI-bronbundels en wijzigen de afzonderlijke Examenverwerker-rubriceringsstap niet.


## Aanvulling 23 december 2026 — herbeoordeling havo 2021 tijdvak 1 vragen 13–18

De contextgroep **“Galstenen”** (HA-1018-a-21-1, vragen 13–18) is inhoudelijk opnieuw beoordeeld met de havo-syllabus CE 2028 versie 2, contextfragmenten pagina 8–9, vraagbeelden en officiële antwoordmodellen.

- Q13: A8.1 (CT-scan/visuele informatie interpreteren); geen niet-getoetste lever-eindterm toegevoegd.
- Q14: primair O1.6.3 (ijzer in bloedplasma en hergebruik voor hemoglobine); aanvullende A8.1-koppeling voor het lezen van de gelabelde organenafbeelding.
- Q15: O1.4.1 en O1.4.3 (afvoergang/verteringsorgaan en verteringsenzym trypsinogeen).
- Q16: O1.6.1 (kortste route van leverader naar huid; CV-volgorde 5–9–8–3–7–1).
- Q17: O1.5.3 (uitscheidende rol van de nieren; ultrafiltratie).
- Q18: O1.4.3 (minder emulgering door galtekort en daardoor minder effectieve vetvertering door lipase).

De zes centrale records bevatten nu rationale, bewijs en specifieke syllabusrijen. Deze classificaties zijn niet hetzelfde als een menselijke bronbundelgoedkeuring en maken de afzonderlijke Examenverwerker-rubriceringsstap niet automatisch compleet.


## Aanvulling 23 december 2026 — havo 2021 t1 vragen 19–28 en contextscheiding

De havo 2021 t1-groep **“Verdachte chrysanten”** omvat vragen 19–25. Vanaf pagina 14 begint een nieuw contextkopje **“Zeeslak maakt pijnstiller”**, dat bij vragen 26–28 hoort. De oude contextselectie voor vraag 19 overlaptte onjuist met vraag 26. Dit is niet opgelost door de brondata te herschrijven: een publicatie-override per selectie-ID splitst de groepen en kent de contexttitels expliciet toe. De publicatievalidator controleert deze grens op exact vraagniveau.

Nieuwe detailrubriceringen:
- Q19 P4.3.2 kunstmatige selectie/veredeling;
- Q20 M8.2.2 mutagene factoren;
- Q21 M3.2.3 genexpressie bij celdifferentiatie;
- Q22 M7.1.1 erfelijke eigenschap en genotype/fenotype;
- Q23 A5.5 gecontroleerde onderzoeksopzet;
- Q24 M8.1.1 DNA als drager van genetische informatie/nucleotidenvolgorde;
- Q25 M8.1.3 verwantschap uit DNA-analyse, met aanvullend A8.1 voor interpreteren van de DNA-fingerprintafbeelding;
- Q26 M3.1.1 relatie RNA en eiwit (17 aminozuren = 51 nucleotiden);
- Q27 A13 evolutionair denken bij plaatsing op een evolutionaire stamboom;
- Q28 O2.3.2 neurale signaalverwerking (CV-volgorde 2–3–1–4; stap 1 wordt eerst beïnvloed).

De tien records zijn centraal opgeslagen en gemarkeerd als inhoudelijk herbeoordeeld tegen de CE 2028-specificaties. Het havo 2021 t1-examen heeft nu 28 zulke records (vragen 1–28). De afzonderlijke AI-bronbundels moeten nog menselijke review krijgen; centrale rubricering keurt die bundels niet automatisch goed.


## Aanvulling 23 december 2026 — havo 2021 t1 vragen 29–33 “Zombieplanten”

De groep “Zombieplanten” is opnieuw beoordeeld tegen de havo-syllabus CE 2028 versie 2:
- Q29 M2.3.4 en M2.3.5: fotosynthese en assimilatieproducten leveren de stoffen waarvan fytoplasma's profiteren; bloem-/vruchtvorming kan deze stoffen juist verbruiken.
- Q30 O1.1.1: bastvaten als weefsel met een gezamenlijke transportfunctie. O1.6 is hier niet juist, omdat de havo-specificaties daarvan de menselijke bloedsomloop betreffen. A8.1 is aanvullend voor het uitlezen van de gelabelde bladdoorsnede.
- Q31 P3.1.1: interactie tussen organismen; mutualisme omdat beide voordeel hebben.
- Q32 A5.8: onderzoeksresultaat herkennen dat de hypothese bevestigt.
- Q33 M3.1.1: relatie tussen DNA, RNA en eiwit; minder RNA van bloemgenen en minder bijbehorende eiwitten.

De vijf centrale records zijn opgeslagen met onderbouwing en bronbewijs. Havo 2021 t1 telt nu 33 detailherbeoordeelde vragen (Q1–33). De contextscheiding tussen chrysanten (19–25) en zeeslak (26–28) wordt nog via de actuele publicatieworkflow bevestigd.


## Aanvulling 23 december 2026 — havo 2021 t1 vragen 34–36 “18p-tetrasomie”

De contextgroep “18p-tetrasomie” (Q34–36) is opnieuw beoordeeld tegen de havo-syllabus CE 2028:
- Q34 M8.2.1: chromosomale mutatie; karyotype 47, XX, +i(18p).
- Q35 O1.6.1: werking van de bloedsomloop; stroom van de linkerboezem naar rechterboezem en hogere longbloeddruk.
- Q36 M2.3.9: lage pH remt de werking van speekselamylase in de maag.

De drie centrale records zijn inhoudelijk herbeoordeeld met bronbewijs. De centrale havo 2021 t1-rubricering omvat nu Q1–36.


## Aanvulling 23 december 2026 — havo 2021 t1 vragen 37–43 “Vleermuizen bedreigd!”

De laatste contextgroep is opnieuw beoordeeld tegen de havo-syllabus CE 2028:
- Q37 P1.1.2: producenten vormen het ontbrekende trofische niveau in de energiestroom;
- Q38 M2.3.6: vaker ontwaken verhoogt de dissimilatie/vetverbranding;
- Q39 A5.5: controlegroep krijgt fysiologische zoutoplossing zonder schimmel;
- Q40 A8.7: het verband tussen ontwakingsfrequentie en temperatuurpieken bepalen (antwoord B);
- Q41 A5.8: conclusie uit veldwaarnemingen en experiment: EUPd niet, NAPd wel mogelijk verantwoordelijk voor massale sterfte;
- Q42 O3.1.2 en O3.1.3: aangeboren fagocytose actief, specifieke B-cel/antistofreactie niet;
- Q43 M7.1.1: verworven immuniteit wordt niet aan nakomelingen doorgegeven.

De zeven centrale records zijn opgeslagen met exacte specificaties, rationale en correctievoorschriftbewijs. Daarmee zijn alle 43 vragen van havo 2021 tijdvak 1 centraal detailherbeoordeeld tegen CE 2028. De datasetpublicatie en menselijke AI-bronreview blijven afzonderlijke vervolgstappen.


## Aanvulling 24 december 2026 — detailherbeoordeling havo 2021 tijdvak 2 vragen 1–30

De eerste dertig vragen van havo 2021 tijdvak 2 zijn opnieuw beoordeeld tegen de CvTE-syllabus biologie havo 2028 versie 2, met de originele opgaven, bijbehorende contextfragmenten en het officiële correctievoorschrift.

De contextgroepen:
- **Bionisch oog** — vragen 1–6;
- **Zilte landbouw** — vragen 7–13;
- **De Mont Blanc: adembenemend** — vragen 14–18;
- **Modificatie van malariamuggen** — vragen 19–22;
- **Klimaat en hommel-evolutie** — vragen 23–27;
- **Zwemmerseuk** — vragen 28–30.

Detailrubricering:

| Vraag | CE-specificatie | Inhoudelijke beslissing en bewijs |
|---:|---|---|
| 1 | O2.3.1 | Eerste symptoom van retinitis pigmentosa door afsterven van staafjes: slecht zien in schemerdonker (C). |
| 2 | M7.1.4 | Stamboom gebruiken om recessieve overerving en het niet-X-chromosomale karakter aan te tonen. Het correctievoorschrift kent afzonderlijk een punt toe voor beide conclusies. |
| 3 | O2.3.1 | Herkennen van de cellaag waarvan de lichtdetectors de functie overnemen (S). |
| 4 | O2.3.1 en O2.3.2 | Functie/drempel van fotoreceptoren, signaaloverdracht naar zenuwcellen en plaats van de chip bij de gele vlek. Correctievolgorde: onjuist, juist, juist. |
| 5 | O2.3.2 | Lokaliseren waar het beeld wordt gevormd: de grote hersenen (A). |
| 6 | A5.5 | Beschrijven van een controlegroep waarin dezelfde test zonder werkend bionisch oog wordt uitgevoerd. |
| 7 | M2.2.2 | Bodemvocht is hypertoon ten opzichte van het wortelcelvocht; tijdens uitdrogen wordt de osmotische waarde in de wortelcellen hoger (A). |
| 8 | A11.2 | Vorm-functie-denken: minder huidmondjes per cm², dikkere cuticula en kleiner bladoppervlak ten opzichte van bladinhoud beperken verdamping. |
| 9 | M2.1.3 | Zoutionen worden opgeslagen in de vacuole (C). |
| 10 | A8.1, A8.6 en A8.7 | Gegevens uit tabel en grafiek halen, relatie tussen Zmax en opbrengstdaling gebruiken en Z50% berekenen. Z50% = Zmax + 50 / opbrengstdaling per dS/m. Broccoli heeft de hoogste Z50% (circa 14,3 dS/m; B). |
| 11 | P1.2.2 | Processen in de stikstofkringloop benoemen: P stikstofbinding/-fixatie, Q ammonificatie, R nitrificatie. |
| 12 | P3.2.3 | Uitleggen waarom kunstmest minder duurzaam is dan groenbemesters. Het correctievoorschrift accepteert onder meer energiegebruik bij productie, eutrofiëring, fossiele brandstoffen voor transport en eindige grondstoffen. |
| 13 | A5.8 | Op grond van onderzoeksgegevens conclusies trekken. De drie uitspraken over biomassadaling, stikstofopname en knolletjesbacteriën zijn volgens het correctievoorschrift alle drie niet juist. Geen extra A8-koppeling: het gaat om de conclusie uit een uitgevoerd onderzoek, niet om losse grafiekvaardigheid. |
| 14 | O1.3.3 | Longventilatie: bij diepe inademing trekken halsspieren, buitenste tussenribspieren en middenrifspieren samen; binnenste tussenribspieren en buikspieren niet (1, 2 en 4 wel; 3 en 5 niet). |
| 15 | O2.2.2 | Doelorgaanrespons op ADH: water gaat van de verzamelbuisjes naar de nierhaarvaten (D). |
| 16 | A8.8 | De invloed van een formulevariabele op een biologisch proces toelichten: bij grotere diffusieafstand wordt de diffusiesnelheid kleiner (B). |
| 17 | O2.3.3 | De neurale regelkring van de longventilatie invullen met ademcentrum, ademhalingsspieren en chemoreceptoren en met de juiste stimulerende/remmende tekens. |
| 18 | O2.3.2 | Signaalverwerking in het zenuwstelsel: stoffen zoals dopamine die impulsoverdracht tussen zenuwcellen verzorgen zijn neurotransmitters. |
| 19 | P3.1.1 | Interactie/voedselrelatie tussen organismen: bij de genoemde commensale relatie heeft alleen de malariaparasiet voordeel. |
| 20 | M2.1.3 | Kenmerken van eukaryote cellen: de malariaparasiet heeft geen celwand of grote centrale vacuole; voor onderscheid met bacteriën gelden kern, mitochondrium, golgi-apparaat of ER als kenmerken. |
| 21 | M7.1.4 | Kruisingsschema van gemodificeerde RR-mug en gewone rr-mug: ouderlijke geslachtscellen R en r, zygote Rr, na modificatie RR en geslachtscellen van de nakomeling R. |
| 22 | P3.1.1 | Ecologisch voordeel van niet uitroeien van muggen: voedselbron voor vogels, bestuiving of behoud van voedselweb/biodiversiteit. |
| 23 | A7.5 | Een geschikte modelweergave selecteren: bij een hommel met lichaamstemperatuur 32 °C daalt het energieverbruik wanneer de omgevingstemperatuur stijgt maar onder 32 °C blijft; correct diagram 3. |
| 24 | A11.1 | Van lichaamsvorm naar functie redeneren: de grotere hommel heeft een relatief kleiner oppervlak ten opzichte van volume en verliest daardoor relatief minder warmte. |
| 25 | P1.3.2 | Biotische factoren en ecosysteemdynamiek: voorbeelden zijn toegenomen concurrentie, andere ziekteverwekkers, nieuwe predatoren of exoten. |
| 26 | P4.2.1 en P4.3.1 | Genetische variatie door mutatie/recombinatie en vaker optredende natuurlijke selectie bij een korte generatietijd verklaren samen een snellere aanpassing. |
| 27 | P4.3.1 | Minder bezoek aan bloemen met lange bloembuis leidt tot minder bestuiving/bevruchting, minder van deze planten en selectievoordeel voor hommels met een kortere zuigsnuit. |
| 28 | O1.6.1 | Route door de bloedsomloop: cercarie bereikt de longen via de rechterharthelft; volwassen platworm bereikt darmweefsel via de mesenteriale slagader (C). |
| 29 | O1.4.4, met aanvullend M2.3.5 | Beschadigd darmweefsel vermindert opname van voedingsstoffen; herstel van darmepitheel vraagt bouwstoffen. De tweede koppeling is een afzonderlijke, door het correctievoorschrift geaccepteerde uitlegroute. |
| 30 | A5.9 | Onderzoeksuitvoering en -uitkomsten evalueren: meerdere watermonsters verhogen betrouwbaarheid; een unieke nucleotidevolgorde verhoogt validiteit (B). |

De centrale records bevatten per vraag een onderbouwde rationale, bewijs uit opgaven/context en correctievoorschrift, specificatieverwijzing, beheersingsniveau en handelingswerkwoord. Voor domein-A-koppelingen blijft de vaste notatie gelden: A-code, mastery_level=vaardigheid, mastery_verb=n.v.t. Bij Q10, Q16 en Q23 wordt domein A gekoppeld omdat het selecteren van de juiste modelweergave, het werken met gegevens of het interpreteren van een formulevariabele zelf wordt getoetst; bij Q13 is A5.8 de passende onderzoeksvaardigheid.

### Tiende inhoudelijke batch — havo 2022 tijdvak 2, context IJzertekort in de topsport (24 december 2026)

- Eerste gecontroleerde vraag van het volgende examen: `havo-2022-t2-q01`.
- BiNaS `83E` (transport van gassen in het bloed): de tabel toont de binding van zuurstof aan hemoglobine in rode bloedcellen en de afgifte van zuurstof in de weefsels.
- BiNaS `68A` (overzicht dissimilatie van glucose): de tabel laat zien dat zuurstof nodig is bij de aerobe dissimilatie/oxidatieve fosforylering in mitochondriën.
- Twee hints volgen de vereiste redeneerstappen: (1) minder hemoglobine betekent minder zuurstoftransport naar de spieren; (2) minder zuurstof beperkt de aerobe dissimilatie en de energie/ATP-productie.
- De beoordelingsnotitie bewaakt de twee afzonderlijke scorepunten uit het CV. De ferritineformule uit de context is niet als aparte tabelverwijzing opgenomen, omdat vraag 1 specifiek het effect van een verlaagd hemoglobinegehalte laat verklaren.
- De BiNaS-PDF, scans en tabelinhoud zijn niet naar GitHub of Cloudflare gekopieerd.

Voortgang centrale detailherbeoordeling: **73 van 1.189 vragen voltooid; 1.116 nog open**. Dit omvat havo 2021 tijdvak 1 vragen 1–43 en havo 2021 tijdvak 2 vragen 1–30. De resterende vragen van havo 2021 tijdvak 2 (Q31–42) zijn nog niet herbeoordeeld. De detailreview van centrale rubricering is geen menselijke goedkeuring van de afzonderlijke AI-bronbundels.


## BiNaS-verwerkingsstraat ingericht — 24 december 2026

**Nieuwe bestanden en commits**
- `scripts/build-binas-reference-index.mjs`: generator op basis van het actuele AI-bundelmanifest en `editorial-overrides.json` (commit `b4565a5ca53c387d7b58c8f8d9a5c50b5483a65c`).
- `ai-exam-bundles/binas-reference-index.json`: eerste automatisch gegenereerde tabelindex (commit `bec66fbd8b74abc30863b5c9de8245bc599c7383`).
- `ai-exam-bundles/binas-review-progress.json`: hervatbare statusregistratie voor alle 1.189 examenvragen (commit `bb8ffeb4fe10e87ba3b3525ce90e32e03e719e71`).
- `ai-exam-bundles/README.md`: workflow, statusbetekenissen en privacy-/reviewafspraken gedocumenteerd (commit `d28630e959676a2b463074bc36ac41a531732412`).

**Startinventaris**
- 34 unieke BiNaS-tabel-ID's in het register, uit 31 bestaande examenvragen.
- 46 vragen hebben al voorbereide hints; deze zijn gemarkeerd als `prepared_hints_need_review`, niet als geverifieerd.
- 31 vragen met bestaande tabelverwijzingen staan op `existing_reference_needs_verification`.
- 1.158 vragen zonder geregistreerde BiNaS-verwijzing staan op `not_started`.
- 0 vraagverwijzingen zijn door deze automatisering als inhoudelijk geverifieerd of gevalideerd aangemerkt.
- De index bevat geen BiNaS-tabelinhoud, afbeeldingen, PDF's of overgenomen waarden. Tabeltitels blijven leeg totdat ze aan het privé-exemplaar zijn gecontroleerd.

**Werkwijze hervatten**
Voer vanuit de repository-root `node scripts/build-binas-reference-index.mjs` uit. Het script behoudt eerder ingevulde reviewstatus, datum, reviewer en notities, en voegt nieuwe manifestvragen toe. Controleer altijd de JSON-diff voordat deze wordt vastgelegd. De inhoudelijke volgende batch vereist toegang tot het eigen BiNaS 7-exemplaar en de relevante originele examenvraag/context/CV; zonder dat materiaal geen status `reference_verified` of `validated` toekennen.


### BiNaS-batch vervolg — havo 2022 tijdvak 2, vragen 2–3 (24 december 2026)

- De private BiNaS 7-PDF is vanuit de bibliotheek opgehaald; het bestand blijft uitsluitend in de privéwerkomgeving en is niet naar GitHub of Cloudflare gekopieerd.
- `havo-2022-t2-q02` (bloedwaarden bij ijzertekort): twee vraaggerichte hints voorbereid rond het interpreteren van erytrocyten, hemoglobine en ferritine. De contextgegevens zijn de directe bron; geen passende BiNaS-tabel gevonden die deze specifieke combinatie van meetwaarden rechtstreeks ondersteunt.
- `havo-2022-t2-q03` (genexpressie Dmt1/ferroportine): twee hints voorbereid over de functie van beide transporteiwitten en het redeneren vanuit ijzerregulatie. Algemene BiNaS-informatie over genexpressie is geen directe tabelbron voor deze specifieke regulatie; daarom geen tabelnummer toegevoegd.
- De hints en voorlopige tabelbeslissingen zijn opgeslagen in `editorial-overrides.json` (commit `5520f3b918b59a37dc0ea5c02a52f71e635e6779`). De hervatbare statusregistratie is bijgewerkt (commit `12d79f864329e7dfed670daa35325ed5cede3a93`): beide vragen staan op `hints_drafted`, nog niet gevalideerd of goedgekeurd voor leerlingpublicatie.
- Q4 uit de contextgroep `Avocado` is de volgende kandidaat. De correctiecriteria noemen natriumionen, osmotische waarde, waterretentie en vaatverwijding; een mogelijke tabelkoppeling met water-/zoutregulatie moet eerst visueel in BiNaS 7 worden bevestigd.
- De BiNaS-PDF, scans en tabelinhoud zijn niet opgenomen in de repository. De bestaande automatische index/statusgenerator is niet opnieuw uitgevoerd; controleer de JSON-diff voordat een volgende gegenereerde indexupdate wordt vastgelegd.

- `havo-2022-t2-q04` (Avocado, natrium/vocht/bloeddruk): BiNaS 7 tabel `85D` (Osmoregulatie) visueel gecontroleerd. De tabel verbindt Na+-reabsorptie, waterreabsorptie, osmotische waarde en bloeddruk; daarnaast is de tegengestelde invloed van vaatverwijding als lagere vaatweerstand apart in de hint uitgewerkt. Twee hints toegevoegd. De verwijzing staat als `reference_verified` in de voortgangsregistratie, maar de hints zijn nog niet gevalideerd voor leerlingpublicatie.
- Index bijgewerkt met tabel 85D en vraag `havo-2022-t2-q04` (commit `79021b797c467ad042cf2fd5a7b50f0d89e675f6`). Overrides commit `c8a7ca466b43683a51e567edaee1245b540ac299`; statuscommit `94d2bfb3b36ce104ae65d0b7b53d0aa6b429c7fa`.

- `havo-2022-t2-q05` (Avocado, nierfunctie/natriumuitscheiding): BiNaS 7 tabellen `85C` (Concentratieveranderingen in een niereenheid, nefron) en `85D` (Osmoregulatie) visueel gecontroleerd op de beschikbare privépagina's. Beide ondersteunen nefrontransport en natrium-/waterregulatie. Twee hints voorbereid: eerst transport in de verschillende nefrondelen volgen, daarna hormonale regeling van Na+-reabsorptie en waterretentie koppelen aan de gevraagde locatie/functie. Overrides commit `20b09be3b5d3dbf23b079445d4efe0fe07f52ed4`; voortgang commit `2ac6bea8345280bd07f429664874c289b2dfec00`; index commit `8bd72eec9e6b0ec401d47001e183e1a8b43e3235`.
- Reviewbeperking: het vraagbeeld van Q5 is in deze batch niet tekstueel uitgelezen. De tabelinhoud is visueel gecontroleerd, maar de precieze aansluiting van hints op de vraagstelling en antwoordoptie moet nog worden getoetst voordat `validated` wordt toegekend of hints leerlinggericht worden vrijgegeven.

- `havo-2022-t2-q06` (Avocado, elasticiteit bloedvatwanden): twee hints voorbereid over de relatie tussen elasticiteit, drukverandering en de functie van verschillende typen bloedvaten. Geen directe BiNaS 7-tabel gevonden die elasticiteit van vaatwanden vergelijkt. Tabel 84E1 toont bloeddrukverloop in het bloedvatenstelsel, maar is niet als directe bron gebruikt. Overrides commit `74ef837fca0b154763f789f99a2363bcb454a63a`; voortgang commit `5425d618c01e8c2a72ffe6d36bfc7b00ec5470bf`.
- Voor Q5 en Q6 geldt: vraagbeelden niet tekstueel uitgelezen in deze stap; hints zijn op de classificatie en CV-informatie afgestemd maar exacte vraagformulering moet nog worden gecontroleerd. Beide staan als `hints_drafted`, niet gevalideerd.


### Zevende inhoudelijke stap — havo 2022 tijdvak 2, context Avocado, vraag 7 (24 december 2026)

- `havo-2022-t2-q07` is als volgende kandidaat opgehaald. Metadata-classificatie koppelt de vraag aan M2.3 (assimilatie en dissimilatie) en beschrijft het onderwerp als omgevingsfactoren die kieming en groei van een avocadopit beperken.
- Het officiële antwoordmodel bevat drie wel/niet-posities (`wel, wel, niet`), maximaal 2 punten. De precieze drie beweringen zijn nog niet uit het vraagbeeld uitgelezen; daarom zijn geen hints of BiNaS-tabelnummers toegevoegd.
- Voorlopig geen directe BiNaS-koppeling bekend. Dit is nog geen inhoudelijk afgeronde beoordeling en geen `no_binas_needed`-status. De vraag blijft `not_started` met expliciete notitie dat eerst de exacte vraagtekst moet worden gecontroleerd.
- De vraag- en CV-afbeeldingen blijven op hun bestaande repositorylocatie; er is geen BiNaS-materiaal gekopieerd of gepubliceerd.


### BiNaS-batch vervolg — havo 2022 tijdvak 2, vragen 8–9 (24 december 2026)

- Q8 (*Avocado*, Phytophthora): de bundel koppelt de vraag aan A16 en het classificeren van Phytophthora als heterotrofe eukaryoot. Het CV bevat drie juist/onjuist-posities (onjuist, onjuist, juist; maximaal 2 punten). De exacte vraag- en contextafbeeldingen zijn niet inhoudelijk gelezen. Er is daarom geen BiNaS-tabel of hint toegevoegd; de vraag blijft `not_started`.
- Q9 (*Avocado*): de classificatie en CV-samenvatting gaan over zuurstoftekort bij waterverzadiging en verminderde dissimilatie in wortelcellen. Twee conceptuele hints zijn als concept toegevoegd, met een voorlopige verwijzing naar BiNaS 7 tabel 68A (dissimilatie van glucose). De exacte vraag- en contextafbeeldingen zijn nog niet inhoudelijk gelezen; daarom staat de vraag op `hints_drafted` / `drafted_need_review` en is de tabelkoppeling niet gevalideerd.
- Overrides commit: `e2677571dccaa61bb1ae667a22ef89b04a2149f2`; voortgangscommit: `28a41d0c081573d671c81138f6f493c615204e48`.
- BiNaS 7-PDF, scans en tabelinhoud zijn niet naar GitHub of Cloudflare gekopieerd. Volgende stap: Q9 pas definitief beoordelen na controle van de originele vraag/context; daarna Q10.


### BiNaS-batch — havo 2022 tijdvak 2, vragen 10–12 (24 december 2026)

- Q10 (*Avocado*, transport in planten): conceptuele hints opgesteld voor onderscheid tussen houtvaten en bastvaten. Voorlopige BiNaS-verwijzing 81E, aansluitend bij bestaande indexomschrijving transportweefsel in planten. CV: antwoord D, 2 punten. Exacte vraag/contextafbeeldingen niet visueel gecontroleerd; geen definitieve validatie.
- Q11 (*Avocado*, erfelijke resistentie): twee redeneerstappen opgesteld rond de herkomst van erfelijke informatie in zaad en de vatbaarheid van de bloemdragende plantendelen. Geen directe BiNaS-tabel geforceerd. CV-kern: nee; de erfelijke eigenschappen worden bepaald door delen met bloemen die vatbaar zijn, dan wel alleen niet-resistente genen worden doorgegeven. Exacte vraag/contextafbeelding niet visueel gecontroleerd.
- Q12 (*Borstvoeding*, celdifferentiatie/genexpressie): conceptuele hints opgesteld over differentiële genexpressie. Voorlopige BiNaS-verwijzing 71F op basis van bestaande indexomschrijving regeling van transcriptie/genexpressie. CV: antwoord A, 1 punt. Exacte vraag/contextafbeeldingen niet visueel gecontroleerd.
- Overrides commit: `8650c085a4903eff5e527e2fc91fdfa4defd58f8`; voortgangscommit: `c1c1ac7edbb6605550d3e999f2dd37e9616d595c`.
- Alle drie staan op `hints_drafted` / `drafted_need_review`, niet gevalideerd. BiNaS 7-PDF, scans en tabelinhoud zijn niet naar GitHub of Cloudflare gekopieerd.
- Volgende stap: Q13 en Q14. Bij herbeoordeling Q10/Q12 de volledige vraag en context naast de genoemde tabel leggen; Q11 controleren op mogelijke ondersteunende verwijzing zonder een tabel te forceren.


### Tiende inhoudelijke batch — havo 2022 tijdvak 2, vragen 13–20 (24 december 2026)

- Acht vragen uit twee contextgroepen zijn voorzien van twee opeenvolgende conceptuele hints per vraag (16 hints totaal):
  - `havo-2022-t2-q13` — borstvoeding: oxytocine via het bloed en het onderscheid tussen endocriene en exocriene klierafgifte; officieel antwoord B.
  - `havo-2022-t2-q14` — positieve en negatieve terugkoppeling bij melkafgifte; officieel antwoord A.
  - `havo-2022-t2-q15` — passieve natuurlijke immuniteit door antistoffen uit moedermelk; officieel antwoord D.
  - `havo-2022-t2-q16` — oligosachariden en darmmicro-organismen; CV-volgorde: juist, juist, onjuist.
  - `havo-2022-t2-q17` — verkorte verblijfsduur in de dikke darm en verminderde waterresorptie; 1 punt.
  - `havo-2022-t2-q18` — biologisch soortbegrip, vruchtbare nakomelingen en genetische verschillen; 1 punt.
  - `havo-2022-t2-q19` — zuurstofgehalte en prooidiepte als selectiefactoren bij Yangtze-bruinvissen; officieel antwoord C.
  - `havo-2022-t2-q20` — ADH, waterbalans en urineconcentratie bij dieren in zoet en zout water; officieel antwoord D.
- De hints zijn uitsluitend conceptueel voorbereid op basis van de classificatierationale en beschikbare CV-tekst. De exacte vraag- en contextafbeeldingen zijn in deze ronde niet visueel uitgelezen. Daarom blijven alle acht op `hints_drafted` / `drafted_need_review` en is geen vraag als gevalideerd gemarkeerd.
- Er zijn bewust geen BiNaS-tabellen toegevoegd: de exacte vraagformulering moet eerst tegen de relevante BiNaS-tabellen worden gecontroleerd. De volledige BiNaS en eventuele scans zijn niet naar GitHub of Cloudflare gekopieerd.
- De volgende reviewronde moet eerst de beeldcontrole van deze acht vragen afronden; daarna kan worden doorgegaan met vraag 21 en verder.


### Volgende inhoudelijke batch — havo 2022 tijdvak 2, vragen 21–28 (24 december 2026)

- Acht vragen uit drie contextgroepen zijn voorzien van twee conceptuele hints per vraag (16 hints totaal):
  - `havo-2022-t2-q21` — kleine populatie, beperkte genetische variatie, inteelt en recessieve afwijkingen; CV 2 punten.
  - `havo-2022-t2-q22` — overeenkomstige abiotische omstandigheden in de mond en samenstelling van het speekselmicrobioom; CV 1 punt.
  - `havo-2022-t2-q23` — grafiekkeuze en informatievaardigheden; CV antwoord D.
  - `havo-2022-t2-q24` — controlemeting om natuurlijke aanwezigheid van melkzuurbacteriën uit te sluiten; CV 1 punt.
  - `havo-2022-t2-q25` — onderscheid betrouwbaarheid en validiteit; CV antwoord C, 2 punten.
  - `havo-2022-t2-q26` — antibiotica, verstoring mondmicrobioom en verminderde concurrentie; CV 2 punten.
  - `havo-2022-t2-q27` — aangeboren/niet-specifieke tegenover verworven/specifieke afweer (lysozym, antistoffen, zoutzuur); CV 2 punten.
  - `havo-2022-t2-q28` — beschadiging darmweefsel, verteringsenzymen en infectierisico; CV 1 punt.
- Alle acht blijven `hints_drafted` / `drafted_need_review`: exacte opgave- en contextafbeeldingen zijn in deze sessie niet visueel uitgelezen. Er is geen definitieve BiNaS-koppeling gemaakt. De beschikbare CV-tekst is wel gebruikt om inhoudelijke valkuilen te bewaken (bij Q28 bijvoorbeeld niet suggereren dat verminderde voedingsstoffenopname het gevraagde antwoord is).
- Geen BiNaS-inhoud, afbeeldingen of PDF naar GitHub of Cloudflare gekopieerd.
- Volgende stap: eerst beeldcontrole en eventuele BiNaS-verwijzingen van Q21–Q28; daarna doorgaan met Q29–Q36.


### Elfde inhoudelijke batch — havo 2022 tijdvak 2, vragen 29–36 (24 december 2026)

- De exacte vraagbeelden, bijbehorende contextfragmenten en de CV-informatie van alle acht vragen zijn gecontroleerd. De relevante BiNaS-tabellen zijn waar van toepassing in het privé-exemplaar visueel gecontroleerd. Geen BiNaS-PDF, scan, tabelafbeelding of tabelinhoud is naar GitHub of Cloudflare gekopieerd.
- `havo-2022-t2-q29` — Cry-eiwit is niet schadelijk voor mensen; twee hints voorbereid. BiNaS 7 `82E` (verteringsenzymen) en `82F` (samenstelling verteringssappen/pH) zijn visueel gecontroleerd. Het CV accepteert één van drie mogelijke verklaringen; de hints sturen niet naar één exclusief antwoord. Status: `validated`.
- `havo-2022-t2-q30` — drie uitspraken over stijgende Cry-resistentie; twee hints voorbereid. CV-volgorde: onjuist, onjuist, juist. Geen directe BiNaS-tabel gevonden; tabel 94D behandelt antibioticaresistentie en is geen directe bron voor deze vraag. Status: `no_binas_needed`.
- `havo-2022-t2-q31` — niet-GM-stroken als refugia; twee hints voorbereid over overleving van niet-resistente dieren, kruising en recessieve overerving. Geen directe BiNaS-tabel gevonden die het gevraagde refugiumprincipe behandelt. Status: `no_binas_needed`.
- `havo-2022-t2-q32` — puntmutatie en codon; twee hints voorbereid met BiNaS 7 `71G` (genetische code), visueel gecontroleerd. Het CV vermeldt antwoord C. **Redactioneel aandachtspunt:** de gegeven aminozuurverandering leucine → serine lijkt met een één-baseverandering bij alle drie de aangeboden codonparen mogelijk. Daarom is alleen de BiNaS-verwijzing geverifieerd; de vraag/CV-relatie blijft open en de status is `reference_verified`, niet `validated`.
- `havo-2022-t2-q33` — genetische modificatie om resistentie te beperken; twee hints voorbereid. BiNaS 7 `71M1` (gebruik van plasmiden/geninbouw in planten) is visueel gecontroleerd als ondersteuning voor de techniek. De reden waarom een ander toxine de bestaande resistentie kan omzeilen komt uit de examcontext, niet uit de tabel. CV: A. Status: `validated`.
- `havo-2022-t2-q34` — Schwanncellen en myelineschede; twee hints voorbereid. BiNaS 7 `88A` (zenuwcellen) is visueel gecontroleerd; het schema toont Schwanncellen, myelineschede en insnoeringen van Ranvier. CV: Schwanncellen en versnelling/sprongsgewijze voortgeleiding of isolatie. Status: `validated`.
- `havo-2022-t2-q35` — opruimen van celresten; twee hints voorbereid. BiNaS 7 `84J4` (ontstekingsreactie) is visueel gecontroleerd en sluit aan bij macrofagen/fagocytose. CV: B. Status: `validated`.
- `havo-2022-t2-q36` — Na+-kanalen en drempelwaarde; twee hints voorbereid. BiNaS 7 `88F` (ionuitwisseling bij actiepotentiaal) is visueel gecontroleerd. CV: B. Status: `validated`.
- Voortgang na deze batch: 5 vragen gevalideerd, 2 beoordeeld als geen BiNaS-koppeling nodig, 1 BiNaS-verwijzing geverifieerd maar inhoudelijk nog niet gevalideerd wegens de mogelijke ambiguïteit van de opgave. Er zijn 8 vragen met voorbereide hints bijgekomen.
- Volgende batch: havo 2022 tijdvak 2, vragen 37–44. De BiNaS-bron blijft privé; alleen tabelnummers, eigen hints en noodzakelijke redactionele notities worden in de publieke projectbestanden opgenomen.


### Twaalfde inhoudelijke batch — havo 2022 tijdvak 2, vragen 37–44 (24 december 2026)

- De vraagbeelden, bijbehorende contextfragmenten en officiële correctievoorschriften van alle acht vragen zijn gecontroleerd. De twee passende BiNaS-tabellen zijn in het privé-exemplaar visueel gecontroleerd. Er is geen BiNaS-PDF, scan, tabelafbeelding of gekopieerde tabelinhoud naar GitHub of Cloudflare overgebracht.
- `havo-2022-t2-q37` — lokaliseren van de visuele schors; twee hints voorbereid. BiNaS 7 `88C2` (Schorsvelden) visueel gecontroleerd; toont primaire en secundaire visuele schors. CV: R. Status: `validated`.
- `havo-2022-t2-q38` — motorische zenuwcellen en animale zenuwstelsel; twee hints voorbereid. BiNaS 7 `88B` (Indeling zenuwstelsel) visueel gecontroleerd; toont zowel functionele indeling als sensorisch/motorisch. CV: A. Status: `validated`.
- `havo-2022-t2-q39` — hersengebied waar beeld wordt gevormd; twee hints voorbereid. BiNaS 7 `88C2` visueel gecontroleerd. CV: (primaire/secundaire) visuele schors / velden voor zien. Status: `validated`.
- `havo-2022-t2-q40` — abiotische en biotische factoren; twee hints voorbereid. CV: abiotisch, abiotisch, biotisch, abiotisch. Geen specifieke BiNaS-tabel nodig. Status: `no_binas_needed`.
- `havo-2022-t2-q41` — predatie en parasitisme; twee hints voorbereid. CV: larve–waterslak = predatie; volwassen bloedzuiger–zoogdier = parasitisme. Geen directe BiNaS-tabel nodig. Status: `no_binas_needed`.
- `havo-2022-t2-q42` — evolutionair voordeel van verdoving en fitness; twee hints voorbereid. CV vraagt de causale keten van minder opgemerkt worden/langer bloed zuigen naar grotere overlevings- of voortplantingskans. Geen specifieke BiNaS-tabel nodig. Status: `no_binas_needed`.
- `havo-2022-t2-q43` — bloedstolling en remming door hirudine; twee hints voorbereid. CV-volgorde: fibrinogeen, hirudine, trombine, fibrine. Tabel 84H vermeldt fibrinogeen in plasma, maar toont niet het gevraagde stollingsproces of de remming door hirudine; daarom geen BiNaS-koppeling toegevoegd. Status: `no_binas_needed`.
- `havo-2022-t2-q44` — onafhankelijke en afhankelijke variabele; twee hints voorbereid. CV: wel/geen lieslaarzen of blote benen; aantal gevangen bloedzuigers. Geen BiNaS-tabel nodig. Status: `no_binas_needed`.
- Voortgang na deze batch: 3 vragen gevalideerd met een BiNaS-koppeling en 5 vragen zonder BiNaS-koppeling. Acht vragen hebben nu hints die aan opgave, context en CV zijn getoetst.
- havo 2022 tijdvak 2 bevat in de manifest 44 vragen en is met vraag 44 afgerond. De volgende batch is gestart in havo 2022 tijdvak 3. De BiNaS-bron blijft privé; alleen tabelnummers, eigen hints en noodzakelijke redactionele notities worden in de publieke projectbestanden opgenomen.


### Dertiende inhoudelijke batch — havo 2022 tijdvak 3, vragen 1–8 (24 december 2026)

- Correctie op de vorige vooruitblik: havo 2022 tijdvak 2 bevat volgens de manifest 44 vragen; er bestaan geen bundels voor vragen 45–52. De volgende chronologische set is daarom havo 2022 tijdvak 3.
- De opgavebeelden, bijbehorende contextfragmenten en officiële correctievoorschriften van vragen 1–8 zijn visueel gecontroleerd. De relevante BiNaS-tabellen zijn gecontroleerd in het privé-exemplaar. De volledige BiNaS-PDF en afbeeldingen zijn niet naar GitHub of Cloudflare gekopieerd.
- `havo-2022-t3-q01` — route van de meetpil door het verteringsstelsel; CV: 7–6–3–2–4. BiNaS 7 `82C` (Verteringsorganen) visueel gecontroleerd. Status: `validated`.
- `havo-2022-t3-q02` — grootheid en eenheid bij grafiek; CV: hartslagfrequentie, slagen per minuut/BPM. Geen BiNaS nodig. Status: `no_binas_needed`.
- `havo-2022-t3-q03` — warmteproductie bij inspanning; CV: (aerobe) dissimilatie/verbranding. BiNaS 7 `68A` (Overzicht dissimilatie van glucose) visueel gecontroleerd. Status: `validated`.
- `havo-2022-t3-q04` — temperatuurregeling en bloeddruk; CV: wordt overschreden, groter, daalt. BiNaS 7 `87B` (Warmteregulatie) visueel gecontroleerd. Status: `validated`.
- `havo-2022-t3-q05` — pacemakercellen; CV: sinusknoop/(natuurlijke) pacemaker(cellen). BiNaS 7 `84D2` (Prikkelgeleiding van het hart) visueel gecontroleerd. Status: `validated`.
- `havo-2022-t3-q06` — boezemfibrilleren en bloeddruk; CV vraagt de causale keten van minder effectieve boezemcontractie naar minder vulling van de kamers en minder bloed per slag. BiNaS 7 `84D1` (Hartcyclus) en `84D3` (Relatie bloeddruk, stroomsterkte, ECG en harttonen) visueel gecontroleerd. Status: `validated`.
- `havo-2022-t3-q07` — ECG bij boezemfibrilleren; CV: B. BiNaS 7 `84D3` visueel gecontroleerd. Status: `validated`.
- `havo-2022-t3-q08` — gevolgen van langere kamerdiastole; CV: juist, onjuist, juist. BiNaS 7 `84D1` (Hartcyclus) visueel gecontroleerd. De vraag is een zelfstandige vraag zonder context; dit is gecontroleerd aan de hand van de vraaguitsnede. Status: `validated`.
- Voortgang na deze batch: 7 vragen gevalideerd met passende BiNaS-verwijzing; 1 vraag als geen BiNaS nodig gemarkeerd. Acht vragen hebben hints die aan opgave, context en CV zijn getoetst.
- Volgende batch: havo 2022 tijdvak 3, vragen 9–16.


### Zesde inhoudelijke batch — havo 2022 tijdvak 3, context Mangrove in Arnhem, vragen 9–16 (24 december 2026)

- Alle acht opgavenbeelden, de drie gedeelde contextfragmenten en de acht officiële CV-fragmenten zijn visueel gecontroleerd. De contextgroep omvat vragen 9–16; het relevante contextmateriaal is verdeeld over de fragmenten op pagina's 6, 8 en 9.
- Vraag 9 — selectief ionentransport en toniciteit: twee hints. Geen BiNaS-koppeling; tabel 75 is bekeken, maar geeft geen waarden voor zeewater of mangrovewortelcellen en toont de selectieve opname niet.
- Vraag 10 — zuurstof voor aerobe dissimilatie: twee hints; BiNaS 7 tabel 68A. CV: D (zuurstof).
- Vraag 11 — minder licht door troebeler water, minder fotosynthese door de symbiotische algen en minder voedingsstoffen voor de kwal: twee hints; BiNaS 7 tabel 69A.
- Vraag 12 — grafiek extrapoleren en beide concentratie-assen juist gebruiken: twee hints; geen BiNaS nodig. CV: op 15 mei nitraat 16–18 mg/L en fosfaat 4,0–5,0 mg/L; x-as-markering bij fosfaat 4,0 mg/L.
- Vraag 13 — eutrofiëring/vermesting: twee hints; geen BiNaS nodig. Het CV accepteert deze twee termen; 'overbemesting' levert geen scorepunt op.
- Vraag 14 — invloed van bacteriegroepen op nitraat: twee hints; BiNaS 7 tabel 93G (Stikstofkringloop). CV: denitrificerende bacteriën wel; nitraatbacteriën, rottingsbacteriën en stikstofbindende bacteriën niet.
- Vraag 15 — selectie door predatie versus wegvangen met netten: twee hints; geen directe BiNaS-tabel. Het CV accepteert onder meer grootte, ontwikkelingssnelheid, snelheid en schutkleur met een passende verklaring.
- Vraag 16 — mogelijk ecosysteemeffect van introductie van een predator: twee hints; geen specifieke BiNaS-tabel. De hints houden ruimte voor de meerdere voorbeelden die het CV accepteert.
- In totaal zijn 16 hints toegevoegd. Vragen 10, 11 en 14 zijn als inhoudelijk gevalideerd vastgelegd na controle van opgave, context, CV en de relevante BiNaS-tabel. Vragen 9, 12, 13, 15 en 16 zijn als `no_binas_needed` vastgelegd, met gevalideerde hints en CV-controle.
- De privé-PDF is niet naar GitHub of Cloudflare gekopieerd. Alleen tabelnummers, eigen hints en redactionele notities zijn gepubliceerd.
- Volgende batch: havo 2022 tijdvak 3, vragen 17–24.


### Zevende inhoudelijke batch — havo 2022 tijdvak 3, vragen 17–24 (24 december 2026)

- Alle acht opgavenbeelden, de gedeelde contextfragmenten 6–10 en de acht officiële CV-fragmenten zijn visueel gecontroleerd. De contexten zijn 'Bijziendheid, een groeiend probleem' (vragen 17–21) en 'Stamceldonatie' (vragen 22–24).
- Vraag 17 — vakterm accommodatie/accommoderen: twee hints; geen BiNaS nodig. CV accepteert beide formuleringen.
- Vraag 18 — bijziendheid, accommodatie en brillenglazen: twee hints; geen directe BiNaS-koppeling. CV: D (minder energie, holle lenzen).
- Vraag 19 — ontspanning van kringspier iris en spier straalvormig lichaam: twee hints; BiNaS 7 tabel 87C1 (Oog met oogspieren) visueel gecontroleerd. CV: B (pupil groter, lens platter). De tabel ondersteunt de anatomische oriëntatie, niet zelfstandig de fysiologische redenering.
- Vraag 20 — placebo-effect beoordelen met een grafiek: twee hints; geen BiNaS nodig. Het CV accepteert verschillende vergelijkingen tussen placebo-behandelde en onbehandelde ogen.
- Vraag 21 — controlegroep in atropineonderzoek: twee hints; geen BiNaS nodig. CV: C, groep 2a (placebo-behandeld oog).
- Vraag 22 — functie beenmerg bij afweer: twee hints; BiNaS 7 tabel 84I1 (Bloedcellen: ontwikkeling) visueel gecontroleerd. CV verlangt het beenmerg als productieplaats van witte bloedcellen/afweercellen; alleen 'minder witte bloedcellen' is onvoldoende.
- Vraag 23 — eigenschappen van stamcellen: twee hints; BiNaS 7 tabel 80A (Stamcellen) visueel gecontroleerd. CV: wel, wel, wel. Tabel 80A onderbouwt vooral differentiatie; de overige eigenschappen volgen uit algemene celbiologie.
- Vraag 24 — DNA van wangslijmvlies- en beenmergcellen: twee hints; geen specifieke BiNaS-tabel nodig. CV verlangt dezelfde erfelijke informatie, niet alleen de constatering dat wangslijmvliescellen DNA bevatten.
- In totaal zijn 16 hints toegevoegd. Vragen 19, 22 en 23 zijn gevalideerd met passende BiNaS-verwijzing; vragen 17, 18, 20, 21 en 24 zijn als `no_binas_needed` vastgelegd. Alle acht hints zijn aan de exacte opgave, context en het CV getoetst.
- De privé-BiNaS-PDF en pagina-afbeeldingen zijn niet naar GitHub of Cloudflare gekopieerd. Alleen tabelnummers, eigen hints en notities zijn gepubliceerd.
- Volgende batch: havo 2022 tijdvak 3, vragen 25–32.


### Achtste inhoudelijke batch — havo 2022 tijdvak 3, vragen 25–32 (24 december 2026)

- Alle acht opgavenbeelden, de gedeelde contextfragmenten 8–14 en de acht officiële CV-fragmenten zijn visueel gecontroleerd. Vragen 25–28 horen bij 'Stamceldonatie'; vragen 29–32 bij 'Regenwormen voor vogels en planten'.
- Vraag 25 — HLA-allelen, dominantie en gekoppelde overerving: twee hints. CV: juist, onjuist, juist. Geen specifieke BiNaS-tabel nodig.
- Vraag 26 — aantal allelen bij een ideale HLA-match: twee hints. CV: C (12 allelen: zes genen × twee allelen). Geen BiNaS nodig.
- Vraag 27 — causale keten van beenmergfunctie naar duizeligheid over organisatieniveaus: twee hints. CV: 1 Q, 2 P, 3 S, 4 R. Geen directe BiNaS-tabel; systeemdenken en causale redenering.
- Vraag 28 — G-CSF als signaalstof: twee hints. CV: B (hormonen). Geen specifieke BiNaS-tabel nodig.
- Vraag 29 — detritivoren in grafiek: twee hints. CV: P, gekoppeld aan meer grof plantaardig materiaal/voedsel in stalmest. Geen BiNaS nodig.
- Vraag 30 — validiteit en betrouwbaarheid van onderzoeksmethoden: twee hints. CV: C; kar verhoogt validiteit, meerdere stroken verhogen betrouwbaarheid. Geen BiNaS nodig.
- Vraag 31 — uitspraken toetsen aan aantallen en verhouding zichtbare wormen: twee hints. CV: onjuist, juist, onjuist. Geen BiNaS nodig.
- Vraag 32 — draagkrachtberekening en verklaring: twee hints. CV: 10.000 × 0,44 = 4.400 wormen; 4.400 / 555 = 7,9 kieviten. Een verklaring als 'kieviten foerageren ook op andere plaatsen' levert expliciet geen scorepunt op. Geen BiNaS nodig.
- In totaal zijn 16 hints toegevoegd. Alle acht vragen zijn op basis van de opgave, context en officiële CV inhoudelijk gecontroleerd; geen specifieke BiNaS-tabel levert voor deze vragen een noodzakelijke directe ondersteuning op. De acht vragen zijn daarom als `no_binas_needed` geregistreerd.
- De privé-BiNaS-PDF en pagina-afbeeldingen zijn niet naar GitHub of Cloudflare gekopieerd. Alleen eigen hints en redactionele notities zijn gepubliceerd.
- Volgende batch: havo 2022 tijdvak 3, vragen 33–40.


### Veertiende inhoudelijke batch — havo 2022 tijdvak 3, vragen 33–40 (24 december 2026)

- Alle acht vraaguitsneden, de gedeelde contextfragmenten 12–13 (vragen 33–34) en 15–17 (vragen 35–40), en de acht officiële CV-fragmenten zijn visueel gecontroleerd. De relevante BiNaS-tabellen zijn waar nodig in het privé-exemplaar gecontroleerd. De volledige BiNaS-PDF en pagina-afbeeldingen zijn niet naar GitHub of Cloudflare gekopieerd.
- Vraag 33 — fosfor in ATP, DNA, eiwitten en fosfolipiden; CV: wel, wel, geen, wel. Twee hints; geen BiNaS-koppeling toegevoegd omdat geen enkele tabel de vier stofklassen samen voldoende behandelt.
- Vraag 34 — effect van regenwormen/bodemverbetering op plantengroei en CO₂-vastlegging; CV vraagt toename plantengroei en daardoor meer CO₂-opname/vastlegging. Twee hints; BiNaS 7 tabel 69A (fotosynthese en koolstofassimilatie) ondersteunt de CO₂-assimilatiestap.
- Vraag 35 — ander orgaan voor afbraak van oude rode bloedcellen; CV accepteert lever of (rood) beenmerg, ook bot/botten. Twee hints; geen directe BiNaS-koppeling. Tabel 84I1 betreft ontwikkeling van bloedcellen, niet de afbraak van oude cellen.
- Vraag 36 — bloedbestanddeel dat bij verhoogde stollingsneiging na verwijdering van de milt betrokken is; CV: bloedplaatjes. Twee hints; geen directe BiNaS-koppeling toegevoegd.
- Vraag 37 — oude rode bloedcellen blijven door hun stugheid achter in de rode pulpa en komen niet door de spleetjes in de sinuswand. Twee hints; geen directe BiNaS-tabel voor deze mechanische selectie in de milt.
- Vraag 38 — zenuwstelsel dat bij inspanning de afgifte van bloed uit de milt regelt; CV: B, orthosympathisch zenuwstelsel. Twee hints; BiNaS 7 tabel 88B (Indeling zenuwstelsel) ondersteunt de functionele indeling.
- Vraag 39 — vaccinatie, antistoffen en fagocytose; CV: D (antistoffen; bacterie wordt gefagocyteerd). Twee hints; BiNaS 7 tabel 84L2 (Humorale en cellulaire immuniteit) is in het privé-exemplaar visueel gecontroleerd en ondersteunt B-celactivatie, antistofvorming en fagocytose.
- Vraag 40 — symptomen bij koorts met lichaamstemperatuur 38 °C en verhoogde normwaarde 40 °C; CV: rillen wel, zweten niet, warm hebben niet. Twee hints; BiNaS 7 tabel 87B (Warmteregulatie) ondersteunt hypothalamische temperatuurregeling; de verhoogde normwaarde zelf volgt uit de examcontext.
- In totaal zijn 16 hints toegevoegd. Vragen 34, 38, 39 en 40 zijn als validated geregistreerd met gecontroleerde BiNaS-verwijzing; vragen 33, 35, 36 en 37 als no_binas_needed. Alle acht hints zijn gecontroleerd aan de hand van de exacte opgave, context en CV.
- Voortgang na deze batch: 1.077 nog niet gestart; 31 bestaande verwijzingen nog te verifiëren; 2 verwijzingen geverifieerd; 30 vragen zonder BiNaS-koppeling; 127 vragen met hints; 25 vragen gevalideerd.
- Volgende batch: havo 2022 tijdvak 3, vragen 41–48 (controleer eerst in de manifest of deze bundels bestaan).


### Vijftiende inhoudelijke batch — havo 2022 tijdvak 3, vragen 41–46 (24 december 2026)

- Alle zes vraaguitsneden, de gedeelde contextfragmenten 18 en de zes officiële CV-fragmenten zijn visueel gecontroleerd. De drie relevante BiNaS-tabellen zijn in het privé-exemplaar visueel gecontroleerd. De volledige BiNaS-PDF en pagina-afbeeldingen zijn niet naar GitHub of Cloudflare gekopieerd.
- Vraag 41 — verwelking door verlies van turgor bij bladcellen als gevolg van belemmerd watertransport; CV: C. Twee hints; geen directe BiNaS-koppeling.
- Vraag 42 — identificeren van bastvaten en houtvaten in een takdoorsnede; CV: bastvaten Q, houtvaten R en S. Twee hints; BiNaS 7 tabel 81E (Transportweefsel) visueel gecontroleerd.
- Vraag 43 — celkern en celwand bij schimmel, es en bladluis; CV: wel, wel, niet. Twee hints; BiNaS 7 tabel 78 (De vier rijken) visueel gecontroleerd.
- Vraag 44 — heterotrofe schimmel gebruikt opgenomen organische stoffen voor dissimilatie én voortgezette assimilatie; CV: F. Twee hints; geen directe BiNaS-koppeling, omdat een losse tabel over dissimilatie de volledige combinatie niet onderbouwt.
- Vraag 45 — essentaksterfte als selectiedruk en selectie van resistente essen; CV: D. Twee hints; geen specifieke BiNaS-tabel nodig.
- Vraag 46 — zaden van veel overlevende essen, recombinatie en genetische diversiteit; CV verlangt grotere genetische diversiteit en grotere overlevingskans bij schimmelmutatie of veranderende omstandigheden. Twee hints; BiNaS 7 tabel 76B (Meiose I, met crossing-over) visueel gecontroleerd.
- In totaal zijn 12 hints toegevoegd. Vragen 42, 43 en 46 zijn als validated geregistreerd met gecontroleerde BiNaS-verwijzing; vragen 41, 44 en 45 als no_binas_needed. Alle zes hints zijn aan de exacte opgave, context en CV getoetst.
- Voortgang na deze batch: 1.071 nog niet gestart; 31 bestaande verwijzingen nog te verifiëren; 2 verwijzingen geverifieerd; 33 vragen zonder BiNaS-koppeling; 133 vragen met hints; 28 vragen gevalideerd.
- havo 2022 tijdvak 3 eindigt in de manifest bij vraag 46. Volgende batch: havo 2023 tijdvak 1, vragen 1–8 (controleer de manifest voor de exacte set).


### Zestiende inhoudelijke batch — havo 2023 tijdvak 1, vragen 1–8 (24 december 2026)

- Alle acht vraaguitsneden, de contextfragmenten 1–4 en de acht officiële CV-fragmenten zijn visueel gecontroleerd. De twee relevante BiNaS-tabellen zijn eerder in het privé-exemplaar visueel gecontroleerd. De volledige BiNaS-PDF en pagina-afbeeldingen zijn niet naar GitHub of Cloudflare gekopieerd.
- Vraag 1 — bouwkenmerken van de rivierdonderpad en hun functie bij leven op de bodem; CV accepteert twee kenmerken met passende functionele uitleg. Twee hints; geen BiNaS nodig.
- Vraag 2 — ecologisch begrip voor de leefomgeving van een soort; CV: B, habitat. Twee hints; geen BiNaS nodig.
- Vraag 3 — biotische en abiotische factoren voor de rivierdonderpad; CV accepteert predatoren/prooidieren/concurrentie en zuurstof/CO₂/licht/watertemperatuur/stroming. Twee hints; geen BiNaS nodig.
- Vraag 4 — risico's van introductie van een predator uit een ander leefgebied; CV accepteert predatie op rivierdonderpadden, verdwijnen van andere soorten, plaagvorming of ziekteverwekkers. Twee hints; geen BiNaS nodig.
- Vraag 5 — kwetsbaarheid van monocultuur voor plagen; CV accepteert gelijke gevoeligheid, weinig predatoren, veel voedsel of gemakkelijke verspreiding. Alleen genetische identiteit is onvoldoende. Twee hints; geen BiNaS nodig.
- Vraag 6 — zuurstofopname door wortels en gebruik bij dissimilatie; CV: C (zuurstof, dissimilatie). Twee hints; BiNaS 7 tabel 68A ondersteunt aerobe dissimilatie.
- Vraag 7 — schimmel en plant profiteren wederzijds; CV: mutualisme. Twee hints; geen BiNaS nodig.
- Vraag 8 — omzetting organische stikstof naar nitraat; CV: 4–3–2 (rottingsbacteriën, nitrietbacteriën, nitraatbacteriën). Twee hints; BiNaS 7 tabel 93G (Stikstofkringloop) ondersteunt de volgorde.
- In totaal zijn 16 hints toegevoegd. Vragen 6 en 8 zijn als validated geregistreerd met gecontroleerde BiNaS-verwijzing; vragen 1–5 en 7 als no_binas_needed. Alle acht hints zijn gecontroleerd aan de hand van de exacte opgave, context en CV.
- Voortgang na deze batch: 1.063 nog niet gestart; 31 bestaande verwijzingen nog te verifiëren; 2 verwijzingen geverifieerd; 39 vragen zonder BiNaS-koppeling; 141 vragen met hints; 30 vragen gevalideerd.
- Volgende batch: havo 2023 tijdvak 1, vragen 9–16.


### Zeventiende inhoudelijke batch — havo 2023 tijdvak 1, vragen 9–16 (24 december 2026)

- Alle acht vraaguitsneden, de relevante contextfragmenten 3, 5 en 6, en de acht officiële CV-fragmenten zijn visueel gecontroleerd. De twee relevante BiNaS-tabellen zijn in het privé-exemplaar visueel gecontroleerd. De volledige BiNaS-PDF en pagina-afbeeldingen zijn niet naar GitHub of Cloudflare gekopieerd.
- Vraag 9 — stikstoffixatie door bacteriën in wortelknolletjes en stikstofassimilatie door de plant; CV: 1 stikstoffixatie, 2 NH₃, 3 stikstofassimilatie, 4 aminozuur. Twee hints; BiNaS 7 tabel 93G (Stikstofkringloop).
- Vraag 10 — vergelijken van minimumwaarde en optimum voor lichtintensiteit bij daslook; CV: B, minimumwaarde lager. Twee hints; geen BiNaS nodig.
- Vraag 11 — grotere bladeren en dunnere cuticula bij schaduwplanten; CV: meer licht opvangen en minder gevaar voor uitdroging. Twee hints; geen directe BiNaS-koppeling.
- Vraag 12 — soort die door menselijk handelen buiten het oorspronkelijke verspreidingsgebied terechtkomt en zich vestigt; CV: (invasieve) exoot. Twee hints; geen BiNaS nodig.
- Vraag 13 — koolstof langer vastleggen in hout in het voedselbos dan bij eenjarige maisteelt; CV: CO₂ komt bij mais sneller vrij, in voedselbos langduriger vastgelegd. Twee hints; geen directe BiNaS-koppeling.
- Vraag 14 — kortste route van HCG vanaf placenta via maternale bloedsomloop naar urine; CV: 5–2–1–4. Twee hints; BiNaS 7 tabel 84A (Bloedsomloop volwassene) visueel gecontroleerd. De tabel ondersteunt de route via longen en nieren, maar toont de baarmoedervaten niet.
- Vraag 15 — effect van vaatvernauwing op bovendruk en onderdruk; CV: beide nemen toe. Twee hints; geen directe BiNaS-koppeling.
- Vraag 16 — buikademhaling en druk op de baarmoeder; CV: samentrekking van buikspieren/middenrifspieren verhoogt de buikholtedruk. Twee hints; geen directe BiNaS-koppeling.
- In totaal zijn 16 hints toegevoegd. Vragen 9 en 14 zijn als validated geregistreerd met gecontroleerde BiNaS-verwijzing; vragen 10–13 en 15–16 als no_binas_needed. Alle acht hints zijn gecontroleerd aan de hand van de exacte opgave, context en CV.
- Voortgang na deze batch: 1.055 nog niet gestart; 31 bestaande verwijzingen nog te verifiëren; 2 verwijzingen geverifieerd; 45 vragen zonder BiNaS-koppeling; 149 vragen met hints; 32 vragen gevalideerd.
- Volgende batch: havo 2023 tijdvak 1, vragen 17–24.


### Achttiende inhoudelijke batch — havo 2023 tijdvak 1, vragen 17–24 (24 december 2026)

- Alle acht vraaguitsneden, de gedeelde contextfragmenten 6–11 en de acht officiële CV-fragmenten zijn visueel gecontroleerd. De vier relevante BiNaS-tabellen zijn eerder in het privé-exemplaar visueel gecontroleerd. De volledige BiNaS-PDF en pagina-afbeeldingen zijn niet naar GitHub of Cloudflare gekopieerd.
- Vraag 17 — gemiddelde frequentie van weeën uit CTG; CV: 2 per 10 minuten. Twee hints; geen BiNaS nodig.
- Vraag 18 — drie CTG-situaties koppelen aan fysiologische reacties; CV: 1 Q, 2 R, 3 P. Twee hints; BiNaS 7 tabel 88B (Indeling zenuwstelsel) ondersteunt de parasympathische regulatie.
- Vraag 19 — hoge CO₂ en zuurstoftekort bij de baby; CV: verminderde gaswisseling via placenta, waardoor beide verschijnselen ontstaan. Twee hints; geen directe BiNaS-koppeling.
- Vraag 20 — lokaal verdovend middel blokkeert impulsgeleiding in gevoelszenuwcellen; CV: B. Twee hints; BiNaS 7 tabel 88A (Zenuwcellen) ondersteunt het onderscheid tussen sensorische, schakel- en motorische zenuwcellen.
- Vraag 21 — volgorde van weefsellagen bij keizersnede; CV: huid, vet- en bindweefsel, buikspierweefsel, blaas. Twee hints; geen BiNaS nodig.
- Vraag 22 — hormoon dat weeën stimuleert en de baarmoeder laat samentrekken; CV: oxytocine/ocytocine. Twee hints; geen BiNaS nodig.
- Vraag 23 — pupilreflex; CV: licht in het oog en kringspieren (C). Twee hints; BiNaS 7 tabel 87C1 (Oog met oogspieren) ondersteunt de betrokken iris- en pupilspieren.
- Vraag 24 — transport van suikers naar nectarproducerende klieren; CV: via bastvaten. Twee hints; BiNaS 7 tabel 81E (Transportweefsel in planten) ondersteunt het onderscheid tussen bastvaten en houtvaten.
- In totaal zijn 16 hints toegevoegd. Vragen 18, 20, 23 en 24 zijn als validated geregistreerd met gecontroleerde BiNaS-verwijzing; vragen 17, 19, 21 en 22 als no_binas_needed. Alle acht hints zijn gecontroleerd aan de hand van de exacte opgave, context en CV.
- Voortgang na deze batch: 1.047 nog niet gestart; 31 bestaande verwijzingen nog te verifiëren; 2 verwijzingen geverifieerd; 49 vragen zonder BiNaS-koppeling; 157 vragen met hints; 36 vragen gevalideerd.
- Volgende batch: havo 2023 tijdvak 1, vragen 25–32.


### Negentiende inhoudelijke batch — havo 2023 tijdvak 1, vragen 25–32 (24 december 2026)

- Alle acht vraaguitsneden, de contextfragmenten 11–15 en de officiële CV-fragmenten zijn visueel gecontroleerd. BiNaS 7 tabellen 80A en 84I1 zijn eerder in het privé-exemplaar visueel gecontroleerd. Geen BiNaS-inhoud of afbeeldingen zijn naar GitHub of Cloudflare gekopieerd.
- Vraag 25 — evolutionair voordeel van kruisbestuiving; CV verlangt meer genetische variatie en daardoor grotere overlevingskansen bij milieuverandering/gunstige allelcombinaties. Twee hints; geen directe BiNaS-koppeling.
- Vraag 26 — herkennen van de hypothese in het artikel; CV: B, regel 3. Twee hints; geen BiNaS nodig.
- Vraag 27 — herkennen van het werkplan/de methode; CV: C, regel 7. Twee hints; geen BiNaS nodig.
- Vraag 28 — bij neemt verandering in Brix-waarde waar bij meer dan 3%; 16,5 naar 19,1 is circa 15,8% stijging. CV verlangt juiste waarden, berekening en conclusie. Twee hints; geen BiNaS nodig.
- Vraag 29 — voordeel van gericht nectar produceren na passend bestuiversignaal; CV accepteert energiebesparing, geen onnodige suikerproductie of alleen passende bestuivers aantrekken. Twee hints; geen BiNaS nodig.
- Vraag 30 — ontwikkeling stamcellen tot rode bloedcellen; CV: B, differentiatie. Twee hints; BiNaS 7 tabel 80A (Stamcellen) ondersteunt het begrip.
- Vraag 31 — bloedbeeld van Ryan en reticulocyten; CV: C, bloedbeeld 2 en relatief veel reticulocyten. Twee hints; BiNaS 7 tabel 84I1 (Bloedcellen: ontwikkeling) ondersteunt de ontwikkeling van reticulocyten tot erytrocyten.
- Vraag 32 — minder rode bloedcellen leidt tot minder zuurstoftransport en compensatie door hogere bloeddoorstroming/hartfrequentie. Twee hints; geen directe BiNaS-koppeling.
- In totaal zijn 16 hints toegevoegd. Vragen 30 en 31 zijn als validated geregistreerd met gecontroleerde BiNaS-verwijzing; vragen 25–29 en 32 als no_binas_needed. Alle acht hints zijn gecontroleerd aan de hand van de exacte opgave, context en CV.
- Voortgang na deze batch: 1.039 nog niet gestart; 31 bestaande verwijzingen nog te verifiëren; 2 verwijzingen geverifieerd; 55 vragen zonder BiNaS-koppeling; 165 vragen met hints; 38 vragen gevalideerd.
- Volgende batch: havo 2023 tijdvak 1, vragen 33–40.


### Twintigste inhoudelijke batch — havo 2023 tijdvak 1, vragen 33–40 (24 december 2026)

- Manifest en acht volledige JSON-bundels opgehaald; contexten 14–18 bij ‘Bèta-thalassemie genezen met stamceltransplantatie’ (vragen 33–39) en context 19 bij ‘Mens temde het paard al in de oertijd’ (vraag 40) vastgesteld.
- Voor alle acht vragen zijn twee voorlopige hints opgesteld op basis van de bundelmetadata en officiële CV-antwoordtekst.
- Vraag 33 — erytropoëtine/EPO stimuleert de aanmaak van rode bloedcellen.
- Vraag 34 — infuus/bloedsomloop en bloedvat identificeren; CV: C. Hint moet nog aan de afbeelding gekoppeld worden.
- Vraag 35 — alle stamcellen van Ryan bezitten dezelfde DNA-mutatie; ‘stamcellen werken niet goed’ is volgens CV onvoldoende.
- Vraag 36 — drie afweeruitspraken; CV: juist, juist, onjuist. De precieze stellingen nog visueel controleren.
- Vraag 37 — labels Ryan = P en moeder = Q; exacte afbeelding/kenmerkbetekenis nog controleren.
- Vraag 38 — kansberekening bij autosomaal recessieve aandoening; CV: C (2/3). De specifieke voorwaardelijke kans nog aan de opgave koppelen.
- Vraag 39 — volgorde CV: Q–S–R–P; proceslabels en causale hints nog aan de afbeelding/tekst koppelen.
- Vraag 40 — C14-datering van organisch materiaal; CV accepteert paardenbot en houten kom.
- Beperking: de GitHub-bestandsfunctie gaf voor de beeldbestanden 404, en de raw-image viewer was niet toegankelijk. Daarom zijn vraag-, context- en CV-afbeeldingen niet visueel geïnspecteerd. De acht records zijn bewust alleen hints_drafted; er is geen BiNaS-ref, no_binas_needed of validated status toegekend. Deze batch moet bij beeldtoegang inhoudelijk worden herzien.
- Voortgang: 1.031 nog niet gestart; 31 bestaande verwijzingen nog te verifiëren; 2 verwijzingen geverifieerd; 55 vragen zonder BiNaS-koppeling; 173 vragen met hints; 38 gevalideerd.
- Volgende batch: havo 2023 tijdvak 1, vragen 41–44 (manifestcontrole vereist).


### Werksessie 24 december 2026 — havo 2023 tijdvak 1 Q41–44: bundel-fetch geblokkeerd

- Manifest bevat `havo-2023-t1-q41` t/m `q44` met `complete: true` en paden onder `ai-exam-bundles/questions/`, maar de GitHub `fetch_file`-functie retourneert voor de bundels Q33 en Q41–44 HTTP 404. De manifestmetadata zijn dus geen bewijs dat de bundelbestanden daadwerkelijk leesbaar/beschikbaar zijn.
- Q33–40 hebben al voorlopige hintdrafts in `editorial-overrides.json`; deze zijn niet visueel gevalideerd. Voor Q41–44 kan ik geen inhoudelijke hints opstellen zonder vraag/context/CV-bron.
- Geen voortgangsstatus of inhoudelijke validatie gewijzigd; geen BiNaS-koppeling toegevoegd. De huidige totals blijven 1.189 vragen, 1.031 not_started, 2 reference_verified, 55 no_binas_needed, 173 hintsDrafted en 38 validated.
- Eerst herstellen/controleerbaar maken van de manifest-bundelbestandspaden of bronbestanden is noodzakelijk. Daarna Q41–44 exact controleren en batch verwerken.


### Batch havo 2023 tijdvak 1 Q41–44 — bundel-fetch opgelost en inhoudelijk verwerkt (24 december 2026)

- De eerdere 404 bleek geen ontbrekende data: manifest bundlePath is relatief aan ai-exam-bundles/. De fetch vroeg ten onrechte het pad zonder die prefix op; ophalen via raw GitHub met het volledige pad werkt. Vraag/contextbeelden staan op broncommit af572c753057da60c3102a87dc7cceb444f14e02.
- Vraagfragmenten, contextfragmenten 19–20 en officiële CV-afbeeldingen voor Q41–44 visueel gecontroleerd.
- Q41 — CV B: lactose → melkzuur door anaerobe dissimilatie; geen directe BiNaS-tabel.
- Q42 — CV noemt verlies van allelen door selectie, weinig fokdieren en inteelt/homozygotie als verklaringen voor afnemende genetische variatie; hints dekken de geaccepteerde oorzaken; geen directe BiNaS-tabel.
- Q43 — CV: onjuist/juist/juist; onderscheid populatie, soort en geslacht; geen directe BiNaS-tabel.
- Q44 — CV: onjuist/onjuist/onjuist; evolutionaire verwantschap uit gemeenschappelijke voorouders en vertakkingen; geen directe BiNaS-tabel.
- Voor elk zijn twee hints vastgelegd en status no_binas_needed gezet na inhoudelijke controle. Voortgang: 1.027 not_started, 59 no_binas_needed, 181 hintsDrafted, 38 validated; 1.189 vragen totaal.
- Geen BiNaS-inhoud of -afbeelding opgeslagen in GitHub of Cloudflare.


### Batch havo 2023 tijdvak 1 Q45–48 — context Nierstenen in de bocht (24 december 2026)

- Vraagfragmenten Q45–48, contextfragmenten 21–23 (niersteenonderzoek, siliconen niermodel en resultatenmatrix) en officiële CV-afbeeldingen visueel gecontroleerd.
- Q45 — CV volgorde 2–3–6–5–1–4: glomerulus, nierbuisje, verzamelbuis, urineleider, blaas, urinebuis; hints over urinevorming en route. Geen directe BiNaS-koppeling.
- Q46 — CV A: P niermerg, Q nierbekken; modelposities gebruikt; geen directe BiNaS-koppeling.
- Q47 — CV C: afhankelijke variabele is aandeel uitgeplaste nierstenen; geen BiNaS nodig.
- Q48 — CV C, alleen uitspraak 2 juist. Resultaten tonen geen dalende uitplas-kans bij grotere stenen (45%, 40%, 50%); hogere positie correspondeert wel met hoger uitplaspercentage (67%, 40%, 29%). De tabel in de examenvraag is de bron.
- Per vraag twee hints toegevoegd; voortgang nu 1.023 not_started, 63 no_binas_needed, 189 hintsDrafted, 38 validated; 1.189 vragen totaal.
- Geen BiNaS-inhoud of -afbeelding opgeslagen in GitHub of Cloudflare.


### Volgende hintdraftbatch — havo 2023 tijdvak 2 Q01–08 (24 december 2026)

- Acht vragen uit de contexten Designerkatten (Q1–5) en Tuberculose-bacterie speelt verstoppertje (Q6–8) zijn met twee voorlopige hints voorzien.
- Q1: kruisingstabel en kans haarloos genotype; Q2: overervingswijze niet vast te stellen op basis van één nakomeling (CV C); Q3: warmteverlies zonder vacht en hogere energiebehoefte; Q4: genotypekans 67% (CV D); Q5: nadelen rechtstreeks koppelen aan kenmerken; Q6: links/rechts oriënteren met hart en kleinere linkerlong; Q7: orgaanomvang 1 kleiner, 2 kleiner, 3 gelijk; Q8: ethische reden voor geen onbehandelde controlegroep bij mogelijk dodelijke infectie.
- De hints zijn uitsluitend op bundeltekst en CV-antwoordtekst gebaseerd. Vraag-, context- en CV-afbeeldingen moeten nog visueel worden gecontroleerd. Daarom staan de acht vragen op `hints_drafted`; geen BiNaS-tabel, `no_binas_needed` of `validated` toegekend.
- Voortgang: 1.015 not_started; 2 reference_verified; 63 no_binas_needed; 197 hintsDrafted; 38 validated.
- Volgende batch: havo 2023 tijdvak 2 Q09–16, na visuele controle van deze draftbatch.


### havo 2023 tijdvak 2 Q09–16 — voorlopige hintdrafts (24 december 2026)

- Q09–13 behandelen tuberculose/afweer: antigeen versus antistof en zwelling (CV A), Golgi en lysosoom (CV D), pH en lysozymwerking, antigeenpresentatie (CV C), en neus-slijmvlies/trilhaarepitheel.
- Q14–16 behandelen mammoetsteppe/ecologie en genetische modificatie: schema met drie posities en plusjes, volledig genoom versus genexpressie (CV A), en term transgeen/GGO/GMO.
- Per vraag twee voorlopige hints toegevoegd. Afbeeldingen konden in deze run niet worden geïnspecteerd; daarom status `hints_drafted`, geen `validated` of BiNaS-tabelclaims.
- Voortgang nu: 1.007 not_started; 2 reference_verified; 63 no_binas_needed; 205 hintsDrafted; 38 validated.
- Volgende batch Q17–24 van havo 2023 tijdvak 2; visuele controle blijft noodzakelijk.


### Volgende batch — havo 2023 tijdvak 2, context mammoetsteppe en witte haai, vragen 17–24 (24 december 2026)

- Voor alle acht vragen zijn twee opeenvolgende, voorlopige hints toegevoegd aan `editorial-overrides.json`; de hints zijn gebaseerd op de beschikbare vraagmetadata en officiële CV-tekst.
- Onderwerpen: hemoglobine-eiwit en aminozuurvolgorde (Q17), mutatie en selectievoordeel bij koude (Q18), populatiegrootte/genetische variatie/inteelt/genetic drift (Q19), voedselweb en correcte pijlrichting (Q20), orgaanfuncties en drie CV-oordelen (Q21), berekening van energievoorraad en dagen (Q22), vettransport via lymfe en bloed (Q23), fitness bij tonische immobiliteit (Q24).
- Er zijn geen BiNaS-tabellen toegevoegd: deze batch is nog niet visueel gecontroleerd en voor de vragen is geen concrete BiNaS-tabel noodzakelijk of voldoende onderbouwd uit de beschikbare bundelgegevens.
- De progressierecords zijn bijgewerkt met de actuele manifestfingerprints en status `hints_drafted`. Vraag/contextbeelden zijn niet visueel gecontroleerd; deze batch is dus niet gevalideerd.
- GitHub-updates: overrides commit `8d016aff7e8fef94160f0c72141c9e25c1558a87`; progress commit `aa3476711c16c814c15365d588f4dc4d413a7704`. De progress-tellingen zijn opnieuw berekend uit de records in het bestand (1.189 vragen; 999 not_started, 2 reference_verified, 63 no_binas_needed, 56 hints_drafted, 38 validated). Dit wijkt af van eerder gerapporteerde aggregaten; de aantallen records/statussen moeten later als afzonderlijke datakwaliteitscontrole worden reconciled.
- Volgende batch: havo 2023 tijdvak 2, vragen 25–32.


### Batch havo 2023 tijdvak 2 Q25–40 (24 december 2026)

- Grotere batch van 16 vragen verwerkt; voor elk zijn twee hints toegevoegd (32 hints totaal) in `editorial-overrides.json`.
- Thema's: zuurstofopname/kieuwgaswisseling en hersenen (Q25), adrenaline/stressreactie (Q26–27), voedselrelaties (Q28), stikstofverwijdering uit mest (Q29), eutrofiëring en tolerantie (Q30), dissimilatie (Q31, Q33), ammonificatie (Q32), reuk en veiligheidsgrens blauwzuurgas (Q34), biologische organisatieniveaus (Q35), homeostase/letterdiagram (Q36), enzymactiviteit en temperatuur bij padden (Q37), gaswisseling (Q38), bescherming van paddeneieren (Q39), interpretatie van drie uitspraken (Q40).
- Hints zijn voorlopig opgesteld vanuit bundelmetadata en CV-tekst. De vraag/contextafbeeldingen zijn niet visueel gecontroleerd; geen BiNaS-tabellen of validatiestatus toegekend. Bij Q36 is expliciet vermeld dat de letterverwijzing alleen met het diagram bevestigd kan worden.
- Overrides commit `a161df4beb8c48497baa3d21c9909aa56cb4e2ae`; progress commit `974f208b5ebbfd5810b95e819e05eeacdddd0d1a`.
- Progressrecord-tellingen herberekend: 1.189 vragen; 983 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 72 `hints_drafted`, 38 `validated`, 31 bestaande referenties die nog verificatie nodig hebben (deze categorie staat los van de bovenstaande status-totalen).
- Volgende batch: havo 2023 tijdvak 2 Q41–48.


### Batch havo 2023 tijdvak 2 Q41–46 — voorlopige hints (24 december 2026)

- Q41–46 (context Paddentrek): zes vragen, twaalf hints toegevoegd. Q41 ecologische gevolgen invasieve brulkikker; Q42 onderzoek en uitsluiten van andere factoren; Q43–44 licht/donker en roodlichtresultaten; Q45 staafjes/kegeltjes; Q46 lichtkleurkeuze en verkeersveiligheid.
- Drafts gebaseerd op bundelmetadata en CV-tekst; beelden niet visueel gecontroleerd. Geen BiNaS-koppelingen en geen validatie toegekend.
- Manifest/contextgroep bevat vragen 37–46; Q47–48 zijn niet aanwezig in deze examengroep.
- Progress-totalen opnieuw berekend op basis van de records. Bestaande referenties in verificatie blijven een aparte categorie.
- Volgende batch: controleer de actuele manifest op de volgende examengroep met nog niet behandelde vragen.


### Batch havo 2021 tijdvak 1 Q01–16 — voorlopige hints (24 december 2026)

- Voor Q01–16 zijn 32 hints toegevoegd (twee per vraag) aan `editorial-overrides.json`. Onderwerpen: teek en monddelen/afweer (Q01–07), onderzoeksopzet met bonenplanten en Marsgrond (Q08), assimilatie/dissimilatie en stikstofkringloop (Q09–12), galstenen en anatomische plaatsbepaling (Q13–14), gal en vetvertering (Q15), procesroute in een schema (Q16).
- De hints zijn voorlopig opgesteld op basis van beschikbare bundelgegevens en CV-informatie. De vraag- en contextbeelden zijn niet visueel geïnspecteerd. Met name de letterverwijzingen bij Q13–14 en de nummerroute bij Q16 moeten nog aan de oorspronkelijke schema-afbeeldingen worden getoetst.
- Er zijn geen BiNaS-tabellen gekoppeld en geen vragen gevalideerd. Alle zestien voortgangsrecords zijn bijgewerkt naar `hints_drafted` met de actuele manifestfingerprints.
- Progress-totalen zijn opnieuw uit de records berekend: 1189 vragen; 961 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 94 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen wachten apart op verificatie.
- Volgende batch: havo 2021 tijdvak 1 Q17–32.


### Batch havo 2021 tijdvak 1 Q17–24 — voorlopige hints (24 december 2026)

- Acht vragen, zestien hints toegevoegd. Q17 ultrafiltratie in de nieren; Q18 galemulgering en vetvertering; Q19 isolatie bij klassieke veredeling; Q20 mutatie; Q21 celdifferentiatie; Q22 erfelijke kenmerken van chrysantenrassen; Q23 controle van omgevingsfactoren in onderzoek; Q24 DNA-fingerprint en nucleotidenvolgorde.
- Drafts gebaseerd op bundelgegevens en CV-tekst. Vraag- en contextbeelden zijn niet visueel gecontroleerd; bij Q20 en Q21 zijn de hints daarom bewust algemeen gehouden. Geen BiNaS-tabellen gekoppeld en geen validatie toegekend.
- Progress-totalen herberekend uit de records: 1189 vragen; 953 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 102 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen wachten apart op verificatie.
- Volgende batch: havo 2021 tijdvak 1 Q25–32.


### Batch havo 2021 tijdvak 1 Q25–32 — voorlopige hints (24 december 2026)

- Acht vragen, zestien hints toegevoegd. Q25 DNA en erfelijke informatie; Q26 codons en nucleotiden (17 aminozuren = 51 nucleotiden); Q27 herkenning van Conus-soorten; Q28 volgorde van neurale regulatie; Q29 fotosynthese en voedingsstoffen voor fytoplasma's; Q30 transport in bastvaten; Q31 mutualisme tussen dwergcicade en fytoplasma; Q32 onderzoeksvoorspelling over aantallen dwergcicaden op besmette planten.
- Drafts gebaseerd op bundelgegevens en CV-tekst. Vraag- en contextbeelden zijn niet visueel gecontroleerd; met name Q25, Q27 en Q28 vragen nog controle van de exacte sequentie/soortkenmerken/schema-afbeelding. Geen BiNaS-tabellen gekoppeld en geen validatie toegekend.
- Progress-totalen herberekend uit de records: 1189 vragen; 945 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 110 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen wachten apart op verificatie.
- Volgende batch: havo 2021 tijdvak 1 Q33–40.


### Batch havo 2021 tijdvak 1 Q33–43 — voorlopige hints (24 december 2026)

- Grotere batch van elf vragen; 22 hints toegevoegd. Q33 genexpressie (RNA/eiwit versus aantal genen); Q34 karyotype bij 18p-tetrasomie; Q35 shunt tussen hartboezems en druk in longcirculatie; Q36 effect van lage pH op speekselamylase; Q37 producenten als ontbrekend trofisch niveau; Q38 energieverbruik en vetverbranding bij ontwaken; Q39 controlegroep met fysiologische zoutoplossing zonder schimmel; Q40 temperatuurpieken en ontwaken; Q41 conclusies over EUPd en NAPd.
- Hints gebaseerd op bundelmetadata, actuele syllabusclassificatie en officieel CV. Vraag- en contextbeelden zijn niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle elf voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen opnieuw berekend uit de records: 1189 vragen; 936 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 119 `hints_drafted`, 38 `validated`. De 31 bestaande verwijzingen blijven een afzonderlijke verificatiecategorie.
- Volgende batch: havo 2021 tijdvak 2, eerste nog onbehandelde vragen volgens manifest.


### Aanvulling batch havo 2021 tijdvak 1 Q42–43 (24 december 2026)

- Q42: onderscheid aangeboren/niet-specifieke afweer (fagocytose door macrofagen) en specifieke afweer (B-celdeling en antistofproductie); CV-volgorde niet–wel–niet.
- Q43: verworven immuniteit verandert het genotype niet en wordt niet aan nakomelingen doorgegeven.
- Twee hints per vraag toegevoegd. Ook deze hints zijn voorlopig: vraag/contextbeelden niet visueel geïnspecteerd, geen BiNaS-koppeling of validatie.
- Voortgangsrecords Q42–43 bijgewerkt; actuele tellingen: 1189 vragen; 934 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 121 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen wachten apart op verificatie.
- Volgende batch: havo 2021 tijdvak 2, eerste nog onbehandelde vragen volgens manifest.


### Batch havo 2021 tijdvak 2 Q01–16 — voorlopige hints (24 december 2026)

- Batch van zestien vragen; 32 hints toegevoegd. Onderwerpen: retinitis pigmentosa en staafjes; stamboom en overervingspatroon; netvlieslagen en neurale verwerking; lichtdrempels en zenuwimpulsen; visuele schors; controlegroep bij bionisch oog; osmose bij zilte landbouw; bladkenmerken en verdamping; vacuole en zoutopslag; zouttolerantie en rekenkundige opbrengstgrens; stikstofkringloop; duurzaamheid van kunstmest; interpretatie van grafieken; ademhalingsspieren bij diepe inspiratie; ADH en waterresorptie; diffusie bij longoedeem.
- Drafts gebaseerd op bundelmetadata, syllabusclassificatie en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd; bij Q03 is de letter S daarom niet aan een celtype gekoppeld zonder de afbeelding. Geen BiNaS-tabellen toegevoegd en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 918 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 137 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2021 tijdvak 2 Q17–32, indien aanwezig in manifest.


### Batch havo 2021 tijdvak 2 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Onderwerpen: regelkring ademhaling en neurotransmitters; commensalisme en celkenmerken van malariaparasiet; kruisingsschema bij genetisch gemodificeerde muggen; ecologische functies van muggen; energiehuishouding en lichaamsgrootte bij hommels; biotische factoren en evolutie; selectie door bestuiving; bloedsomloop van parasiet; darmbeschadiging; betrouwbaarheid/validiteit; voedselweb; abiotische tolerantie van Amerikaanse vogelkers.
- Hints gebaseerd op bundelmetadata, actuele syllabusclassificatie en officieel CV. Beeldschema's zijn niet visueel gecontroleerd; bij Q17 en Q21 zijn daarom expliciete aanwijzingen opgenomen om de ingevulde posities aan het originele schema te toetsen. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 902 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 153 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2021 tijdvak 2 Q33–48, indien aanwezig in manifest.


### Batch havo 2021 tijdvak 2 Q33–42 — voorlopige hints (24 december 2026)

- Tien vragen, twintig hints. Onderwerpen: genetische variatie en overleving; hout- en bastvaten; hergroei van Amerikaanse vogelkers; nadelen van schapenbegrazing; tabelinterpretatie van bestuivings-/voorkeursgegevens; voedselrelatie en selectie bij struikhaantjes; adrenaline en bronchiën; opbouw van specifieke afweer; voorlopercellen van IgE-producerende cellen en eosinofiele granulocyten; koppeling van grafiekstaaf aan behandelgroep.
- Hints gebaseerd op bundelmetadata en officieel CV. Tabellen/grafieken en vraag/contextbeelden zijn niet visueel geïnspecteerd; bij Q37 en Q42 zijn de hints bewust op de CV-uitkomst gericht en is de exacte grafiekinterpretatie nog te controleren. Geen BiNaS-koppelingen of validatie toegekend.
- Alle tien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 892 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 163 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Manifest bevat geen havo 2021 tijdvak 2 Q43–48. Volgende batch: volgende examengroep met nog niet behandelde vragen.


### Batch havo 2021 tijdvak 3 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Onderwerpen: trofisch niveau en temperatuurtolerantie van Garra rufa; soortvorming en natuurlijke selectie; specifieke afweer en eiwitallergenen; klassieke veredeling en verwantschap van allergenen; zuurstof, aerobe dissimilatie en actief transport; stikstofkringloop en symbiose in wijngaarden; stikstofafvoer door oogst; schimmelgroei op beschadigde druiven; anaerobe gistdissimilatie en abiotische factoren bij wijnbereiding.
- Hints gebaseerd op bundelmetadata, syllabusclassificatie en officieel CV. Vraag/contextbeelden en grafieken niet visueel geïnspecteerd; bij Q02 en Q08 is de exacte grafiek-/tabelinterpretatie dus nog te controleren. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 876 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 179 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2021 tijdvak 3 Q17–32, indien aanwezig in manifest.


### Batch havo 2021 tijdvak 3 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Onderwerpen: osmotische waarde en waterresorptie bij diabetes; nefron en niermodel; auto-immuunreactie bij diabetes type 1; stamceldifferentiatie; lever en insuline; mutualisme tussen koraalpoliep en zoöxanthellen; fotosynthese en CO2; temperatuurtolerantie van symbionten; bypasses, afweer en vaattypen; anatomische ligging van het hart; neurale symptomen en recessieve allelen.
- Hints gebaseerd op bundelmetadata, syllabusclassificatie en officieel CV. Schema's/diagrammen niet visueel geïnspecteerd; bij Q18 en Q27 zijn de CV-labels expliciet als nog te controleren aangemerkt. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 860 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 195 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2021 tijdvak 3 Q33–48, indien aanwezig in manifest.


### Batch havo 2021 tijdvak 3 Q33–43 — voorlopige hints (24 december 2026)

- Elf vragen, 22 hints. Onderwerpen: genexpressie bij kwiekerouder; onderzoeksopzet rond mutatie; methaanvorming en verbranding; koolstofkringloop en broeikaseffect; voerefficiëntie en milieuwinst; UV-schade aan het netvlies; erfelijkheid en zon/hitte; berekening blootstellingsduur uit zonkracht; thermoregulatie; hormonale regelkring.
- Hints zijn voorlopig opgesteld op basis van bundelmetadata en het officiële CV. De originele vraag- en contextbeelden zijn niet visueel gecontroleerd. Met name de MC-redeneringen bij Q33–36, Q40 en Q42 zijn daarom bewust algemeen gehouden. Geen BiNaS-koppelingen of validatiestatus toegekend.
- Alle elf voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 849 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 206 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Geen Q44–48 in deze examengroep. Volgende nog onbehandelde manifestitems zijn de resterende vragen uit havo 2022 tijdvak 1.


### Batch havo 2022 tijdvak 1 — resterende vraagkoppelingen (Q01, Q06, Q11, Q15–21, Q26–27, Q30–31, Q33, Q40, Q43–44) — voorlopige hints (24 december 2026)

- Achttien vragen, 36 hints toegevoegd. Onderwerpen: duurzame palmolie; onderzoeksvaardigheden; stamcellen; similariteit en biodiversiteit; bestuiving door zonnedauw; ecologische effecten van exoten; gecontroleerde geurproeven; bacteriële transplantatie en antibioticum; experimenteel ontwerp met wasmiddel; organisatieniveaus; erfelijkheid; genetische modificatie en natuurlijke/seksuele selectie; vaccinatie; gaswisseling; functionele betekenis van kale gierenkoppen; nieruitscheiding; verspreiding van infectieziekten rond kadavers.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. Voor MC-vragen waarvan de antwoordopties niet in de bundeltekst zijn opgenomen, zijn de hints bewust op het onderliggende concept gericht en blijft de exacte optie-redenering voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle achttien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 831 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 224 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende open items volgens manifest: havo 2022 tijdvak 2 Q07–08, daarna havo 2024 tijdvak 1.


### Batch havo 2022 tijdvak 2 Q07–08 + havo 2024 tijdvak 1 Q01–16 — voorlopige hints (24 december 2026)

- Achttien vragen, 36 hints. Havo 2022 t2: stofwisseling en contextgegevens bij avocado's. Havo 2024 t1: anatomie/functie hartklep, bloedstroom en hartcyclus, bloedstolling, afweer, stamceldifferentiatie, assimilatie/dissimilatie, overerving bij slakken, homeostase, natuurlijke selectie, onderzoeksopzet bij stedelijke versus landelijke slakken, taxonomische indeling en schaalberekening van een brandhaar.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. Voor letterantwoorden en schema-/afbeeldingsvragen zijn de hints bewust conceptueel gehouden en is de exacte koppeling nog te controleren. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle achttien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 813 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 242 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2024 tijdvak 1 Q17–32.


### Batch havo 2024 tijdvak 1 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Onderwerpen: denaturatie van eiwitten; biodiversiteit en natuurlijke vijanden van eikenprocessierups; vraat, fotosynthese en eikelvorming; mutualisme; duurzaamheid; chromosomen bij syndroom van Swyer; negatieve terugkoppeling van oestradiol/FSH; voortplantingsanatomie en routeschema's; nieruitscheiding; lever en gal; tweelingen en genetische versus omgevingsinvloeden.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. De letter-/nummerkoppelingen in Q24, Q26 en Q27 zijn daarom expliciet voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 797 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 258 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2024 tijdvak 1 Q33–48, indien aanwezig in manifest.


### Batch havo 2024 tijdvak 1 Q33–45 — voorlopige hints (24 december 2026)

- Dertien vragen, 26 hints. Onderwerpen: auto-immuunreactie en neurale signaaloverdracht; afweerlabels; energiestroom in voedselketens; essentiële aminozuren; kringloop van stoffen; volgorde van ecologische processen; trofische niveaus; eutrofiëring; osmose bij zout grondwater; celdifferentiatie; melkzuurgisting/anaerobe dissimilatie.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. De MC- en labelvragen zijn daarom conceptueel geformuleerd; exacte optie-/labelkoppeling blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle dertien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 784 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 271 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Geen Q46–48 in deze examengroep. Volgende batch: havo 2024 tijdvak 2 Q01–16.


### Batch havo 2024 tijdvak 2 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Onderwerpen: mestkringloop en mestkevers; bodemstructuur en voedingsstoffen; darmvlokken en opname; voedselweb en prooien van egels; onderzoeksopzet met runderen en nematoden; huid/littekenweefsel en pigment; hartminuutvolume; adrenaline; sinusknoop; ecologische effecten en gifstoffen bij gifkikkers; accumulatie; genetische variatie, gifresistentie en natuurlijke selectie.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. De MC-opties en labels zijn waar nodig conceptueel toegelicht; exacte visuele koppeling blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 768 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 287 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2024 tijdvak 2 Q17–32.


### Batch havo 2024 tijdvak 2 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Onderwerpen: fysiologie en mutaties bij gifkikkers; dieet en gifopname; genetische variatie en ziektegevoeligheid bij bomen; enzymremming door bacteriële effector; bladgroen, fotosynthese en vruchtgroei; DNA-detectie van bacteriën; onderzoeksopzet met speurhonden; voedsel-/ecologische relaties; afweer bij levertransplantatie; leverfunctie; erfelijkheid; anaerobe dissimilatie; mitochondriën en ATP; enzymactiviteit en temperatuur.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. De MC-antwoorden zijn waar nodig conceptueel toegelicht; exacte optie-redenering blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 752 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 303 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2024 tijdvak 2 Q33–48, indien aanwezig in manifest.


### Batch havo 2024 tijdvak 2 Q33–48 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Onderwerpen: ABO-bloedgroepen en kruising; ademhaling; bloedvaten rond de lever; afweeronderdrukking na transplantatie; energiestroom en populatiedynamiek bij zeebaars; voortplanting en visserij; afvalstoffen uit viskweek; duurzaamheid van visproductie; antibioticumresistentie; myeline en impulsgeleiding; Gamma Knife, neurale regulatie en mutaties; vergelijking behandeling en klassieke operatie; transport via de bloedsomloop.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. MC-vragen en letterschema's zijn daarom conceptueel toegelicht; exacte optie-/labelkoppeling blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 736 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 319 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2025 tijdvak 1 Q01–16.


### Batch havo 2025 tijdvak 1 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: zeearend en Fanconi-anemie. Onderwerpen: ecosysteemdynamiek en toppredatoren; natuurlijke migratie; accumulatie/biomagnificatie van insecticiden; onderzoeksvaardigheden; genetische variatie en inteelt; abiotische factoren en broedsucces; DNA-analyse/karyotype; onderscheid meetwaarden; afhankelijkheid van voedsel- en nestbronnen; commensalisme; erfelijkheid van Fanconi-anemie; functies en tekorten van bloedbestanddelen; bloedtransfusiecompatibiliteit; celdifferentiatie en afweer.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. MC-vragen zijn conceptueel toegelicht; exacte optie-redenering blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 720 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 335 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2025 tijdvak 1 Q17–32.


### Batch havo 2025 tijdvak 1 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Fanconi-anemie, eendenkroos en de Bajau. Onderwerpen: stamceldifferentiatie; fotosynthese; geslachtelijke en ongeslachtelijke voortplanting; procesvolgorde; assimilatie en dissimilatie; onderzoeksvariabelen bij plantenteelt; energieverlies als warmte; essentiële aminozuren; duurzaamheid van verticale landbouw; ademhalingsregulatie bij duiken; milt en rode bloedcellen; hemoglobine; DNA in lichaamscellen; onderzoeksopzet rond miltgrootte.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. Schema's en MC-vragen zijn conceptueel toegelicht; exacte visuele koppeling blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 704 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 351 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2025 tijdvak 1 Q33–48, indien aanwezig.


### Batch havo 2025 tijdvak 1 Q33–48 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Bajau, gevaarlijke sporen en eieren met spek. Onderwerpen: overerving; natuurlijke selectie en miltgrootte; slijm en trilhaartjes in de luchtwegen; plantencelstructuren; neurale regulatie; werking van azolen op ergosterolsynthese; mutaties; kringloop van stoffen; zetmeelopslag; nieruitscheiding; synaptische signaaloverdracht; onderzoeksvaardigheden en smaakdrempelwaarden.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. De schema-/MC-koppelingen zijn waar nodig conceptueel toegelicht en blijven voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 688 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 367 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2025 tijdvak 2 Q01–16.


### Batch havo 2025 tijdvak 2 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: tetralogie van Fallot, zwarte kip/fibromelanose, groene energie en ademtherapie bij long covid. Onderwerpen: hartspier en drukverhoudingen; zuurstoftransport en aerobe dissimilatie; genetische overerving en complexe mutaties; inteelt; enzymatische afbraak van polysachariden; alcoholgisting; aerobe dissimilatie; duurzame landbouw/energie; bio-ethanol- en CO2-berekening; korte koolstofkringloop; genetische factoren bij long covid.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. MC-vragen zijn conceptueel toegelicht; exacte optie-redenering blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 672 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 383 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2025 tijdvak 2 Q17–32.


### Batch havo 2025 tijdvak 2 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: ademtherapie bij long covid, Project Partridge en Koeientoilet. Onderwerpen: afweerreacties (plasmacellen, cytotoxische T-cellen, antigeenherkenning); controlegroep en onderzoeksopzet; ademhalingsregulatie; energiestromen; eiwitten als bouwstoffen voor kuikens; voedselrelaties; timing van ecologisch onderzoek; stikstof in urine en mest; homeostase; autotrofie en fotosynthese bij zonnedauw; populatiedynamiek.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. MC-vragen zijn conceptueel toegelicht; exacte optie-redenering blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 656 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 399 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2025 tijdvak 2 Q33–48.


### Batch havo 2025 tijdvak 2 Q33–44 — voorlopige hints (24 december 2026)

- Twaalf vragen, 24 hints. Contexten: Koeientoilet, Kameleon bekent kleur en Nierfalen bij katten. Onderwerpen: stikstofbeschikbaarheid en concurrentie tussen planten; biotische en abiotische overlevingsfactoren; soortvorming en reproductieve isolatie; populatiedynamiek; enzymactiviteit en temperatuur; snelle neurale kleurregeling; erfelijkheid; nierbouw en urinevorming; filtratie en terugresorptie; aminozuurtransport naar levercellen.
- Q45–48 ontbreken in de huidige manifest; daarom zijn alleen de twaalf aanwezige vragen verwerkt. Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd; geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle twaalf voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 644 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 411 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2026 tijdvak 1 Q01–16.


### Batch havo 2026 tijdvak 1 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Vanya in actie, Bedreigingen voor de beekprik en Razendsnelle adaptatie bij olifanten. Onderwerpen: ademhaling en gaswisseling; neurale regulatie; hartslagvolume en bloeddruk; assimilatie/dissimilatie; nutriënten in oppervlaktewater; licht, temperatuur en algengroei; gestroomlijnde visvorm; voedselweb; celdifferentiatie; onderzoeksvaardigheden en grafiekinterpretatie; vispassages en voortplanting; selectie op slagtandloosheid met berekeningen uit 1977 en 2000.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en grafieken niet visueel geïnspecteerd. MC-vragen en schema's zijn conceptueel toegelicht; exacte optie-redenering blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 628 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 427 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2026 tijdvak 1 Q17–32.


### Batch havo 2026 tijdvak 1 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Razendsnelle adaptatie bij olifanten, Plantenveredeling voor biologische landbouw en Gastric bypass. Onderwerpen: natuurlijke selectie en erfelijke slagtandloosheid; genenpool en genetische variatie; ecosysteemverandering door olifanten; stikstofverlies en stikstofbinding door knolletjesbacteriën; voedselrelaties; experimentele vergelijking van vruchtwisseling en monocultuur; genexpressie (DNA–RNA–receptor–effector); mutaties en eiwitbinding; koolhydraat- en eiwitvertering; gevolgen van gastric bypass voor vertering, resorptie en gastrine.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. MC-vragen zijn conceptueel toegelicht; exacte optie-redenering blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 612 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 443 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2026 tijdvak 1 Q33–48.


### Batch havo 2026 tijdvak 1 Q33–43 — voorlopige hints (24 december 2026)

- Elf vragen, 22 hints. Contexten: Giraffen: aparte soorten en Mastitis bestrijden zonder antibiotica. Onderwerpen: DNA en genetische verwantschap; soortvorming en reproductieve isolatie; evolutionair denken; hormonale regulatie; mechanische en chemische afweerbarrières; ontstekingsreactie (vaatverwijding en vaatpermeabiliteit); plasmacellen; specifieke afweer en natuurlijke selectie.
- Q44–48 ontbreken in de huidige manifest; daarom zijn alleen de elf aanwezige vragen verwerkt. Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd; MC-opties conceptueel toegelicht maar niet visueel gecontroleerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle elf voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 601 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 454 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2026 tijdvak 2 Q01–16.


### Batch havo 2026 tijdvak 2 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Schrik voor een prik en Bon bini na Boneiru. Onderwerpen: vaccinatie en specifieke afweer; voedselrelaties; virusbeschadiging van luchtwegepitheel en bacteriële infecties; bloedtransport; neurale/autonome schrikreactie; aangeboren en specifieke afweer; reducenten en zuurstofverbruik bij afbraak; assimilatie/dissimilatie; nieruitscheiding; exoten; eutrofiëring en concurrentie tussen zeegrassen; abiotische onderzoeksfactoren; onderbouwde conclusies; effecten van klimaatverandering op ecosystemen.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. MC-vragen conceptueel toegelicht; exacte optie-redenering blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 585 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 470 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2026 tijdvak 2 Q17–32.


### Batch havo 2026 tijdvak 2 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Oma's aan de top, Kiezen voor vegan en De Vel-bloedgroep. Onderwerpen: voedselrelaties en concurrentie; evolutionaire interpretatie van gedrag; groepsgedrag bij voedselschaarste; eiwitvertering; assimilatie/dissimilatie; essentiële aminozuren; onderzoeksconclusies; hemoglobine en zuurstoftransport; mutaties; microbiële productie van vitamine B12; energieverlies in voedselketens en landgebruik; transfusiecompatibiliteit bij de Vel-bloedgroep; genexpressie en overerving.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. MC-vragen conceptueel toegelicht; exacte optie-redenering blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 569 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 486 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2026 tijdvak 2 Q33–48.


### Batch havo 2026 tijdvak 2 Q33–46 — voorlopige hints (24 december 2026)

- Veertien vragen, 28 hints. Contexten: Katten bekennen kleur en Paarden voeren zonder brokken. Onderwerpen: melaninesynthese (tyrosine/tyrosinase); RNA versus DNA; puntmutatie en stopcodon; allelen en pigmentvorming; denaturatie van eiwitten; overerving en vachtkleurpatronen; vertering van plantaardig voer; enzymactiviteit bij lage temperatuur; osmotische waarde en waterresorptie; onderzoeksconclusies; soortvorming.
- Q47–48 ontbreken in de huidige manifest; daarom zijn alleen de veertien aanwezige vragen verwerkt. Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle veertien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 555 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 500 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: de resterende vwo-vragen vanaf vwo 2021 tijdvak 1.


### Batch vwo 2021 tijdvak 1 Q02, Q04–18 — voorlopige hints (24 december 2026)

- Zestien aanwezige vragen, 32 hints. Contexten: Ledlampjes voorkomen hartritmestoornis, Een vismigratierivier en Yoghurt zonder klonten. Q03 ontbreekt in de manifest en is niet ingevuld. Onderwerpen: bloedsomloop; transgenen en genregulatie; homeostase; defibrillator versus pacemaker; visgroei en predatie; modelvorming; uitscheiding en osmoregulatie; ionentransport in kieuwcellen (Cl−, Na+, K+, Na-K-pomp en ATP); microvilli; acclimatisatie aan zout/zoet water; enzymatische eiwitafbraak en yoghurtfermentatie; DNA.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en modellen niet visueel geïnspecteerd. MC-vragen conceptueel toegelicht; exacte optie-redenering blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 539 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 516 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: de resterende vwo 2021 tijdvak 1-vragen in manifestvolgorde.


### Batch vwo 2021 tijdvak 1 Q19, Q21–35 — voorlopige hints (24 december 2026)

- Zestien aanwezige vragen, 32 hints. Q20 ontbreekt in de manifest en is niet ingevuld. Contexten: Yoghurt zonder klonten, Aardappels veredelen en Teken en de ziekte van Lyme. Onderwerpen: bacteriële afweer tegen bacteriofagen (CRISPR-Cas), co-evolutie en selectiedruk; recombinatie; klonale aardappelteelt en omgevingsinvloed; solanineberekening; kruisingstabellen, genotypekansen en PVS-resistentie; kruisbestuiving en genetische diversiteit; zaadvermeerdering; productiviteit versus opbrengst; energieverlies in voedselketens; besmettingskans door tekenstadia; sekseverschillen in bloedmaaltijden; afweer.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 523 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 532 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: de resterende vwo 2021 tijdvak 1-vragen in manifestvolgorde.


### Batch vwo 2021 tijdvak 1 Q36–39 — voorlopige hints (24 december 2026)

- Vier vragen, acht hints. Context: Teken en de ziekte van Lyme. Onderwerpen: afweer tegen Borrelia; voedselrelatie/predatie tussen nematoden en bacteriën; bestrijding van teken met lokschapen zonder verdere verspreiding.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle vier voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 519 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 536 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: volgende onbewerkte vwo-vragen in manifestvolgorde.


### Batch vwo 2021 tijdvak 2 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Alternatieven voor ‘de pil’, Trekganzen en Slim gemodificeerd eiwit tegen koolmonoxidevergiftiging. Onderwerpen: hormonale terugkoppeling via hypothalamus/hypofyse; diploïde en haploïde cellen; DNA; vertering van MIS; retinolzuur en genregulatie; ganzen en klimaatverandering; consumenten en kringlopen; Daphnia en algengroei (experimenteel ontwerp); afweer; voor- en nadelen van trekgedrag; CO-vergiftiging, hemoglobine en hartminuutvolume; diffusie en concentratieverschil.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. MC-vragen conceptueel toegelicht; exacte optie-redenering blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 503 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 552 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2021 tijdvak 2 Q17–32.


### Batch vwo 2021 tijdvak 2 Q17–29, Q31–33 — voorlopige hints (24 december 2026)

- Zestien aanwezige vragen, 32 hints. Q30 ontbreekt in de manifest en is niet ingevuld. Contexten: Slim gemodificeerd eiwit tegen koolmonoxidevergiftiging, Huidmondjes in de middeleeuwen en De hielprik en PKU. Onderwerpen: ATP-afhankelijke ionenpompen en impulsgeleiding; DNA-tripletmutaties en glutamine; transportschema; conservering van plantenresten door zuurstofuitsluiting; epigenetische genexpressie; natuurlijke selectie op huidmondjesdichtheid; plantentransport, fotosynthese en gaswisseling; CO2 en broeikaseffect; landgebruik en koolstofvastlegging; fenylalanine/tyrosine bij PKU; BH4, dopamine en prolactine; aminozuurtransport naar de hersenen.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 487 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 568 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: volgende onbewerkte vwo 2021 tijdvak 2-vragen in manifestvolgorde.


### Batch vwo 2021 tijdvak 2 Q34–39 — voorlopige hints (24 december 2026)

- Zes vragen, twaalf hints. Contexten: De hielprik en PKU en Veroudering en verjonging. Onderwerpen: recessieve overerving en dragerschap; Hardy-Weinberg-berekening van dragerfrequentie; onderzoeksvaardigheden; mutaties en veroudering; veranderingen in afweer met leeftijd; genregulatie.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zes voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 481 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 574 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: volgende onbewerkte vwo-vragen in manifestvolgorde.


### Batch vwo 2021 tijdvak 3 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Koraalverbleking en Antivrieseiwitten. Onderwerpen: symbiose tussen koralen en algen; lichtafhankelijkheid en fotosynthese; isotopenlabel 13C en voedselroutes via detritus; kringlopen; lichtreactie/donkerreactie; endocytose/exocytose van symbionten; selectie en evolutie bij koralen; homeostase; transport en membraanprocessen; hydrofiele/hydrofobe zijden van antivrieseiwitten; leesraamverschuiving en codons; eiwitsynthese; trypsine versus AFGP; homologie en soortvorming.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 465 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 590 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2021 tijdvak 3 Q17–32.


### Batch vwo 2021 tijdvak 3 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Baby met drie ouders, Het C4-rijstproject en Gemodificeerde zweepwormen tegen de ziekte van Crohn. Onderwerpen: mitochondriale overerving en energieproductie; ATP-tekort en celdifferentiatie; maternale overdracht van mitochondriaal DNA; teeltmaatregelen; C4-fotosynthese en fotorespiratie; onderzoeksconclusies; fotosysteem II; genregulatie; duurzaamheid; vertering en glucoseopname; T-suppressorcellen; afweer en microbioom bij Crohn.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 449 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 606 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2021 tijdvak 3 Q33–48.


### Batch vwo 2021 tijdvak 3 Q33–36 — voorlopige hints (24 december 2026)

- Vier vragen, acht hints. Context: Gemodificeerde zweepwormen tegen de ziekte van Crohn. Onderwerpen: IL-10 en hormonale/cytokine-regulatie; TGFβ, genregulatie en celdeling; mutaties en darmkankerrisico; onderscheid symptoombestrijding en genezing.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle vier voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 445 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 610 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: volgende onbewerkte vwo-vragen in manifestvolgorde.


### Batch vwo 2022 tijdvak 1 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Gevaarlijk afslankmiddel, Zeegrasherstel in de Waddenzee en Tijgermuggen. Onderwerpen: waterverlies versus vetverlies; hormonale waterregulatie; ureum en osmotische gradiënt in de nier; EPO en rode bloedcellen; DNA-adducten en guanine; TP53 en tumoronderdrukking; introns en splicing; mutaties; onderzoeksvaliditeit van adduct- versus mutatiemeting; aanpassing van zeegras aan getijden; eutrofiëring en lichtbeperking; genetische variatie en kwetsbaarheid van zeegras; factorieel onderzoeksontwerp; levensstadia van tijgermuggen; daglengte als seizoenssignaal.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 429 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 626 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2022 tijdvak 1 Q17–32.


### Batch vwo 2022 tijdvak 1 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Tijgermuggen, Evolutie van de menstruatie en Lachgas, geen onschuldige partydrug. Onderwerpen: natuurlijke selectie en founder effect; parasitisme/commensalisme; beoordeling van geneesmiddelen; hormonale regulatie van de menstruatiecyclus en het gele lichaam; placenta en foetale voeding; evolutionaire betekenis van miskraam; celcommunicatie via cAMP; neurale signaaloverdracht en transport van zuurstof.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 413 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 642 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2022 tijdvak 1 Q33–48.


### Batch vwo 2022 tijdvak 1 Q33–39 — voorlopige hints (24 december 2026)

- Zeven vragen, veertien hints. Context: Lachgas, geen onschuldige partydrug. Onderwerpen: neurale signaaloverdracht; myeline en saltatoire impulsgeleiding; auto-immuunreactie tegen Schwann-cellen; antistoffen en macrofagen; vitamine B12-opname via haptocorrine en intrinsieke factor; orale versus geïnjecteerde B12-toediening.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zeven voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 406 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 649 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: volgende onbewerkte vwo-vragen in manifestvolgorde.


### Batch vwo 2022 tijdvak 2 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: NIPT, De fipronilcrisis in de pluimveesector en Bruinvis werd rivierbewoner. Onderwerpen: herkomst van moederlijk en foetaal DNA; PCR; geslachtschromosomen; echografie; bloedverlies door vogelmijten; neurale regulatie; berekening van blootstelling en normvergelijking; accumulatie; natuurlijke selectie op resistentie; DNA-fragmenten en repeterende sequenties; soortvorming.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en tabellen niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 390 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 665 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2022 tijdvak 2 Q17–32.


### Batch vwo 2022 tijdvak 2 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Bruinvis werd rivierbewoner, Warkruid verbindt planten en Gene drive voor malariabestrijding. Onderwerpen: hormonale waterregulatie; osmoregulatie; soortvorming door selectie en reproductieve isolatie; parasitaire planten en fotosynthese; RNA-interferentie en genexpressie; suikertransport tussen gastheer en parasiet; controle-experimenten voor signaaloverdracht; jasmijnzuur en afweer; co-evolutie; commensalisme en parasitisme; malaria-overdracht; bloedtransport; antigeenpresentatie via MHC-I en cytotoxische T-cellen.
- Bij Q22 is het correctievoorschrift aangevuld: zowel A als B wordt goedgekeurd. Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 374 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 681 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2022 tijdvak 2 Q33–48.


### Batch vwo 2022 tijdvak 2 Q33–43 — voorlopige hints (24 december 2026)

- Elf vragen, 22 hints. Contexten: Gene drive voor malariabestrijding en Mosselen voorkomen vissterfte. Onderwerpen: gene drive en voortplanting; bilirubine en leveruitscheiding; eiwitsynthese; selectie van gemodificeerde organismen; overerving en populatie-effecten; primaire productie en koolstofvastlegging; chlorofyl-a als maat voor fytoplankton; watermenging, nutriënten en fotosynthese; reducenten, zuurstofverbruik en de ecologische rol van mosselen.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle elf voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 363 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 692 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: volgende onbewerkte vwo-vragen in manifestvolgorde.


### Batch vwo 2022 tijdvak 3 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Meldonium, Zwart door springend gen en Fosfietbemesting in strijd tegen onkruid. Onderwerpen: Na+-cotransport en Na-K-pomp; ATP-opbrengst bij vetzuuroxidatie en citroenzuurcyclus; zuurstof- en energievoorziening; genregulatie; natuurlijke selectie bij berkenspanners; Hardy-Weinberg en dominante/recessieve fenotypen; selectie versus mutatie; springende genen; genetische variatie; pioniersoorten; fotosynthese en aminozuren als bouwstenen van enzymen.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en grafieken niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 347 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 708 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2022 tijdvak 3 Q17–32.


### Batch vwo 2022 tijdvak 3 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Fosfietbemesting in strijd tegen onkruid, Domesticatiesyndroom en Planten maken nieuw poliovaccin. Onderwerpen: persistentie van bestrijdingsmiddelen; onafhankelijk ontstaan van resistentie; assimilatie/dissimilatie; overerving van het ptxD-transgen; fosfiet versus fosfaat als voedingsbron; bemesting en groenbemesters; nutriënten in oppervlaktewater; validiteit en betrouwbaarheid; mutaties; kruisingen en fenotypen; celdifferentiatie en migratie van pigmentcelvoorlopers; sympathische regulatie; CRH/ACTH-hormoonroute; motorische neuronen en herstel van spieraansturing.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden en schema's niet visueel geïnspecteerd. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 331 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 724 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2022 tijdvak 3 Q33–48.


### Batch havo 2025 tijdvak 2 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: ademtherapie bij long covid, Project Partridge en koeientoilet. Onderwerpen: zuurstoftransport; plasmacellen en cytotoxische T-cellen; virusmutaties en antigeenherkenning; controlegroepen; gaswisseling en neurale ademhalingsregulatie; energiestromen en voedselwebben; eiwitten als bouwstoffen voor kuikens; onderzoeksperiode voor insectenbeschikbaarheid; stikstof in weidebodems; homeostase; autotrofie en fotosynthese; populatiedynamiek.
- Hints gebaseerd op bundelmetadata en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd. MC-vragen zijn conceptueel toegelicht; exacte optie-redenering blijft voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 331 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 724 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: havo 2025 tijdvak 2 Q33–48, indien aanwezig.


### Batch vwo 2022 tijdvak 3 Q33–40 — voorlopige hints (24 december 2026)

- Acht vragen, 16 hints. Context: planten maken nieuw poliovaccin. Onderwerpen: autonome en animale zenuwstelsel; celtype-specifieke genexpressie van virusreceptoren; druk- en volumeveranderingen bij de ijzeren long; poliovirusreplicatie; asymptomatische infecties en verspreiding; Salk- versus Sabinvaccin en mucosale IgA; virusachtige deeltjes en kapsel-eiwitten; invloed van maagzuur en verteringsenzymen.
- Hints gebaseerd op bundelmetadata, syllabusclassificatie en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd; schema-/MC-koppelingen blijven voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle acht voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 323 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 732 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2023 tijdvak 1 Q01–16.


### Batch vwo 2023 tijdvak 1 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Elfstedentocht en duurtraining, kip als draagmoeder en koorts. Onderwerpen: orgaanaanpassingen door training; wet van Fick; type-I-spiervezels; aerobe/anaerobe dissimilatie; vertering van vetten en zetmeel; animale zenuwstelsel; filtratie in haarvaten; kiemlijncellen en erfelijkheid; transcriptiefactoren en transcriptie; RNA-splicing; reportergenen en resistentiemarkers; gelelektroforese; Z-gebonden overerving; transgene PGC's; genetische variatie in cryobanken; ontstekingssignaalroute en PGE2.
- Hints gebaseerd op bundelmetadata, syllabusclassificatie en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd; schema-/MC-koppelingen blijven voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 307 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 748 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2023 tijdvak 1 Q17–32.


### Batch vwo 2023 tijdvak 1 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: koorts en ziek zijn, sorghum als alternatief voor mais, en pijlgifkikkers. Onderwerpen: koortsfasen en homeostase; aangeboren versus verworven afweer; temperatuurschade aan eiwitten; terugkoppeling en RNA-interferentie; natuurlijke verspreiding versus exoot; mechanische afweer; mutualisme; droge-stofopbrengst; energiestromen bij runderen; methaan en klimaat; fermentatie in de pens; acetylcholinereceptoren; epibatidine; convergente evolutie; mutaties en aminozuurvervanging.
- Hints gebaseerd op bundelmetadata, syllabusclassificatie en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd; schema-/MC-koppelingen blijven voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 291 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 764 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2023 tijdvak 1 Q33–48.


### Batch vwo 2023 tijdvak 1 Q33–39 — voorlopige hints (24 december 2026)

- Zeven vragen, 14 hints. Contexten: pijlgifkikkers en fosfor in een lekkende kringloop. Onderwerpen: concentratie-responscurves en receptorvarianten; fosfaattransport via houtvaten; ATP en NADPH uit de lichtreacties; fosforinvoer via veevoer en uitspoeling uit mest; efficiëntie van fosfaatbemesting; fosfaat als beperkende factor voor algengroei; experimenteel onderzoek naar waterplanten en fosfaatopname.
- Hints gebaseerd op bundelmetadata, syllabusclassificatie en officieel CV. Vraag/contextbeelden en grafieken niet visueel geïnspecteerd; figuurafhankelijke interpretaties blijven voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zeven voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 284 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 771 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2023 tijdvak 2 Q01–16.


### Batch vwo 2023 tijdvak 2 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: kleurpatroon kleine monarchvlinder, medicijnen tegen ebola en Striga. Onderwerpen: allelen en fenotypen; taxonomie; reproductieve isolatie; gekoppelde genen en crossing-over; levensvatbaarheid van genotypen; RNA-virussen; antigeenpresentatie; bloedstolling; remdesivir en adenine; hybridomacellen; GP-oppervlakte-eiwit; passieve en actieve immunisatie; pioniersoorten; natuurlijke selectie op kiemingsrespons; mutualisme tussen sorghum en mycorrhiza.
- Hints gebaseerd op bundelmetadata, syllabusclassificatie en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd; figuurafhankelijke interpretaties blijven voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 268 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 787 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2023 tijdvak 2 Q17–32.


### Batch vwo 2023 tijdvak 2 Q17–32 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: Striga en behandelmethodes voor sikkelcelanemie. Onderwerpen: dissimilatie bij parasitaire planten; verdamping en transport van water/mineralen; xyleem; ABA-signaalroute; bestrijding van Striga; stikstofbinding door vlinderbloemigen; veldexperiment en droge-stofproductie; duurzame beheersstrategieën; β-globine-mutaties; longcirculatie; gal en vetvertering; bloedtransfusie; hydroxycarbamide en foetaal hemoglobine; zuurstofaffiniteit; cytotoxische T-cellen en MHC-I; regulatie van BCL11A.
- Hints gebaseerd op bundelmetadata, syllabusclassificatie en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd; schema-/MC-koppelingen blijven voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 252 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 803 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2023 tijdvak 2 Q33–48.


### Batch vwo 2023 tijdvak 2 Q33–39 — voorlopige hints (24 december 2026)

- Zeven vragen, 14 hints. Contexten: sikkelcelanemie en doping in rioolwater. Onderwerpen: CRISPR-Cas-knock-out; onderzoeksopzet en controlegroep in rioolwatermetingen; interpretatie van meetgegevens; adrenerge receptoren en DMAA; ontkoppeling van oxidatieve fosforylering door DNP; compensatoire vetverbranding; moleculaire schade door hoge temperatuur.
- Hints gebaseerd op bundelmetadata, syllabusclassificatie en officieel CV. Vraag/contextbeelden en grafieken niet visueel geïnspecteerd; figuurafhankelijke interpretaties blijven voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zeven voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 245 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 810 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2024 tijdvak 1 Q01–16.


### Batch vwo 2024 tijdvak 1 Q01–16 — voorlopige hints (24 december 2026)

- Zestien vragen, 32 hints. Contexten: nicotine tijdens vroege embryonale ontwikkeling, Spitsbergenrendieren en hun veranderende dieet, en koolmezen na bestrijding van de buxusmot. Onderwerpen: homeostase; nicotine, acetylcholinereceptoren en dopamine; chemische afweer van planten; klassieke veredeling; stamceldifferentiatie; onderzoeksopzet; erfelijkheid; wet van Fick en gaswisseling; beperkingen van embryoïdonderzoek; oppervlakte-inhoudsverhouding en warmteverlies; natuurlijke selectie; voedselconcurrentie; nutriëntenkringloop tussen zee en toendra; bestrijdingsmiddelen in voedselketens.
- Hints gebaseerd op bundelmetadata, syllabusclassificatie en officieel CV. Vraag/contextbeelden niet visueel geïnspecteerd; MC-vragen zijn conceptueel toegelicht en exacte optie-redeneringen blijven voorlopig. Geen BiNaS-tabellen gekoppeld en geen validatiestatus toegekend.
- Alle zestien voortgangsrecords bijgewerkt met actuele manifestfingerprints en status `hints_drafted`. Tellingen uit records: 1189 vragen; 229 `not_started`, 2 `reference_verified`, 63 `no_binas_needed`, 826 `hints_drafted`, 38 `validated`; 31 bestaande verwijzingen blijven apart wachten op verificatie.
- Volgende batch: vwo 2024 tijdvak 1 Q17–32.


### Batch vwo 2024 tijdvak 1 Q17–32 — BiNaS-koppelingen en hints (24 december 2026)

- Zestien vraagbeelden, de drie gedeelde contextgroepen en de officiële correctievoorschriften visueel gecontroleerd. De contextfragmenten zijn per contextgroep één keer beoordeeld; de vraaguitsnede en het CV zijn per vraag afzonderlijk gecontroleerd.
- **BiNaS-koppelingen gecontroleerd in het privé-exemplaar BiNaS 7:**
  - Q19 → 82C (darmplooien, darmvlokken, microvilli en doorbloeding).
  - Q21 → 84A (poortader en bloedsomloop naar de lever).
  - Q22 → 89B (werking van steroïdhormoon-receptorcomplex op transcriptie).
  - Q23 → 89A, 89B en 85C (mineralocorticoïde werking, receptor/gentranscriptie en Na⁺-transport in het nefron).
  - Q24 → 84G (hydrostatische/colloïd-osmotische druk, filtratie en resorptie in haarvaten).
  - Q28 → 84I (rijping van rode bloedcellen en verlies van de celkern).
  - Q29 → 67H2 en 84H (hemoglobinestructuur en bilirubine in bloedplasma).
  - Q31 → 71G en 71H (genetische code, exonen, mRNA en translatie).
- Twaalf vraag-tabelverwijzingen naar elf unieke tabellen. De vraagrelevantie is in de betreffende BiNaS-pagina's gecontroleerd. De AI-hints zijn **drafts**, niet als volledig gevalideerd aangemerkt.
- Bewust geen BiNaS-koppeling toegevoegd aan Q17, Q18, Q20, Q25, Q26, Q27, Q30 en Q32. De voor de hand liggende alternatieven waren niet direct genoeg: 95A geeft ADI-waarden maar definieert persistentie niet; 93E toont een voedselweb maar geen contaminantenoverdracht of nestmateriaal; de overige vragen betreffen onderzoeksbeperkingen, een berekening, de specifieke pentosefosfaatroute/vetzuursynthese, fysiologische compensatie of stamboomredenering. Er is geen tabelnummer geforceerd.
- Q32 bevat de officiële aanvulling op het CV: het hoofdantwoord is Q met toelichting; R met de voorgeschreven toelichting wordt ook geaccepteerd, maar levert in totaal één scorepunt op.
- Alle zestien vragen hebben twee voorbereidende hintstappen. De acht directe BiNaS-koppelingen zijn als `reference_verified` geregistreerd; de acht vragen zonder directe tabel als `no_binas_needed`. Hints blijven op `drafted`; geen bundel is hierdoor goedgekeurd of vrijgegeven.
- **Workflowverbetering:** contextfragmenten worden per gedeelde contextgroep één keer gecontroleerd en daarna per vraag gekoppeld. De hoofdwijziging is één broncommit per batch; de publicatieworkflow bouwt eerst de AI-bundels en vernieuwt daarna automatisch index en voortgang vanaf het nieuwe manifest. Daardoor worden bronfingerprints in de voortgang niet meer op een verouderde manifestversie gebaseerd. De index vermeldt voortaan ook welke vraagkoppelingen inhoudelijk zijn geverifieerd.
- Hervatpunt: vwo 2024 tijdvak 1 Q33–42 (tien resterende vragen).


### Batch vwo 2024 tijdvak 1 Q33–42 — BiNaS-koppelingen en hints (24 december 2026)

- Tien vraagbeelden en de gedeelde contextfragmenten van Bonenziekte en PFAS in groentetuintjes visueel gecontroleerd; contextfragmenten per contextgroep één keer beoordeeld.
- **BiNaS-koppelingen gecontroleerd in het privé-exemplaar BiNaS 7:**
  - Q33 → 71F als ondersteunend voorbeeld van transcriptieregulatie/uitschakeling; de tabel toont niet specifiek X-inactivatie of epigenetische merking.
  - Q35 → 93D (Hardy-Weinbergrelaties en genotypefrequenties).
  - Q37 → 84M (IgE-gemedieerde allergische reactie en histaminevrijmaking).
  - Q38 → 95A (ADI per kilogram lichaamsgewicht; de tabel verklaart niet zelfstandig de extrapolatie van rat naar mens).
  - Q39 → 85B (eiwitten blijven bij ultrafiltratie in het bloed).
  - Q41 → 84L (MHC-I-antigeenpresentatie en lysis door cytotoxische T-cellen).
- Geen directe BiNaS-koppeling toegevoegd aan Q34 (X-gebonden stamboomkans), Q36 (natuurlijke selectie bij malaria), Q40 (typen genen die tumorrisico beïnvloeden) of Q42 (controlegebied in onderzoeksopzet).
- Alle tien vragen hebben twee hintstappen. Zes vragen staan op `reference_verified`, vier op `no_binas_needed`; hints blijven `drafted`. De vraagbundels zijn niet goedgekeurd of vrijgegeven.
- Dit voltooit de eerste vraag-voor-vraag BiNaS-ronde voor vwo 2024 tijdvak 1 (Q01–42), met expliciet onderscheid tussen een directe tabelkoppeling en een bewuste keuze om geen tabel te noemen.

### CI-correctie na batch Q17–32 — 24 december 2026

- De BiNaS-index- en voortgangsstap slaagde. De daaropvolgende bestaande bundeltest faalde uitsluitend omdat de bestaande immunisatievraag havo 2022 tijdvak 1 Q31 een verplichte redactionele waarschuwing miste (`verzin daarom geen tabelnummer`). De bronnotitie is hersteld; de test is niet afgezwakt of verwijderd.
- Hervat na controle van de nieuwe workflow-run bij vwo 2024 tijdvak 2 Q01–16.


### Batch vwo 2024 tijdvak 2 Q01–16 — BiNaS-koppelingen en hints (24 december 2026)

- Zestien vraagbeelden en de drie gedeelde contextgroepen visueel gecontroleerd. De contextfragmenten voor het przewalskipaard en Ambrosia zijn per groep één keer beoordeeld; opgave en CV zijn per vraag nagelopen.
- **BiNaS-koppelingen gecontroleerd in het privé-exemplaar BiNaS 7:**
  - Q07 → 76B (meiose en haploïde versus diploïde cellen).
  - Q12 → 84M (IgE-gemedieerde allergische reactie, mediatorvrijmaking, bloedvaten en slijmproductie).
  - Q13 → 83A (longblaasjes en wet van Fick).
  - Q14 → 88L (autonoom zenuwstelsel en samentrekking/ontspanning van bronchiën).
  - Q15 → 83B (spirometrische volumes en longcapaciteiten).
- Geen directe tabel toegevoegd aan Q01–06, Q08–11 of Q16: soortbegrip/naamgeving, cladogramredenering, bottleneckeffect, inteelt, habitat/niche/successie, sequencing, mitochondriale overerving, klimaat/zaadrijping, pioniersoort, controle-opzet of biologische bestrijding worden niet rechtstreeks door een tabel uit BiNaS 7 ondersteund.
- Alle zestien vragen hebben twee hintstappen. Vijf vragen staan op `reference_verified`, elf op `no_binas_needed`; hints blijven `drafted`. Geen vraagbundel is hierdoor goedgekeurd of vrijgegeven.
- **Kwaliteitscorrectie:** de oude voorlopige override voor havo 2022 tijdvak 1 Q33 is verwijderd. De eerdere generieke respiratiehint sloot niet aan op de niesreflex/buikspieren en bleef in strijd met de bestaande regressietest. De voortgang is teruggezet op `not_started`/`not_written`; de test is niet aangepast.

### Workflowstand per 24 december 2026

- De BiNaS-index- en voortgangsgenerator draait na de AI-bundelbouw in dezelfde GitHub Actions-run.
- Bronbestanden per reviewbatch worden atomair vastgelegd; de workflow hoort pas daarna manifestfingerprints, index en voortgang als gegenereerde output vast te leggen.
- De twee runs na Q17–42 stopten bij de bestaande bundeltest; de indexstap zelf slaagde. De eerste ontbrekende waarschuwing bij havo 2022 Q31 is hersteld; de tweede testbevinding leidde tot verwijdering van de onjuiste havo 2022 Q33-override. Controleer de nieuwe run voordat gegenereerde fingerprints als bijgewerkt worden beschouwd.
- Hervatpunt na deze batch: vwo 2024 tijdvak 2 Q17–32.

### Rubricering detailcontrole CvTE-syllabus 2028 — batch vwo 2024 tijdvak 2 Q17–24 (24 december 2026)

- Acht bestaande programmarubriceringen opnieuw inhoudelijk beoordeeld en vastgelegd in `scripts/exam-programme-rubricering.json`. De bronbasis is de vwo-syllabus 2028 versie 2, met vraaguitsneden, bijbehorende contextbeelden en officiële CV-snippets.
- Q17–18 (context Bestrijding van ambrosia): beide gekoppeld aan **P1.3 Dynamiek en evenwicht (B8)**, specificatie 3. Q17 toetst interpretatie van tolerantiecurven en abiotische factoren; Q18 vraagt naar biotische factoren die de overlevingskans beïnvloeden. Q18 is bewust niet als P3.1 voedselrelatie geclassificeerd, omdat het CV ook ziekteverwekkers en concurrentie accepteert en de vraag breder is dan voedselrelaties.
- Q19: **O1.4 Vertering (B3)**, specificaties 1 en 3; emulgeren en de lever.
- Q20: primair **O1.6 Transport (B3)**, specificatie 6; aanvullend **M2.1 Homeostase (B2)**, specificatie 4, voor het afzonderlijk benoemen van het Golgi-systeem.
- Q21: **M2.3 Assimilatie en dissimilatie (B2)**, specificaties 7 en 9; vetzuren als bouwstof voor membranen en als substraat voor aerobe dissimilatie. De beheersingshandeling is *toelichten* (niveau verklaren).
- Q22: **O1.6 Transport (B3)**, specificatie 4; bloedfracties, plasma, bloedcellen en chylomicronen.
- Q23: primair **O1.4 Vertering (B3)**, specificatie 3, voor lipase; aanvullend **O2.2 Hormonale regulatie (B4)**, specificatie 3, voor insuline. De twee afzonderlijke score-eisen rechtvaardigen twee zelfstandige koppelingen.
- Q24: **O1.6 Transport (B3)**, specificaties 1 en 2; afgifte van LPL aan het bloed en verspreiding via de bloedsomloop naar andere weefsels.
- De officiële B-codes zijn naast de M/O/P-codes behouden. De SLO-koppelingen vanaf 2029 zijn niet gewijzigd en blijven inactief. De batch is vastgelegd op werkbranch `work/syllabus-detail-review-vwo-2024-t2-q17-24`; nog niet samengevoegd naar `main`.
- **Voortgang detailcontrole:** 166 van 1.189 vragen expliciet herbeoordeeld tegen syllabus 2028; 1.023 wachten nog op detailcontrole. Dit is een inhoudelijke herbeoordelingsstatus en staat los van de technische telling dat alle 1.189 vragen al een rubriceringsrecord hebben.
- **Efficiëntere werkwijze:** contextmateriaal per contextgroep één keer beoordelen en delen met alle vragen in die groep; daarna per vraag alleen de vraaguitsnede en het officiële CV controleren. Eén commit per batch voor de centrale rubricering en handover, geen wijzigingen aan de Examenverwerker of leerlingproductie.
- Volgende batch: vwo 2024 tijdvak 2 Q25–32, dezelfde contextgroep als Q19–24.



### Rubricering detailcontrole CvTE-syllabus 2028 — batch vwo 2024 tijdvak 2 Q25–32 (24 december 2026)

- Acht bestaande koppelingen inhoudelijk opnieuw beoordeeld tegen de vwo-syllabus 2028 versie 2, de vraaguitsneden/contexten en het officiële correctievoorschrift. Specificaties en onderbouwing zijn nu vastgelegd in de centrale JSON.
- Q25: **O3.1 Afweer, spec. 5 (B7)** — afweerreactie tegen de virale vector remmen.
- Q26: **M8.4 Genetische variatie, specs. 2 en 3 (B6)** — genetisch gemodificeerde DNA-constructie en herkenning van de techniek; oude M7.1-koppeling vervangen.
- Q27: **A5 Onderzoeken, spec. 5 (A5)** — gecontroleerd experiment met behandelde en controle groep en passende uitkomstmaat. CV-meetvariabele opgenomen in bewijs, geen extra spec zonder zelfstandige toetsing.
- Q28: **P4.2 Variatie, spec. 3 (B6)** — Hardy-Weinberg-q² berekening en extrapolatie naar populatie; oude P4.4 soortvorming-koppeling vervangen.
- Q29: **O2.2 Hormonale regulatie, spec. 3 (B4)** — epifyse, melatonine en lichtremming.
- Q30: **M4.2 Celcommunicatie, specs. 1, 2 en 4 (B2)** — hormoonsignaal, receptor/second messenger en cytoplasmatische versus genexpressierespons; oude M7.1-koppeling vervangen.
- Q31: **M2.3 Assimilatie en dissimilatie, spec. 9 (B2)** — zuurstof als eindacceptor bij oxidatieve fosforylering.
- Q32: **M2.2 Transport, spec. 1 (B2)** — actief ionentransport door Na-K-pomp en ATP-verbruik; neurale context niet apart gekoppeld zonder zelfstandige syllabus-eis.
- De historische SLO-mapping vanaf 2029 is niet gewijzigd en blijft inactief. Deze batch betreft uitsluitend de huidige CE-syllabus.
- **Voortgang detailcontrole:** 174 van 1.189 vragen expliciet herbeoordeeld; 1.015 wachten nog. Alle bestaande rubriceringsrecords blijven bestaan; dit is inhoudelijke detailcontrole, geen totaal-aantal ontbrekende records.
- Batch 2 is opgeslagen op dezelfde werkbranch als batch 1. Volgende batch: vwo 2024 tijdvak 2 Q33–40. Contextgroep “Slaap herstelt DNA” is gedeeld met Q29–32; bij Q33–40 eerst de vraaguitsneden en CV-punten afzonderlijk controleren.


### Rubricering detailcontrole CvTE-syllabus 2028 — batch vwo 2024 tijdvak 2 Q33–40 (24 december 2026)

- Q33: **M8.2 Mutatie, spec. 1 (F1.2)** — typen mutaties, insertie en deletie; de vraag beoordeelt uitspraken hierover.
- Q34: **M4.1 Genregulatie, spec. 1 (D1.1)** — minder chromatine-spiralisatie maakt DNA toegankelijker voor reparatie-enzymen; A5 Onderzoeken was geen passende koppeling.
- Q35: **M1.1 DNA, spec. 4 (B1.1)** — interpretatie van γH2AX als DNA-schade-indicator in relatie tot chromosoomdynamiek.
- Q36: **A7 Modelvorming, specs. 4 en 7 (A7)** — experimentele resultaten beoordelen en gebruiken om een causaal model te ondersteunen.
- Q37: **A8 Natuurwetenschappelijk instrumentarium, specs. 1 en 3 (A8)** — grafiekgegevens aflezen en relatieve kiemingssucces berekenen; biologische context is geen extra eindterm op zichzelf.
- Q38: **O1.2 Fotosynthese, spec. 3 (B3.2)** — wortelopname van water/mineralen en gevolgen voor assimilatie/groei; oude ecologische P1.3-koppeling versmald/vervangen.
- Q39: **M2.3 Assimilatie en dissimilatie, spec. 5 (B2.3)** — chlorofyl b, lichtabsorptie en fotosynthese in chloroplasten.
- Q40: **P1.2 Kringloop, spec. 1 (C3.1)** — symbiose met knolletjesbacteriën en voordeel op nitraatarme bodem; oude P3.1 voedselrelatie-koppeling vervangen.
- Alle acht records zijn opnieuw beoordeeld tegen de huidige CE-syllabus 2028 versie 2, vraagbeelden en officiële CV. Geen 2029 SLO-koppelingen geactiveerd.
- **Voortgang detailcontrole:** 182 van 1.189 vragen herbeoordeeld; 1.007 wachten nog.
- Batch 3 vastgelegd. Volgende batch: vwo 2024 tijdvak 2 Q41–48.


### Rubricering detailcontrole CvTE-syllabus 2028 — batch vwo 2024 tijdvak 2 Q41 (24 december 2026)

- Q41: **P1.3 Dynamiek en evenwicht, spec. 4 (B8.3)** — lichtconcurrentie tussen plantensoorten beïnvloedt witte klaver en daardoor de organische voedingsstoffen die beschikbaar zijn voor symbiotische knolletjesbacteriën.
- De vraag en het officiële CV toetsen de causale keten: kortere stengels vangen minder licht op / doen minder aan fotosynthese / ondervinden meer lichtconcurrentie → minder organische stoffen beschikbaar voor de bacteriën.
- De bestaande **P4.4 Soortvorming**-koppeling is onjuist en vervangen. Er wordt geen soortvorming of reproductieve isolatie getoetst. Geen P3.1 extra koppeling: de vraag vraagt geen voedselrelatie.
- Dit is de laatste vraag van het examen vwo 2024 tijdvak 2 in de huidige leerdataset; Q41 afgerond, geen Q42–48 aanwezig in dit examenbestand.
- **Voortgang detailcontrole:** 183 van 1.189 vragen herbeoordeeld; 1.006 wachten nog.
- Volgende batch: kies het volgende examen met nog openstaande bestaande koppelingen op basis van de centrale rubriceringsdata; niet aannemen dat er Q42–48 is.


### Rubricering detailcontrole CvTE-syllabus 2028 — batch havo 2022 tijdvak 1 Q31–38 (24 december 2026)

- Q31: **O3.1 Afweer, spec. 3 (B5.1)** — actieve/passieve immunisatie en verworven afweer.
- Q32: **O2.3 Neurale regulatie, specs. 1 en 2 (B4.3)** — hersenstam en neurale verwerking van de niesreflex.
- Q33: **O1.3 Ademhaling, spec. 3 (B3.3)** — spierwerking bij krachtige uitademing/longventilatie.
- Q34: **M1.2 Eiwitsynthese, spec. 4 (B1.2)** — membraanreceptor herkennen als eiwit.
- Q35: **O1.6 Transport, specs. 1 en 5 (B3.6)** — bloedvatenroute en verbinding tussen bloedvaten- en lymfevatenstelsel; CV-route 2–4–3–1–6.
- Q36: **O3.1 Afweer, spec. 2 (B5.1)** — aangeboren afweer via beschermende eigenschappen van luchtwegdekweefsel.
- Q37: **O1.3 Ademhaling, spec. 1 (B3.3)** — bronchiolus in anatomisch schema aanwijzen.
- Q38: **O3.1 Afweer, spec. 3 (B5.1)** — B- en T-geheugencellen als verworven afweer.
- Vraagbeelden en officieel correctievoorschrift uit de leerdataset gecontroleerd; rubricering specifieker gemaakt waar nodig. Geen 2029 SLO-koppelingen gewijzigd.
- **Voortgang detailcontrole:** 191 van 1.189 vragen herbeoordeeld; 998 wachten nog.
- Volgende batch: havo 2022 tijdvak 1 Q39–46, controleer eerst dat deze vragen in de data aanwezig zijn.


### Rubricering detailcontrole CvTE-syllabus 2028 — batch havo 2022 tijdvak 1 Q39–44 (24 december 2026)

- Q39: **P1.2 Kringloop (B8.2)** — classificeren van bacteriën als reducenten (vak 3) en gieren als consumenten (vak 2) in de stoffenkringloop; officiële aanvulling accepteert ook deze rolbenamingen samen voor 1 punt.
- Q40: **A11 Vorm-functie denken** — redeneren hoe een kale kop voordeel geeft voor overleving. Het CV accepteert infectierisico door veren, tijdverlies door poetsen of makkelijker voedsel bemachtigen, mits gekoppeld aan overlevingskans.
- Q41: **O2.1 Homeostase (B4), aanvullend O1.6 Transport (B3.6)** — warmte wordt met bloed naar de huid van de kop vervoerd en daar door geringe isolatie afgegeven. Beide CV-criteria zijn inhoudelijk zichtbaar; homeostase is de hoofdmatch.
- Q42: **O1.4 Vertering (B3.4)** — de lage pH van maagzuur doodt schadelijke bacteriën of lost bot/kalk op zodat voedingsstoffen beschikbaar komen. Geen aparte O3.1-afweerkoppeling: het gaat om de functie van maagzuur binnen de vertering.
- Q43: **O1.5 Uitscheiding (B3.5)** — beoordeling van routes/processen die kunnen bijdragen aan ophoping van persistent gif; CV-reeks: 1 wel, 2 niet, 3 niet, 4 wel.
- Q44: **P3.1 Voedselrelatie (D4.1)** — grafiekgegevens over aaseters, verblijfsduur en afbraaksnelheid gebruiken om toename van contact met ziekteverwekkende bacteriën en infectieverspreiding te verklaren. Grafiekinterpretatie is ondersteunend, geen extra A8-koppeling.
- Alle zes vraaguitsneden en het officiële CV zijn in de leerdataset gecontroleerd. De huidige CE-syllabus 2028 versie 2 is als kader gebruikt; de historische SLO-mapping vanaf 2029 is niet gewijzigd of geactiveerd.
- **Voortgang detailcontrole:** 197 van 1.189 vragen herbeoordeeld; 992 wachten nog.
- Volgende batch: kies het eerstvolgende examen met nog openstaande koppelingen uit de centrale JSON en controleer de vraagbeelden/CV voordat mappings worden aangepast.


### Rubricering detailcontrole CvTE-syllabus 2028 — batch havo 2022 tijdvak 2 Q1–8 (24 december 2026)

- Q1: **O1.6 Transport, spec. 3 (B3.6) + M2.3 Assimilatie en dissimilatie, spec. 1 (B2.3)** — lager hemoglobinegehalte → minder zuurstoftransport → minder aerobe dissimilatie/energie in spieren. Beide CV-criteria zijn zelfstandig gescoord.
- Q2: **O1.6 Transport, spec. 3 (B3.6)** — interpreteren van hematocriet, hemoglobine en ferritine en beoordelen van drie uitspraken; CV: 1 juist, 2 onjuist, 3 juist. Berekening met de ferritineformule is ondersteunend.
- Q3: **M3.1 Genexpressie, spec. 2 (C1.1)** — voorspellen van de veranderde expressie van Dmt1 en ferroportine bij lage ijzerconcentratie; CV-combinatie A (Dmt1 hoger, ferroportine lager).
- Q4: **O2.1 Homeostase, spec. 1 (B4.1)** — natriuminname verhoogt osmotische waarde en waterretentie, waardoor bloeddruk stijgt; vaatverwijding verlaagt vaatweerstand en bloeddruk.
- Q5: **O1.5 Uitscheiding, spec. 3 (B3.5)** — natriumreabsorptie in de nierbuisjes; CV antwoord B.
- Q6: **O1.6 Transport, spec. 2 (B3.6)** — bouw-functierelatie van bloedvaten; CV antwoord C: elastischer, slagaders.
- Q7: **P1.3 Dynamiek en evenwicht, spec. 2 (B8.3)** — beoordelen van temperatuur, water en zuurstof als abiotische/beperkende factoren voor plantengroei; CV: 1 wel, 2 wel, 3 niet. De eerdere koppeling aan M2.3 was niet passend bij de feitelijke vraaghandeling.
- Q8: **A16 Kennisontwikkeling en -toepassing** — classificeren van Phytophthora als geen bacterie, geen producent en wel heterotrofe eukaryoot; CV: onjuist, onjuist, juist.
- Alle acht vraaguitsneden en gedeelde contexten zijn gecontroleerd. Het officiële correctievoorschrift is gecontroleerd via het volledige beoordelingsmodel; voor Q1–8 staan de criteria en antwoordreeksen op CV-pagina's 5–6. De bestaande leerdataset heeft voor dit examen nog geen verwerkte CV-fragmenten, daarom is het correctievoorschrift afzonderlijk geraadpleegd.
- Geen 2029 SLO-koppelingen geactiveerd of aangepast.
- **Voortgang detailcontrole:** 205 van 1.189 vragen herbeoordeeld; 984 wachten nog.
- Volgende batch: havo 2022 tijdvak 2 Q9–16.


### Rubricering detailcontrole CvTE-syllabus 2028 — batch havo 2022 tijdvak 2 Q9–16 (24 december 2026)

- Q9: **M2.3 Assimilatie en dissimilatie (B2)** — waterverzadiging veroorzaakt zuurstoftekort bij wortels, waardoor de aerobe dissimilatie/stofwisseling afneemt. CV-criterium: zuurstoftekort.
- Q10: **O1.6 Transport (B3)** — herkennen van houtvaten/xyleem in wortel- en stengeldwarsdoorsneden als transportvaten voor anorganisch sap; CV antwoord D.
- Q11: **M7.1 Erfelijke eigenschap (E4)** — de uit een pit gegroeide plant erft de eigenschap niet van de resistente onderstam; erfelijke informatie komt via de bloemdragende, vatbare delen. CV accepteert ook: alleen niet-resistente genen worden doorgegeven.
- Q12: **M3.1 Genexpressie (C1)** — differentiatie tot melkproducerende cel door veranderde genexpressie; CV antwoord A.
- Q13: **O2.2 Hormonale regulatie (B4)** — oxytocine wordt via het bloed vervoerd; melkklieren zijn exocrien; CV antwoord B. Geen aparte O1.1-koppeling: dit is één geïntegreerde meerkeuzehandeling.
- Q14: **O2.2 Hormonale regulatie (B4)** — FIL-eiwit remt melkproductie en vormt negatieve terugkoppeling; CV antwoord A.
- Q15: **O3.1 Afweer (B5)** — antistoffen uit moedermelk geven passieve natuurlijke immuniteit; CV antwoord D.
- Q16: **P3.1 Voedselrelatie (D4)** — oligosachariden uit moedermelk bevoordelen bifidobacteriën die deze kunnen afbreken; CV: 1 juist, 2 juist, 3 onjuist. Geen tweede koppeling: één geïntegreerde taak zonder zelfstandige aparte scorecriteria.
- Vraagbeelden en gedeelde contexten zijn gecontroleerd. Het officiële correctievoorschrift HA-1018-a-22-2-c is gecontroleerd, beoordelingsmodel pagina's 5–7, inclusief Q9–16. Bron: https://www.examenblad.nl/2022/havo/documenten/cse-2/ha-1018-a-22-2-c
- Geen 2029 SLO-koppelingen geactiveerd of aangepast.
- **Voortgang detailcontrole:** 213 van 1.189 vragen herbeoordeeld; 976 wachten nog.
- Volgende batch: havo 2022 tijdvak 2 Q17–24.


### Rubricering detailcontrole CvTE-syllabus 2028 — batch havo 2022 tijdvak 2 Q17–24 (24 december 2026)

- Q17: **O1.4 Vertering (B3)** — een kortere verblijfsduur van de voedselbrij in de dikke darm verhindert effectieve waterresorptie. CV: verblijfsduur verkort / voedselbrij verlaat darm te snel.
- Q18: **P4.4 Soortvorming (F2)** — geografische isolatie en geen huidige voortplanting bewijzen niet dat twee soorten zijn ontstaan; mogelijk vruchtbare nakomelingen, weinig genetische verschillen of te korte scheiding. CV geeft drie aanvaardbare redeneringen.
- Q19: **P4.3 Selectie (F2)** — selectiefactoren bij bruinvissen: zuurstofconcentratie van het water wel; diepte waarop prooidieren voorkomen niet. CV antwoord C.
- Q20: **O2.2 Hormonale regulatie, met O2.1 Homeostase als inhoudelijk deelaspect (B4)** — vergelijken van ADH-afgifte en urine-osmotische waarde bij zoet- en zoutwaterbruinvissen; CV antwoord D (beide lager bij Yangtze-variant). Het betreft één geïntegreerde meerkeuzevraag, geen zelfstandige tweede scorehandeling.
- Q21: **P4.2 Variatie (F2), contextueel P4.1 Populatie** — kleine populatie heeft minder genetische variatie en is kwetsbaarder bij verandering, of inteelt veroorzaakt recessieve afwijkingen en sterfte. CV kent één punt toe voor genetisch aspect en één voor gevolg voor populatieoverleving.
- Q22: **P1.3 Dynamiek en evenwicht (B8)** — dezelfde tandpasta maakt abiotische omstandigheden in de mond meer gelijk, wat leidt tot een meer overeenkomstig speekselmicrobioom.
- Q23: **A1 Informatievaardigheden** — juiste grafiek selecteren voor hypothese: meer zoenen per week hangt samen met een kleiner verschil in speekselmicrobioom; CV antwoord D (diagram 4).
- Q24: **A5 Onderzoeken** — functie van voormeting uitleggen: uitgangsniveau van melkzuurbacteriën vaststellen om overdracht via tongzoen te kunnen aantonen. Alleen 'controlemeting' noemen is volgens het CV onvoldoende.
- Vraaguitsneden en gedeelde contexten zijn gecontroleerd. Het officiële CvTE-correctievoorschrift HA-1018-a-22-2-c is rechtstreeks geraadpleegd; beoordelingsmodel Q17–24 staat op pagina's 6–7. De leerdataset markeert cv_fragments nog als pending; daarom is het officiële PDF zelf als bron gebruikt, niet een niet-bestaand verwerkt CV-fragment. Bron: https://www2.cito.nl/vo/ex2022/HA-1018-a-22-2-c.pdf
- Geen 2029 SLO-koppelingen geactiveerd of aangepast.
- **Voortgang detailcontrole:** 221 van 1.189 vragen herbeoordeeld; 968 wachten nog.
- Volgende batch: havo 2022 tijdvak 2 Q25–32.


### Rubricering detailcontrole CvTE-syllabus 2028 — batch havo 2022 tijdvak 2 Q25–32 (24 december 2026)

- Q25: **A5 Onderzoeken, specificatie 9** — validiteit en betrouwbaarheid onderscheiden als verschillende kwaliteitscriteria bij evaluatie van onderzoek. CV antwoord C: validiteit bij uitspraak 1, betrouwbaarheid bij uitspraak 2.
- Q26: **P1.3 Dynamiek en evenwicht, specificatie 3 (B8.3)** — antibiotica verminderen de aanwezige mondbacteriën; ziekteverwekkers krijgen daardoor minder concurrentie en kunnen zich vestigen. De oude koppeling P3.1 Voedselrelatie is vervangen: de toetskern is concurrentie tussen populaties, niet een voedselrelatie.
- Q27: **O3.1 Afweer, specificaties 2 en 3 (B5.1)** — lysozymen en zoutzuur behoren tot aangeboren afweer; antistoffen tot verworven afweer. De CV-score berust op de drie classificaties.
- Q28: **O1.4 Vertering, specificatie 3 (B3.4)** — perforatie van de darmwand kan dodelijk zijn door vertering van weefsels door enzymen, infectie door darmbacteriën of beschadiging door hoge pH. Eén geïntegreerde verklaringsvraag; geen extra koppeling voor alternatieve CV-redeneringen.
- Q29: **O1.4 Vertering, specificatie 3 (B3.4)** — Cry-eiwit is voor mensen niet schadelijk door de lagere pH, afbraak door menselijke verteringsenzymen of het ontbreken van receptoren.
- Q30: **P4.3 Selectie, specificatie 1 (F2.3)** — uitspraken over resistentie, selectiedruk en fitness beoordelen. CV: 1 onjuist, 2 onjuist, 3 juist.
- Q31: **P4.3 Selectie, specificatie 1 (F2.3)** — refugia laten niet-resistente rupsen overleven; kruising met resistente rupsen levert veel niet-resistente/heterozygote nakomelingen en houdt het resistente aandeel laag. Beide causale stappen zijn afzonderlijke CV-scorecriteria.
- Q32: **M8.2 Mutatie, specificatie 1 (F1.2)** — puntmutatie als verandering van één nucleotide en het oorspronkelijke RNA-codon bepalen. CV antwoord C.
- Vraagbeelden en gedeelde contexten zijn gecontroleerd. Het officiële correctievoorschrift HA-1018-a-22-2-c is rechtstreeks geraadpleegd, beoordelingsmodel Q25–32 op pagina's 8–9. Bron: https://www2.cito.nl/vo/ex2022/HA-1018-a-22-2-c.pdf
- De syllabus havo 2028 versie 2 is rechtstreeks gecontroleerd op A5, M8, O1, O3, P1 en P4: https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf
- Geen 2029 SLO-koppelingen geactiveerd of aangepast.
- **Voortgang detailcontrole:** 229 van 1.189 vragen herbeoordeeld; 960 wachten nog.
- Volgende batch: havo 2022 tijdvak 2 Q33–40.


### Rubricering detailcontrole CvTE-syllabus 2028 — batch havo 2022 tijdvak 2 Q33–40 (24 december 2026)

- Q33: **M8.4 Variatie, specificatie 2 (F1.4)** — toepassen van genetische modificatie om naast het Cry-gen een gen voor een ander insectendodend toxine in te bouwen, zodat resistentieontwikkeling wordt tegengegaan. De bestaande M8.1 DNA-koppeling is vervangen door de specifiekere koppeling aan genetische modificatie.
- Q34: **O2.3 Neurale regulatie, specificatie 1 (B4.3)** — Schwanncellen vormen de myelineschede; deze isoleert de uitloper en versnelt/sprongsgewijze impulsgeleiding. CV twee punten.
- Q35: **O3.1 Afweer, specificatie 1 (B5.1)** — macrofagen ruimen celresten op; CV antwoord B.
- Q36: **O2.3 Neurale regulatie, specificaties 1 en 2 (B4.3)** — Na+-kanalen openen en de drempelwaarde is verlaagd; CV antwoord B. Beide kenmerken zijn onderdelen van één geïntegreerde MC-vraag.
- Q37: **O2.3 Neurale regulatie, specificatie 1 (B4.3)** — visuele schors lokaliseren; CV antwoord R.
- Q38: **O2.3 Neurale regulatie, specificaties 1 en 4 (B4.3)** — motorische zenuwcellen en animale zenuwstelsel; CV antwoord A.
- Q39: **O2.3 Neurale regulatie, specificaties 1 en 2 (B4.3)** — visuele schors benoemen als gebied waar het beeld wordt gevormd; CV noemt primaire/secundaire visuele schors (velden voor zien).
- Q40: **P1.3 Dynamiek en evenwicht, specificatie 2 (B8.3)** — waterdiepte, pH en zandige oever zijn abiotische factoren; waterslakjes zijn biotisch. Geen extra P3.1-koppeling: het gaat om classificeren van factoren, niet om een voedselrelatie.
- Vraagbeelden en gedeelde contexten gecontroleerd, inclusief contextgroep 'Fantoompijn bestrijden met virtual reality' en context 'Op zoek naar de grootste bloedzuiger van Nederland'.
- Officieel correctievoorschrift HA-1018-a-22-2-c, beoordelingsmodel Q33–40 (pagina's 9–10): https://www2.cito.nl/vo/ex2022/HA-1018-a-22-2-c.pdf
- CvTE-syllabus havo 2028 versie 2, domeinen M8, O2, O3 en P1: https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf
- Geen SLO-programma 2029 gebruikt.
- **Voortgang detailcontrole:** 237 van 1.189 vragen herbeoordeeld; 952 wachten nog.
- Volgende batch: havo 2022 tijdvak 2 Q41–44.


### Rubricering detailcontrole CvTE-syllabus 2028 — batch havo 2022 tijdvak 2 Q41–44 (24 december 2026)

- Q41: **P3.1 Voedselrelatie, specificaties 1 en 2 (D4.1)** — larve bloedzuiger/waterslak: predatie; volwassen bloedzuiger/zoogdier: parasitisme. Beide afzonderlijke relaties zijn scorepunten.
- Q42: **P4.3 Selectie, specificatie 1 (F2.3)** — verdoving zorgt dat de bloedzuiger niet wordt opgemerkt en langer/meer bloed kan zuigen; daardoor neemt overlevings-/voortplantingskans (fitness) toe. Twee causale CV-criteria.
- Q43: **O1.6 Transport, specificatie 3 (B3.6)** — bloedstollingseiwitten koppelen: 1 fibrinogeen, 2 hirudine, 3 trombine, 4 fibrine. De koppeling is aan functie van bloedplasma/bloedstolling, niet aan enzymwerking als afzonderlijke stofwisselingsleer.
- Q44: **A5 Onderzoeken, specificatie 5** — onafhankelijke variabele: wel/geen lieslaarzen (of blote benen); afhankelijke variabele: aantal gevangen bloedzuigers. Beide variabelen leveren afzonderlijk een punt op; bij verwisseling kent het CV maximaal één punt toe.
- Vraagbeelden en contextgroep 'Op zoek naar de grootste bloedzuiger van Nederland' gecontroleerd.
- Officieel correctievoorschrift HA-1018-a-22-2-c, beoordelingsmodel Q41–44, pagina's 10–11: https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf
- CvTE-syllabus havo 2028 versie 2 geraadpleegd; O1.6 specificatie 3 omvat bloedstolling; P3.1 omvat predatie en parasitisme; P4.3 omvat selectie/fitness; A5 specificatie 5 omvat werkplan maken: https://www.examenblad.nl/system/files/exam-document/2026-04/syllabus-biologie-havo-2028-versie-2.pdf
- Geen SLO-programma 2029 gebruikt.
- **Voortgang detailcontrole:** 241 van 1.189 vragen herbeoordeeld; 948 wachten nog.
- Havo 2022 tijdvak 2 is met Q44 afgerond. Volgende batch: havo 2022 tijdvak 1 Q1–8.
