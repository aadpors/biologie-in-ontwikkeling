export const EXAM_PDF_D1 = Object.freeze({
  databaseId: "4d1108f7-213c-460b-b3df-01692ae14f22",
  sourceBranch: "data/examenverwerker-sync",
  requiredRegion: "EEUR",
  maxPagesPerQuestion: 3,
  maxPageTextChars: 6500
});

const API_BASE = "https://api.cloudflare.com/client/v4";
const STOPWORDS = new Set([
  "een", "het", "van", "voor", "door", "naar", "met", "bij", "over", "wat",
  "welk", "welke", "wordt", "zijn", "heeft", "deze", "dit", "daar", "dan",
  "the", "and", "for", "from", "with", "that", "this", "which", "what"
]);

function fail(code, message) {
  const error = new Error(message);
  error.code = code;
  throw error;
}

function safeInteger(value) {
  const number = Number(value);
  return Number.isSafeInteger(number) ? number : null;
}

function cleanTerms(value) {
  return [...new Set(
    (String(value || "").match(/[\p{L}\p{N}]{3,}/gu) || [])
      .map(term => term.toLocaleLowerCase("nl-NL"))
      .filter(term => !STOPWORDS.has(term))
  )].slice(0, 12);
}

export function buildExamPdfFtsExpression({ queries = [] } = {}) {
  const terms = cleanTerms(queries.join(" "));
  return terms.map(term => '"' + term.replace(/"/g, '""') + '"').join(" OR ");
}

async function queryD1({
  token,
  accountId,
  databaseId = EXAM_PDF_D1.databaseId,
  sql,
  params = [],
  fetchImpl = globalThis.fetch
}) {
  if (typeof token !== "string" || !token.trim()) {
    fail("EXAM_D1_READ_TOKEN_MISSING", "De afzonderlijke D1-leestoegang voor examen-PDF's is niet geconfigureerd.");
  }
  if (!/^[a-f0-9]{32}$/i.test(accountId || "")) {
    fail("EXAM_D1_ACCOUNT_ID_INVALID", "Het Cloudflare-account-ID is ongeldig.");
  }
  if (!/^[a-f0-9-]{36}$/i.test(databaseId || "")) {
    fail("EXAM_D1_DATABASE_ID_INVALID", "Het D1-database-ID voor examen-PDF's is ongeldig.");
  }
  if (typeof fetchImpl !== "function") {
    fail("EXAM_D1_FETCH_UNAVAILABLE", "De D1-verbinding voor examen-PDF's is niet beschikbaar.");
  }

  const url = API_BASE + "/accounts/" + accountId + "/d1/database/" + databaseId + "/query";
  let response;
  try {
    response = await fetchImpl(url, {
      method: "POST",
      signal: AbortSignal.timeout(30_000),
      headers: {
        Authorization: "Bearer " + token,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ sql, params: params.map(String) })
    });
  } catch {
    const error = new Error("De examen-PDF-opslag in D1 is tijdelijk niet bereikbaar.");
    error.code = "EXAM_D1_READ_NETWORK_FAILURE";
    error.transient = true;
    throw error;
  }

  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      fail("EXAM_D1_READ_PERMISSION_DENIED", "De afzonderlijke D1-leesautorisatie voor examen-PDF's ontbreekt of is ongeldig.");
    }
    if (response.status === 429 || response.status >= 500) {
      const error = new Error("De examen-PDF-opslag in D1 is tijdelijk niet beschikbaar.");
      error.code = "EXAM_D1_READ_TEMPORARY_FAILURE";
      error.transient = true;
      error.status = response.status;
      throw error;
    }
    fail("EXAM_D1_READ_HTTP_ERROR", "D1 heeft de leesaanvraag voor examen-PDF's geweigerd (HTTP " + response.status + ").");
  }

  let payload;
  try {
    payload = await response.json();
  } catch {
    fail("EXAM_D1_READ_INVALID_RESPONSE", "D1 gaf geen geldige JSON-response terug.");
  }
  const item = payload?.result?.[0];
  if (payload?.success !== true || item?.success === false || !Array.isArray(item?.results)) {
    fail("EXAM_D1_READ_QUERY_FAILED", "D1 kon de zoekopdracht in de examen-PDF's niet uitvoeren.");
  }
  if (item?.meta?.served_by_region !== EXAM_PDF_D1.requiredRegion) {
    fail("EXAM_D1_READ_REGION_MISMATCH", "De examenbronpagina's zijn niet aantoonbaar in de ingestelde EU-regio gelezen.");
  }
  return item.results;
}

/**
 * Retrieve a small, exam-bound set of page texts from the original question
 * paper PDFs. The query returns no correction-model documents and never
 * searches outside the specified level, year and period.
 */
export async function searchExamPdfPages({
  token,
  accountId,
  databaseId,
  level,
  year,
  period,
  sourceCommit,
  queries = [],
  limit = EXAM_PDF_D1.maxPagesPerQuestion,
  fetchImpl = globalThis.fetch
} = {}) {
  if (!["havo", "vwo"].includes(level) ||
      !Number.isInteger(year) || year < 2010 || year > 2100 ||
      !Number.isInteger(period) || period < 1 || period > 3) {
    fail("EXAM_D1_EXAM_KEY_INVALID", "Het niveau, examenjaar of tijdvak voor de PDF-zoekopdracht is ongeldig.");
  }
  if (!/^[a-f0-9]{40}$/i.test(sourceCommit || "")) {
    fail("EXAM_D1_SOURCE_COMMIT_INVALID", "De exacte gepubliceerde broncommit voor de examen-PDF ontbreekt.");
  }
  if (!Number.isInteger(limit) || limit < 1 || limit > EXAM_PDF_D1.maxPagesPerQuestion) {
    fail("EXAM_D1_SEARCH_LIMIT_INVALID", "Het aantal examen-PDF-pagina's valt buiten de veilige limiet.");
  }

  const expression = buildExamPdfFtsExpression({ queries });
  if (!expression) return [];

  const sql = \`
    SELECT
      d.exam_key,
      d.filename,
      d.source_url,
      d.source_commit,
      d.source_pdf_sha256,
      p.page_number,
      p.page_text,
      bm25(exam_pages_fts) AS rank
    FROM exam_pages_fts
    JOIN exam_pages p ON p.id = exam_pages_fts.rowid
    JOIN exam_documents d ON d.exam_key = p.exam_key
    WHERE exam_pages_fts MATCH ?
      AND d.level = ?
      AND d.exam_year = ?
      AND d.period = ?
      AND d.source_commit = ?
      AND d.extraction_status IN ('ready', 'ready_with_low_text')
    ORDER BY rank ASC, p.page_number ASC
    LIMIT ?
  \`;
  const rows = await queryD1({
    token,
    accountId,
    databaseId,
    sql,
    params: [expression, level, year, period, sourceCommit, limit],
    fetchImpl
  });

  return rows.map(row => {
    const pageNumber = safeInteger(row.page_number);
    const pageText = typeof row.page_text === "string"
      ? row.page_text.slice(0, EXAM_PDF_D1.maxPageTextChars)
      : "";
    if (!pageNumber || !pageText.trim() || typeof row.source_url !== "string" ||
        !row.source_url.startsWith("https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/")) {
      return null;
    }
    return {
      examKey: String(row.exam_key || ""),
      filename: String(row.filename || ""),
      sourceUrl: row.source_url,
      sourceCommit: String(row.source_commit || ""),
      sourcePdfSha256: String(row.source_pdf_sha256 || ""),
      pageNumber,
      pageText,
      rank: Number(row.rank)
    };
  }).filter(Boolean);
}

/** Convert the question and its shared context into a bounded search string. */
export function collectExamPdfSearchText(question, context) {
  const parts = [];
  const visit = (value, depth = 0) => {
    if (depth > 5 || parts.join(" ").length >= 12_000) return;
    if (typeof value === "string") {
      const text = value.replace(/\s+/g, " ").trim();
      if (text) parts.push(text.slice(0, 3000));
    } else if (Array.isArray(value)) {
      for (const item of value.slice(0, 30)) visit(item, depth + 1);
    } else if (value && typeof value === "object") {
      for (const [key, item] of Object.entries(value)) {
        if (/^(url|image|dataUrl|base64|src|href)$/i.test(key)) continue;
        visit(item, depth + 1);
      }
    }
  };
  visit(question);
  visit(context);
  return parts.join("\n").slice(0, 12_000);
}

export function examPdfSourceSummary(pages) {
  return (Array.isArray(pages) ? pages : []).map(page => ({
    filename: page.filename,
    pageNumber: page.pageNumber,
    sourceCommit: page.sourceCommit,
    sourcePdfSha256: page.sourcePdfSha256,
    pageText: page.pageText
  }));
}
