# Pixelplaatsingsaudit — zes betrouwbare automatische vergelijkingen

**Datum:** 5 december 2026  
**Status:** eerste reproduceerbare, pixelafgeleide kwaliteitscontrole; geen detectorwijziging  
**Werkbranch:** `bouw/examenverwerker-0.19-voorzichtig`  
**Basisexport:** `analysis-20261204T201617898468Z.json`  
**Exportmoment:** 4 december 2026 20:16:17.898468 UTC  
**Export-appversie:** 0.19.27  
**Exportblob SHA:** `b8f615f7b0e7b0ab77bd5ddcbdcd39a3f0256b96`

## 1. Afbakening en betrouwbaarheid

De controle omvat uitsluitend de zes eerder als betrouwbaar aangemerkte automatische-versus-handmatige vergelijkingen:

| Examen | exam_key | Document |
|---|---|---|
| VWO 2023 tijdvak 1 | `17d02f9047462a871354` | Opgaven en correctievoorschrift |
| HAVO 2024 tijdvak 1 | `0f7289667395649db252` | Opgaven en correctievoorschrift |
| HAVO 2024 tijdvak 2 | `fbb8b2b8145b9e89f6a4` | Opgaven en correctievoorschrift |

Voor alle zes afbeeldingen geldt:
- de automatische nulmeting is destijds daadwerkelijk vastgelegd en hoort bij dezelfde gestitchte afbeeldingshash;
- bron: `captured_displayed_proposal`;
- geen historische of achteraf gereconstrueerde nulmetingen;
- de afbeelding- en coördinatenidentiteit is geldig;
- de grenzen zijn op de actuele gestitchte afbeelding beoordeeld.

Er zijn 283 één-op-één vergelijkbare fragmenten: 151 bij opgaven en 132 bij correctievoorschriften. De vergelijking koppelt uitsluitend hetzelfde fragmenttype en exact dezelfde vraagnummer(s). Niet-gematchte fragmenten tellen niet mee in de gepaarde kwaliteitsvergelijking.

| Document | Automatische fragmenten | Handmatige fragmenten | Gepaarde fragmenten | Niet-gematchte handmatige fragmenten |
|---|---:|---:|---:|---:|
| Opgaven | 190 | 201 | 151 | 50 |
| Correctievoorschrift | 133 | 132 | 132 | 0 |

Bij opgaven zijn dus 39 automatische en 50 handmatige fragmenten niet één-op-één vergelijkbaar. De uitkomsten mogen niet zonder meer naar die fragmenten worden geëxtrapoleerd.

## 2. Meetmethode

De audit gebruikt de reeds opgeslagen kenmerken uit `boundary_visual_features()`. Die kenmerken zijn berekend op basis van de gestitchte afbeelding, de witte pixelstroken en de tekst-/structuurposities van de bijbehorende bron-PDF. Er wordt geen vraag- of antwoordtekst geëxporteerd.

Drie afzonderlijke indicatoren zijn vergeleken:

1. **Brede witte scheiding:** `white_band = broad`; de grens ligt in een witte strook van meer dan 10 pixels.
2. **Benodigde inhoud dichtbij:** `inner_text_distance = near|touching`; de dichtstbijzijnde tekstregel aan de binnenzijde ligt op maximaal 2,5% van de bronpaginahoogte. Dit helpt controleren dat de grens niet onnodig diep in de inhoud ligt.
3. **Aangrenzende inhoud voldoende gescheiden:** `outer_text_distance = mid|far|none`; tekst aan de buitenzijde ligt ten minste 2,5% van de bronpaginahoogte van de grens af, of ontbreekt aan die zijde.

De drie indicatoren worden niet samengevoegd tot één score. Een hogere hoeveelheid inkt buiten een grens is op zichzelf geen fout: die tekst kan bij het voorgaande fragment horen. De afstand tot die tekst en de witte scheiding zijn informatiever.

## 3. Resultaten: opgaven

Alle aantallen zijn gebaseerd op dezelfde gepaarde fragmenten. De waarden tonen automatische nulmeting → definitieve docentgrens.

| Rand | Gepaarde grenzen | Brede witte scheiding | Binnenste tekst dichtbij | Buitenste tekst gescheiden |
|---|---:|---:|---:|---:|
| Bovenrand | 151 | 53/151 (35,1%) → **138/151 (91,4%)** | 145/151 (96,0%) → **147/151 (97,4%)** | 50/151 (33,1%) → **138/151 (91,4%)** |
| Onderrand | 151 | 34/151 (22,5%) → **130/151 (86,1%)** | 135/151 (89,4%) → **141/151 (93,4%)** | 23/151 (15,2%) → **136/151 (90,1%)** |

Dezelfde richting is zichtbaar in elk van de drie examens:

| Examen | Rand | Brede witte scheiding: automatisch → docent | Buitenste tekst gescheiden: automatisch → docent |
|---|---|---:|---:|
| VWO 2023 tijdvak 1 | Boven | 19/46 → 43/46 | 19/46 → 44/46 |
| VWO 2023 tijdvak 1 | Onder | 9/46 → 41/46 | 6/46 → 43/46 |
| HAVO 2024 tijdvak 1 | Boven | 13/50 → 44/50 | 11/50 → 45/50 |
| HAVO 2024 tijdvak 1 | Onder | 8/50 → 41/50 | 3/50 → 45/50 |
| HAVO 2024 tijdvak 2 | Boven | 21/55 → 51/55 | 20/55 → 49/55 |
| HAVO 2024 tijdvak 2 | Onder | 17/55 → 48/55 | 14/55 → 48/55 |

**Interpretatie:** de docentgrenzen liggen bij opgaven veel vaker in een brede witte scheiding en hebben veel vaker voldoende afstand tot de eerstvolgende tekst aan de buitenzijde. De afstand tot de eerste benodigde tekst aan de binnenzijde blijft gelijk of verbetert licht. Dit is sterk aanwijzend bewijs dat de definitieve docentgrenzen de fragmenten visueel strakker afbakenen dan de oorspronkelijke automatische voorstellen.

## 4. Resultaten: correctievoorschriften

| Rand | Gepaarde grenzen | Brede witte scheiding | Binnenste tekst dichtbij | Buitenste tekst gescheiden |
|---|---:|---:|---:|---:|
| Bovenrand | 132 | 129/132 (97,7%) → **132/132 (100%)** | 132/132 (100%) → **132/132 (100%)** | 132/132 (100%) → **132/132 (100%)** |
| Onderrand | 132 | 128/132 (97,0%) → **129/132 (97,7%)** | 101/132 (76,5%) → **132/132 (100%)** | 100/132 (75,8%) → **132/132 (100%)** |

**Interpretatie:** bij de bovenranden van de correctievoorschriften waren de automatische grenzen op deze drie examens al dicht bij het plafond van de gekozen indicatoren. Bij de onderranden is een duidelijke verbetering zichtbaar: de docentgrenzen houden de laatste benodigde tekst dichter bij de grens en laten meer afstand tot tekst buiten het fragment. Een algemene correctie voor alle CV-onderranden is hiermee niet onderbouwd; de voorbeelden zijn afkomstig uit slechts drie examens.

## 5. Aanvullende geometrische bevindingen

De mediane absolute verschuivingen van de opgavenfragmenten zijn substantieel:

| Examen | Bovenrand | Onderrand |
|---|---:|---:|
| VWO 2023 tijdvak 1 | 38 px | 154,5 px |
| HAVO 2024 tijdvak 1 | 75 px | 114,5 px |
| HAVO 2024 tijdvak 2 | 75 px | 113 px |

Bij correctievoorschriften is de mediane absolute verschuiving voor beide randen in elk examen 0 px. Dat mag niet worden gelezen als “alles stond goed”: er zijn uitschieters. De grootste absolute verschuivingen zijn 224 px voor een bovenrand en 205 px voor een onderrand. Medianen alleen verbergen dus relevante uitzonderingen.

Alle automatische én handmatige grensposities in de zes vergelijkingen vallen binnen de opgeslagen witte-rijranges: 646/646 automatische en 666/666 handmatige grenzen. Er is in deze zes afbeeldingen geen grens als paginaovergang geregistreerd.

Een één-dimensionale interval-overlap/union-meting heeft bij opgaven een lage mediane overlap (0,185–0,212) en bij correctievoorschriften een hoge mediane overlap (0,927–1,000). Dit beschrijft vooral hoeveel de geselecteerde fragmenthoogte verschilt. Het is geen zelfstandige kwaliteitsmaat: een korter handmatig fragment kan juist correcter zijn wanneer de automatische selectie veel witruimte of materiaal van een volgend fragment bevat.

## 6. Conclusie en grenzen aan de conclusie

1. **Opgaven:** de pixelafgeleide indicatoren ondersteunen in alle drie de examens dat de definitieve docentgrenzen veel beter aansluiten op de witte scheidingen en de aangrenzende tekst dan de oorspronkelijke automatische voorstellen.
2. **Correctievoorschriften:** de bovenranden waren al sterk; de onderranden laten een duidelijke verbetering in de nabijheid van de eigen tekst en de scheiding van buitenliggende tekst zien.
3. De resultaten onderbouwen geen uniforme pixeloffset. De verschillen variëren sterk per fragment en per rand.
4. De steekproef bestaat uit slechts drie onafhankelijke examens. Zij is onvoldoende voor het onafhankelijk valideren van nieuwe automatische offsetcorrecties.
5. Dit is een controle van pixelafgeleide randkenmerken, geen volledige handmatige pixel-voor-pixel inspectie van iedere pagina. De tekstafstand wordt mede bepaald door PDF-tekstregels; figuren, kaders en betekenis van de inhoud vragen waar nodig nog visuele controle.
6. De analyse-export is gegenereerd met appversie 0.19.27, vóór 0.19.30 en 0.19.31. De opgeslagen kenmerken zijn dus niet opnieuw berekend met de huidige applicatieversie. Herhaal deze audit met een nieuwe export uit 0.19.31 voordat de uitkomst als actuele runtime-validatie wordt gebruikt.

## 7. Besluiten

- Geen detectorregels, visuele gewichten, drempels of offsetprofielen aangepast.
- Geen automatische nulmetingen gereconstrueerd.
- Geen opgeslagen docentselecties, bronbestanden, synchronisatiegegevens of database-inhoud gewijzigd.
- De minimumdrempel van vijf voorbeelden uit drie onafhankelijke examens blijft gehandhaafd.
- De volgende controle moet de pixelafgeleide metingen herhalen met een nieuwe analyse-export uit 0.19.31 en daarna de grootste resterende afwijkingen inhoudelijk op hoge resolutie controleren.
- PR #44 blijft draft en ongefuseerd totdat de gebruiker de praktijktest heeft uitgevoerd en expliciet over samenvoegen besluit.
