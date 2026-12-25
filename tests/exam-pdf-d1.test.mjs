import test from "node:test";
import assert from "node:assert/strict";
import {
  EXAM_PDF_D1,
  buildExamPdfFtsExpression,
  collectExamPdfSearchText,
  searchExamPdfPages
} from "../scripts/exam-pdf-d1.mjs";

const ACCOUNT = "20cf25e5c37e0461fcaaa454abe928f6";
const TOKEN = "read-only-test-token";

function response(rows, { region = "EEUR", success = true, status = 200 } = {}) {
  return new Response(JSON.stringify({
    success,
    result: [{
      success,
      results: rows,
      meta: { served_by_region: region, served_by_primary: true }
    }],
    errors: []
  }), { status, headers: { "content-type": "application/json" } });
}

function mockFetch(handler) {
  const calls = [];
  const fetchImpl = async (url, options) => {
    const body = JSON.parse(options.body);
    calls.push({ url, options, body });
    return handler({ url, options, body, calls });
  };
  return { fetchImpl, calls };
}

test("FTS expression sanitizes terms and removes common stopwords", () => {
  const expression = buildExamPdfFtsExpression({
    queries: ["Het hart pompt zuurstofrijk bloed naar de longslagader; DROP TABLE exam_pages"]
  });
  assert.match(expression, /hart/);
  assert.match(expression, /zuurstofrijk/);
  assert.match(expression, /longslagader/);
  assert.doesNotMatch(expression, /[;{}]/);
  assert.match(expression, /^"[^"]+"(?: OR "[^"]+")*$/);
  assert.equal(buildExamPdfFtsExpression({ queries: ["de het van voor"] }), "");
});

test("question and context search text excludes URLs and image payload fields", () => {
  const text = collectExamPdfSearchText(
    { prompt: "Leg uit waarom de cellen meer zuurstof nodig hebben.", image: "base64SECRET", url: "https://example.test" },
    { title: "Sport en inspanning", fragments: [{ text: "De spiercellen gebruiken ATP." }] }
  );
  assert.match(text, /zuurstof/);
  assert.match(text, /spiercellen/);
  assert.doesNotMatch(text, /base64SECRET|https:\/\/example/);
});

test("search is bound to the exact level, year and period and returns only safe page evidence", async () => {
  const url = "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/af572c753057da60c3102a87dc7cceb444f14e02/examenverwerker/0.19/synced-data/exams/04315bb45dd3ca224cf1/sources/HA-1018-a-21-1-o.pdf";
  const mock = mockFetch(({ body }) => {
    assert.match(body.sql, /exam_pages_fts MATCH \?/);
    assert.match(body.sql, /d\.level = \?/);
    assert.match(body.sql, /d\.exam_year = \?/);
    assert.match(body.sql, /d\.period = \?/);
    assert.deepEqual(body.params.slice(1), ["havo", "2021", "1", "af572c753057da60c3102a87dc7cceb444f14e02", String(EXAM_PDF_D1.maxPagesPerQuestion)]);
    return response([{
      exam_key: "04315bb45dd3ca224cf1",
      filename: "HA-1018-a-21-1-o.pdf",
      source_url: url,
      source_commit: "af572c753057da60c3102a87dc7cceb444f14e02",
      source_pdf_sha256: "a".repeat(64),
      page_number: 4,
      page_text: "Een bronpassage over hartslag, bloed en zuurstof.",
      rank: -4.2
    }]);
  });

  const pages = await searchExamPdfPages({
    token: TOKEN,
    accountId: ACCOUNT,
    level: "havo",
    year: 2021,
    period: 1,
    sourceCommit: "af572c753057da60c3102a87dc7cceb444f14e02",
    queries: ["hartslag bloed zuurstof"],
    fetchImpl: mock.fetchImpl
  });
  assert.equal(pages.length, 1);
  assert.equal(pages[0].pageNumber, 4);
  assert.match(pages[0].pageText, /hartslag/);
  assert.equal(pages[0].sourcePdfSha256, "a".repeat(64));
  assert.equal(mock.calls.length, 1);
});

test("shared context page text enriches FTS search and is returned with question evidence", async () => {
  const url = "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/af572c753057da60c3102a87dc7cceb444f14e02/examenverwerker/0.19/synced-data/exams/04315bb45dd3ca224cf1/sources/HA-1018-a-21-1-o.pdf";
  const mock = mockFetch(({ body, calls }) => {
    if (calls.length === 1) {
      assert.match(body.sql, /p\.page_number IN/);
      assert.deepEqual(body.params, [
        "havo", "2021", "1", "af572c753057da60c3102a87dc7cceb444f14e02", "2", "7"
      ]);
      return response([{
        exam_key: "04315bb45dd3ca224cf1",
        filename: "HA-1018-a-21-1-o.pdf",
        source_url: url,
        source_commit: "af572c753057da60c3102a87dc7cceb444f14e02",
        source_pdf_sha256: "c".repeat(64),
        page_number: 2,
        page_text: "De context beschrijft een onderzoek naar hartkleppen en zuurstoftransport."
      }]);
    }
    assert.match(body.sql, /exam_pages_fts MATCH \?/);
    assert.match(body.params[0], /hartslag/);
    assert.match(body.params[0], /hartkleppen/);
    assert.deepEqual(body.params.slice(1), [
      "havo", "2021", "1", "af572c753057da60c3102a87dc7cceb444f14e02", "2"
    ]);
    return response([{
      exam_key: "04315bb45dd3ca224cf1",
      filename: "HA-1018-a-21-1-o.pdf",
      source_url: url,
      source_commit: "af572c753057da60c3102a87dc7cceb444f14e02",
      source_pdf_sha256: "c".repeat(64),
      page_number: 7,
      page_text: "De vraag vraagt naar de hartslag na inspanning.",
      rank: -3.1
    }]);
  });

  const pages = await searchExamPdfPages({
    token: TOKEN,
    accountId: ACCOUNT,
    level: "havo",
    year: 2021,
    period: 1,
    sourceCommit: "af572c753057da60c3102a87dc7cceb444f14e02",
    queries: ["Waarom verandert de hartslag na inspanning?"],
    contextPageNumbers: [2, 2, 7],
    fetchImpl: mock.fetchImpl
  });
  assert.deepEqual(pages.map(page => page.pageNumber), [2, 7]);
  assert.match(pages[0].pageText, /hartkleppen/);
  assert.match(pages[1].pageText, /inspanning/);
  assert.equal(mock.calls.length, 2);
});

test("search fails closed when a linked shared context page is missing from D1", async () => {
  const mock = mockFetch(() => response([]));
  await assert.rejects(
    searchExamPdfPages({
      token: TOKEN,
      accountId: ACCOUNT,
      level: "vwo",
      year: 2024,
      period: 1,
      sourceCommit: "af572c753057da60c3102a87dc7cceb444f14e02",
      queries: ["cel"],
      contextPageNumbers: [5],
      fetchImpl: mock.fetchImpl
    }),
    error => error.code === "EXAM_D1_CONTEXT_PAGE_EVIDENCE_MISSING"
  );
});

test("search rejects invalid exam selectors and limits above the fixed cap", async () => {
  await assert.rejects(
    searchExamPdfPages({ token: TOKEN, accountId: ACCOUNT, level: "havo", year: 2021, period: 4, queries: ["cel"] }),
    error => error.code === "EXAM_D1_EXAM_KEY_INVALID"
  );
  await assert.rejects(
    searchExamPdfPages({ token: TOKEN, accountId: ACCOUNT, level: "vwo", year: 2024, period: 1, sourceCommit: "af572c753057da60c3102a87dc7cceb444f14e02", limit: 4, queries: ["cel"] }),
    error => error.code === "EXAM_D1_SEARCH_LIMIT_INVALID"
  );
});

test("search rejects an unexpected region and a non-GitHub source link", async () => {
  const regionMock = mockFetch(() => response([], { region: "WNAM" }));
  await assert.rejects(
    searchExamPdfPages({
      token: TOKEN, accountId: ACCOUNT, level: "vwo", year: 2024, period: 1,
      sourceCommit: "af572c753057da60c3102a87dc7cceb444f14e02", queries: ["cel"], fetchImpl: regionMock.fetchImpl
    }),
    error => error.code === "EXAM_D1_READ_REGION_MISMATCH"
  );

  const sourceMock = mockFetch(() => response([{
    exam_key: "x", filename: "exam.pdf", source_url: "https://example.test/exam.pdf",
    page_number: 1, page_text: "Niet-geautoriseerde bronpagina"
  }]));
  const pages = await searchExamPdfPages({
    token: TOKEN, accountId: ACCOUNT, level: "vwo", year: 2024, period: 1,
    sourceCommit: "af572c753057da60c3102a87dc7cceb444f14e02", queries: ["cel"], fetchImpl: sourceMock.fetchImpl
  });
  assert.deepEqual(pages, []);
});

test("reader refuses an unpinned source commit", async () => {
  await assert.rejects(
    searchExamPdfPages({ token: TOKEN, accountId: ACCOUNT, level: "havo", year: 2021, period: 1, queries: ["hart"] }),
    error => error.code === "EXAM_D1_SOURCE_COMMIT_INVALID"
  );
});

test("reader refuses to run without the separate D1 read token", async () => {
  await assert.rejects(
    searchExamPdfPages({ accountId: ACCOUNT, level: "havo", year: 2021, period: 1, sourceCommit: "af572c753057da60c3102a87dc7cceb444f14e02", queries: ["hart"] }),
    error => error.code === "EXAM_D1_READ_TOKEN_MISSING"
  );
});
