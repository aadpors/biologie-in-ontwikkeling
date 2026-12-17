# Handover Examenverwerker 0.21.0 — erratum scorecorrectie

## Branch en uitgangspunt
- Branch: `bouw/examenverwerker-0.21-erratum-score`
- Basis: Examenverwerker 0.20-kandidaat commit `5851885405384be113566157920677d33ded8e10`
- De wijzigingen zijn alleen op deze ontwikkelbranch aangebracht. `main`, de synchronisatiebranch en live BioScope zijn niet aangepast.
- Versie in `examenverwerker/__init__.py`: 0.21.0.

## Aangeleverde bron
PDF: `HA-1018-a-19-1-c-A2.pdf`, tweede aanvulling op het correctievoorschrift, biologie havo 2019 tijdvak 1.

De bron zegt bij vraag 5: altijd 2 scorepunten toekennen, ongeacht of er antwoord is gegeven en ongeacht het gegeven antwoord. De toelichting noemt ontbrekende schaalverdeling in de grafieken en mogelijke twijfel bij kandidaten.

## Implementatie in 0.21.0
- `errata.py` herkent expliciete formuleringen van onvoorwaardelijke scoretoekenning.
- De analyse levert een `score_override`-directive op met vraagnummer, aantal scorepunten, `award: always`, bronbestand en geciteerde passage.
- Dit type directive komt niet in `suggested_excluded_question_numbers` terecht en sluit de vraag dus niet uit de oefenmodule uit.
- Erratumreview toont de scorecorrectie apart en maakt expliciet dat het geen uitsluiting is.
- De bestaande bevestigingsstap bewaart de herkende directives als erratum-evidence bij de bronhash.

## Beperking / expliciete controle
Deze versie herkent en registreert de correctieregel, maar past geen kandidaat-score of beoordelingsuitkomst automatisch aan. De docent moet de regel bevestigen en toepassen bij beoordeling. De PDF en oorspronkelijke vraagfragmenten blijven ongewijzigd.

## Tests en release
- Nieuwe regressietest voor de aangeleverde CvTE-formulering.
- Nog te doen: volledige Python-testsuite, frontend-contracttests, Windows smoke/start, portable artifact-build en CI-resultaat controleren.
- Pas na geslaagde controles pakket als 0.21 aanbieden. Niet mergen of publiceren zonder expliciete toestemming.

## Rollback
Terugzetten naar de vorige programmaversie verwijdert de parser/UI-herkenning. De bron-PDF en erratum-evidence blijven in de lokale/synced data behouden; 0.20 zal de nieuwe directive niet als scorecorrectie tonen.
