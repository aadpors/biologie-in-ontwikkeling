# Private BiNaS D1 read path

This module reads the private BiNaS page store only from the internal review runner. It is not imported by the learner-facing Cloudflare Worker.

## Security boundary

- The source PDF remains local to the importing computer.
- Page images and OCR text are stored in the private EU D1 database.
- FTS search returns page numbers and relevance scores only; OCR text is never included in the review output or sent to a learner.
- Only reconstructed page images that pass source-PDF fingerprint, byte-count, JPEG-signature and SHA-256 checks can be passed to internal review models.
- The module requires a dedicated D1 read-only API token. It must not reuse or broaden the Workers AI token.
- The image loader returns in-memory data URLs for model requests. It does not write page images or OCR text to the repository, GitHub artifacts, review ledger, or logs.

## Import and read configuration

The private D1 database is `bioscope-binas-private`, database ID `c959e405-2fe2-4a93-b3c4-a4881b3ff4ed`, in Cloudflare's EEUR region. It is expected to contain all 318 scanned PDF pages.

The importer still needs an Account / D1 / Edit token locally. The review workflow will need a separate Account / D1 / Read token stored as the GitHub Actions secret `CLOUDFLARE_D1_READ_TOKEN`. Never paste either token into chat or commit it.

## Validation

The D1 preflight requires:
- pages 1–318, without gaps;
- one consistent SHA-256 fingerprint for the imported source PDF;
- complete page-image chunk storage for every page;
- at least 80% of pages indexed in the OCR full-text search table;
- every read served from EEUR.

Search and image retrieval are intentionally separate. The search operation returns only candidate page numbers. Image retrieval reassembles chunks in memory and verifies the image hash before a caller can use it.
