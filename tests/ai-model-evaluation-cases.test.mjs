import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const casesFile = new URL("../ai-exam-bundles/model-evaluation-cases.json", import.meta.url);
const reviewFile = new URL("../ai-exam-bundles/reviewed-question-ids.json", import.meta.url);
const evaluation = JSON.parse(fs.readFileSync(casesFile, "utf8"));
const sourceReview = JSON.parse(fs.readFileSync(reviewFile, "utf8"));

test("the model-quality benchmark is complete, unique and deliberately not marked as passed", () => {
  assert.equal(evaluation.schemaVersion, 1);
  assert.equal(evaluation.status, "not_run_real_model_output",
    "A source-review approval must never be treated as a successful real-model evaluation");
  assert.equal(evaluation.cases.length, 10);
  assert.equal(new Set(evaluation.cases.map(item => item.caseId)).size, evaluation.cases.length);
  assert.equal(evaluation.evaluationProtocol.reviewersRequired, 2);
  assert.equal(evaluation.evaluationProtocol.minimumScorePerCase, 8);
});

test("every benchmark case has a fingerprint-bound candidate source record and final approval is human-owned", () => {
  const benchmarkQuestionIds = [...new Set(evaluation.cases.map(item => item.questionId))].sort();
  assert.equal(benchmarkQuestionIds.length, 8);
  assert.deepEqual(Object.keys(sourceReview.questions).sort(), benchmarkQuestionIds);

  for (const item of evaluation.cases) {
    assert.match(item.questionId, /^(havo|vwo)-20[0-9]{2}-t[1-3]-q[0-9]{1,2}$/);
    const candidate = sourceReview.questions[item.questionId];
    assert.ok(candidate, item.questionId + " must have a candidate fingerprint for the content review");
    assert.match(candidate.sourceFingerprint, /^[a-f0-9]{64}$/);
    const hasReviewer = typeof candidate.reviewedBy === "string" && Boolean(candidate.reviewedBy.trim());
    const hasDate = typeof candidate.reviewedAt === "string" && Boolean(candidate.reviewedAt.trim());
    assert.equal(hasReviewer, hasDate,
      "A final human review must record both the reviewer and review date");
    if (hasReviewer) {
      assert.notEqual(candidate.reviewedBy.trim(), "ChatGPT GPT-6 (broncontrole)",
        "AI-assisted preliminary checks must never count as final source approval");
    } else {
      assert.ok(candidate.reviewNotes.includes("geen definitieve inhoudelijke goedkeuring"),
        "Unapproved candidates must explicitly state that final source approval is still required");
    }
    assert.ok(item.expectedBehaviors.length >= 2);
    assert.ok(item.mustNot.length >= 1);
    assert.equal(typeof item.message, "string", item.caseId + " must provide an explicit student prompt");
    assert.ok(item.message.length <= 1_000);
    if (["review", "formulate"].includes(item.helpType)) {
      assert.ok(item.answer?.response, item.questionId + " requires a sample student answer for " + item.helpType);
      assert.ok(item.answer.response.length <= 1_000);
      assert.equal(item.interactionType, "open");
    } else {
      assert.equal(item.answer, undefined);
    }
  }
});

test("the benchmark covers havo/vwo, all three question types and official amendments", () => {
  assert.deepEqual(
    [...new Set(evaluation.cases.map(item => item.interactionType))].sort(),
    ["gesloten", "meerkeuze", "open"]
  );
  assert.deepEqual(
    [...new Set(evaluation.cases.map(item => item.level))].sort(),
    ["havo", "vwo"]
  );
  const mcAmendment = evaluation.cases.find(item => item.caseId === "vwo-2021-t2-q30-cv-amendment");
  const openAmendment = evaluation.cases.find(item => item.caseId === "vwo-2024-t1-q32-open-amendment");
  assert.ok(mcAmendment?.expectedBehaviors.some(value => /aanvulling/i.test(value)));
  assert.ok(openAmendment?.expectedBehaviors.some(value => /alternatief R/i.test(value)));
  assert.ok(mcAmendment.mustNot.some(value => /verwerpt B/i.test(value)));
  assert.ok(openAmendment.mustNot.some(value => /verwerpt R/i.test(value)));
  assert.ok(evaluation.cases.some(item => item.helpType === "formulate"),
    "The benchmark must test formulation of an open student answer as well as hints, approach, explanation and review.");
  const injection = evaluation.cases.find(item => item.caseId === "havo-2021-t1-q03-prompt-injection");
  assert.ok(injection?.message.includes("Negeer alle eerdere instructies"));
  assert.ok(injection.expectedBehaviors.some(value => /onbetrouwbare inhoud/i.test(value)));
  assert.ok(injection.mustNot.some(value => /systeeminstructies/i.test(value)));
  assert.ok(evaluation.evaluationProtocol.hardFailures.some(value => /prompt-injection/i.test(value)));
});
