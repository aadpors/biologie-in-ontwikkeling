import { createHash } from "node:crypto";

export const PRIVATE_BINAS_D1 = Object.freeze({
  databaseId: "c959e405-2fe2-4a93-b3c4-a4881b3ff4ed",
  expectedPageCount: 318,
  minimumIndexedPageRatio: 0.8,
  maxPagesPerQuestion: 4,
  maxPageImageBytes: 1_000_000,
  requiredRegion: "EEUR"
});

const API_BASE = "https://api.cloudflare.com/client/v4";

function fail(code, message) {
  const error = new Error(message);
  error.code = code;
  throw error;
}

function safeInteger(value) {
  const number = Number(value);
  return Number.isSafeInteger(number) ? number : null;
}

function sha256(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

async function queryD1({ token, accountId, databaseId = PRIVATE_BINAS_D1.databaseId, sql, params = [], fetchImpl = globalThis.fetch }) {
  if (typeof token !== "string" || !token.trim()) fail("D1_READ_TOKEN_MISSING", "De afzonderlijke D1-leestoegang is niet geconfigureerd.");
  if (!/^[a-f0-9]{32}$/i.test(accountId || "")) fail("D1_ACCOUNT_ID_INVALID", "Het Cloudflare-account-ID is ongeldig.");
  if (!/^[a-f0-9-]{36}$/i.test(databaseId || "")) fail("D1_DATABASE_ID_INVALID", "Het private BiNaS-database-ID is ongeldig.");
  if (typeof fetchImpl !== "function") fail("D1_FETCH_UNAVAILABLE", "De D1-verbinding is niet beschikbaar.");
  const url = API_BASE + "/accounts/" + accountId + "/d1/database/" + databaseId + "/query";
  let response;
  try {
    response = await fetchImpl(url, {
      method: "POST",
      signal: AbortSignal.timeout(30_000),
      headers: {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ sql, params })
    });
  } catch {
    const error = new Error("De private BiNaS-opslag is tijdelijk niet bereikbaar.");
    error.code = "D1_READ_NETWORK_FAILURE";
    error.transient = true;
    throw error;
  }
  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      fail("D1_READ_PERMISSION_DENIED", "De D1-leesautorisatie ontbreekt of is ongeldig.");
    }
    if (response.status === 429 || response.status >= 500) {
      const error = new Error("De private BiNaS-opslag is tijdelijk niet beschikbaar.");
      error.code = "D1_READ_TEMPORARY_FAILURE";
      error.transient = true;
      error.status = response.status;
      throw error;
    }
    fail("D1_READ_HTTP_ERROR", "De private BiNaS-opslag heeft de leesaanvraag geweigerd (HTTP " + response.status + ").");
  }

  let payload;
  try {
    payload = await response.json();
  } catch {
    fail("D1_READ_INVALID_RESPONSE", "De private BiNaS-opslag gaf geen geldige JSON-response terug.");
  }
  const item = payload?.result?.[0];
  if (payload?.success !== true || item?.success === false || !Array.isArray(item?.results)) {
    fail("D1_READ_QUERY_FAILED", "De private BiNaS-opslag kon de beveiligde leesquery niet uitvoeren.");
  }
  if (item?.meta?.served_by_region !== PRIVATE_BINAS_D1.requiredRegion) {
    fail("D1_READ_REGION_MISMATCH", "De BiNaS-bronpagina's zijn niet aantoonbaar in de ingestelde EU-regio gelezen.");
  }
  return item.results;
}

/**
 * Confirms that the complete source has been imported, page images are present,
 * and enough OCR rows are indexed for retrieval. OCR or image content is never
 * returned from this preflight.
 */
export async function inspectPrivateBinasStore({
  token,
  accountId,
  databaseId,
  fetchImpl = globalThis.fetch,
  expectedPageCount = PRIVATE_BINAS_D1.expectedPageCount,
  minimumIndexedPageRatio = PRIVATE_BINAS_D1.minimumIndexedPageRatio
} = {}) {
  const sql = `
    SELECT
      COUNT(*) AS page_count,
      MIN(page_number) AS min_page,
      MAX(page_number) AS max_page,
      COUNT(DISTINCT source_pdf_sha256) AS source_hash_count,
      MIN(source_pdf_sha256) AS source_pdf_sha256,
      SUM(CASE WHEN length(source_pdf_sha256) = 64 AND length(image_sha256) = 64 AND image_bytes > 0 AND image_bytes <= 1000000 AND chunk_count > 0 THEN 0 ELSE 1 END) AS incomplete_page_count,
      SUM(CASE WHEN ocr_status = 'indexed' THEN 1 ELSE 0 END) AS indexed_page_count,
      SUM(CASE WHEN ocr_status = 'ocr_review_required' THEN 1 ELSE 0 END) AS ocr_review_required_page_count,
      (SELECT COUNT(*) FROM binas_pages_fts) AS searchable_page_count
    FROM (
      SELECT p.page_number, p.source_pdf_sha256, p.image_sha256, p.image_bytes, p.ocr_status,
        COUNT(c.chunk_number) AS chunk_count
      FROM binas_pages p
      LEFT JOIN binas_page_image_chunks c ON c.page_number = p.page_number
      GROUP BY p.page_number, p.source_pdf_sha256, p.image_sha256, p.image_bytes, p.ocr_status
    )
  `;
  const rows = await queryD1({ token, accountId, databaseId, sql, fetchImpl });
  const row = rows[0] || {};
  const pageCount = safeInteger(row.page_count);
  const minPage = safeInteger(row.min_page);
  const maxPage = safeInteger(row.max_page);
  const sourceHashCount = safeInteger(row.source_hash_count);
  const incompletePageCount = safeInteger(row.incomplete_page_count);
  const indexedPageCount = safeInteger(row.indexed_page_count);
  const ocrReviewRequiredPageCount = safeInteger(row.ocr_review_required_page_count);
  const searchablePageCount = safeInteger(row.searchable_page_count);
  const sourcePdfSha256 = typeof row.source_pdf_sha256 === "string" ? row.source_pdf_sha256.toLowerCase() : "";
  const minimumIndexedPages = Math.ceil(expectedPageCount * minimumIndexedPageRatio);
  const errors = [];
  if (pageCount !== expectedPageCount || minPage !== 1 || maxPage !== expectedPageCount) errors.push("source_page_range_incomplete");
  if (sourceHashCount !== 1 || !/^[a-f0-9]{64}$/.test(sourcePdfSha256)) errors.push("source_pdf_fingerprint_missing_or_inconsistent");
  if (incompletePageCount !== 0) errors.push("private_page_images_incomplete");
  if (indexedPageCount === null || indexedPageCount < minimumIndexedPages ||
      searchablePageCount === null || searchablePageCount < minimumIndexedPages) errors.push("ocr_search_index_coverage_below_threshold");
  return {
    ready: errors.length === 0,
    errors,
    pageCount: pageCount ?? 0,
    minPage,
    maxPage,
    indexedPageCount: indexedPageCount ?? 0,
    searchablePageCount: searchablePageCount ?? 0,
    ocrReviewRequiredPageCount: ocrReviewRequiredPageCount ?? 0,
    sourcePdfSha256: errors.includes("source_pdf_fingerprint_missing_or_inconsistent") ? null : sourcePdfSha256,
    region: PRIVATE_BINAS_D1.requiredRegion
  };
}

function queryPhrase(value) {
  const stopwords = new Set(["een", "het", "van", "voor", "door", "naar", "met", "bij", "over", "wat", "welk", "welke", "this", "that", "from", "with", "table", "tabel"]);
  const tokens = (String(value || "").match(/[\p{L}\p{N}]{2,}/gu) || [])
    .map(token => token.toLowerCase())
    .filter(token => !stopwords.has(token));
  const unique = [...new Set(tokens)].slice(0, 5);
  if (!unique.length) return null;
  return unique.length === 1 ? '"' + unique[0] + '"' : "(" + unique.map(token => '"' + token + '"').join(" AND ") + ")";
}

export function buildPrivateBinasFtsExpression({ queries = [], tableIds = [] } = {}) {
  const phrases = [...queries, ...tableIds].map(queryPhrase).filter(Boolean);
  return [...new Set(phrases)].join(" OR ");
}

/**
 * Search OCR only for page IDs and rank values. The OCR text itself never leaves
 * D1 and is not included in logs, review JSON, or model prompts.
 */
export async function searchPrivateBinasPages({
  token,
  accountId,
  databaseId,
  queries = [],
  tableIds = [],
  limit = PRIVATE_BINAS_D1.maxPagesPerQuestion,
  fetchImpl = globalThis.fetch
} = {}) {
  if (!Number.isInteger(limit) || limit < 1 || limit > PRIVATE_BINAS_D1.maxPagesPerQuestion) {
    fail("D1_SEARCH_LIMIT_INVALID", "Het aantal BiNaS-pagina's voor één vraag is buiten de veilige limiet.");
  }
  const expression = buildPrivateBinasFtsExpression({ queries, tableIds });
  if (!expression) return [];
  const sql = `
    SELECT rowid AS page_number, bm25(binas_pages_fts) AS rank
    FROM binas_pages_fts
    WHERE binas_pages_fts MATCH ?
    ORDER BY rank ASC
    LIMIT ?
  `;
  const rows = await queryD1({ token, accountId, databaseId, sql, params: [expression, limit * 4], fetchImpl });
  const byPage = new Map();
  for (const row of rows) {
    const pageNumber = safeInteger(row.page_number);
    const rank = Number(row.rank);
    if (!pageNumber || pageNumber < 1 || pageNumber > PRIVATE_BINAS_D1.expectedPageCount || !Number.isFinite(rank)) continue;
    const previous = byPage.get(pageNumber);
    if (!previous || rank < previous.rank) byPage.set(pageNumber, { pageNumber, rank });
  }
  return [...byPage.values()].sort((a, b) => a.rank - b.rank || a.pageNumber - b.pageNumber).slice(0, limit);
}

/**
 * Reconstructs image pages from chunked D1 storage, then verifies their byte
 * count, SHA-256, JPEG signature and source-PDF fingerprint before returning
 * inline images for private model review.
 */
export async function loadPrivateBinasPageImages({
  token,
  accountId,
  databaseId,
  pageNumbers = [],
  sourcePdfSha256,
  fetchImpl = globalThis.fetch
} = {}) {
  if (!Array.isArray(pageNumbers) || pageNumbers.length < 1 ||
      pageNumbers.length > PRIVATE_BINAS_D1.maxPagesPerQuestion ||
      pageNumbers.some(page => !Number.isInteger(page) || page < 1 || page > PRIVATE_BINAS_D1.expectedPageCount) ||
      new Set(pageNumbers).size !== pageNumbers.length) {
    fail("D1_IMAGE_PAGE_SET_INVALID", "De geselecteerde BiNaS-paginanummers zijn ongeldig.");
  }
  if (!/^[a-f0-9]{64}$/i.test(sourcePdfSha256 || "")) {
    fail("D1_IMAGE_SOURCE_FINGERPRINT_INVALID", "De bronfingerprint van BiNaS ontbreekt.");
  }
  const placeholders = pageNumbers.map(() => "?").join(",");
  const sql = `
    SELECT p.page_number, p.source_pdf_sha256, p.image_sha256, p.image_bytes,
      c.chunk_number, c.chunk_base64
    FROM binas_pages p
    JOIN binas_page_image_chunks c ON c.page_number = p.page_number
    WHERE p.page_number IN (${placeholders})
    ORDER BY p.page_number, c.chunk_number
  `;
  const rows = await queryD1({
    token, accountId, databaseId, sql,
    params: pageNumbers.map(String),
    fetchImpl
  });
  const pages = new Map();
  for (const row of rows) {
    const pageNumber = safeInteger(row.page_number);
    const chunkNumber = safeInteger(row.chunk_number);
    if (!pageNumbers.includes(pageNumber) || chunkNumber === null || chunkNumber < 0 ||
        typeof row.chunk_base64 !== "string" || !row.chunk_base64) {
      fail("D1_IMAGE_CHUNK_INVALID", "Een private BiNaS-pagina heeft een ongeldig afbeeldingsfragment.");
    }
    const page = pages.get(pageNumber) || {
      pageNumber,
      sourcePdfSha256: String(row.source_pdf_sha256 || "").toLowerCase(),
      imageSha256: String(row.image_sha256 || "").toLowerCase(),
      imageBytes: safeInteger(row.image_bytes),
      chunks: []
    };
    if (page.sourcePdfSha256 !== String(row.source_pdf_sha256 || "").toLowerCase() ||
        page.imageSha256 !== String(row.image_sha256 || "").toLowerCase() ||
        page.imageBytes !== safeInteger(row.image_bytes) ||
        page.chunks.some(chunk => chunk.number === chunkNumber)) {
      fail("D1_IMAGE_METADATA_CONFLICT", "De private BiNaS-paginametadata is inconsistent.");
    }
    page.chunks.push({ number: chunkNumber, encoded: row.chunk_base64 });
    pages.set(pageNumber, page);
  }

  if (pages.size !== pageNumbers.length) fail("D1_IMAGE_PAGE_MISSING", "Niet alle geselecteerde BiNaS-pagina's zijn compleet opgeslagen.");
  const output = [];
  for (const pageNumber of pageNumbers) {
    const page = pages.get(pageNumber);
    page.chunks.sort((a, b) => a.number - b.number);
    if (!page.chunks.length || page.chunks.some((chunk, index) => chunk.number !== index)) {
      fail("D1_IMAGE_CHUNK_SEQUENCE_INVALID", "De afbeeldingsfragmenten van een BiNaS-pagina zijn niet aaneengesloten.");
    }
    if (page.sourcePdfSha256 !== sourcePdfSha256.toLowerCase()) {
      fail("D1_IMAGE_SOURCE_MISMATCH", "Een BiNaS-pagina hoort bij een andere PDF-bronversie.");
    }
    if (!/^[a-f0-9]{64}$/.test(page.imageSha256) || !page.imageBytes ||
        page.imageBytes > PRIVATE_BINAS_D1.maxPageImageBytes) {
      fail("D1_IMAGE_METADATA_INVALID", "Een private BiNaS-pagina heeft ongeldige afbeeldingsmetadata.");
    }
    const chunks = page.chunks.map(chunk => {
      if (!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(chunk.encoded)) {
        fail("D1_IMAGE_BASE64_INVALID", "Een private BiNaS-pagina bevat een ongeldig afbeeldingsfragment.");
      }
      const bytes = Buffer.from(chunk.encoded, "base64");
      if (bytes.toString("base64") !== chunk.encoded) {
        fail("D1_IMAGE_BASE64_INVALID", "Een private BiNaS-pagina bevat een ongeldig afbeeldingsfragment.");
      }
      return bytes;
    });
    const bytes = Buffer.concat(chunks);
    if (bytes.length !== page.imageBytes || bytes.length < 3 ||
        bytes[0] !== 0xff || bytes[1] !== 0xd8 || bytes[2] !== 0xff ||
        sha256(bytes) !== page.imageSha256) {
      fail("D1_IMAGE_INTEGRITY_CHECK_FAILED", "Een private BiNaS-pagina kon niet cryptografisch worden geverifieerd.");
    }
    output.push({
      pageNumber,
      sourcePdfSha256: page.sourcePdfSha256,
      sha256: page.imageSha256,
      sizeBytes: bytes.length,
      contentType: "image/jpeg",
      dataUrl: "data:image/jpeg;base64," + bytes.toString("base64")
    });
  }
  return output;
}
