# Examenverwerker 1.0 — branch- en releaseaudit

Bijgewerkt: 21 december 2026  
Status: 0.21.30 getest en branchopschoning afgerond; 1.0.0-integratie op aparte branch in uitvoering. `main` en live publicatie zijn nog niet gewijzigd.

## Huidige feitelijke stand

- Repository default branch: `main`.
- De Examenverwerker in `main` rapporteert versie **0.21.9**.
- Actuele ontwikkel-/releasebranch: `bouw/examenverwerker-0.21-erratum-score`; de applicatieversie is **0.21.30**. CI, 628 Python-tests, stitched-boundary-audit, JavaScript-controle, echte-vwo-diagnose en Windows-portablebuild zijn geslaagd op mergecommit `565520b0fd7ea6c0d10e6c15c1f4dc1b08a80fbc`.
- PR [#80](https://github.com/aadpors/biologie-in-ontwikkeling/pull/80) naar `main` blijft open, niet gemerged en niet mergeable. De actuele vergelijking meldde 56 commits vooruit en 32 achter op `main`. Die PR wordt daarom niet blind gemerged; de relevante wijzigingen worden gericht overgezet op de schone integratiebranch.
- De actuele 0.21.30-releasebranch bevat het herstel van de originele vraag-voor-vraag-UI van stap 16 (PR #116) en de correctie voor chunking van de grote leerdataset (PR #117).
- De versie-map heet nog `examenverwerker/0.19`, terwijl de applicatie 0.21.x is. Dit is een legacy-layout en hoeft niet als onderdeel van 1.0 gehaast te worden hernoemd; eerst stabiele werking en één betrouwbare versiebron.

## Branches en PR's: voorlopig beschermen

### Blijvende functionele branches
- `main`: productie-/integratiebasis en programmaupdatebron.
- `examen-data`: examendata-/bronbranch; niet verwijderen of naar `main` mergen.
- `data/examenverwerker-sync`: in de handover vastgelegde Examenverwerker-data-syncbranch. Deze blijft gescheiden van programmatuur en moet expliciet worden gecontroleerd voordat branchbeheer wordt aangepast.
- Eventuele andere data-/publicatiebranches worden pas na inhoudelijke identificatie geclassificeerd.

### Huidige Examenverwerker-releasebranch
- `bouw/examenverwerker-0.21-erratum-score`: bewaren als herstelpunt tot de 1.0-release volledig geïntegreerd, getest, gepackaged en gepubliceerd is.
- PR #80: niet direct mergen. Eerst de inhoud gecontroleerd overzetten/integreren op een verse branch vanaf actuele `main`, conflicten oplossen en alle checks opnieuw uitvoeren.

### Oude/parallelle Examenverwerkerbranches
De oorspronkelijke branchinventaris bevatte 37 Examenverwerker-gerelateerde branches. Daarvan zijn 32 oude ontwikkelbranches na exacte archivering en verificatie verwijderd. De vijf resterende branches zijn de datasyncbranch, actieve 0.21-codebranch, open PR #61 en twee 1.0-voorbereidingsbranches. De 37 bestaande `backup/*`-branches zijn behouden.
1. of de commits in de huidige 0.21.29 of actuele `main` zitten;
2. of de branch nog open PR's of unieke functionaliteit heeft;
3. of een blijvende tag of archive-ref als herstelpunt is aangemaakt;
4. of het geen data-/synchronisatie-/publicatiebranch is.

## Open PR's: niet automatisch sluiten of mergen

- **#80** — Examenverwerker 0.21.11 / huidige releasebranch; open, 53 commits, 33 bestanden, 0.21.29 handover vermeldt actuele code. Eerst integratie-audit.
- **#60, #70, #71** — als achterhaald gesloten met toelichting; hun branches zijn gearchiveerd en verwijderd. **#61** blijft open omdat die PR ook toets-, oefenmodule- en Supabase-wijzigingen bevat en niet uitsluitend Examenverwerker-code betreft.
- **#99, #87** — BioScope-oefenmodulefiltering/contextkoppeling en antwoordmodel-snippetweergave. Niet als Examenverwerker-branches behandelen; inhoudelijke scope en tests apart bewaken.
- **#64** — beheerderswachtwoordherstel. Apart houden; geen automatische merge in de 1.0-release.
- **#115** — AI-examencoach, draft, aparte feature en veiligheids-/integratietests nog open. Niet in 1.0 opnemen zonder aparte expliciete scope- en security-review.

## Gecontroleerde route naar 1.0.0 — actuele voortgang

1. De branch- en PR-inventaris is afgerond. 32 oude ontwikkelbranches zijn geannoteerd gearchiveerd en daarna verwijderd; 32 tags bewaren de exacte branchheads. De cleanup-run is succesvol en er is een machineleesbaar auditrapport opgeslagen.
2. De geteste 0.21.30-releasecandidate is vastgelegd. Op mergecommit `565520b0fd7ea6c0d10e6c15c1f4dc1b08a80fbc` slaagden 628 Python-tests, JavaScript-controles, stitched-boundary-audit, echte-vwo-diagnose, Windows-start-/updatetest en portable pakketvalidatie.
3. De schone branch `release/examenverwerker-1.0.0-integration` is vanaf `main` gestart. De code, tests, documentatie en diagnostiek van 0.21.30 zijn daar selectief overgezet; `main`, examendata en de syncbranch zijn niet samengevoegd of gewijzigd.
4. Drie overlappende paden zijn afzonderlijk verzoend in plaats van blind overschreven: de beheerpagina behoudt de nieuwere BioScope-inhoud en richt de download op `main`/1.0.0; de oefendatabouwer behoudt de nieuwere main- en dual-programma-logica en gebruikt daarnaast expliciete contextgroep-ID's met legacy fallback; de admin-browserregressietest volgt de 1.0.0-download.
5. De automatische updater en de bootstrap-URL's in `start.bat` en `start.ps1` zijn op `main` gericht. De gegevenssynchronisatie blijft uitsluitend op `data/examenverwerker-sync`.
6. De applicatieversie, README en changelog staan op 1.0.0 op de integratiebranch. Een 1.0.0-label op deze branch is nog geen publieke release.
7. De volledige integratie-CI moet nog slagen: Python-regressies, JavaScript/contextgroepregressies, site-/datasetvalidatie, browserproeven, Windows-start/update, portable ZIP en synchronisatie-/herstelcontrole.
8. Daarna volgt één PR van de integratiebranch naar `main`. Pas na groene checks en review wordt die gemerged; de daaropvolgende main-build moet de 1.0.0-portable artifact en checksum bevestigen.
9. Pas na die main-build wordt de GitHub Release **Examenverwerker 1.0.0** gepubliceerd met portable ZIP, checksum, release notes en rollback-instructies.

## Veiligheidsgrenzen

- De eenmalige, expliciete opschoningsactie van 32 oude branches is afgerond na archivering en SHA-verificatie. Geen verdere branchverwijdering of force-push; de sync-, data-, backup-, actieve 0.21- en 1.0-branches blijven beschermd.
- Geen data-/syncbranch mergen naar `main`.
- Geen productiecode, live oefenmodule, examendataset, lokale SQLite-database of handmatige examencorrecties wijzigen zonder aparte expliciete scope.
- De codeversie 1.0.0 staat alleen op de integratiebranch. Er wordt nog geen publieke 1.0-release of downloadbron actief gemaakt vóór volledige CI-/Windows-/synccontrole.
- Een geslaagde oude CI-run geldt niet automatisch als bewijs voor de nieuwe geïntegreerde 1.0-code.
- Bij conflicten eerst analyseren en gericht oplossen; nooit de actuele `main`-functionaliteit blind overschrijven met de oude releasebranch.

## Auditresultaat

Deze auditdocumentatie wordt meegenomen naar `release/examenverwerker-1.0.0-integration`. `main`, live publicatie, examendata en de vaste datasynchronisatiebranch zijn niet gewijzigd. De afzonderlijke branchopschoning betrof uitsluitend 32 gearchiveerde oude ontwikkelbranches; alle 37 backupbranches zijn behouden.


## Update 21 december 2026 — synchronisatieherstel en branchopruiming

### 0.21.30 — werkelijke oorzaak van HTTP 422 opgelost

- De concrete uploadfout betrof `learning/examenverwerker-leerdataset.json` (44.303.900 bytes). De 0.21.29-chunkfix gold al voor examendocumenten, analysebestanden en de SQLite-snapshot, maar deze ene export werd rechtstreeks aan de uploadlijst toegevoegd en omzeilde de chunkhelper.
- Versie **0.21.30** stuurt de leerdataset nu via `_store_snapshot_file`. De manifestatie bevat de chunkpaden, oorspronkelijke bestandsgrootte en SHA-256; bestaande herstelcode voegt de delen byte-identiek samen.
- Een preflightcontrole in `_commit_batch` blokkeert voortaan iedere te grote ongesplitste blob vóór een GitHub-netwerkverzoek.
- PR [#117](https://github.com/aadpors/biologie-in-ontwikkeling/pull/117) is na geslaagde regressie-, Python-, JavaScript-, stitched-boundary- en echte-vwo-diagnosecontroles samengevoegd in de vaste 0.21-branch.
- Mergecommit: `565520b0fd7ea6c0d10e6c15c1f4dc1b08a80fbc`. Push-build [#50841285679](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50841285679) is volledig geslaagd, inclusief Windows-startcontrole en portable build. Artifact `examenverwerker-0.21.30-portable`: ID `17455034367`, 451.728 bytes, SHA-256 `0da2fa80e3b9ca5e743ccbd8ecb955acd0ad7eb2e1bc48aaf7fb5a8e0d09462b`.
- Er is geen remote data, lokaal databasebestand, examencorrectie of review gewijzigd door de codefix.

### Gecontroleerde branchinventaris

De branchzoekactie vond **37 branches met een naam die op de Examenverwerker slaat**. Daarbij zijn ook de twee nieuwe 1.0-voorbereidingsbranches en de fixbranch van PR #117 meegeteld.

**Blijvend beschermen:**
- `main`: productie-/integratiebasis.
- `data/examenverwerker-sync`: vaste gegevenssynchronisatiebranch. Nooit verwijderen of als code-PR naar `main` mergen.
- `bouw/examenverwerker-0.21-erratum-score`: actieve 0.21-code-/releasebranch tot de 1.0-integratie is vrijgegeven.
- `refactor/examenverwerker-0.19.49-option-labels`: head van open PR #61. Deze PR bevat naast Examenverwerker-code ook oefenmodule-, toets- en Supabase-wijzigingen en moet afzonderlijk worden beoordeeld.
- `release/examenverwerker-1.0-audit` en `release/examenverwerker-1.0.0-integration`: actieve voorbereidingsbranches.
- `examen-data`: afzonderlijke datasetbranch.
- Alle `backup/*` herstelbranches: blijven voorlopig behouden.

**Oude ontwikkelbranches die op 21 december 2026 zijn gearchiveerd en verwijderd:**
`bouw/examenverwerker-0.17-afmaken`, `bouw/examenverwerker-0.18-fragmentreview`, `bouw/examenverwerker-0.18-integratie`, `bouw/examenverwerker-0.18-zelflerend`, `bouw/examenverwerker-0.20-clean-main`, `bouw/examenverwerker-0.20-gesloten-labels-only`, `bouw/examenverwerker-0.21.3-contextgroepen-fragmentreview`, `bouw/examenverwerker-0.21.5-ai-rubricering`, `bouw/examenverwerker-0.21.14-bibliotheekfilters-contextbereik`, `bouw/examenverwerker-0.21.17-diagnostiek`, `bouw/examenverwerker-0.21.18-context-links`, `bouw/examenverwerker-0.21.19-context-metadata`, `bouw/examenverwerker-fundament`, `bouw/pr-examenverwerker-0.21.2`, `feature/examenverwerker-errata`, `fix/beheer-download-examenverwerker-0.21.17`, `fix/examenverwerker-0.19.47-fragmentafbeeldingen`, `fix/examenverwerker-0.19.48-stijgen-dalen`, `fix/examenverwerker-0.19.49-vraagtypes-contextvolgorde`, `fix/examenverwerker-0.21.15-stage-inspect-noop-save`, `fix/examenverwerker-0.21.16-cv-start-prerequisite`, `fix/examenverwerker-0.21.20-gesloten-nummerbereik`, `fix/examenverwerker-0.21.21-automatic-checks-context-title`, `fix/examenverwerker-0.21.21-verwijder-antwoordreview`, `fix/examenverwerker-0.21.23-contextgroepen-vraaggrenzen`, `fix/examenverwerker-0.21.24-legacy-contextgroep-publicatie`, `fix/examenverwerker-0.21.25-final-review-response`, `fix/examenverwerker-0.21.26-fragmentgrenzen`, `fix/examenverwerker-0.21.30-learning-dataset-chunks`, `fix/examenverwerker-vaste-github-verbinding`, `release/examenverwerker-0.19.39` en `restore/examenverwerker-0.21.28-stap16-eindcontrole-ui`.

These branches correspond mostly to merged PRs (#53, #55, #59, #68, #75, #79, #86, #90, #92, #94, #97, #100, #102, #105, #108, #111–#117) or abandoned historical 0.17/0.18/0.20 efforts. PRs #60, #70 and #71 are now closed with an explanatory note; the current 0.21 implementation remains the active code line. PR #61 is intentionally retained.

### Opruimveiligheid

- Before a branch reference is removed, create a permanent archive tag pointing at its exact current commit.
- Verify that the branch head has not moved since the archive tag was created.
- Delete only the explicit allowlist above; no wildcard deletion.
- Do not touch the sync/data branches, active 0.21 release, open PR #61, current main, 1.0 preparation branches or `backup/*`.
- Deleting a branch reference does not remove its commits from tags or merged history. The archive tags retain exact recovery points.
- De eenmalige GitHub Actions cleanup-workflow is na succesvolle uitvoering verwijderd. Run [#50842370520](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50842370520) en audit-artifact `17454708721` bewaren het volledige uitvoeringsbewijs; 32 tags bewaren de exacte branchheads.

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
  1. `data/examenverwerker-sync` — blijvende gegevenssynchronisatiebranch; nooit mergen naar `main`.
  2. `bouw/examenverwerker-0.21-erratum-score` — actieve code-/releasebranch voor 0.21.30, totdat 1.0 veilig is geïntegreerd.
  3. `refactor/examenverwerker-0.19.49-option-labels` — behouden vanwege open, gemengde PR #61.
  4. `release/examenverwerker-1.0-audit` — auditdocumentatie en besluitregistratie.
  5. `release/examenverwerker-1.0.0-integration` — toekomstige schone integratiebasis.
- `main`, `examen-data`, de vijf hierboven genoemde refs, de 37 bestaande `backup/*` herstelbranches en alle niet-Examenverwerker BioScope-featurebranches zijn ongemoeid gelaten.
- Oude PR's #60, #70 en #71 zijn expliciet als ingehaald gesloten. PR #80 blijft open en is niet rechtstreeks gemerged; hij is nog diverged ten opzichte van actuele `main`. PR #61 en de afzonderlijke BioScope-PR's #64, #87, #99 en #115 blijven buiten deze opschoning.
- De eenmalige cleanup-workflow is na succesvolle uitvoering verwijderd uit de actieve auditbranch. Het workflowbestand en de volledige uitvoering blijven via de Git-geschiedenis en run [#50842370520](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/50842370520) controleerbaar.

**Wat nog niet is gebeurd:** de geïntegreerde branch is nog niet door de volledige 1.0-CI, Windows-/browser-/sitevalidatie en sync-/hersteltests gekomen; er is nog geen PR naar `main` gemerged en geen publieke 1.0.0-release gepubliceerd. De actieve 0.21.30-branch en `main` blijven ongewijzigd.


## Eindstatus 22 december 2026 — Examenverwerker 1.0.0 geïntegreerd

- PR [#137](https://github.com/aadpors/biologie-in-ontwikkeling/pull/137) is op 22 december 2026 met squash-merge samengevoegd naar `main`.
- Mergecommit: `f5f5d67967806fb01542b00ed018c0c12f53ffb2`. De applicatie rapporteert op `main` nu `__version__ = "1.0.0"`.
- De Examenverwerker-kernmodules zijn functioneel overgenomen uit de gevalideerde 0.21.30-codebasis. PDF-analyse, fragmentselectie, vraagtypeherkenning, correctievoorschriften, contexten, lokale opslag en gegevenssynchronisatie zijn inhoudelijk gelijk; versie-, bootstrap-/updater- en test-/integratiebestanden zijn aangepast.
- De code-updater gebruikt standaard `main`; examendata blijft gescheiden en synchroniseert uitsluitend naar `data/examenverwerker-sync`.
- Op dezelfde PR-head zijn alle Examenverwerker-, Windows-, website-, homepage-, beheer-, leerlingaccount-, examenoefenmodule- en AI-reviewbrowsercontroles geslaagd. De publicatiepreview bouwde alle 28 gepubliceerde examens opnieuw en doorliep de volledige vraag-/contextbrowserproef. De PR-publicatiestap zelf is terecht niet naar `main` geschreven.
- De push-build op de geïntegreerde branch is geslaagd: Windows-smoketest, schone portable packagecontrole en artifact-upload. Artifact `examenverwerker-1.0.0-portable`, ID `17569374085`, 453.406 bytes, SHA-256 `e25a76b76e16a153253e766ddea88aeb06b9fb10762a0389b826e5a668794b1b`.
- Na de merge zijn de normale `main`-workflows gestart. De publicatieworkflow bouwt bij gewijzigde publicatiefingerprint ook AI-examenbronbundelreviewkandidaten en kan `ai-exam-bundles/` samen met dataset en snippets naar `main` publiceren. De bundelbestanden en reviewlijsten zijn in deze Examenverwerker-PR niet handmatig aangepast. Main-run `51139236845` is nog in uitvoering; controleer de uiteindelijke file changes/artifacts voordat wordt geconcludeerd dat de AI-bronbundelinhoud ongewijzigd is.
- De vaste gegevenssynchronisatiebranch `data/examenverwerker-sync` is niet gewijzigd door de 1.0-merge.
- Er is nog geen afzonderlijke GitHub Release/tag aangemaakt. Het portable ZIP is voorlopig beschikbaar als Actions-artifact via run [#51114428656](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51114428656). De definitieve main-build moet worden gecontroleerd voordat de beheerpagina als definitief downloadpunt wordt beschouwd.


### Naverificatie main-publicatie — 22 december 2026

- De main-publicatieworkflow [#51139236845](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51139236845) is volledig geslaagd: datasetbouw, rubriceringscontrole, correctiemodellen, AI-bundelreviewkandidaten, websitevalidatie en browserproef over alle gepubliceerde examenvragen/contextgroepen.
- De workflow heeft commit `972fda0368bf11a38e56146e49d15c31c680e2ad` gemaakt met uitsluitend `exam-data/bioscope-examenoefenen.json`. Er zijn geen bestanden uit `ai-exam-bundles/`, de review-ID-lijst of model-evaluatiecases gewijzigd. AI-bundelreviewkandidaten zijn als tijdelijk Actions-artifact aangemaakt; niet als bronbundelbestanden naar main gepubliceerd.
- De publicatiecommit is gebaseerd op main inclusief de aparte toetsomgeving-commit `6a5ae1d4152a91d863170478a3eb4d0b1ab543f6`; die toetswijziging bleef intact.
- De beheerpagina vergelijkt `run.head_sha` met de actuele main-head. Daarom wordt na deze documentatiecommit een nieuwe Examenverwerker 1.0-run op de exacte actuele main-head gestart, zodat het definitieve portable artifact ook door de beheerpagina kan worden gevonden.


### Definitieve main-packagecontrole — 22 december 2026

- Examenverwerker-workflow [#51140608580](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/51140608580) op main-commit `461f4c48a2eb41600f393b30b25e0cf313a309a2`: **completed / success**.
- Python-regressies, fragmentaudit, JavaScript-check, echte VWO-diagnose, Windows-bootstrap-/startsmoketest en portable packagevalidatie zijn allemaal geslaagd.
- Main-artifact `examenverwerker-1.0.0-portable`, ID `17583330931`, 453.406 bytes, SHA-256 `0cfb94e10163a6c0225a0f5e6d0ddcd326a407427de52d37126333070242f3af`. Het artifact verloopt op 21 januari 2027.
- Op dat moment wees `main` exact naar de geteste commit. Deze documentatie-update veroorzaakt nog een laatste package-run op de nieuwe docs-only head, zodat de beheerpagina's strikte head-SHA-controle ook na het bijwerken van deze audit blijft voldoen.
- De main-publicatieworkflow heeft uitsluitend `exam-data/bioscope-examenoefenen.json` gewijzigd; geen bestand in `ai-exam-bundles/`, geen review-ID-lijst en geen model-evaluatiecase is door deze Examenverwerker-release gewijzigd.

## Update 22 december 2026 — naamwijziging gegevenssynchronisatie

- De vaste gegevensbranch heet voortaan `data/examenverwerker-sync`; de naam is niet langer gekoppeld aan applicatieversie 0.19.
- De nieuwe branch is aangemaakt vanaf exact dezelfde commit als de oude gegevensbranch: `af572c753057da60c3102a87dc7cceb444f14e02`. De GitHub-vergelijking bevestigde `identical`, 0 commits verschil en geen bestandsverschillen.
- Alle actieve codeverwijzingen zijn aangepast: Examenverwerker-synchronisatie, lokale configuratiemigratie, regressietests, Examenverwerker-CI, de automatische publicatieworkflow en de standaardbron van de dataset-builder.
- Oude lokale configuraties worden bij het laden omgezet naar de nieuwe branch. Het bestaande synchronisatiecheckpoint wordt mee omgezet; hashes, tokens in Windows Credential Manager en lokale SQLite-gegevens blijven behouden. Een configuratie die naar `main` wijst, wordt nadrukkelijk niet automatisch geaccepteerd.
- De bestaande archiefbranch `archief/examenverwerker-sync-2026-12-21` blijft onaangeroerd. PR #144, die de gegevens naar `main` wilde verplaatsen, is op 22 december gesloten zonder merge; de migratiebranch is behouden als referentie.
- De oude branchref blijft tijdelijk bestaan als terugvalpunt. Verwijder deze pas nadat **alle bestaande installaties** zijn bijgewerkt naar 1.0.1 en op iedere installatie zowel herstel als een synchronisatieronde naar `data/examenverwerker-sync` succesvol zijn gecontroleerd. De huidige GitHub-koppeling biedt geen branch-rename-/delete-actie; verwijdering van de oude branchref moet daarna in GitHub handmatig gebeuren. De afzonderlijke archiefbranch blijft behouden.
- De inhoud van `ai-exam-bundles/` en de gepubliceerde examendataset is niet door deze hernoeming aangepast.

## Patchrelease 1.0.1 — synchronisatiebranch en beheer-download

- De applicatieversie is verhoogd van 1.0.0 naar 1.0.1 zodat de automatische updater een herkenbare patchversie kan aanbieden aan bestaande installaties.
- De beheerpagina controleert nu de branchhead en workflowruns op `main` en zoekt naar artifact `examenverwerker-1.0.1-portable`. De eerdere API-verwijzingen naar de 0.21-ontwikkelbranch zijn verwijderd.
- De admin-browserregressietest verwacht de nieuwe 1.0.1-build en controleert nog steeds dat uitsluitend een geslaagde build op de exacte actuele `main`-head wordt aangeboden.
- De nieuwe release brengt de actieve code en workflows voor de gegevenssynchronisatie onder op `data/examenverwerker-sync`; oude lokale configuraties migreren naar die branch met behoud van checkpoint- en databasehashes.
- De inhoud van `exam-data/bioscope-examenoefenen.json` wordt door de publicatieworkflow opnieuw opgebouwd wanneer de provenance-branch verandert. De gepubliceerde examenvragen blijven inhoudelijk gelijk.
- Er is geen wijziging aangebracht aan `ai-exam-bundles/`; kandidaatbundels uit PR-validatie zijn tijdelijke workflow-artifacts en geen bronbundelwijziging.
