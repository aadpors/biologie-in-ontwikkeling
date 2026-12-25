import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { buildReviewBatch, chooseAutomaticReviewLane, isBinasReviewComplete } from "../scripts/create-review-batch.mjs";

const hash = value => String(value).padStart(64, "0").slice(-64);
const digest = value => createHash("sha256").update(value).digest("hex");

function fixture() {
  const ids = [
    "havo-2022-t1-q01",
    "havo-2022-t1-q02",
    "havo-2022-t1-q03"
  ];
  const entries = {};
  const binasQuestions = {};
  const bundles = {};

  ids.forEach((id, index) => {
    const fingerprint = hash(String(index + 1));
    const bundlePath = "questions/q" + (index + 1) + ".json";
    entries[id] = {
      complete: true,
      approved: false,
      available: false,
      reviewStatus: "pending",
      sourceFingerprint: fingerprint,
      bundlePath,
      bundleSha256: null
    };
    binasQuestions[id] = {
      questionId: id,
      bundleComplete: true,
      sourceFingerprint: fingerprint,
      status: index === 0 ? "hints_drafted" : index === 1 ? "no_binas_needed" : "validated",
      referenceTables: [],
      hintsStatus: index === 0 ? "drafted" : "validated",
      notes: ""
    };
    bundles[bundlePath] = {
      schemaVersion: 1,
      bundleVersion: "test-version",
      questionId: id,
      complete: true,
      sourceFingerprint: fingerprint,
      exam: { level: "havo", year: 2022, period: 1 },
      context: {
        id: index < 2 ? "shared-context" : "other-context",
        title: index < 2 ? "Gedeelde context" : "Andere context",
        standalone: false,
        questionNumbers: index < 2 ? [1, 2] : [3],
        fragments: [{ id: "fragment-1", order: 1, pageNumber: 1 }]
      },
      question: { id, number: index + 1, interactionType: "open", classification: { programmes: { current: { endterm_code: "O1" }, from2029: { endterm_id: "ET25" } } } },
      officialAssessment: { answerText: "CV " + (index + 1), maxPoints: 1 },
      sources: [{ type: "correctievoorschrift", label: "CV", url: "https://example.test/cv.pdf" }],
      images: [
        { kind: "context", url: "https://example.test/context.png", sha256: hash("ctx"), contentType: "image/png" },
        { kind: "question", url: "https://example.test/q" + (index + 1) + ".png", sha256: hash("q" + index) },
        { kind: "official_answer_model", url: "https://example.test/cv" + (index + 1) + ".jpg", sha256: hash("cv" + index) }
      ],
      referenceResources: [],
      preparedHints: index === 0 ? [{ stage: 1, text: "Controleer deze concept-hint." }] : [],
      editorialNotes: []
    };
    entries[id].bundleSha256 = digest(JSON.stringify(bundles[bundlePath], null, 2) + "\n");
  });

  return {
    manifest: {
      schemaVersion: 1,
      bundleVersion: "test-version",
      generatedFrom: { sourceCommit: "abc123", questionCount: 3 },
      questions: entries
    },
    binasProgress: { schemaVersion: 1, totals: { questionCount: 3 }, questions: binasQuestions },
    rubric: {
      questions: [
        { level: "havo", year: 2022, period: 1, question_number: 1, current: { revalidation_status: "pending" }, evidence: { question_image: "q1.png" } },
        { level: "havo", year: 2022, period: 1, question_number: 2, current: { revalidation_status: "pending" }, evidence: { question_image: "q2.png" } },
        { level: "havo", year: 2022, period: 1, question_number: 3, current: { revalidation_status: "reviewed_against_ce_2028_specifications" } }
      ]
    },
    bundles
  };
}

function build(data, lane, limit = 8) {
  return buildReviewBatch({
    lane,
    limit,
    manifest: data.manifest,
    binasProgress: data.binasProgress,
    rubric: data.rubric,
    bundleDirectory: "ai-exam-bundles",
    createdAt: "2026-12-24T12:00:00.000Z",
    bundleReader(_directory, relativePath) {
      return data.bundles[relativePath];
    }
  });
}

test("syllabus queue keeps a shared context group together even when that exceeds the requested question limit", () => {
  const data = fixture();
  const result = build(data, "syllabus", 1);

  assert.equal(result.selectedQuestionCount, 2);
  assert.equal(result.remainingCandidateCount, 0);
  assert.equal(result.groups.length, 1);
  assert.equal(result.groups[0].context.title, "Gedeelde context");
  assert.deepEqual(
    result.groups[0].questions.map(question => question.questionId),
    ["havo-2022-t1-q01", "havo-2022-t1-q02"]
  );
  assert.equal(result.groups[0].contextImages.length, 1);
  assert.equal(result.groups[0].questions[0].rubric.current.revalidation_status, "pending");
  assert.equal(result.groups[0].questions[0].rubric.from2029, undefined);
  assert.equal(result.groups[0].questions[0].question.classification.programmes.from2029, undefined);
});

test("BiNaS queue requeues index-only records and skips decisions with private page evidence", () => {
  const data = fixture();
  const evidence = {
    region: "EEUR",
    sourcePdfSha256: "a".repeat(64),
    pages: [{ pageNumber: 14, sha256: "b".repeat(64), sizeBytes: 120000 }]
  };
  data.binasProgress.questions["havo-2022-t1-q02"].privateSourceEvidence = evidence;
  data.binasProgress.questions["havo-2022-t1-q03"].privateSourceEvidence = evidence;
  const result = build(data, "binas");

  assert.equal(result.selectedQuestionCount, 1);
  assert.equal(result.groups[0].questions[0].questionId, "havo-2022-t1-q01");
  assert.equal(result.groups[0].questions[0].binasReview.status, "hints_drafted");
  assert.equal(result.groups[0].questions[0].preparedHints[0].text, "Controleer deze concept-hint.");
  assert.match(result.instructions.join(" "), /kopieer geen tabeltekst/i);
  assert.equal(JSON.stringify(result).includes("binasPdfBytes"), false);
});

test("all three registers must match by question ID and source fingerprint before any batch is returned", () => {
  const data = fixture();
  data.binasProgress.questions["havo-2022-t1-q02"].sourceFingerprint = hash("wrong");
  assert.throws(() => build(data, "syllabus"), /verschillende sourceFingerprints/);
});

test("planner refuses a bundle whose bytes no longer match the manifest SHA-256", () => {
  const data = fixture();
  data.bundles["questions/q1.json"].question.number = 99;
  assert.throws(() => build(data, "binas"), /SHA-256 in het manifest/);
});

test("planner refuses incomplete bundles and unsupported lanes", () => {
  const data = fixture();
  data.bundles["questions/q1.json"].complete = false;
  data.manifest.questions["havo-2022-t1-q01"].bundleSha256 =
    digest(JSON.stringify(data.bundles["questions/q1.json"], null, 2) + "\n");
  assert.throws(() => build(data, "binas"), /komen niet exact overeen/);
  assert.throws(() => build(data, "all"), /Kies precies één lane/);
});

test("legacy no-BiNaS decisions without private page evidence are requeued", () => {
  const data = fixture();
  const id = "havo-2022-t1-q02";
  const evidence = {
    region: "EEUR",
    sourcePdfSha256: "a".repeat(64),
    pages: [{ pageNumber: 14, sha256: "b".repeat(64), sizeBytes: 120000 }]
  };
  data.binasProgress.questions[id].status = "no_binas_needed";
  data.binasProgress.questions[id].hintsStatus = "drafted";
  data.binasProgress.questions[id].reviewer = null;
  data.binasProgress.questions["havo-2022-t1-q01"].status = "reference_verified";
  data.binasProgress.questions["havo-2022-t1-q01"].referenceTables = [{
    edition: "7e editie", table: "84C1", pageNumbers: [14], components: ["hartbouwschema"]
  }];
  data.binasProgress.questions["havo-2022-t1-q01"].privateSourceEvidence = evidence;
  data.binasProgress.questions["havo-2022-t1-q03"].privateSourceEvidence = evidence;

  const pending = build(data, "binas");
  assert.deepEqual(pending.groups.flatMap(group => group.questions.map(question => question.questionId)), [id]);

  data.binasProgress.questions[id].privateSourceEvidence = evidence;
  data.binasProgress.questions[id].reviewer = "Cloudflare Workers AI: @cf/google/gemma-4-26b-a4b-it + @cf/qwen/qwen3.8-27b";
  const completed = build(data, "binas");
  assert.equal(completed.selectedQuestionCount, 0);
});

test("legacy machine hint candidates are requeued while control_required remains terminal", () => {
  const data = fixture();
  data.binasProgress.questions["havo-2022-t1-q01"].status = "machine_hints_drafted";
  data.binasProgress.questions["havo-2022-t1-q02"].status = "machine_hints_drafted";
  data.binasProgress.questions["havo-2022-t1-q03"].status = "control_required";
  assert.equal(isBinasReviewComplete(
    data.binasProgress.questions["havo-2022-t1-q01"],
    data.manifest.questions["havo-2022-t1-q01"].sourceFingerprint
  ), false);
  assert.equal(isBinasReviewComplete(
    data.binasProgress.questions["havo-2022-t1-q02"],
    data.manifest.questions["havo-2022-t1-q02"].sourceFingerprint
  ), false);
  assert.equal(Object.keys(data.binasProgress.questions).filter(id =>
    !isBinasReviewComplete(data.binasProgress.questions[id], data.manifest.questions[id].sourceFingerprint)
  ).length, 2);
  const result = build(data, "binas");
  assert.equal(result.selectedQuestionCount, 2);
  assert.deepEqual(result.groups.flatMap(group => group.questions.map(question => question.questionId)), [
    "havo-2022-t1-q01", "havo-2022-t1-q02"
  ]);
  assert.equal(result.remainingCandidateCount, 2);
});

test("a machine syllabus review is complete only for the exact source fingerprint", () => {
  const data = fixture();
  const id = "havo-2022-t1-q01";
  data.rubric.questions[0].detailed_2028_review = {
    status: "complete",
    sourceFingerprint: data.manifest.questions[id].sourceFingerprint
  };
  const result = build(data, "syllabus");
  assert.equal(result.selectedQuestionCount, 1);
  assert.equal(result.groups[0].questions[0].questionId, "havo-2022-t1-q02");

  data.rubric.questions[0].detailed_2028_review.sourceFingerprint = hash("stale");
  const stale = build(data, "syllabus");
  assert.equal(stale.selectedQuestionCount, 2);
});


test("automatic review completes syllabus first and enables BiNaS only after private D1 preflight", () => {
  const bothPending = { syllabusPending: 100, binasPending: 80 };
  assert.equal(chooseAutomaticReviewLane(bothPending, null), "syllabus");
  assert.equal(chooseAutomaticReviewLane(bothPending, "syllabus"), "syllabus");
  assert.equal(chooseAutomaticReviewLane(bothPending, "binas"), "syllabus");
  assert.equal(chooseAutomaticReviewLane({ syllabusPending: 0, binasPending: 80 }, "syllabus"), null);
  assert.equal(chooseAutomaticReviewLane({ syllabusPending: 0, binasPending: 80 }, "syllabus", false), null);
  assert.equal(chooseAutomaticReviewLane({ syllabusPending: 0, binasPending: 80 }, "syllabus", true), "binas");
});

test("BiNaS review completion requires private EU page evidence", () => {
  const validEvidence = {
    region: "EEUR",
    sourcePdfSha256: "a".repeat(64),
    pages: [{ pageNumber: 14, sha256: "b".repeat(64), sizeBytes: 120000 }]
  };
  assert.equal(isBinasReviewComplete({
    status: "reference_verified",
    sourceFingerprint: "c".repeat(64),
    privateSourceEvidence: validEvidence
  }, "c".repeat(64)), true);
  assert.equal(isBinasReviewComplete({
    status: "validated",
    sourceFingerprint: "c".repeat(64),
    privateSourceEvidence: validEvidence
  }, "c".repeat(64)), true);
  assert.equal(isBinasReviewComplete({
    status: "no_binas_needed",
    sourceFingerprint: "c".repeat(64),
    privateSourceEvidence: validEvidence
  }, "c".repeat(64)), true);
  assert.equal(isBinasReviewComplete({
    status: "machine_hints_drafted",
    sourceFingerprint: "c".repeat(64),
    privateSourceEvidence: validEvidence
  }, "c".repeat(64)), false);
  assert.equal(isBinasReviewComplete({
    status: "no_binas_needed",
    sourceFingerprint: "c".repeat(64)
  }, "c".repeat(64)), false);
  assert.equal(isBinasReviewComplete({
    status: "reference_verified",
    sourceFingerprint: "c".repeat(64),
    privateSourceEvidence: { ...validEvidence, region: "WNAM" }
  }, "c".repeat(64)), false);
  assert.equal(isBinasReviewComplete({
    status: "reference_verified",
    sourceFingerprint: "c".repeat(64),
    privateSourceEvidence: validEvidence
  }, "d".repeat(64)), false);
});

test("automatic review pauses when only the BiNaS lane has pending questions", () => {
  assert.equal(chooseAutomaticReviewLane({ syllabusPending: 0, binasPending: 5 }, "syllabus"), null);
  assert.equal(chooseAutomaticReviewLane({ syllabusPending: 0, binasPending: 0 }, "binas"), null);
});

test("automatic review refuses invalid queue counts rather than silently skipping a lane", () => {
  assert.throws(() => chooseAutomaticReviewLane({ syllabusPending: -1, binasPending: 2 }), /Ongeldige wachtrijtelling/);
  assert.throws(() => chooseAutomaticReviewLane({ syllabusPending: 1 }), /Ongeldige wachtrijtelling/);
});


test("syllabus planner requeues historical control_required records caused only by malformed model output", () => {
  const data = fixture();
  const id = "havo-2022-t1-q01";
  const fingerprint = data.manifest.questions[id].sourceFingerprint;
  data.rubric.questions[0].detailed_2028_review = {
    status: "control_required",
    sourceFingerprint: fingerprint,
    issues: ["Modeluitvoer is geen geldig JSON-object: Unexpected end of JSON input"]
  };
  data.rubric.questions[1].detailed_2028_review = {
    status: "complete",
    sourceFingerprint: data.manifest.questions["havo-2022-t1-q02"].sourceFingerprint
  };
  data.rubric.questions[2].detailed_2028_review = {
    status: "complete",
    sourceFingerprint: data.manifest.questions["havo-2022-t1-q03"].sourceFingerprint
  };

  const result = build(data, "syllabus");
  assert.equal(result.selectedQuestionCount, 1);
  assert.deepEqual(result.groups.flatMap(group => group.questions.map(item => item.questionId)), [id]);
});

test("syllabus planner keeps real or mixed control_required issues terminal", () => {
  for (const issues of [
    ["official_answer_alignment_uncertain"],
    ["Modeluitvoer is geen geldig JSON-object: Unexpected end of JSON input", "official_answer_alignment_uncertain"]
  ]) {
    const data = fixture();
    const fingerprint = data.manifest.questions["havo-2022-t1-q01"].sourceFingerprint;
    data.rubric.questions[0].detailed_2028_review = {
      status: "control_required",
      sourceFingerprint: fingerprint,
      issues
    };
    for (let index = 1; index < 3; index += 1) {
      const question = data.rubric.questions[index];
      const id = "havo-2022-t1-q0" + (index + 1);
      question.detailed_2028_review = {
        status: "complete",
        sourceFingerprint: data.manifest.questions[id].sourceFingerprint
      };
    }
    const result = build(data, "syllabus");
    assert.equal(result.selectedQuestionCount, 0);
  }
});
