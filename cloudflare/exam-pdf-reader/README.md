# BioScope D1 exam PDF reader

This is a separate, internal read path for the original **question paper PDFs** in
the published BioScope exam dataset. It uses the exact immutable source commit
recorded in \`exam-data/bioscope-examenoefenen.json\`, whose source branch is
\`data/examenverwerker-sync\`.

## Scope and separation

- Imports only the 28 published \`opgaven\` PDFs (havo and vwo, 2021–2026).
- Does not import correction schemes, correction supplements, or answer PDFs.
- Does not copy the PDF binaries into D1, GitHub Pages, or the AI prompt.
- Stores extracted per-page text, per-page text hashes, original PDF SHA-256,
  page number, and source commit in the dedicated \`bioscope-exam-reader\` D1 database.
- Leaves the private \`bioscope-binas-private\` database and its separate access path unchanged.
- The reader is used by the internal content-review runner. It is not a student-facing API and does not enable student AI.

The PDF bytes remain in the pinned GitHub source snapshot. The import job verifies
the source commit, document path, chunk hashes (where applicable), complete PDF
hash and byte count before extracting text. PyMuPDF reads the PDF text layer;
Tesseract OCR is used only when a page has insufficient text and the Dutch and
English language packs are available. Pages with little readable text remain
marked in the document status.

## D1 database

- Name: \`bioscope-exam-reader\`
- Database ID: \`4d1108f7-213c-460b-b3df-01692ae14f22\`
- Jurisdiction: EU; primary region: EEUR; read replication disabled.
- Migration: \`migrations/0001_init.sql\`

Tables:
- \`exam_documents\`: one record per published exam and source PDF.
- \`exam_pages\`: one record per PDF page, with extracted text and hashes.
- \`exam_pages_fts\`: FTS5 index with insert/update/delete triggers.

The D1 database is separate from BiNaS by design. Keep the Cloudflare account on
Workers Free. D1 has free-tier daily limits; an exhausted limit stops queries
rather than triggering a paid overage. Do not upgrade the account for this reader.

## Import

The manual workflow is \`.github/workflows/import-exam-pdfs-d1.yml\`.

1. Add a GitHub Actions repository secret named
   \`CLOUDFLARE_D1_EXAM_WRITE_TOKEN\`. Give this token only the Cloudflare
   Account / D1 / Write permission for the account containing this database.
2. Run **Import published exam PDFs into D1 reader** from GitHub Actions.
3. First use the default **dry_run = true**. This verifies the exact source
   commit, reconstructs the chunked PDFs, and extracts page text without writing to D1.
4. After the dry run succeeds, run again with **dry_run = false** and limit 0.
5. The importer is resumable and skips a document only when its source PDF hash,
   page count, imported page count, and ready status all match.

The write token is used only by the import workflow. Do not put it in a repository
file, a PDF, or this conversation.

## Read access and AI review

The internal reader is \`scripts/exam-pdf-d1.mjs\`. Its
\`searchExamPdfPages()\` function requires:
- \`CLOUDFLARE_D1_EXAM_READ_TOKEN\`: a separate Account / D1 / Read token;
- \`CLOUDFLARE_ACCOUNT_ID\`: the Cloudflare account ID;
- exact level, year, and period selectors.

The reader retrieves the page numbers linked to the shared context fragments
from D1 first, uses that page text to enrich its search terms, then returns up to
two shared-context pages plus the most relevant question page (three pages
maximum per question), up to 6,500 characters per page. It rejects data not
served in EEUR and requires every requested context page to exist in the exact
source-commit snapshot. The AI review runner passes those pages to both the
primary model and the independent reviewer as untrusted source evidence. The review stops before model inference if
\`BIOSCOPE_EXAM_D1_REQUIRED=true\` and the read token or page evidence is missing.

When the importer has completed and the separate read token is stored as the
GitHub Actions secret \`CLOUDFLARE_D1_EXAM_READ_TOKEN\`, the internal AI review
workflow can use the exam PDF text. The existing Workers AI token is not reused
for D1 access and its permissions are not broadened.

No model calls are made by the import workflow. It only extracts and indexes text.
