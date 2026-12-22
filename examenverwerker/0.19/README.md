# Examenverwerker 1.0.1 — geïntegreerde release

## Release 1.0.1

De 1.0.1-update consolideert ook de gegevenssynchronisatie op `main`. Alle gesynchroniseerde bronbestanden, fragmenten, de SQLite-momentopname, leerdata en analysebestanden staan onder `examenverwerker/0.19/synced-data/`. De oude synchronisatiebranch is als archiefbranch `archief/examenverwerker-sync-2026-12-21` behouden, zodat eerder gepubliceerde bronlinks geldig blijven.

Bestaande installaties migreren de bekende oude branchinstelling automatisch naar `main`. Het token blijft in Windows Credential Manager en de lokale SQLite-database en gebruikersbestanden worden niet door de programmaupdate vervangen.

## Historische release 1.0.0

De Examenverwerker 1.0.0 is de geïntegreerde versie van de geteste 0.21.30-codebasis in de actuele BioScope-repository. De import-, review-, publicatie- en synchronisatieworkflows zijn behouden. Ook de nieuwere BioScope-oefenmodule, examendata, publicatiebestanden en beheerfunctionaliteit blijven intact. De oefendatabouwer gebruikt waar beschikbaar expliciete contextgroep-ID's uit de Examenverwerker en behoudt voor oudere exports de bestaande overlapgroepering.

De automatische updater haalt zijn programmabestanden op vanaf `main`. De gegevenssynchronisatie schrijft eveneens naar `main`, maar uitsluitend onder `examenverwerker/0.19/synced-data/`. Lokale examens en de SQLite-database worden apart beheerd; tokens blijven in Windows Credential Manager en worden nooit geüpload.

De status 1.0.0 is pas definitief na het slagen van de geïntegreerde CI-, Windows-, browser-, publicatie-, synchronisatie- en herstelcontroles.

## Historische release 0.21.30 — grote leerdataset veilig synchroniseren



## GitHub-synchronisatie van grote leerdatasets (0.21.30)

De bevestigde leerdata-export kan groter zijn dan 40 MiB. Deze export werd in de vorige versie per ongeluk rechtstreeks als één blob aan de GitHub-upload toegevoegd; de eerdere chunkfix werd daardoor voor dit specifieke pad overgeslagen. De export loopt nu via dezelfde verliesvrije chunkopslag als grote PDF's en afbeeldingen. Het manifest bewaart bestandsgrootte en SHA-256 en de herstelroute voegt de delen samen en controleert de volledige hash. Een extra uploadcontrole weigert voortaan ieder te groot bestand dat onbedoeld ongesplitst bij de Git-blobupload terechtkomt, nog vóór een netwerkverzoek. Bestaande lokale data en oudere remote manifesten blijven behouden.

# Examenverwerker 0.21.29 — robuustere GitHub-synchronisatie

## Grote bestanden veilig synchroniseren (0.21.29)

De GitHub-synchronisatie splitst bestanden groter dan 6 MiB verliesvrij op in delen van maximaal 6 MiB. Dat voorkomt dat de Base64-gecodeerde inhoud van één blobverzoek te groot wordt voor de Git Database API. Het manifest bewaart de oorspronkelijke bestandsgrootte en SHA-256-hash; bij herstel worden de delen samengevoegd en opnieuw gecontroleerd. De lokale PDF's, afbeeldingen en database worden niet aangepast. Bij een mislukte upload vermeldt de fout nu ook het betreffende bestand en de grootte, zonder inhoud of tokens te loggen.

## Stap 16: oorspronkelijke eindcontrole-interface teruggebracht (0.21.28)

## Stap 16: oorspronkelijke eindcontrole-interface teruggebracht (0.21.28)

De eindcontrole toont weer één vraag tegelijk, zoals in de oudere interface. Boven de vraag staat het overzicht met alle vraagnummers en hun status. Met Vorige, Volgende of het vraagnummeroverzicht navigeert de docent door het examen. De voortgang kan tussentijds worden opgeslagen. Per vraag blijven context, opgave, uitwerkbijlage, correctievoorschrift, antwoordopties, antwoord/beoordelingscriteria en eventuele herstelmogelijkheden bij elkaar staan. Een scoreverschil vraagt om een toelichting. Afronden kan pas nadat alle vragen zijn bezocht en de scorecontrolepunten zijn opgelost.

De Examenverwerker is de lokale werkplek voor het zorgvuldig verwerken van biologische centrale examens. Je importeert examen-PDF's, controleert vraagstarts en fragmenten, koppelt contexten, controleert vraagtypen, verwerkt correctievoorschriften en errata en voert automatische integriteits- en eindcontroles uit.

## Fragmentgrenzen en eindcontrole (0.21.27)

- Het eerste fragment van een contextgroep krijgt de volledige vraagreeks van die groep gekoppeld. Vervolgfragmenten behouden hun eigen lokale bereik.
- Vraagfragmenten worden op een veilige witte rij binnen hun bronpagina afgekapt. Ook overlappende gestitchte pagina's kunnen daardoor geen inhoud in het vorige vraagfragment laten lekken.
- Een volledig omkaderd inhoudsblok wordt op basis van de PDF-tekenlaag als context herkend, ook wanneer de tekstherkenning geen contextsignaal vindt.
- Niet-herkende tusseninhoud wordt niet stilzwijgend aan een vraagfragment vastgeplakt; deze blijft beschikbaar voor handmatige selectie.
- Stap 15 (contexten en snippets) blijft automatisch. Stap 16 (integrale eindcontrole) is weer handmatig: iedere vraag moet expliciet worden gecontroleerd en de docent rondt de stap zelf af.

**Curriculumrubricering is geen stap meer in de Examenverwerker.** De app installeert of start geen Ollama en downloadt geen lokaal AI-model. Na afronding publiceert de Examenverwerker het gecontroleerde examendossier uitsluitend naar de vaste GitHub-synchronisatiebranch. ChatGPT verzorgt daarna de inhoudelijke rubricering van alle vragen aan zowel de actuele CvTE-syllabus als het toekomstige SLO-programma en neemt de gevalideerde vragen vervolgens op in de live BioScope-oefenmodule.

## Stap 16: handmatige integrale eindcontrole (0.21.27)

Na de automatische verwerking in stap 15 worden in stap 16 per vraag de opgave, context, uitwerkbijlage, het correctievoorschrift en de antwoordvorm naast elkaar getoond. De docent vinkt iedere vraag pas af na controle. Een scoreverschil moet worden toegelicht; ontbrekende scorevergelijkingen moeten eerst in stap 14 worden hersteld. Stap 16 wordt uitsluitend via de expliciete afrondknop voltooid en kan niet meer via de oude automatische API-route worden goedgekeurd.

## Oude contextgroepen veilig publiceren (0.21.24)

Ook wanneer een eerder afgerond examen nog geen expliciete contextgroepsmetadata heeft opgeslagen, reconstrueert de publicatiestap die metadata uit de oorspronkelijke PDF-koppen. De reconstructie gebruikt dezelfde indeling als stap 3, maar wijzigt niets aan opgeslagen vraagkoppelingen, fragmentuitsneden of pixelgrenzen.

## Contextgroepen en gestitchte grenscorrecties (0.21.23)

Bij het samenstellen van de definitieve contextsnippets krijgt de eerste contextuitsnede van een groep het volledige vraagbereik van die contextgroep. Vervolgfragmenten behouden hun eigen lokale bereik. In de stap-3-inspector worden contextdelen op hun expliciete groeps-ID samengevoegd; alleen oudere dossiers zonder groeps-ID gebruiken nog de overlap van vraagnummers. De opgeslagen selecties en de pixelgrenzen op de lange examenafbeelding worden niet gewijzigd.

De CI voert tevens een privacyveilige audit uit op eerder opgeslagen, door de docent goedgekeurde grenscorrecties. Vraag- en contextgrenzen worden los van elkaar bekeken; boven- en onderranden krijgen eigen analyses. Voor vraagfragmenten wordt met name de verschuiving van de ondergrens gemeten. De audit houdt onderscheid tussen een automatische vergelijking en uitsluitend handmatig vastgelegde referenties.

## Bibliotheekfilters (0.21.22)

De examenbibliotheek filtert op de opgeslagen metadata voor niveau, jaar en tijdvak; de verkorte officiële examencode is daarvoor niet langer de primaire bron. Bevestigde metadata gaat voor, gevolgd door expliciet opgeslagen conceptmetadata. Bij een nog niet bevestigde import worden documentmetadata-suggesties gebruikt wanneer die voor de PDF's overeenstemmen. Compacte oudere titels zoals `vw-1018-a-26-2` en `ha-1025-a-25-1` worden daarnaast herkend als terugval. Zo blijven ook zoeken en de filters voor publicatiestatus bruikbaar voor oudere dossiers.

## Automatische antwoordkoppeling en vervolgcontroles (0.21.21)

De antwoordvorm wordt rechtstreeks overgenomen uit het gecontroleerde vraagtype in stap 5. Er is geen aparte stap meer waarin OCR-antwoorden moeten worden gelezen of goedgekeurd. De CV-maximumscore blijft wel automatisch uit het goedgekeurde fragment uitleesbaar; lokale OCR wordt alleen op dat fragment ingezet als de PDF-tekstlaag geen score oplevert. De vergelijking met de maximumscore uit de opgave blijft zichtbaar in stap 14. Alleen een daadwerkelijke afwijking vraagt daar om een toelichting.

De context-/snippetverwerking en integrale eindcontrole verlopen daarna automatisch. Een eventuele scoretoelichting uit stap 14 wordt hergebruikt; je hoeft die niet opnieuw in te vullen. De definitieve contextgroepen gebruiken de expliciete contextgroep-ID uit stap 3, zodat overlappende vraagnummers twee aparte contextgroepen niet meer onbedoeld samenvoegen.

Contextkoppen worden ook herkend wanneer ze niet vet of groter zijn opgemaakt, maar als korte, afzonderlijke regel boven de contexttekst staan. Algemene paginakoppen worden niet als nieuwe contexttitel gebruikt. De knop **Eerste pagina bekijken** scrollt na het openen automatisch naar de preview.

## Nummerbereik bij gesloten vragen (0.21.20)

Expliciete opsommingen van antwoordonderdelen worden nu ook herkend wanneer ze op één regel staan, bijvoorbeeld “Schrijf de nummers 1, 2 en 3 onder elkaar”. Alleen expliciet benoemde, aaneengesloten nummerreeksen worden automatisch als bereik ingevuld. Andere getallen in de vraagtekst worden niet als antwoordnummers geïnterpreteerd. De bestaande automatische en handmatige controle blijft beschikbaar.

## Contextgroepmetadata opslaan (0.21.19)

Bij het opslaan van contextfragmenten worden zowel de lokale fragment-vraagkoppeling als het gezamenlijke contextgroepbereik bewaard. De API valideert en behoudt de expliciete contextgroep-ID en het groepsbereik, zodat die informatie niet verloren gaat bij opslaan, heropenen of synchroniseren.

## Contextfragmenten en vraagkoppeling (0.21.18)

Binnen één contextgroep kunnen meerdere afzonderlijke contextfragmenten staan. Elk fragment krijgt voortaan zijn eigen vraagbereik: de vragen die direct na het fragment beginnen tot het volgende contextfragment. De contextgroep bewaart daarnaast het gezamenlijke bereik zodat de vragen in de groep blijven. Hierdoor wordt een contextfragment niet meer automatisch aan alle vragen van de groep gekoppeld.

## Diagnostiek per examen (0.21.17)

Bij iedere muterende API-actie in een examenwerkruimte legt de app automatisch een diagnostisch event vast. Ook mislukte opslagpogingen worden geregistreerd, waaronder HTTP-conflicten die een review blokkeren. Per examen staan de bestanden in `diagnostics/events.json` (maximaal 500 recente events) en `diagnostics/diagnostics.json` (compacte samenvatting met de workflowstatus op het moment van de laatste gebeurtenis). De bestaande GitHub-synchronisatie neemt deze JSON-bestanden mee in dezelfde examensnapshot.

De log bevat alleen tijd, appversie, workflowroute, HTTP-status en duur. PDF-tekst, antwoorden, request-body's, tokens en absolute lokale paden worden niet opgenomen. De logfunctie is niet kritisch voor de workflow: als logging of synchronisatie faalt, blijft de lokale examenbewerking behouden.

## Herstel contextafbeeldingen en synchronisatie

Versie 0.21.9 accepteert bij contextafbeeldingen dezelfde examen-ID-lengte als bij vraagfragmentafbeeldingen (12–32 hextekens). Ontbrekende handmatig geselecteerde contextuitsneden kunnen veilig opnieuw worden opgebouwd uit de opgeslagen selecties, maar alleen wanneer de bron-PDF ongewijzigd is en de opgeslagen grenzen bij de huidige lange examenafbeelding horen. Nieuwe, nog niet remote geregistreerde contextuitsneden worden bij herstel niet langer ten onrechte als bronconflict aangemerkt; andere afwijkende bron- en fragmentbestanden blijven beschermd.

De Examenverwerker blijft de bron voor de oorspronkelijke examenbestanden, vraag- en contextfragmenten, antwoorden, correctievoorschriften, errata, docentcorrecties en publicatiestatus. Deze brongegevens worden niet door de rubriceringstaak aangepast.

## Verwerkings- en publicatieroute

1. **Verwerken in Examenverwerker.** Importeer de opgaven en bijbehorende documenten. Doorloop de bestaande controles voor metadata, vraagstarts, vraagfragmenten, contexten, vraagtypen, antwoorden, correctievoorschriften, errata en relaties.
2. **Integrale eindcontrole.** Controleer of alle vragen en contextgroepen volledig en correct zijn verwerkt. De eindcontrole blijft verplicht.
3. **Publiceren naar GitHub.** De publicatieactie synchroniseert het gecontroleerde dossier naar `main`, onder `examenverwerker/0.19/synced-data/`. Dit is de bronpublicatie; de live oefenmodule wordt pas bijgewerkt na de afzonderlijke rubricerings-, dataset- en publicatiecontroles.
4. **Curriculumrubricering door ChatGPT.** De dagelijkse taak leest uitsluitend dossiers die in Examenverwerker expliciet zijn gepubliceerd. Per vraag worden de inhoud, context, opties en CV-criteria beoordeeld aan de actuele CvTE-syllabus biologie 2027 versie 2 en het SLO-conceptexamenprogramma biologie versie 2 (31 maart 2026).
5. **Opname in de live oefenmodule.** Na inhoudelijke en taxonomische validatie wordt de examendataset opgebouwd. De bestaande GitHub-publicatieworkflow valideert de dataset, contextgroepen, afbeeldingen en browserinteractie en publiceert een geslaagde versie naar `main` en de live BioScope-oefenmodule.

De ChatGPT-taak werkt ook de reeds gepubliceerde examens stapsgewijs bij naar de nieuwe dubbele rubriceringsstandaard. Een examen wordt niet gepubliceerd wanneer vragen ontbreken, koppelingen ongeldig zijn of verplichte technische controles falen. De lokale Examenverwerker-database, bron-PDF's en docentbeoordelingen blijven buiten deze rubricerings- en publicatiestap.

## Eerste installatie op Windows

1. Download het portable artifact `examenverwerker-<versie>-portable` uit de meest recente geslaagde workflowrun **Examenverwerker 0.21** (branch `bouw/examenverwerker-0.21-erratum-score`).
2. Pak het ZIP-bestand uit in een vaste programmamap, bijvoorbeeld `C:\Examenverwerker`.
3. Dubbelklik op `start.bat`. De starter installeert zo nodig Python 3.12 en de Python-pakketten in een lokale virtuele omgeving en start daarna de webapp. **Ollama, Qwen3 8B en een AI-API-sleutel zijn niet nodig.**
4. Open in de examenbibliotheek **GitHub-synchronisatie**. Repository en synchronisatiebranch zijn vast ingesteld. Het token wordt uit Windows Credential Manager opgehaald; alleen als daar geen bruikbaar token staat, vraagt de app om invoer.
5. Kies **Verbinding testen en opslaan**. De app controleert en herstelt eerst de bestaande remote momentopname. Pas daarna kan synchronisatie plaatsvinden.
6. Wacht tot de synchronisatiestatus aangeeft dat herstel en synchronisatie zijn afgerond. Controleer het aantal examens en documenten voordat je deze installatie als hoofdinstallatie gebruikt.

De lokale SQLite-database en examenbestanden staan in de gedeelde map `data` naast de versie-map. Deze map wordt niet in het downloadpakket opgenomen en hoort niet handmatig tussen computers te worden gekopieerd. Iedere computer heeft een eigen lokaal token in Windows Credential Manager; de inhoudelijke gegevens lopen via de synchronisatiebranch.

**Veilige eerste test:** laat de bestaande installatie en de bestaande lokale gegevensmap onaangeroerd. Synchroniseer daarin eerst alle lokale wijzigingen naar GitHub en sluit de applicatie. Test daarna in een afzonderlijke programmamap, zodat ook de lokale SQLite-database gescheiden blijft. Controleer of alle examens, bron-PDF's en voortgang uit de remote momentopname zijn hersteld. Verwijder of overschrijf de oude installatie pas nadat die controle is geslaagd. Start nooit twee versies tegelijk wanneer zij dezelfde map `data` delen.

## Errata bij examenopgaven

Een erratum bij de opgaven kan bij de overige PDF's van een nieuw examen worden geüpload. Het officiële suffix `-o-E` (bijvoorbeeld `VW-1018-a-19-1-o-E.pdf`) wordt als documenttype **Erratum** herkend en bij hetzelfde examen gegroepeerd; het wordt niet als tweede opgavenbestand verwerkt. Een aanvulling op het correctievoorschrift met suffix `-c-A2` (bijvoorbeeld `HA-1018-a-19-1-c-A2.pdf`) blijft daarentegen een **CV-aanvulling** en doorloopt de bestaande fragmentselectie en review.

Na de selectie en controle van de vraag- en contextfragmenten leest de applicatie de tekstlaag van het erratum. Herkenbare instructies, zoals een vraag die moet worden overgeslagen of doorgestreept, worden met de bijbehorende bronpassage voorgesteld. De docent bevestigt welke bestaande vragen vervallen. Als geen eenduidige instructie kan worden herkend, wordt niets automatisch uitgesloten en kan de selectie handmatig worden gecontroleerd.

De oorspronkelijke erratum-PDF en de vraagfragmenten blijven ongewijzigd. De bevestigde uitsluitingen worden met de hash van het bronbestand in de workflow opgeslagen. De publicatiebouwer laat die vragen weg uit de oefenmodule en past ook de bijbehorende contextgroepen aan. De vraag blijft wel in de oorspronkelijke bron- en verwerkingsadministratie beschikbaar.

## Meerkeuzevragen in stap 4

Bij een meerkeuzevraag wordt alleen de laatste antwoordletter vastgelegd, bijvoorbeeld **D** voor A–D. De applicatie vraagt niet om de antwoordtekst of losse inhoud van de opties; die blijft zichtbaar in de originele vraagafbeelding. Gesloten classificatievragen behouden hun afzonderlijke tekstuele antwoordcategorieën.

## Incrementele analyse

Versie **0.19.41** behoudt de volledige leerdataset en de totale analyse over alle bevestigde examens, maar hergebruikt de dure visuele grensberekeningen van ongewijzigde documenten uit het vorige volledige analysepakket. Per document vergelijkt de applicatie de bron-PDF, de gestitchte afbeelding, stitchmetadata, opgeslagen docentgrenzen en relevante feedback. Alleen een nieuw of gewijzigd onderdeel wordt opnieuw verwerkt. De cache staat in het analysepakket zelf; er worden geen kunstmatige feedbackrecords aan de leerdataset toegevoegd. Wanneer het vorige analysepakket ontbreekt of de invoerhandtekening niet overeenkomt, wordt de betreffende berekening volledig opnieuw uitgevoerd.

De interface vermeldt hoeveel afbeeldingen zijn hergebruikt en hoeveel opnieuw zijn berekend. De totaalanalyse blijft alle actuele feedback en examendekking meenemen: oudere examens verdwijnen dus niet uit het leerbewijs.

De GitHub-synchronisatie maakt daarnaast nog steeds een volledige vergelijking van de lokale momentopname met de laatst bevestigde hashes, maar uploadt uitsluitend gewijzigde bestanden. Ongewijzigde examen-PDF's en fragmentbestanden worden niet opnieuw geüpload.

## Automatisch openen en afsluiten

De controle van de GitHub-dataset wordt niet meer uitgevoerd voordat de webserver start. De lokale interface is daardoor direct bereikbaar, ook als GitHub tijdelijk traag of onbereikbaar is. De herstelcontrole loopt op de achtergrond. Automatische synchronisatie blijft geblokkeerd totdat de remote basis veilig is gecontroleerd en zo nodig hersteld; een lege installatie kan dus niet vóór herstel de bestaande dataset overschrijven.

Versie **0.19.41** opent de browser pas nadat Uvicorn volledig gereed is. De server registreert elk geopend Examenverwerker-tabblad afzonderlijk. Na het sluiten van het laatste tabblad sluit de server na een herstelperiode van 15 seconden; het consolevenster sluit daarna vanzelf. Bij een browsercrash wordt een verdwenen tabblad via heartbeats na maximaal vijf minuten herkend. Meerdere geopende tabs houden de server actief. Een pagina vernieuwen binnen de herstelperiode beëindigt de server niet. Ctrl+C blijft beschikbaar als noodstop.

## Normale Windows-update

Versie **0.19.41** herkent genummerde classificatievragen met drie of meer antwoordcategorieën. Dit omvat onder meer volumes die groter, kleiner of gelijk gebleven zijn en samengestelde labels zoals molecuul-, cel-, orgaan- of organisme-niveau. Als de PDF-tekstlaag zulke categorieën (bijvoorbeeld vetgedrukte tekst) niet volledig bevat, probeert de verwerker aanvullende lokale OCR. Dezelfde herkenning wordt gebruikt wanneer de docent het vraagtype handmatig op 'gesloten' zet. Alle voorstellen blijven controleerbaar en de docentbeslissing blijft leidend.

Versie 0.19.34 verbetert stap 3 (vraagfragmenten opgaven). De normalisatie gebruikt absolute coördinaten van de volledige lange afbeelding en de bronpagina van elke vraagstart. Wanneer een afzonderlijk contextvoorstel op de volgende bronpagina aantoonbaar binnen de automatische uitsnede van de vorige vraag valt, wordt de ondergrens verplaatst naar de laatste volledig witte pixelrij vóór dat contextblok. Een eventuele voortzetting van de vraag vóór het contextblok blijft behouden. Zonder afzonderlijk contextbewijs wordt een vraag niet alleen vanwege een paginawissel afgekapt; echte meerpagina-vragen blijven mogelijk. Vraag- en contextfragmenten overlappen niet.

De normale portable programmaupdate wordt na de geslaagde GitHub Actions-controle aangeboden als artifact **examenverwerker-<versie>-portable**. Dit is geen wegwerp-testbibliotheek: het pakket bevat de programmabestanden en `start.bat`, maar geen examens, gesynchroniseerde leerdata, lokale database of persoonlijke synchronisatie-instellingen.

Sluit de Examenverwerker voordat je de update uitpakt. Pak de inhoud uit in de bestaande programmamap en overschrijf de programmabestanden. Laat bestaande data- en synchronisatiebestanden ongemoeid. Start daarna zoals gebruikelijk met `start.bat`; de bestaande examenbibliotheek blijft buiten het updatepakket.

Versie 0.19.34 herkent `wel / niet`, `wel/niet` en `wel of niet` als gesloten antwoordvorm zonder daarvan kunstmatige antwoordopties A en B te maken. De vraag blijft gesloten en het label `wel / niet` blijft zichtbaar. Expliciete antwoordopties blijven behouden; de correctie verandert bijvoorbeeld niets aan de zes A–F-combinaties bij HAVO 2024 tijdvak 2 vraag 26.

Versie 0.19.34 herkent daarnaast genummerde classificatievragen waarin kenmerken bij een van twee categorieën moeten worden ingedeeld, ook wanneer beide categorieën hetzelfde zelfstandig naamwoord delen (zoals geslachtelijke en ongeslachtelijke voortplanting). De twee categorieën worden als gesloten antwoordvorm voorgesteld; beschrijvende uitlegvragen over dezelfde begrippen blijven open.

De vraaganalyse herkent nu ook gestapelde breukopties wanneer teller en noemer door PDF-extractie op aparte regels terechtkomen. Bij expliciete vragen als 'Welke afbeelding ...?' kan de applicatie bovendien mogelijke afbeeldingsopties automatisch uitsnijden en als voorstel tonen. De volgorde en inhoud blijven ter controle aan de docent; deze herkenning keurt niets automatisch goed.

De analyseactie heet nu **Analyseer en synchroniseer automatisch**. Bij een ingestelde GitHub-verbinding wordt het analysepakket automatisch gesynchroniseerd. Wanneer al een upload loopt, wordt het nieuwe pakket voor de eerstvolgende synchronisatieronde ingepland. De interface onderscheidt expliciet een gestarte synchronisatie, een ingeplande vervolgronde en een synchronisatie die niet kon worden gestart.

## 0.19.31 — combinatietabellen bij gesloten antwoordvormen behouden
- Bewaar expliciet herkende A-F-antwoordopties wanneer de vraagtekst ook een gesloten antwoordpaar bevat, zoals "aangeboren / verworven". Het antwoordpaar blijft als gesloten antwoordvorm beschikbaar, maar vervangt geen bestaande tabelkeuzes.



Versie 0.19.30 weegt geleerde correcties op fragmentgrenzen gelijk per onafhankelijk examen. Binnen ieder examen worden eerst de grensoffsets samengevat; pas daarna worden de examens onderling vergeleken. Zo kan een examen met veel vragen het geleerde pixelpatroon niet domineren. Dit geldt voor documentbrede profielen, legacy-lay-outs en exacte/kernachtige visuele grensfamilies. Handmatige eindresultaten zonder betrouwbare automatische nulmeting leveren uitsluitend visuele referenties op, geen verzonnen pixeloffsets.

Versie 0.19.29 bewaart gesloten antwoordvormen consequent van automatische herkenning tot en met de review en het opnieuw openen van een examen. Bij handmatige keuze voor 'gesloten' wordt het concrete label opnieuw herkend, zo nodig met lokale OCR. De leerexport registreert alleen of een label aanwezig of gewijzigd was; de antwoordvormtekst zelf wordt niet geëxporteerd.

De leerdiagnostiek negeert daarnaast lege standaardopties die alleen achteraf het label tekst kregen. Alleen een aantoonbare wijziging in optie-inhoud, optieaantal of afbeeldingsgebruik telt mee als inhoudelijk correctiesignaal.

Versie 0.19.28 verbetert de selectie van visuele grensreferenties. Een bestaande grens die slechts net op een vergelijkbare referentiefamilie lijkt, wordt niet langer gelijk behandeld aan een veel sterkere lokale overeenkomst. Een nieuwe grens wordt alleen verplaatst wanneer een nabije witte regel op dezelfde bronpagina binnen 40 pixels aantoonbaar beter overeenkomt (minimaal 0,06 scoreverschil). Exacte en kernfamilies behouden voorrang. Opgeslagen docentselecties, bronbestanden en automatische goedkeuring blijven onaangeroerd.

Versie 0.19.27 herstelt historische grenscorrecties wanneer de bron-PDF-hash en de opgeslagen hash van de lange afbeelding aantoonbaar overeenkomen en de opgeslagen offsets de handmatige eindgrenzen exact reconstrueren. Bij opgaven blokkeren handmatig toegevoegde contextgroepen geen volledig beschikbare vraaggrenzen; niet-gematchte contextgroepen blijven als handmatige visuele referenties beschikbaar.

Versie 0.19.25 neemt alle bestaande, goedgekeurde fragmentreviews mee in de leerregistratie. Bij een aantoonbaar passende automatische nulmeting worden automatische en handmatige grenzen vergeleken. Ontbreekt die nulmeting of dekt zij de huidige eindselecties niet volledig, dan worden uitsluitend de handmatige eindgrenzen als visuele referentie vastgelegd. Dit geldt voor opgaven, uitwerkbijlagen, correctievoorschriften en aanvullingen. Verouderde pixelcoördinaten worden overgeslagen. De backfill is herhaalbaar en verandert geen opgeslagen docentselecties.

Versie 0.19.24 voorkomt dat gelijktijdige verzoeken dezelfde vraagfragmentbestanden tegelijk opruimen en opnieuw genereren. De generatie is per examenmap geserialiseerd; een PNG die al verdwenen is tijdens de opruimronde veroorzaakt geen HTTP 500 meer.


Versie 0.19.23 herstelde een fout in de automatische updater: de map `templates/` werd niet bijgewerkt, waardoor de lokale interface achter kon blijven op de ontwikkelbranch. De updater neemt HTML-templates nu mee en een regressietest bewaakt dit.

Versie 0.19.22 herstelt de koppeling met de gesynchroniseerde historische leerdata. Een automatische nulmeting wordt alleen gebruikt als de bewaarde correctie-offsets de huidige handmatige eindgrenzen exact reconstrueren. Bij ontbrekende of niet-verifieerbare automatische grenzen wordt niet achteraf met de huidige detector gereconstrueerd; alleen de handmatige eindgrenzen blijven als visuele referentie beschikbaar.\n\nVersie 0.19.21 verbetert het leren van fragmentgrenzen per exacte gestitchte afbeelding. Automatische en definitieve handmatige grenzen worden alleen vergeleken wanneer de afbeeldingshash overeenkomt. De visuele beoordeling gebruikt witregels, kaders, lijnen, koppen/titels, herhaalde headers/footers en de lokale beeldstructuur. Bij een gewijzigde afbeelding zonder passende automatische nulmeting worden alleen de handmatige eindgrenzen als visuele referentie gebruikt; er worden geen offsets afgeleid. De docent behoudt altijd de controle over elke grens.

Versie 0.19.20 herstelt Windows-padnormalisatie in de SQLite-export: bestaande documentpaden met Windows-scheidingstekens worden veilig omgezet naar overdraagbare relatieve paden. Nieuwe imports slaan direct platformonafhankelijke paden op. De gegevensoverdracht blijft geschikt voor opeenvolgend werken op meerdere computers. De app maakt een consistente SQLite-momentopname, synchroniseert ook onafgeronde imports, hervat uploads na netwerkstoringen en herstelt gegevens op een tweede computer. Grote bestanden worden gecontroleerd in chunks overgedragen; conflicten blokkeren automatische overschrijving. De handmatige analyseactie vergelijkt automatische voorstellen met docentbeslissingen op veldniveau en maakt een privacybewust analysepakket. De automatische updater bewaart vijf rollbacksets en ondersteunt expliciet terugzetten en hervatten. Versie 0.19.16 herkent de samengestelde bestandsnaamsuffixen `-c-a` en `-c-a1_0` als aanvulling op het correctievoorschrift. De leerdata-export gebruikt de door de docent bevestigde documenttoewijzing als leidend en bewaart afwijkende automatische suggesties afzonderlijk voor diagnostiek. Ontbrekende maximumscorevergelijkingen worden zichtbaar gemaakt en blokkeren de integriteits- en eindcontrole totdat scores opnieuw zijn gecontroleerd. De eerder ontwikkelde leerprofielen blijven intact: per examen, taak en bron-PDF telt alleen de laatst opgeslagen beoordeling mee. De append-only feedbackhistorie blijft bewaard. De detectoren blijven hulpmiddelen voor rangschikking en voorstellen; de docent blijft beslisser.

## Recente ontwikkelstappen

- **0.19.25:** backfill van bestaande fragmentreviews naar de leerlaag. Alle geldige automatische nulmetingen worden alleen gebruikt als hun afbeeldingshash en volledige vraag-/contextdekking kloppen. Zonder betrouwbare nulmeting worden alleen visuele kenmerken van de huidige handmatige eindgrenzen geregistreerd. De werking is idempotent en overschrijft of verplaatst nooit handmatige fragmentselecties.

- **0.19.21:** grensleren per exacte gestitchte afbeelding. De laatste automatische grensvoorstellen worden alleen vergeleken met de definitieve docentgrenzen als beide bij dezelfde afbeeldingshash horen. De vergelijking gebruikt visuele kenmerken rond boven- en onderranden: volledig witte scheidingsregels, kaders, horizontale lijnen, koppen/titels, herhaalde headers/footers, paginavorm en lokale beelddichtheid. Bij een vernieuwde afbeelding zonder passende automatische nulmeting worden uitsluitend de handmatige eindgrenzen als positieve visuele referentie opgeslagen; er worden dan geen offsets verzonnen of detectorgrenzen achteraf gereconstrueerd. Handmatige referenties kunnen nieuwe voorstellen alleen lokaal, op dezelfde bronpagina en op een passende witte regel helpen plaatsen. Ze activeren nooit de numerieke offsetleerlaag en keuren geen grens automatisch goed.

- **0.19.20:** leerfeedback wordt per examen, stap en bronbestand ontdubbeld, zodat herhaalde autosaves niet als onafhankelijke voorbeelden meetellen. Bevestigde metadata, antwoordcontroles, contextbereiken, CV-aanvullingskeuzes en fragmentgrenzen van uitwerkbijlage/CV worden inhoudsvrij geregistreerd. Sterk onderbouwde vraagstartpatronen geven een niet-bindende reviewwaarschuwing; automatische acceptatie blijft uit. Oude antwoordoptieteksten worden bij de leerdataset-export verwijderd; alleen de indicator dat de docent de tekst heeft gewijzigd blijft behouden.

- **0.19.19:** Windows-documentpaden worden vóór portable SQLite-validatie naar POSIX-scheidingstekens genormaliseerd; nieuwe imports slaan direct platformonafhankelijke relatieve paden op. De regressietest controleert expliciet dat een Windows-pad wordt hersteld zonder de actieve database te wijzigen.

- **0.19.18:** de handmatige analyseactie maakt ook visuele overlays van alle aanwezige lange examenafbeeldingen. Opgeslagen fragmentgrenzen worden per pagina gemarkeerd, verouderde coördinaten vallen op en overlays worden samen met de drie nieuwste analysepakketten gesynchroniseerd. De analyse wijzigt geen docentbeslissingen of detectoren.

- **Synchronisatie:** uitsluitend naar de repositorybranch `main`, onder `examenverwerker/0.19/synced-data/`. Alle imports en workflowgegevens worden in een portable databaseback-up opgenomen. Bronbestanden, fragmenten, leerdata en analysepakketten worden samen met het manifest gecontroleerd gesynchroniseerd; de databaseback-up wordt pas als afgerond snapshot vastgelegd nadat alle gegevensbestanden zijn bevestigd.

- **0.19.17:** portable SQLite-back-up en herstel tussen computers; synchronisatie van onafgeronde imports; automatische retries en conflictbeveiliging; gehashte chunks voor grote bestanden; handmatige workflowanalyse; vijf rollbacksets met PowerShell-bediening.
- **0.19.16:** herkenning van `-c-a` en genummerde aanvullingen zoals `-c-a1_0`; bevestigde documenttypen leidend in de leerdata-export; ontbrekende maximumscorevergelijkingen blokkeren de eindcontrole.
- **0.19.14:** batchgewijze, hervatbare GitHub-synchronisatie met zichtbare voortgang.
- **0.19.13:** automatische GitHub-synchronisatie van bron-PDF's, stitched afbeeldingen, snippets en gecontroleerde leerdata; bronregister per examen; token uitsluitend in Windows Credential Manager; handmatige leerdata-exportknop verwijderd.
- **0.19.12:** leerprofielen tellen alleen de laatste review per examen/taak/bron-PDF, vereisen spreiding over onafhankelijke examens, en de export bewaart feedbackrevisies en normaliseert documentmetadata.
- **0.19.11:** volledige examenleerexport met afgeronde workflowstappen, bronbestandskoppeling en afzonderlijke markering van onbewerkte holdout-examens.

## Recente ontwikkelstappen

- **0.19.10:** pseudonieme, deterministische leerdata-export met examen- en recordidentiteit en bronhash.

- **0.19.9:** correcte telling van onafhankelijke examens, privacyveilige regressiecasussen en layoutfamilies in het leerbankdashboard.
- **0.19.8:** inventarisatie van onafhankelijke examens en spreiding van feedback per verwerkingstaak.
- **0.19.7:** groepering van feedback op discrete layoutkenmerken en controle van exam-level train/validation/test-partitionering.
- **0.19.6:** afzonderlijke, geteste diagnostiek-helper voor terugkerende correctievelden.
- **0.19.5–0.19.3:** leerbankdashboard, diagnostische API, feedbackoverzicht en JSON-export.
- **0.19.2:** contextfragmenten op pagina's zonder vraagstart en stabielere bediening van fragmentgrenzen.
- **0.19.1:** verbeteringen aan grensbediening, meerregelige antwoordopties en gesloten antwoordvormen.

De 0.19-applicatie is een zelfstandige voortzetting van de geïntegreerde examenverwerker. Historische versies blijven ongewijzigd. De bestaande gedeelde examendatabase en bron-PDF's worden behouden.

## Automatische GitHub-synchronisatie

De examenverwerker blijft lokaal draaien en gebruikt de lokale SQLite-database als primaire opslag. Na een import, metadatawijziging, review-autosave, heropening, verwijdering, afronding of publicatie start automatisch een achtergrondtaak. De browser bundelt snelle invoerwijzigingen; de synchronisatie voert tijdens een lopende upload hoogstens één vervolgronde uit.

### Eenmalig instellen

1. Gebruik een repository waartoe de app schrijfrechten heeft. In deze installatie is de toegestane repository `aadpors/biologie-in-ontwikkeling` en de synchronisatiebranch `main`. De gesynchroniseerde examenbestanden en databaseback-up zijn in deze publieke repository voor iedereen zichtbaar.
2. Maak een fine-grained Personal Access Token aan met toegang tot uitsluitend deze repository en de Contents-rechten Read and write.
3. Open de examenbibliotheek. De app gebruikt automatisch repository `aadpors/biologie-in-ontwikkeling` en branch `main`.
4. Als Windows Credential Manager al een token voor deze repository bevat, gebruikt de app dat automatisch. Zo niet, voer een fine-grained token in met Contents Read and write en kies Verbinding testen en opslaan. Het token wordt daarna veilig in Windows Credential Manager bewaard.
5. Als de repository privé is, moet deze ook toegankelijk zijn gemaakt voor de GitHub-koppeling in ChatGPT. Het lokale token geeft alleen de lokale examenverwerker toegang; het geeft ChatGPT niet automatisch leesrechten.

Het token wordt uitsluitend opgeslagen in Windows Credential Manager via de keyring-bibliotheek. Het token wordt niet in SQLite, configuratiebestanden, logbestanden of GitHub opgeslagen. De configuratie bevat alleen de repositorynaam en branch. In de huidige portable versie zijn deze waarden standaard in de code vastgelegd; de gebruiker hoeft ze niet meer in te vullen.

### Een tweede computer koppelen

1. Installeer/start dezelfde Examenverwerker-versie op de tweede Windows-computer.
2. Maak op die computer een eigen fine-grained token met dezelfde repository- en Contents-rechten. Tokens en instellingen worden bewust niet gedeeld.
3. Open de synchronisatie-instellingen en sla dezelfde repository en vaste branch op. De app controleert direct de remote database voordat een upload wordt gestart.
4. Wacht tot de status aangeeft dat het remote herstel is afgerond en de synchronisatie actueel is. Voer vóór dat moment geen nieuwe import of bewerking uit.
5. Als de verbinding tijdens het instellen wegvalt, blijft upload geblokkeerd en probeert de achtergrondtaak het remote herstel automatisch opnieuw.

Bij de eerste koppeling van een repository die nog geen SQLite-momentopname bevat, moet de oorspronkelijke computer eerst één keer synchroniseren. Een lege tweede computer wordt bij een legacy-back-up bewust geblokkeerd om te voorkomen dat een lege database de bestaande voortgang vervangt.

### Wat wordt gesynchroniseerd?

- De originele PDF-bestanden uit de map sources.
- De stitched afbeeldingen uit de documentverwerking.
- De definitieve context-, vraag-, uitwerkbijlage- en correctievoorschriftsnippets.
- De JSON-bestanden met fragmentgrenzen, documentmetadata en workflow-evidence.
- De gecontroleerde leerdata in learning/examenverwerker-leerdataset.json.
- Een centraal bronnenregister en een afzonderlijke bronvermelding per examen.
- Een gecomprimeerde, consistente SQLite-momentopname met imports, metadata, concepten, reviewcorrecties, workflowvoortgang, publicaties en leerfeedback. Ook nog niet bevestigde imports worden meegenomen.

De bronvermelding wordt samengesteld uit het auteursveld van de PDF en vermeldingen op de eerste drie pagina's. Als CvTE of Cito wordt genoemd, wordt dat als instantie-vermelding opgenomen. De applicatie beweert niet dat die instantie daarmee automatisch de juridische auteur is. Wanneer een expliciete auteur ontbreekt, wordt dat zichtbaar als controlepunt geregistreerd.

Het actieve SQLite-bestand wordt nooit rechtstreeks gekopieerd. De overdracht gebruikt de SQLite-backup-API en een genormaliseerde momentopname: computergebonden examen-ID's worden vervangen door stabiele sleutels op basis van bronhashes en interne rij-ID's worden opnieuw genummerd. Relatieve documentpaden worden naar die stabiele sleutels omgezet. Tokens, synchronisatieconfiguratie, absolute lokale bestandspaden en apparaatinstellingen blijven lokaal. De originele bron-PDF's blijven ongewijzigd.

De synchronisatie gebruikt inhoudshashes en uploadt alleen gewijzigde gegevens. Grote bestanden worden verliesvrij in delen opgeslagen; na controle worden ze op een andere computer weer samengevoegd. Elke geslaagde batch krijgt een checkpoint, zodat na een netwerkstoring reeds afgeronde batches worden overgeslagen. Bij een tijdelijke netwerkfout probeert de achtergrondtaak automatisch opnieuw: na 30, 60, 120, 240 en 480 seconden, daarna maximaal elke 15 minuten. Als de eerste herstelcontrole bij het opstarten offline is, blijft upload geblokkeerd en probeert de achtergrondtaak eerst de remote database en bestanden opnieuw op te halen. Pas na een geslaagde herstelcontrole mag een upload starten. Sluit de app tijdens een storing, dan wordt de herstelcontrole bij de volgende start opnieuw uitgevoerd. De interface toont voortgang, wachttijd en eventuele herstelblokkades. Een bestand dat lokaal wordt verwijderd, wordt niet automatisch uit de GitHub-historie verwijderd.

Bij het starten controleert de app de remote momentopname vóórdat de lokale database wordt geopend. Een lege tweede computer kan daardoor de database en bijbehorende examenbestanden ophalen. Als GitHub alleen nog een oudere bestandsback-up zonder SQLite-momentopname bevat, mag een lege tweede computer die niet vervangen: de oorspronkelijke computer moet eerst één keer starten en de eerste volledige databaseback-up publiceren. Lokale wijzigingen worden automatisch geüpload wanneer de remote basis sinds de laatste bevestigde synchronisatie ongewijzigd is. Remote wijzigingen worden alleen lokaal hersteld wanneer de lokale database en bijbehorende bestanden aantoonbaar niet zijn gewijzigd. Als beide computers wijzigingen hebben of de vergelijkingsbasis ontbreekt, blokkeert de app verdere uploads en overschrijft zij niets. De blokkade wordt zichtbaar getoond; de lokale app blijft beschikbaar.

GitHub hanteert een limiet per blob. Bestanden boven 45 MB, inclusief grote PDF's en de SQLite-momentopname, worden daarom in verliesvrije delen van maximaal 40 MB opgeslagen. De herstelprocedure controleert de hash van ieder deel én van het samengestelde bestand voordat het bestand wordt geïnstalleerd.

De afzonderlijke knop voor een volledige leerdata-export is verwijderd; de synchronisatie verzorgt die overdracht automatisch. De nieuwe handmatige analyseactie is daarvan gescheiden en maakt alleen een privacybewust analysepakket voor menselijke beoordeling.

## Zelflerende detectie

De applicatie bewaart expliciet gecontroleerde docentbeslissingen als leervoorbeelden. Voor vraagstarts worden kenmerken zoals kandidaatvorm, relatieve nummerkolom, verticale paginazone, lettergrootte en detectiewaarschuwingen vastgelegd. Absolute pixelcoördinaten worden niet als algemene leerregel gebruikt.

Een vraagstartkenmerk wordt pas actief nadat er minimaal vijf gecontroleerde voorbeelden beschikbaar zijn. De geleerde informatie levert uitsluitend een beperkte rangschikkingshint op. De detector blijft conservatief: geen automatische goedkeuring, geen stilzwijgende verwijdering en geen overschrijving van eerder opgeslagen docentbeslissingen.

De leerprofielen zijn per documenttype gescheiden. Voor fragmentgrenzen wordt niet alleen de pixelverschuiving geleerd, maar ook de visuele structuur van de volledige bronpagina binnen de lange afbeelding: positie en breedte van kaders, witruimte, horizontale lijnen, titels, afstand tot tekst, herhaalde headers/footers, tekst- en witteritme en de verdeling van deze elementen over de pagina. Exacte en bredere layoutfamilies worden eerst geprobeerd; als die niet passen, vergelijkt de leerlaag de gewogen overeenkomst van de structurele kenmerken. Een patroon krijgt pas invloed na minimaal vijf passende grensvoorbeelden uit minimaal drie onafhankelijke examens. De mediaan wordt eerst per examen bepaald, zodat een examen met veel vragen niet zwaarder weegt dan een ander examen. Bij handmatige referenties zonder betrouwbare automatische nulmeting worden alleen passende witte scheidingsregels binnen dezelfde bronpagina overwogen. Een geleerde correctie blijft een voorstel: fragmenten worden niet automatisch goedgekeurd en eerder opgeslagen handmatige grenzen blijven onaangetast.

## Visuele antwoordopties in stap 4

Meerkeuzeopties worden als afzonderlijke records opgeslagen. Een optie kan tekst, een afbeelding of een combinatie bevatten. Wanneer een antwoordmogelijkheid uit een grafiek, schema, stamboom of respirogram bestaat, kan de docent de uitsnede rechtstreeks op de zichtbare vraagafbeelding selecteren.

- Gebruik de knop onder een bronpagina om nieuwe afbeeldingsopties in lettervolgorde A–F toe te voegen.
- Wanneer OCR de antwoordletters al heeft herkend, kan de docent via de betreffende optie een afbeelding toevoegen of vervangen.
- Bij meerpagina-vragen kiest de docent eerst de bronpagina.
- De selectie wordt uit de oorspronkelijke pixels van de gerenderde PDF-pagina gemaakt en als PNG opgeslagen; de bron-PDF verandert niet.
- De uitsnede wordt samen met de overige vraaganalyse in de bestaande examenevidence bewaard en verschijnt opnieuw in de integrale eindcontrole.
- Zodra de docent de antwoordoptielijst zelf wijzigt, wordt die lijst expliciet leidend. Verwijderde OCR-opties keren daardoor niet terug bij het opnieuw openen.
- Een vraag kan pas als gecontroleerde meerkeuzevraag worden goedgekeurd wanneer minimaal twee complete antwoordopties zijn vastgelegd.

De afbeelding wordt niet door OCR geïnterpreteerd. De docent controleert de visuele inhoud en de koppeling met de antwoordletter.

## Gesloten antwoordalternatieven in stap 4

Bij een gesloten vraag kan stap 4 ook twee herkenbare antwoordalternatieven tonen, bijvoorbeeld *wel een conclusie* en *geen conclusie*. De herkenning is een voorstel op basis van de tekstlaag en is geen inhoudelijke beoordeling van het juiste antwoord.

- Kies bij een vraag het type **Gesloten antwoord** om de editor voor antwoordalternatieven te openen.
- Controleer de voorgestelde teksten aan de hand van de vraagafbeelding en pas ze zo nodig aan.
- De opties blijven bewaard wanneer het vraagtype tijdelijk wordt gewijzigd.
- Bestaande docentcorrecties blijven leidend; automatisch herkennen vervangt ze niet.
- Bij een gesloten vraag zijn antwoordopties niet verplicht. Als er wel opties zijn voorgesteld, worden ze meegenomen in de review en gecontroleerd op lege inhoud.

## Technische verankering van contextfragmenten

Een contextfragment wordt technisch verankerd aan de fysieke PDF-pagina waarop de uitsnede staat. Een goedgekeurde vraagstart op diezelfde pagina is niet vereist: context kan immers op een aparte pagina staan. Als er wel een vraagstart op dezelfde pagina staat, wordt die als optioneel technisch anker opgeslagen. De inhoudelijke koppeling (`question_numbers`) blijft een afzonderlijke relatie en mag naar vragen op andere pagina's verwijzen; zij wordt nooit uit het technische anker afgeleid.

## API

- `GET /api/exams/{exam_id}/learning-profile`: transparant overzicht van beschikbare leervoorbeelden en actieve kenmerken.
- Vraagstartreviews worden als leervoorbeeld opgeslagen bij het expliciet afronden van de betreffende detectiestap.

## Uitbreiding

De leerkring omvat vraagstarts, vraagfragmenten en contextfragmenten. Vraagstartkenmerken worden gebruikt als uitlegbare rangschikkingshint en worden pas actief vanaf vijf voorbeelden per kenmerk. Bij de moderne visuele review van opgaven worden handmatig aangepaste boven- en ondergrenzen als pixeloffsets ten opzichte van het automatische voorstel bewaard. Vraaggrenzen en contextgrenzen hebben afzonderlijke profielen en worden vanaf drie expliciet goedgekeurde correcties met de mediaan toegepast. De correctie blijft binnen de beschikbare witte grensrijen; vraagfragmenten kunnen niet over elkaar heen schuiven en contextcorrecties blijven binnen de ruimte tussen gekoppelde vragen. Wanneer een veilige grens ontbreekt, blijft het oorspronkelijke voorstel staan. De oudere tekstgebaseerde contextreview behoudt daarnaast haar eigen vraagbereikprofiel, dat vanaf vijf voorbeelden actief wordt. Handmatig opgeslagen contexten en eerdere docentbeslissingen blijven onaangetast.

 
## Gegevensopslag bij versie-overstap

Versies 0.18 en 0.19 gebruiken bewust dezelfde gegevensmap `examenverwerker/data` via `resolve_shared_data_root`. De bestaande examendatabase en bron-PDF's blijven daardoor in beide versies beschikbaar; examens hoeven niet opnieuw geïmporteerd te worden. Start 0.18 en 0.19 niet gelijktijdig, omdat beide versies dezelfde SQLite-database gebruiken. De aparte `start-test.bat` gebruikt wel een geïsoleerde testmap.

## Veilige testomgeving

- `start.bat` gebruikt de gedeelde gegevensmap van de examenverwerker. Bestaande examens blijven daarin beschikbaar.
- `start-test.bat` start dezelfde applicatie met een **afzonderlijke** gegevensmap (`test-data/` in deze versie-map). Daarmee kunnen nieuwe imports en bugtests worden uitgevoerd zonder de bestaande examendatabase te wijzigen. De launcher zoekt zelfstandig een vrije lokale poort vanaf 8000 (tot en met 8010) en sluit geen andere draaiende server af.
- De testbibliotheek is bewust leeg. Importeer er een kopie of nieuw testexamen; de bestaande tweede examenimport staat niet in deze testbibliotheek.
- `test-data/` is uitgesloten van Git.


## Downloadpakket en normale Windows-update

De portable programmabestanden worden na een geslaagde Python-/JavaScript-controle en Windows-startcontrole gebouwd vanuit `bouw/examenverwerker-0.21-erratum-score`. Open de [workflowruns](https://github.com/aadpors/biologie-in-ontwikkeling/actions/workflows/examenverwerker-019.yml?query=branch%3Abouw%2Fexamenverwerker-0.21-erratum-score), kies de meest recente geslaagde run **Examenverwerker 0.21** en download exact artifact `examenverwerker-<versie>-portable`. Het artifact bevat de programmabestanden en startbestanden, maar geen examenbibliotheek, SQLite-database, synchronisatiegegevens, tokens of lokale instellingen.

**Eerste installatie:** pak het ZIP-bestand uit in een eigen, vaste map, bijvoorbeeld `C:\\Examenverwerker\\0.21.1`, en start `start.bat`. Volg daarna de stappen onder *Eerste installatie op Windows* bovenaan dit document. Laat de bestaande installatie en gegevensmap staan totdat de eerste synchronisatie op de nieuwe installatie aantoonbaar volledig is hersteld.

**Bestaande installatie bijwerken:** sluit de Examenverwerker volledig af, pak de programmabestanden uit in de bestaande programmamap en overschrijf de programmabestanden. Verwijder of overschrijf de map `data` niet. Start daarna met `start.bat`.

Historisch werden programmaupdates en examendata via twee afzonderlijke branches aangeboden. Sinds Examenverwerker 1.0.1 worden zowel programmaversies als gegevenssynchronisaties vanuit `main` geleverd; de bestanden blijven door hun vaste paden en pakketfilters gescheiden.

## Lokale start en versies herkennen

- Start de applicatie vanuit deze map met `start.bat` of `start.ps1`. De scripts tonen bij het starten de versie en de lokale URL.
- De startprocedure zoekt een vrije poort vanaf 8000 tot en met 8010. Een bestaande instantie wordt niet beëindigd; de nieuwe instantie gebruikt de eerstvolgende vrije poort.
- Controleer na het starten de versievermelding rechts naast de applicatienaam. De getoonde versie wordt rechtstreeks uit de applicatieversiebron gelezen.
- Als geen vrije poort wordt gevonden, sluit dan een oude lokale examenverwerker en start opnieuw. Er worden nooit automatisch bestaande processen beëindigd.


### Bestanden verwijderen in fase 1

In een nog niet bevestigde werkruimte kan een bron-PDF met **Verwijderen** worden verwijderd. De werkruimte wordt direct bijgewerkt. Het laatste bestand en bestanden in een bevestigde verwerking zijn beschermd.


## Bibliotheekbeheer

Niet-gepubliceerde examenwerkruimtes kunnen vanuit de examenbibliotheek afzonderlijk worden verwijderd. De app vraagt expliciet om bevestiging en verwijdert daarna de bijbehorende bron-PDF's, afgeleide fragmenten, caches, workflowgegevens en leerfeedback. Gepubliceerde examens zijn vanuit deze lijst beschermd tegen verwijdering.


### Gesloten antwoordvormen opnieuw herkennen

Wanneer een vraag handmatig op **Gesloten antwoord** wordt gezet, vraagt de interface
de server om de antwoordvorm opnieuw te herkennen op basis van het goedgekeurde
vraagfragment. De herkenning ondersteunt zowel binaire vormen (zoals juist/onjuist
en wel/geen) als antwoordschalen met drie of meer alternatieven (zoals
hoger/gelijk/lager en meer/evenveel/minder). Als de PDF-tekstlaag onvoldoende
informatie bevat, wordt lokale OCR op de vraagafbeelding geprobeerd.

De voorgestelde alternatieven blijven gewone, bewerkbare antwoordopties. Een
antwoordlijst die de docent al handmatig heeft aangepast, wordt niet door een
nieuwe automatische herkenning vervangen. De herkenning bepaalt nooit welk
alternatief inhoudelijk juist is.


## Handmatige leeranalyse

In de examenbibliotheek staat de actie **Analyseer en synchroniseer automatisch**. Deze maakt op verzoek een reproduceerbaar JSON-analysepakket met verschillen tussen automatische voorstellen en docentbeslissingen per veld, correctiepatronen, regressiegevallen, lay-outfamilies en de spreiding van afgeronde workflowstappen over onafhankelijke examens. Het pakket bevat alleen geaggregeerde kenmerken en aantallen; vraag- en antwoordteksten, antwoordopties, lokale database-ID's, examennummers en absolute bestandspaden worden niet geëxporteerd.

De analyse is adviserend. Zij verandert geen detector, workflowregel of docentbeslissing automatisch. De laatste drie pakketten blijven lokaal beschikbaar. Bij een ingestelde GitHub-verbinding start de analyseactie automatisch een synchronisatie. Als er al een upload loopt, wordt de nieuwste analyse voor de volgende ronde ingepland; er ontstaan geen parallelle uploads. Het nieuwste pakket kan vanuit de interface worden gedownload en vervolgens door een beoordelaar worden onderzocht.

## Automatische programmaupdates

De Windows-startbestanden halen vóór iedere updatecontrole eerst de actuele updater op van `bouw/examenverwerker-0.21-erratum-score`, ook wanneer er lokaal al een oudere updater aanwezig is. Bij een netwerkfout wordt de oude updater niet uitgevoerd en blijft de geïnstalleerde applicatie behouden. De updater vergelijkt de semantische programmaversie en weigert een downgrade (bijvoorbeeld lokaal 0.21.1 tegenover remote 0.19.49). Daarna worden alleen gewijzigde programmabestanden opgehaald en met Git-blobhashes gecontroleerd voordat ze als één transactie worden geïnstalleerd. De gegevenssynchronisatie gebruikt eveneens `main` en schrijft uitsluitend naar het vaste pad `examenverwerker/0.19/synced-data/`.

De updatecontrole wordt uitgevoerd voordat de lokale webserver start. De applicatie wordt dus niet tijdens een actieve examensessie overschreven. Als GitHub niet bereikbaar is, start de laatst geïnstalleerde versie gewoon door. De eerste keer wordt de kleine updater automatisch opgehaald vanuit de openbare repository.

Bij iedere start wordt eerst de actuele 0.21-updater naar een tijdelijk bestand opgehaald. Pas na een geslaagde download vervangt die de lokale updater. Als de download niet lukt, wordt de oude updater niet uitgevoerd en start de bestaande applicatie zonder update. De nieuwe updater bevat de downgradecontrole en werkt ook HTML-templates bij.

### Als de analyseknop op een bestaande installatie nog ontbreekt

Gebruik de eenmalige herstelprocedure. Deze omzeilt de verouderde updater en de GitHub REST API, controleert eerst of je in de juiste programmamap staat, downloadt de benodigde programmabestanden rechtstreeks via HTTPS, controleert of template, JavaScript en backend bij elkaar passen en maakt terugvalkopieën voordat bestanden worden vervangen.

1. Sluit de Examenverwerker volledig af.
2. Download [repair-analysis-ui.ps1](https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/bouw/examenverwerker-0.21-erratum-score/examenverwerker/0.19/tools/repair-analysis-ui.ps1) naar de map `tools` van je bestaande installatie.
3. Open PowerShell in de hoofdmap van Examenverwerker 0.19 (de map waarin `start.bat` staat) en voer uit: `powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\repair-analysis-ui.ps1`.
4. Ga alleen verder wanneer het script **HERSTEL GESLAAGD** en de actuele pakketversie meldt. Start daarna `start.bat`.

Het script stopt zonder wijzigingen wanneer het niet de juiste programmamap herkent of wanneer een bewuste rollbackpauze actief is. Het maakt terugvalkopieën in `%LOCALAPPDATA%\Examenverwerker\repair-backups`. De SQLite-database, examenbestanden, synchronisatiegegevens en virtuele omgeving worden niet gewijzigd.

De updater werkt alleen programmabestanden bij. De herstelprocedure vervangt uitsluitend de geselecteerde runtimebestanden. De gedeelde examendatabase, bron-PDF's, lokale synchronisatiebestanden, GitHub-token, instellingen en Python-omgeving blijven buiten de update. Van de laatste vijf programmaupdates worden rollbacksets bewaard. Een rollback herstelt de applicatiecode en de vorige updaterstatus; de kleine bootstraplaag (updater, start-/beheerbestanden en rollbackinstructies) blijft actueel zodat de rollbackpauze blijft werken. Examendata wordt nooit teruggezet of overschreven.

### Een vorige programmaversie terugzetten

1. Sluit de Examenverwerker volledig af.
2. Voer in de programmamap `rollback-latest.ps1` uit via PowerShell: `powershell -NoProfile -ExecutionPolicy Bypass -File .\rollback-latest.ps1`.
3. Start de Examenverwerker opnieuw. De teruggezette versie blijft actief; automatische updates zijn bewust gepauzeerd.
4. Hervat updates pas na beoordeling met `resume-auto-updates.ps1`: `powershell -NoProfile -ExecutionPolicy Bypass -File .\resume-auto-updates.ps1`.

Een rollback wordt geweigerd wanneer geen passende herstelset bestaat of wanneer een vereist bestand ontbreekt. De huidige programmaversie blijft dan behouden. De handmatige gegevenssynchronisatie naar GitHub blijft een afzonderlijke functie.


### Eenmalige activering op een bestaande installatie

Een bestaande installatie waarvan de startbestanden nog geen updater bevatten, moet één keer worden geactiveerd:

1. Download [enable-auto-updates.ps1](https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/bouw/examenverwerker-0.21-erratum-score/examenverwerker/0.19/enable-auto-updates.ps1) naar dezelfde map als `start.bat`.
2. Open PowerShell in die map en voer uit: `powershell -NoProfile -ExecutionPolicy Bypass -File .\enable-auto-updates.ps1`.
3. Start de Examenverwerker daarna steeds met `start.bat`; controleren en bijwerken gebeurt voortaan automatisch.

Deze eenmalige stap vervangt geen examendata en verwijdert geen instellingen.
