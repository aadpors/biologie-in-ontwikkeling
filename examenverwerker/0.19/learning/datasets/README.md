# Leerdata-exporten

De actuele volledige leerdata-export wordt automatisch opgebouwd vanuit de SQLite-database en staat na synchronisatie onder `examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json`.

Deze map is uitsluitend bedoeld voor aanvullende, bewust bewaarde historische exports die nodig zijn om versies te vergelijken. De normale werkwijze vereist geen handmatige GitHub Desktop-commit.

## Werkwijze voor een historische export

1. Start de normale Examenverwerker met `start.bat`.
2. Gebruik indien nodig **Volledige leerdata exporteren**.
3. Bewaar een extra kopie alleen wanneer een expliciete vergelijking of audit dat vereist.
4. Geef iedere kopie een eigen datum in de bestandsnaam; overschrijf oudere exports niet.

## Inhoud en indeling

- `training_eligible: true`: het examen bevat ten minste één afgeronde inhoudelijke stap.
- `holdout_candidate: true`: er is nog geen inhoudelijke stap afgerond. Gebruik deze examens niet voor het ontwikkelen of afstellen van detectieregels; ze zijn bedoeld als onafhankelijke validatiekandidaten.
- Bronbestanden worden gekoppeld via de bestandsnaam en SHA-256-hash. De PDF's zelf worden niet in dit JSON-bestand gekopieerd.
- Lokale database-ID's en bestandspaden worden niet geëxporteerd.

Deze repository is openbaar. De volledige export kan examenmetadata en geëxtraheerde vraag- en antwoordinhoud bevatten. Voeg geen leerlinggegevens, persoonsgegevens, lokale databases of geheimen toe.
