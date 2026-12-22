# Examenverwerker 1.0.1 — migratie gegevenssynchronisatie

## 1.0.1 — versie-onafhankelijke gegevensbranch

- Hernoem de vaste Examenverwerker-gegevensbestemming naar `data/examenverwerker-sync`; de nieuwe branch is byte- en commitidentiek gestart vanaf de bestaande gegevensbranch.
- Migreer bestaande lokale configuratie en het bijbehorende synchronisatiecheckpoint automatisch en behoud alle inhoudshashes, databasegegevens, bronbestanden en Windows Credential Manager-tokens.
- Blokkeer synchronisatie naar `main` en behoud controle op de exacte toegestane gegevensbranch.
- Werk alle actieve app-, frontend-, workflow-, publicatie-, datasetvalidatie- en documentatieverwijzingen bij.
- Werk de beheerpagina bij zodat zij de actuele geslaagde portable build op de exacte `main`-head aanbiedt.
- Geen examendata, lokale databases of AI-bronbundels inhoudelijk gewijzigd door deze codepatch.

# Examenverwerker 1.0.0 — geïntegreerde stabiele release

## 1.0.0 — integratie vanaf main en geteste 0.21.30-code

- Breng de volledige, geteste Examenverwerker 0.21.30-werkstroom onder in de actuele BioScope-codebasis, met behoud van de nieuwere BioScope-bestanden, examendata, publicatieworkflows en beheerdashboard.
- Behoud de volledige workflow van importeren, metadata, PDF-fragmentselectie, vraagtypecontrole, correctievoorschriften, errata, contexten, analyse, rubricering, snippets en handmatige integrale eindcontrole.
- Behoud tussentijds opslaan, herstel van ongewijzigde afgeronde stappen, gecontroleerde heropening en betrouwbare fragment-/contextgroepranges.
- Behoud de leerdataset-, diagnostiek- en bronregisterexport. Grote bestanden, inclusief de leerdataset van tientallen MiB, worden verliesvrij gechunked met manifest- en SHA-256-controle.
- Behoud de bestaande lokale opslag en databasecompatibiliteit; synchronisatie loopt uitsluitend via de afzonderlijke gegevensbranch `data/examenverwerker-sync`.
- Migreer bestaande lokale synchronisatieconfiguraties veilig van de oude branchnaam naar `data/examenverwerker-sync`, met behoud van checkpoint-hashes, tokens en lokale databases.
- Richt de automatische updater op de uiteindelijke `main`-releasebron; de startbestanden halen de updater eerst veilig op voordat zij de bestaande updater uitvoeren.
- De 1.0-release wordt pas als definitief aangemerkt nadat CI, Windows-start-/updatetest, package-validatie, browser- en oefenmodulechecks en synchronisatie-/herstelcontrole op de geïntegreerde branch zijn geslaagd.

## 0.21.30 — herstel chunking van de leerdataset



## 0.21.30 — herstel chunking van de leerdataset

- Herstel een gemiste chunkroute: `learning/examenverwerker-leerdataset.json` werd rechtstreeks aan de uploadlijst toegevoegd, terwijl de grote examenbestanden en databaseback-up al via `_store_snapshot_file` liepen.
- Sla de leerdataset nu via dezelfde verliesvrije chunkhelper op. De manifestmetadata bevat de chunks, oorspronkelijke bestandsgrootte en SHA-256; herstel voegt de delen samen en controleert de hash.
- Voeg een regressietest toe met een kunstmatig grote leerdataset en controleer byte-identieke reconstructie, chunklimieten en manifestmetadata.
- Voeg een preflightbeveiliging toe aan `_commit_batch`: een ongesplitste blob groter dan de veilige grens wordt vóór elke GitHub-netwerkactie geweigerd.
- De lokale database, reviewgegevens, examendocumenten en bestaande remote data worden niet gewijzigd door de code-update.
- Applicatieversie verhoogd naar 0.21.30.

# Examenverwerker 0.21.29 — herstel grote GitHub-synchronisatiebestanden

## 0.21.29 — voorkom HTTP 422 bij grote blobuploads

- Verlaag de maximale onbewerkte GitHub-blobgrootte van 45 MiB naar 6 MiB.
- Splits grotere bronbestanden, PDF's, afbeeldingen en databaseback-ups verliesvrij op in delen van maximaal 6 MiB. Base64-vergroting blijft daarmee ruim onder de praktische payloadgrens van de Git Database API.
- De bestaande manifeststructuur, SHA-256-controles en reconstructie bij herstel blijven behouden; bestaande remote bestanden blijven leesbaar.
- Benoem bij een mislukte blobupload voortaan het bestandspad en de onbewerkte bestandsgrootte, zonder de bestandsinhoud te loggen.
- Voeg regressietests toe voor standaard chunking, byte-identieke reconstructie en bestandsspecifieke foutdiagnostiek.
- Applicatieversie verhoogd naar 0.21.29.

# Examenverwerker 0.21.28 — herstelde vraag-voor-vraag eindcontrole

## 0.21.28 — oorspronkelijke UI van stap 16 teruggebracht

- Herstel de eindcontrole als vraag-voor-vraagreview, in plaats van alle vragen tegelijk onder elkaar te tonen.
- Herstel het vraagnummerraster, de voortgangsteller en de navigatie met Vorige en Volgende.
- Herstel de afzonderlijke knoppen voor voortgang opslaan en eindcontrole afronden.
- Toon per vraag opnieuw context, opgave, uitwerkbijlage, volledig correctievoorschrift, antwoordopties, antwoord/beoordelingscriteria en herstelmogelijkheden.
- Neem een reeds vastgelegde toelichting uit stap 14 over als uitgangspunt voor een scoreverschil; de docent hoeft die niet opnieuw over te typen.
- Voeg het opgeslagen antwoord-/beoordelingscriteriumveld weer toe aan de eindcontrole-API.
- Beperk alle wijzigingen tot stap 16 en de daarvoor benodigde eindcontroledata en tests.
- Applicatieversie verhoogd naar 0.21.28.

# Examenverwerker 0.21.27 — paginagrensherstel en handmatige eindcontrole

## 0.21.27 — regressies hersteld en stap 16 weer handmatig

- Beperk vraagfragmenten vóór de laatste pixeltrim tot hun eigen bronpagina; gebruik bij overlappende gestitchte pagina's de vroegste veilige paginagrens.
- Voorkom dat contextinhoud van een volgende pagina in het vraagfragment van de vorige pagina wordt meegenomen.
- Actualiseer regressietests: niet-herkende tusseninhoud wordt niet aan een andere vraag vastgeplakt; vraagfragmenten blijven kort en pagina-lokaal.
- Stap 15 (contexten en snippets) blijft automatisch uitvoeren.
- Maak stap 16 (integrale eindcontrole) weer handmatig: per vraag bronnen bekijken en afvinken, eventuele scoreverschillen toelichten en expliciet afronden.
- Blokkeer de verouderde API-route die stap 16 automatisch kon goedkeuren.
- Applicatieversie verhoogd naar 0.21.27.

# Examenverwerker 0.21.26 — context- en vraagfragmentgrenzen

## 0.21.26 — vier verbeteringen in automatische fragmentherkenning

- Het eerste contextfragment krijgt voortaan rechtstreeks het volledige vraagbereik van de contextgroep; vervolgfragmenten behouden hun lokale koppeling.
- Een vraagfragment stopt bij de exacte bronpaginagrens. Inhoud op een volgende PDF-pagina wordt nooit in dezelfde uitsnede opgenomen.
- Volledig omkaderde inhoudsblokken worden op basis van PDF-vectorranden als context geclassificeerd, onafhankelijk van OCR-trefwoorden.
- Voorkom dat de normalisatiestap vraagfragmenten na een paginaovergang alsnog verlengt.
- Voeg regressietests toe voor het contextanker, omkaderde contexten en paginagrensbewaking.
- Applicatieversie verhoogd naar 0.21.26.

# Examenverwerker 0.21.25 — herstel automatische eindcontrole

## 0.21.25 — stap 16 geeft na opslag een geldige respons terug

- Herstel de API-respons van de integrale automatische eindcontrole: leid het aantal gecontroleerde vragen af uit de opgeslagen vragenlijst in plaats van een niet-bestaande `question_count`-sleutel te lezen.
- Voorkom zo een HTTP 500-fout nadat de eindcontrole en workflowstatus al zijn opgeslagen.
- Voeg een API-regressietest toe met exact de responsstructuur van `save_final_review()`, zonder kunstmatig `question_count`-veld.
- Applicatieversie verhoogd naar 0.21.25.

# Examenverwerker 0.21.24 — legacy-contextgroepen bij publicatie

## 0.21.24 — reconstrueer oude contextgroepsmetadata zonder heropslag

- Reconstrueer bij het samenstellen van definitieve snippets ontbrekende context_group_id- en context_group_question_numbers-metadata uit de oorspronkelijke PDF-koppen, ook voor al eerder afgeronde examens.
- Gebruik dezelfde contextkopdetectie en groepsindeling als bij het openen van stap 3.
- Laat de reconstructie uitsluitend in het geheugen plaatsvinden. Bestaande lokale vraagkoppelingen, handmatig gekozen fragmenten en alle pixelgrenzen blijven ongewijzigd.
- Voeg regressietests toe voor oudere contextgroepen met niet-overlappende lokale vraagreeksen en voor de volgorde waarin groepsmetadata vóór publicatie wordt opgebouwd.
- Applicatieversie verhoogd naar 0.21.24.

# Examenverwerker 0.21.23 — contextgroepbereik en grensleren

## 0.21.23 — publiceer contextgroepen met het volledige vragenbereik

- Gebruik bij de eerste contextuitsnede van een contextgroep het volledige opgeslagen groepsbereik bij het maken van de definitieve snippets.
- Groepeer contextdelen in de stap-3-inspector op de expliciete context_group_id en toon het volledige context_group_question_numbers-bereik. De oude overlapmethode blijft alleen beschikbaar voor dossiers zonder groeps-ID.
- Houd de vraagkoppeling van latere contextuitsneden fragment-lokaal, zodat een vervolgfragment alleen wordt getoond bij de vragen die het zelf bevat.
- Laat de opgeslagen contextfragmentselecties en hun pixelgrenzen ongewijzigd; alleen de presentatie-/publicatiekoppeling wordt gecorrigeerd.
- Voeg regressietests toe voor het groepsanker, vervolgfragmenten en oudere dossiers zonder expliciete groepsmetadata.
- Voeg een privacyveilige audit toe van eerdere docentcorrecties op gestitchte vraag- en contextgrenzen. Deze rapporteert onder meer afzonderlijke boven- en ondergrensverschuivingen en visuele kenmerken per fragmenttype, zonder examennamen, vraagteksten, coördinaten of afbeeldingsdata te publiceren.
- Applicatieversie verhoogd naar 0.21.23.

# Examenverwerker 0.21.22 — bibliotheekfilters hersteld

## 0.21.22 — filters op opgeslagen examenmetadata

- Geef de bibliotheek-API de gestructureerde vak-, niveau-, jaar- en tijdvakmetadata mee, in plaats van alleen de verkorte examenaam.
- Gebruik bevestigde metadata als bron van waarheid, daarna een metadataconcept en anders alleen overeenstemmende documentmetadata-suggesties.
- Laat de bibliotheekfilters ook werken met compacte officiële examencodes zoals `vw-1018-a-26-2` en `ha-1025-a-25-1`, als terugval voor oudere dossiers.
- Laat zoeken ook matchen op examencode, niveau, jaar, tijdvak en publicatiestatus.
- Koppel selectiefilters aan het `change`-event, zodat de selectie direct opnieuw wordt toegepast.
- Voeg regressietests toe voor bevestigde metadata, niet-bevestigde imports en de browserfiltering.
- Applicatieversie verhoogd naar 0.21.22.

# Examenverwerker 0.21.21 — automatische controles en betrouwbaardere contextkoppen

## 0.21.21 — antwoordvorm en vervolgcontroles zonder dubbel handwerk

- Neem de antwoordvorm rechtstreeks over uit het vraagtype dat in stap 5 is gecontroleerd. De CV-herkenning kan dit antwoordtype niet meer overschrijven.
- Lees CV-maximumscores op de achtergrond uit de PDF-tekstlaag en gebruik alleen voor ontbrekende scores lokale OCR op het exacte, goedgekeurde CV-fragment. De OCR-antwoordtekst wordt niet langer als handmatige review getoond.
- Maak stap 13 (antwoordkoppeling) automatisch. De inhoudelijke controle op ontbrekende of afwijkende maximumscores blijft in stap 14; alleen daar is bij een verschil nog een toelichting nodig.
- Voer stap 15 (contexten en snippets) en de integrale eindcontrole automatisch uit. De eindcontrole hergebruikt de toelichting uit stap 14 en vraagt die niet opnieuw.
- Herken contextgroeptitels ook wanneer de kop niet vet of groter is, maar als korte, zelfstandige regel vóór de contexttekst staat. Standaard paginakoppen zoals “Biologie vwo 2026” worden uitgefilterd.
- Gebruik opgeslagen context_group_id's als bron van waarheid voor contexttitels; alleen oudere dossiers zonder groeps-ID gebruiken de overlapmethode.
- Laat de knop “Eerste pagina bekijken” automatisch naar de getoonde PDF-preview scrollen.
- Voeg regressietests toe voor de normale contextkop, paginakoppen, antwoordvormovername en de automatische vervolgschermen.
- Applicatieversie verhoogd naar 0.21.21.

# Examenverwerker 0.21.20 — betere nummerbereikherkenning bij gesloten vragen

## 0.21.20 — expliciete opsommingen van antwoordonderdelen herkennen

- Herken expliciete nummerlijsten zoals “Schrijf de nummers 1, 2 en 3 onder elkaar” als nummerbereik 1-3, ook wanneer de nummers op één PDF-tekstregel staan.
- Accepteer alleen aaneengesloten reeksen die direct volgen op een expliciete aanduiding van antwoordonderdelen. Losse figuur-, tabel- en jaartalvermeldingen worden niet als antwoordbereik gebruikt.
- Behoud de bestaande herkenning van expliciete bereiken en afzonderlijk genummerde regels. Bij onvoldoende bewijs blijft de bestaande standaardwaarde 1-1 staan.
- Voeg regressietests toe voor de hulpfunctie, de volledige automatische vraaganalyse en de route die wordt gebruikt na handmatige keuze voor het vraagtype “gesloten”.
- Applicatieversie verhoogd naar 0.21.20.

# Examenverwerker 0.21.19 — contextgroepmetadata bewaren

## 0.21.19 — contextfragment- en contextgroepbereik blijven gescheiden bij opslaan

- Bewaar bij het opslaan van contextfragmenten expliciet context_group_id en context_group_question_numbers naast het lokale question_numbers-bereik.
- Valideer de groepsmetadata voordat deze in de examen-evidence worden opgenomen; ongeldige of ontbrekende metadata worden niet opgeslagen.
- Voorkom dat de reviewopslag de nieuwe metadata wegfiltert. Daardoor kan de publicatiebuilder ook na een heropenen en opnieuw opslaan van een examen de afzonderlijke contextfragmenten correct groeperen.
- Voeg tests toe voor het behouden van het groepsbereik, het intact laten van de lokale fragmentkoppeling en het weigeren van ongeldige metadata.
- Applicatieversie verhoogd naar 0.21.19.

# Examenverwerker 0.21.18 — afzonderlijke context-vraagkoppeling

## 0.21.18 — contextfragmenten krijgen hun eigen vraagbereik

- Contextfragmenten binnen één contextgroep krijgen niet langer allemaal automatisch hetzelfde volledige vraagbereik.
- Elk fragment wordt gekoppeld aan de vragen die geometrisch direct na dat fragment beginnen en vóór het volgende contextfragment liggen.
- Contextfragmenten bewaren daarnaast een expliciete context_group_id en het volledige context_group_question_numbers-bereik. De publicatie kan zo de contextgroep als geheel behouden, maar elk afzonderlijk contextfragment alleen tonen bij de bijbehorende vragen.
- De datasetbuilder gebruikt deze expliciete contextgroepmetadata voor het groeperen en behoudt de fragment-specifieke vraagkoppeling; oudere dossiers zonder metadata blijven via de bestaande overlapmethode compatibel totdat ze opnieuw zijn gepubliceerd.
- Voeg regressietests toe voor meerdere contextfragmenten in één contextgroep, afzonderlijke vraagbereiken en behoud van het volledige groepsbereik.
- Applicatieversie verhoogd naar 0.21.18.

# Examenverwerker 0.21.17 — diagnostiek per examen

## 0.21.17 — automatische logging van review- en API-uitkomsten

- Leg bij muterende API-verzoeken per examen een privacybewust diagnostisch event vast, inclusief UTC-tijd, applicatieversie, workflowroute, HTTP-status en duur.
- Registreer ook mislukte reviewopslag (zoals 409-conflicten), zodat het log precies laat zien welke stap en API-route fout liep.
- Bewaar maximaal de 500 meest recente events per examen en schrijf logbestanden atomisch.
- Maak daarnaast een compacte `diagnostics.json` met de laatste gebeurtenis, aantallen geslaagde/mislukte verzoeken en workflowstappen/statussen op dat moment.
- Geen PDF-tekst, antwoorden, request-body's, tokens, privé-notities of absolute lokale paden worden in de diagnostiek opgenomen.
- Logbestanden staan in de examenmap en worden meegenomen in de bestaande incrementele GitHub-synchronisatie. Een logfout blokkeert of draait de lokale examenbewerking niet terug.
- Voeg tests toe voor statusregistratie, privacyfiltering, begrenzing van het log en ongeldige examen-ID's.
- Applicatieversie verhoogd naar 0.21.17.

# Examenverwerker 0.21.16 — herstel en diagnose van vraagstart-voorgangers

## 0.21.16 — CV-vraagstarts expliciet controleren en ongewijzigde goedkeuring herstellen

- Maak bij het laden van vraagfragmenten de vereiste vraagstartstap expliciet. De antwoordenreview vermeldt nu bijvoorbeeld 'Vraagstarts correctievoorschrift' in plaats van alleen 'Rond eerst de controle van de vraagstarts af'.
- Herstel een per ongeluk heropende vraagstartstap automatisch wanneer de huidige opgeslagen evidence exact gelijk is aan de laatst goedgekeurde momentopname. Alleen deze aantoonbaar ongewijzigde situatie wordt automatisch hersteld; downstream-goedkeuringen blijven intact.
- Als de selectie wel is gewijzigd, blijft de stap open. De foutmelding noemt de stap, de status en waar mogelijk de toegevoegde, verwijderde, gewijzigde of vernummerde vraagstarts.
- Bij een dergelijke 409 ververst de werkruimte de serverstatus en toont de diagnose boven de actuele workflowstap; een verouderd groen vinkje blijft zo niet misleidend staan.
- Voeg regressietests toe voor veilige automatische herstelactie, het niet-herstellen van gewijzigde selecties, vraagnummers in de diagnose en de werkruimteverversing.
- Vermeld bij gewijzigde vraagstarts ook het wijzigingstype en de oude/nieuwe paginanummers waar die betrouwbaar kunnen worden vastgesteld.
- Geef bij het opslaan van vraagstarts expliciet terug of de stap nog concept/pending is of ongewijzigd goedgekeurd/complete bleef; een conceptopslag wordt niet als goedkeuring gepresenteerd.
- Vernieuw de workflowstatus na echte autosave-wijzigingen in de vraagstarts, vraagfragmenten, vraaganalyse, antwoorden, CV-aanvulling, relaties, snippets en integrale eindcontrole. Een stap die door een wijziging opnieuw controle nodig heeft, verliest direct het groene vinkje.
- Applicatieversie verhoogd naar 0.21.16.

# Examenverwerker 0.21.15 — afgeronde stappen veilig bekijken en opslaan bij echte wijzigingen

## 0.21.15 — inspecteren zonder heropenen of onnodig opslaan

- Maak het mogelijk een afgeronde workflowstap rechtstreeks te bekijken zonder de stap vooraf op 'pending' te zetten. Een duidelijke terugkeeractie brengt de gebruiker terug naar de eerstvolgende workflowstap.
- Bij ongewijzigd terugkeren blijft de bestaande goedkeuring volledig intact; er wordt geen heropenactie of conceptopslag uitgevoerd.
- Maak autosave in de algemene reviewformulieren, metadata, vraagstarts, gestitchte fragmentselecties en integrale eindcontrole wijzigingsgevoelig. Pagehide en tabbladwissels slaan alleen daadwerkelijk gewijzigde invoer op.
- Ruim de eigen autosave-listeners van de gestitchte fragmentreview op bij het verlaten van de stap, zodat oude schermlisteners geen latere opslagacties kunnen uitvoeren.
- Bescherm de opslaglaag aanvullend: een identieke conceptopslag behoudt de status 'complete'. Bij een echte inhoudelijke wijziging wordt de oorspronkelijke goedgekeurde momentopname bewaard, zodat afhankelijke vervolgstappen na opnieuw afronden nog steeds correct opnieuw gecontroleerd worden.
- Voeg regressietests toe voor ongewijzigd bekijken, echte wijzigingen, downstream-invalidatie en no-op autosave in de verschillende reviewschermen.
- Applicatieversie verhoogd naar 0.21.15.

# Examenverwerker 0.21.14 — bibliotheekfilters en context-vraagbereiken

## 0.21.14 — filters combineren en contexten vanaf het juiste vervolgnummer koppelen

- Voeg gecombineerde bibliotheekfilters toe voor zoekterm/examencode, havo/vwo, examenjaar, tijdvak en publicatiestatus.
- Laat de bibliotheekteller het aantal zichtbare examens én het totaal tonen; filters werken direct samen en zijn lokaal in de interface.
- Leg een regressietest vast voor een nieuwe context die na vraag 2 begint: die context koppelt vanaf vraag 3 aan de daaropvolgende vragen, niet terug aan vraag 1 en 2.
- Applicatieversie verhoogd naar 0.21.14.

# Examenverwerker 0.21.13 — automatische verplichte nummerbereiken voor gesloten vragen

## 0.21.13 — nummerbereiken automatisch herkennen

- Herken expliciete nummerreeksen in de vraagtekst, zoals "nummers 1 t/m 4", en opeenvolgende genummerde onderdelen.
- Gebruik lokale OCR als de PDF-tekstlaag geen nummering oplevert.
- Elke gesloten vraag krijgt altijd een bereik. Als geen meerdelige nummering aantoonbaar is, wordt automatisch 1-1 ingevuld.
- Maak het nummerbereik in stap 4 verplicht; een lege of ongeldige waarde kan de review niet afronden.
- Behoud een eerder handmatig gecorrigeerd bereik bij het heropenen van een examen.
- Voeg regressietests toe voor expliciete reeksen, losse onderdelen, opsommingen, vraag-/figuurnummers, OCR-terugval en verplichte validatie.
- Applicatieversie verhoogd naar 0.21.13.

# Examenverwerker 0.21.12 — juiste vraagreeksen per contextgroep

## 0.21.12 — contextgroepen herkennen op vetgedrukte koppen

- Herken een nieuwe contextgroep niet alleen aan een groter lettertype, maar ook aan een zelfstandige vetgedrukte kop in dezelfde puntgrootte als de lopende tekst.
- Gebruik de typografie van de eerste tekstregel ten opzichte van de overige regels in het contextfragment. Gewone doorlopende tekst op een volgende pagina blijft onderdeel van dezelfde contextgroep.
- Voorkom dat contextfragmenten zonder herkende tussentitels allemaal dezelfde globale vraagreeks (vraag 1 tot en met de laatste vraag) erven.
- Voeg regressietests toe voor automatische contextdetectie én voor de daadwerkelijke koppeling van contextfragmenten op de samengevoegde examenafbeelding.
- Applicatieversie verhoogd naar 0.21.12.



# Examenverwerker 0.21.10 — contextgroeptitels hergebruiken uit stap 3

## 0.21.10 — vaste contextgroeptitels in definitieve snippets

- Gebruik in fase 8 dezelfde contextgroeptitel als in stap 3: de eerste tekstregel van het bovenste contextdeel binnen de groep.
- Geef vervolgfragmenten met overlappende vraagnummers dezelfde contextgroeptitel.
- Verwijder het losse titelveld, de titelvalidatie en technische voorsteltekst uit stap 15. De contexttitel kan daar niet opnieuw worden ingevoerd of overschreven.
- Houd de controle van de vraagbereiken en de visuele controle van de definitieve snippets behouden.
- Voeg regressietests toe voor groepstitelhergebruik, de server-side bron van waarheid en de vereenvoudigde snippetinterface.
- Applicatieversie verhoogd naar 0.21.10.

# Examenverwerker 0.21.9 — herstel contextafbeeldingen en synchronisatie

## 0.21.9 — contextafbeeldingen en synchronisatieherstel

- Accepteer actuele 20-teken examen-ID's in de contextafbeeldingsroute, overeenkomstig de vraagfragmentroute.
- Bouw ontbrekende handmatig geselecteerde contextuitsneden veilig opnieuw op vanuit de ongewijzigde bron-PDF en opgeslagen, fingerprint-gecontroleerde grenzen.
- Behandel niet eerder gesynchroniseerde `derived/contexts/selected-context-NN.png`-bestanden als reproduceerbare afgeleide bestanden, niet als wijzigingen aan de brondata.
- Behoud de conflictblokkade voor andere afbeeldingen en voor contextuitsneden die al in de remote basis staan maar lokaal een andere hash hebben.
- Voeg regressietests toe voor herstel van contextafbeeldingen en de beperkte synchronisatie-uitzondering.
- Applicatieversie verhoogd naar 0.21.9.

# Examenverwerker 0.21.8 — curriculumrubricering verplaatst naar na GitHub-publicatie

## 0.21.8 — lokale verwerking losgekoppeld van AI-rubricering

- Verwijder de curriculumrubricering uit de actieve lokale workflow en gebruikersnavigatie. Bestaande rubriceringsevidence blijft als legacy-geschiedenis leesbaar.
- Snippets en integrale eindcontrole zijn niet langer afhankelijk van rubricering. Een examen kan naar GitHub worden gepubliceerd zodra de inhoudelijke verwerking en integrale eindcontrole zijn afgerond.
- Examenverwerker voert geen corpusbrede AI-scan meer uit bij het openen van de bibliotheek.
- Verwijder de automatische Ollama/Qwen3-installatie uit `start.bat`, `start.ps1` en de programma-updater. Het portable pakket vereist of bevat de AI-bootstrap niet meer.
- De verantwoordelijkheid voor curriculumrubricering en opname in de live oefenmodule ligt bij de afzonderlijke dagelijkse ChatGPT-verwerking op basis van expliciet door de gebruiker gepubliceerde GitHub-examendossiers.
- Voeg regressietests toe voor de ontbrekende lokale rubriceringsstap en publicatie zonder lokale AI; pas de Windows-rooktest aan zodat die controleert dat starters geen AI-engine installeren.
- Verhoog de applicatieversie naar 0.21.8.



## 0.21.7 — automatisch herstel van een niet-bereikbare lokale AI-server

- De Windows-bootstrap start eerst de officiële Ollama-achtergrondapp (`ollama app.exe --hide --fast-startup`) en controleert of de lokale API reageert.
- Als de achtergrondapp niet beschikbaar is of de server niet start, blijft `ollama.exe serve` de terugvalroute voor oudere en standalone-installaties.
- De AI-module kan de Windows-achtergrondapp ook tijdens gebruik automatisch opnieuw starten wanneer Ollama tussentijds niet meer bereikbaar is; de rubriceringsaanroep wordt daarna één keer opnieuw geprobeerd.
- De bibliotheekcontrole start Ollama zo nodig zelfstandig voordat zij de aanwezigheid van `qwen3:8b` beoordeelt.
- Voeg regressietests toe voor de keuze van de Windows-achtergrondstarter en de automatische herstart.
- Applicatieversie verhoogd naar 0.21.7.

# Examenverwerker 0.21.6 — automatische eerste installatie van de lokale AI-motor

## 0.21.6 — Python, Ollama en Qwen3 8B in één startprocedure

- Integreer de controle en installatie van Ollama en Qwen3 8B in de normale Windows-start via `start.bat` en `start.ps1`; een afzonderlijke handmatige installatiestap is normaal niet meer nodig.
- Installeer Ollama zo nodig stil in de gebruikersomgeving via het exacte winget-pakket `Ollama.Ollama`; controleer daarna de lokale server en start die zo nodig.
- Controleer de lokale Ollama-modellenlijst. Download `qwen3:8b` alleen als het model nog ontbreekt; latere starts downloaden het model niet opnieuw.
- Laat de applicatie starten als de AI-installatie tijdelijk mislukt. Toon een waarschuwing en probeer de ontbrekende onderdelen bij een volgende start opnieuw.
- Voer na een automatische programmaupdate van een bestaande installatie de nieuwe AI-bootstrap direct vanuit de updater uit, zodat Ollama en Qwen3 8B niet pas na een tweede start worden klaargezet.
- Sla de lokale installatie over wanneer een eigen externe AI-endpoint is ingesteld of wanneer `EXAMENVERWERKER_SKIP_LOCAL_AI=1` is gezet.
- Pas de Windows-rooktest aan zodat de startintegratie wordt getest zonder Ollama of het model van circa 5,2 GB in CI te downloaden. Controleer tevens de PowerShell-syntaxis en aanwezigheid van het installatiescript in het portable pakket.
- Applicatieversie verhoogd naar 0.21.6.

# Examenverwerker 0.21.5 — automatische AI-curriculumrubricering

## 0.21.5 — zelfstandige rubricering en automatische herbeoordeling

- Vervang de handmatige vraag-voor-vraagrubricering door een AI-analyse die per vraag de opgave, context, antwoordopties en correctiecriteria meeneemt.
- Koppel havo- en vwo-examens 2021–2027 automatisch aan het actuele CvTE-programma 2027, versie 2, en het toekomstige SLO-conceptprogramma versie 2. Alle 45 SLO-eindtermen ET1–ET45 blijven beschikbaar; SE/CE-allocatie is geen filter.
- Ondersteun meerdere inhoudelijk relevante eindtermen per programma en een gemotiveerde uitkomst 'geen directe koppeling'. Elke match bewaart rationale, concreet vraagbewijs en confidence.
- Valideer alle AI-codes, concepten, framework-ID's en subdomeinen server-side tegen de vastgelegde taxonomie. Onvolledige of ongeldige modeluitvoer wordt niet opgeslagen.
- Een ongeldige JSON-respons, ontbrekende vraag of niet-valide koppeling krijgt één automatische herstelpoging met de exacte validatiefout als feedback aan het model. Daarna wordt ongeldige uitvoer geweigerd.
- De geautomatiseerde regressieset bevat nu ook het compatibiliteitspad voor de oude handmatige review-API en controleert expliciet dat alle 45 SLO-eindtermen in de AI-rubriceringsweergave zijn opgenomen.
- Gebruik standaard een lokaal Ollama-model (Qwen3 8B), zonder verplichte betaalde API-sleutel of verzending van exameninhoud naar een externe AI-dienst. Voeg een eenmalig Windows-installatiescript toe.
- Gebruik voor de lokale standaardconfiguratie de native Ollama-chat-API met JSON-modus en expliciet `num_ctx=16384`; de OpenAI-compatibiliteitsroute ondersteunt deze contextinstelling niet. Aangepaste externe OpenAI-compatibele providers blijven een afzonderlijke route gebruiken zonder Ollama-specifieke opties.
- Verwerk maximaal twee examenvragen per AI-batch, zodat de vraagtekst, context, antwoordcriteria en volledige programmacatalogus met voldoende ruimte binnen het lokale contextvenster passen.
- Bewaar fingerprints van vraag/context/CV, programma-versies en AI-model. Bij een wijziging wordt de rubricering automatisch opnieuw uitgevoerd; vorige koppelingen blijven als historie behouden.
- Start bij het openen van de examenbibliotheek automatisch een herbeoordeling van bestaande havo- en vwo-examens zodra de AI-motor beschikbaar is; de scan wordt niet afhankelijk gemaakt van het handmatig openen van een rubriceringsscherm.
- Start bij de eerste rubriceringssessie automatisch een herbeoordeling van bestaande havo- en vwo-examens in de lokale bibliotheek waarvoor de noodzakelijke bronstappen zijn afgerond.
- Verwijder de verplichte handmatige keuzelijst uit de rubriceringsinterface; toon de AI-koppelingen en hun onderbouwing als resultaat. Een docent hoeft geen individuele koppelingen te bevestigen.
- Nieuwe regressies voor beide programma's, meerdere koppelingen, geen-directe-match, ongeldige IDs, gewijzigde programmafingerprints en automatische opslag.
- Strikte AI-validatie: onbekende of dubbele eindtermen, ongeldige concepten, ontbrekend vraagbewijs, ontbrekende motivering en meer dan vijf koppelingen leiden tot een herstelpoging; zulke koppelingen worden niet stilzwijgend weggefilterd.
- De herbeoordelingsfingerprint bevat ook thema's en de expliciete AI-revisie `rubricering-ai-v3`. Een wijziging in rubriceringslogica of AI-runtime activeert dus eveneens een volledige herbeoordeling.
- De bibliotheekscan is geïntegreerd getest: complete havo-/vwo-examens 2021–2027 worden meegenomen, onvolledige dossiers overgeslagen en een fout bij één examen verhindert de verwerking van latere examens niet.
- Applicatieversie verhoogd naar 0.21.5. De installatie van de lokale AI-engine en de echte modelinference moeten op Windows worden gevalideerd; de CI gebruikt mocks voor reproduceerbare tests.

# Examenverwerker 0.21.4 — herstel automatische rubriceringsupdate

## 0.21.4 — curriculumconfiguratie wordt bijgewerkt bij bestaande installaties

- De updater neemt nu ook de twee versiebeheerde bestanden `rubricering-taxonomy.json` en `rubricering-legacy-2023-2026.json` mee. De vorige allowlist sloeg deze bestanden in de hoofdmap over, waardoor een bestaande installatie wel nieuwe rubriceringscode maar niet de bijbehorende taxonomie ontving.
- Een regressietest simuleert een upgrade vanaf een oude updaterinventaris en controleert dat beide rubriceringsbestanden en de HTML-template worden vervangen, terwijl lokale examendata onaangeroerd blijven.
- Applicatieversie verhoogd naar 0.21.4 zodat bestaande 0.21.2- en 0.21.3-installaties de correctie automatisch ophalen.

## Examenverwerker 0.21.3 — dubbele curriculumrubricering havo en vwo 2021/2022

## 0.21.3 — contextgroepen, fragmentselectie en CV-aanvullingen

- Contextfragmenten die dezelfde context voortzetten delen voortaan de vraagnummers van de eerste context tot de volgende daadwerkelijk herkende contextgroeptitel. De koppeling loopt ook door over PDF-paginagrenzen.
- Ook ongewijzigde automatisch opgeslagen contextkoppelingen uit oudere dossiers worden bij openen volgens deze groepsindeling gemigreerd. Koppelingen die afwijken van de laatst getoonde automatische nulmeting blijven handmatig en worden niet overschreven.
- De fysieke uitsneden blijven per bronpagina begrensd. De nieuwe groepslogica wijzigt uitsluitend question_numbers; top en bottom blijven ongewijzigd.
- In de fragmenteditor zijn de ongebruikte velden Omschrijving, Bovengrens en Ondergrens verwijderd. De bestaande visuele selectie en het verslepen van fragmentgrenzen blijven beschikbaar; technische grensgegevens blijven server-side beschikbaar.
- Stap 8 toont het oorspronkelijke correctievoorschrift en een eventuele CV-aanvulling als afzonderlijke brondocumenten, inclusief eigen bestandsnaam.
- CV-aanvullingen met een expliciete instructie om Opmerking(en) te vervangen, vervangen alleen het opmerkingenblok. De oorspronkelijke beoordelingscriteria en scorepunten blijven behouden. Voor VWO 2021 tijdvak 1 zijn vraag 22, 25 en 29 afgedekt met regressietests.
- De detectie- en leerbestanden zijn vergeleken met de 0.21.2-basis. De automatische grensalgoritmen zijn niet aangepast in deze wijziging.
- Een CV-aanvulling wijzigt uitsluitend de CV-antwoordtekst en eventuele officiële scorecorrectie. De gekozen supplementactie (`vervangen`, `toevoegen` of `handmatig`) verandert nooit de antwoordvorm of het vraagtype dat bij de oorspronkelijke opgave is vastgesteld.
- Een eerder als beoordeeld opgeslagen type `onbekend` geldt niet langer als definitieve typekeuze wanneer de actuele analyse inmiddels een herkenbaar type detecteert. Expliciete keuzes voor `meerkeuze`, `gesloten` of `open` blijven leidend.

## 0.21.3 — huidige en toekomstige examenprogramma's afzonderlijk koppelen

- Historische havo- en vwo-examens 2021 en 2022 worden niet langer geblokkeerd door het ontbreken van een afzonderlijke historische rubricering.
- Iedere vraag in deze historische examens wordt afzonderlijk gekoppeld aan het actuele examenprogramma voor het betreffende niveau (CvTE-syllabus 2027, versie 2) én aan het SLO-conceptexamenprogramma biologie, versie 2 (31 maart 2026).
- De toekomstige keuzelijst bevat alle **45 eindtermen** van het betreffende SLO-programma, inclusief domein F. De huidige verdeling tussen SE en CE wordt niet gebruikt om eindtermen uit te sluiten of de rubricering te blokkeren.
- Een gemotiveerde keuze “geen directe koppeling” is toegestaan, maar een lege keuze of ontbrekende motivering blokkeert afronding.
- De reviewopslag bewaart de twee programma's afzonderlijk. De publicatiebouwer valideert framework-ID, eindterm-ID en subdomein opnieuw.
- De bestaande rubriceringen voor havo/vwo 2023–2027 en de historische crosswalk met 691 gecontroleerde records blijven intact.
- De SLO-versie wordt als concept getoond en opgeslagen; de applicatie presenteert deze niet als definitief vastgesteld examenprogramma.


## 0.21.2 — gesloten antwoordvormen gescheiden van meerkeuze

- Gesloten vragen gebruiken nu een eigen lijst met gewone tekstwaarden. Het bewerkingsscherm toont bijvoorbeeld **Gesloten antwoordvorm:** `[ juist ] [ onjuist ]`, zonder kunstmatige A/B-labels.
- De antwoordwaarden zijn afzonderlijk toe te voegen, te verwijderen en te wijzigen. Alle gesloten antwoordvormen gebruiken dezelfde invoerwijze: juist/onjuist, stijgen/dalen, ja/nee, wel/niet, aangeboren/verworven en meer.
- De opslag houdt gesloten antwoordwaarden en meerkeuzelabels uit elkaar. Een gesloten vraag wordt niet als een lijst letteropties opgeslagen; echte meerkeuzevragen blijven de huidige A–Z-labels en de bestaande laatste-letterinvoer gebruiken.
- Bestaande concepten en afgeronde 0.21.1-reviews worden bij het heropenen gemigreerd: oude gesloten A/B-tekstvelden worden gewone waarden. Handmatig aangepaste antwoordwaarden en hun reviewstatus blijven behouden.
- De reviewstatus voor gesloten tekstwaarden staat los van de reviewstatus voor meerkeuzeopties. Een wijziging in het ene type kan de herkenning of opgeslagen controle van het andere type niet blokkeren.
- De knoppen voor toevoegen/verwijderen slaan direct op; gewijzigde tekstvelden blijven via de bestaande autosave werken.

# Examenverwerker 0.21.1 — correcties op gesloten vragen en stap 5

## 0.21.1 — gesloten categorieën en betrouwbare reviewopslag

- Gesloten antwoordcategorieën, zoals **stijgen / dalen**, blijven bij publicatie gesloten. Twee of meer categorieën worden niet langer automatisch als A/B-meerkeuze behandeld wanneer de bronanalyse of de vastgelegde antwoordvorm expliciet aangeeft dat het om een gesloten vraag gaat.
- De typekeuze voor de oefenmodule is uit de databouwer gehaald naar een afzonderlijk geteste functie. Expliciete docent-/bronclassificaties voor gesloten vragen hebben voorrang; echte meerkeuzevragen met opeenvolgende labels blijven meerkeuze.
- In stap 5 wordt `optionReviewState` nu vooraf opgebouwd uit de opgeslagen review. Daarmee verdwijnt de JavaScript-fout bij opslaan en blijven eerder handmatig aangepaste antwoordopties beschermd tegen nieuwe automatische herkenning.
- De publicatiefingerprint bevat een versienummer voor de opbouwlogica. Een wijziging in de regels triggert daardoor opnieuw opbouwen van de leerlingdataset, ook wanneer de onderliggende examendocumenten niet zijn veranderd.

## 0.21.0 — labels-only meerkeuze, veilige updater en CV-aanvullingsregels

- Stap 4 maakt bij meerkeuzevragen uitsluitend opeenvolgende labels aan. Het enige correctieveld is de laatste optieletter (bijvoorbeeld D voor A–D); optie-tekstvelden worden niet opgebouwd en de opslagpayload bevat uitsluitend labels. Gesloten classificatievragen behouden hun afzonderlijke tekstuele antwoordcategorieën.
- De automatische updater gebruikt expliciet de releasebranch `bouw/examenverwerker-0.21-erratum-score`. De updater leest de semantische applicatieversie uit `examenverwerker/__init__.py`, weigert een downgrade (zoals 0.21.0 → 0.19.49), controleert ieder opgehaald bestand met Git-blobhash en vervangt programmabestanden transactioneel.
- `start.bat` en `start.ps1` halen bij iedere start eerst de actuele 0.21-updater op naar een tijdelijk bestand. Een oude updater wordt niet uitgevoerd als de bootstrapdownload mislukt; de bestaande applicatie blijft dan behouden en start zonder update.
- De beheerpagina zoekt uitsluitend naar een geslaagde portable build van de 0.21-releasebranch. De portable artefactversie wordt rechtstreeks uit `__version__` gelezen; de artifactnaam moet daarom `examenverwerker-0.21.0-portable` zijn.
- Herken expliciete onvoorwaardelijke scorecorrecties in goedgekeurde CV-aanvullingsfragmenten, zoals de regel in `HA-1018-a-19-1-c-A2.pdf` voor havo biologie 2019 tijdvak 1 vraag 5: altijd 2 scorepunten, ongeacht of en welk antwoord is gegeven.
- De `-c-A2`-PDF blijft een **CV-aanvulling** en doorloopt de bestaande supplementfragmentreview. De scoreregel is geen `-o-E`-erratum en sluit geen vraag uit. Alleen een docentbeslissing `score_override` op een expliciet gereviewd fragment activeert de correctie na afronding van de volledige CV-aanvullingsstap.
- De server leest vraagnummer en score zelf opnieuw uit het bronfragment, controleert documenthash, toegestane vraagkoppeling, expliciete wording, scorebereik en reviewstatus. Een browserpayload of conceptreview kan geen correctie activeren. De bevestigde score wordt gebruikt in antwoordherkenning, scorevergelijkingen en integrale eindcontrole; de externe regel wordt niet als foutsignaal in de detector-leerlaag opgeslagen.
- Regressietests toegevoegd voor PDF-bestandsclassificatie, herkenning van onvoorwaardelijke versus voorwaardelijke scoretoekenning, expliciete supplementreview en activering na afronding, updater-downgradebescherming, Windows-bootstrap en labels-only MC-opslag.
- Status: releasekandidaat. Niet vrijgeven voordat de volledige Linux-tests, JavaScript-controle, echte-examendiagnose, Windows-startcontrole en portable artifact-build groen zijn.

## 0.20.0 — gesloten categorieën en labels-only meerkeuze
- Lees vetgedrukte PDF-spans aanvullend uit vraagfragmenten en gestitchte selecties voor gesloten antwoordcategorieën; de gewone tekstlaag blijft apart en de originele vraagafbeelding blijft leidend.
- Herken korte categorieparen/-reeksen uit losse bold-spans of duidelijke scheidingstekens zoals slash en `of`; alleen in genummerde classificatievragen mag dit als gesloten vraagtype worden voorgesteld, met open-vraagbescherming.
- Meerkeuze: herken opeenvolgende antwoordlabels A-Z en aantal; sla geen optie-inhoud of afzonderlijke optiebeelden op. De docent kan het aantal corrigeren.
- Stap 4 toont voor meerkeuze alleen labels en een aantalveld; gesloten categorieën blijven tekstueel controleerbaar.
- Nieuwe regressietests voor labelreeksen, bold-categorieën en validatie van MC zonder antwoordtekst.
- Kandidaat, nog niet gereleased; tests, datasetcompatibiliteit en Windows portable build moeten nog slagen.

# Examenverwerker 0.19.49

## 0.19.49 — errata als volwaardig examendocument
- Ondersteun officiële erratumbestanden met suffix `-o-E` en groepeer ze met het bijbehorende opgavenbestand.
- Lees de tekstlaag van het erratum na de context- en vraagfragmentselecties en herken expliciete instructies om vragen over te slaan of door te strepen.
- Toon de bronpassage en voorgestelde uitsluitingen in een afzonderlijke controlefase; onduidelijke tekst wordt niet automatisch toegepast.
- Bewaar de originele PDF en de oorspronkelijke vraagfragmenten ongewijzigd. Leg de bevestigde uitsluitingen met bronhash vast in de examenworkflow.
- Sluit bevestigde vragen uit van de gepubliceerde oefendataset en verwijder ze ook uit contextgroepen die daardoor leeg worden.
- Voeg regressietests toe voor officiële bestandsherkenning, PDF-uitlezing, bundeling, API-validatie en de publicatiebouwer.

# Examenverwerker 0.19.48

## 0.19.48 — één verwerkingsroute voor BioScope
- Maak in de examenbibliotheek expliciet dat alle examenimport, analyse, correctie en synchronisatie uitsluitend via de Examenverwerker lopen.
- Verduidelijk dat de BioScope-beheerpagina alleen het portable downloadpakket en geaggregeerde sitecijfers aanbiedt.
- Geen wijziging aan bestaande verwerkingsstappen, lokale examendata, synchronisatiebranch of leerdata.

# Examenverwerker 0.19.47

## 0.19.47 — herstel ontbrekende vraagfragmentafbeeldingen in stap 4
- Herbouw ontbrekende `selected-question-*.png`-bestanden vanuit de oorspronkelijke PDF en de opgeslagen, goedgekeurde fragmentselecties.
- Serialiseer gelijktijdige herstelverzoeken, zodat één ontbrekende afbeelding niet tientallen parallelle volledige regeneraties start.
- Laat handmatige grenzen, selectiegegevens en reviewstatus leidend; herstel wijzigt deze gegevens niet.
- Geef een gerichte foutmelding wanneer de afgeleide afbeelding na herstel nog ontbreekt.
- Verhoog de programmaversie en houd changelog, portable build en versiecontrole gelijk op 0.19.47.

# Examenverwerker 0.19.45

## 0.19.45 — ontbrekende lange examenafbeelding automatisch herstellen

- Als de gegenereerde `exam-long.png` ontbreekt, bouwt de afbeeldingsroute deze opnieuw op vanuit het oorspronkelijke opgaven-PDF.
- Controleer vóór herbouw de bronhash; bij een ontbrekend of gewijzigd bronbestand wordt geen oude of onjuiste afbeelding getoond.
- De herstelactie wijzigt geen fragmentselecties, opgeslagen grenzen of reviewgegevens.
- Voeg een regressiecontract toe voor deze herstelroute.

## 0.19.44

## 0.19.44 — groter leesvenster voor vraagfragmenten opgaven

- Vergroot uitsluitend het scrollvenster van stap 3 opgaven naar 80% van de schermhoogte, met een bruikbare minimumhoogte van 480 px.
- Behoud de natuurlijke afbeeldingshoogte en de bestaande bronafbeelding, fragmentcoördinaten en selectielogica.
- Voeg een regressietest toe voor de minimale en responsieve hoogte van het leesvenster.
- Ververs de examenbibliotheek automatisch zodra remote herstel is afgerond; voeg een test toe die herhaald verversen voorkomt.

## 0.19.43 — herstel afbeeldingsweergave stap 3

- Laad de lange opgavenafbeelding opnieuw met een inhoudsvingerafdruk om verouderde browsercache te vermijden.
- Toon een concrete foutmelding met afbeeldings-URL wanneer de PNG niet geladen kan worden.
- Voeg regressietests toe voor de afbeeldingsroute en browserlaadfout.

# Examenverwerker 0.19.42

## 0.19.42 — betrouwbare statusopslag tijdens parallelle synchronisatie

- Schrijf status- en checkpointbestanden met unieke tijdelijke bestanden in dezelfde map; voorkom botsingen op de vaste `.tmp`-naam.
- Serialiseer lokale bestandsvervangingen en probeer tijdelijke Windows-toegangsfouten opnieuw voordat de fout wordt gemeld.
- Voeg regressietests toe voor gelijktijdige statusupdates en tijdelijke `WinError 5`-blokkades.

# Examenverwerker 0.19.41

## 0.19.41 — herstel van de bestaande examendataset zichtbaar en efficiënter
- Download bestanden uit de openbare repository via commitvaste raw-URL's in plaats van voor ieder bestand de GitHub JSON-blob-API aan te roepen; dit vermijdt de API-limiet en onnodige Base64-overhead.
- Haal examenbestanden op met maximaal acht gelijktijdige downloads en bewaar per bestand een controleerbare SHA-256-validatie; tijdelijke netwerkfouten worden automatisch opnieuw geprobeerd.
- Toon tijdens remote herstel de fase, het aantal herstelde bestanden, percentage, overdracht en het actuele bestand in de synchronisatie-interface.
- Houd de herstelstatus gescheiden van uploadstatus en blokkeer uploads totdat de remote database en bestanden veilig zijn gecontroleerd.

## 0.19.41 — lokale server start onafhankelijk van GitHub-herstel
- Start de lokale webserver direct; de controle en het herstel van de GitHub-dataset lopen daarna op de achtergrond.
- Initialiseer de opslaglaag opnieuw nadat een remote database is hersteld, zodat schema-migraties op de herstelde database worden uitgevoerd.
- Voer bij iedere applicatiestart eerst een remote herstelcontrole uit voordat automatische synchronisatie mag uploaden.
- Houd synchronisatie geblokkeerd zolang een tijdelijke herstelstoring niet is opgelost. Bij netwerkproblemen worden herstel en synchronisatie via de bestaande retryprocedure hervat.
- Toon herstel- en synchronisatiestatus in de interface terwijl de achtergrondcontrole loopt; lokaal werken blijft beschikbaar.
- Werk de Windows-startcontrole, smoke-test, portable build en versiecontracttests bij naar 0.19.41.
- Houd de eenmalige hersteltool en haar versiecontrole gelijk aan de portable programmaversie.
- Behoud de lokale database en examenbestanden bij conflicten of onbereikbare GitHub-data; er wordt niets stilzwijgend overschreven.


## 0.19.39 — syllabusgestuurde rubricering en automatische BioScope-publicatie
- Na volledige docentcontrole en expliciete publicatieactie wordt het examen via de synchronisatiebranch automatisch gevalideerd en aan de online BioScope-oefenmodule toegevoegd.
- De publicatieworkflow draait bij nieuwe gesynchroniseerde data en controleert daarnaast periodiek op gemiste updates.
- De Windows-download bevat alleen programmabestanden; examenbestanden, database, leermateriaal en persoonlijke tokens worden bij eerste installatie via de beveiligde synchronisatieprocedure hersteld.

- Stel per nieuwe vraag een voorzichtige inhoudelijke rubricsuggestie voor op basis van antwoordmodel en antwoordopties; docentbevestiging blijft verplicht.
- Voeg een verplichte workflowstap toe waarin iedere vraag wordt gekoppeld aan een Bioscope-thema, syllabusconcept en eindterm.
- Laat de snippetcontrole per context een herkenbare inhoudelijke titel bevestigen; generieke automatische of handmatige labels blokkeren afronding. Deze docentbevestigde titel wordt gebruikt als kop in de online examenoefenmodule.
- Gebruik een versiegebonden CvTE-taxonomie voor havo en vwo 2027; onbekende syllabusjaren worden niet gegokt en blokkeren publicatie totdat een gecontroleerde taxonomie is toegevoegd.
- Migreer bestaande, volledig gematchte rubricering uit 2023–2026 automatisch naar de nieuwe stap, zonder eerdere docentbeslissingen te verliezen.
- Blokkeer publicatie zolang één of meer vragen geen geldige rubricering hebben.
- Maak de code-updater en Windows-bootstrap onafhankelijk van de synchronisatiebranch: programmaupdates komen van main, examen- en leerdatasets blijven op de vaste synchronisatiebranch.
- Voeg een eerste-installatie-instructie toe voor het portable Windows-pakket; lokale database, examens en tokens blijven buiten het pakket.

# Examenverwerker 0.19.38

## 0.19.38 — incrementele leeranalyse en visuele grenscontrole
- Behoud de volledige leer- en examendataset in ieder analysepakket, maar hergebruik de visuele grensuitkomst van documenten waarvan bron-PDF, stitch, metadata, docentgrenzen en relevante feedback ongewijzigd zijn.
- Gebruik het vorige volledige analysepakket als cache; de invoerhandtekening omvat bron- en afbeeldingshashes, metadata, reviewselecties, nulmeting en relevante grensfeedback.
- Sla voor een ongewijzigd document de PDF-render, visuele index, grenskenmerkberekening en overlay-rendering over. Kopieer de bestaande overlay naar het nieuwe rapport zodat elk bewaard rapport zijn eigen bewijsbestanden behoudt.
- Verwerk alleen nieuwe of gewijzigde documenten opnieuw. Ontbrekende of ongeldige cachegegevens leiden tot volledige herberekening, niet tot stilzwijgend overslaan.
- Laat de fragmentbackfill dezelfde cache gebruiken; sla een document alleen over wanneer de vorige volledige audit exact dezelfde invoerhandtekening heeft.
- Voeg regressietests toe voor cachehergebruik, cache-invalidatie bij gewijzigde docentgrenzen en feedback, en het behoud van de volledige analyse-inventaris.
- Toon in de gebruikersinterface hoeveel visuele controles zijn hergebruikt en hoeveel opnieuw zijn berekend. Voeg geen extra of kunstmatige feedbackrecords toe om de cache bij te houden.

# Examenverwerker 0.19.37

## 0.19.37 — server start- en afsluitcyclus gekoppeld aan browsertabbladen
- Open de browser pas nadat Uvicorn de socket heeft geopend en de volledige applicatiestartup heeft afgerond.
- Registreer elke geopende browsertab met een eigen document-ID; meerdere tabs houden de lokale server actief.
- Meld tabsluiting met `pagehide` en een kleine `sendBeacon`; een fetch met keepalive is de terugval.
- Sluit de server na een herstelperiode van 15 seconden zonder actieve tabs. Hierdoor overleeft een normale paginavernieuwing.
- Gebruik een heartbeat elke 15 seconden; een browser die onverwacht verdwijnt, wordt na vijf minuten zonder heartbeat opgeruimd.
- Laat de console bij normale serverafsluiting vanzelf eindigen. Ctrl+C blijft beschikbaar als noodstop.
- Neem de twee nieuwe runtime-modules mee in rollback-bescherming en in de handmatige herstelprocedure.
- Voeg regressietests toe voor readiness, meerdere tabs, herladen, heartbeat-timeout en gecontroleerd afsluiten.

# Examenverwerker 0.19.36

## 0.19.36 — meerledige gesloten classificatievragen herkennen
- Herken genummerde classificatievragen met drie antwoordcategorieën, waaronder de combinatie groter, kleiner en gelijk gebleven.
- Herken samengestelde categorieën met een gedeeld achtervoegsel, zoals molecuul-, cel-, orgaan- of organisme-niveau, als vier afzonderlijke antwoordalternatieven.
- Start lokale OCR bij genummerde indeelopdrachten wanneer de PDF-tekstlaag geen antwoordcategorieën oplevert, bijvoorbeeld doordat vetgedrukte tekst ontbreekt in de geëxtraheerde tekst.
- Gebruik dezelfde herkenning bij de handmatige wijziging van het vraagtype naar 'gesloten'.
- Voeg regressietests toe voor beide voorbeeldvormen, de OCR-terugval, de handmatige herdetectieroute en negatieve voorbeelden. De detector keurt geen antwoorden automatisch goed.

# Examenverwerker 0.19.35

## 0.19.35 — bewaak scheiding na het leren van fragmentgrenzen
- Controleer vraag/context-grenzen opnieuw nadat vraaggrensleren, contextgrensleren en handmatige visuele referenties zijn toegepast.
- Wanneer die onafhankelijke correcties een overlap veroorzaken, herstel alleen de betrokken fragmenten naar hun oorspronkelijke, genormaliseerde automatische grenzen.
- Behoud leerverbeteringen van fragmenten die niet aan de overlap deelnemen.
- Herhaal de controle wanneer het terugzetten van één fragment een tweede conflict blootlegt.
- Laat opgeslagen docentselecties, bron-PDF's en eerder vastgelegde automatische nulmetingen ongemoeid.
- Voeg regressietests toe voor grote overlaps, kettingeffecten, meerdere conflicten en behoud van niet-betrokken correcties.

# Examenverwerker 0.19.34

## 0.19.34 — vraag- en contextgrenzen op de lange opgavenafbeelding
- Herken afzonderlijke context op de volgende bronpagina ook wanneer deze al binnen de automatische uitsnede van de voorafgaande vraag valt.
- Verplaats de ondergrens naar de laatste volledig witte pixelrij vóór de context; behoud zichtbare voortzetting van de vraag die vóór de context staat.
- Pas geen algemene afkapregel op de paginagrens toe: zonder afzonderlijk contextbewijs blijft een meerpagina-vraag intact.
- Houd vraag- en contextfragmenten gescheiden en voorkom overlap op de volledige lange afbeelding.
- Voeg vier regressietests toe en maak de echte-examendiagnose gelijk aan de productie-aanroep.

# Examenverwerker 0.19.33

## 0.19.33 — genummerde classificatievragen herkennen
- Herken genummerde indeelopdrachten waarbij de leerling per kenmerk één van twee categorieën moet noteren, ook wanneer beide categorieën een gedeeld zelfstandig naamwoord gebruiken.
- Voorbeeld: `geslachtelijke voortplanting` tegenover `ongeslachtelijke voortplanting`.
- Bewaar de twee categorieën als gesloten antwoordvorm; gewone beschrijvende vragen over dezelfde begrippen blijven open.
- Voeg regressietests toe voor de echte HAVO 2025 tijdvak 1-vraag 19-formulering, een tweede categoriepaar en open vergelijkingsvragen.

## 0.19.32 — bronpagina's bewaken bij grensanalyse
- Vergelijk automatische en handmatige fragmentgrenzen alleen wanneer boven- én onderrand aan dezelfde bronpagina('s) zijn toegewezen.
- Registreer pagina-mismatches en niet-verifieerbare paginatoewijzingen afzonderlijk; gebruik deze gevallen niet voor pixeloffsets of medianen.
- Voeg regressietests toe voor afwijkende pagina's, meerpaginafragmenten, ontbrekende metadata en compatibiliteit van de vergelijkingshelper.

## 0.19.32 — wel/niet als gesloten antwoordvorm bewaren
- Herken "wel / niet", "wel/niet" en "wel of niet" als gesloten antwoordvorm zonder ze om te zetten naar kunstmatige antwoordopties A en B.
- Behoud de afzonderlijke gesloten antwoordvormweergave en laat expliciet aangetroffen meerkeuzeopties, waaronder A–F-combinatietabellen, ongemoeid.
- Voeg regressietests toe voor de drie schrijfwijzen, de gesloten classificatie, de bewaarde antwoordvorm en lege opties.
- Herken meerkeuzeopties met gestapelde tellers/noemers (bijvoorbeeld A: 1/4) wanneer de PDF-tekstlaag de breuk op afzonderlijke regels zet.
- Gebruik bij expliciete vragen naar een afbeelding, grafiek, tekening of schema de bestaande visuele optiedetectie als controleerbaar voorstel voor afbeeldingsopties.
- Voeg regressiegevallen toe op basis van HAVO 2025 tijdvak 2, vragen 4, 7, 32 en 36. De docent blijft iedere optie en de volgorde controleren.

## Analyse en synchronisatie duidelijker gekoppeld
- De analyseactie start automatisch een GitHub-synchronisatie wanneer een verbinding is ingesteld.
- Wanneer al een synchronisatie loopt, wordt de nieuwste analyse automatisch voor een vervolgronde ingepland.
- De API en bibliotheek tonen nu afzonderlijk of de synchronisatie direct is gestart, is ingepland, of niet kon worden gestart.


## 0.19.31 — combinatietabellen bij gesloten antwoordvormen behouden
- Bewaar expliciet herkende A-F-antwoordopties wanneer de vraagtekst ook een gesloten antwoordpaar bevat, zoals "aangeboren / verworven". Het antwoordpaar blijft beschikbaar als gesloten antwoordvorm, maar vervangt geen bestaande tabelkeuzes.
- Voeg een regressietest toe op HAVO 2024 tijdvak 2, vraag 26: zes combinaties A-F blijven behouden terwijl het vraagtype "gesloten" en de antwoordvorm "aangeboren / verworven" worden herkend.

## 0.19.30 — grensoffsets gelijk wegen per onafhankelijk examen
- Bereken grensoffsets eerst als mediaan binnen ieder examen en daarna als mediaan over de onafhankelijke examens. Eén examen met veel vragen krijgt zo niet meer gewicht dan een examen met weinig vragen.
- Pas deze weging toe op documentbrede offsetprofielen, legacy-lay-outfamilies en exacte/kernachtige visuele grensfamilies, voor boven- en onderranden afzonderlijk.
- Voorbeelden zonder aantoonbare examenidentiteit tellen niet mee bij het bepalen van offsetmedianen. Handmatige eindgrenzen zonder betrouwbare automatische nulmeting blijven uitsluitend visuele referenties; er worden geen pixeloffsets uit afgeleid.
- Voeg een regressietest toe waarin tien voorbeelden uit één examen worden afgezet tegen één voorbeeld uit elk van twee andere examens.

## Aanvullende leerdata-normalisatie
- Negeer bij de vraagoptievergelijking een standaardlabel tekst wanneer de optie geen tekst of afbeelding bevat. Dit voorkomt dat lege standaardvelden als docentcorrectie in de leerfrequenties belanden.
- Pas dezelfde normalisatie toe in de inhoudsvrije samenvatting, de historische feedbackexport en de gewijzigde-veldenanalyse.
- Voeg regressietests toe voor zowel feedbackrecords als geaggregeerde leerpatronen.
## 0.19.29 — gesloten antwoordvormen bewaren en opnieuw herkennen
- Bewaar het concrete antwoordvormlabel (zoals periode a / periode b, aangeboren / verworven en stimulering / remming) bij de vraagtypecontrole; de validatielaag filtert het niet langer weg.
- Geef de antwoordvorm ook terug vanuit de herdetectieroute wanneer het vraagtype handmatig op gesloten wordt gezet. Herken de vorm aanvullend via lokale OCR wanneer de PDF-tekstlaag tekortschiet.
- Herstel een ontbrekend antwoordvormlabel bij het heropenen van een eerder gecontroleerde gesloten vraag, zonder opgeslagen docentkeuzes of de oorspronkelijke automatische nulmeting te overschrijven.
- Toon het herkende label direct in de reviewinterface en sla het samen met de vraagtypecorrectie op.
- Registreer alleen aanwezigheid en wijzigingsvlaggen in de privacyveilige leerfeedback; antwoordvormtekst wordt niet in de leerexport opgenomen.
- Voeg regressietests toe voor validatie, heropenen, browserkoppeling en privacyveilige aggregatie.

## 0.19.28 — vergelijkbare grensreferenties nauwkeuriger toepassen
## 0.19.28 — vergelijkbare grensreferenties nauwkeuriger toepassen
- Vergelijk bij handmatige visuele referenties niet alleen de familieklasse, maar ook de sterkte van de overeenkomst tussen de huidige grens en nabije witte regels.
- Verplaats een bestaande voorstelgrens binnen maximaal 40 pixels en op dezelfde bronpagina alleen wanneer de kandidaat aantoonbaar beter past; bij vergelijkbare families geldt minimaal 0,06 scoreverbetering.
- Behoud de voorrang van exacte en kernfamilies, de controle op voldoende onafhankelijke examens, de overlapbeveiliging en de onveranderde handmatige selecties.
- Voeg een regressietest toe voor het geval waarin zowel de bestaande grens als de kandidaat op de brede vergelijkbare familie aansluiten, maar de kandidaat duidelijk beter past.

## 0.19.27 — historische grenscorrecties veilig hergebruiken
- Herken oude feedbackrecords die aan de bron-PDF-hash waren gekoppeld, maar uitsluitend wanneer de huidige bron-PDF-hash én de opgeslagen hash van de lange afbeelding onafhankelijk overeenkomen.
- Herstel een oude automatische nulmeting alleen per fragment wanneer de bewaarde offsets de actuele handmatige boven- en ondergrens exact reconstrueren.
- Laat handmatig toegevoegde of samengevoegde contextgroepen geen volledig beschikbare vraaggrenzen blokkeren. Contexten zonder een exact overeenkomend automatisch voorstel blijven als handmatige visuele referenties beschikbaar.
- Geef bij het kiezen van historische feedback altijd voorrang aan een record met een exacte hash van de lange afbeelding boven een ouder record met alleen de PDF-hash.
- Voeg regressietests toe voor hashvalidatie, exacte reconstructie, gedeeltelijke contextdekking en gecombineerde automatische/handmatige contextfeedback.

## 0.19.26 — structureel grensleren
- Uitgebreide visuele kenmerken rond fragmentgrenzen: kaders inclusief plaatsing en breedte, afstand tot titels en tekstregels, witruimte, lijnen en beeldvulling op twee schalen.
- Nieuwe vergelijkingslaag vindt structureel vergelijkbare grenssituaties, ook als niet alle kenmerken exact gelijk zijn. De belangrijkste structurele kenmerken wegen zwaarder dan lokale beeldruis.
- Correctie-offsets worden per examen samengevat voordat examens onderling worden gewogen. Minimaal vijf voorbeelden uit minimaal drie onafhankelijke examens zijn vereist.
- Dezelfde structurele overeenkomst wordt gebruikt voor handmatige referentiegrenzen wanneer geen betrouwbare automatische nulmeting beschikbaar is. Er wordt alleen naar bestaande witte scheidingsregels binnen dezelfde bronpagina gezocht.
- Geen automatische goedkeuring en geen wijziging van opgeslagen handmatige grenzen.

## 0.19.25 — bestaande fragmentreviews benutten voor automatisch leren
- Voeg een idempotente backfill toe aan de handmatige analyseactie. Bestaande goedgekeurde fragmentreviews van opgaven, uitwerkbijlagen, correctievoorschriften en aanvullingen worden meegenomen.
- Gebruik een automatische nulmeting alleen wanneer de afbeeldingshash overeenkomt en alle huidige vraag- en contextfragmenten volledig door die nulmeting worden afgedekt.
- Controleer bij historische vergelijkingen of de opgeslagen automatische grenzen plus offsets de actuele docentgrenzen exact reconstrueren. Bij ontbrekende of verouderde nulmetingen worden uitsluitend visuele kenmerken van de definitieve handmatige grenzen geregistreerd.
- Laat verouderde pixelcoördinaten buiten het leerprofiel. De opgeslagen selecties, PDF's en gestitchte bronafbeeldingen blijven ongewijzigd.
- Voeg regressietests toe voor volledige grensdekking, terugval naar handmatige referenties, geldige automatische vergelijkingen en verouderde coördinaten.

## 0.19.23 — herstel automatische template-updates
- Voeg `tools/repair-analysis-ui.ps1` toe als veilige eenmalige herstelroute wanneer een bestaande installatie haar HTML-template niet heeft bijgewerkt. Het script omzeilt de GitHub REST API, controleert de installatiemap en de samenhang van HTML, JavaScript en backend, respecteert een actieve rollbackpauze en maakt terugvalkopieën voordat uitsluitend geselecteerde programmabestanden worden vervangen.
- Controleer de herstelprocedure met de Windows PowerShell-parser en regressiecontracten.
- Voeg `templates/` toe aan de expliciete allowlist van de automatische updater. Daardoor worden `templates/index.html` en toekomstige programmabrede HTML-templatewijzigingen voortaan meegenomen in veilige updates.
- Voeg een regressietest toe die controleert dat `templates/index.html` wordt opgenomen in de update-inventaris en niet langer buiten de updater valt.
- Werk de zichtbare startversie gelijk aan de pakketversie bij.

## 0.19.22 — veilige vergelijking met gesynchroniseerde grensleerdata
- Herken de actuele exportvelden `exam_key`, `source_sha256`, `revision` en `reviewed_at`, naast oudere lokale veldnamen.
- Selecteer per examen, documenttype en bron-PDF uitsluitend de laatste feedbackrevisie.
- Gebruik een historische automatische grens alleen wanneer de bijbehorende opgeslagen correctie-offsets de huidige definitieve handmatige boven- en ondergrens exact reconstrueren.
- Vergelijk uitsluitend grenzen die aantoonbaar bij dezelfde huidige stitched afbeelding horen; niet-overeenkomende historische voorbeelden blijven buiten de vergelijking.
- Verwijder de reconstructie-fallback met de huidige detector. Als een stitched afbeelding is gewijzigd en geen passende automatische nulmeting beschikbaar is, worden uitsluitend de handmatige eindgrenzen visueel beschreven.
- Voeg regressietests toe voor de gesynchroniseerde exportschema's, exacte grensverificatie en de gewijzigde-afbeelding-situatie.

# Wijzigingen Examenverwerker 0.19.18

## 0.19.18 — visuele controle van opgeslagen fragmentgrenzen
- Breid de handmatige analyseactie uit met een inventaris van alle aanwezige `exam-long.png`-afbeeldingen en hun opgeslagen fragmentselecties.
- Genereer afzonderlijke overlay-afbeeldingen met boven- en ondergrenzen, vraag-/contextlabels, paginakoppeling en kenmerken van de bladspiegel.
- Markeer coördinaten die niet meer overeenkomen met de actuele afbeelding; teken deze grenzen gestippeld en pas ze niet automatisch aan.
- Leg per grens een menselijke beoordeling vast als nog openstaand: te hoog, te laag of correct. De analyse wijzigt geen opgeslagen docentbeslissingen of detectorregels.
- Synchroniseer de overlay-afbeeldingen samen met de drie nieuwste analysepakketten en herstel ze op een tweede computer.
- Voeg regressietests toe voor bronintegriteit, verouderde coördinaten, analyse-retentie en herstel van overlaybestanden.

# Wijzigingen Examenverwerker 0.19.17

## 0.19.17 — gegevensborging tussen computers en gecontroleerde programmaverbetering
- Maak met de SQLite-back-up-API een consistente portable momentopname; upload nooit het actieve databasebestand rechtstreeks.
- Gebruik stabiele examensleutels en hernummer lokale database-ID's. Verwijder absolute lokale paden en tijdelijke browser-/base64-previewdata uit de remote kopie.
- Synchroniseer ook onafgeronde imports en hun bronbestanden, zodat een tweede computer het werk kan hervatten.
- Splits grote bestanden in gehashte chunks en publiceer het manifest pas nadat alle gegevensbatches zijn bevestigd.
- Behoud de laatst bevestigde databasebasis in checkpoints; hervat uploads na offline storingen en herstart.
- Herstel remote gegevens vóórdat de lokale database wordt geopend. Maak eerst een lokale herstelkopie en blokkeer conflicten zonder stilzwijgend te overschrijven.
- Herstel remote gegevens ook wanneer GitHub pas na de eerste appstart wordt ingesteld; een lege lokale database kan geen bestaande remote bibliotheek overschrijven.
- Herhaal een mislukte remote herstelcontrole automatisch na tijdelijke netwerk- en rate-limitfouten, maar sta geen upload toe voordat herstel is gelukt.
- Voeg een handmatige workflowanalyse toe met veldniveauverschillen tussen automatische voorstellen en docentbeslissingen, plus regressie- en dekkingsinformatie. Het analysepakket bevat geen vraag-/antwoordteksten en wijzigt geen detector automatisch.
- Bewaar vijf rollbacksets; voeg expliciete PowerShell-acties toe voor terugzetten en hervatten van automatische updates.
- Archiveer verouderde audits en blauwdrukken; verwijder ongebruikte lege leerdata-placeholders.
- Voeg regressietests toe voor herstel op een tweede computer, onafgeronde imports, retries, chunks, manifestvolgorde, ID-hernummering, privacy en rollback.

## Automatische programmaupdates
- Controleer bij iedere start de actuele commit van de vaste branch `bouw/examenverwerker-0.19-voorzichtig`.
- Haal uitsluitend gewijzigde programmabestanden op; Git en handmatige fetch/pull-acties zijn niet nodig.
- Download alle wijzigingen eerst en controleer de Git-blobhash voordat bestanden worden vervangen.
- Bewaar een herstelkopie en voer bij een fout een rollback uit.
- Bescherm de lokale examendatabase, bronbestanden, synchronisatiebestanden, GitHub-token, instellingen en virtuele omgeving.
- Voer updates uit vóór de lokale webserver start, zodat actieve bestanden nooit tijdens gebruik worden vervangen.
- Bij een ontbrekende internetverbinding start de bestaande lokale versie gewoon door.
- Voeg regressietests toe voor padbeveiliging, Git-hashcontrole en uitsluiting van lokale gegevens.

## 0.19.16 — branchbewaking en diagnostiekexport
- Sanitizeer JSON-caches recursief vóór upload: lokale paden, tijdelijke afbeeldings-URL's en base64-previewdata worden verwijderd; ongeldige JSON wordt overgeslagen. Losse TXT-bestanden worden niet geüpload.
- Plaats alle gesynchroniseerde examens, bronregisters, leerdata, diagnostiek en het synchronisatiemanifest onder `examenverwerker/0.19/synced-data/`; de hoofdmap en README van de Bioscope-site blijven onaangeroerd.

- Stel de standaardbranch in op `bouw/examenverwerker-0.19-voorzichtig`; de API en interface gebruiken dezelfde standaard.
- Controleer bij het opslaan van de verbinding of de opgegeven branch echt bestaat.
- Stop wanneer de ingestelde branch ontbreekt. Maak nooit stilzwijgend een branch vanaf `main` en schrijf nooit naar een andere branch.
- Synchroniseer naast de volledige leerdata-export ook `learning/diagnostics.json`: taakdekking, aantallen onafhankelijke examens, inhoudsvrije regressiecasussen en layoutfamilies.
- Houd de diagnostiekexport vrij van vraag-/antwoordtekst, lokale paden en lokale database-ID's.
- Voorkom dat foutmeldingen van lokale bestandslezingen absolute paden naar de computer bevatten.
- Voeg regressietests toe voor de expliciete branch, het ontbreken van fallback naar `main` en de diagnostiekexport.


## Herstel CV-herkenning antwoord F

- De antwoordherkenning accepteerde tot nu toe alleen antwoordletters A-E. Correctievoorschriften met antwoord F werden daardoor ten onrechte als open antwoord weergegeven.
- Breid de herkenning van losse, inline en tabelvormige meerkeuzeantwoorden uit naar A-F.
- Pas dezelfde letterreeks toe in de echte-examendiagnostiek, zodat de diagnosefilter antwoord F niet meer afwijst.
- Voeg regressietests toe voor HAVO 2026 tijdvak 2, vragen 4 en 32: antwoord F met maximumscore 2 moet als meerkeuzeantwoord worden herkend en de score moet worden uitgelezen.


## 0.19.16 — herkenning van aanvullingen op het correctievoorschrift

- Herken de samengestelde officiële bestandsnaamsuffixen `-c-a` en `-c-a1_0` als aanvulling op het correctievoorschrift.
- Geef de specifiekere aanvullingcode voorrang op de algemene correctievoorschriftcode `-c`.
- Gebruik bij de leerdata-export altijd het door de docent bevestigde documenttype; bewaar een afwijkende automatische suggestie apart voor diagnose.
- Markeer ontbrekende maximumscorevergelijkingen expliciet en blokkeer de integriteits- en eindcontrole totdat de puntenscores opnieuw zijn gecontroleerd.\n- Voeg regressietests toe op basis van twee daadwerkelijk gesynchroniseerde examenbestanden en de gevonden exportinconsistentie.

## 0.19.14 — robuuste, hervatbare GitHub-synchronisatie

- Upload gewijzigde bestanden in kleine, deterministische batches (maximaal 10 bestanden en 8 MiB brondata per batch; een groter afzonderlijk bestand blijft een eigen batch).
- Maak per batch een afzonderlijke Git-commit. De lokale hashstaat wordt na iedere geslaagde commit atomisch bijgewerkt.
- Bij een fout of herstart worden eerder afgeronde batches overgeslagen; alleen nog ontbrekende of gewijzigde bestanden worden opnieuw aangeboden.
- Tijdelijke HTTP-fouten (waaronder 408, 429, 500, 502, 503 en 504) en netwerk-time-outs krijgen maximaal vijf pogingen met oplopende wachttijden. Rate-limitheaders worden waar mogelijk gevolgd.
- Na een onduidelijke fout bij het bijwerken van de branch wordt de actuele GitHub-branch gecontroleerd; een commit die al is verwerkt, wordt niet onnodig opnieuw aangemaakt.
- Verhoog de HTTP-time-out naar 180 seconden en log tijdelijke retries zonder tokens of documentinhoud te registreren.
- Toon live voortgang: aantal bestanden, percentage, MB, batchnummer en huidig bestand. De status blijft na een fout beschikbaar.
- Voeg regressietests toe voor batchgrenzen, HTTP 502-retry en hervatten na een mislukte batch.

## 0.19.13 — automatische GitHub-synchronisatie

- Synchroniseer bron-PDF's, stitched afbeeldingen, snippets en JSON-evidence automatisch na metadata-bevestiging en afgeronde workflowstappen.
- Voeg per examen een bronvermelding toe op basis van PDF-auteursmetadata en instantievermeldingen op de eerste pagina's; onbekend auteurschap wordt niet geraden.
- Bewaar GitHub-tokens uitsluitend in Windows Credential Manager.
- Gebruik inhoudshashes, incrementele blobuploads en één atomische Git-commit per synchronisatieronde.
- Voeg een synchronisatie-instellingenpaneel toe aan de examenbibliotheek.
- Verwijder de handmatige leerdata-dashboard- en exportknop; de interne API blijft voor compatibiliteit beschikbaar.
- Sluit SQLite, lokale database-ID's en absolute paden uit van synchronisatie.

## 0.19.12 — leren van onafhankelijke, laatste beoordelingen

- Gebruik per examen, taak en bron-PDF alleen de laatst opgeslagen feedbackmomentopname voor actieve leerprofielen; append-only historie blijft behouden.
- Vraagstartkenmerken vereisen minimaal vijf labels uit drie onafhankelijke examens.
- Fragmentgrens- en layoutprofielen vereisen minimaal vijf correcties uit drie onafhankelijke examens.
- Exporteer `reviewed_at` en een oplopend revisienummer zodat historische momentopnamen reproduceerbaar blijven.
- Vul ontbrekend documenttype, niveau, jaar en tijdvak aan vanuit de bevestigde examenmetadata.
- Normaliseer numerieke x-bands zodat oude en nieuwe featurewaarden betrouwbaar overeenkomen.
- Bewaar bij nieuwe vraaganalyses het getoonde automatische voorstel apart van de docentbeslissing; diagnostiek kan verschillen in vraagtype, punten en antwoordopties op veldniveau tonen.
- Voeg regressietests toe voor revisieselectie, onafhankelijke dekking en metadataherstel.

## 0.19.11 — volledige examenleerexport

- De export bevat nu alle afgeronde workflowstappen per examen, niet alleen de append-only feedbacktabel.
- Vraagstarts, fragmenten, vraagtypen, punten, antwoordopties en documentkoppelingen blijven daardoor beschikbaar als gecontroleerde leerevidence.
- Niet-afgeronde stapconcepten worden niet als trainingsvoorbeeld geëxporteerd.
- Examens zonder afgeronde inhoudelijke review worden expliciet gemarkeerd als holdout-kandidaten.
- Bronbestandsnamen en SHA-256-hashes blijven behouden voor koppeling aan de oorspronkelijke PDF's; lokale database-ID's en bestandspaden worden verwijderd.
- Regressietests toegevoegd voor pseudonimisering, behoud van afgeronde evidence en scheiding van onbewerkte examens.


## 0.19.10 — reproduceerbare leerdata-export

- De leerdata-export bevat een stabiele pseudonieme examenidentiteit, recordidentiteit en bronhash.
- Hierdoor kunnen correcties per examen worden gegroepeerd en kunnen complete examens als onafhankelijke train-, validatie- en testeenheden worden behandeld.
- De lokale examen-ID's en bestandspaden worden niet geëxporteerd; de bron-PDF's blijven buiten de JSON-export.
- Tests toegevoegd voor determinisme, groepering en scheiding tussen examens.

# Versie 0.19.9 — privacyveilige regressiecasussen uit feedback

- Herstel de telling van onafhankelijke examens: de opslagquery levert het interne examen-ID mee aan de lokale diagnostiek.
- De API retourneert uitsluitend aantallen; interne examen-ID's worden niet naar de browser teruggestuurd.
- Bouw stabiele regressiecasussen uit expliciet beoordeelde detectorfeatures en relatieve grenscorrecties.
- Casussen sluiten vraagtekst, antwoordtekst, bestandsnamen, absolute coördinaten, vraag-/paginanummers en examen-ID's uit.
- Identieke voorbeelden worden gegroepeerd met een stabiele hash; het aantal observaties en onafhankelijke examens blijft zichtbaar.
- Onvolledige, niet-gelabelde of niet-reproduceerbare voorbeelden worden overgeslagen en geteld.
- Regressiechecks toegevoegd voor stabiliteit, deduplicatie, exam-level spreiding en het uitsluiten van broninhoud.
- Het dashboard toont complete layoutfamilies met onafhankelijke examendekking; onvolledige lay-outs worden uitgesloten.
- Geen automatische detectorwijzigingen; docentcontrole blijft verplicht.

# Versie 0.19.8 — spreiding van feedback over examens

- Feedbackobservaties en unieke examens worden afzonderlijk geteld.
- Diagnostiek meldt ontbrekende examenidentiteiten en vereist menselijke interpretatie.
- Geen automatische wijzigingen aan detectoren.

# Versie 0.19.8 — layoutfamilies en onafhankelijke partitionering

- Inhoudsarme layoutfamilies op discrete kenmerken.
- Validatie van exam-ID's en train/validation/test-indeling; geen automatische datasetindeling.
- Tests voor familieaggregatie en partition-integriteit.

# Versie 0.19.6 — geteste diagnostiek-helper

- Diagnostiek uit de API verplaatst naar een afzonderlijke, pure helper.
- Regressietests toegevoegd voor veldverschillen, ontbrekende keys, frequenties en afscherming van lijstinhoud.
- Validatieprotocol vastgelegd.

# Versie 0.19.5 — diagnostiek leerbank

- Diagnose-endpoint en dashboardoverzicht van terugkerende afwijkingen tussen automatische voorstellen en docentacceptatie.
- Geen ruwe PDF-inhoud en geen automatische detectorwijzigingen.

# Versie 0.19.4 — leerbankdashboard

- Dashboard toegevoegd aan de examenbibliotheek voor overzicht van feedbackrecords en voorbeelden per detectietaak.
- JSON-export van gestructureerde feedback vanuit de interface.
- De dashboardweergave wijzigt geen detectie, review of goedkeuring.

# Versie 0.19.3 — leerfeedback overzicht en export

- API-endpoints toegevoegd voor een overzicht van geregistreerde reviewfeedback en een JSON-export voor inspectie/backup.
- Export bevat feedbackrecords en taaklabels, maar geen bron-PDF's, inhoudelijke tekstblokken, bestandslocaties of exammetadata.
- Docentbeslissingen blijven leidend; geen automatische goedkeuring.

# Versie 0.19.2 — contextpagina's zonder vraagstart en stabiele grensbediening

- Een contextfragment mag nu op een PDF-pagina staan waarop geen vraagstart voorkomt. De fysieke pagina verankert de uitsnede; het technische vraagstartanker is optioneel en staat los van de inhoudelijke koppeling aan vragen.
- Bij het loslaten van een fragmentgrens wordt de laatste positie verwerkt zonder een extra automatische scrollstap.
- Scrollsynchronisatie wordt tijdens het slepen en kort na pointerup geblokkeerd, zodat een laat browser-scroll-event de afbeelding niet alsnog verplaatst.
- Regressietests toegevoegd voor context-only pagina's en de scrollbeveiliging rond pointerup.
- Versieaanduidingen, Windows-rooktest en GitHub Actions-testartifact bijgewerkt naar 0.19.2.

# Versie 0.19.1 — meerregelige antwoordopties en juiste gesloten antwoordvorm

- Antwoordopties in stap 4 worden in meerregelige tekstvelden getoond en bewerkt. Regeleinden blijven bij automatisch opslaan en eindcontrole behouden.
- Genummerde opdrachten waarbij achter iedere uitspraak juist/onjuist moet worden genoteerd, krijgen de gesloten antwoordvorm zonder fictieve A/B-meerkeuzeopties.
- Regressietests toegevoegd voor meerregelige opties en juist/onjuist-beoordeling per genummerde uitspraak.
- Grensslepen springt niet meer naar een verafgelegen witte strook; de cursor moet de bedoelde witruimte eerst naderen. Scrollsynchronisatie wordt tijdens slepen onderdrukt en pointer-events worden op het volledige overlay vastgehouden.
- Automatische contextvoorstellen en hun afbeeldingen worden op basis van de documenthash en goedgekeurde vraagstarts hergebruikt. Bij handmatig geselecteerde contexten wordt de onnodige PDF-rendering overgeslagen.
- De browser herhaalt een idempotent GET-verzoek één keer bij een tijdelijke HTTP 500/502/503/504-fout. Wijzigende verzoeken worden nooit automatisch herhaald.
- De backend registreert langlopende API-verzoeken en volledige uitzonderingen in het lokale serverlog, zodat vertragingen en interne fouten gericht te onderzoeken zijn.
- Fragmentgrenzen leren niet langer uitsluitend één globale verschuiving per documenttype: goedgekeurde correcties worden ook gegroepeerd naar relatieve paginazone, fragmenthoogte, paginavorm en witruimteband. Een layoutprofiel wordt pas toegepast na minimaal drie vergelijkbare voorbeelden; bestaande handmatige grenzen blijven leidend.
- Versieaanduidingen, Windows-rooktest en testartifact bijgewerkt naar 0.19.1.

# Versie 0.19.0 — stabiele fragmentbediening en documentgerichte synchronisatie

- Behoudt de volledige verwerkingslogica van 0.18.19; deze release bevat uitsluitend gerichte verbeteringen aan de bediening van de gestitchte fragmentreview.
- Vervangt procentuele scrollkoppeling door koppeling aan het dichtstbijzijnde fragment in de bronpositie van het document.
- Voorkomt terugkoppeling tussen de twee scrollpanelen tijdens handmatig slepen van fragmentgrenzen.
- Beperkt grensupdates tot één visuele frame-update, zodat snelle pointer-events geen onnodige herhaalde layout- en scrollacties veroorzaken.
- Voegt regressiecontracten toe voor documentankers, eenrichtingssync tijdens slepen en behoud van bestaande fragmentbediening.

# Versie 0.19.0 — importbundels voor officiële examenbestanden

- Importbundeling herkent nu ook bron-/distributiesuffixen ná de documentcode, zoals `-o-spr`.
- Opgaven en correctievoorschrift met dezelfde niveau-, vakcode-, jaar- en tijdvakbasis worden nu samen in één examenbundel geplaatst.
- Tijdvak 1 en tijdvak 2 blijven afzonderlijke examenbundels.
- De server gebruikt dezelfde normalisatie voor de examenaam.
- Een regressietest gebruikt de vier concrete havo-bestandsnamen uit de praktijksituatie en controleert dat precies twee bundels met elk twee bestanden ontstaan.

# Versie 0.18.18 — officiële examenbestandsnamen herkennen

- De importherkenning leest nu niveau-afkortingen zoals `vw` als `vwo` en zet tweecijferige jaartallen zoals `24` om naar `2024`.
- Tijdvak en documenttype worden positioneel herkend. De documentcode hoeft niet langer het laatste onderdeel van de bestandsnaam te zijn; aanvullende codes zoals `spr` mogen erachter staan.
- De losse letter `a` vóór het jaartal wordt niet verward met de code voor een aanvulling op het correctievoorschrift.
- Regressietests toegevoegd voor `vw-1018-a-24-2-o-spr.pdf`, de vier documenttypen en de combinatie met metadata van de eerste PDF-pagina.

# Versie 0.18.18 — lege OCR-resultaten veilig afhandelen

- De OCR-verwerking behandelt een RapidOCR-resultaat zonder herkende tekst (waarbij `boxes` en `txts` None zijn) als een normale lege uitkomst.
- Een lege of afwijkende OCR-uitkomst bij één afbeelding onderbreekt de verwerking van volgende afbeeldingen en examenvragen niet meer.
- Zowel het huidige RapidOCR-resultaatobject als het oudere tupleformaat worden veilig afgehandeld.
- Regressietests toegevoegd voor een None-resultaat, lege resultaatarrays, een leeg resultaat vóór een volgende afbeelding en het oudere tupleformaat.

# Ontwikkelwijziging — gesloten antwoordalternatieven in stap 4

- De optie-editor blijft nu ook zichtbaar wanneer een vraag handmatig als gesloten antwoord wordt geclassificeerd.
- De editor krijgt een eigen titel en toelichting voor binaire of andere gesloten antwoordalternatieven.
- Bestaande antwoordopties en handmatige correcties blijven behouden bij het wisselen van vraagtype.
- Gesloten vragen zonder gedetecteerde alternatieven blijven geldig; wanneer er wel alternatieven zijn vastgelegd, worden ze op volledigheid gecontroleerd.
- Regressietests toegevoegd voor de zichtbaarheid van de editor, het behoud van correcties en de herkenning van ongemarkeerde binaire paren.
- De volledige regressiesuite vond één verouderde frontend-contractassertie die nog de oude editorlogica verwachtte. Die test is bijgewerkt; een nieuwe volledige CI-uitvoering moet de reparatie nog bevestigen.

# Versie 0.18.16 — afzonderlijke verwijdering van examenwerkruimtes

- In de examenbibliotheek staat bij ieder niet-gepubliceerd examen een afzonderlijke verwijderactie.
- De actie vraagt expliciete bevestiging en noemt de gevolgen: bron-PDF's, afgeleide bestanden, correcties en workflowvoortgang worden verwijderd.
- De API controleert het examen-ID, beschermt gepubliceerde examens en verwijdert de databasegegevens en uitsluitend de bijbehorende examenmap.
- Regressietests controleren de databaseverwijdering, bestandsopruiming, bescherming van publicaties en de bediening in de bibliotheek.

# Versie 0.18.15 — betrouwbare importbundels en Windows-teststart

- De importbundelfunctie staat in een afzonderlijk bestand en wordt met echte bestandsnamen getest. Opgaven, correctievoorschrift, uitwerkbijlage en aanvulling met dezelfde examenbasis vormen één importbundel.
- De titel van een examen wordt op dezelfde suffixregels gebaseerd en is niet langer afhankelijk van welk document als eerste is geselecteerd.
- De FastAPI/OpenAPI-versie wordt rechtstreeks uit `__version__` gelezen; HTML, API, startbestanden, documentatie en Windows-testartifact gebruiken dezelfde releaseaanduiding.
- De CI voert naast de regressietests een Windows-rooktest uit die de echte `start-test.bat` start, de webinterface en API-versie controleert en verifieert dat de testbibliotheek geïsoleerd en leeg begint.

# Versie 0.18.14 — technische pagina-ankers los van inhoudelijke contextkoppelingen

- Contextfragmenten worden technisch verankerd aan een goedgekeurde vraagstart op dezelfde PDF-pagina. Dit anker bepaalt uitsluitend de technische plaatsing en paginagrens.
- Meerdere contextfragmenten op dezelfde pagina mogen hetzelfde technische anker delen.
- De inhoudelijke koppeling via `question_numbers` blijft onafhankelijk en mag verwijzen naar vragen op andere pagina's. Deze koppeling wordt niet afgeleid uit of beperkt door het technische anker.
- Een duidelijke validatiefout verschijnt alleen wanneer op de pagina van het contextfragment geen goedgekeurde vraagstart beschikbaar is.
- Regressietest toegevoegd voor meerdere contextfragmenten op dezelfde pagina met verschillende inhoudelijke vraagkoppelingen en hetzelfde technische anker.
- De zichtbare versieaanduiding en de cacheversies van CSS/JavaScript worden nu rechtstreeks uit `__version__` gelezen. Daardoor kan de interface niet achterblijven op een oudere versie.
- De importbundeling verwijdert eerst de `.pdf`-extensie en herkent daarna de documentcodes `-o`, `-c`, `-u` en `-a`. Opgaven en bijbehorende documenten met dezelfde bestandsbasis worden zo als één examen geïmporteerd.
- Regressietests toegevoegd voor de dynamische versieaanduiding en het groeperen van documentbestanden.

# Versie 0.18.13 — context mag gekoppeld zijn aan vragen op vervolgpagina's
- Handmatige contextkoppelingen zijn niet langer beperkt tot vraagstarts op dezelfde PDF-pagina. Een contextbeschrijving kan op een eerdere pagina staan en bij vragen op meerdere volgende pagina's horen.
- Automatische contextvoorstellen blijven per PDF-pagina opgebouwd; alleen de expliciete docentkoppeling mag over pagina's heen lopen.
- De actuele fragmentgrenzen bepalen opnieuw het opgeslagen paginanummer. Een verouderd paginanummer uit de browser kan niet langer de actuele selectie overschrijven.
- Regressietest toegevoegd voor een contextfragment op pagina 2 dat aan een vraagstart op pagina 3 wordt gekoppeld.

# Versie 0.18.12 — stap 12 niet blokkeren bij ontbrekende CV-aanvulling

- De werkruimte markeert een ontbrekende CV-aanvulling ook als niet van toepassing wanneer de navigatie rechtstreeks bij antwoordherkenning (stap 12) uitkomt.
- Dit vangnet herstelt de optionele workflowstappen vóór antwoordherkenning en voorkomt dat een niet-geïmporteerd aanvullingsdocument als verplichte voorganger blijft staan.
- Een frontend-contracttest bewaakt deze directe route.

# Versie 0.18.11 — betrouwbare herkenning van gekleurde paginabodems

- Vraagfragmenten bewaren voortaan expliciet het nummer van de bronpagina waarop de goedgekeurde vraagstart staat.
- Contexten bovenaan een pagina worden gekoppeld aan de eerste vraagstart op diezelfde pagina. Contexten tussen vragen worden alleen gedeeld met vraagstarts op dezelfde pagina; een contextgroep loopt nooit automatisch door over een paginaovergang.
- Oude automatische contextkoppelingen zonder betrouwbare paginametadata worden niet langer globaal hersteld. De koppeling wordt ter controle aan de docent voorgelegd.
- Inhoud tussen pagina's die niet veilig als context kan worden gekoppeld, blijft behouden in het voorafgaande fragment in plaats van te verdwijnen.
- Regressietests controleren contexten binnen één pagina, contexten over een paginaovergang en de migratie van oude selecties.
- De echte-examendiagnose is hersteld na een onbedoeld letterlijk ingevoegde regeleindemarkering in het JSON-rapport.


- De detectie van lege ondermarges schat de achtergrondkleur nu uit een steekproef van de onderste 20% van de pagina. Daardoor worden ook pagina's met witte buitenhoeken en een lichtblauwe of lichtgrijze achtergrond correct opgeschoond.
- De regressietest simuleert expliciet een gekleurde achtergrond die net binnen de witte PDF-rand begint.
- De bestaande herstelactie in stap 3 blijft beschikbaar om oude fragmentgrenzen bewust te wissen en opnieuw te detecteren.

---

# Versie 0.18.10 — behoud van bronpixels en bijsnijden van alleen de ondermarge

- De visuele werkafbeeldingen behouden voortaan de volledige bronpagina, inclusief herhaalde voetteksten, paginanummers en annotaties. Automatische herkenning maskeert deze elementen niet meer.
- Definitieve opgaven- en CV-fragmenten snijden uitsluitend een aantoonbaar lege ondermarge weg wanneer het fragment tot de onderrand van de bronpagina doorloopt.
- Bovenmarges, interne witruimte, volledige paginabreedte en zichtbare tekst blijven behouden. Een fragmentgrens die vóór de pagina-onderrand ligt, wordt niet bijgesneden.
- De selectiecoördinaten worden na het bijsnijden terugvertaald naar PDF-coördinaten, zodat opgeslagen grenzen overeenkomen met de uiteindelijke afbeelding.
- De cacheversie wordt verhoogd, zodat eerder opgebouwde werkafbeeldingen met ontbrekende voetregels opnieuw vanuit de originele PDF worden opgebouwd.
- De Windows-startscripts, zichtbare applicatieversie, documentatie en testartifact zijn gelijkgetrokken op versie 0.18.10.
- Regressietests controleren het behoud van bovenmarges, interne witruimte, paginanummers, voetregels en de werking voor zowel opgaven als correctievoorschriften.

# Versie 0.18.9 — behoud van herhaalde vaktermen in de gestitchte afbeelding

- Herhaalde tekst in kop- en voetteksten wordt voortaan alleen gemaskeerd wanneer dezelfde tekst op meerdere pagina's op vrijwel dezelfde relatieve positie staat.
- Voorkomt dat herhaalde vaktermen of soortnamen in de bovenste paginamarge uit de gestitchte examenafbeelding verdwijnen.
- Verhoogt de cacheversie van de gestitchte afbeelding, zodat bestaande afbeeldingen met de oude opschoningsregel automatisch opnieuw worden opgebouwd.
- Voegt een regressietest toe voor de term E. coli op verschillende posities in de bovenmarge.

# Versie 0.18.8 — veilig toepassen van geleerde fragmentgrenzen

- De zelflerende fragmentcorrectie begrenst een nieuwe vraagstart nu expliciet tot ná de oorspronkelijke onderrand van de voorgaande vraag.
- De onderrand van ieder vraagfragment wordt bepaald ten opzichte van de aangepaste start van de volgende vraag. Een grote historische correctie kan daardoor geen overlap veroorzaken.
- Wanneer een geleerde correctie geen veilige combinatie van witte grensrijen oplevert, blijft het oorspronkelijke automatische voorstel behouden.
- De visuele contextfragmenten worden door de leerlaag niet gewijzigd.
- Een regressietest dekt nu ook uitzonderlijk grote geleerde offsets af.
- De interface- en documentatieversie is bijgewerkt naar 0.18.8.

# Versie 0.18.7 — daadwerkelijke adaptieve fragmentgrenzen

- Grenscorrecties bij vraagfragmenten worden nu actief vanaf drie expliciet gecontroleerde fragmenten per documenttype (in plaats van vijf).
- De geleerde mediaan-offset voor boven- en ondergrens wordt bij een nieuw examen als voorstel toegepast op de automatisch bepaalde vraagstarts. Individuele handmatige overrides blijven leidend.
- Regressietest toegevoegd die controleert dat drie grenscorrecties de leer-offset activeren.

# Versie 0.18.6 — stap 3 fragmentreview

- Contextgroepoverzicht is compacter: de losse vraagfragmentkaartjes worden niet langer onder iedere contextgroep herhaald; de details blijven beschikbaar via Contextdelen bekijken.
- Scrollposities van de examenstrook en inspector worden bij het opnieuw renderen behouden, zodat het beeld niet springt na het verschuiven van fragmentgrenzen.
- De automatische opslagdebounce na veldwijzigingen is verkort tot 90 ms om sneller door te kunnen werken.
- De titelrespons bij autosave triggert geen volledige DOM-herbouw meer, die onnodig scrollverschuiving veroorzaakte.
- In stap 3 is een zichtbare leerstatus toegevoegd met het aantal opgeslagen vraagstart-, grens- en contextcorrectievoorbeelden. De minimumdrempel voor activering blijft expliciet.
- Regressietests toegevoegd voor de compacte inspector, scrollbehoud, snelle autosave en zichtbare leerstatus.

# Reparatie na eerste CI-controle
- De eerste volledige CI-run vond twee testproblemen: een foutief pad in een bestaande frontend-contracttest en een CV-regel waarin regeleinden als de letterlijke tekens `\\n` waren opgeslagen.
- Beide zijn hersteld; de CV-scoreherkenning normaliseert nu zowel echte regeleinden als ge-escapete regeleinden voordat het scorelabel wordt gelezen.
- De CI-run voerde 153 tests uit; de overige tests slaagden, maar door deze twee bevindingen was de totale run niet geslaagd. De nieuwe testuitvoering moet de reparaties bevestigen.

# CV-maximumscores: gerichte OCR-terugval
- De herkenning leest maximumscores eerst uit de selecteerbare tekstlaag van het goedgekeurde CV-fragment.
- Alleen wanneer daar geen score wordt gevonden, wordt de lokale RapidOCR-engine op de exacte fragmentafbeelding gestart. Volledige pagina's en niet-goedgekeurde fragmenten worden niet verwerkt.
- De API geeft bij de score aan of deze uit de PDF-tekstlaag of via OCR is herkend, zodat de herkomst zichtbaar blijft in de analysegegevens.
- Regressietests toegevoegd voor beide routes, voor het overslaan van OCR wanneer die niet nodig is en voor schrijfvarianten als `Maximumscore: 2`.

# CV-tekstextractie: regressietest op afwijkende renderfactor

- Een regressietest controleert nu dat selectiecoördinaten uit een stitch met renderfactor 2.0 correct teruggezet worden naar PDF-coördinaten, zodat tekstlabels zoals `maximumscore 2` binnen de clip blijven.

# Reparatie CV-tekstextractie — renderfactor

- De omzetting van stitchpixel naar PDF-coördinaten gebruikt voortaan de werkelijke renderfactor uit paginametadata, in plaats van een vaste factor 1.25.
- Dit voorkomt verschoven tekstclips bij afwijkende paginagrootte of schaal, waardoor inhoud zoals maximumscores buiten het geselecteerde CV-tekstgebied kan vallen.
- De vaste factor blijft uitsluitend fallback voor metadata zonder bronbreedte.

## Herstel stap 12 — compatibiliteit met oudere antwoordreviews\n\n- Het ophalen van herkende antwoorden crasht niet meer wanneer een bestaande opgeslagen review het nieuwe veld `supplement_fragments` nog niet bevat. Ontbrekende velden worden veilig uit de actuele analyse overgenomen.\n\n## Herstel CV-aanvulling — volledige pagina zichtbaar en scrollbaar

- De fragmentselectiestap van de CV-aanvulling krijgt nu een eigen afbeeldingsvenster van minimaal 360 px en ongeveer 70% van de schermhoogte (met een maximum van 900 px).
- Het venster heeft altijd een verticale scrollbar; de samengevoegde PDF-afbeelding behoudt haar natuurlijke volledige hoogte en wordt niet tot één regel teruggebracht.
- De wijziging is beperkt tot de CV-aanvulling en lekt niet door naar de andere documentstappen.

## CV-aanvulling als volwaardig fragmentdocument

- Voeg afzonderlijke vraagstartdetectie en visuele vraagstartcontrole toe voor het aanvullingsdocument.
- Herken ook expliciete koppen als `Vraag 22:` in aanvullings-PDF's; deze worden als controleerbare kandidaten aan de bestaande visuele vraagstartreview toegevoegd.
- Gebruik voor de aanvulling dezelfde paginabrede stitchwerkruimte en versleepbare fragmentgrenzen als voor de uitwerkbijlage en het correctievoorschrift.
- Laat de docent per uitgesneden fragment kiezen voor toevoegen, vervangen, handmatig beoordelen of negeren.
- Stap 10 ontvangt uitsluitend de goedgekeurde fragmentuitsneden; volledige pagina-afbeeldingen worden niet meer aan antwoordvoorstellen toegevoegd.
- Neem in de definitieve snippetcontrole alleen goedgekeurde, niet-genegeerde fragmenten op.
- Sla bronhashes, pixelgrenzen, fragmentkoppelingen en verwerkingsbeslissingen afzonderlijk op. Een wijziging in eerdere stappen maakt afhankelijke goedkeuringen opnieuw controleplichtig.
- Sla de twee verwerkingsstappen automatisch over wanneer geen aanvullings-PDF is geïmporteerd.
- Voeg regressietests toe voor workflowafhankelijkheden, optionele afhandeling en de fragmentbron bij antwoordherkenning.

# Wijzigingen Examenverwerker 0.19

## Snippets uit CV-aanvullingen

- De snippetfase toont nu ook afzonderlijke pagina-snippets uit de gecontroleerde CV-aanvulling. Pagina’s die als negeren zijn beoordeeld, worden niet meegenomen.
- De gekozen verwerking (toevoegen/vervangen/handmatig) en vraagkoppeling worden zichtbaar bij ieder snippet.
- Regressietest toegevoegd voor de aanwezigheid van de aanvulling-snippets in API en interface.

## Nieuwe correcties na praktijktest

- Stap 4 toont de antwoordoptie-editor alleen bij vragen die meerkeuze zijn; bij het wijzigen van het vraagtype schakelt de editor direct mee.
- Bij het goedkeuren van de vraaganalyse geeft de knop onmiddellijk feedback dat de opslag en afronding bezig zijn.
- Bij het verslepen van fragmentgrenzen scrollt het documentleesvenster geleidelijk wanneer de cursor dicht bij de boven- of onderrand komt.
- Stap 9 (CV-aanvulling) haalt het examenrecord eerst op voordat de controle op gekoppelde vraagnummering plaatsvindt; dit voorkwam de Internal Server Error.
- Regressietests toegevoegd voor de zichtbaarheid van de optie-editor, rand-scroll en het ontbrekende examenrecord.



## Visuele antwoordopties en compacte stap-3-inspector

- Maak contextgroepkaarten in de rechter inspector compacter, zodat de lange examenstrook in het middendeel visueel leidend blijft.
- Ondersteun meerkeuzeopties als tekst, afbeelding of combinatie van beide.
- Laat de docent grafische antwoordopties rechtstreeks uit een vraagfragment uitsnijden met een sleepkader; de crop gebruikt de originele afbeeldingspixels.
- Sla uitsneden als begrensde lokale PNG/JPEG-data op in de bestaande vraaganalyse-evidence. De bron-PDF blijft ongewijzigd.
- Laat bestaande automatisch herkende antwoordletters behouden en koppel er een afbeelding aan; de bronpagina is selecteerbaar bij meerpagina-vragen.
- Behoud beeldopties bij heropenen en toon ze opnieuw in de integrale eindcontrole.
- Vereis bij een expliciet goedgekeurde meerkeuzevraag minimaal twee complete antwoordopties.
- Voeg regressietests toe voor beeldopties, PNG-validatie, heropenen, opslag en de compacte inspector.
- Trek de vraagreview automatisch in wanneer vraagtype, maximumscore of antwoordopties na controle worden gewijzigd.


## Zelflerende detectie

- Voeg een uitlegbare leerlaag toe die expliciete docentcorrecties bewaart als gelabelde detectievoorbeelden.
- Leg feedback op vraagstartdetecties pas vast wanneer de docent de betreffende stap expliciet afrondt; autosaves worden niet als trainingsdata gebruikt.
- Bereken acceptatiepercentages per detectiekenmerk, uitgesplitst naar documenttype.
- Gebruik alleen kenmerken met minimaal vijf gecontroleerde voorbeelden als beperkt rangschikkingssignaal.
- Beperk de invloed van geleerde feedback tot maximaal 0,15 scorepunt.
- Toon bij ieder voorstel de geleerde kenmerken en de onderliggende voorbeeldtelling.
- Automatische detectie mag nooit een vraagstart goedkeuren, verwijderen of een bestaande docentbeslissing overschrijven.

## Reikwijdte van deze eerste iteratie

De eerste werkende leerkring betreft vraagstarts. De opslag en feedbackstructuur is voorbereid op uitbreiding naar fragmentgrenzen en contextgroepen. Die twee detectietypen worden in volgende iteraties aangesloten, met aparte labels voor verplaatste boven- en ondergrenzen en gewijzigde contextbereiken.


### Reparatie CV-aanvulling – vraagstartreview

- De opslagroute voor vraagstartcorrecties ondersteunt nu ook `aanvulling_correctievoorschrift` en bewaart de controle onder workflowstap `supplement_starts`.
- Een regressietest doorloopt voor de CV-aanvulling dezelfde volledige API-keten als voor de uitwerkbijlage en het correctievoorschrift: detecteren, review opslaan, stap afronden, fragmenten ophalen en fragmentreview opslaan.


### Leesvenster CV-aanvulling

- Vergroot het leesvenster in de stap met fragmenten van de CV-aanvulling tot een groot deel van de beschikbare schermhoogte (met een bruikbare minimumhoogte).
- De extra leesruimte geldt uitsluitend voor deze stap; de weergave van opgaven, uitwerkbijlage en regulier correctievoorschrift blijft ongewijzigd.
- Voeg een frontend-regressietest toe voor de stapgebonden hoogte-instelling en het resetten van de layoutklasse.


### Leesvenster tekst CV-aanvulling gecorrigeerd

- Pas de hoogtevergroting toe op het uitklapbare tekstleesvenster in de stap waarin CV-aanvullingsfragmenten worden beoordeeld. De eerdere wijziging vergrootte ten onrechte de afbeeldingviewport van de voorafgaande fragmentstap.
- Toon minimaal 12 rem teksthoogte en maximaal 32 rem, met regelafbreking en een eigen scrollbar voor lange fragmentteksten.
- Reset de tijdelijke layoutklasse bij het wisselen van workflowstap en dek de juiste koppeling af met een frontend-regressietest.


### Herstel afbeelding CV-aanvulling in fragmentreview
- De afbeeldingsserverroute accepteert nu ook `aanvulling_correctievoorschrift`. De lange afbeelding werd wel opgebouwd, maar de whitelist van de afbeeldingsroute sloot dit documenttype uit, waardoor de browser de PNG niet kon ophalen.
- Regressiecontract toegevoegd om deze route-toegang te bewaken.


- **Maximumscores uit CV herkennen:** herkenning uitgebreid met varianten zoals `max. score`, `maxscore` en labels die over meerdere regels zijn verdeeld; regressietests toegevoegd.

### Herstel: maximumscores van stap 12 naar stap 15
- Oorzaak: de browser stuurde bij het opslaan van stap 12 alleen antwoordvorm, antwoordtekst en reviewstatus mee. De herkende CV- en opgavenscores stonden daardoor wel op het scherm, maar ontbraken in de opgeslagen `antwoorden`-evidence die stap 15 uitleest.
- De browser stuurt de herkende scores nu expliciet mee. De API vult ontbrekende scorevelden bovendien zelf aan vanuit de actuele serveranalyse, zodat ook oudere browserclients geen scores meer verliezen.
- Bestaande niet-lege opgeslagen scorecorrecties blijven behouden. De integrale eindcontrole leest vervolgens de opgeslagen scores zoals bedoeld.
- Er is een regressietest toegevoegd voor de overdracht en opslag van beide scorevelden.

### Meerdere examenbundels tegelijk importeren
- De bibliotheek accepteert nu bestanden van meerdere examens in één selectieronde of in meerdere rondes.
- PDF's worden op basis van de bestandsnaam-basis en documentcode (-o, -u, -c, -a en CV-aanvullingen) in afzonderlijke examenbundels gegroepeerd. Elke bundel wordt als eigen examenwerkruimte geïmporteerd.
- De selectie wordt vóór upload getoond, inclusief bundelindeling en bestandsgrootte. Een afzonderlijk bestand kan met één actie uit de selectie worden verwijderd.
- Dubbelen binnen de selectie worden tegengehouden. Bij een importfout blijft de selectie beschikbaar om opnieuw te proberen.
- Reeds bestaande examens worden per bundel afzonderlijk afgehandeld; een bestaande verwerking wordt nooit automatisch vervangen.


## 0.18.3 — betrouwbare lokale start en versieherkenning

- De startbestanden zoeken nu eerst een vrije lokale poort vanaf 8000. Als een oude Examenverwerker nog actief is, wordt die niet afgesloten en wordt de nieuwe versie op de eerstvolgende vrije poort gestart.
- De browser wordt geopend op exact de poort waarop de nieuwe server start; een oude server kan daardoor niet ongemerkt als de nieuwe versie worden getoond.
- De startpagina toont zichtbaar versienummer 0.18.3. De HTML krijgt no-cache-headers en de CSS- en JavaScript-verwijzingen gebruiken een nieuwe cacheversie.
- De selectie van meerdere importbestanden heeft nu expliciete opmaak voor examenbundels en individuele verwijderknoppen.

- Bij een gedeeltelijk mislukte batchimport blijven alleen nog niet verwerkte examenbundels in de selectie staan. Eerder geslaagde of bewust overgeslagen bundels worden direct verwijderd, zodat opnieuw proberen geen dubbele import veroorzaakt.
- Regressietests toegevoegd voor de importretry, poortkeuze en versie-/cacheherkenning.

## 0.18.4 — afronding importpresentatie

- De opmaak van de geselecteerde bestanden sluit nu aan op de daadwerkelijke lijststructuur van de interface.
- Versie- en cacheaanduidingen verhoogd naar 0.18.4, zodat ook deze laatste presentatiecorrectie gegarandeerd als nieuwe browserasset wordt geladen.


## 0.18.5 — documenten beheren in bestaande werkruimte

- Een afzonderlijke PDF kan in fase 1 uit een bestaande, nog niet bevestigde werkruimte worden verwijderd; herimport is niet nodig.
- Na verwijderen wordt de werkruimte direct opnieuw geladen. Het laatste bestand en bestanden in bevestigde examens zijn beschermd.
- Metadata-concepten worden bijgewerkt zodat verwijderde bestandsnamen niet blijven hangen.


## Correctie gesloten antwoordvormen

- Het wijzigen van het vraagtype naar **gesloten** start nu een nieuwe herkenning
  van de concrete antwoordvorm op basis van het vraagfragment, met lokale OCR
  als aanvullende bron wanneer de tekstlaag onvoldoende informatie bevat.
- Antwoordvormen kunnen uit twee of meer alternatieven bestaan; herkenning is
  dus niet langer beperkt tot binaire paren.
- Handmatig aangepaste antwoordopties worden niet automatisch overschreven.
- Nieuwe regressietests dekken drieledige antwoordschalen, wel/geen-vormen,
  slashnotatie en de frontend-herkenningsaanroep.


## 0.19 — automatische en snellere GitHub-synchronisatie

- Bij het opstarten controleert de applicatie automatisch of een geldige GitHub-verbinding bestaat en start zij zo nodig een achtergrond-synchronisatie. De lokale applicatie blijft beschikbaar als GitHub niet bereikbaar is.
- Onafhankelijke GitHub-blobuploads binnen een batch verlopen met maximaal vier gelijktijdige verzoeken. De uiteindelijke Git-tree blijft deterministisch; geslaagde batches en hervatbaarheid blijven behouden.
- De handmatige synchronisatieknop blijft beschikbaar als herstel- en controlemogelijkheid.
