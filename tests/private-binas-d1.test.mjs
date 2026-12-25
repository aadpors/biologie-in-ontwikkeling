import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import {
  PRIVATE_BINAS_D1,
  buildPrivateBinasFtsExpression,
  inspectPrivateBinasStore,
  loadPrivateBinasPageImages,
  searchPrivateBinasPages
} from "../scripts/private-binas-d1.mjs";

const ACCOUNT = "20cf25e5c37e0461fcaaa454abe928f6";
const DATABASE = PRIVATE_BINAS_D1.databaseId;
const TOKEN = "test-d1-read-token";
const SOURCE_HASH = "a".repeat(64);

function response(results, { region = "EEUR", success = true, status = 200 } = {}) {
  return new Response(JSON.stringify({
    success,
    result: [{ success, results, meta: { served_by_region: region, served_by_primary: true } }],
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

test("private BiNaS FTS expression sanitizes terms and includes known table IDs", () => {
  const expression = buildPrivateBinasFtsExpression({
    queries: ["hartklep uitstroom rechterkamer", "longslagader"],
    tableIds: ["84C1"]
  });
  assert.match(expression, /hartklep/);
  assert.match(expression, /rechterkamer/);
  assert.match(expression, /84c1/);
  assert.doesNotMatch(expression, /https|workers|[;{}]/i);
  assert.equal(buildPrivateBinasFtsExpression({ queries: ["van het bij"] }), "");
});

test("D1 preflight accepts a complete source in the private EU region", async () => {
  const mock = mockFetch(({ body }) => {
    assert.match(body.sql, /binas_pages_fts/);
    return response([{
      page_count: 318,
      min_page: 1,
      max_page: 318,
      source_hash_count: 1,
      source_pdf_sha256: SOURCE_HASH,
      incomplete_page_count: 0,
      indexed_page_count: 300,
      ocr_review_required_page_count: 18,
      searchable_page_count: 300
    }]);
  });
  const result = await inspectPrivateBinasStore({
    token: TOKEN, accountId: ACCOUNT, databaseId: DATABASE, fetchImpl: mock.fetchImpl
  });
  assert.equal(result.ready, true);
  assert.equal(result.pageCount, 318);
  assert.equal(result.indexedPageCount, 300);
  assert.equal(result.region, "EEUR");
  assert.equal(mock.calls.length, 1);
});

test("D1 preflight blocks incomplete page storage or weak OCR coverage", async () => {
  const mock = mockFetch(() => response([{
    page_count: 317,
    min_page: 1,
    max_page: 317,
    source_hash_count: 1,
    source_pdf_sha256: SOURCE_HASH,
    incomplete_page_count: 1,
    indexed_page_count: 200,
    ocr_review_required_page_count: 117,
    searchable_page_count: 200
  }]));
  const result = await inspectPrivateBinasStore({
    token: TOKEN, accountId: ACCOUNT, fetchImpl: mock.fetchImpl
  });
  assert.equal(result.ready, false);
  assert.ok(result.errors.includes("source_page_range_incomplete"));
  assert.ok(result.errors.includes("private_page_images_incomplete"));
  assert.ok(result.errors.includes("ocr_search_index_coverage_below_threshold"));
});

test("D1 preflight rejects a read served outside the EU database region", async () => {
  const mock = mockFetch(() => response([], { region: "WNAM" }));
  await assert.rejects(
    inspectPrivateBinasStore({ token: TOKEN, accountId: ACCOUNT, fetchImpl: mock.fetchImpl }),
    error => error.code === "D1_READ_REGION_MISMATCH"
  );
});

test("FTS search returns ranked page identifiers only", async () => {
  const mock = mockFetch(({ body }) => {
    assert.match(body.sql, /bm25\(binas_pages_fts\)/);
    assert.deepEqual(body.params.slice(1), [8]);
    return response([
      { page_number: 14, rank: -4.1 },
      { page_number: 9, rank: -2.7 },
      { page_number: 14, rank: -4.0 },
      { page_number: "invalid", rank: -10 }
    ]);
  });
  const pages = await searchPrivateBinasPages({
    token: TOKEN,
    accountId: ACCOUNT,
    queries: ["hartklep uitstroom"],
    tableIds: ["84C1"],
    limit: 2,
    fetchImpl: mock.fetchImpl
  });
  assert.deepEqual(pages, [{ pageNumber: 14, rank: -4.1 }, { pageNumber: 9, rank: -2.7 }]);
  assert.equal(mock.calls.length, 1);
});

test("private page image chunks are reconstructed and SHA-256 verified", async () => {
  const jpeg = Buffer.from([0xff, 0xd8, 0xff, 0xe0, 0x11, 0x22, 0x33, 0x44, 0x55]);
  const digest = createHash("sha256").update(jpeg).digest("hex");
  const encoded = [jpeg.subarray(0, 4), jpeg.subarray(4)].map(chunk => chunk.toString("base64"));
  const mock = mockFetch(({ body }) => {
    assert.match(body.sql, /binas_page_image_chunks/);
    return response([
      { page_number: 7, source_pdf_sha256: SOURCE_HASH, image_sha256: digest, image_bytes: jpeg.length, chunk_number: 0, chunk_base64: encoded[0] },
      { page_number: 7, source_pdf_sha256: SOURCE_HASH, image_sha256: digest, image_bytes: jpeg.length, chunk_number: 1, chunk_base64: encoded[1] }
    ]);
  });
  const pages = await loadPrivateBinasPageImages({
    token: TOKEN,
    accountId: ACCOUNT,
    pageNumbers: [7],
    sourcePdfSha256: SOURCE_HASH,
    fetchImpl: mock.fetchImpl
  });
  assert.equal(pages.length, 1);
  assert.equal(pages[0].pageNumber, 7);
  assert.equal(pages[0].sha256, digest);
  assert.equal(pages[0].dataUrl, "data:image/jpeg;base64," + jpeg.toString("base64"));
  assert.equal("ocrText" in pages[0], false);
});

test("private page image load rejects bad hashes and incomplete chunks", async () => {
  const jpeg = Buffer.from([0xff, 0xd8, 0xff, 0x00, 0x01]);
  const mock = mockFetch(() => response([{
    page_number: 7,
    source_pdf_sha256: SOURCE_HASH,
    image_sha256: "b".repeat(64),
    image_bytes: jpeg.length,
    chunk_number: 0,
    chunk_base64: jpeg.toString("base64")
  }]));
  await assert.rejects(
    loadPrivateBinasPageImages({
      token: TOKEN,
      accountId: ACCOUNT,
      pageNumbers: [7],
      sourcePdfSha256: SOURCE_HASH,
      fetchImpl: mock.fetchImpl
    }),
    error => error.code === "D1_IMAGE_INTEGRITY_CHECK_FAILED"
  );
});

test("private D1 reads require a separate scoped token", async () => {
  const mock = mockFetch(() => response([]));
  await assert.rejects(
    searchPrivateBinasPages({ accountId: ACCOUNT, queries: ["hartklep"], fetchImpl: mock.fetchImpl }),
    error => error.code === "D1_READ_TOKEN_MISSING"
  );
  assert.equal(mock.calls.length, 0);
});
