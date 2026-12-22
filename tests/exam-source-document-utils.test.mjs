import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { resolveExamSourceDocuments } from "../scripts/exam-source-document-utils.mjs";

const overridesConfig = JSON.parse(fs.readFileSync("scripts/exam-source-document-overrides.json", "utf8"));
const overrides = overridesConfig.documents;
const rawBase = "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/source-commit/examenverwerker/0.19/synced-data/exams/";

const fallbackOverride = {
  examKey: "exam-fallback",
  filename: "exam-fallback-o.pdf",
  type: "opgaven",
  url: "https://www.examenblad.nl/system/files/2026/ex2026/exam-fallback-o.pdf",
  officialPageUrl: "https://www.examenblad.nl/2026/havo/vakken/exacte-vakken/biologie-havo",
  publisher: "Examenblad.nl",
  reviewed: true,
  evidence: "Officieel Examenblad-bestand exam-fallback-o, handmatig gecontroleerd tegen de examenmetadata."
};

test("the current source snapshot needs no external source-PDF overrides", () => {
  assert.equal(overridesConfig.schemaVersion, 1);
  assert.deepEqual(overrides, [],
    "Alle vier voorheen ontbrekende opgaven-PDF's staan als integriteitsgecontroleerde chunks in de bronmanifest");
});

test("reconstructs a chunked original PDF from source-pinned chunks", () => {
  const examKey = "exam-chunked";
  const prefix = "examenverwerker/0.19/synced-data/exams/" + examKey + "/";
  const fullHash = "a".repeat(64);
  const firstHash = "b".repeat(64);
  const secondHash = "c".repeat(64);
  const result = resolveExamSourceDocuments({
    examKey,
    files: ["sources/exam-c.pdf"],
    chunkedFiles: [{
      path: prefix + "sources/exam-o.pdf",
      sha256: fullHash,
      source_sha256: fullHash,
      size_bytes: 12,
      chunks: [
        { path: prefix + "sources/exam-o.pdf.part0001", sha256: firstHash, size_bytes: 7 },
        { path: prefix + "sources/exam-o.pdf.part0002", sha256: secondHash, size_bytes: 5 }
      ]
    }],
    documentTypes: { "exam-o.pdf": "opgaven", "exam-c.pdf": "correctievoorschrift" },
    rawBase,
    overrides: []
  });
  assert.equal(result.documents.length, 2);
  assert.equal(result.documents[0].filename, "exam-o.pdf");
  assert.equal(result.documents[0].url, undefined);
  assert.equal(result.documents[0].sha256, fullHash);
  assert.equal(result.documents[0].sizeBytes, 12);
  assert.deepEqual(result.documents[0].chunks, [
    { url: rawBase + examKey + "/sources/exam-o.pdf.part0001", sha256: firstHash, sizeBytes: 7 },
    { url: rawBase + examKey + "/sources/exam-o.pdf.part0002", sha256: secondHash, sizeBytes: 5 }
  ]);
  assert.equal(result.documents[0].id, examKey + "/exam-o.pdf");
  assert.equal(result.documents[1].url, rawBase + examKey + "/sources/exam-c.pdf");
  assert.deepEqual(result.usedOverrideIds, []);
});

test("keeps ordinary synchronized PDFs as the preferred direct source", () => {
  const result = resolveExamSourceDocuments({
    examKey: "exam-local",
    files: ["sources/EXAM-O.pdf", "sources/EXAM-C.pdf"],
    documentTypes: { "exam-o.pdf": "opgaven", "exam-c.pdf": "correctievoorschrift" },
    rawBase,
    overrides: []
  });
  assert.equal(result.documents.length, 2);
  assert.equal(result.documents[0].filename, "EXAM-O.pdf");
  assert.equal(result.documents[0].external, undefined);
  assert.equal(result.documents[0].url, rawBase + "exam-local/sources/EXAM-O.pdf");
  assert.equal(result.documents[0].id, "exam-local/exam-o.pdf");
  assert.deepEqual(result.usedOverrideIds, []);
});

test("fails closed when an expected original opgaven PDF has no local file, chunks, or reviewed fallback", () => {
  assert.throws(() => resolveExamSourceDocuments({
    examKey: "exam-missing",
    files: ["sources/exam-c.pdf"],
    documentTypes: { "exam-o.pdf": "opgaven", "exam-c.pdf": "correctievoorschrift" },
    rawBase,
    overrides: []
  }), /geen gecontroleerde Examenblad-fallback/);
});

test("adds only a manually reviewed official Examenblad fallback when no local source exists", () => {
  const result = resolveExamSourceDocuments({
    examKey: fallbackOverride.examKey,
    files: [],
    documentTypes: { [fallbackOverride.filename]: "opgaven" },
    rawBase,
    overrides: [fallbackOverride]
  });
  assert.deepEqual(result.documents[0], {
    id: "exam-fallback/exam-fallback-o.pdf",
    type: "opgaven",
    label: "Opgavenboekje (PDF)",
    filename: fallbackOverride.filename,
    url: fallbackOverride.url,
    external: true,
    publisher: "Examenblad.nl",
    reviewed: true,
    evidence: fallbackOverride.evidence,
    officialPageUrl: fallbackOverride.officialPageUrl
  });
  assert.deepEqual(result.usedOverrideIds, ["exam-fallback/exam-fallback-o.pdf"]);
});

test("rejects unapproved hosts, non-PDF URLs, and unreviewed external records", () => {
  assert.throws(() => resolveExamSourceDocuments({
    examKey: fallbackOverride.examKey,
    files: [],
    documentTypes: { [fallbackOverride.filename]: "opgaven" },
    rawBase,
    overrides: [{ ...fallbackOverride, url: "https://example.com/exam.pdf" }]
  }), /moet naar Examenblad.nl verwijzen/);
  assert.throws(() => resolveExamSourceDocuments({
    examKey: fallbackOverride.examKey,
    files: [],
    documentTypes: { [fallbackOverride.filename]: "opgaven" },
    rawBase,
    overrides: [{ ...fallbackOverride, url: "https://www.examenblad.nl/documenten/exam.html" }]
  }), /moet naar een PDF verwijzen/);
  assert.throws(() => resolveExamSourceDocuments({
    examKey: fallbackOverride.examKey,
    files: [],
    documentTypes: { [fallbackOverride.filename]: "opgaven" },
    rawBase,
    overrides: [{ ...fallbackOverride, reviewed: false }]
  }), /niet handmatig gecontroleerd/);
});

test("rejects stale fallback entries when the original file later appears as a direct or chunked PDF", () => {
  const prefix = "examenverwerker/0.19/synced-data/exams/" + fallbackOverride.examKey + "/";
  const chunked = {
    path: prefix + "sources/" + fallbackOverride.filename,
    sha256: "d".repeat(64),
    size_bytes: 4,
    chunks: [{ path: prefix + "sources/" + fallbackOverride.filename + ".part0001", sha256: "e".repeat(64), size_bytes: 4 }]
  };
  for (const [files, chunkedFiles] of [
    [["sources/" + fallbackOverride.filename], []],
    [[], [chunked]]
  ]) {
    assert.throws(() => resolveExamSourceDocuments({
      examKey: fallbackOverride.examKey,
      files,
      chunkedFiles,
      documentTypes: { [fallbackOverride.filename]: "opgaven" },
      rawBase,
      overrides: [fallbackOverride]
    }), /overbodig omdat de originele PDF al in het bronmanifest staat/);
  }
});

test("rejects malformed or mismatched chunked source metadata", () => {
  const examKey = "exam-invalid-chunk";
  const prefix = "examenverwerker/0.19/synced-data/exams/" + examKey + "/";
  const base = {
    path: prefix + "sources/exam-o.pdf",
    sha256: "a".repeat(64),
    size_bytes: 10,
    chunks: [{ path: prefix + "sources/exam-o.pdf.part0001", sha256: "b".repeat(64), size_bytes: 10 }]
  };
  const input = {
    examKey,
    files: [],
    documentTypes: { "exam-o.pdf": "opgaven" },
    rawBase,
    overrides: []
  };
  assert.throws(() => resolveExamSourceDocuments({
    ...input, chunkedFiles: [{ ...base, chunks: [{ ...base.chunks[0], path: prefix + "sources/other.pdf.part0001" }] }]
  }), /verwijst niet naar het juiste PDF-bestand/);
  assert.throws(() => resolveExamSourceDocuments({
    ...input, chunkedFiles: [{ ...base, chunks: [{ ...base.chunks[0], sha256: "not-a-hash" }] }]
  }), /ongeldige SHA-256 voor chunk/);
  assert.throws(() => resolveExamSourceDocuments({
    ...input, chunkedFiles: [{ ...base, size_bytes: 11 }]
  }), /chunksom komt niet overeen/);
});

test("rejects an override that does not match the official document metadata", () => {
  assert.throws(() => resolveExamSourceDocuments({
    examKey: fallbackOverride.examKey,
    files: [],
    documentTypes: { [fallbackOverride.filename]: "correctievoorschrift" },
    rawBase,
    overrides: [fallbackOverride]
  }), /wijkt af van de Examenverwerker-documentmetadata/);
});
