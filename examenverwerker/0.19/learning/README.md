# Leerdata en programmaverbetering — Examenverwerker 0.19

## Bron van waarheid

De lokale SQLite-database is de primaire opslag voor examenmetadata, workflowstappen, docentcorrecties, publicaties en leerfeedback. De tabel `fragment_learning_feedback` bewaart expliciete correcties append-only; afgeronde en tussentijdse workflowbeslissingen staan in de workflow-evidence.

De synchronisatie maakt een consistente, portable SQLite-momentopname en bewaart de bijbehorende bronbestanden en afgeleide fragmenten op GitHub. Ook onafgeronde imports worden meegenomen, zodat ze op een tweede computer kunnen worden hervat. Tokens, lokale database-ID's en absolute bestandspaden worden niet overgedragen.

## Twee verschillende exports

### Volledige leerdata-export

De automatische export staat op GitHub onder `examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json`.

- Bevat afgeronde workflowstappen van bevestigde examens.
- Bevat automatische voorstellen en definitieve docentbeslissingen waar beide zijn vastgelegd.
- Bevat documenttypen, bronhashes en pseudonieme examensleutels.
- Houdt onafgeronde stappen buiten de trainingsvoorbeelden.
- Kan geëxtraheerde vraagteksten, antwoordteksten en antwoordopties bevatten.

Behandel deze volledige export en de bijbehorende repository als openbare exameninhoud. Voeg nooit leerlinggegevens, persoonsgegevens, tokens of andere geheimen toe.

### Handmatig analysepakket

De knop **Analyseer handelingen en verbeter programma** in de examenbibliotheek maakt op verzoek een pakket onder `learning-analysis/`. De laatste drie pakketten blijven lokaal beschikbaar en worden meegenomen in de GitHub-back-up.

Het pakket bevat uitsluitend geaggregeerde kenmerken en aantallen:
- verschillen tussen automatische vraagtype-, punten- en optievoorstellen en de docentbeslissing;
- acceptatie- en afwijzingsaantallen bij vraagstartdetectie;
- correcties op fragmentgrenzen en stitched selecties;
- score- en antwoordintegriteitsverschillen;
- contextreview en onafhankelijke examendekking;
- feedbackpatronen, regressiecasussen en layoutfamilies.

Het analysepakket bevat geen vraag- of antwoordteksten, antwoordopties, examennummers, lokale database-ID's, bestandsnamen of absolute bestandspaden. Het is bewijsmateriaal voor menselijke beoordeling. Het past geen detector, workflowregel of docentbeslissing automatisch aan. De inhoudelijke AI-/ontwikkelaarsbeoordeling vindt na het downloaden buiten de applicatie plaats.

## Ontwikkel- en validatieprincipes

1. Bewaar het automatische voorstel en de definitieve docentbeslissing afzonderlijk.
2. Gebruik alleen expliciet beoordeelde voorbeelden als positieve of negatieve labels.
3. Splits voorbeelden per documentsoort en detectietaak.
4. Gebruik layoutkenmerken in plaats van absolute pixelcoördinaten.
5. Houd validatie en test per volledig examen gescheiden; pagina's uit één examen mogen niet over meerdere sets worden verdeeld.
6. Voeg voor iedere detectorwijziging positieve én negatieve regressietests toe.
7. Test wijzigingen op onafhankelijke examens voordat een kandidaatversie wordt vrijgegeven.
8. De docent blijft beslisser; leerprofielen zijn uitsluitend voorstellen en rangschikkingssignalen.

## Mapinhoud

- `DIAGNOSTIEK.md`: validatieprotocol en interpretatie van de diagnostiek.
- `cases/`: documentatie voor kleine, reproduceerbare regressiefixtures.
- `datasets/`: documentatie voor handmatig bewaarde, gedateerde exports.
- `archive/`: historische audits en analyses die niet meer als actuele cijfers mogen worden gebruikt.

De bestanden `feedback.json` en `layouts.json` waren lege placeholders en zijn geen actieve opslag. De SQLite-database is hiervoor leidend.
