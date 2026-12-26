# BioScope AI: gefaseerde inhoudsverwerking en vrijgave

**Leidende projectvolgorde — vastgesteld 26 december 2026**

De leerlinggerichte AI blijft uitgeschakeld totdat alle drie de inhoudelijke fasen volledig zijn afgerond en gecontroleerd. De interne verwerkingsworker mag uitsluitend worden gebruikt voor de fase die op dat moment aan de beurt is.

## Fase 1 — syllabus koppelen aan alle examenvragen

- Verwerk alle examenvragen voor havo en vwo uit de actuele dataset.
- De actieve rubriceringsbasis is de CvTE-syllabus biologie 2028, versie 2, voor het centraal examen. Het uitgestelde SLO-programma vanaf 2029 wordt niet als actieve rubriceringsbasis gebruikt.
- Koppel per vraag de passende eindterm, specificatie, concept en het beheersingsniveau; leg inhoudelijke onderbouwing vast.
- Controleer de volledige vraag, gedeelde context, afbeeldingen, officiële correctievoorschrift en aanvullingen.
- Een modelverschil, ontbrekende bron, onzekere koppeling of inhoudelijke afwijking blijft **controle nodig**. Een dergelijke status telt niet als afgeronde koppeling.
- Fase 1 is pas afgerond als iedere vraag een actuele fingerprint heeft en een inhoudelijk afgeronde status heeft, en alle controlepunten zijn opgelost of expliciet door de docent zijn afgehandeld.

## Fase 2 — BiNaS privé inlezen en indexeren

Deze fase begint pas nadat fase 1 volledig is afgerond.

- Gebruik uitsluitend het eigen, rechtmatig verkregen BiNaS-exemplaar.
- De volledige PDF blijft privé en wordt niet naar GitHub, de openbare website, de leerlingmodule of openbare opslag gekopieerd.
- Verwerk de pagina's in de afgeschermde D1-opslag in de EU; controleer paginadekking, bronfingerprint, afbeeldingschunks, hashes en OCR-index.
- OCR is alleen een zoekmiddel. De oorspronkelijke scanpagina blijft leidend voor inhoudelijke controle.
- Fase 2 is pas afgerond wanneer alle verwachte pagina's aanwezig en hash-gecontroleerd zijn, de index voldoende dekking heeft en de private leesroute de juiste bronpagina's aantoonbaar kan terughalen.

## Fase 3 — examenvragen koppelen aan BiNaS

Deze fase begint pas nadat fase 2 volledig is afgerond.

- Beoordeel per vraag of BiNaS daadwerkelijk een relevante tabel of afbeelding bevat.
- Controleer de gevonden BiNaS-pagina visueel naast de examenvraag, alle context, het correctievoorschrift en eventuele aanvulling.
- Leg directe tabelverwijzingen, eigen vraaggerichte hints en onderbouwing vast.
- Als geen directe koppeling bestaat, leg dan expliciet vast dat BiNaS niet nodig is. Verzin of forceer nooit een tabelnummer.
- Onzekere gevallen blijven **controle nodig** en tellen niet als gevalideerd.
- Fase 3 is pas afgerond wanneer iedere vraag is beoordeeld en alle directe verwijzingen en hints zijn gevalideerd, of gemotiveerd als niet van toepassing zijn vastgelegd.

## Fase 4 — leerling-AI vrijgeven

De leerling-AI mag pas worden geactiveerd wanneer:
1. fase 1 volledig is afgerond;
2. fase 2 volledig is afgerond;
3. fase 3 volledig is afgerond;
4. de inhoudelijke bronbundels, privacy, beveiliging, leerlingregistratie, limieten en praktijktests opnieuw zijn gecontroleerd;
5. de docent expliciet toestemming geeft voor de vrijgave.

Tot die tijd blijven zowel de websitefeatureflag als de productie-Worker uitgeschakeld. De productie-Worker vereist bovendien een afzonderlijke vrijgavevariabele; alleen het aanzetten van `AI_ENABLED` is dus niet voldoende. Evaluatie- en interne reviewworkers zijn geen leerlingtoegang.

## Kosten- en privacygrenzen

- Geen Workers Paid, betaalde AI-diensten of andere betaalde infrastructuur activeren zonder voorafgaande expliciete toestemming.
- Verdeel interne modelverwerking over de beschikbare gratis dagquota. Stop bij quota-uitputting; probeer de limiet niet te omzeilen.
- BiNaS-PDF, scans, OCR-tekst en tabelinhoud blijven privé. Alleen noodzakelijke, gecontroleerde inhoud mag tijdelijk aan een interne reviewaanvraag worden aangeboden.
- Verwerk geen leerlingnamen, contactgegevens of andere identificerende leerlinggegevens in de inhoudelijke bronreview.

## Huidige uitgangspositie

Bij de vastlegging van deze volgorde bevat de dataset 1.189 examenvragen uit havo en vwo, 2021–2026. De syllabusreview is nog niet afgerond: er zijn nog geen volledig afgeronde AI-detailreviews geregistreerd en zes bestaande records vragen om controle. De BiNaS-privé-import en de koppeling van alle examenvragen aan BiNaS zijn dus nog geen afgeronde fasen. De leerling-AI staat uit.
