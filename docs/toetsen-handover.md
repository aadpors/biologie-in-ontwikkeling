# Handover — BioScope oefensets

Laatst bijgewerkt: 23 december 2026 — actuele main geïntegreerd; AI-bronreview en oefensetvalidatie opnieuw getest

## Doel en afbakening
Dit is nadrukkelijk **geen summatief toets- of beoordelingssysteem**. De docent stelt oefensets samen rond een hoofdstuk, thema, concept, context of eindterm en deelt een link/code. Leerlingen oefenen zelfstandig en in hun eigen tempo. Er is geen inlevering, cijfer, puntenregistratie of docentbeoordeling.

## Databron en docentfunctionaliteit
- Bron: `exam-data/bioscope-examenoefenen.json`, de actuele Examenverwerker-dataset. Bij de start van deze bouw bevatte die 16 examens, 691 vragen en 97 contextgroepen.
- Filters: niveau, examenjaar, vraagtype, thema, concept, eindterm en vrije zoekterm.
- Vragen zijn gegroepeerd per context; contextfragmenten en vraagafbeeldingen blijven behouden.
- Docenten kunnen een oefenset benoemen, leerdoel/instructie toevoegen, vragen selecteren, een concept opslaan/heropenen/bewerken en de set publiceren.
- Conceptupdates verlopen via één atomaire, afgeschermde SECURITY DEFINER-RPC (`update_teacher_practice_set`). De functie controleert de server-beheerde docentrol, eigenaar en conceptstatus; een mislukte update laat de bestaande vragen intact.
- Gepubliceerde oefensets krijgen een willekeurige code van 20 hexadecimale tekens en een deelbare leerlinglink. De vraagvolgorde kan per leerling willekeurig worden gemaakt.

## Navigatie docentomgeving
- De docentomgeving (`bibliotheek.html`) biedt drie gelijkwaardige onderdelen naast elkaar: `Vakinhoudelijke wetenschap`, `Pedagogiek & didactiek` en `Examenvragen samenstellen`.
- De derde knop opent `toetsen.html`, waar docenten oefensets bouwen met vragen uit centrale examens. De aparte informatiekaart onder de tabnavigatie is verwijderd om de oefensetbouwer als volwaardig onderdeel van de docentomgeving te positioneren.
- De losse link naar `toetsen.html` in de bovenste hoofdnavigatie is verwijderd; de ingang staat nu uitsluitend als onderdeel binnen de docentomgeving.

## Leerlingervaring
- Geen naamveld, inleverknop, inzendingen of cijfers.
- Meerkeuzevragen geven alleen juist/onjuist-feedback wanneer de antwoordletter betrouwbaar is nagekeken.
- Bij open en gesloten vragen vergelijkt de leerling het eigen antwoord met het beschikbare antwoordmodel/de toelichting.
- Feedback verschijnt na klikken op “Bekijk feedback”.
- Leerlingantwoorden blijven in de browser en worden niet naar Supabase verstuurd of opgeslagen.
- Antwoordmodellen zijn na de poging beschikbaar: dit is formatieve feedback, geen afgeschermde toetsuitslag.

## Beveiliging en opslag
- Tabellen: `teacher_practice_sets` en `teacher_practice_set_items`; beide hebben RLS.
- Alleen bestaande accounts met server-beheerde `app_metadata.role = admin|teacher` kunnen sets maken en beheren.
- Docenten hebben alleen directe leesrechten op de tabellen. Directe INSERT-, UPDATE- en DELETE-rechten zijn ingetrokken.
- Aanmaken, bijwerken en publiceren lopen via SECURITY DEFINER-RPCs met expliciete controle van `auth.uid()`, de server-beheerde docentrol, eigenaarschap en conceptstatus. De functies hebben een lege `search_path`.
- De publieke deelcode-RPC blijft SECURITY INVOKER en roept een SECURITY DEFINER-helper aan in het niet-blootgestelde schema `bioscope_private`. De helper vereist een actieve Auth-sessie en een geldige gepubliceerde deelcode.
- Leerlingen starten bij openen een anonieme Supabase Auth-sessie en halen uitsluitend gepubliceerde sets op via de deelcode-RPC.
- Lokale Data API-configuratie exposeert uitsluitend `public` en `graphql_public`; `bioscope_private` is niet exposed.
- Geen leerlingprofielen, inzendingen, punten of beoordelingsdata. Geen service-role key in frontendcode.
- De migratie is niet op productie toegepast en de gekoppelde productieomgeving is niet aangepast.

## Productievoorcontrole (alleen-lezen)
Op 15 december 2026 is de gekoppelde productie-Supabase via de read-only projectverbinding gecontroleerd. Er zijn geen wijzigingen aangebracht.
- Projectstatus: actief en gezond.
- De tabellen `teacher_practice_sets` en `teacher_practice_set_items` bestaan nog niet.
- Het schema `bioscope_private` bestaat nog niet.
- De bestaande migratiehistorie bevat zeven migraties; de laatste is `20261214091415`. De oefensetmigratie is dus niet op productie toegepast.
- Er bestaan al anonieme Auth-accounts. Dat toont dat anonieme Auth eerder is gebruikt, maar bewijst niet dat de schakelaar nu nog aanstaat.
- Er bestaat daarnaast een afzonderlijk schema `private`; dit is niet hetzelfde als `bioscope_private`. De Data API-lijst met exposed schemas is niet uitleesbaar via de beschikbare databaseverbinding. Controle in Dashboard blijft daarom nodig.
- De projectbrede Security Advisor meldt dat bescherming tegen gelekte wachtwoorden uitstaat. Dit staat los van deze feature; er is niets aan gewijzigd.

## Tests en actuele CI-status
Featurebranch: `feature/bioscope-toetsen`. PR #56 richt zich op `main` en blijft bewust draft. De gevalideerde featurecodecommit is `1d154347ada9b6d8819d3a3f35b9271fd58a5b44`. Daarna is de featurebranch met mergecommit `15ef72ee52675669ca536f2b928d9fbd921373e2` bijgewerkt met de twee nieuwste commits van `main`, inclusief Examenverwerker 0.19.47 en de actuele examendataset. De featurebestanden overlapten niet met die upstreamwijzigingen; `main` zelf is niet gewijzigd.

Alle drie workflows zijn op deze actuele commit geslaagd:
- **Websitevalidatie** — run `49593164461`: websitevalidator, docent-/leerlingbrowserproef, homepagebrowserproef en praktische browsercontrole allemaal geslaagd.
- **PostgreSQL-integratie** — run `49593164330`: geslaagd.
- **Supabase Auth/PostgREST-integratie** — run `49593164992`: geslaagd, inclusief echte docentlogin, publiceren, anonieme leerlingauthenticatie, ophalen via deelcode, directe tabelschrijfweigering en private-schema-afscherming.

De PostgreSQL- en Supabase-testdiensten worden na afloop gestopt/verwijderd. Er wordt geen betaalde Supabase-branch gebruikt en de workflows gebruiken geen productiecredentials.

## Bevestiging productie-instellingen (15 december 2026)
De projecteigenaar heeft in het Supabase-dashboard bevestigd:
- Er staan precies twee schema's in de lijst **Exposed schemas**; `private` staat daar niet tussen.
- **Allow anonymous sign-ins** staat aan.

Daarmee zijn de twee resterende dashboardvoorwaarden voor de beoogde architectuur bevestigd: het interne schema `bioscope_private` wordt niet exposed (het bestaat op productie ook nog niet) en anonieme leerlingauthenticatie is ingeschakeld. De featuremigratie is nog niet op productie toegepast. Geen productie-instellingen, schema's of gegevens zijn door deze controle gewijzigd.

## Productievrijgave — nog niet uitgevoerd
Voor een eventuele uitrol zijn nog expliciete handmatige controles nodig:
1. Controleer in de productie-Supabase-instellingen dat `bioscope_private` niet als exposed schema is toegevoegd.
2. Controleer dat anonieme sign-ins zijn ingeschakeld.
3. Beoordeel de migratie en PR-inhoud voordat de PR uit draft wordt gehaald of naar `main` wordt gemerged.
4. Pas de migratie pas na expliciete toestemming toe op productie en publiceer daarna de pagina.

**Huidige status:** PR #56 staat open als draft; niets is samengevoegd naar `main`; er is niets live gepubliceerd en de productiedatabase/configuratie is niet gewijzigd.


## Definitieve status na vrijgavebesluit — 15 december 2026

Dit statusblok is leidend en actualiseert de oudere statusvermeldingen hierboven.

- De eigenaar heeft expliciet toestemming gegeven om PR #56 uit draft te halen en te mergen.
- PR #56 is op 15 december 2026 om 18:29:58 UTC succesvol gemerged naar `main`.
- Mergecommit: `00bf28c0e065ac07233851ef882dae7d52998031`.
- De featurebranch-head was `fea43d181e3fc207d96de78a886ad65299748ca2`; GitHub heeft deze SHA als verwachte head gecontroleerd tijdens het mergen.
- De PR is gesloten, `merged=true`, en de `main`-branch verwijst naar de mergecommit.
- De actuele CI-checks op de gemergede feature-head waren allemaal geslaagd: websitevalidatie (validator, homepagebrowser, practice-browser en browser-practical), PostgreSQL-integratie en Supabase Auth/PostgREST-integratie. Overgeslagen optionele jobs waren niet vereist.
- De twee productievoorwaarden zijn door de eigenaar bevestigd: er zijn twee exposed schemas en `private` staat daar niet tussen; anonymous sign-ins staat aan.
- **De productiemigratie is NIET uitgevoerd.** Er zijn geen productie-Supabase-schema's, tabellen, instellingen of gegevens gewijzigd. De merge naar `main` is geen productiedeployment en maakt de feature nog niet actief in de gekoppelde productiedatabase.

### Resterende vrijgavehandeling
De volgende afzonderlijke stap is het expliciet goedgekeurd toepassen van de oefensetmigratie op productie, gevolgd door een productie-smoketest en publicatiecontrole. Die handeling is niet inbegrepen in de toestemming om PR #56 te mergen en mag pas plaatsvinden na afzonderlijke expliciete toestemming.


## Productiemigratie en verificatie — 15 december 2026

De eigenaar gaf op 15 december 2026 opdracht om de noodzakelijke vrijgavehandelingen uit te voeren. De oefensetmigratie is daarna toegepast op het productieproject `xhlkjruauimxrjyvqiac`.

- Toegepaste migratie: `teacher_practice_sets`.
- Door Supabase geregistreerde migratieversie: `20261215183155`.
- De migratie is in GitHub op `main` hernoemd naar `supabase/migrations/20261215183155_teacher_practice_sets.sql`, zodat de bestandsversie exact overeenkomt met de productiegeschiedenis. De SQL-inhoud is ongewijzigd gebleven.
- Productietabellen `public.teacher_practice_sets` en `public.teacher_practice_set_items` bestaan en hebben beide RLS ingeschakeld.
- De tabellen geven `authenticated` uitsluitend SELECT-rechten; directe INSERT/UPDATE/DELETE-rechten zijn niet verleend. `anon` heeft geen directe SELECT-rechten.
- Het interne schema `bioscope_private` bestaat en blijft buiten de door de eigenaar bevestigde exposed schemas. De deelcode-helper staat uitsluitend in dat schema; de publieke wrapper is SECURITY INVOKER.
- De tijdelijke productie-smoketest heeft binnen één SQL-transactie een oefenset aangemaakt en gepubliceerd, de set met een tweede Auth-identiteit via de deelcode opgehaald, en gecontroleerd dat leerlingtoegang tot de onderliggende tabellen ontbreekt. De transactie is volledig teruggedraaid; er zijn geen testsets of testvragen achtergebleven.
- Nacontrole: 0 oefensets en 0 oefensetitems in productie na rollback.
- De bestaande Supabase Auth/PostgREST CI-integratietest op de featurebranch was geslaagd. De productie-smoketest via SQL controleerde de database-autorisatielogica; een echte browserlogin met een nieuw leerlingaccount is niet via de beschikbare productieverbinding uitgevoerd.
- Na de merge zijn de websitevalidatie op `main` (validator, docent-/leerlingbrowserproef en homepagebrowserproef) en GitHub Pages build/deploy geslaagd.

### Supabase Advisor-waarschuwingen
Na de migratie rapporteert de Advisor waarschuwingen voor (1) RLS-policies op `authenticated`-rollen terwijl anonieme Auth-sessies eveneens die database-rol gebruiken, (2) de drie SECURITY DEFINER-docent-RPC's die bewust voor ingelogde docenten beschikbaar zijn en binnen de functie server-beheerde `app_metadata.role`, eigenaar en conceptstatus controleren, en (3) enkele RLS-performance-optimalisaties/overlappende SELECT-policy. De directe tabelschrijfrechten blijven ingetrokken en de leerlingrol zonder docentclaim krijgt via de policies geen toegang tot docentdata. De waarschuwingen zijn vastgelegd; de bestaande instelling voor gelekte-wachtwoordbescherming blijft een afzonderlijke, reeds bestaande projectwaarschuwing. Geen van deze Advisor-waarschuwingen is genegeerd als bewijs van een geslaagde functionele test.

**Huidige status:** PR #56 is gemerged; productiemigratie is toegepast; GitHub Pages-deployment is geslaagd. De database bevat nog geen oefensets. Een echte end-to-end-controle met een docentaccount en een leerlingbrowser blijft de laatste praktische acceptatietest.


## Docentnavigatie examenvragen samenstellen — 15 december 2026

- PR [#62](https://github.com/aadpors/biologie-in-ontwikkeling/pull/62) is samengevoegd naar `main` (squashcommit `98406817a9dad03ffb60fdaf66baa5e5ca2c6aa5`).
- De derde knop heet **Examenvragen samenstellen** en staat in dezelfde navigatierij naast `Vakinhoudelijke wetenschap` en `Pedagogiek & didactiek`.
- De losse informatiekaart onder de tabs en de afzonderlijke link in de bovenste hoofdnavigatie zijn verwijderd.
- Regressiecontrole toegevoegd aan `scripts/validate-site.mjs`; PR-CI `49626102042` volledig geslaagd.
- GitHub Pages-build/deployment `49626573535` en main-branch websitevalidatie `49626577373` zijn geslaagd. Geen Supabase- of databasewijzigingen.

## Docentbouwer — Oefenset-balk en uitgebreid contextleesvenster (22 december 2026)

### Nieuwe indeling
- De bediening onder **Oefenset** staat als horizontale balk over de volledige beschikbare paginabreedte, boven de vraagbank en het contextleesvenster.
- In deze balk staan de geselecteerde-vragenteller, instructie/leerdoel, instelling voor willekeurige vraagvolgorde en de acties **Concept opslaan** en **Oefenset delen**.
- De vraagbank en het contextleesvenster staan daaronder in twee kolommen.
- De eerder door de middelste Oefenset-kolom ingenomen ruimte is toegevoegd aan het contextleesvenster. Op brede schermen gebruikt de vraagbank 1,22 fractie en het contextleesvenster 1,97 fractie van de beschikbare kolomruimte.
- De leesvensterweergave volgt dezelfde volgorde als de leerling-oefenmodule: contextfragmenten die niet aan een zichtbare vraag gekoppeld zijn komen eerst; daarna volgen per vraag (oplopend vraagnummmer) de bijbehorende contextfragmenten en vervolgens de vraagafbeelding(en). Elk contextfragment wordt precies één keer getoond. Er staat geen beschrijvende tekst tussen de afbeeldingen; de tussenruimte is 12 px. Fragmenten blijven aanklikbaar voor weergave op volledige grootte.

### Responsive gedrag
- Op brede schermen staan de Oefenset-bediening horizontaal en de vraagbank/het leesvenster naast elkaar.
- Op middelgrote schermen blijft de Oefenset-balk paginabreed; de vraagbank en het contextleesvenster blijven twee kolommen met extra ruimte voor het leesvenster.
- Op smalle schermen worden de Oefenset-bediening en de onderdelen van de oefenbouwer onder elkaar geplaatst, zonder horizontale overflow.

### Functionele afbakening en regressiecontrole
- Alleen de indeling en vormgeving van de docentbouwer zijn aangepast. Selecteren, filteren, concept opslaan/heropenen/bewerken en publiceren behouden dezelfde IDs, eventhandlers en opslagroutes.
- Geen wijziging aan leerlingweergave, examendata, Supabase-schema's of productie-instellingen.
- De browserproef controleert dat de Oefenset-balk boven de volledige inhoudsrij staat, dat de vraagbank en het leesvenster de twee kolommen vormen, dat het leesvenster duidelijk breder is dan de vraagbank en dat tablet-/mobielweergave geen horizontale overflow veroorzaakt.
- De statische docentvalidatie controleert de nieuwe afzonderlijke Oefenset-balk, de horizontale bediening en de verbrede leesvensterkolom.

### Integratie en publicatie
- PR [#130](https://github.com/aadpors/biologie-in-ontwikkeling/pull/130) is op 22 december 2026 succesvol samengevoegd naar `main`.
- Mergecommit: `97381fe1f99a1b8362bee4d709fa040e94aadbea`.
- De volledige PR-validatie is geslaagd in Actions-run [51097686257](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51097686257): statische sitevalidatie, oefensetbrowser, beheerbrowser, homepagebrowser en leerlingaccountbrowser.
- De pushvalidatie op de gemergede `main`-commit is geslaagd in Actions-run [51098040211](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51098040211), inclusief dezelfde website- en browsercontroles.
- GitHub Pages-build en deployment zijn geslaagd in run [51098034768](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51098034768). De nieuwe Oefenset-balk en het uitgebreidere contextleesvenster zijn daarmee live gepubliceerd.

**Huidige status:** afgerond, samengevoegd naar `main`, regressiegetest en live gepubliceerd.

## Integrale examenpublicatie en live-status — 22 december 2026

Dit statusblok is leidend boven oudere aantallen en vermeldingen dat de contextleesvensterwijziging nog niet live zou zijn.

- De integrale Examenverwerker-publicatie is succesvol afgerond. Datasetversie: `2026-12-22-af572c7`; broncommit: `af572c753057da60c3102a87dc7cceb444f14e02`.
- De oefenmodule bevat nu **28 examens**: 14 havo en 14 vwo, examenjaren 2021–2026.
- Totaal: **1.189 vragen, 596 contextfragmenten, 176 contextgroepen en 1.189 geselecteerde vraagafbeeldingen**.
- Alle 1.189 vragen hebben een rubriceringsbeslissing voor het huidige en toekomstige examenprogramma. 1.187 hebben een directe thema-/eindterm-match; twee vragen zijn inhoudelijk gecontroleerd en expliciet als `no_direct_match` vastgelegd. Er zijn geen ongeclassificeerde vragen en geen examens met ontbrekende rubricering.
- De dataset houdt 19 verschillen tussen de oorspronkelijke vraagtypeanalyse en het antwoordtype uit het correctievoorschrift als auditvlag bij. De leerlingweergave wordt via de vastgelegde vraagtype-resolver bepaald; de volledige browserproef is geslaagd.
- Er zijn 1.308 officiële antwoordmodelafbeeldingen gegenereerd, waaronder vijf aanvullende CV-fragmenten.
- De volledige oefenmodule is met Chromium getest: 28 examens en 1.189 vragen, 176 contextgroepen, bron-PDF's, context- en vraagafbeeldingen, antwoordmodellen, aanvullingen, filters, scoreopslag, leerlinglogin-simulatie en mobiele layout. De test eindigde met `PASS` en nul browserfouten.
- De docentbouwer met het contextleesvenster is opgenomen in de integrale release. Het leesvenster staat op brede schermen ruimer dan de setbediening en toont context- en vraagafbeeldingen zonder tussenliggende beschrijvende tekst met 12 px tussenruimte. De volgorde is dezelfde als in de oefenmodule: niet-vraaggebonden contextfragmenten eerst, daarna per vraag de bijbehorende contextfragmenten en vraagafbeelding(en).
- De publicatiecommit is `176a70d1d372127107a9c058ab7791c67f0f2575`. De publicatieworkflow `51092129646` is geslaagd. De GitHub Pages-build en deployment `51093421591` zijn bij poging 2 geslaagd; poging 1 strandde door een tijdelijke GitHub API-503, niet door een inhoudelijke fout.
- De oefenmodule is bereikbaar via [BioScope examenoefenen](https://aadpors.github.io/biologie-in-ontwikkeling/examenoefenen.html).

### AI-bronbundels: gebouwd, nog niet vrijgegeven

- Voor alle **1.189 vragen** is een afzonderlijk AI-bronpakket gebouwd en in `ai-exam-bundles/questions/` gepubliceerd.
- Manifest: 1.189 compleet, 0 incompleet. De bronbundels bevatten de bijbehorende contextfragmenten, vraagafbeelding, officieel antwoordmodel en waar nodig de officiële CV-aanvulling.
- Alle 1.189 pakketten staan op `pending`; 0 zijn definitief door een docent goedgekeurd. De leerling-AI blijft daarom uitgeschakeld. De bronreview van de acht representatieve kandidaatvragen en de echte modelbenchmark (tien gevallen, tweemaal uitvoeren en door twee onafhankelijke beoordelaars beoordelen) zijn afzonderlijke vrijgavestappen.
- De AI-configuratie staat op `enabled: false` en heeft geen endpoint. De productie-Worker is niet gedeployed en de AI-Supabase-migratie is niet op productie toegepast.

**Huidige status:** de examenverwerking, rubricering, publicatie van de oefenmodule, officiële antwoordmodelafbeeldingen en technische AI-bronbundelbouw zijn afgerond en live gepubliceerd. Alleen de menselijke inhoudelijke AI-bronreview en de daaropvolgende echte modelbenchmark blokkeren de activering van AI-hulp voor leerlingen.


## Contextselectie in de docentbouwer — 22 december 2026

- De knop bij iedere contextgroep werkt als schakelaar.
- Bij geen of gedeeltelijke selectie heet de knop **Selecteer context** en selecteert hij alle vragen die op dat moment in die contextgroep zichtbaar zijn.
- Zodra alle zichtbare vragen in de groep geselecteerd zijn, verandert de knop in **Deselecteer context**. Eén klik verwijdert dan de selectie van alle vragen uit die groep.
- De knoptekst wordt ook direct bijgewerkt wanneer de docent vragen afzonderlijk aanvinkt of uitvinkt. Een gedeeltelijke selectie blijft herkenbaar als gedeeltelijk.
- De browserregressietest controleert gedeeltelijk selecteren, de volledige context in één keer selecteren en deselecteren, en het omschakelen nadat alle vragen afzonderlijk zijn geselecteerd.

## Jaartalfilter docentbouwer — 22 december 2026

- De opties van het filter **Examenjaar** worden bij het laden opgebouwd uit de unieke jaartallen in `dataset.questions`; de HTML bevat geen vaste lijst meer.
- Alle jaren uit de actuele examendataset zijn daardoor beschikbaar (momenteel 2021–2026). Nieuwe examenjaren verschijnen automatisch zodra ze aan de dataset zijn toegevoegd.
- De oefensetbrowserregressietest vergelijkt de filteropties met alle unieke jaren uit de actuele dataset en controleert per jaar het aantal getoonde vragen.

## Meerkeuzefilters in de docentbouwer — 22 december 2026

- De filters **Niveau**, **Examenjaar**, **Vraagtype**, **Thema**, **Concept** en **Eindterm** zijn meerkeuze-dropdowns met selectievakjes.
- De beschikbare opties worden dynamisch uit de actuele examendataset opgebouwd. De jaartallen blijven numeriek oplopend gesorteerd; niveau en vraagtype hebben een vaste, leesbare volgorde.
- De bovenste checkbox werkt als **Selecteer alles** / **Deselecteer alles**. Bij een gedeeltelijke selectie toont hij de tussenstatus; de dropdown toont hoeveel opties geselecteerd zijn.
- Meerdere waarden binnen één filter worden met OF gecombineerd (bijvoorbeeld thema A of thema B). Verschillende filtergroepen worden onderling met EN gecombineerd.
- Een lege selectie levert bewust geen resultaten op; met **Selecteer alles** kan de volledige set opties direct worden hersteld.
- De browserregressietest controleert alle zes filters, het jaartal per afzonderlijke optie, meerdere thema's tegelijk, de alles-/niets-schakelaar en het passen van de dropdown binnen het mobiele scherm.


## Herindeling oefensetbouwer en selectiebediening — 22 december 2026

- De filter-dropdowns sluiten automatisch zodra buiten de geopende dropdown wordt geklikt; klikken binnen de dropdown houdt deze open.
- De knop **Wis selectie** staat direct onder het aantal geselecteerde vragen in de Oefenset-balk.
- In de linkerkolom staat onder de uitleg dat vragen per examencontext gegroepeerd zijn een rij met **Selecteer alles** en **Deselecteer alles**. Deze acties werken op de op dat moment gefilterde/zichtbare vragen; vragen buiten de actieve filters blijven ongemoeid.
- **Concept opslaan** en **Oefenset delen** staan onder elkaar.
- Willekeurige vraagvolgorde staat standaard uit. De bestaande keuze blijft bij opslaan en publiceren in de setinstellingen opgeslagen.
- Naam van de oefenset en **Instructie of leerdoel** staan samen in één kader boven het filterkader.
- Browserregressietest uitgebreid met dropdown sluiten bij buitenklik, default shuffle uit, volgorde en positie van de nieuwe kaders/knoppen en selecteren/deselecteren van de zichtbare vragen.


## Correctie indeling oefensetbouwer — 22 december 2026

- De eerdere indeling is aangescherpt op basis van de visuele terugkoppeling: het bedieningsdeel **Oefenset** is niet langer een afzonderlijke kaart, maar is opgenomen in hetzelfde bovenste kader als **Nieuwe oefenset**.
- In dit gecombineerde kader staan de titel, naam, instructie/leerdoel, geselecteerde-vragenteller, **Wis selectie**, de standaard uitgeschakelde optie voor willekeurige vraagvolgorde en de acties **Concept opslaan** en **Oefenset delen**.
- De filterkaart staat direct onder het gecombineerde kader. De database-totalen (vragen, contexten en examens) staan onder de filtervelden.
- De teller met het aantal zichtbare vragen staat nu in de linkerkolom bij **Vraagbank**, direct bij de uitleg over groepering en boven **Selecteer alles** / **Deselecteer alles**.
- De browserregressietest controleert expliciet dat de Oefenset-bediening in het bovenste kader zit, dat beide tellers in de juiste kaarten staan en dat de desktop-, tablet- en mobiele indeling behouden blijft.


## Visuele verfijning oefensetkader — 22 december 2026

- Het tussenkopje **Oefenset** onder de scheidingslijn in het gecombineerde bovenste kader is verwijderd. De geselecteerde-vragenteller, **Wis selectie**, shuffle-instelling en actieknoppen blijven ongewijzigd.
- Browserregressietest en statische validatie controleren dat het dubbele tussenkopje niet terugkomt.


## Tabbladen voor docent-oefensets — 22 december 2026

- De docentpagina opent standaard op **Mijn oefensets**. Via twee tabbladen kan worden gewisseld naar **Nieuwe oefenset**.
- Na het opslaan van een concept keert de interface terug naar Mijn oefensets; het opgeslagen concept wordt direct in de lijst getoond. De knop **Concept bewerken** opent automatisch het tabblad Nieuwe oefenset en laadt de selectie.
- De lijst toont naam, status (bij gedeelde sets ook de deelcode), aantal vragen en actie naast elkaar op desktop. Op smallere schermen stapelt de metadata op een tweede regel; op mobiel blijven naam/bewerkknop en status/aantal naast elkaar staan.
- Een lege lijst bevat een knop om direct naar Nieuwe oefenset te gaan.
- Browserregressietests controleren de standaardtab, tabwissel, automatisch terugkeren na opslaan, conceptbewerking, rij-indeling op desktop en mobiele weergave.


## Dynamische naam tweede oefensettab — 22 december 2026

- De tweede tab heet standaard **Oefenset maken**.
- Zodra een opgeslagen concept wordt geopend met **Concept bewerken**, verandert de tabnaam in **Oefenset bewerken**.
- Na opslaan of delen wordt de bewerkstatus gewist en heet de tab opnieuw **Oefenset maken**.
- Browserregressietest en statische validatie controleren de drie toestanden.


## Gedeelde oefensets openen en bestaande sets bewerken — 22 december 2026

- De leerlingingang op `examenoefenen.html` verwijst rechtstreeks naar `gedeelde-oefenset.html`, zonder tussenkomst van `toetsen.html`. Daardoor blijft de leerlingroute gescheiden van de docentbouwer, ook wanneer in dezelfde browser een docentaccount actief is. Zonder deelcode toont de gedeelde-oefensetpagina uitsluitend de code-invoer; met een deelcode opent de klaargezette oefenset direct.
- Een gepubliceerde oefenset kan nu vanuit **Mijn oefensets** worden geopend met **Oefenset bewerken**. Concepten behouden de actie **Concept bewerken**.
- Bij wijzigingen aan een gepubliceerde set wordt de bestaande set bijgewerkt; de status blijft **Gedeeld** en de 20-tekens deelcode blijft gelijk. De bestaande leerlinglink blijft dus werken met de actuele inhoud.
- Het oude adres `toetsen.html` zonder code leidt bezoekers zonder actieve docentrol naar de code-invoer van de leerlingomgeving. Oude links met `toetsen.html?oefenen=...` worden doorgestuurd met behoud van de code. De interne docentnavigatie gebruikt expliciet `toetsen.html?docent=1`; een bestaande aangemelde docent kan ook een oude bladwijzer zonder parameter blijven gebruiken.
- De databaseaanpassing staat als aanvullende migratie `20261222190000_allow_published_practice_set_updates.sql`. Deze vervangt uitsluitend de update-RPC; de controle op docentrol en eigenaarschap blijft gelden. Rechtstreekse schrijftoegang op tabellen wordt niet verleend.
- Browser-, PostgreSQL- en Supabase-integratietests controleren de leerlingroute, het bewerken van een gedeelde set, het behoud van de deelcode en het ophalen van de bijgewerkte set.


## Automatisch opslaan en herstel van oefensets — 23 december 2026

- De editor schrijft tussentijdse wijzigingen direct weg naar een lokale herstelkopie in de browseropslag. Bij opnieuw openen van de docentomgeving verschijnt een herstelmelding met **Herstel bewerking** en **Verwijder herstelkopie**.
- Een nieuwe oefenset wordt automatisch als serverconcept aangemaakt zodra de set een naam en minimaal één geselecteerde vraag bevat. Daarna worden wijzigingen aan dat concept automatisch via de bestaande beveiligde update-RPC opgeslagen.
- Bestaande concepten worden automatisch op de server bijgewerkt. De bewerkstatus blijft actief; er wordt niet automatisch teruggeschakeld naar Mijn oefensets.
- Bij een al gepubliceerde oefenset wordt alleen de lokale herstelkopie automatisch bijgewerkt. De gedeelde versie en leerlinglink veranderen pas wanneer de docent expliciet **Wijzigingen opslaan** kiest. Zo zien leerlingen geen tussentijdse, onvolledige aanpassingen.
- De lokale herstelkopie is per ingelogde docent gescheiden. Als een nieuwe set nog geen naam of vraag heeft, blijft de herstelkopie lokaal totdat de servervoorwaarden voor een concept zijn vervuld.
- De editor toont een aparte opslagstatus, waaronder wanneer een concept automatisch is opgeslagen of wanneer alleen de lokale herstelkopie is bijgewerkt.
- Browserregressietests controleren herstel na herladen, automatisch aanmaken van een serverconcept, automatisch bijwerken van een bestaand concept en het uitstellen van wijzigingen aan gepubliceerde sets tot de expliciete opslagactie.
- Er is geen databaseschemawijziging nodig; de bestaande beveiligde RPC's voor aanmaken en bijwerken worden hergebruikt.

## Gedeelde oefensets in de normale leerlingmodule en docentrapportage — 23 december 2026

### Leerlingomgeving
- Een gedeelde oefenset is inhoudelijk alleen een geordende lijst met canonieke vraag-ID's plus titel, instructie en instellingen. Nieuwe sets slaan geen vraagkopieën of feedbackkopieën meer op.
- De leerling opent de bestaande examenoefenen.html. Die haalt de gepubliceerde set via de deelcode-RPC op en gebruikt de actuele examendatabase om de vragen en contexten weer te geven.
- De aparte gedeelde-oefenset.html is teruggebracht tot een compatibele code-invoer en doorstuurpagina. De oude deeplinks via toetsen.html?oefenen=... worden eveneens naar de normale oefenmodule doorgestuurd.
- In setmodus zijn de gewone filters verborgen en kan de leerling de vraagselectie niet aanpassen. De knop **Verlaat deze oefenset** brengt de leerling terug naar de normale oefenmodule.
- De normale vraagrenderer, contextgroepering, antwoordinteracties, antwoordmodellen en AI-coachcomponent blijven de bestaande implementaties. Alleen de toegestane vraag-ID's worden in setmodus gefilterd.
- Een setgebonden deelnemer moet zijn aangemeld met een permanent BioScope-leerlingprofiel. Een anonieme sessie kan de deelcode ophalen, maar kan niet als deelnemer starten. Zo blijft de rapportage aan een pseudonieme leerlingcode gekoppeld; er worden geen namen of e-mailadressen getoond.

### Voortgang, eerste pogingen en AI-gebruik
- De voortgang is afzonderlijk opgeslagen per oefenset, leerling en vraag. Deze records worden niet vermengd met de reguliere voortgangstabel.
- Antwoorden, zelfscore en het openen van het antwoordmodel worden per set bijgehouden.
- De eerste **beoordeelde** poging per set/vraag wordt server-side onveranderlijk vastgelegd. Latere antwoorden of scores overschrijven die poging niet.
- Het AI-gebruik wordt per set/vraag als metadata geregistreerd: eerste/laatste succesvolle hulp en aantal succesvolle reacties. Prompt- en chatinhoud worden niet in de rapportage opgeslagen.
- De eerste poging bewaart of AI-hulp voor die poging al was gebruikt. AI-gebruik na de eerste poging wijzigt die indicator niet.
- De AI-coachconfiguratie blijft ongewijzigd en staat nog steeds op enabled: false. De setgebonden AI-marker is voorbereid voor het moment waarop AI-hulp later inhoudelijk en technisch wordt vrijgegeven. De migratie behoudt ook de bestaande twee-argumenten RPC voor de al uitgerolde Worker; de nieuwe Worker kan daarnaast de drie-argumentenvariant gebruiken om hulp aan een set toe te schrijven. Zo blijft de uitrol compatibel zolang de Worker nog niet is bijgewerkt.

### Docentrapportage
- In **Mijn oefensets** heeft iedere gepubliceerde set naast de bewerkactie een knop **Rapportage**.
- De aparte pagina oefenset-rapportage.html?id=... toont deelnemers, voortgang, eerste beoordeelde pogingen, punten en geregistreerd AI-gebruik. Per leerling zijn de oorspronkelijke eerste antwoorden en de score zichtbaar.
- De rapportage gebruikt alleen de pseudonieme leerlingcode. De databasefunctie controleert zowel de server-beheerde docentrol als het eigenaarschap van de gepubliceerde set. De gegevens staan in het niet via PostgREST blootgestelde schema bioscope_private; er zijn geen directe tabelrechten aan leerlingen gegeven.
- De docent kan alleen de rapportage van een eigen oefenset ophalen.
- De rapportage toont zowel de totale punten uit eerste beoordeelde pogingen als een afzonderlijke zelfstandige puntentelling. Vragen waarbij AI-hulp vóór de eerste beoordeelde poging is gebruikt, blijven zichtbaar met antwoord en score, maar tellen niet mee in het zelfstandige puntentotaal. AI-hulp na de eerste poging verandert de zelfstandige score niet.
- Zodra een leerling een gepubliceerde set heeft gestart, blijven de geordende vraag-ID's vaststaan. De docent kan titel, instructie en instellingen nog aanpassen, maar kan de vraagselectie of volgorde niet meer wijzigen. Zo blijven opgeslagen antwoorden en eerste pogingen aan dezelfde setvragen gekoppeld.

### Databasewijziging en compatibiliteit
- Aanvullende migratie: supabase/migrations/20261223120000_teacher_practice_set_progress_reporting.sql.
- De bestaande kolom question_snapshot wordt nullable gemaakt, zodat oude records behouden blijven. Nieuwe setitems schrijven uitsluitend question_id en position.
- Voor een veilige deployment-overgang behoudt de RPC een tijdelijke compatibiliteitsroute: oudere, nog geopende clients kunnen snapshots blijven lezen en oude clients die nog een snapshot meesturen kunnen die blijven opslaan. Voor nieuwe sets van de actuele editor blijft question_snapshot null; de normale leerlingmodule gebruikt uitsluitend de vraag-ID-lijst.
- Oude gepubliceerde deelcodes blijven geldig. De update-RPC voor bestaande sets behoudt status en deelcode.
- De migratie verwacht de bestaande leerlingprofielen en de AI-registratietabel. De productievolgorde is daarom: AI-assistancemigratie 20261221110000, update-RPC 20261222190000, daarna de nieuwe rapportagemigratie 20261223120000.

### Validatie en vrijgave
- Toegevoegd/uitgebreid: tests/practice-sets-postgres-test.sql, tests/practice-sets-supabase-smoke.mjs, tests/practice-sets-browser-test.cjs en de AI-Worker-integratietests.
- De browserproef controleert de doorstuurroute, de normale vraagrenderer, de filtervergrendeling, voortgangs- en eerste-pogingenregistratie, de knop **Verlaat deze oefenset**, de rapportageknop en de pseudonieme rapportageweergave.
- De databaseproeven controleren ID-only opslag, permanente leerlingtoegang, eigenaarschap, immutable eerste pogingen en AI-gebruik vóór/na de eerste poging.
- Featurebranch: feature/practice-set-progress-reporting.
- **Productie is nog niet gewijzigd.** De databasewijzigingen en frontend worden pas na geslaagde PR-validatie en de afzonderlijke productie-migratiecontrole vrijgegeven.


## Timeoutbestendige voortzetting en actuele validatie — 23 december 2026, 14:31 CET

### Werkafspraak bij lange sessies
- Bij grote oefenomgevingswijzigingen niet wachten tot een volledige bouw-/test-/documentatieronde klaar is voordat de handover wordt opgeslagen.
- Werk in kleine, zelfstandig controleerbare stappen: (1) handover/branch/PR-status vaststellen, (2) één gerichte wijziging, (3) gerichte tests, (4) handover direct bijwerken en committen, (5) pas daarna volgende wijziging.
- Als een sessie of toolcall timeout, is de laatste gecommitte handover het herstelpunt. Geen ongedocumenteerde wijzigingen of claims over afgeronde tests.
- Houd main, productie-Supabase en GitHub Pages buiten deze iteratieve ontwikkelstappen; wijzig ze alleen na expliciete releasebeslissing en gecontroleerde checks.

### Oefenomgeving: actuele ontwikkelstand
- Featurebranch: feature/practice-set-progress-reporting.
- PR [#154](https://github.com/aadpors/biologie-in-ontwikkeling/pull/154), base main, open en niet gemerged.
- Laatst gecontroleerde branch-head: a7a221909e6d2cdd7901a313fe27a782d68a7b32.
- De branch bevat de gedeelde-oefensetroute in de normale oefenmodule, filtervergrendeling en Verlaat deze oefenset, setgebonden voortgang/eerste beoordeelde pogingen/AI-marker en de rapportageknop/-pagina. De docent-editor heeft autosave/herstel en gepubliceerde sets blijven expliciet opslaan; de leerlingset-ID's zijn verankerd zodra deelnemers starten.
- Geen merge of nieuwe productie-Supabase-migratie uitgevoerd vanuit deze branch. De PR-beschrijving vermeldt dat de frontend/databasewijzigingen nog niet live zijn.

### Laatste CI-resultaat voor branch-head a7a2219
- Supabase Auth/PostgREST practice-set-integratie: geslaagd, run 51341781136.
- PostgreSQL practice-set-integratie: geslaagd, run 51341781150.
- Websitevalidatie: run 51341781226, overall failure.
- In die websitevalidatie zijn homepagebrowser, algemene validate, oefensetbrowser, adminbrowser, leerlingaccountbrowser, lokale Supabase-leerlingtests en browser-practical geslaagd.
- De enige falende job is ai-source-review-browser, stap Verify all source bundles, local human review and export in Chromium. Dit is een AI-bronreview-workbench-regressie, geen mislukte oefensetbrowser-/rapportagetest. Wel blokkeert deze job de groene integrale PR-CI; eerst de concrete assertion/log vaststellen en gericht oplossen.
- Laatste PR-checkstatus moet opnieuw worden opgehaald voordat merge-/releaseklaar wordt gemeld.

### Eerstvolgende kleine stap
1. Haal de failure-output/log van run 51341781226 voor job ai-source-review-browser op en identificeer de exacte falende assertion.
2. Reproduceer en herstel uitsluitend die regressie (of documenteer indien aantoonbaar een testfixture/fingerprint-stale issue); geen brede refactor.
3. Voeg/commit de gerichte fix en update deze handover met commit + rerun-resultaat.
4. Daarna oefenset-PR #154 opnieuw integraal valideren; merge en productie blijven afzonderlijke expliciete stappen.


### Exacte diagnose CI-failure — 23 december 2026, 14:36 CET
- Joblog van job 158614721025 (run 51341781226) is opgehaald; geen algemene timeout in de oefensetbrowser.
- De AI-source-review-browser blijft hangen in zijn image-integriteitscheck bij kandidaat vwo-2021-t2, vraag 30. De vier eerste afbeeldingen zijn SHA-256 akkoord; de vijfde, officiële aanvulling op het correctievoorschrift, is niet akkoord.
- Betrokken bestand: exam-snippets/cv-vw21t2-mcq-30-amendment.jpg. De bundle verwacht SHA-256 dfb006e23f634d4abc20816cb8c733fe949680b902dec9fb05d776f6548a2eb6 en laadt de main-URL met die hash als queryversie. Playwright wacht vervolgens 60 seconden op alle afbeeldingen groen en faalt.
- Dit is een concrete hash-/bronassetinconsistentie (of een stale reviewbundle versus huidige main-asset), niet een oefenset-functionaliteitsfout. Nog niet gewijzigd: eerst de werkelijke huidige asset-hash en manifest-/bundlereferenties vergelijken. Niet blind de test verslappen of goedkeuring/fingerprint overschrijven.

## Integratie actuele main en herstel AI-bronreviewbeelden — 23 december 2026

- De oefensetfeaturebranch was gebaseerd op commit 2ff540e. De actuele main bevat vier daaropvolgende commits: 276ea93 (AI-bronreview/redactionele broncorrecties), 52af20b (herpublicatie examenbundels en uitsneden), d3985e7 (AI-handover) en 97f7a9c (vernieuwing van fingerprints van pending reviewkandidaten).
- De integratie neemt de actuele AI-bronreviewcode, redactionele overrides, manifest, pending-reviewrecords en gepubliceerde afbeeldingsuitsneden van main over. De twee tijdelijke branch-only bundelpinwijzigingen en bijbehorende extra bundelbestanden worden niet behouden: ze waren een diagnose-/herstelpoging op de oudere bundelbasis. De actuele main-manifesten en fingerprints zijn leidend; zo worden nieuwere reviewgegevens niet teruggezet.
- In de AI-Worker zijn de recente main-aanpassingen voor meerdere curriculumkoppelingen, scorekaarten en BiNaS-verwijzingen behouden. Daarop zijn uitsluitend de setgebonden AI-marker (`practiceSetId`) en UUID-validatie toegevoegd. De bijbehorende worker-integratietests komen mee.
- De AI-bronreviewbrowser gebruikt de recentste main-test voor de status **Controle nodig**; de uitgebreidere foutdiagnostiek bij mislukte afbeeldingscontroles is hieraan toegevoegd.
- De oefensetmigratie, rapportagepagina, leerlingroute, filtervergrendeling, voortgangsregistratie en docentbouwer zijn vanuit de featurebranch meegenomen. De AI-assistancemigratie behoudt de featurebranch-rolcontrole via `auth.jwt()`.
- Dit is uitsluitend een integratiecommit op de featurebranch. PR #154 blijft open; er is geen merge naar main, geen productie-Supabase-wijziging en geen GitHub Pages-deployment uitgevoerd.
- Na het bijwerken van de branch moet de volledige PR-validatie opnieuw draaien. De oude run 51341781226 testte de oudere branch-head en is geen bewijs voor deze geïntegreerde versie.


## Actuele herstelstand en validatie na integratie — 23 december 2026

### Branch en PR
- De actuele feature-head is mergecommit `00978d75619b5fbea0ce8f07956452dcaaa7a1c3`. Deze mergecommit heeft twee ouders: de oefensetfeature-head `204bba2cb8c6ff9333486e841e94f43320ee3ead` en de actuele `main` op het moment van integreren.
- PR [#154](https://github.com/aadpors/biologie-in-ontwikkeling/pull/154) blijft open en niet gemerged. De featurebranch staat inmiddels gelijk met `main` (0 commits achter); de PR bevat 18 featurebestanden.
- De actuele AI-bronreviewbundels, fingerprints, reviewrecords, redactionele overrides en reviewpagina zijn exact de bestanden van `main`. De tijdelijke image-pinwijzigingen op de oudere bundelbasis zijn niet meegenomen.

### Validatie op mergecommit 00978d7
- Practice-set PostgreSQL-integratie: geslaagd, run `51355160429`.
- Practice-set Supabase Auth/PostgREST-integratie: geslaagd, run `51355160396`.
- Websitevalidatie: run `51355160369`.
- Binnen die websitevalidatie zijn de algemene statische validator, docent-/oefensetbrowser, leerlingaccountbrowser, adminbrowser, homepagebrowser, lokale Supabase-leerlingtests en **AI-source-review-browser** geslaagd. De AI-source-review-browser slaagt nu op de actuele main-bundels en actuele reviewstatussen; de eerdere afbeeldingshashfout uit run `51341781226` treedt op deze geïntegreerde versie niet meer op.
- De browser-practical-job heeft alle stappen succesvol afgerond: Examenverwerker-bronsynchronisatie, herstel van gesplitste bronbestanden, rubriceringstoets voor beide examenprogramma's, datasetbouw, renderen van antwoordmodeluitsneden en de Chromium-proef op de volledig opnieuw opgebouwde examenmodule.

### Veiligheids- en vrijgavestatus
- Geen wijzigingen naar `main` gemerged; geen productie-Supabase-migratie uitgevoerd; geen GitHub Pages-deployment gestart.
- De leerling-AI blijft uitgeschakeld. De setgebonden AI-marker is uitsluitend voorbereid en getest; er is geen AI-activatie of Worker-deployment uitgevoerd.
- De twee oefensetdatabasetests, setbrowser, AI-bronreviewbrowser en volledige websitevalidatie zijn groen. Vrijgave blijft een afzonderlijke stap: PR #154 is nog open en niet gemerged; productie is niet gewijzigd.

### Eerstvolgende stap
- Voer vóór vrijgave nog een laatste PR-review uit. Pas daarna kan PR #154 afzonderlijk worden gemerged; productiemigratie en GitHub Pages-publicatie vereisen daarna hun eigen gecontroleerde vrijgavestappen.


## Eindstand validatie geïntegreerde oefensetfeature — 23 december 2026

- Alle drie CI-workflows zijn op code-integratiecommit `00978d75619b5fbea0ce8f07956452dcaaa7a1c3` volledig geslaagd:
  - Websitevalidatie run `51355160369`: success. Alle jobs met inhoudelijke checks zijn groen, inclusief `validate`, `practice-browser`, `ai-source-review-browser`, `browser-practical`, `learner-supabase-local`, `learner-account-browser`, `admin-browser` en `homepage-browser`. De optionele preview- en hosted-edge-smoke-jobs zijn overgeslagen volgens workflowvoorwaarden.
  - Practice-set PostgreSQL-integratie run `51355160429`: success.
  - Practice-set Supabase Auth/PostgREST-integratie run `51355160396`: success.
- De `browser-practical`-job is volledig afgerond: datasetbouw vanaf de actuele Examenverwerker-bron, dual-programme rubricering, renderen van officiële antwoordmodeluitsneden en de Chromium-browserproef op de opnieuw opgebouwde examenmodule zijn allemaal geslaagd.
- De AI-source-reviewbrowser controleerde de acht reviewkandidaten op de actuele `main`-bronbundels; deze job slaagde. De eerdere SHA-mismatch uit de oudere branch-run `51341781226` is hiermee opgelost door de actuele `main`-bundels en reviewmetadata te integreren, niet door de hashcontrole te verzwakken.
- Na de geslaagde codevalidatie is uitsluitend deze handover bijgewerkt in documentatiecommit `08f4468c93e53059aa399921b0b78625767c8d6c`. Die commit verandert geen applicatiecode, migraties, tests of publicatiedata; de hierboven genoemde groene run valideert de volledige codeboom van zijn ouder `00978d7`.
- PR #154 staat nog open. GitHub meldt de branch up-to-date met `main` (0 commits achter) en `mergeable: true`. Er is niet gemerged.
- Geen productie-Supabase-schemawijzigingen, geen Worker-deployment, geen AI-activatie en geen GitHub Pages-deployment uitgevoerd.


## Productiecontrole vóór vrijgave — 23 december 2026, 15:53 CET

### Actuele productie-Supabase
- Project `biologie-in-ontwikkeling` (`xhlkjruauimxrjyvqiac`) is actief en gezond; PostgreSQL 17.12.
- De geregistreerde productiemigraties lopen tot en met `20261220200309_learner_question_count_from_progress`. De volgende drie benodigde migraties zijn nog niet toegepast:
  1. `20261221110000_bioscope_ai_assistance.sql`
  2. `20261222190000_allow_published_practice_set_updates.sql`
  3. `20261223120000_teacher_practice_set_progress_reporting.sql`
- De bestaande productietabellen bevatten momenteel één oefenset en 78 setitems. Alle 78 items hebben nog een `question_snapshot`; `question_snapshot` is in productie nog `NOT NULL`.
- De private tabellen/functies voor setvoortgang, eerste pogingen, setgebonden AI-gebruik en de docentrapportage ontbreken nog. `bioscope_private`-schema-usage bestaat al voor `authenticated` en `service_role`.
- De bestaande data is niet aangepast. De controle bestond uitsluitend uit migratielijst-, schema- en telqueries.

### Vrijgaveblokkade
- De PR-code is technisch gevalideerd, maar de nieuwe frontend verstuurt ID-only setitems en roept de nieuwe voortgangs-/rapportage-RPC's aan. Zonder bovenstaande migraties faalt het aanmaken/bijwerken van nieuwe sets (door de verplichte snapshotkolom) en ontbreekt de rapportage-API.
- **PR #154 daarom nog niet mergen naar `main`.** `examenoefenen.html` staat in het padfilter van `publish-examenoefenen.yml`; een merge triggert dus ook de publicatievalidatie/-workflow. De frontend mag pas live nadat de productieschema-upgrade volledig en gecontroleerd is afgerond.
- Migratievolgorde is strikt oplopend zoals hierboven. Gebruik de exacte, gecommitte SQL-bestanden en een deploymentpad dat de migratieversies uit de repository behoudt. Niet handmatig uitvoeren met `execute_sql` en niet de Supabase `apply_migration`-helper gebruiken als die een nieuwe versie aanmaakt; dat zou de repositorymigratiehistorie kunnen laten afwijken.
- Na de migraties: controleer de migratiehistorie, `question_snapshot`-nullability, grants/RLS en Supabase Security Advisors; voer daarna een read-only smoke-test uit op de bestaande set en controleer dat 78 items en hun snapshots behouden zijn. Pas daarna PR #154 mergen en de main-publicatieworkflow volgen.

### PR-review
- PR #154 heeft geen openstaande inline reviewthreads of formele reviewsubmissions. De technische CI voor de applicatiecode slaagde op `00978d75619b5fbea0ce8f07956452dcaaa7a1c3`.
- Sinds die validatie is alleen `docs/toetsen-handover.md` aangepast; code, migraties en tests zijn ongewijzigd. De branch staat 0 commits achter `main` en is technisch mergebaar, maar blijft vanwege de ontbrekende productiemigraties bewust ongemerged.
- Geen productie-DML/DDL, geen Worker-deployment, geen AI-activatie en geen Pages/publicatie-uitrol uitgevoerd.


## Versiebehoudende productiemigratieroute voorbereid — 23 december 2026

### Nieuwe gecontroleerde deploymentworkflow
- Workflow: `.github/workflows/supabase-production-migrations.yml`, toegevoegd op de featurebranch.
- De workflow heeft uitsluitend `workflow_dispatch`; er is geen automatische productie-uitrol bij een push of merge.
- De job accepteert alleen `main` of `feature/practice-set-progress-reporting`, gebruikt GitHub Environment `production` en vereist dat de uitvoerder de exacte productieprojectref `xhlkjruauimxrjyvqiac` invoert.
- De workflow gebruikt Supabase CLI 3.4.0, in lijn met de bestaande Supabase Auth/PostgREST-testworkflow en het aanwezige `supabase/config.jsonc`.
- Vereiste GitHub-secret: `SUPABASE_PRODUCTION_DB_URL` — de PostgreSQL-verbindings-URI van het productieproject. De URI wordt niet in de repository opgeslagen of in workflowlogs afgedrukt.
- De workflow voert eerst `supabase db push --dry-run --remote=… --skip-vault` uit. De geplande migraties moeten exact overeenkomen met de drie gecontroleerde repositorybestanden:
  1. `20261221110000_bioscope_ai_assistance.sql`
  2. `20261222190000_allow_published_practice_set_updates.sql`
  3. `20261223120000_teacher_practice_set_progress_reporting.sql`
- Een ontbrekende, extra of anders benoemde migratie laat de workflow stoppen vóór DDL. De standaardmodus is `preview`; alleen een aparte handmatige run met `mode=apply` voert de drie migraties uit. Daarna controleert de workflow of alle drie de oorspronkelijke tijdstempelversies in de remote migratiehistorie staan.
- De deploy gebruikt de bestaande SQL-bestanden via `supabase db push`; er wordt geen nieuwe migratieversie gegenereerd. Vault, seeddata en custom roles worden niet meegenomen.
- De workflow is alleen voorbereid en gecommit op de featurebranch. Hij is nog niet uitgevoerd en productie is nog niet gewijzigd.

### Vereiste GitHub-instelling vóór de eerste run
- Voeg `SUPABASE_PRODUCTION_DB_URL` toe als secret op Environment `production` (of als repository secret als Environment-secrets niet worden gebruikt). Gebruik de productie-URI uit het Supabase-dashboard en codeer speciale tekens in het wachtwoord volgens URL-encoding.
- Stel bij Environment `production` zo mogelijk een verplichte reviewer in. De workflow heeft daarnaast een expliciete projectref-bevestiging en een afzonderlijke preview/apply-keuze.
- Start eerst een preview vanaf `feature/practice-set-progress-reporting`. Alleen wanneer de preview exact deze drie bestanden toont, start een afzonderlijke run met `mode=apply`.
- Na een geslaagde apply moet aanvullend via Supabase read-only worden gecontroleerd: de drie migraties geregistreerd, `question_snapshot` nullable, bestaande set nog aanwezig met 78 items en 78 oorspronkelijke snapshots, nieuwe private tabellen/RPC's aanwezig, en security/performance advisors beoordeeld. Daarna pas PR #154 mergen.
- De databaseverbindings-URI kan niet via de huidige GitHub-connector worden uitgelezen of ingesteld; de vereiste secret moet door de projecteigenaar in GitHub worden toegevoegd. Er is niet geprobeerd een wachtwoord of token uit een andere bron af te leiden.

### Stand na toevoeging
- PR #154 is open, niet gemerged; de featurebranch bevat nu ook de gecontroleerde workflow.
- Geen productie-DML/DDL, geen migration repair, geen Worker-deployment, geen AI-activatie en geen Pages/publicatie-uitrol uitgevoerd.


### Aanvulling: GitHub-trigger vanaf default branch — 23 december 2026
- GitHub accepteert `workflow_dispatch` alleen voor een workflowbestand dat al op de default branch aanwezig is. Daarom kan de nieuwe workflow nog niet direct vanaf alleen deze featurebranch worden gestart.
- Om productie vóór PR #154 te kunnen migreren, is dezelfde workflow daarom ook als geïsoleerde infrastructuurwijziging aangeboden in PR [#155](https://github.com/aadpors/biologie-in-ontwikkeling/pull/155). Die PR bevat één bestand: `.github/workflows/supabase-production-migrations.yml`; geen applicatiecode of databasewijzigingen.
- Na het mergen van PR #155 staat de handmatige trigger op `main`. Start de workflow daarna met de branchselector op `feature/practice-set-progress-reporting`; zo haalt Actions de SQL-migraties en deploydefinitie uit de gecontroleerde featurebranch. PR #154 blijft tot na de databasesuccescontrole open.
- PR #155 is aangemaakt en mergeable; de websitevalidatie is nog in afwachting. Er is niet gemerged of gedeployed.
- Dit is een vereiste volgorde, geen reden om PR #154 alvast te mergen. De productiehistorie is opnieuw read-only gecontroleerd en eindigt nog steeds op `20261220200309`; de drie vereiste migraties ontbreken nog.
- De actuele Supabase Security Issues-controle toont drie waarschuwingen voor bestaande SECURITY DEFINER-RPC's `create_teacher_practice_set`, `publish_teacher_practice_set` en `update_teacher_practice_set` die door `authenticated` kunnen worden aangeroepen. Dit zijn bestaande, bewust aangeroepen docent-RPC's met rol-/eigenaarschapcontroles in de functie; ze moeten bij de post-migratie security review expliciet worden beoordeeld. Daarnaast zijn er twee bestaande RLS-waarschuwingen voor anonieme roltoegang op de oefensettabellen en een waarschuwing dat Auth-leaked-password protection uitstaat. Deze baseline-waarschuwingen zijn niet veroorzaakt of gewijzigd door de nieuwe workflow.


## Stand na samenvoegen migratieworkflow-infrastructuur — 23 december 2026

### PR #155 en workflowbeschikbaarheid
- PR [#155](https://github.com/aadpors/biologie-in-ontwikkeling/pull/155) is op 23 december 2026 samengevoegd naar `main`; squash-commit `42ec1a5833aaaf0447d6a65035703df936ae7b08`.
- De PR bevatte uitsluitend `.github/workflows/supabase-production-migrations.yml`. De workflow staat nu daadwerkelijk op `main`, zodat de GitHub `workflow_dispatch`-trigger beschikbaar is.
- De websitevalidatie van PR #155 slaagde (run `51365283764`), inclusief practice-browser, learner-account-browser, algemene validate, homepage-browser en admin-browser. Conditionele jobs zijn volgens hun workflowvoorwaarden overgeslagen.
- PR [#154](https://github.com/aadpors/biologie-in-ontwikkeling/pull/154) is niet gemerged. Na de merge van #155 is `main` via een gecontroleerde mergecommit in de featurebranch opgenomen: `f61026de369f021e124950231f63cbff47db2d9d`. Compare is nu 135 commits ahead, 0 behind; GitHub meldt `mergeable: true`.

### Nieuwe validatiestand PR #154
- PostgreSQL practice-set-integratie run `51365388919`: success.
- Supabase Auth/PostgREST practice-set-integratie run `51365389166`: success.
- Websitevalidatie run `51365388936`: bij laatste controle nog pending; deze moet op de nieuwe actuele merge-head opnieuw worden opgehaald.
- Er is geen nieuwe production-Supabase-wijziging verricht.

### SQL- en beveiligingsreview
- De drie migratiebestanden zijn op DDL, RLS en functiegrants nagelezen. De private settabellen krijgen RLS en expliciet geen directe rechten voor `public`, `anon`, `authenticated` of `service_role`; toegang loopt via beperkte functies.
- De AI-marker is uitsluitend uitvoerbaar voor `service_role`; de browser kan deze marker niet zelf aanroepen. De eerste-poging- en AI-markerfuncties serialiseren de relevante writes met transactionele advisory locks.
- De docentrapportage controleert binnen de SECURITY DEFINER-functie zowel docentrol als set-eigenaarschap. De publieke RPC-wrapper is SECURITY INVOKER.
- De bestaande productie-advisorwaarschuwingen zijn inhoudelijk gecontroleerd: de drie aangemelde SECURITY DEFINER-docent-RPC's `create_teacher_practice_set`, `publish_teacher_practice_set` en `update_teacher_practice_set` controleren in de functie `auth.uid()`, de serverbeheerde docentrol en bij mutaties het eigenaarschap. Hun execute-rechten zijn niet aan `anon` gegeven; dit is een bestaande, bewuste docent-API-constructie, maar blijft een advisor-waarschuwing die expliciet in de releasecontrole moet worden afgetekend.
- De bestaande RLS-policies op de settabellen zijn effectief rolbeperkt tot `authenticated` en eisen `owner_id = auth.uid()` plus `is_bioscope_teacher()`; die rolhelper leest uitsluitend de serverbeheerde `app_metadata.role`-claim. Anonieme leerlingen krijgen daarmee geen docenttoegang. De Supabase advisor meldt niettemin anonieme rolrisico's; deze baselinewaarschuwingen blijven geregistreerd.
- De overige bestaande waarschuwing betreft uitgeschakelde Auth leaked-password protection. Geen van deze baseline-instellingen is in deze PR aangepast; geen scope-uitbreiding zonder aparte beoordeling.

### GitHub push-workflow na merge #155
- De merge naar `main` activeerde ook de bestaande workflow **Examenverwerker 1.0**, run `51366018689`. Dit is de bestaande CI-/Windows-portable-packageworkflow, niet de examendatasetpublicatieworkflow. De run bouwt na de diagnose een portable artifact; hij publiceert geen examens naar de website en wijzigt de productiedatabase niet.
- Bij laatste controle was deze run nog bezig met het ophalen van de gesynchroniseerde brondata voor regressietests. Resultaat moet worden gecontroleerd voordat de run als geslaagd wordt vermeld.

### Nog benodigde handeling voor productie
- De handmatige workflow staat op `main`, maar is vanuit de beschikbare GitHub-koppeling niet via een dispatchactie te starten en secrets zijn niet uitleesbaar/instelbaar.
- De projecteigenaar moet in GitHub Environment `production` het secret `SUPABASE_PRODUCTION_DB_URL` toevoegen (PostgreSQL connection URI uit Supabase; nooit in repository of chat plakken).
- Daarna: open Actions → **Supabase production migrations** → Run workflow; selecteer branch `feature/practice-set-progress-reporting`, modus `preview`, voer projectref `xhlkjruauimxrjyvqiac` in. Controleer dat uitsluitend de drie bedoelde migraties worden genoemd. Alleen daarna een aparte run met `mode=apply` starten.
- De workflow is nog niet uitgevoerd. Productie is nog niet gemigreerd; PR #154 blijft bewust open.


### Extra beveiliging productiedatabase-URI — 23 december 2026
- De deploymentworkflow controleert nu vóór CLI-installatie en vóór de dry-run dat de connection URI werkelijk bij de bevestigde projectref hoort.
- Toegestaan zijn de directe Supabase-databasehost `db.xhlkjruauimxrjyvqiac.supabase.co` met gebruiker `postgres`, of een Supavisor-host onder `.pooler.supabase.com` met gebruiker `postgres.xhlkjruauimxrjyvqiac`. Verkeerde projectref, afwijkende host/gebruiker of niet-PostgreSQL-schema laat de job stoppen; de connection string wordt niet gelogd.
- De URI-controle is lokaal getest met geldige directe verbinding, geldige poolerverbinding en een bewust verkeerde projecthost; de verkeerde host wordt afgewezen.
- De dry-run-parser is afgestemd op de Supabase CLI-uitvoer: de CLI toont de bestandsnamen van de pending migraties. De exacte drie-bestandencontrole blijft daardoor actief.
- Deze extra controle staat in de featurebranch-workflow die voor de dispatch moet worden geselecteerd. De identieke triggerworkflow op `main` maakt de handmatige actie zichtbaar.
- PR #154 actuele feature-head na deze beveiligingsverbetering: `d91f04464070468b7d336e2b48725a028465818c` (de handover wordt nog bijgewerkt; daarna volgen nieuwe CI-runs).


## Laatste status einde sessie — 23 december 2026, 16:00 CET

- PR #155 is gemerged in `main` via commit `42ec1a5833aaaf0447d6a65035703df936ae7b08`. De workflow-trigger staat daarmee op de default branch.
- De featurebranch is bijgewerkt met `main` en is 0 commits achter. De extra verbinding-URI-controle staat op branch-head `d91f04464070468b7d336e2b48725a028465818c`; dit handoverblok zelf wordt direct erna gecommit.
- PR #154 staat open, niet gemerged en GitHub meldde bij de laatste controle `mergeable: true`.
- De nieuwste checks op de huidige featurebranch draaien: PostgreSQL-integratie en Supabase Auth/PostgREST-integratie zijn beide `in_progress`; websitevalidatie staat nog `pending`. Eerdere iteratie op dezelfde code slaagde al voor beide integratietests en de gerelateerde browser-/websitevalidaties.
- De push naar `main` na PR #155 activeerde de bestaande Examenverwerker 1.0-workflow (run `51366018689`). De Python-, JavaScript- en examendiagnosejob is geslaagd; de Windows-startcontrole draait nog. Deze workflow bouwt alleen een CI-portable artifact en publiceert geen examens of databasewijzigingen.
- Productie-Supabase is opnieuw read-only gecontroleerd: de historie eindigt op `20261220200309`; 1 bestaande set, 78 items, 78 snapshots aanwezig; `question_snapshot` is nog NOT NULL; nieuwe private tabellen en rapportage/AI RPC's ontbreken nog.
- Productiemigratie is niet uitgevoerd. De workflow moet handmatig worden gestart nadat `SUPABASE_PRODUCTION_DB_URL` is toegevoegd aan GitHub Environment `production`. De workflow zelf is niet via de beschikbare GitHub-connector te dispatchen en secretbeheer is via deze koppeling niet toegankelijk.
- Vrijgavevolgorde blijft: secret instellen → preview run vanaf featurebranch en exacte drie migraties controleren → aparte apply run → read-only databehoud-/schema-/securitycontrole → pas daarna PR #154 beoordelen voor merge.


## Herstel lokale Supabase-migratiehistorie — 23 december 2026

### Gevonden afwijking
- De eerste controle vergeleek alleen de hoogste productiemigratie en miste daarmee dat zes oudere migratieversies wel in `supabase_migrations.schema_migrations` stonden, maar niet meer als bestand in de repository aanwezig waren.
- Productiehistorie bevat die zes versies:
  - `20261116152521_create_publication_feedback.sql`
  - `20261116152920_optimize_feedback_rls_policy_claims.sql`
  - `20261117154315_allow_anonymous_auth_sessions_exam_inbox.sql`
  - `20261117155651_allow_json_exam_inventory_artifacts.sql`
  - `20261214072635_secure_exam_ingest_admin_only.sql`
  - `20261214091415_restrict_exam_ingest_to_permanent_admins.sql`
- De oude lokale bestanden `20261117160000_allow_anonymous_auth_sessions_exam_inbox.sql` en `20261117173000_allow_json_exam_inventory_artifacts.sql` bevatten exact dezelfde SQL als de al uitgevoerde productieversies `20261117154315` en `20261117155651`, maar onder latere tijdstempels. Ze zouden bij een normale migratiepush als nieuwe, dubbele wijzigingen worden gezien.

### Herstel op de featurebranch
- De zes ontbrekende, originele migratiebestanden zijn opnieuw aangemaakt met de opgeslagen SQL-statements uit de productiehistorietabel. De SQL is per versie vergeleken met de productiebron; de normaliseerde inhoud komt voor alle zes overeen.
- De twee dubbele, nog niet toegepaste varianten met tijdstempels `20261117160000` en `20261117173000` zijn uit de featurebranch verwijderd. Er is niets aan de productiemigratiehistorie gewijzigd.
- De migratie-inventaris is nu exact in chronologische volgorde afgestemd:
  - Repository featurebranch: 18 migratiebestanden.
  - Productie: 15 geregistreerde versies.
  - Ontbrekende lokale bestanden voor al toegepaste productiemigraties: 0.
  - Lokale, nog niet toegepaste versies: exact 3 — `20261221110000`, `20261222190000`, `20261223120000`.
- Daarmee is de Supabase CLI-migratievergelijking nu consistent en kan de dry-run van PR #154 exact deze drie bestanden tonen. Er is geen `--include-all`, `migration repair` of handmatige wijziging van `schema_migrations` nodig of toegestaan.

### Validatie en vrijgave
- De nieuwe bestanden zijn onderdeel van PR #154 en worden met de bestaande lokale Supabase Auth/PostgREST-integratietest opnieuw vanaf een lege testdatabase gevalideerd. Die test is nog niet opnieuw afgerond op de nieuwste branch-head.
- PR #154 blijft open en ongemerged totdat de nieuwe CI op de herstelde migraties groen is, daarna de handmatige productie-preview exact drie migraties toont, en de afzonderlijke apply-/databehoudcontrole is geslaagd.
- Productie blijft ongewijzigd: 1 bestaande set, 78 items, 78 snapshots aanwezig; `question_snapshot` is nog NOT NULL. De migratiehistorie bevat nog niet de drie nieuwe oefensetversies.
- Deze migratieherstelactie is alleen op de featurebranch uitgevoerd. Er is geen wijziging naar `main` gemerged en geen productiemigratie gestart.


### Herstelde migratiereeks: schone lokale integratie geslaagd — 23 december 2026
- Op branch-head `47525e5608eb2bb174192ff351ca64526c824750` zijn de volledige herstelde migratiereeks en nieuwe oefensetmigraties opnieuw getest.
- Supabase Auth/PostgREST-integratie run `51371730557` (run 230): **success**. De workflow heeft Supabase CLI 3.4.0 geïnstalleerd, `supabase config validate` geslaagd, de geïsoleerde lokale Supabase-stack volledig gestart en de echte GoTrue/PostgREST-integratieproef afgerond. Daarmee zijn de historische migraties vanaf een schone lokale omgeving toegepast en vervolgens de nieuwe rapportage-/voortgangs- en RPC-paden getest.
- PostgreSQL-integratie run `51371730563` (run 155): **success**. De PostgreSQL-migratie- en permissietest is volledig geslaagd.
- De websitevalidatie is nog niet volledig afgerond. In run `51371503974` (branch-head `951a62ed728510af498d6fd509adcb34a813bd43`, dezelfde applicatie-/migratiebestanden en alleen een latere handover-commit verschilt) zijn de voorafgaande examenomgeving-stappen geslaagd: checked-in dataset, Examenverwerker-bronsynchronisatie, split-snapshotcontrole, dual-programme-rubricering, datasetbouw, antwoordmodeluitsneden en het serveren van de PR-site. De Chromium-proef op de volledig opnieuw opgebouwde examenmodule draait nog. Andere jobgroepen zijn door de opeenvolgende PR-commits deels geannuleerd en worden op de actuele head opnieuw ingepland.
- De actuele PR-head is `47525e5608eb2bb174192ff351ca64526c824750`; PR #154 is open en mergeable.
- Productie-Supabase is ongewijzigd: 15 historische migraties aanwezig; de drie featuremigraties ontbreken nog; 1 bestaande set, 78 items en 78 snapshots aanwezig; `question_snapshot` is nog NOT NULL.
- Productiepreview/apply is nog niet gestart; Environment-secret `SUPABASE_PRODUCTION_DB_URL` moet eerst door de projecteigenaar worden ingesteld en de handmatige workflow moet daarna met `mode=preview` worden gestart. Geen productie- of Pages-uitrol, geen AI-activatie en geen Worker-deployment.


### Productie-URI beperkt tot Supabase Session Pooler — 23 december 2026
- De handmatige productie-workflow accepteert nu uitsluitend de gedeelde Supabase Session Pooler voor het bevestigde project: host onder `.pooler.supabase.com`, gebruiker `postgres.xhlkjruauimxrjyvqiac` en poort `5432`.
- De beperking is bewust: GitHub-hosted runners zijn IPv4; de Session Pooler op 5432 is de daarvoor geschikte IPv4-verbinding en behoudt sessiegedrag. De Transaction Pooler op 6543 is bedoeld voor korte serverless/edgeverbindingen en wordt voor migraties geweigerd. Een directe IPv6-host wordt eveneens geweigerd.
- De URI-validatie is lokaal getest: geldige Session Pooler wordt geaccepteerd; Transaction Pooler (6543), verkeerde gebruikers-/projectref en directe DB-host worden afgewezen.
- Gebruik de Supabase Dashboard Connect-dialog en kies **Session pooler**. Neem de volledige URI over, vervang alleen het databasewachtwoord en URL-encodeer speciale tekens in dat wachtwoord. Bewaar deze uitsluitend als GitHub Environment-secret `SUPABASE_PRODUCTION_DB_URL`; nooit in chat of repository.


### CI volledig groen op actuele PR-head — 23 december 2026, 16:59 CET
- De drie controles op branch-head `288fced3818c4e86496981d10f0d82385e5c4a0c` zijn nu allemaal volledig afgerond:
  - PostgreSQL-integratie run `51373592481`: **success**.
  - Supabase Auth/PostgREST-integratie run `51373592535`: **success**.
  - Websitevalidatie run `51373592627`: alle vereiste jobs **success**, waaronder `validate`, `practice-browser`, `learner-account-browser`, `ai-source-review-browser`, `browser-practical`, `homepage-browser`, `admin-browser` en `learner-supabase-local`. Alleen optionele jobs `hosted-learner-edge-smoke`, `preview-package` en `reprocess` zijn overgeslagen.
- Hiermee is ook de laatste validatieronde na herstel van de historische migratiebestanden en de Session Pooler-URI-guard groen. Geen functionele codewijziging nodig naar aanleiding van deze CI-resultaten.
- PR #154 staat nog open en ongemerged. De productie-workflow is nog niet uitgevoerd.
- Read-only hercontrole van productie op 23 december 2026: migratiehistorie bevat nog steeds exact de 15 bestaande versies; de drie featuremigraties `20261221110000`, `20261222190000` en `20261223120000` zijn nog niet toegepast. Kolom `public.teacher_practice_set_items.question_snapshot` is nog `NOT NULL`.
- Databehoudcontrole: 1 bestaande oefenset, 78 items, 78 niet-NULL snapshots en 0 NULL-snapshots. De productiedatabase is bij deze werkzaamheden niet gewijzigd.
- Enige blokkade voor de vervolgstap is de externe productie-inrichting: de projecteigenaar moet GitHub Environment `production` voorzien van secret `SUPABASE_PRODUCTION_DB_URL` met de correcte Session Pooler-URI (poort 5432, projectgebonden gebruiker). Daarna handmatig de workflow vanaf branch `feature/practice-set-progress-reporting` uitvoeren met `mode=preview` en projectbevestiging `xhlkjruauimxrjyvqiac`. Alleen bij exact de drie verwachte migraties een afzonderlijke `mode=apply`-run starten.
- Na apply opnieuw read-only controleren: migratiehistorie, nullable `question_snapshot`, behoud van alle bestaande oefensetgegevens, nieuwe rapportage-/voortgangstabellen en RPC's, en Supabase security/performance-advisors. Pas als die controles slagen mag PR #154 worden gemerged.
- Productiepreview/apply, Pages-publicatie, AI-activatie en Worker-deployment zijn niet gestart.

### Productiemigraties toegepast — verificatieparser hersteld — 23 december 2026, 19:20 CET

- Productie-run 51404486668 (mode=apply, branch feature/practice-set-progress-reporting) heeft alle drie migraties uitgevoerd. De CLI meldt achtereenvolgens:
  - Applying migration 20261221110000_bioscope_ai_assistance.sql...
  - Applying migration 20261222190000_allow_published_practice_set_updates.sql...
  - Applying migration 20261223120000_teacher_practice_set_progress_reporting.sql...
  - Finished supabase db push.
- De Actions-run eindigde rood in de daaropvolgende verificatiestap, niet in de migratiestap. De oorzaak is vastgesteld in de workflowcode: supabase migration list toont kolommen met ASCII |, terwijl de verifier uitsluitend Unicode │ splitste. Daardoor vond de parser ten onrechte geen remote versies, hoewel de logtabel alle drie versies in zowel de Local- als Remote-kolom toont.
- Onafhankelijke read-only verificatie via de Supabase-connector bevestigt nu 18 geregistreerde migraties, waaronder alle drie nieuwe versies 20261221110000, 20261222190000 en 20261223120000.
- Productieschema gecontroleerd:
  - public.teacher_practice_set_items.question_snapshot is nu nullable (YES).
  - De vijf verwachte tabellen in bioscope_private bestaan: learner_ai_question_usage, teacher_practice_set_ai_usage, teacher_practice_set_first_attempts, teacher_practice_set_participants en teacher_practice_set_progress.
  - Alle vijf hebben RLS ingeschakeld; anon en authenticated hebben geen directe SELECT-rechten.
  - De zes verwachte publieke RPC-functies voor gedeelde oefensets/voortgang/rapportage zijn aanwezig. De gecontroleerde rapportage-/attempt-RPC's zijn niet uitvoerbaar door anon.
- Bestaande productiedata is behouden: 1 oefenset, 78 items en 78 niet-NULL snapshots. Er is geen bestaande oefenset of item verwijderd.
- Supabase security/performance issues na de migratie bevatten nog waarschuwingen voor de bestaande docent-RPC's/RLS-configuratie en uitgeschakelde leaked-password protection. Dit zijn bekende baseline-waarschuwingen; geen nieuwe kritieke bevinding is uit deze controle naar voren gekomen.
- Herstelcommit fa33691c85fc70a574184e4662052d90f67a230d wijzigt uitsluitend de geschiedenisparser: zowel ASCII-pipes als Unicode box-drawing separators worden ondersteund; alleen een geldige 14-cijferige versie uit de Remote-kolom telt mee. Een lokale test met de exacte CLI-tabel uit run 51404486668 herkent alle drie versies.
- Laat de workflow na deze codefix nog eenmaal handmatig vanaf de featurebranch draaien met mode=apply. Omdat productie nu geen pending migraties meer heeft, hoort de preview No pending repository migrations were found te melden, wordt de Apply-stap overgeslagen en moet de geschiedeniscontrole groen worden. Dit is uitsluitend een no-op-hercontrole; er horen geen nieuwe DDL-wijzigingen plaats te vinden.
- PR #154 blijft open en ongemerged totdat de gecorrigeerde verificatierun groen is en de code/teststatus op de nieuwe branch-head is gecontroleerd. De drie productiemigraties zijn echter al toegepast en onafhankelijk geverifieerd.
- Geen Pages-publicatie, AI-activatie of Cloudflare Worker-deployment uitgevoerd.
\n### Definitieve vrijgave gedeelde oefensets — 23 december 2026, 19:42 CET\n\n- PR #154 is samengevoegd naar main via squash-commit c65820e7b392d0ce85f6cace79881d8cef8373c6. De merge bevat de gedeelde oefensetflow, leerlingvoortgang, docentrapportage, handover en de gecorrigeerde productie-migratiegeschiedenisparser.\n- De drie productiemigraties zijn in run 51404486668 toegepast. De workflow-run werd uitsluitend rood door de parserfout achteraf; de Apply-stap zelf was succesvol. De parserfix is onderdeel van de merge.\n- Read-only Supabase-verificatie bevestigt 18 migraties in de productiehistorie en aanwezigheid van alle drie nieuwe versies. public.teacher_practice_set_items.question_snapshot is nullable. De bestaande set (1), items (78) en snapshots (78/78 niet-NULL) zijn behouden.\n- De vijf private tabellen bestaan, hebben RLS aan en geven geen directe SELECT-rechten aan anon of authenticated. De zes publieke RPC's bestaan. De rapportage-wrapper is SECURITY INVOKER, alleen authenticated kan deze uitvoeren; de private SECURITY DEFINER-rapportagefunctie controleert docentrol en set-eigenaarschap en gebruikt learner_code.\n- Supabase security/performance-advisors melden nog bekende baselinewaarschuwingen voor bestaande docent-RPC's/RLS-instellingen en uitgeschakelde leaked-password protection. Er zijn bij deze vrijgavecontrole geen kritieke bevindingen vastgesteld.\n- Alle vereiste CI-controles op merge-head 387323201e81e305f58f0f7404e924100b8e7d14 zijn geslaagd: PostgreSQL-integratie run 51405259193, Supabase Auth/PostgREST run 51405259211 en websitevalidatie/browserproeven run 51405259256.\n- Op main is websitevalidatie run 51409384775 volledig geslaagd. GitHub Pages build en deploy run 51409383795 zijn beide geslaagd.\n- Na de merge zijn ook de bestaande workflows Publish reviewed exams to BioScope (run 51409384691) en Examenverwerker 1.0 (run 51409384687) gestart. Bij laatste controle was de examendataset-snapshot hersteld en gevalideerd; detectie vond geen inhoudelijke datasetwijziging, waardoor de dataset-herbouwstappen zijn overgeslagen. Het renderen van antwoordmodeluitsneden en de aansluitende AI-bronbundel-/browsercontroles waren nog bezig. Examenverwerker 1.0 was bezig met de Python/JavaScript/examendiagnose. Deze runs zijn nog niet als afgerond te rapporteren.\n- De mislukte post-apply-verificatiestap hoeft niet opnieuw SQL toe te passen: de remote historie is onafhankelijk uitgelezen en gecontroleerd. De parser is nu aangepast op main. Een handmatige no-op-hercontrole met mode=apply kan desgewenst nog worden gestart via Actions; bij de huidige database hoort deze geen migraties te wijzigen en alleen de geschiedeniscontrole opnieuw groen af te ronden.\n- AI-hulp blijft uitgeschakeld. Er is geen Cloudflare Worker gedeployed en geen AI-dienst geactiveerd.\n
### Operationele gereedheid gedeelde oefensets — 23 december 2026

- De code, productiemigraties, publicatie en hoofdbranchvalidatie zijn afgerond. Pages build/deploy na de laatste handover-commit is geslaagd (run 51409877275); Examenverwerker 1.0 is eveneens geslaagd (run 51409878444). De examenpublicatieworkflow (run 51409384691) is geslaagd en heeft de gecontroleerde antwoordmodeluitsneden en AI-bronbundelreview-artifact gebouwd; de examendataset zelf was al actueel.
- Productiegegevens voor docentsets: 1 gepubliceerde oefenset; nog 0 setdeelnemers, 0 setvoortgangsrijen, 0 eerste pogingen en 0 AI-gebruikrijen. Daarmee is er nog geen gebruiksdata uit een echte gedeelde set.
- De bestaande hosted learner lifecycle uit 19 december (gedocumenteerd in docs/learner-profiles-handover.md, run 50505009093) heeft echte productie-registratie/login/verwijdering en synchronisatie tussen twee geïsoleerde browsercontexten voor de gewone leerlingvoortgang getest. Dat was nog geen complete hosted docentset-run met start_teacher_practice_set, setvoortgang, first_attempts en docentrapportage.
- De PR-tests voor gedeelde oefensets hebben de normale leerlingrenderer, vergrendelde filters, verlaten/flushen, set-scoped voortgang, eerste pogingen en AI-markering getest. De Supabase/PostgREST-integratietest gebruikt een geïsoleerde lokale Supabase-stack; de hoofdbranch-browserproef gebruikt testfixtures. Dit bewijst de codepaden, maar is geen live klasacceptatietest tegen de productie-deelcode.
- Gevonden onboarding-/schaalrisico: examenoefenen.html roept bij het openen van een gedeelde link zonder bestaande Supabase-sessie eerst signInAnonymously() aan. De gedeelde-link-RPC is al uitvoerbaar voor anon, maar bioscope_private.get_public_teacher_practice_set eist momenteel auth.uid() en dwingt daardoor een anonieme Auth-user af voordat de leerling zijn permanente profiel aanmaakt.
- Supabase Auth documenteert standaard 30 anonieme sign-ins per uur per IP, met een token bucket. In een klas die via één school-IP naar dezelfde link gaat, kan deze onnodige anonieme stap daardoor de toegang blokkeren voordat leerlingen de verplichte leerlingcode/pincode kunnen invullen. Zie https://supabase.com/docs/guides/auth/rate-limits.
- De eigen databasefunctie consume_bioscope_learner_signup_slot laat maximaal 100 nieuwe leerlingprofielen per uur per gehashte bron-IP toe. Dit is een expliciete productielimiet, niet alleen een Supabase-default. Als meer dan 100 leerlingen via hetzelfde school-IP voor het eerst een profiel moeten maken, worden volgende registraties tijdelijk geweigerd.
- Na profielcreatie gebruikt bioscope-learner-login de Supabase Auth password-token-endpoint met Sb-Forwarded-For. De gebruiker heeft in december bevestigd dat Authentication > Rate Limits > Enable IP address forwarding aanstaat; die instelling hoeft niet opnieuw te worden aangezet. Supabase documenteert standaard 150 password-/token-aanmeldingen per 5 minuten per IP en een korte burstcapaciteit van 30. Zie https://supabase.com/docs/guides/auth/rate-limits en https://supabase.com/docs/guides/auth/rate-limits/ip-forwarding. De actuele productionwaarde van rate_limit_token_refresh is via de beschikbare projectkoppeling niet uitleesbaar.
- De eigen loginbeveiliging staat los van deze globale limieten: 10 mislukte pogingen per combinatie van IP en leerlingcode per 15 minuten; na een succesvolle login wordt die teller gewist. De Edge Function geeft upstream Auth-rate-limitfouten door als tijdelijke beschikbaarheidsfout. Er is nog geen automatische clientretry/backoff voor een grote gelijktijdige loginpiek.
- Voorgestelde technische vervolgstap vóór een grote eerste klasstart: verwijder de onnodige anonieme Auth-aanmelding voor setlinks. Laat de bearer-deelcode de publieke read-only RPC afschermen en geef in die RPC alleen setmetadata en geordende vraag-ID's terug; laat het starten en alle voortgangs-/rapportagewrites uitsluitend achter het permanente leerlingprofiel. De deelcode is 20 hex-tekens (80 bits uit een UUID). Voeg hiervoor lokale Auth/PostgREST- en browsertests toe.
- Bepaal daarna op basis van de beoogde grootste klasstart of de eigen signuplimiet van 100/uur per IP moet worden verhoogd (of leerlingprofielen vooraf worden aangemaakt), en stel de Auth password-tokenlimiet passend af. Voor enkele honderden gelijktijdige leerlingen is ook retry/backoff nodig vanwege de burstlimiet. Wijzig deze abuse-limieten niet zonder een expliciete afweging van capaciteit en misbruikbescherming.
- Rapportage-inhoud is geïmplementeerd: deelname, ingevulde vragen als teller, aantal eerste beoordeelde pogingen, punten, zelfstandig meetellende punten en AI-gebruik per vraag. De antwoorden en scores van eerste pogingen zijn individueel zichtbaar. Niet-beoordeelde voortgang wordt momenteel alleen als ingevulde-aantal getoond, niet als afzonderlijke antwoorden per vraag; bepaal of de docent ook die tussentijdse voortgang per vraag moet kunnen inzien.
- De AI-gebruikskolom is technisch voorbereid en wordt gevoed via de service-role marker vanuit de AI-backend. AI-hulp is nog bewust uitgeschakeld en de Cloudflare Worker is niet uitgerold; zolang dat zo blijft, hoort de rapportage geen AI-gebruik te tonen.
- Releaseadvies: voer vóór breed klasgebruik één live acceptatietest uit met een tijdelijke leerlingcode en een oefenset die niet door echte leerlingen wordt gebruikt. Controleer openen via deelcode, profielaanmaak/login, blokkering van filters, beantwoorden/zelfscoren, verlaten/heropenen, en docentrapportage. Verwijder daarna het tijdelijke profiel via de normale deletefunctie en controleer dat participant/progress/attempt-rijen zijn opgeruimd.

### Extra controle bestaande gedeelde set — 23 december 2026

- De enige gepubliceerde productieset bevat 78 vraag-ID's. Alle 78 komen voor in de huidige gepubliceerde examendataset (1.189 vragen, versie 2026-12-22-af572c7); er ontbreekt geen ID. De set kan dus niet door verouderde vraag-ID's worden geblokkeerd.
- De rapportage toont per leerling de voortgangsteller (ingevuld / totaal), aantal eerste beoordeelde pogingen, punten en zelfstandig meetellende punten, AI-vraag-/responstellingen en laatste activiteit. Onder de leerlingdetails worden eerste pogingen met antwoord, score en AI-status per vraag getoond; AI-gebruik wordt ook per vraag getoond.
- Tussentijdse voortgang die nog niet tot een eerste beoordeelde poging heeft geleid, wordt momenteel alleen in de ingevuld-teller meegenomen; de actuele tussenantwoorden/statussen per vraag worden niet in detail aan de docent gerapporteerd. Alleen uitbreiden als de gewenste rapportage ook deze ongescoorde tussenstand per vraag moet tonen.


## Leerlingvolgorde contextfragmenten bij gefilterde opgaven — 23 december 2026

- Oorzaak gevonden in `examenoefenen.html`: bij filters of een gedeelde oefenset werden contextfragmenten die uitsluitend bij niet-zichtbare vragen horen als losse fragmenten vóór de hele vraagreeks geplaatst. Een later fragment (bijvoorbeeld bij vraag 5) kon daardoor vóór een eerder zichtbare vraag (bijvoorbeeld vraag 4) verschijnen.
- De leerlingweergave bouwt de inhoudsvolgorde nu op vanuit de volledige oorspronkelijke contextgroep. Niet-geselecteerde vragen worden weggelaten, maar de contextfragmenten blijven op hun oorspronkelijke plaats tussen de vragen staan. Fragmenten zonder vraagnummertoewijzing blijven vooraan staan.
- Bij een oefenset met ingeschakelde willekeurige volgorde blijft de bestaande shuffle-afhandeling behouden.
- Nieuwe regressietest gebruikt de echte contextgroep havo 2021-I, vragen 1–7, en controleert zowel de volledige volgorde als de gefilterde weergave met alleen vraag 4. Verwachte volgorde voor die selectie: contextfragment 1, contextfragment 2, vraag 4, contextfragment 3.
- De wijziging is via PR [#156](https://github.com/aadpors/biologie-in-ontwikkeling/pull/156) samengevoegd naar `main` op 23 december 2026. Merge-/main-commit: `3ce97345b1e077283c3258f6a2c003db05625fc6`.
- De ESM-helper is vervangen door `scripts/exam-content-sequence-utils.js`, als klassiek script geladen vóór de inline module in `examenoefenen.html`. Daarmee blijft de bestaande statische validator compatibel; de test gebruikt hetzelfde bestand via CommonJS.
- PR-validatie: de algemene sitevalidatie en de browsercontroles voor homepage, docentomgeving, gedeelde oefensets en leerlingaccounts zijn geslaagd. De lokale Supabase/Auth/RLS-test is eveneens geslaagd.
- De volledige publicatiebrowserproef (`tests/examenoefenen-browser-test.cjs`) is op de PR-commit geslaagd: alle 1.189 vragen en 176 contextgroepen werden in Chromium gecontroleerd, inclusief de nieuwe regressietest.
- GitHub Pages build en deploy zijn succesvol afgerond in run `51416947128`. De wijziging is daarmee gepubliceerd.
- De publicatievingerafdruk was ongewijzigd; de bestaande examendataset is niet opnieuw opgebouwd of aangepast. Er zijn geen database-, Supabase-, oefenset- of leerlingvoortgangsgegevens gewijzigd.
