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


## Update 21 december 2026 — synchronisatieherstel en branchopruiming

### 0.21.30 — werkelijke oorzaak van HTTP 422 opgelost

- De concrete uploadfout betrof `learning/examenverwerker-leerdataset.json` (44.303.900 bytes). De 0.21.29-chunkfix gold al voor examendocumenten, analysebestanden en de SQLite-snapshot, maar deze ene export werd rechtstreeks aan de uploadlijst toegevoegd en omzeilde de chunkhelper.
- Versie **0.21.30** stuurt de leerdataset nu via `_store_snapshot_file`. De manifestatie bevat de chunkpaden, oorspronkelijke bestandsgrootte en SHA-256; bestaande herstelcode voegt de delen byte-identiek samen.
- Een preflightcontrole in `_commit_batch` blokkeert voortaan iedere te grote ongesplitste blob vóór een GitHub-netwerkverzoek.
- PR [#117](https://github.com/aadpors/biologie-in-ontwikkeling/pull/117) is na geslaagde regressie-, Python-, JavaScript-, stitched-boundary- en echte-vwo-diagnosecontroles samengevoegd in de vaste 0.21-branch.
- Mergecommit: `565520b0fd7ea6c0d10e6c15c1f4dc1b08a80fbc`. Push-build [#50841285679](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50841285679) moet ook de Windows-startcontrole en portable build afronden voordat 0.21.30 als gebruikersdownload wordt aangewezen.
- Er is geen remote data, lokaal databasebestand, examencorrectie of review gewijzigd door de codefix.

### Gecontroleerde branchinventaris

De branchzoekactie vond **37 branches met een naam die op de Examenverwerker slaat**. Daarbij zijn ook de twee nieuwe 1.0-voorbereidingsbranches en de fixbranch van PR #117 meegeteld.

**Blijvend beschermen:**
- `main`: productie-/integratiebasis.
- `bouw/examenverwerker-0.19-voorzichtig`: vaste gegevenssynchronisatiebranch. Nooit verwijderen of als code-PR naar `main` mergen.
- `bouw/examenverwerker-0.21-erratum-score`: actieve 0.21-code-/releasebranch tot de 1.0-integratie is vrijgegeven.
- `refactor/examenverwerker-0.19.49-option-labels`: head van open PR #61. Deze PR bevat naast Examenverwerker-code ook oefenmodule-, toets- en Supabase-wijzigingen en moet afzonderlijk worden beoordeeld.
- `release/examenverwerker-1.0-audit` en `release/examenverwerker-1.0.0-integration`: actieve voorbereidingsbranches.
- `examen-data`: afzonderlijke datasetbranch.
- Alle `backup/*` herstelbranches: blijven voorlopig behouden.

**Oude ontwikkelbranches die na archivering naar tag kunnen worden verwijderd:**
`bouw/examenverwerker-0.17-afmaken`, `bouw/examenverwerker-0.18-fragmentreview`, `bouw/examenverwerker-0.18-integratie`, `bouw/examenverwerker-0.18-zelflerend`, `bouw/examenverwerker-0.20-clean-main`, `bouw/examenverwerker-0.20-gesloten-labels-only`, `bouw/examenverwerker-0.21.3-contextgroepen-fragmentreview`, `bouw/examenverwerker-0.21.5-ai-rubricering`, `bouw/examenverwerker-0.21.14-bibliotheekfilters-contextbereik`, `bouw/examenverwerker-0.21.17-diagnostiek`, `bouw/examenverwerker-0.21.18-context-links`, `bouw/examenverwerker-0.21.19-context-metadata`, `bouw/examenverwerker-fundament`, `bouw/pr-examenverwerker-0.21.2`, `feature/examenverwerker-errata`, `fix/beheer-download-examenverwerker-0.21.17`, `fix/examenverwerker-0.19.47-fragmentafbeeldingen`, `fix/examenverwerker-0.19.48-stijgen-dalen`, `fix/examenverwerker-0.19.49-vraagtypes-contextvolgorde`, `fix/examenverwerker-0.21.15-stage-inspect-noop-save`, `fix/examenverwerker-0.21.16-cv-start-prerequisite`, `fix/examenverwerker-0.21.20-gesloten-nummerbereik`, `fix/examenverwerker-0.21.21-automatic-checks-context-title`, `fix/examenverwerker-0.21.21-verwijder-antwoordreview`, `fix/examenverwerker-0.21.23-contextgroepen-vraaggrenzen`, `fix/examenverwerker-0.21.24-legacy-contextgroep-publicatie`, `fix/examenverwerker-0.21.25-final-review-response`, `fix/examenverwerker-0.21.26-fragmentgrenzen`, `fix/examenverwerker-0.21.30-learning-dataset-chunks`, `fix/examenverwerker-vaste-github-verbinding`, `release/examenverwerker-0.19.39` en `restore/examenverwerker-0.21.28-stap16-eindcontrole-ui`.

These branches correspond mostly to merged PRs (#53, #55, #59, #68, #75, #79, #86, #90, #92, #94, #97, #100, #102, #105, #108, #111–#117) or abandoned historical 0.17/0.18/0.20 efforts. PRs #60, #70 and #71 are now closed with an explanatory note; the current 0.21 implementation remains the active code line. PR #61 is intentionally retained.

### Opruimveiligheid

- Before a branch reference is removed, create a permanent archive tag pointing at its exact current commit.
- Verify that the branch head has not moved since the archive tag was created.
- Delete only the explicit allowlist above; no wildcard deletion.
- Do not touch the sync/data branches, active 0.21 release, open PR #61, current main, 1.0 preparation branches or `backup/*`.
- Deleting a branch reference does not remove its commits from tags or merged history. The archive tags retain exact recovery points.
- The GitHub connector used for this task exposes create/update branch operations but not the GitHub DELETE-ref operation. The one-time GitHub Actions cleanup workflow is therefore responsible for archiving and deleting the explicitly listed references; its log is the audit record. If the workflow lacks write permission or detects a moved branch, it must stop rather than force-delete.

### PR-status cleanup

- Closed as superseded by current 0.21 code: PR #60 (stijgen/dalen), PR #70 and PR #71 (0.20 closed categories / labels-only MC).
- Merged into active 0.21 branch: PR #117 (large learning dataset chunking).
- Keep open: PR #80 (integration toward main; currently diverged and not safe to merge directly), PR #61 (mixed Examenverwerker/BioScope scope), PR #64/#87/#99 (separate BioScope fixes), PR #115 (draft AI coach, separate security review).


## Eindresultaat branchopschoning — 21 december 2026

- De opruimworkflow [#50842370520](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50842370520) is **completed / success**.
- Exact **32** oude Examenverwerker-branches zijn eerst als annotated Git-tags gearchiveerd en daarna verwijderd. De workflow heeft vóór verwijdering voor elke branch gecontroleerd dat de actuele branch-head nog overeenkwam met de gearchiveerde commit.
- Er zijn **32 archieftags** geverifieerd onder `archive/examenverwerker/2026-12-21/`. De exacte branchnaam is in de tagnaam behouden (slashes vervangen door dubbele streepjes); de tag verwijst naar de oorspronkelijke commit.
- Het machineleesbare auditrapport is als Actions-artifact opgeslagen: `examenverwerker-branch-cleanup-audit`, artifact-ID `17454708721`, SHA-256 `388b7ffff0cd020b13b721f79c832a96a8ab29f807ddf320c0de338cfe99d4ec`. Het rapport bevestigt **32 ARCHIVED** en **32 DELETED**.
- De branches zijn teruggebracht tot precies vijf Examenverwerker-gerelateerde refs:
  1. `bouw/examenverwerker-0.19-voorzichtig` — blijvende gegevenssynchronisatiebranch; nooit mergen naar `main`.
  2. `bouw/examenverwerker-0.21-erratum-score` — actieve code-/releasebranch voor 0.21.30, totdat 1.0 veilig is geïntegreerd.
  3. `refactor/examenverwerker-0.19.49-option-labels` — behouden vanwege open, gemengde PR #61.
  4. `release/examenverwerker-1.0-audit` — auditdocumentatie en besluitregistratie.
  5. `release/examenverwerker-1.0.0-integration` — toekomstige schone integratiebasis.
- `main`, `examen-data`, de vijf hierboven genoemde refs, de 37 bestaande `backup/*` herstelbranches en alle niet-Examenverwerker BioScope-featurebranches zijn ongemoeid gelaten.
- Oude PR's #60, #70 en #71 zijn expliciet als ingehaald gesloten. PR #80 blijft open en is niet rechtstreeks gemerged; hij is nog diverged ten opzichte van actuele `main`. PR #61 en de afzonderlijke BioScope-PR's #64, #87, #99 en #115 blijven buiten deze opschoning.
- De eenmalige cleanup-workflow is na succesvolle uitvoering verwijderd uit de actieve auditbranch. Het workflowbestand en de volledige uitvoering blijven via de Git-geschiedenis en run [#50842370520](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50842370520) controleerbaar.

**Wat nog niet is gebeurd:** de 1.0-code-integratie en de 1.0-release zelf. De 0.21.30-releasebranch en `main` zijn bewust niet samengevoegd of herschreven. De volgende stap blijft een gecontroleerde integratie vanaf actuele `main`, met de 0.21.30-code en alle benodigde BioScope-/beheer-/workflowkoppelingen, gevolgd door volledige CI en Windows-/sync-hersteltests.
