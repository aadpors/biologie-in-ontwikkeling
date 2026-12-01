# Eerste audit van de examenleerdata — 1 december 2026

## Bron en omvang

Geanalyseerd bestand: `examenverwerker/examenverwerker-leerdataset.json` op de hoofdbranch, schema 2.0.

- 16 examens in totaal.
- 7 examens met afgeronde inhoudelijke workflowstappen (`training_eligible`).
- 9 nog niet verwerkte examens (`holdout_candidate`).
- 38 feedbackrecords, afkomstig uit 7 verschillende examens.
- Alle documentbestandsnamen uit de export zijn teruggevonden in de repositorymap `examens/`.

De zeven verwerkte examens zijn:
- `vw-1018-a-26-1`
- `ha-1018-a-26-2`
- `vw-1018-a-24-2`
- `vw-1018-a-25-1`
- `vw-1018-a-24-1`
- `ha-1018-a-26-1`
- `vw-1018-a-26-2`

De negen holdout-kandidaten zijn:
- `ha-1018-a-23-1`
- `ha-1018-a-24-1`
- `vw-1018-a-23-1`
- `ha-1018-a-25-2`
- `ha-1018-a-23-2`
- `vw-1018-a-23-2`
- `ha-1018-a-25-1`
- `vw-1018-a-25-2`
- `ha-1018-a-24-2`

## Feedback per taak

De aantallen hieronder zijn ruwe aantallen uit de huidige export. Het zijn geen aantallen onafhankelijke examens of unieke, definitieve beoordelingen; meerdere historische momentopnamen kunnen dezelfde review bevatten.

| Taak | Feedbackrecords | Onafhankelijke examens | Gelabelde voorbeelden |
|---|---:|---:|---:|
| Vraagstarts opgaven | 8 | 6 | 523 |
| Vraagstarts correctievoorschrift | 11 | 7 | 461 |
| Vraagstarts aanvulling cv | 2 | 2 | 2 |
| Vraagstarts uitwerkbijlage | 1 | 1 | 2 |
| Stitched vraaggrenzen | 8 | 5 | 333 |
| Stitched contextgrenzen | 8 | 5 | 74 |

### Voorlopige patronen in vraagstartlabels

In de ruwe export zijn onder meer de volgende patronen zichtbaar:

- Opgaven: `standalone_number` is 323 van 325 keer geaccepteerd (99,4%).
- Opgaven: `sequence_warning` is 12 van 188 keer geaccepteerd (6,4%).
- Opgaven: `x_band=0.2` is 0 van 123 keer geaccepteerd.
- Correctievoorschrift: `standalone_number` is 446 van 451 keer geaccepteerd (98,9%).

Dit zijn bruikbare aanwijzingen voor regressietests, maar geen definitieve prestatiecijfers: de huidige export bewaart niet de volgorde van herhaalde reviews en bevat historische momentopnamen.

## Geconstateerde vertekening: herhaalde momentopnamen

Het examen `vw-1018-a-26-1` heeft vier feedbackrecords voor elk van de twee stitched-fragmenttaken. Dat levert in de huidige export 164 vraaggrensvoorbeelden en 50 contextgrensvoorbeelden uit één examen op. De andere examens leveren per taak aanzienlijk minder voorbeelden.

De oude leerfunctie telde al die momentopnamen bij elkaar op. Daardoor kon één examen een algemeen grensprofiel te sterk beïnvloeden. De huidige implementatie verhelpt dit door voor het actuele leerprofiel per examen, taak en bron-PDF alleen de laatst opgeslagen beoordeling te gebruiken. De append-only historie blijft beschikbaar.

De oude export bevat geen tijdstempels of revisienummers en sorteert records op `record_key`. Daarom kan de laatste beoordeling niet betrouwbaar uit deze bestaande JSON worden afgeleid. Exportversie 2.1 neemt voortaan `reviewed_at` en een oplopend `revision`-nummer op. Na installatie van de bijgewerkte versie moet een nieuwe export worden gemaakt.

## Datadekking en ontbrekende informatie

### Taken met nog te weinig onafhankelijke voorbeelden

- Aanvulling correctievoorschrift: 2 voorbeelden uit 2 examens.
- Uitwerkbijlage: 2 voorbeelden uit 1 examen.

Deze taken krijgen nog geen actieve leerinvloed. De nieuwe drempel is minimaal vijf labels uit minimaal drie onafhankelijke examens.

### Fragmentgrenzen

De stitched vraag- en contextgrenzen zijn in vijf examens beoordeeld. Dit is voldoende voor een voorzichtig algemeen profiel na selectie van de laatste beoordeling per examen. Veel oudere voorbeelden bevatten nog geen `layout_features`; ze kunnen dus geen betrouwbare layout-specifieke profielen vormen.

Nieuwe grensfeedback bevat inmiddels de vijf discrete layoutkenmerken. Een layoutprofiel wordt pas actief bij minimaal vijf correcties uit drie onafhankelijke examens.

### Vraagtype, punten en antwoordopties

De zeven verwerkte examens bevatten definitief beoordeelde waarden voor vraagtype, maximumscore en antwoordopties. In de export staan bij `opgaven_analyse` echter alleen de opgeslagen eindwaarden, bijvoorbeeld `question_type`, `max_points`, `options` en `reviewed`. Het oorspronkelijke automatische voorstel is niet consequent apart bewaard.

Deze gegevens zijn bruikbaar als referentielabels, maar niet om de oorspronkelijke fout van de automatische herkenning te meten. Vanaf 0.19.12 wordt bij nieuwe reviews per vraag zowel het getoonde automatische voorstel als de uiteindelijke docentbeslissing apart opgeslagen. De bestaande zeven examens krijgen geen achteraf opnieuw berekende automatische baseline; die zou niet noodzakelijk overeenkomen met wat de docent destijds zag.

## Besluiten voor de leerlaag

1. Gebruik per examen/taak/bron-PDF alleen de laatste review in actieve leerprofielen.
2. Bewaar alle historische feedbackrecords.
3. Vraagstartkenmerken vereisen minimaal vijf labels uit drie onafhankelijke examens.
4. Fragmentgrens- en layoutprofielen vereisen minimaal vijf correcties uit drie onafhankelijke examens.
5. De negen onbewerkte examens blijven buiten training en worden pas gebruikt voor onafhankelijke validatie nadat een detectorwijziging is bevroren.
6. Geen enkele leerhint keurt een vraagstart of fragmentgrens automatisch goed; de docent blijft beslisser.
