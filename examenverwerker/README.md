# Examenverwerker 1.0.1

De actuele Examenverwerker staat volledig onder `examenverwerker/0.19/`. Dit is de geïntegreerde 1.0.1-release; de oude, losse applicatie op deze maproot is niet langer een startpunt.

## Windows

Gebruik de actuele releasebestanden:

- `examenverwerker/0.19/start.bat`
- `examenverwerker/0.19/start.ps1`

De release-README en changelog staan in dezelfde map:

- `examenverwerker/0.19/README.md`
- `examenverwerker/0.19/CHANGELOG.md`

## Gegevens en synchronisatie

Programmabestanden worden vanaf `main` bijgewerkt. Examenbestanden, lokale databases, checkpoints en overige gebruikersgegevens blijven gescheiden van de code en worden uitsluitend gesynchroniseerd via de branch `data/examenverwerker-sync`, in `examenverwerker/0.19/synced-data/`.

Wijzig of verwijder die gegevensmap of gegevensbranch niet als onderdeel van code-opruiming.

## CI en releases

De actieve portable build en tests staan in `.github/workflows/examenverwerker-019.yml`. De BioScope-publicatie- en examendatavalidatie gebruiken de bron uit `examenverwerker/0.19/synced-data/`.

Curriculumrubricering en AI-bronbeoordeling vinden buiten de lokale Examenverwerker plaats, via de afzonderlijke BioScope-workflows.

De historische release-aantekeningen van de eerdere maprootversie zijn behouden in `CHANGELOG.md`; de Git-geschiedenis blijft de volledige bronhistorie bewaren.
