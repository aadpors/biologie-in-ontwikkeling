> **Historisch archief — niet gebruiken als actuele stand.** Dit rapport is gebaseerd op de oude branch `examen-data`, schema 2.1 en een synchronisatiebeleid waarbij onafgeronde imports nog niet werden meegenomen. De huidige branch synchroniseert ook onafgeronde imports en gebruikt een SQLite-momentopname. De aantallen en aanbevelingen hieronder zijn daarom niet actueel; gebruik de huidige leerdata-export en het handmatige analysepakket.

# Leerdata-analyse Examenverwerker 0.19 — 2 december 2026

## Reikwijdte en beperkingen

Deze analyse is gebaseerd op `learning/examenverwerker-leerdataset.json` op de synchronisatiebranch `examen-data` (schema 2.1). De export bevat **7 beoordeelde examens** en **42 feedbackrecords**. Na het samenvoegen van revisies tot de laatste momentopname per examen, taak en bronbestand blijven 29 actuele feedbackmomenten over.

De export bevat **geen holdout-kandidaten**. De negen eerder geïmporteerde maar nog niet verwerkte examens zijn dus niet in deze GitHub-export aanwezig. De synchronisatiecode neemt op dit moment alleen examens met bevestigde metadata op. Deze negen examens mogen niet als trainingsdata worden behandeld; ze zijn bedoeld voor onafhankelijke validatie.

## Vraagstartdetectie

### Opgaven

De actuele feedback bevat 403 gelabelde kandidaatvoorbeelden uit 6 onafhankelijke examens.

| Kenmerk | Geaccepteerd | Totaal | Acceptatie |
|---|---:|---:|---:|
| Losstaand vraagnummer | 242 | 243 | 99,6% |
| Kandidaat met sequentiewaarschuwing | 11 | 150 | 7,3% |
| Nummer met aansluitende tekst | 0 | 10 | 0% |
| Horizontale band 0,15 | 241 | 264 | 91,3% |
| Horizontale band 0,20 | 0 | 111 | 0% |
| Dubbel herkend nummer: ja | 30 | 180 | 16,7% |
| Dubbel herkend nummer: nee | 223 | 223 | 100% |

De kenmerken leveren bruikbare rangschikkingssignalen op. Ze rechtvaardigen geen automatische goedkeuring: de docent blijft iedere vraagstart beoordelen.

### Correctievoorschrift

De actuele feedback bevat 297 gelabelde kandidaatvoorbeelden uit 7 onafhankelijke examens.

- Losstaand vraagnummer: 282/287 geaccepteerd (98,3%).
- Horizontale band 0,15: 292/292 geaccepteerd (100%).
- Horizontale band 0,20: 0/5 geaccepteerd.
- Handmatig toegevoegde vraagstarts: 10/10 geaccepteerd, verspreid over 4 examens.

De herkenning van vraagstarts in het correctievoorschrift is daarmee goed onderbouwd. De vijf voorbeelden in band 0,20 zijn wel een kleine steekproef; de regel blijft een rangschikkingssignaal.

## Fragmentgrenzen

De actuele feedback bevat:

- **249 vraagfragmenten** uit 6 onafhankelijke examens.
- **46 contextfragmenten** uit 6 onafhankelijke examens.
- Bij 79 vraagfragmenten en 11 contextfragmenten zijn aanvullende kenmerken van de bladspiegel vastgelegd.

Geen enkele exacte bladspiegelfamilie haalt momenteel de vereiste combinatie van minimaal vijf voorbeelden én minimaal drie onafhankelijke examens. Daarom is er nog geen onderbouwde layout-specifieke grenscorrectie.

De bestaande veiligheidsregel is hier juist: een moderne selectie met layoutkenmerken krijgt geen globale pixelverschuiving wanneer de exacte layoutfamilie onvoldoende is bevestigd. De oorspronkelijke grens blijft dan staan. Er wordt dus niet geleerd van een groot aantal pixels uit één afwijkende examenopmaak.

## Vraagtypen, punten en antwoordopties

Voor VWO 2026 tijdvak 2 zijn 39 vragen vergeleken met de automatische nulmeting. De opgeslagen review meldt:

- 0 correcties op vraagtypen;
- 0 correcties op maximumscores;
- 0 inhoudelijke correcties op antwoordopties.

Tien antwoordopties verschillen technisch in representatie (`has_image: false` tegenover `option_type: "tekst"`), niet in de herkende antwoordtekst. Dit zijn normalisaties van het gegevensformaat en geen tien OCR-fouten.

Na de aanvullende controle van VWO 2026 tijdvak 2 zijn er in de huidige export geen ontbrekende CV-scores meer voor dat examen.

**Nog open:** bij HAVO 2026 tijdvak 2 ontbreken in de opgeslagen antwoordgegevens de CV-maximumscores bij vraag 4 en vraag 32. De dynamische relatiescontrole in 0.19.15 hoort deze twee vragen als niet-gecontroleerd te signaleren en stap 12 opnieuw ter beoordeling aan te bieden.

## Integriteit van lange fragmentafbeeldingen

De opgeslagen SHA-256-fingerprints konden voor 15 van de 16 aanwezige lange fragmentafbeeldingen rechtstreeks met de synchronisatiemanifestatie worden vergeleken. Eén afbeelding — het correctievoorschrift van VWO 2026 tijdvak 2 — is vanwege de GitHub-bestandslimiet als JPEG-kopie opgeslagen. De hash van die JPEG kan niet rechtstreeks gelijk zijn aan de fingerprint van de oorspronkelijke lokale PNG.

De synchronisatie is daarom aangepast: het manifest bewaart voortaan zowel:

- `sha256`: de hash van de bytes die daadwerkelijk naar GitHub zijn geüpload;
- `source_sha256`: de hash van het oorspronkelijke lokale bestand vóór eventuele conversie.

Zo blijven ook geconverteerde afbeeldingen herleidbaar naar de pixelcoördinaten waarop de docentselecties zijn gebaseerd.

## Herstelroutes in de workflow

De frontend koppelt de herstelknop voor stap 6 expliciet aan `uitwerk_fragments`; deze route mag niet terugvallen op stap 3. Ook de CV-aanvulling had een nummeringsverschil: de fragmentgrenzen horen bij stap 10, niet bij stap 9. De backendmelding en frontendknop zijn gelijkgetrokken en er is een regressietest toegevoegd die beide kanten vergelijkt.

## Privacy en synchronisatie

De repository `aadpors/biologie-in-ontwikkeling` is openbaar. De branch `examen-data` bevat momenteel 17 PDF-bestanden en 2.040 PNG-bestanden, naast JSON- en Markdown-bestanden. De bronbestanden zijn daardoor publiek toegankelijk. Upload geen aanvullende bronexamens naar deze repository voordat is besloten dat openbare verspreiding is toegestaan; voor verdere synchronisatie van niet-openbare bronbestanden is een private repository nodig.

## Conclusies en vervolgstappen

1. Gebruik de vraagstartfeedback om detectievoorstellen te rangschikken, nooit om ze automatisch goed te keuren.
2. Houd moderne fragmentgrenzen layout-specifiek. Er is nog onvoldoende onafhankelijke spreiding om algemene pixelcorrecties op nieuwe opmaak toe te passen.
3. Behandel HAVO 2026 tijdvak 2, vragen 4 en 32, als scorecontrolecasus voor de nieuwe eindcontrole.
4. Houd de negen niet-verwerkte examens apart als blinde validatieset. Ze staan niet in de huidige GitHub-export.
5. Breid de regressieset uit met de werkelijk gecorrigeerde gevallen uit de zeven examens; gebruik daarvoor de laatste, expliciet beoordeelde momentopname per examen en bronbestand.
