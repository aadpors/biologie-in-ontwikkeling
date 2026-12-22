import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { applyApprovalExport } from "../scripts/apply-ai-source-review.mjs";

const CHECKS = [
  "questionMatchesOriginal",
  "contextCompleteAndOrdered",
  "answerModelMatchesOfficialCv",
  "supplementChecked",
  "curriculumMappingChecked"
];

function digest(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

function makeFixture() {
  const bundleVersion = "2026-12-22-test";
  const sourceCommit = "a".repeat(40);
  const approvedId = "havo-2021-t1-q01";
  const correctionId = "vwo-2021-t1-q03";
  const approvedFingerprint = "b".repeat(64);
  const correctionFingerprint = "c".repeat(64);
  const approvedBundle = {
    questionId: approvedId,
    bundleVersion,
    complete: true,
    review: { status: "pending" },
    sourceFingerprint: approvedFingerprint
  };
  const correctionBundle = {
    questionId: correctionId,
    bundleVersion,
    complete: true,
    review: { status: "pending" },
    sourceFingerprint: correctionFingerprint
  };
  const approvedBytes = Buffer.from(JSON.stringify(approvedBundle));
  const correctionBytes = Buffer.from(JSON.stringify(correctionBundle));
  const approvedPath = "questions/havo-2021-t1-q01-test.json";
  const correctionPath = "questions/vwo-2021-t1-q03-test.json";
  const manifest = {
    schemaVersion: 1,
    bundleVersion,
    generatedFrom: { sourceCommit },
    questions: {
      [approvedId]: {
        complete: true,
        approved: false,
        available: false,
        reviewStatus: "pending",
        sourceFingerprint: approvedFingerprint,
        bundlePath: approvedPath,
        bundleSha256: digest(approvedBytes)
      },
      [correctionId]: {
        complete: true,
        approved: false,
        available: false,
        reviewStatus: "pending",
        sourceFingerprint: correctionFingerprint,
        bundlePath: correctionPath,
        bundleSha256: digest(correctionBytes)
      }
    }
  };
  const reviewRegister = {
    schemaVersion: 1,
    questions: {
      [approvedId]: {
        sourceFingerprint: approvedFingerprint,
        reviewedBy: null,
        reviewedAt: null,
        reviewNotes: "Voorlopig."
      },
      [correctionId]: {
        sourceFingerprint: correctionFingerprint,
        reviewedBy: null,
        reviewedAt: null,
        reviewNotes: "Voorlopig."
      }
    }
  };
  const approvedDecision = {
    questionId: approvedId,
    sourceFingerprint: approvedFingerprint,
    decision: "approved",
    reviewer: "Docent biologie",
    reviewedAt: "2026-12-22",
    checks: Object.fromEntries(CHECKS.map(key => [key, true])),
    notes: "Opgave, context, correctievoorschrift en beide rubriceringen vergeleken."
  };
  const correctionDecision = {
    questionId: correctionId,
    sourceFingerprint: correctionFingerprint,
    decision: "control_required",
    reviewer: "Docent biologie",
    reviewedAt: "2026-12-22",
    checks: Object.fromEntries(CHECKS.map(key => [key, false])),
    notes: "De aanvulling op het correctievoorschrift ontbreekt in het te tonen bronmateriaal."
  };
  const exportPayload = {
    schemaVersion: 1,
    purpose: "human_source_review_export_not_a_deployment",
    bundleVersion,
    sourceCommit,
    exportedAt: "2026-12-22T12:00:00.000Z",
    decisions: [approvedDecision, correctionDecision],
    approvalPatch: {
      schemaVersion: 1,
      questions: {
        [approvedId]: {
          sourceFingerprint: approvedFingerprint,
          reviewedBy: approvedDecision.reviewer,
          reviewedAt: approvedDecision.reviewedAt,
          reviewNotes: approvedDecision.notes
        }
      }
    }
  };
  const bundleBytes = new Map([
    [approvedPath, approvedBytes],
    [correctionPath, correctionBytes]
  ]);
  return {
    approvedId,
    correctionId,
    approvedPath,
    correctionPath,
    approvedFingerprint,
    correctionFingerprint,
    approvedBytes,
    manifest,
    reviewRegister,
    exportPayload,
    bundleBytes,
    bundleReader: relativePath => bundleBytes.get(relativePath)
  };
}

test("applies only explicit approvals and keeps control-needed observations pending", () => {
  const fixture = makeFixture();
  const result = applyApprovalExport(fixture);
  assert.deepEqual(result.approvedQuestionIds, [fixture.approvedId]);
  assert.equal(result.reviewRegister.questions[fixture.approvedId].reviewedBy, "Docent biologie");
  assert.equal(result.reviewRegister.questions[fixture.approvedId].reviewedAt, "2026-12-22");
  assert.equal(result.reviewRegister.questions[fixture.approvedId].reviewNotes,
    fixture.exportPayload.decisions[0].notes);
  assert.equal(result.reviewRegister.questions[fixture.correctionId].reviewedBy, null);
  assert.equal(result.reviewRegister.questions[fixture.correctionId].reviewedAt, null);
  assert.equal(fixture.reviewRegister.questions[fixture.approvedId].reviewedBy, null,
    "The source register passed to the function must remain unchanged.");
});


test("accepts legacy changes_required exports as pending control-needed observations", () => {
  const fixture = makeFixture();
  fixture.exportPayload.decisions[1].decision = "changes_required";
  const result = applyApprovalExport(fixture);
  assert.deepEqual(result.approvedQuestionIds, [fixture.approvedId]);
  assert.equal(result.reviewRegister.questions[fixture.correctionId].reviewedBy, null);
});

test("rejects a review export from another dataset version", () => {
  const fixture = makeFixture();
  fixture.exportPayload.bundleVersion = "2026-12-21-old";
  assert.throws(() => applyApprovalExport(fixture), /andere datasetversie of broncommit/);
});

test("rejects a stale source fingerprint", () => {
  const fixture = makeFixture();
  fixture.exportPayload.decisions[0].sourceFingerprint = "d".repeat(64);
  assert.throws(() => applyApprovalExport(fixture), /huidige bronfingerprint/);
});

test("rejects a bundle whose bytes no longer match the current manifest hash", () => {
  const fixture = makeFixture();
  fixture.bundleBytes.set(fixture.approvedPath, Buffer.from("modified bundle"));
  assert.throws(() => applyApprovalExport(fixture), /bundel wijkt af/);
});

test("rejects an incomplete human checklist", () => {
  const fixture = makeFixture();
  fixture.exportPayload.decisions[0].checks.curriculumMappingChecked = false;
  assert.throws(() => applyApprovalExport(fixture), /alle vijf inhoudelijke reviewchecks/);
});

test("rejects malformed checklist values even on a correction request", () => {
  const fixture = makeFixture();
  fixture.exportPayload.decisions[1].checks.answerModelMatchesOfficialCv = "true";
  assert.throws(() => applyApprovalExport(fixture), /reviewchecks ontbreken of hebben een ongeldige waarde/);
});

test("rejects an approval patch that differs from the signed-off decision fields", () => {
  const fixture = makeFixture();
  fixture.exportPayload.approvalPatch.questions[fixture.approvedId].reviewedBy = "Andere reviewer";
  assert.throws(() => applyApprovalExport(fixture), /approval-patch wijkt af/);
});

test("does not apply an export containing only control-needed observations", () => {
  const fixture = makeFixture();
  fixture.exportPayload.decisions = [fixture.exportPayload.decisions[1]];
  fixture.exportPayload.approvalPatch.questions = {};
  assert.throws(() => applyApprovalExport(fixture), /geen expliciete menselijke brongoedkeuringen/);
});

test("rejects duplicate question decisions", () => {
  const fixture = makeFixture();
  fixture.exportPayload.decisions.push({ ...fixture.exportPayload.decisions[0] });
  assert.throws(() => applyApprovalExport(fixture), /dubbele reviewbeslissing/);
});

test("never overwrites an already approved source record", () => {
  const fixture = makeFixture();
  fixture.reviewRegister.questions[fixture.approvedId].reviewedBy = "Eerder goedgekeurd";
  fixture.reviewRegister.questions[fixture.approvedId].reviewedAt = "2026-12-21";
  assert.throws(() => applyApprovalExport(fixture), /bevat al een reviewer of reviewdatum/);
});

test("rejects unsafe paths from the manifest", () => {
  const fixture = makeFixture();
  fixture.manifest.questions[fixture.approvedId].bundlePath = "../outside.json";
  assert.throws(() => applyApprovalExport(fixture), /onveilig of ongeldig bundelpad/);
});

test("rejects an invalid reviewer date", () => {
  const fixture = makeFixture();
  fixture.exportPayload.decisions[0].reviewedAt = "2026-02-31";
  fixture.exportPayload.approvalPatch.questions[fixture.approvedId].reviewedAt = "2026-02-31";
  assert.throws(() => applyApprovalExport(fixture), /geen geldige kalenderdatum/);
});
