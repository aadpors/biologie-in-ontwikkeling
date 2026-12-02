# Leerdata-exporten

Deze map is bedoeld voor handmatig vastgelegde, gedateerde leerdata-exporten. De automatische GitHub-synchronisatie plaatst de actuele export onder `examenverwerker/0.19/synced-data/learning/`.

## Werkwijze

1. Start de normale Examenverwerker met `start.bat`, zodat de bestaande examenbibliotheek en de gedeelde database worden gebruikt.
2. Open de leerbank en kies **Volledige leerdata exporteren**.
3. Kopieer het gedownloade bestand naar deze map.
4. Geef iedere export een eigen datum in de bestandsnaam, bijvoorbeeld `examenverwerker-leerdataset-2026-12-01.json`.
5. Commit en push het JSON-bestand met GitHub Desktop.

Overschrijf oudere exports niet. Zo kunnen wijzigingen in docentcorrecties en de omvang van de dataset worden vergeleken.

## Inhoud en indeling

- `training_eligible: true`: het examen bevat ten minste één afgeronde inhoudelijke stap.
- `holdout_candidate: true`: er is nog geen inhoudelijke stap afgerond. Gebruik deze examens niet voor het ontwikkelen of afstellen van detectieregels; ze zijn bedoeld als onafhankelijke validatiekandidaten.
- Bronbestanden worden gekoppeld via de bestandsnaam en SHA-256-hash. De PDF's zelf worden niet in dit JSON-bestand gekopieerd.
- Lokale database-ID's en bestandspaden worden niet geëxporteerd.

Deze repository is openbaar. De export kan examenmetadata en herkende exameninhoud bevatten. Voeg geen leerlinggegevens, persoonsgegevens, lokale databases of geheimen toe.
