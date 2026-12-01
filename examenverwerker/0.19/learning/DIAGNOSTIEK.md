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
