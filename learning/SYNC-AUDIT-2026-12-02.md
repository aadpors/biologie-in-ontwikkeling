# Controle gesynchroniseerde examenbibliotheek — 2 december 2026

## Reikwijdte en integriteit

De controle is uitgevoerd op de branch `examen-data` van `aadpors/biologie-in-ontwikkeling`, met de synchronisatiemanifestatie die bij deze upload hoort.

- **2.013 bestanden** in het manifest, samen **152.791.662 bytes (145,7 MiB)**.
- Bestandstypen: 17 PDF-bronnen, 1.960 PNG-afbeeldingen, 27 JSON-bestanden en 9 Markdown-bestanden.
- De 17 bron-PDF's zijn gekoppeld aan de zeven examendossiers.
- De SHA-256-hashes van alle 17 PDF's komen overeen tussen de leerdata-export en het synchronisatiemanifest. Er is dus geen bronbestand gevonden waarvan de exporthash afwijkt van de gesynchroniseerde versie.

### Afgeleide afbeeldingen

| Onderdeel | Aantal PNG-bestanden |
|---|---:|
| Contexten | 217 |
| Fragmenten correctievoorschrift | 970 |
| Lange afbeeldingen correctievoorschrift | 7 |
| Fragmenten opgaven | 748 |
| Lange afbeeldingen opgaven | 7 |
| Fragmenten CV-aanvulling | 4 |
| Lange afbeeldingen CV-aanvulling | 2 |
| Fragmenten uitwerkbijlage | 4 |
| Lange afbeeldingen uitwerkbijlage | 1 |
| **Totaal** | **1.978** |

De aantallen zijn bestandsaantallen, geen telling van unieke vragen: een meerpaginafragment kan uit meerdere PNG-bestanden bestaan. De categorieën tellen samen op tot alle 1.960 PNG-bestanden in het manifest.

## Leerdata

De gesynchroniseerde export `learning/examenverwerker-leerdataset.json` gebruikt schema 2.1 en bevat:

- 7 beoordeelde examendossiers uit 2024–2026;
- 38 feedbackrecords;
- 292 antwoordrecords, alle 292 expliciet als beoordeeld gemarkeerd;
- antwoordvormen: 167 open, 81 meerkeuze en 44 gesloten.

De vraagnummerkoppeling is in de export voor alle 292 vragen beoordeeld. Er zijn geen ontbrekende CV-koppelingen, extra CV-koppelingen of geregistreerde scoreverschillen.

## Aanvullende diagnose op een echt examen

De 0.19.15-CI-diagnose op het VWO-examen 2026 tijdvak 2 leverde het volgende op:

- 39 verwachte vraagstarts in de opgaven; 39 gedetecteerd.
- 39 verwachte vraagstarts in het correctievoorschrift; 39 gedetecteerd.
- 39 van de 39 pixelcontroles vonden zichtbare donkere pixels op de positie van het vraagnummer.
- De fragmentvoorstellen bevatten 39 vraagvoorstellen en 24 contextvoorstellen. Dit zijn automatische voorstellen, geen reeds door een docent bevestigde fragmenten.

Deze diagnose controleert de detectie van vraagstarts en de aanwezigheid van de vraagnummerpixels. Zij bewijst niet dat alle context- en vraagfragmenten inhoudelijk perfect zijn uitgesneden; daarvoor blijft de visuele controle in de verwerker nodig.

## Gevonden aandachtspunten

### 1. Samengestelde bestandsnaam van CV-aanvulling

Bij examen `vw-1018-a-24-1` staat `vw-1018-a-24-1-c-a.pdf` in de documentlijst met de automatische suggestie `correctievoorschrift`, terwijl de bevestigde examenmetadata het bestand toewijst aan `aanvulling_correctievoorschrift`.

De parser herkende alleen de eerste code `c` en negeerde de daaropvolgende `a`. In 0.19.15 is dit hersteld voor zowel `-c-a` als genummerde varianten zoals `-c-a1_0`.

De leerdata-export gebruikte eerder een documenttype uit de importmetadata zolang dat veld al gevuld was. Daardoor kon een oude, onjuiste suggestie blijven staan naast een correcte docentbevestiging. De export gebruikt nu de bevestigde toewijzing als leidend en bewaart een afwijkende oorspronkelijke suggestie apart als `suggested_document_type`.

### 2. Ontbrekende maximumscorevergelijkingen

Van de 292 antwoordrecords hebben 251 een expliciete overeenkomst tussen de maximumscore in de opgave en het correctievoorschrift. Bij 41 vragen is de vergelijking niet beschikbaar:

- 39 vragen in `vw-1018-a-26-2`: de afzonderlijke vraaganalyse bevat wel een maximumscore, maar de opgeslagen antwoordrecords bevatten geen maximumscore uit de opgave of het CV. Dit wijst waarschijnlijk op verouderde antwoordreview-evidence; het opnieuw openen van stap 12 kan de scores met de actuele analyse opnieuw opbouwen.
- 2 vragen in `ha-1018-a-26-2` (vragen 4 en 32): de opgavenscore is 2 punten, maar de CV-score ontbreekt in de opgeslagen antwoordregistratie.

De eerdere integriteitscontrole rapporteerde alleen expliciete scoreverschillen. Een ontbrekende score werd daardoor niet als verschil geteld en kon ongemerkt als 'geen afwijking' passeren. In 0.19.15 worden ontbrekende vergelijkingen afzonderlijk getoond. De integriteitscontrole en de definitieve eindcontrole blokkeren afronding totdat de antwoord- en puntenscores opnieuw zijn gecontroleerd.

Dit is een controle op de opgeslagen exportgegevens; de 41 ontbrekende vergelijkingen betekenen niet automatisch dat de bron-PDF's zelf onvolledig zijn.

## Privacy en toegankelijkheid

De repository `aadpors/biologie-in-ontwikkeling` is openbaar. De branch `examen-data` bevat niet alleen de JSON-leerdata, maar ook de 17 bron-PDF's en de afgeleide PNG-afbeeldingen. Deze bestanden zijn daardoor publiek toegankelijk via GitHub. De synchronisatie verwijdert lokale database-ID's en absolute paden, maar dat maakt de bronbestanden zelf niet privé. Controleer of openbare verspreiding van deze examenbestanden en fragmenten is toegestaan; gebruik anders een private repository voor de data.

## Verwerking in 0.19.15

De gevonden gevallen zijn verwerkt in de code en regressietests:

1. samengestelde suffixen voor CV-aanvullingen herkennen;
2. bevestigde documenttoewijzing laten prevaleren boven een automatische bestandsnaamsuggestie;
3. ontbrekende maximumscorevergelijkingen expliciet signaleren;
4. afronding van integriteitscontrole en eindcontrole blokkeren zolang die vergelijkingen ontbreken;
5. in beide controles een herstelroute naar stap 12 aanbieden.

De wijzigingen staan op de concept-PR; ze zijn nog niet samengevoegd of uitgerold.
