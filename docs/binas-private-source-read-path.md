# Private BiNaS D1 read path

## Doel en scheiding

De volledige BiNaS 7e editie blijft uitsluitend beschikbaar in de private EU D1-opslag. Alleen de interne GitHub Actions-reviewrunner kan die opslag lezen. De leerling-Worker en de openbare oefenmodule hebben geen D1-binding, D1-token of URL naar BiNaS.

De interne beoordelingsketen:
1. Het eerste model leest de hash-gecontroleerde examenbeelden, gedeelde context en officiële beoordeling en maakt maximaal acht specifieke biologische zoektermen.
2. De runner zoekt met die termen in de private OCR-index. OCR-tekst blijft in D1 en wordt niet naar het model, GitHub-artifacts of logs gekopieerd.
3. Alleen relevante kandidaatpagina's worden als JPEG uit D1 gereconstrueerd en gecontroleerd op EU-regio, bron-PDF-fingerprint, JPEG-signatuur, bytegrootte en SHA-256.
4. De eerste inhoudelijke beoordelaar en de onafhankelijke verifier bekijken de gecontroleerde privépagina-afbeeldingen samen met de examenbron.
5. Alleen tabel-ID's, paginanummers, hashes en korte neutrale beschrijvingen van relevante onderdelen worden opgeslagen. Geen pagina-afbeeldingen, OCR-tekst, tabelwaarden, formules of letterlijke tabelinhoud.

De nieuwe BiNaS-beoordelingsstap produceert geen leerlinghints, vaste hints of leerlinguitleg. Eerder bestaande hintgegevens blijven ongewijzigd.

## Beveiligingsgrenzen

- De originele PDF blijft lokaal op de importcomputer.
- Pagina-afbeeldingen en OCR-zoektekst staan in de private D1-database.
- FTS-zoekopdrachten leveren alleen paginanummers en relevantiescores op.
- De page loader controleert de bronfingerprint, het verwachte paginanummer, de JPEG-signatuur, de exacte bytegrootte en SHA-256.
- Alleen gecontroleerde afbeeldingsbytes worden tijdelijk in het geheugen van de interne runner aan Workers AI aangeboden.
- Private afbeeldingsdata-URL's komen niet in reviewresultaten, logs, GitHub-artifacts, het reviewledger of de repository.
- De D1-leestoken is afzonderlijk van de Workers AI-token en heeft uitsluitend Account / D1 / Read-rechten.
- Er is geen R2-bucket, publieke bron-URL, leerling-API of leerlingtoegang nodig.

## Database en tokens

Database: `bioscope-binas-private`

Database-ID: `c959e405-2fe2-4a93-b3c4-a4881b3ff4ed`

Cloudflare-account: `20cf25e5c37e0461fcaaa454abe928f6`

Regio: `EEUR`, zonder read replication. Verwacht bronbereik: 318 pagina's.

De lokale import vraagt een Account / D1 / Edit-token. GitHub Actions gebruikt een aparte repository-secret `CLOUDFLARE_D1_READ_TOKEN` met uitsluitend Account / D1 / Read-rechten. Deel geen van beide tokens in chat of broncode.

## Fail-closed preflight

De runner start geen BiNaS-beoordeling voordat de D1-preflight bevestigt:
- alle pagina's 1–318 zijn aanwezig;
- één consistente SHA-256-fingerprint voor de bron-PDF;
- iedere pagina heeft complete afbeeldingschunks;
- iedere pagina-afbeelding is groter dan nul en maximaal 1 MB;
- ten minste 80% van de pagina's is doorzoekbaar via de OCR-index;
- iedere leesquery wordt door Cloudflare als EEUR geleverd.

Een ontbrekende token, onvolledige import, onvoldoende OCR-dekking of regio-afwijking houdt de BiNaS-lane gesloten. De syllabuslane kan dan wel doorgaan.

## Bewijs en verwerkingsstatus

Een vraag krijgt pas `reference_verified` wanneer beide modellen overeenkomen over de tabel-ID's, de paginanummers waarop die ID's zichtbaar zijn en de relevante onderdelen. Een vraag krijgt pas `no_binas_needed` nadat beide modellen de meegeleverde private pagina's daadwerkelijk hebben bekeken. Geen of onvoldoende zoekresultaten leiden tot `control_required`, niet tot een automatische conclusie dat BiNaS niet nodig is.

Bestaande status `machine_hints_drafted` is een oude kandidaatstatus zonder controle van de originele privépagina. Die status wordt opnieuw ingepland zodra de private bron gereed is. Een nieuwe BiNaS-run wijzigt geen eerder opgeslagen leerlinghinttekst.

## Import

De importprocedure staat in [binas-private-source-import.md](binas-private-source-import.md). De volledige import is nog niet uitgevoerd. De lege database bevat momenteel alleen het schema; totdat alle 318 pagina's zijn geïmporteerd en de preflight groen is, blijft automatische BiNaS-verwerking gepauzeerd.
