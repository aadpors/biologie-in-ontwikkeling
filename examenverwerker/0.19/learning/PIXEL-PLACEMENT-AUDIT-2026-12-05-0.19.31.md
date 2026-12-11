# Pixelplaatsingsaudit — nieuwe analyse-export uit 0.19.31

**Datum:** 5 december 2026  
**Status:** herberekening met de actuele analyse-export; geen grensdetectorwijziging  
**Werkbranch:** `bouw/examenverwerker-0.19-voorzichtig`  
**Analyse-export:** `analysis-20261205T124556858607Z.json`  
**Exportmoment:** 5 december 2026 12:45:56.858607 UTC  
**Applicatieversie export:** 0.19.31  
**Manifest SHA-256 analysebestand:** `0255d8bca39ddb3ee5c693abf2e8891979aa32f38cf297443956d11125eceb4f`

## 1. Dataset en betrouwbare vergelijkingen

De synchronisatie die bij deze audit hoort is batch 12/12, commit `d764b861b3701273339861ee21b5bc03eee30e11`, op 5 december 2026 om 12:49:11 UTC. Het manifest bevat 3.816 bestanden.

De export vermeldt 199 historische feedbackrecords en 107 actuele reviews. De inventaris moet op drie niveaus worden gelezen:

- 16 imports in de volledige synchronisatie.
- 14 examens in de bevestigde leerdata-export.
- 13 volledig verwerkte examens; HAVO 2023 tijdvak 2 is gedeeltelijk verwerkt.
- Twee imports zijn alleen als bronbestanden aanwezig: HAVO 2023 tijdvak 1 en HAVO 2025 tijdvak 1.

De analyse-export bevat 30 lange afbeeldingen, 29 overlays en 2.762 grensregistraties. Er zijn 8 betrouwbare automatische-versus-handmatige beeldvergelijkingen met een echte, destijds vastgelegde automatische nulmeting en overeenkomstige afbeeldingshash. Alle 8 gebruiken `captured_displayed_proposal`; er is geen historische of gereconstrueerde nulmeting gebruikt.

| Examen | Opgavenparen | CV-paren |
|---|---:|---:|
| VWO 2023 tijdvak 1 | 46 | 39 |
| HAVO 2024 tijdvak 1 | 50 | 45 |
| HAVO 2024 tijdvak 2 | 55 | 48 |
| HAVO 2025 tijdvak 2 | 50 | 44 |
| **Totaal** | **201** | **176** |

Dit zijn 377 exact gepaarde fragmenten; boven- en onderrand zijn afzonderlijk vergeleken. Alle paren gebruiken dezelfde fragmentsoort en exact dezelfde vraagnummer(s).

## 2. Meetmethode

De audit gebruikt de opgeslagen kenmerken uit `boundary_visual_features()` voor de automatische grens en de laatste docentgrens. Drie indicatoren worden afzonderlijk geteld:

1. **Brede witte scheiding:** `white_band = broad` (meer dan 10 pixels).
2. **Benodigde tekst dichtbij:** `inner_text_distance = near|touching` (maximaal 2,5% van de bronpaginahoogte).
3. **Tekst buiten het fragment gescheiden:** `outer_text_distance = mid|far|none` (minimaal 2,5% afstand of geen tekst aan die zijde).

De indicatoren zijn geen samengestelde kwaliteitsscore. Ze bewijzen niet op zichzelf dat geen tekst of figuur is afgesneden. Ze zijn berekend op basis van de analyse-export die met 0.19.31 is gemaakt, niet op basis van een achteraf opnieuw gedraaide detector.

## 3. Vraagfragmenten opgaven

Bij 176 gepaarde opgaven-vraagfragmenten verbetert de docentgrens op alle zes combinaties van rand en indicator:

| Rand | Indicator | Automatisch | Docentgrens |
|---|---|---:|---:|
| Boven | Brede witte scheiding | 61/176 (34,7%) | **166/176 (94,3%)** |
| Boven | Benodigde tekst dichtbij | 173/176 (98,3%) | **176/176 (100%)** |
| Boven | Tekst buiten gescheiden | 62/176 (35,2%) | **171/176 (97,2%)** |
| Onder | Brede witte scheiding | 56/176 (31,8%) | **152/176 (86,4%)** |
| Onder | Benodigde tekst dichtbij | 159/176 (90,3%) | **174/176 (98,9%)** |
| Onder | Tekst buiten gescheiden | 43/176 (24,4%) | **172/176 (97,7%)** |

Dezelfde richting is zichtbaar over de vier betrokken examens. Dit ondersteunt opnieuw dat de oorspronkelijke automatische vraagfragmenten vaak te ruim zijn en dat de docentgrenzen de afbakening verbeteren. Het is geen bewijs voor één bruikbare algemene pixelverschuiving: de afwijkingen verschillen per vraag, rand en examen.

## 4. Vraagfragmenten correctievoorschriften

Bij 176 gepaarde CV-vraagfragmenten zijn de bovenranden al dicht bij het plafond. Vooral de onderranden laten verbetering zien:

| Rand | Indicator | Automatisch | Docentgrens |
|---|---|---:|---:|
| Boven | Brede witte scheiding | 172/176 (97,7%) | **176/176 (100%)** |
| Boven | Benodigde tekst dichtbij | 176/176 (100%) | 176/176 (100%) |
| Boven | Tekst buiten gescheiden | 176/176 (100%) | 176/176 (100%) |
| Onder | Brede witte scheiding | 168/176 (95,5%) | **173/176 (98,3%)** |
| Onder | Benodigde tekst dichtbij | 144/176 (81,8%) | **176/176 (100%)** |
| Onder | Tekst buiten gescheiden | 140/176 (79,5%) | **176/176 (100%)** |

Ook dit resultaat rechtvaardigt geen generieke CV-offset. De mediane afwijking kan nul zijn terwijl afzonderlijke grenzen substantieel verschillen.

## 5. Contextfragmenten — afzonderlijk behandelen

De geaggregeerde cijfers voor alle opgavenfragmenten verbergen een wezenlijk verschil tussen vraagfragmenten en contextfragmenten. Daarom zijn de contexten apart geteld.

De audit koppelt contextgroepen op fragmenttype en exact dezelfde vraagnummerverzameling. Een aanvullende bronpagina-controle laat zien dat **één van de 25 exact gekoppelde groepen niet op dezelfde bronpagina ligt**: HAVO 2024 tijdvak 1, contextvragen 24–25 (automatische boven-/onderrand op pagina 13, docentgrens op pagina 12). De pixelverschillen van deze groep zijn niet inhoudelijk vergelijkbaar en worden uit de strikte contextindicatoren weggelaten. Er blijven **24 pagina-uitgelijnde contextparen** over: VWO 2023 tijdvak 1 (7), HAVO 2024 tijdvak 1 (4), HAVO 2024 tijdvak 2 (7) en HAVO 2025 tijdvak 2 (6).

De overige **65 handmatig vastgestelde contextgroepen** konden niet exact worden gekoppeld aan een automatische groep met dezelfde vraagnummerverzameling. Het gaat om gewijzigde groepsindelingen, splitsingen en samenvoegingen; dit betekent niet automatisch dat een context ontbreekt of fout is.

Bij de 24 pagina-uitgelijnde contextgroepen is het beeld gemengd:

| Rand | Indicator | Automatisch | Docentgrens |
|---|---|---:|---:|
| Boven | Brede witte scheiding | 21/24 (87,5%) | 17/24 (70,8%) |
| Boven | Benodigde tekst dichtbij | 20/24 (83,3%) | 20/24 (83,3%) |
| Boven | Tekst buiten gescheiden | 18/24 (75,0%) | 14/24 (58,3%) |
| Onder | Brede witte scheiding | 5/24 (20,8%) | 21/24 (87,5%) |
| Onder | Benodigde tekst dichtbij | 20/24 (83,3%) | 11/24 (45,8%) |
| Onder | Tekst buiten gescheiden | 3/24 (12,5%) | 7/24 (29,2%) |

De context-bovenranden worden op deze indicatoren niet beter; de context-onderranden liggen veel vaker in een brede witte strook, maar de afstand tot de benodigde binnenste tekst verslechtert. De resultaten verschillen bovendien per examen. Deze 24 paren zijn een kleine, mogelijk selectieve deelverzameling van alle contextgroepen.

**Methodologische beperking:** de huidige auditfunctie matcht op fragmenttype en vraagnummerverzameling, maar markeert een verschil in bronpagina nog niet als ongeldige pixelvergelijking. Het hierboven gevonden pagina-ongelijke paar is daarom handmatig uitgesloten. Een volgende auditcodewijziging moet de boven- en onderrandpagina's expliciet registreren en pagina-ongelijke paren als zodanig labelen.

**Besluit:** contexten mogen niet worden samengevoegd met vraagfragmenten in één prestatiegetal. De 65 niet-gematchte groepen moeten eerst afzonderlijk op basis van bronpagina, vraagnummer-overlap en de daadwerkelijke afbeelding worden onderzocht. Geen contextgrensoffset leren uit deze cijfers.

## 6. Overige uitschieters en visuele controle

De grootste gemeten afwijkingen blijven inhoudelijk te controleren, met name:

- VWO 2023 tijdvak 1, opgaven: onderranden vragen 15 (−895 px), 9 (−813 px) en 7 (−773 px).
- HAVO 2025 tijdvak 2, opgaven: onderrand vraag 23 (−831 px); daarna vraag 13 (−526 px) en 31 (−494 px).
- HAVO 2025 tijdvak 2, correctievoorschrift: onderrand vraag 44 (−918 px).
- HAVO 2024 tijdvak 2, opgaven: onderrand vraag 7 (−739 px) en vraag 11 (−658 px).
- HAVO 2024 tijdvak 1, opgaven: onderrand vraag 13 (−925 px) en vraag 9 (−829 px).

Een positieve of negatieve delta beschrijft alleen de pixelverplaatsing van de automatische naar de docentgrens. Het is geen kwaliteitsoordeel. De overlays zijn beschikbaar in hetzelfde analysepakket. Een volledige hoge-resolutie-inspectie van tekst, figuren, kaders, witruimte en inhoudelijke contextgrenzen is nog niet afgerond; deze resterende afwijkingen mogen dus niet als inhoudelijk goedgekeurd worden aangemerkt.

De audit bevat daarnaast 6 ontbrekende lange afbeeldingen en 1 afbeelding met verouderde opgeslagen coördinaten. Verouderde coördinaten zijn niet als betrouwbare paren gebruikt.

## 7. Conclusies en beschermingsregels

1. De nieuwe export bevestigt een duidelijke verbetering van de pixelafgeleide kenmerken bij vraagfragmenten opgaven en bij vooral de onderranden van correctievoorschriften.
2. Contextfragmenten geven een ander en gemengd resultaat. Exacte één-op-één-matching dekt slechts 25 contextgroepen; 65 handmatige groepen vragen aparte matching en visuele controle.
3. De resultaten onderbouwen geen uniforme pixeloffset en geen automatische grenscorrectie.
4. De minimumdrempel van **vijf voorbeelden uit minimaal drie onafhankelijke examens** blijft ongewijzigd. De docentbeslissing blijft leidend.
5. Geen grensdetectorregels, visuele gewichten, drempels of offsetprofielen zijn door deze audit gewijzigd. Geen opgeslagen docentselecties, bronbestanden of synchronisatiegegevens zijn aangepast.
6. De volgende ontwikkelstap is een aparte analyse van contextgroepsplitsingen en -samenvoegingen, plus hoge-resolutiecontrole van de grootste vraagfragmentafwijkingen. Alleen herhaalbare, visueel verklaarde patronen kunnen later kandidaat worden voor regressietests.
