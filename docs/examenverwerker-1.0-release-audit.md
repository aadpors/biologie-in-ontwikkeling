# Examenverwerker 1.0 — branch- en releaseaudit

Bijgewerkt: 21 december 2026  
Status: audit gestart; nog geen release of opschoning uitgevoerd.

## Huidige feitelijke stand

- Repository default branch: `main`.
- De Examenverwerker in `main` rapporteert versie **0.21.9**.
- Actuele ontwikkel-/releasebranch: `bouw/examenverwerker-0.21-erratum-score`; de handover meldt versie **0.21.29** en de geslaagde CI-/Windows-portablebuild op codecommit `9b1040b7cc4f1a56217fbbb3d42455f54788bf17`.
- PR [#80](https://github.com/aadpors/biologie-in-ontwikkeling/pull/80) naar `main` is open, niet gemerged en momenteel niet mergeable. De branchvergelijking meldt 53 commits vooruit en 32 achter op `main`. Dit is dus geen simpele fast-forward of veilige directe merge; er moet eerst een gecontroleerde integratie op actuele `main` plaatsvinden.
- De actuele 0.21.29-releasebranch bevat onder meer het herstel van de originele vraag-voor-vraag-UI van stap 16 (PR #116 samengevoegd op de branch) en de GitHub blob/chunk-uploadfix.
- De versie-map heet nog `examenverwerker/0.19`, terwijl de applicatie 0.21.x is. Dit is een legacy-layout en hoeft niet als onderdeel van 1.0 gehaast te worden hernoemd; eerst stabiele werking en één betrouwbare versiebron.

## Branches en PR's: voorlopig beschermen

### Blijvende functionele branches
- `main`: productie-/integratiebasis en programmaupdatebron.
- `examen-data`: examendata-/bronbranch; niet verwijderen of naar `main` mergen.
- `bouw/examenverwerker-0.19-voorzichtig`: in de handover vastgelegde Examenverwerker-data-syncbranch. Deze blijft gescheiden van programmatuur en moet expliciet worden gecontroleerd voordat branchbeheer wordt aangepast.
- Eventuele andere data-/publicatiebranches worden pas na inhoudelijke identificatie geclassificeerd.

### Huidige Examenverwerker-releasebranch
- `bouw/examenverwerker-0.21-erratum-score`: bewaren als herstelpunt tot de 1.0-release volledig geïntegreerd, getest, gepackaged en gepubliceerd is.
- PR #80: niet direct mergen. Eerst de inhoud gecontroleerd overzetten/integreren op een verse branch vanaf actuele `main`, conflicten oplossen en alle checks opnieuw uitvoeren.

### Oude/parallelle Examenverwerkerbranches
De branchzoekactie toont onder meer oude 0.17/0.18/0.19/0.20 bouwbranches, 0.21 feature-/fixbranches, `restore/examenverwerker-0.21.28-stap16-eindcontrole-ui`, `release/examenverwerker-0.19.39` en meerdere `backup/before-...` branches. Een deel is waarschijnlijk superseded, maar verwijderen gebeurt pas nadat per branch is gecontroleerd:
1. of de commits in de huidige 0.21.29 of actuele `main` zitten;
2. of de branch nog open PR's of unieke functionaliteit heeft;
3. of een blijvende tag of archive-ref als herstelpunt is aangemaakt;
4. of het geen data-/synchronisatie-/publicatiebranch is.

## Open PR's: niet automatisch sluiten of mergen

- **#80** — Examenverwerker 0.21.11 / huidige releasebranch; open, 53 commits, 33 bestanden, 0.21.29 handover vermeldt actuele code. Eerst integratie-audit.
- **#70, #71, #61, #60** — oudere Examenverwerker 0.20/0.19.48/0.19.49 trajecten. Waarschijnlijk historisch/superseded, maar eerst commit-/diff-overlap en unieke fixes vergelijken met de huidige release. Daarna kunnen deze PR's met duidelijke reden worden gesloten.
- **#99, #87** — BioScope-oefenmodulefiltering/contextkoppeling en antwoordmodel-snippetweergave. Niet als Examenverwerker-branches behandelen; inhoudelijke scope en tests apart bewaken.
- **#64** — beheerderswachtwoordherstel. Apart houden; geen automatische merge in de 1.0-release.
- **#115** — AI-examencoach, draft, aparte feature en veiligheids-/integratietests nog open. Niet in 1.0 opnemen zonder aparte expliciete scope- en security-review.

## Voorgestelde gecontroleerde route naar 1.0.0

1. Branch- en PR-inventaris afronden met commit-/diff-vergelijking, inclusief alle paginering. Geen branches verwijderen.
2. Huidige 0.21.29-code, teststatus, Windows-artifact en relevante handover als bevroren releasecandidate vastleggen; SHA en artifact verifiëren.
3. Een schone integratiebranch vanaf actuele `main` maken. Alleen de bedoelde Examenverwerker-code en vereiste builder-/beheer-/workflowwijzigingen gecontroleerd overzetten. Geen willekeurige BioScope-featurebranches meenemen.
4. Integreren van stap-16-herstel, 6 MiB blob/chunk-syncfix, eerdere vraagtype-/context-/CV-/fragmentfixes en de versie-/downloadkoppelingen. Oude data-layout blijft compatibel.
5. Versiebron ophogen naar **1.0.0** en README, changelog, beheerpagina/downloadlink, workflow, handover en artifactnaam synchroniseren. Versienummer blijft uit één gezaghebbende bron komen.
6. Volledige tests op actuele integratiebranch: Python-suite, JavaScript, echte examenregressies, stitched boundaries, website-/datasetvalidatie, browserproeven, Windows schone start, update, sync/herstel, portable pakket en ZIP-/SHA-controle.
7. Geen echte data-branch of lokale database gebruiken als CI-testfixture; testdata isoleren. Synchronisatie herstellen op een gecontroleerde kopie en verifiëren dat oudere manifests/blobs compatibel blijven.
8. PR naar `main` met volledige release-informatie; pas na geslaagde CI en review mergen.
9. GitHub Release **Examenverwerker 1.0.0** maken met gecontroleerd portable ZIP, checksum, release notes en rollback-instructies.
10. Pas daarna oude branches en PR's opruimen: unieke commitinhoud bewaren via tags of archive refs; sync/data branches, `main`, releasecandidate en relevante herstelpunten beschermen.

## Veiligheidsgrenzen

- Geen branch verwijderen of force-push uitvoeren tijdens de audit.
- Geen data-/syncbranch mergen naar `main`.
- Geen productiecode, live oefenmodule, examendataset, lokale SQLite-database of handmatige examencorrecties wijzigen zonder aparte expliciete scope.
- Geen 1.0 label gebruiken vóór actuele-main-integratie en volledige CI-/Windows-/synccontrole.
- Een geslaagde oude CI-run geldt niet automatisch als bewijs voor de nieuwe geïntegreerde 1.0-code.
- Bij conflicten eerst analyseren en gericht oplossen; nooit de actuele `main`-functionaliteit blind overschrijven met de oude releasebranch.

## Auditresultaat

Deze auditdocumentatie is vastgelegd op branch `release/examenverwerker-1.0-audit`. De repository, `main`, live publicatie, examendata en bestaande branches zijn tijdens deze eerste auditfase niet gewijzigd of verwijderd.
