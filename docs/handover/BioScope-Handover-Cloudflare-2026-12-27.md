# BioScope — handover Cloudflare AI en examenbron-koppelingen
**Bijgewerkt:** 27 december 2026  
**Repository:** `aadpors/biologie-in-ontwikkeling`  
**Doel:** overdracht voor de volgende werksessie; dit document is leidend voor de volgorde, status en harde randvoorwaarden.

## 1. Verplichte werkvolgorde

De Cloudflare-verwerking heeft drie inhoudelijke hoofdfasen. Deze volgorde mag niet worden omgedraaid:

1. **Syllabus koppelen en beoordelen**
   - Werk alle examenvragen systematisch af.
   - Koppel per vraag aan alle relevante onderdelen van het huidige examenprogramma én het programma vanaf 2029; meerdere relevante koppelingen per vraag zijn toegestaan.
   - Houd havo en vwo gescheiden waar de inhoud of formulering verschilt.
   - Gebruik `control_required` voor onzekerheden; markeer niets als inhoudelijk gecontroleerd zonder de vereiste broncontrole.
   - De syllabusverwerking mag doorgaan terwijl de BiNaS-import wordt voorbereid of uitgevoerd.

2. **BiNaS 7e editie volledig privé inlezen en indexeren**
   - Gebruik de volledige PDF van de BiNaS 7e editie.
   - Verwerk alle **318 pagina's**: pagina-afbeeldingen, OCR/navigatietekst, indexering en integriteitscontrole.
   - Opslag uitsluitend in de private Cloudflare D1-opslag in regio **EEUR**. De PDF, OCR-tekst, scans, afbeeldingen en tabelinhoud mogen niet in GitHub, de publieke website, publieke URL's of leerlingbundels terechtkomen.
   - Controleer volledigheid, OCR-dekking, beeldchunks, bronfingerprint, paginatal en SHA-256.
   - De BiNaS-beoordelingslane blijft gesloten totdat de volledige private bronimport en preflight aantoonbaar geslaagd zijn.

3. **Examenvragen aan BiNaS koppelen**
   - Pas starten nadat fase 2 volledig en aantoonbaar is afgerond.
   - Zoek per vraag in de private OCR-index naar kandidaatpagina's; gebruik examenvraag/contextafbeeldingen als bron voor korte zoektermen.
   - Laat de relevante private pagina's intern inspecteren.
   - Een koppeling mag pas `reference_verified` worden als primaire beoordelaar en onafhankelijke verifier overeenstemmen over exacte tabel-ID's, paginanummers en neutrale componentbeschrijvingen.
   - `no_binas_needed` mag uitsluitend na daadwerkelijke inspectie van de relevante private bronpagina's. Alleen een zoekindexhit of het ontbreken van een hit is geen bewijs.
   - Onvolledige dekking, ontbrekende pagina's of onvoldoende bewijs blijven `control_required`.

**Vrijgavevoorwaarde:** leerlinggerichte AI-hulp blijft uitgeschakeld totdat alle drie de inhoudelijke fasen zijn afgerond en gecontroleerd. Geen leerlingtoegang, hints of nieuwe leerlingfunctionaliteit activeren als tussenstap.

## 2. Privacy, kosten en uitvoeringsregels

- Geen betaald Cloudflare-plan, betaalde infrastructuur, nieuwe betaalde diensten of onverwachte kosten. Workers Free blijft het uitgangspunt.
- Cloudflare's eigen limiet van **10.000 neurons per UTC-dag** is leidend. Geen interne limiet die geldige verwerking onnodig blokkeert, maar ook geen quota-omzeiling, kunstmatige requests of agressieve retries.
- Bij een expliciete Cloudflare-daglimietfout: verwerking pauzeren tot de volgende UTC-dag en daarna automatisch hervatten.
- Schattingen in de usage-ledger zijn auditinformatie; ze zijn geen bevestiging van werkelijk Cloudflare-verbruik.
- BiNaS-pagina's, scans, OCR-tekst en tabelinhoud nooit publiceren, loggen of opslaan in leerlinggerichte bundels. Leerlingen krijgen later uitsluitend toegestane, tekstuele aanwijzingen; geen scans, afbeeldingen, tabelreproducties of bronbestanden.
- Geen persoonsgegevens van leerlingen verwerken.
- Fouten in authenticatie, rechten of ontbrekende configuratie zijn geen quota-resetgevallen; fail-closed en handmatige/configuratiecontrole.

## 3. Status op 27 december 2026

### Cloudflare dagelijkse quota-afhandeling
- PR **#199** is gemerged: `559045c5a48bad841406d45c68f16097b3cc9e94`.
  - Interne neuronreservering blokkeert de runner niet meer; schattingen blijven auditinformatie.
  - Expliciete Cloudflare Free-daglimietfouten leiden tot tijdelijke pauze tot de volgende UTC-dag.
  - Batchgrootte verhoogd naar 16; periodieke hervatting elke twee uur; geen retries na een expliciete limietfout op dezelfde dag.
- PR **#200** is gemerged: `c0e775aa2bf3780dcd4e2177d7c6b9d5aa1769fa`.
  - Repareert ook de reeds opgeslagen oude permanente blokkade in de usage-ledger.
  - Regressietests controleren migratie naar tijdelijke daglimietpauze en herstel bij UTC-dagwisseling.
- De runner is na merge uitgevoerd en heeft de oude blokkade herkend en gemigreerd.
- Laatst geverifieerde status: `modelAccessBlocked: false`, `quotaBlockedUntil: 2026-12-28T00:00:00.000Z`.
- De betreffende run heeft **0 vragen inhoudelijk beoordeeld** en stopte met `cloudflare_quota_cooldown`. Er is dus geen nieuwe syllabus- of BiNaS-koppeling door die run bevestigd.
- De ledger bevat 8 historische modelaanroepen en circa 1.162 geschatte neurons. Dit is historische schatting, geen actuele Cloudflare-verbruiksmeter.
- Automatische controle/hervatting loopt via de workflow; controleer de daadwerkelijke volgende run en modelresultaten voordat voortgang wordt gemeld.

### BiNaS-integratie
- Open PR **#192**: https://github.com/aadpors/biologie-in-ontwikkeling/pull/192
- Branch: `feature/private-binas-review-integration`
- Head: `ff5e07730879f0e4536efe03904eba00bc6b75a6`
- PR is verouderd en heeft mergeconflicten met huidige `main`; **niet blind mergen**.
- PR-beschrijving is bijgewerkt: de verouderde interne limiet van 7.000 neurons is verwijderd; Cloudflare Free-daglimiet is leidend.
- Bestanden die zowel in `main` als de PR-branch afwijken:
  - `scripts/private-binas-d1.mjs`
  - `scripts/build-binas-reference-index.mjs`
  - `scripts/run-cloudflare-content-review.mjs`
  - `scripts/apply-cloudflare-content-review.mjs`
  - `scripts/create-review-batch.mjs`
  - `scripts/cloudflare-content-review-utils.mjs`
  - `.github/workflows/cloudflare-ai-content-review.yml`
- `scripts/import-private-binas.py` is op beide branches identiek.
- De nieuwe quota-afhandeling uit PR #199/#200 moet behouden blijven bij het opnieuw integreren van PR #192. Controleer expliciet dat geen oude 7.000-neuronblokkade of permanente quota-blokkade terugkomt.
- BiNaS-import van alle 318 pagina's is nog niet uitgevoerd. Een eerdere beperkte test met twee pagina's was geslaagd; dat is geen volledige import.
- Voor private D1-toegang is een afzonderlijk GitHub Actions-secret `CLOUDFLARE_D1_READ_TOKEN` nodig met uitsluitend D1 Read-rechten. Verifieer beschikbaarheid/configuratie zonder secrets te tonen.
- D1-database-ID in de huidige code: `c959e405-2fe2-4a93-b3c4-a4881b3ff4ed`; vereiste regio `EEUR`.

### Syllabusstatus
- Eerdere statusregistratie: 1.189 examenvragen in de syllabusbron-/reviewadministratie.
- Een historische reviewrun selecteerde 13 vragen, maar beoordeelde er 0 door de oude modeltoegangsblokkade.
- Geen nieuwe inhoudelijke voortgang claimen zonder de actuele statusbestanden en workflowresultaten te controleren.

## 4. Eerstvolgende werkzaamheden

1. Controleer de actuele workflowruns op `main`; bevestig of de eerstvolgende run na de UTC-daggrens werkelijk modelinference uitvoert en vragen verwerkt.
2. Controleer na iedere run de aantallen geselecteerd, beoordeeld, geverifieerd, `control_required` en de gewijzigde vraagstatussen. Maak onderscheid tussen geschatte neurons en werkelijk door Cloudflare gerapporteerd verbruik.
3. Reconcileer PR #192 zorgvuldig met de actuele `main`:
   - begin vanuit de huidige `main`;
   - integreer de private D1-paginaverificatie en BiNaS-reviewlogica;
   - behoud alle wijzigingen uit PR #199 en #200;
   - verwijder de oude interne 7.000-neuronbudgetblokkade;
   - houd de BiNaS-lane fail-closed zolang de volledige 318-pagina-import en EEUR-preflight niet aantoonbaar zijn afgerond;
   - behoud syllabusverwerking als onafhankelijke lane.
4. Laat de relevante tests en volledige CI slagen voordat de bijgewerkte PR wordt gemerged.
5. Voer pas daarna de volledige private BiNaS-import uit, hervatbaar en met controle op alle 318 pagina's, OCR-dekking, beeldchunks en integriteit.
6. Start pas na succesvolle import/preflight de inhoudelijke BiNaS-koppeling per examenvraag.
7. Houd leerling-AI uitgeschakeld totdat syllabus én BiNaS-import én BiNaS-koppelingen volledig zijn afgerond en gecontroleerd.

## 5. Rapportage-afspraken

Rapporteer per fase afzonderlijk:
- wat aantoonbaar is uitgevoerd;
- hoeveel vragen/pagina's daadwerkelijk zijn verwerkt;
- welke statussen zijn veranderd;
- welke bron- en integriteitscontroles zijn geslaagd;
- welke blokkades nog bestaan;
- of er daadwerkelijk Cloudflare-modelaanroepen zijn gedaan.

Gebruik nooit “klaar”, “verwerkt” of “gekoppeld” voor werk dat alleen is voorbereid, ingepland, geselecteerd of door CI gevalideerd. Een geslaagde workflow zonder inhoudelijke modelresultaten is geen inhoudelijke voortgang.
