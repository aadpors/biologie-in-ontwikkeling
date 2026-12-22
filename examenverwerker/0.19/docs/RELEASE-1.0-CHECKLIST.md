# Examenverwerker 1.0 — vrijgavechecklist

Deze checklist voorkomt dat een geslaagde code-test wordt verward met een bewezen veilige gegevensmigratie. Examenverwerker 0.19.39 is als portable releasecandidate naar `main` gemerged en heeft een geslaagde Windows-start- en pakketcontrole. Dat is nadrukkelijk nog geen 1.0-vrijgave: de openstaande praktijktests voor gegevensherstel en synchronisatie blijven vereist.

## Patchrelease 1.0.1 — gegevenssynchronisatie

- De vaste synchronisatiebranch is `data/examenverwerker-sync`.
- Oude lokale configuraties en remote checkpoints migreren met behoud van hashes, database en Windows Credential Manager-token.
- De app-updater blijft uitsluitend programmabestanden vanaf `main` ophalen; synchronisatie naar `main` blijft geblokkeerd.
- De beheerpagina biedt alleen een geslaagde `examenverwerker-1.0.1-portable`-build van de actuele `main`-commit aan.

## Gebouwd en in code getest

- [x] Consistente SQLite-momentopname via de SQLite-back-up-API; het actieve databasebestand wordt nooit rechtstreeks geüpload.
- [x] Portable databaseschema met stabiele examensleutels en hernummerde lokale rij-ID's.
- [x] Controle en verwijdering van absolute lokale paden en tijdelijke browser-/base64-previewdata uit de remote databasekopie.
- [x] Overdracht van alle imports, inclusief onafgeronde imports, met bijbehorende bronbestanden en fragmenten.
- [x] Opsplitsing van grote bestanden in gehashte chunks; manifest-chunks zijn leidend boven oude directe blobs.
- [x] Manifest wordt als laatste uploadbatch gepubliceerd; tussentijdse checkpoints behouden de laatst volledig bevestigde databasebasis.
- [x] Automatisch hervatten na tijdelijke netwerkfouten en na herstart.
- [x] Herstel op een tweede computer, met lokale back-up vóór vervanging en controles op database-, manifest- en bestandsconflicten.
- [x] Herstel ook wanneer GitHub pas ná de eerste appstart wordt ingesteld: een lege Store wordt als nieuwe computer herkend; een database met lokale records zonder basis blijft geblokkeerd.
- [x] Een tijdelijke netwerk- of rate-limitfout tijdens de eerste herstelcontrole wordt automatisch opnieuw geprobeerd; upload blijft geblokkeerd totdat herstel slaagt.
- [x] Bescherming tegen een lege tweede computer wanneer GitHub alleen nog een legacy-bestandsback-up zonder database bevat.
- [x] Handmatige analyseactie met geaggregeerde verschillen tussen automatische voorstellen en docentbeslissingen; geen automatische detectorwijzigingen.
- [x] Vijf lokale rollbacksets en expliciete PowerShell-acties voor rollback en hervatten.
- [x] Historische audits en blauwdrukken gearchiveerd; ongebruikte lege leerdata-placeholders verwijderd.
- [x] Geautomatiseerde tests voor portable database, ID-hernummering, previewsanering, lege tweede computer, herstel van PDF/workflowbewijs/feedback, offline retry, pending uploads, manifestvolgorde, chunkherstel en rollback.
- [x] Python-, JavaScript- en echte-examendiagnostiek geslaagd in CI: 332 Python-tests (workflowrun #892, commit `b0dec41`).
- [x] Windows-starttest en schoon portable pakket 0.19.39 geslaagd in workflowrun [#49171737703](https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/49171737703); pakketinhoud gecontroleerd op afwezigheid van database, examendata en persoonlijke tokens.
- [x] Releasecandidate 0.19.39 gemerged naar `main` via PR #53; BioScope-examenoefendataset opnieuw opgebouwd en browsermatig gecontroleerd (691 vragen, 97 contextgroepen, 346 contextfragmenten, 36 bron-PDF's).

## Nog nodig voor 1.0

- [ ] Eerste volledige SQLite-momentopname vanaf de bestaande Windows-installatie succesvol naar GitHub publiceren.
- [ ] Op een tweede, schone Windows-installatie de bibliotheek, metadata, onafgeronde imports, voortgang, correcties en fragmentbestanden volledig herstellen.
- [ ] Op de tweede installatie een workflowstap afronden en bevestigen dat die terugkomt op de eerste installatie.
- [ ] Een gecontroleerd conflict tussen twee verschillende lokale wijzigingen veroorzaken en aantonen dat beide versies behouden blijven en niets stilzwijgend wordt overschreven.
- [ ] De PowerShell-rollback en het hervatten van updates daadwerkelijk op Windows uitvoeren.
- [ ] De inhoud van een handmatig analysepakket doorlopen en de voorgestelde verbeterpunten beoordelen.
- [ ] Een volledige inventaris van eventuele resterende oude Claude-/fragmentgenerators afronden. Alleen aantoonbaar ongebruikte code verwijderen; examenbestanden en actuele fragmenten behouden.
- [ ] Schone tweede Windows-installatie daadwerkelijk starten vanuit het downloadpakket, volledige remote herstel controleren en een wijziging in beide richtingen synchroniseren.
- [x] Release notes, eerste-installatie-instructies en scheiding tussen updatebranch (`main`) en synchronisatiebranch (`data/examenverwerker-sync`) bijgewerkt voor 0.19.39.
- [ ] Definitieve 1.0-release notes, tag en vrijgave pas maken nadat de resterende gegevens- en conflictproeven zijn geslaagd.

## Vrijgavebeleid

- Ontwikkeling blijft op `data/examenverwerker-sync`.
- Geen merge naar `main` en geen definitieve `v1.0.0)-tag voordat alle verplichte praktijktests groen zijn.
- De gebruiker beoordeelt de releasecandidate voordat de merge wordt uitgevoerd.
