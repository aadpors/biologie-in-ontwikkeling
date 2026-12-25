# Private BiNaS 7 bronimport

## Beveiligingsgrenzen

- De PDF blijft lokaal op de computer van de docent.
- De importer rendert en OCR't pagina's lokaal.
- Alleen JPEG-pagina-afbeeldingen, OCR-zoektekst, SHA-256-hashes en paginametadata worden naar de private D1-database in de EU gestuurd.
- Er wordt geen BiNaS-PDF, scan, OCR-tekst of tabelinhoud in GitHub of de openbare oefenmodule geplaatst.
- Er wordt geen R2-bucket aangemaakt of gebruikt.
- De importer bewaart een lokale cache naast de PDF. Voeg deze cache niet toe aan Git of een openbare synchronisatiemap.
- De importer heeft een Cloudflare API-token met uitsluitend Account D1 Edit nodig. Het token wordt alleen tijdens het importeren gebruikt en niet in bestanden opgeslagen.

## Eenmalige voorbereiding op Windows

1. Installeer Tesseract OCR voor Windows met de taaldata Dutch (nld) en English (eng). De UB Mannheim-distributie is geschikt.
2. Controleer in PowerShell met `tesseract --list-langs` dat zowel `nld` als `eng` worden vermeld.
3. Installeer de Python-pakketten:

```powershell
py -m pip install pymupdf pillow
```

4. Maak in Cloudflare een API-token met uitsluitend **Account / D1 / Edit**. Deel het token niet in chat, GitHub of een bestand.

## Eerst een lokale test

```powershell
py scripts/import-private-binas.py "C:\pad\naar\BiNaS 7e editie.pdf" --max-pages 2 --dry-run
```

De test verwerkt twee pagina's lokaal en verstuurt niets naar Cloudflare. De lokale cache wordt naast de PDF aangemaakt.

## Volledige import

```powershell
py scripts/import-private-binas.py "C:\pad\naar\BiNaS 7e editie.pdf"
```

De importer vraagt interactief om het D1-token. Het token wordt niet opgeslagen. De importer werkt in kleine batches en slaat pagina's met een overeenkomende SHA-256 en complete afbeeldingschunks over. Na een onderbreking kan hetzelfde commando opnieuw worden uitgevoerd.

Optioneel kan een beperkte batch worden uitgevoerd met `--start-page 1 --max-pages 20`. Gebruik `--force` alleen wanneer bestaande pagina's bewust opnieuw moeten worden geïmporteerd.

## Opslagstructuur

- `binas_pages`: paginanummer, OCR-zoektekst, status, SHA-256 en afbeeldingsgrootte.
- `binas_page_image_chunks`: private base64-chunks van de JPEG-pagina's.
- `binas_pages_fts`: full-text index over OCR-tekst voor het vinden van mogelijke pagina's.

OCR-tekst dient uitsluitend om pagina's te vinden. Inhoudelijke BiNaS-koppelingen moeten daarna aan de originele scanpagina worden getoetst. Een OCR-hit of tabelnummer alleen is geen geverifieerde koppeling.

## Status

De D1-database en tabellen zijn aangemaakt in EU-jurisdictie, met read replication uitgeschakeld. De PDF is teruggevonden in de privébibliotheek en lokaal technisch getest op OCR. De volledige 318 pagina's zijn nog niet geïmporteerd; de import vereist de eenmalige D1-tokenhandeling van de beheerder.
