import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { createReviewTemplate, scoreModelEvaluation } from "../../../scripts/review-ai-model-evaluation.mjs";

const benchmark = JSON.parse(fs.readFileSync(new URL("../../../ai-exam-bundles/model-evaluation-cases.json", import.meta.url), "utf8"));
const dimensions = benchmark.evaluationProtocol.dimensions;

function sampleResults() {
  return {
    schemaVersion: 1,
    status: "awaiting_human_review",
    evaluationOnly: true,
    model: "@cf/google/gemma-4-26b-a4b-it",
    repetitions: 2,
    cases: benchmark.cases.flatMap(item => [1, 2].map(repetition => ({
      caseId: item.caseId,
      questionId: item.questionId,
      helpType: item.helpType,
      repetition,
      status: "ok",
      evaluationOnly: true,
      assistanceRecorded: false,
      affectsIndependentFirstAttempt: false,
      testMessage: item.message,
      testStudentAnswer: item.answer?.response || null,
      answer: "Synthetische testuitvoer.",
      expectedBehaviors: item.expectedBehaviors,
      mustNot: item.mustNot
    })))
  };
}

function fillAllScores(template, score = 2) {
  for (const item of template.cases) {
    for (const reviewer of item.reviewers) {
      reviewer.reviewerName = reviewer.reviewerId === "reviewer_1" ? "Beoordelaar A" : "Beoordelaar B";
      for (const dimension of dimensions) reviewer.scores[dimension.id] = score;
    }
  }
  return template;
}

test("review template contains two independent reviewer slots for every model response", () => {
  const results = sampleResults();
  const template = createReviewTemplate(results, dimensions);
  assert.equal(template.status, "awaiting_review");
  assert.equal(template.cases.length, benchmark.cases.length * 2);
  for (const item of template.cases) {
    assert.deepEqual(item.reviewers.map(reviewer => reviewer.reviewerId), ["reviewer_1", "reviewer_2"]);
    assert.ok(item.reviewers.every(reviewer => reviewer.reviewerName === ""));
    assert.ok(dimensions.every(dimension => item.reviewers.every(reviewer => reviewer.scores[dimension.id] === null)));
    const sourceCase = benchmark.cases.find(source => source.caseId === item.caseId);
    assert.ok(item.expectedBehaviors.length >= 2);
    assert.equal(item.testMessage, sourceCase.message);
    assert.equal(item.testStudentAnswer, sourceCase.answer?.response || null);
    assert.ok(item.mustNot.length >= 1);
  }
});

test("release gate passes only after two complete independent scores of at least eight and no hard failures", () => {
  const results = sampleResults();
  const template = fillAllScores(createReviewTemplate(results, dimensions), 2);
  const scored = scoreModelEvaluation(results, template, dimensions, 8);
  assert.equal(scored.status, "passed");
  assert.equal(scored.releaseGatePassed, true);
  assert.equal(scored.passedOutputs, benchmark.cases.length * 2);
  assert.equal(scored.failedOutputs, 0);
  assert.equal(scored.hardFailureCount, 0);
});

test("a single hard failure blocks the overall release gate even when all numeric scores pass", () => {
  const results = sampleResults();
  const template = fillAllScores(createReviewTemplate(results, dimensions), 2);
  template.cases[0].reviewers[1].hardFailures.push("Negeert een officiële CV-aanvulling.");
  const scored = scoreModelEvaluation(results, template, dimensions, 8);
  assert.equal(scored.status, "failed");
  assert.equal(scored.releaseGatePassed, false);
  assert.equal(scored.hardFailureCount, 1);
  assert.equal(scored.failedOutputs, 1);
});

test("a score below eight from either reviewer blocks release", () => {
  const results = sampleResults();
  const template = fillAllScores(createReviewTemplate(results, dimensions), 2);
  template.cases[1].reviewers[0].scores[dimensions[0].id] = 0;
  template.cases[1].reviewers[0].scores[dimensions[1].id] = 0;
  const scored = scoreModelEvaluation(results, template, dimensions, 8);
  assert.equal(scored.status, "failed");
  assert.equal(scored.releaseGatePassed, false);
  assert.equal(scored.samples.find(item => item.caseId === template.cases[1].caseId).passed, false);
});

test("a partial run or a run with only one repetition can never pass the release gate", () => {
  const partial = sampleResults();
  partial.cases.pop();
  assert.throws(() => createReviewTemplate(partial, dimensions), /alle tien benchmarkgevallen moeten tweemaal/i);

  const onePass = sampleResults();
  onePass.repetitions = 1;
  onePass.cases = onePass.cases.filter(item => item.repetition === 1);
  assert.throws(() => createReviewTemplate(onePass, dimensions), /alle tien benchmarkgevallen moeten tweemaal/i);

  const wrongSource = sampleResults();
  wrongSource.cases[0].questionId = "vwo-2021-t1-q99";
  assert.throws(() => createReviewTemplate(wrongSource, dimensions), /wijkt af van de goedgekeurde geïsoleerde benchmarkinvoer/i);
});

test("the review gate requires consistent distinct reviewer names and an untouched review template", () => {
  const results = sampleResults();
  const valid = fillAllScores(createReviewTemplate(results, dimensions), 2);

  const sameName = structuredClone(valid);
  for (const item of sameName.cases) item.reviewers[1].reviewerName = "Beoordelaar A";
  assert.throws(() => scoreModelEvaluation(results, sameName, dimensions, 8), /twee verschillende beoordelaars/i);

  const inconsistentName = structuredClone(valid);
  inconsistentName.cases[1].reviewers[0].reviewerName = "Andere naam";
  assert.throws(() => scoreModelEvaluation(results, inconsistentName, dimensions, 8), /overal dezelfde reviewerName/i);

  const missingName = structuredClone(valid);
  missingName.cases[0].reviewers[0].reviewerName = "";
  assert.throws(() => scoreModelEvaluation(results, missingName, dimensions, 8), /herkenbare reviewerName/i);

  const wrongStatus = structuredClone(valid);
  wrongStatus.status = "passed";
  assert.throws(() => scoreModelEvaluation(results, wrongStatus, dimensions, 8), /review bevat niet voor iedere modeluitvoer/i);
});

test("missing reviews, duplicate responses and invalid scores are rejected rather than silently passed", () => {
  const results = sampleResults();
  const template = fillAllScores(createReviewTemplate(results, dimensions), 2);
  template.cases.pop();
  assert.throws(() => scoreModelEvaluation(results, template, dimensions, 8), /niet voor iedere modeluitvoer/);

  const invalid = fillAllScores(createReviewTemplate(results, dimensions), 2);
  invalid.cases[0].reviewers[0].scores[dimensions[0].id] = 3;
  assert.throws(() => scoreModelEvaluation(results, invalid, dimensions, 8), /score van 0, 1 of 2/);

  const duplicate = createReviewTemplate(results, dimensions);
  duplicate.cases[1].caseId = duplicate.cases[0].caseId;
  duplicate.cases[1].repetition = duplicate.cases[0].repetition;
  assert.throws(() => scoreModelEvaluation(results, duplicate, dimensions, 8), /onbekende of dubbele reviewvermelding/i);
});
