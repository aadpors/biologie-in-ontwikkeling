# Leerdata en programmaverbetering — Examenverwerker 0.19

> **Actuele opslagroute (22 december 2026):** de brondata en leerdata synchroniseren naar `main`, onder `examenverwerker/0.19/synced-data/`. De oudere HANDOVER beschrijft historische momentopnamen; de actuele manifest-, database- en leerdatasetbestanden in dat pad zijn leidend. De oude syncbranch wordt niet meer gebruikt als schrijfbestemming.

## Startpunt voor iedere werksessie

Lees eerst [HANDOVER.md](HANDOVER.md). Dat bestand bevat de actuele exameninventaris, de precieze betekenis van de exportaantallen, de beschikbare databestanden en het protocol om na een nieuwe synchronisatie de stand opnieuw vast te stellen.

**Let op de betekenis van de aantallen:** `reviewed_exam_count` telt examens met ten minste één afgeronde inhoudelijke stap (`training_eligible`) en betekent dus niet “volledig verwerkt”. De telling van volledig verwerkte examens moet worden afgeleid uit de afzonderlijke workflowstappen. Imports die niet in de bevestigde leerdata-export staan, zijn ook niet zichtbaar in `holdout_candidate_count`.

De leerdata-export, de volledige synchronisatiemanifestatie en de handmatig gemaakte analysepakketten kunnen verschillende populaties en tijdstippen beschrijven. Vergelijk daarom altijd hun branch, commit en tijdstempel voordat cijfers worden gecombineerd.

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

De knop **Analyseer handelingen en verbeter programma** in de examenbibliotheek maakt op verzoek een pakket in de gedeelde lokale gegevensmap `examenverwerker/data/learning-analysis/` (de `DATA`-map van de applicatie, buiten de versiegebonden programmamap). De laatste drie pakketten blijven lokaal beschikbaar en worden meegenomen in de GitHub-back-up.

Het pakket bevat uitsluitend geaggregeerde kenmerken en aantallen:
- verschillen tussen automatische vraagtype-, punten- en optievoorstellen en de docentbeslissing;
- acceptatie- en afwijzingsaantallen bij vraagstartdetectie;
- correcties op fragmentgrenzen en stitched selecties;
- score- en antwoordintegriteitsverschillen;
- contextreview en onafhankelijke examendekking;
- feedbackpatronen, regressiecasussen en layoutfamilies.

Het analysepakket bevat geen vraag- of antwoordteksten, antwoordopties, examennummers, lokale database-ID's, bestandsnamen of absolute bestandspaden. Het is bewijsmateriaal voor menselijke beoordeling. Het past geen detector, workflowregel of docentbeslissing automatisch aan. De inhoudelijke AI-/ontwikkelaarsbeoordeling vindt na het downloaden buiten de applicatie plaats.

## Bronpagina's bij grensvergelijking

Een automatische en handmatige fragmentgrens zijn alleen pixelmatig vergelijkbaar wanneer zowel de bovenrand als de onderrand naar dezelfde bronpagina('s) verwijzen. Een fragment dat over meerdere bronpagina's loopt, moet op beide randen dezelfde pagina-indeling hebben. Ontbrekende of tegenstrijdige paginametadata maakt het paar niet-verifieerbaar; neem het niet op in offsetmedianen of pixelkwaliteitstellingen.

## Verificatie van historische grensfeedback

Voor historische grensfeedback uit de gesynchroniseerde export gelden extra verificatieregels. De export gebruikt `exam_key` en `source_sha256`; oudere lokale opslag kan `exam_id` en `source_hash` gebruiken. Per examen, documentsoort en bronbestand wordt alleen de laatste revisie gebruikt. Een historisch automatisch voorstel wordt uitsluitend als vergelijkingsbasis geaccepteerd wanneer de opgeslagen boven- en ondergrenscorrecties samen exact de huidige definitieve handmatige grenzen opleveren. Een overeenkomst van alleen de bron-PDF-hash is onvoldoende. Als de afbeelding is gewijzigd of de automatische nulmeting niet kan worden geverifieerd, worden geen automatische grenzen gereconstrueerd met de actuele detector. De handmatige eindgrenzen blijven dan uitsluitend visuele referenties.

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
