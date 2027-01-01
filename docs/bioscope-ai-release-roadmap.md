# BioScope AI: gefaseerde inhoudsverwerking en vrijgave

**Leidende projectvolgorde — vastgesteld 1 januari 2027**

BioScope werkt de inhoudelijke afhankelijkheden in onderstaande volgorde af. De vier fasen zijn strikt opeenvolgend: een latere fase start pas wanneer de voorafgaande fase aantoonbaar is afgerond en gecontroleerd. De interne verwerkingsworker mag uitsluitend werk uitvoeren uit de op dat moment actieve fase. Fasen worden niet parallel uitgevoerd en niet overgeslagen.

## Fase 1 — syllabi koppelen aan examenvragen voor de oefenmodule

**Dit is de enige inhoudelijke fase die nu actief is.**

- Verwerk alle actuele examenvragen voor havo en vwo.
- De actieve rubriceringsbasis voor het centraal examen is de CvTE-syllabus biologie 2028, versie 2. Het uitgestelde SLO-programma vanaf 2029 wordt niet als actieve CE-rubriceringsbasis gebruikt.
- Koppel per vraag de passende eindterm, specificatie, concept en het beheersingsniveau en leg de inhoudelijke onderbouwing vast.
- Controleer de volledige vraag, gedeelde context, afbeeldingen, officiële correctievoorschrift en aanvullingen.
- Een modelverschil, ontbrekende bron, onzekere koppeling of inhoudelijke afwijking blijft **controle nodig**. Een dergelijke status telt niet als afgeronde koppeling.
- Een vraag zonder directe syllabusmatch blijft herkenbaar als zodanig; forceer geen eindterm of specificatie.
- **Afrondcriterium:** alle vragen in de actuele dataset hebben een actuele bronfingerprint en een inhoudelijk afgeronde koppeling, of een expliciet gemotiveerde uitkomst zonder directe match. Alle controlepunten zijn opgelost of expliciet door de docent afgehandeld. Er staan geen openstaande `control_required`-gevallen meer.

Fase 2 mag niet beginnen zolang fase 1 niet aan dit criterium voldoet.

## Fase 2 — BiNaS privé inlezen en indexeren

Deze fase begint pas nadat fase 1 volledig is afgerond.

- Gebruik uitsluitend het eigen, rechtmatig verkregen BiNaS 7-exemplaar.
- De volledige PDF blijft privé en wordt niet naar GitHub, de openbare website, de leerlingmodule of openbare opslag gekopieerd.
- Verwerk alle pagina's in de afgeschermde private opslag in de EU; controleer paginadekking, bronfingerprint, afbeeldingschunks, hashes en OCR-index.
- OCR is uitsluitend een zoekmiddel. De oorspronkelijke scanpagina blijft leidend voor inhoudelijke controle.
- Controleer dat de private leesroute iedere benodigde originele pagina correct en reproduceerbaar kan terughalen.
- **Afrondcriterium:** alle verwachte pagina's zijn aanwezig en hash-gecontroleerd, de index heeft volledige paginadekking en de private leesroute haalt de juiste originele pagina's aantoonbaar terug.

Fase 3 mag niet beginnen zolang fase 2 niet aan dit criterium voldoet.

## Fase 3 — BiNaS koppelen aan examenvragen

Deze fase begint pas nadat fase 2 volledig is afgerond.

- Beoordeel per examenvraag of BiNaS daadwerkelijk een relevante tabel of afbeelding bevat.
- Controleer de gevonden originele BiNaS-pagina visueel naast de examenvraag, alle context, het correctievoorschrift en eventuele aanvulling.
- Leg directe tabelverwijzingen, eigen vraaggerichte hints en onderbouwing vast.
- Als geen directe koppeling bestaat, leg dan expliciet vast dat BiNaS niet nodig is. Verzin of forceer nooit een tabelnummer.
- Onzekere gevallen blijven **controle nodig** en tellen niet als gevalideerd.
- **Afrondcriterium:** iedere examenvraag is beoordeeld; directe tabelverwijzingen en hints zijn aan de originele BiNaS-pagina gevalideerd, of gemotiveerd als niet van toepassing vastgelegd.

Fase 4 mag niet parallel aan fase 3 beginnen en wacht op volledige afronding ervan.

## Fase 4 — syllabi koppelen aan de Contextenbibliotheek en wetenschappelijke bibliotheek

Deze fase begint pas nadat fase 3 volledig is afgerond.

- Breng de relevante CvTE-syllabusonderdelen biologie havo/vwo 2028 systematisch in verband met de inhoud van de **Contextenbibliotheek** en de **wetenschappelijke bibliotheek**.
- Deze fase is een systematische audit en harmonisatie van beide bibliotheken. Bestaande CE-/SE-verwijzingen en eerdere syllabuslabels kunnen als uitgangspunt dienen, maar gelden op zichzelf niet als bewijs dat fase 4 is afgerond. Voeg vóór deze fase geen nieuwe grootschalige syllabus-koppelingen toe.
- Leg per relevante context of wetenschappelijke kaart de passende eindterm, specificatie, concept en eventuele relevante vaardigheid vast, met een korte inhoudelijke onderbouwing.
- Maak onderscheid tussen een directe syllabusaansluiting, inhoudelijke verdieping en een context die alleen zijdelings relevant is. Presenteer verdieping niet als directe dekking.
- Houd CE-syllabus, SE-examenprogramma en SLO-kerndoelen als afzonderlijke referentiekaders herkenbaar; haal die niet door elkaar.
- Behoud de redactionele zelfstandigheid en kwaliteitseisen van beide bibliotheken. Een koppeling mag geen reden zijn om geforceerde of inhoudelijk zwakke verbanden toe te voegen.
- **Afrondcriterium:** alle relevante contexten en wetenschappelijke kaarten zijn beoordeeld; directe koppelingen, verdiepende relaties en gemotiveerde afwezigheid van een directe match zijn reproduceerbaar vastgelegd en gecontroleerd.

## Afzonderlijke vrijgavepoort — leerling-AI

De leerlinggerichte AI is geen vijfde inhoudelijke verwerkingsfase en wordt niet automatisch geactiveerd wanneer een fase klaar is. Vrijgave is een afzonderlijke beslissing nadat **alle vier de fasen** volledig zijn afgerond.

Voor vrijgave zijn daarnaast vereist:

1. de bronbundels en koppelingen zijn inhoudelijk gecontroleerd;
2. privacy, beveiliging, leerlingregistratie, misbruikbeveiliging en limieten zijn opnieuw getest;
3. de volledige leerlingpraktijkflow is opnieuw gevalideerd;
4. de docent geeft expliciet toestemming voor de vrijgave.

Tot die tijd blijven de websitefeatureflag en de productie-Worker uitgeschakeld. Een interne reviewworker of een status `machine_verified` is geen leerlingtoegang en geen menselijke vrijgavegoedkeuring.

## Kosten- en privacygrenzen

- Geen Workers Paid, betaalde AI-diensten of andere betaalde infrastructuur activeren zonder voorafgaande expliciete toestemming.
- Interne modelverwerking blijft binnen het beschikbare gratis Workers AI-plan. Bij quota-uitputting stopt de provider de verzoeken; probeer de limiet niet te omzeilen.
- Lokale Neuron-schattingen en -metingen zijn auditinformatie; Cloudflare is de quota-autoriteit. Geen lokale stopdrempel op basis van Neurons invoeren.
- BiNaS-PDF, scans, OCR-tekst en tabelinhoud blijven privé. Alleen noodzakelijke, gecontroleerde inhoud mag tijdelijk aan een interne reviewaanvraag worden aangeboden.
- Verwerk geen leerlingnamen, contactgegevens of andere identificerende leerlinggegevens in de inhoudelijke bronreview.

## Huidige uitgangspositie — 1 januari 2027

De actuele examendataset bevat **1.189 examenvragen** uit havo en vwo, 2021–2026. De bestaande automatische CE-rubriceringsbasis bevat 1.179 geclassificeerde vragen, 10 vragen zonder directe match en 0 ongeclassificeerde vragen. Dit is niet hetzelfde als afronding van de inhoudelijke detailreview.

De syllabusreviewledger bevat momenteel 104 detailreviewresultaten:
- 11 `machine_verified`;
- 93 `control_required`;
- 1.085 vragen hebben nog geen detailreviewresultaat in deze ledger.

De 11 `machine_verified`-resultaten zijn interne onafhankelijke modelcontroles, geen menselijke eindgoedkeuringen. De 93 controlegevallen blijven open. Cloudflare-reviewrun #100 (1 januari 2027) stopte na een echte weigering wegens uitputting van de gratis dagelijkse toewijzing; er zijn in die run 0 resultaten toegepast. Fase 1 is dus **niet afgerond** en blijft de enige actieve fase.

De BiNaS-private import is technisch voorbereid, maar de volledige 318 pagina's zijn nog niet geïmporteerd en de volledige index/read-route is nog niet gevalideerd. Fase 2 is niet afgerond en mag nog niet starten. De examenvraag-BiNaS-koppeling (fase 3) en syllabus-koppelingen naar beide bibliotheken (fase 4) zijn daarom nog niet aan de beurt.

Alle 1.189 AI-bronbundels zijn technisch compleet, maar staan nog op `pending`; 0 zijn formeel goedgekeurd of beschikbaar voor leerlingen. De leerling-AI staat uit.
