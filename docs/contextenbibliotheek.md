# Contextenbibliotheek in de docentomgeving

## Doel

De contextenbibliotheek is het vierde hoofdonderdeel van de docentomgeving, naast **Biologie & actualiteit**, **Pedagogiek & didactiek** en **Oefensets**. De bibliotheek staat op de eigen pagina contextenbibliotheek.html en ontsluit gepubliceerde contextgroepen uit exam-data/bioscope-examenoefenen.json.

Een context kan als bronmateriaal of inspiratie dienen voor eigen toetsopgaven, opdrachten en lesinhoud. Vanuit een context kan de docent de bijbehorende examenvragen overdragen naar de bestaande oefensetbouwer. Daar worden de vragen alvast geselecteerd; de docent vult zelf de naam en instructie in en beslist of de set wordt opgeslagen of gedeeld.

## Gegevensbron en actualisatie

- De contexten en fragmentafbeeldingen komen uit de bestaande, gepubliceerde examendataset.
- De module groepeert examenvragen op contextGroupId en gebruikt de al aanwezige contextgroepfragmenten.
- De module schrijft geen kopie van deze contexten naar Supabase en introduceert geen tweede opslagroute.
- Zodra een nieuwe dataset met nieuwe contextgroepen wordt gepubliceerd, verschijnen die na het opnieuw laden van de docentomgeving automatisch in de bibliotheek.
- Toegang blijft onder de bestaande docentlogin en bestaande rolcontrole (admin of teacher).
- De pagina gebruikt dezelfde hoofdnavigatie als de andere onderdelen. De links Biologie & actualiteit en Pedagogiek & didactiek openen de bijbehorende weergave in bibliotheek.html.

## Filters en koppelingen

De filters zijn:
1. niveau (havo/vwo);
2. bestaand BioScope-thema;
3. biologisch concept of deelconcept;
4. SLO-kerndoel of onderdeel daarvan;
5. syllabusonderdeel;
6. vrije zoekterm.

De inhoudelijke rubricering van een context wordt samengesteld uit alle gekoppelde examenvragen. Per vraag worden de primaire en de aanvullende, als mapped geregistreerde syllabusrelaties meegenomen. Daardoor kan een context meerdere concepten en syllabusonderdelen hebben. Het niveau en de framework_id blijven onderdeel van de sleutel; havo- en vwo-codes worden dus niet samengevoegd.

Bij een syllabusonderdeel toont de detailweergave:
- de code en naam uit de huidige havo- of vwo-syllabus 2028, versie 2;
- de oorspronkelijke officiële code(s) als crosswalk;
- de aanwezige specificatiereferenties;
- de examenvragen waarin die koppeling voorkomt.

Een context die geen actuele syllabusmatch heeft, blijft vindbaar. Er wordt dan geen syllabus- of kerndoelkoppeling geforceerd.

## SLO-kerndoelen: indicatieve inhoudelijke aanknopingspunten

De SLO-kerndoelen voor het voortgezet onderwijs (publicatie 2026, derde druk) vormen een afzonderlijke taxonomie. Ze zijn geen hernummering of vervanging van de CvTE-syllabi 2028.

In de bibliotheek worden SLO-aanknopingspunten afgeleid uit de combinatie van de gerubriceerde syllabusrelatie en het deelconcept. De koppelingen zijn nadrukkelijk **indicatief** en zijn geen officiële, door SLO of CvTE vastgestelde vertaaltabel. De docent beoordeelt of het aanknopingspunt voor de volledige context didactisch passend is.

De eerste mapping gebruikt deze hoofdlijnen. Een expliciete mapping op een concreet deelconcept gaat vóór een bredere mapping op de bovenliggende syllabuscode, bijvoorbeeld M1.1 DNA → 32B in plaats van daarnaast automatisch 32A. De bibliotheek toont ook de bestaande BioScope-thema's naast deze syllabusconcepten.

| Syllabuscode / conceptgebied | Indicatieve SLO-aanknopingspunten |
| --- | --- |
| A5 onderzoeken, A8 instrumentarium | 29C |
| A7 modelvorming, A11 vorm-functie | 29B |
| A9 waarderen en oordelen | 29A, 29D |
| A12 ecologisch denken | 29B, 33C |
| A13 evolutionair denken | 29B, 32B |
| A14 systeemdenken | 29B, 33C |
| A16 kennisontwikkeling en -toepassing | 29D |
| M1.1 DNA, M7 erfelijke eigenschap, M8 selectie en variatie | 32B |
| M1.2 eiwitsynthese, M2 stofwisseling van de cel, M3/M4 celprocessen | 32A |
| O1 stofwisseling, O2 zelfregulatie, O3 afweer | 32A; O3 kan ook 32C raken |
| O8 seksualiteit | 32D |
| O9 voortplanting | 32B |
| P1/P2/P3 ecosystemen | 33C |
| P4 soortvorming | 32B |

De labels zijn gebaseerd op de inhoud en indeling van de SLO-publicatie:
- **29A–29E:** de leerling verkent en verklaart de wereld vanuit natuurwetenschappelijk en technologisch perspectief.
- **32A–32D:** organismen en gezondheid, voortbestaan van leven op aarde, gezond leven en relationele/seksuele gezondheid.
- **33A–33C:** systeem aarde, weer/klimaat/water en ecosystemen.

De lijst is bewust niet volledig: de examencontextdataset bevat geen representatieve verzameling voor alle SLO-kerndoelen. Een filter toont alleen kerndoelen waarvoor de huidige rubricering een onderbouwd aanknopingspunt oplevert. Nieuwe of andere contextbronnen vragen om een eigen inhoudelijke beoordeling voordat een koppeling wordt toegevoegd.

## Technische onderdelen

- assets/js/contextenbibliotheek.mjs: bouwt de index en rendert filters, contextlijst en detailweergave.
- contextenbibliotheek.html: zelfstandige vierde pagina in de hoofdnavigatie, met de bestaande docentauthenticatie.
- bibliotheek.html: vier hoofdonderdelen en ondersteuning voor directe links naar Biologie & actualiteit of Pedagogiek & didactiek.
- toetsen.html: ontvangt een contextgroep-id en selecteert de bijbehorende examenvragen in de bestaande oefensetbouwer.
- tests/contextenbibliotheek.test.mjs: test de aggregatie van hoofd- en aanvullende rubriceringen, de havo/vwo-scheiding en contexten zonder directe match.
- tests/contextenbibliotheek-browser-test.cjs: browsercontrole van laden, zoeken, fragmentweergave, vragen toevoegen en mobiele breedte.

Er is geen databasewijziging of Supabase-migratie nodig voor deze eerste versie.
