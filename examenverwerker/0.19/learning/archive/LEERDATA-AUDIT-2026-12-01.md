> **Historisch archief — niet gebruiken als actuele stand.** Deze audit onderzocht de oude hoofdbranch, schema 2.0 en een dataset met 16 examens. De huidige synchronisatie, databaseback-up en leerdata-export zijn sindsdien gewijzigd. De aantallen, examenindeling en conclusies hieronder zijn uitsluitend historisch.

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


## Heranalyse van de nieuwe export — schema 2.1

De bijgewerkte export is op 1 december 2026 opnieuw opgehaald vanaf de hoofdbranch. De blob-SHA is `2570fe3c9e5e6f64822ed2fe0f2ed0842412eb21`. De export bevat nu tijdstempels en revisienummers.

De totaalaantallen zijn gelijk gebleven: 16 examens, 7 inhoudelijk verwerkte examens, 9 holdout-kandidaten en 38 feedbackrecords. De export bevat nog steeds dezelfde zeven verwerkte examens en negen holdout-kandidaten als hierboven.

### Actuele feedback na deduplicatie

Voor de analyse is per combinatie van examen, taak en bronbestand uitsluitend de hoogste revisie gebruikt. Van de 38 historische records blijven zo 26 actuele beoordelingen over.

| Taak | Actuele beoordelingen | Onafhankelijke examens | Voorbeelden | Geaccepteerd | Afgewezen |
|---|---:|---:|---:|---:|---:|
| Vraagstarts opgaven | 6 | 6 | 403 | 253 | 150 |
| Vraagstarts correctievoorschrift | 7 | 7 | 297 | 292 | 5 |
| Vraagstarts aanvulling cv | 2 | 2 | 2 | 2 | 0 |
| Vraagstarts uitwerkbijlage | 1 | 1 | 2 | 2 | 0 |
| Stitched vraaggrenzen | 5 | 5 | 210 | n.v.t. | n.v.t. |
| Stitched contextgrenzen | 5 | 5 | 35 | n.v.t. | n.v.t. |

De ruwe historische aantallen mogen niet als actuele voorbeelden worden gebruikt. De revisievolgorde is nu wel beschikbaar en maakt reproduceerbare selectie mogelijk.

### Vraagstartkenmerken die nu voldoende bewijs hebben

De actuele labels laten duidelijke patronen zien:

- Opgaven: `standalone_number` is 242/243 keer geaccepteerd (99,6%).
- Opgaven: `sequence_warning` is 11/150 keer geaccepteerd (7,3%).
- Opgaven: `duplicate=yes` is 30/180 keer geaccepteerd (16,7%); `duplicate=no` is 223/223 keer geaccepteerd.
- Opgaven: `x_band=0.2` is 0/111 keer geaccepteerd.
- Opgaven: `number_with_text` is 0/10 keer geaccepteerd.
- Correctievoorschrift: `x_band=0.15` is 292/292 keer geaccepteerd; `x_band=0.2` is 0/5 keer geaccepteerd.

Deze featurewaarden zijn in voldoende onafhankelijke examens vertegenwoordigd om de bestaande leerlaag te activeren. Ze blijven uitsluitend een rangschikkingssignaal; ze mogen de expliciete detectie- en reviewstappen niet vervangen.

### Belangrijke veiligheidsbevinding bij fragmentgrenzen

De laatste stitched-vraaggrensreviews bevatten 210 correcties uit vijf examens. De algemene mediane correctie bedraagt -38 pixels voor de bovenrand en -142,5 pixels voor de onderrand. Op zichzelf lijkt dit voldoende spreiding om een algemeen profiel te activeren.

De layoutgegevens laten echter iets anders zien:

- Slechts 40 van de 210 vraaggrensvoorbeelden bevatten layoutkenmerken.
- Die 40 voorbeelden komen uit één onafhankelijk examen.
- Geen enkele afzonderlijke layoutfamilie voldoet aan de eis van minimaal vijf voorbeelden uit minimaal drie examens.

De bestaande code viel bij een moderne selectie met layoutkenmerken zonder actief passend layoutprofiel terug op de algemene pixelmedianen. Dat is niet verantwoord: een pixelcorrectie uit een andere bladspiegel kan een fragment te ver verschuiven. De implementatie is daarom aangescherpt voor zowel vraag- als contextfragmenten. Moderne selecties met layoutkenmerken worden alleen aangepast wanneer hun eigen layoutfamilie voldoende onafhankelijk bewijs heeft. De algemene fallback blijft uitsluitend beschikbaar voor oudere feedback zonder layoutkenmerken. De applicatie legt voortaan ook de layoutkenmerken van contextfragmenten vast in nieuwe reviews, zodat contextgrenzen op dezelfde veilige manier kunnen leren.

Een regressietest dekt dit scenario af. De grensleerlaag kan voor moderne layouts voorlopig dus nog geen automatische verschuiving voorstellen; de docent blijft de grenzen visueel controleren.

### Vraagtype, punten en antwoordopties: baseline ontbreekt nog

In alle zeven verwerkte examens zijn de definitieve vraagtypen, maximumscores en antwoordopties aanwezig. De export bevat voor deze zeven examens echter geen `automatic_questions`-baseline en bevat geen feedbackrecords voor `question_analysis`.

Daarom kan de huidige dataset nog niet aantonen hoe vaak de automatische herkenning van vraagtype, punten en antwoordopties oorspronkelijk fout zat. De definitieve docentbeslissingen zijn wel beschikbaar als referentielabels. Om echte regressievoorbeelden te verzamelen moeten deze stappen opnieuw worden beoordeeld met versie 0.19.12 of nieuwer, zodat het automatische voorstel dat de docent daadwerkelijk ziet naast de eindbeslissing wordt opgeslagen.

### Gevolgen voor verdere ontwikkeling

1. Gebruik schema 2.1 als actuele basis en selecteer altijd de laatste revisie per examen, taak en bronbestand.
2. Gebruik de vraagstartkenmerken met voldoende onafhankelijke examens voor beperkte rangschikking.
3. Pas geen algemene pixelmedianen toe op moderne fragmentselecties met onbekende of onvoldoende bevestigde layoutkenmerken.
4. Verzamel meer layoutfeedback uit verschillende examens voordat layoutgebonden grenscorrecties automatisch worden voorgesteld.
5. Verzamel vraaganalyse-baselines door bestaande examens opnieuw te beoordelen; reconstrueer oude automatische voorstellen niet achteraf.
6. Houd de negen onbewerkte examens apart voor validatie. Gebruik ze niet om de detector af te stellen voordat een wijziging is bevroren.
