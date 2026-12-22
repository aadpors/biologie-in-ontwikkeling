# Diagnostiek en validatie van de leerbank

## Wat de dashboarddiagnostiek telt

De diagnostiek vergelijkt de opgeslagen automatische voorstellen en docentacceptatie op structurele JSON-velden. Lijsten worden als geheel beschouwd; individuele tekst- of fragmentinhoud wordt niet geanalyseerd of getoond. De uitkomst is een frequentieoverzicht van gewijzigde velden, geen foutscore.

## Validatieprotocol

1. **Voorbeeldregistratie:** uitsluitend expliciet beoordeelde voorbeelden komen in de feedbackbank.
2. **Groepering:** vergelijkbare documenten/layouts kunnen later worden gegroepeerd, maar een groep is geen bewijs dat een detectieregel generaliseerbaar is.
3. **Training:** train-/ontwikkelvoorbeelden mogen worden gebruikt voor het aanpassen van detectoren.
4. **Validatie:** afzonderlijke examens en documentfamilies moeten worden gebruikt voor onafhankelijke evaluatie; voorkom dat pagina's van hetzelfde examen in meerdere splits terechtkomen.
5. **Test:** houd de uiteindelijke testgroep gesloten totdat een wijziging is bevroren.
6. **Regressie:** voor iedere detectorwijziging moeten zowel positieve als negatieve regressietests worden toegevoegd.
7. **Acceptatie:** een detectorwijziging wordt niet automatisch uitgerold; menselijke review en aantoonbare testresultaten blijven vereist.

## Voorzichtigheid

De huidige diagnostiek is alleen een eerste, uitlegbare inventarisatie. Ze classificeert geen fouttypen, voorspelt geen kwaliteit en past geen regels aan. De bestaande feedbackbank moet eerst voldoende voorbeelden en gecontroleerde splits bevatten voordat conclusies over prestaties worden getrokken.


## Layoutfamilies (prototype in 0.19.7)

Een helper groepeert feedbackvoorbeelden op vijf discrete geometrische kenmerken (zone, fragmenthoogte, paginavorm en witruimtebanden). De helper gebruikt geen PDF-tekst of pixelwaarden. Groepering is uitsluitend inventarisatie: zij verandert geen detectie. Een aparte controle valideert dat elk examen-ID slechts één partition-label krijgt (train, validation of test). Er worden nog geen exam-ID's ingedeeld; deze stap vereist een bewuste datasetkeuze. Houd examens als geheel apart om leakage tussen pagina's/vraagfragmenten te voorkomen.


## Reproduceerbare regressiecasussen (0.19.9)

De diagnostiek bouwt een inventaris van feedbackvoorbeelden die expliciet door de docent zijn beoordeeld. Een casus bestaat alleen uit de taak, het label, discrete detectorfeatures en eventuele relatieve boven-/ondergrensoffsets. Identieke casussen krijgen een deterministische hash en worden samengevoegd. Per casus worden het aantal waarnemingen en het aantal onafhankelijke examens geteld.

De uitvoer bevat nadrukkelijk geen examen-ID's, bestandsnamen, vraag- of paginanummers, absolute PDF-coördinaten, vraagtekst of antwoordtekst. Examenidentiteiten worden uitsluitend lokaal gebruikt om onafhankelijke dekking te tellen. Voorbeelden zonder bruikbare kenmerken of expliciet label worden overgeslagen.

Deze casusinventaris is nog geen automatisch trainingsproces. Een toekomstige detectorwijziging moet de casussen eerst omzetten naar expliciete positieve en negatieve regressietests en vervolgens worden gevalideerd op examens die niet bij de ontwikkeling zijn gebruikt.


De feature-export gebruikt een gesloten allowlist: voor vraagstarts alleen `form`,
`x_band`, `y_zone`, `font_band` en `duplicate`; voor fragmentlayout alleen
de vijf bekende geometrische categorieën met vooraf vastgelegde waarden.
Onbekende sleutels en waarden worden overgeslagen. Dit voorkomt dat een later
toegevoegd vrijetekstveld ongemerkt in een regressiecasus terechtkomt.


## Volledige leerdata-export (schema 2.1)

De export bevat niet langer alleen de append-only feedbacktabel. Per examen worden alle afgeronde workflowstappen meegenomen. De huidige praktijkdata bevat automatische voorstellen en docentbeslissingen voor vraagstarts en fragmenten. Voor vraagtypen, punten en antwoordopties bevat de oude export alleen de definitieve docentbeslissingen. Vanaf 0.19.12 bewaart een nieuwe review ook het oorspronkelijke voorstel apart.

De export bevat:
- een pseudonieme `exam_key`, afgeleid van de verzameling bron-PDF-hashes en daardoor stabiel bij herimport;
- documentbestandsnamen, SHA-256-hashes en paginatellingen;
- de status en evidence van iedere afgeronde stap;
- bestaande feedbackrecords met een deterministische `record_key`;
- `training_eligible` voor examens met ten minste één afgeronde inhoudelijke stap;
- `holdout_candidate` voor examens zonder afgeronde inhoudelijke stap.

Conceptgegevens uit niet-afgeronde stappen worden niet als leervoorbeeld opgenomen. Lokale examen- en document-ID's, bestandspaden en tijdelijke afbeeldings-/API-URL's worden verwijderd. De bron-PDF's worden niet in de JSON gekopieerd; de bestandsnaam en hash verwijzen naar de bron in de examenbibliotheek.

De repository is openbaar. Een export die hier wordt toegevoegd, is dus openbare praktijkdata en kan inhoud uit examens bevatten. Laat leerlinggegevens, persoonsgegevens, lokale databases en geheimen buiten de export. Gebruik een private repository wanneer de praktijkdata niet openbaar mag zijn. De export verandert geen detectoren; menselijke goedkeuring blijft leidend.


## Onafhankelijke examens als minimale leereis

De praktijkexport bevat meerdere historische momentopnamen van dezelfde beoordeling. Daarom mag het aantal losse kandidaatlabels niet worden verward met het aantal onafhankelijke examens.

De actuele leerprofielen gebruiken per combinatie van examen, workflowtaak en bron-PDF uitsluitend de laatst opgeslagen review. De historie blijft append-only beschikbaar voor analyse. Een kenmerk voor vraagstartdetectie wordt pas actief bij minimaal vijf gelabelde voorbeelden uit minimaal drie onafhankelijke examens. Een fragmentgrensprofiel vereist minimaal vijf correcties uit minimaal drie onafhankelijke examens. Een layoutprofiel moet aan dezelfde eis voldoen.

De export bevat vanaf deze versie een `reviewed_at`-tijdstempel en een oplopend `revision`-nummer per examen/taak/bron-PDF. Zonder deze velden kan een eerdere export met meerdere momentopnamen niet betrouwbaar worden teruggebracht tot de laatste beoordeling.

## Historische dekking van de eerste praktijkexport — niet actueel

> **Historische cijfers; niet gebruiken als actuele stand.** Deze paragraaf beschrijft de eerste praktijkexport. De aantallen zijn ingehaald door de synchronisatie op de actieve 0.19-branch. Raadpleeg [HANDOVER.md](HANDOVER.md) voor de actuele exameninventaris, de status per examen en de geldende definities. De actuele cijfers moeten altijd opnieuw worden gecontroleerd aan de hand van de branch-head, `sync-manifest.json`, de volledige leerdata-export en `diagnostics.json`.

- 7 van de 16 examens bevatten afgeronde inhoudelijke workflowstappen.
- 9 examens zijn nog niet verwerkt en blijven holdout-kandidaten.
- Vraagstartfeedback voor opgaven komt uit 6 onafhankelijke examens; voor correctievoorschriften uit 7.
- Aanvullingen zijn slechts in 2 examens beoordeeld; uitwerkbijlagen in 1.
- Stitched-fragmentgrenzen zijn beoordeeld in 5 examens.
- De bestaande vraagtype-, punten- en optiegegevens bevatten definitieve docentbeoordelingen, maar geen oorspronkelijke automatische voorstellen. Vanaf 0.19.12 wordt het voorstel dat de docent bij het openen van een nieuwe review ziet apart opgeslagen naast de eindbeslissing. De bestaande records worden niet met een achteraf opnieuw berekende baseline aangevuld.

Deze aantallen zijn een inventarisatie van de export, geen prestatiemeting. De negen holdout-examens mogen pas na het bevriezen van een detectorwijziging worden gebruikt voor onafhankelijke validatie.
