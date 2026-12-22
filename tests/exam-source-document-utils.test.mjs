import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { resolveExamSourceDocuments } from "../scripts/exam-source-document-utils.mjs";

const overridesConfig = JSON.parse(fs.readFileSync("scripts/exam-source-document-overrides.json", "utf8"));
const overrides = overridesConfig.documents;
const rawBase = "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/source-commit/exams/";

test("adds only the four reviewed official Examenblad opgaven PDFs missing from the source snapshot", () => {
  assert.equal(overridesConfig.schemaVersion, 1);
  assert.equal(overrides.length, 4);
  const used = [];

  for (const override of overrides) {
    const result = resolveExamSourceDocuments({
      examKey: override.examKey,
      files: [],
      documentTypes: { [override.filename]: "opgaven" },
      rawBase,
      overrides: [override]
    });
    assert.equal(result.documents.length, 1, override.filename);
    assert.deepEqual(result.documents[0], {
      type: "opgaven",
      label: "Opgavenboekje (PDF)",
      filename: override.filename,
      url: override.url,
      external: true,
      publisher: "Examenblad.nl",
      reviewed: true,
      evidence: override.evidence,
      officialPageUrl: override.officialPageUrl
    }, override.filename);
    assert.deepEqual(result.usedOverrideIds, [override.examKey + "/" + override.filename]);
    used.push(...result.usedOverrideIds);
  }
  assert.equal(new Set(used).size, 4, "Fallbackdocumenten moeten uniek zijn");
});

test("keeps local synchronized PDFs as the preferred source", () => {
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
  assert.deepEqual(result.usedOverrideIds, []);
});

test("fails closed when an expected original opgaven PDF has no local file or reviewed fallback", () => {
  assert.throws(() => resolveExamSourceDocuments({
    examKey: "exam-missing",
    files: ["sources/exam-c.pdf"],
    documentTypes: { "exam-o.pdf": "opgaven", "exam-c.pdf": "correctievoorschrift" },
    rawBase,
    overrides: []
  }), /geen gecontroleerde Examenblad-fallback/);
});

test("rejects unapproved hosts, non-PDF URLs, and unreviewed external records", () => {
  const base = overrides[0];
  assert.throws(() => resolveExamSourceDocuments({
    examKey: base.examKey,
    files: [],
    documentTypes: { [base.filename]: "opgaven" },
    rawBase,
    overrides: [{ ...base, url: "https://example.com/exam.pdf" }]
  }), /moet naar Examenblad.nl verwijzen/);
  assert.throws(() => resolveExamSourceDocuments({
    examKey: base.examKey,
    files: [],
    documentTypes: { [base.filename]: "opgaven" },
    rawBase,
    overrides: [{ ...base, url: "https://www.examenblad.nl/documenten/exam.html" }]
  }), /moet naar een PDF verwijzen/);
  assert.throws(() => resolveExamSourceDocuments({
    examKey: base.examKey,
    files: [],
    documentTypes: { [base.filename]: "opgaven" },
    rawBase,
    overrides: [{ ...base, reviewed: false }]
  }), /niet handmatig gecontroleerd/);
});

test("rejects stale fallback entries when the original file later appears in the source snapshot", () => {
  const override = overrides[0];
  assert.throws(() => resolveExamSourceDocuments({
    examKey: override.examKey,
    files: ["sources/" + override.filename],
    documentTypes: { [override.filename]: "opgaven" },
    rawBase,
    overrides: [override]
  }), /overbodig omdat de originele PDF al in de bronmanifest staat/);
});

test("rejects an override that does not match the official document metadata", () => {
  const override = overrides[0];
  assert.throws(() => resolveExamSourceDocuments({
    examKey: override.examKey,
    files: [],
    documentTypes: { [override.filename]: "correctievoorschrift" },
    rawBase,
    overrides: [override]
  }), /wijkt af van de Examenverwerker-documentmetadata/);
});
