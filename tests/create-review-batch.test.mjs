import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { buildReviewBatch, chooseAutomaticReviewLane, updateExamPriorityQueue } from "../scripts/create-review-batch.mjs";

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
        fragments: [{ id: "auto-context-before-p1-q1", order: 1, pageNumber: 1 }]
      },
      question: { id, number: index + 1, interactionType: "open", classification: { programmes: { current: { endterm_code: "O1" }, from2029: { endterm_id: "ET25" } } } },
      officialAssessment: { answerText: "CV " + (index + 1), maxPoints: 1 },
      sources: [{ type: "correctievoorschrift", label: "CV", url: "https://example.test/cv.pdf" }],
      images: [
        { kind: "context", alt: "Contextfragment 1", url: "https://example.test/context.png", sha256: hash("ctx"), contentType: "image/png" },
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

function build(data, lane, limit = 8, priorityExamKeys = []) {
  return buildReviewBatch({
    lane,
    limit,
    manifest: data.manifest,
    binasProgress: data.binasProgress,
    rubric: data.rubric,
    priorityExamKeys,
    bundleDirectory: "ai-exam-bundles",
    createdAt: "2026-12-24T12:00:00.000Z",
    bundleReader(_directory, relativePath) {
      return data.bundles[relativePath];
    }
  });
}

test("shared context group merges every context fragment and explicit question scopes", () => {
  const data = fixture();
  const firstId = "havo-2022-t1-q01";
  const firstEntry = data.manifest.questions[firstId];
  const firstBundle = data.bundles[firstEntry.bundlePath];
  firstBundle.context.fragments.push({
    id: "fragment-manually-selected-p2",
    title: "Handmatig geselecteerde context",
    order: 3,
    pageNumber: 2,
    questionNumbers: [1]
  });
  firstEntry.bundleSha256 = digest(JSON.stringify(firstBundle, null, 2) + "\n");

  const secondId = "havo-2022-t1-q02";
  const secondEntry = data.manifest.questions[secondId];
  const secondBundle = data.bundles[secondEntry.bundlePath];
  secondBundle.context.fragments.push({
    id: "auto-context-before-p3-q2",
    title: "Tweede contextfragment",
    order: 2,
    pageNumber: 3
  });
  secondBundle.context.fragments.push({
    id: "fragment-manually-selected-p2",
    title: "Handmatig geselecteerde context",
    order: 3,
    pageNumber: 2,
    questionNumbers: [2]
  });
  secondBundle.images.push({
    kind: "context",
    alt: "Contextfragment 2",
    url: "https://example.test/context-2.png",
    sha256: hash("ctx-2"),
    contentType: "image/png"
  });
  const serialized = JSON.stringify(secondBundle, null, 2) + "\n";
  secondEntry.bundleSha256 = digest(serialized);

  const result = build(data, "syllabus");
  const sharedGroup = result.groups.find(group => group.context.id === "shared-context");
  assert.ok(sharedGroup);
  assert.deepEqual(sharedGroup.context.fragments.map(fragment => fragment.order), [1, 2, 3]);
  assert.deepEqual(
    sharedGroup.context.fragments.find(fragment => fragment.id === "fragment-manually-selected-p2").questionNumbers,
    [1, 2],
    "Question-specific manual context scope must be unioned when the group merges source bundles."
  );
  assert.equal(sharedGroup.context.questionNumbers.includes(1), true);
  assert.equal(sharedGroup.context.questionNumbers.includes(2), true);
  assert.equal(sharedGroup.contextImages.length, 2);
  assert.ok(sharedGroup.contextImages.some(image => image.alt === "Contextfragment 2"));
});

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

test("BiNaS queue selects unresolved hint drafts but skips validated and completed no-BiNaS decisions", () => {
  const data = fixture();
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

test("no-BiNaS records with draft hints are queued once, then skipped after Cloudflare records the review", () => {
  const data = fixture();
  const id = "havo-2022-t1-q02";
  data.binasProgress.questions[id].status = "no_binas_needed";
  data.binasProgress.questions[id].hintsStatus = "drafted";
  data.binasProgress.questions[id].reviewer = null;

  data.binasProgress.questions["havo-2022-t1-q01"].status = "validated";
  data.binasProgress.questions["havo-2022-t1-q01"].hintsStatus = "validated";
  const pending = build(data, "binas");
  assert.equal(pending.selectedQuestionCount, 1);
  assert.deepEqual(pending.groups.flatMap(group => group.questions.map(question => question.questionId)), [id]);

  data.binasProgress.questions[id].reviewer = "Cloudflare Workers AI: @cf/google/gemma-4-26b-a4b-it + @cf/qwen/qwen3.8-27b";
  const completed = build(data, "binas");
  assert.equal(completed.selectedQuestionCount, 0);
});

test("machine hint candidates and same-fingerprint control_required items are terminal in the automatic queue", () => {
  const data = fixture();
  for (const id of Object.keys(data.binasProgress.questions)) {
    data.binasProgress.questions[id].status = "machine_hints_drafted";
  }
  const result = build(data, "binas");
  assert.equal(result.selectedQuestionCount, 0);
  assert.equal(result.remainingCandidateCount, 0);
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



test("newly published exams are detected after the initial baseline and get exclusive syllabus priority", () => {
  const data = fixture();
  const baseline = updateExamPriorityQueue(null, data.manifest, data.rubric, "2026-12-26T12:00:00.000Z");
  assert.deepEqual(baseline.pendingExamKeys, []);
  assert.deepEqual(baseline.knownExamKeys, ["havo-2022-t1"]);

  const id = "vwo-2026-t1-q01";
  const fingerprint = digest("new-exam");
  const bundlePath = "questions/new-exam.json";
  const bundle = structuredClone(data.bundles["questions/q1.json"]);
  bundle.questionId = id;
  bundle.sourceFingerprint = fingerprint;
  bundle.exam = { level: "vwo", year: 2026, period: 1 };
  bundle.context = { ...bundle.context, id: "new-exam-context", title: "Nieuw examen" };
  bundle.question = { ...bundle.question, number: 1 };
  data.bundles[bundlePath] = bundle;
  data.manifest.questions[id] = {
    complete: true,
    approved: false,
    available: false,
    reviewStatus: "pending",
    sourceFingerprint: fingerprint,
    bundlePath,
    bundleSha256: digest(JSON.stringify(bundle, null, 2) + "\n")
  };
  data.manifest.generatedFrom.questionCount = 4;
  data.binasProgress.questions[id] = {
    questionId: id,
    bundleComplete: true,
    sourceFingerprint: fingerprint,
    status: "not_started",
    referenceTables: [],
    hintsStatus: "missing",
    notes: ""
  };
  data.rubric.questions.push({
    level: "vwo",
    year: 2026,
    period: 1,
    question_number: 1,
    current: { revalidation_status: "pending" }
  });

  const detected = updateExamPriorityQueue(baseline, data.manifest, data.rubric, "2026-12-26T12:05:00.000Z");
  assert.deepEqual(detected.pendingExamKeys, ["vwo-2026-t1"]);

  const prioritized = build(data, "syllabus", 8, detected.pendingExamKeys);
  assert.deepEqual(
    prioritized.groups.flatMap(group => group.questions.map(question => question.questionId)),
    [id],
    "Older pending questions must not be mixed into a newly published exam's priority batch."
  );
  assert.deepEqual(prioritized.sourceSnapshot.priorityExamKeys, ["vwo-2026-t1"]);
});

test("a new exam remains at the head of the queue until every question has an exact-fingerprint complete review", () => {
  const data = fixture();
  const baseline = updateExamPriorityQueue(null, data.manifest, data.rubric);
  const id = "vwo-2026-t1-q01";
  const fingerprint = hash("new-exam");
  data.manifest.questions[id] = {
    complete: true,
    sourceFingerprint: fingerprint,
    bundlePath: "questions/new-exam.json",
    bundleSha256: hash("new-bundle")
  };
  data.rubric.questions.push({
    level: "vwo",
    year: 2026,
    period: 1,
    question_number: 1,
    detailed_2028_review: {
      status: "control_required",
      sourceFingerprint: fingerprint,
      issues: ["official_answer_alignment_uncertain"]
    }
  });
  const queued = updateExamPriorityQueue(baseline, data.manifest, data.rubric);
  assert.deepEqual(queued.pendingExamKeys, ["vwo-2026-t1"],
    "A control-required question must keep its exam in the priority queue.");

  data.rubric.questions.at(-1).detailed_2028_review = {
    status: "complete",
    sourceFingerprint: fingerprint
  };
  const completed = updateExamPriorityQueue(queued, data.manifest, data.rubric);
  assert.deepEqual(completed.pendingExamKeys, [],
    "The priority is released only after the current source fingerprint is fully reviewed.");
});

test("a changed fingerprint in a newly added exam does not count as a completed syllabus link", () => {
  const data = fixture();
  const baseline = updateExamPriorityQueue(null, data.manifest, data.rubric);
  const id = "vwo-2026-t1-q01";
  const fingerprint = hash("new-exam");
  data.manifest.questions[id] = { complete: true, sourceFingerprint: fingerprint };
  data.rubric.questions.push({
    level: "vwo",
    year: 2026,
    period: 1,
    question_number: 1,
    detailed_2028_review: { status: "complete", sourceFingerprint: hash("stale") }
  });
  const queued = updateExamPriorityQueue(baseline, data.manifest, data.rubric);
  assert.deepEqual(queued.pendingExamKeys, ["vwo-2026-t1"]);
});

test("automatic review keeps processing syllabus and never enters the unverified BiNaS lane", () => {
  const bothPending = { syllabusPending: 100, binasPending: 80 };
  assert.equal(chooseAutomaticReviewLane(bothPending, null), "syllabus");
  assert.equal(chooseAutomaticReviewLane(bothPending, "syllabus"), "syllabus");
  assert.equal(chooseAutomaticReviewLane(bothPending, "binas"), "syllabus");
  assert.equal(chooseAutomaticReviewLane({ syllabusPending: 0, binasPending: 80 }, "syllabus"), null);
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

test("syllabus planner requeues only exact v15 50-entry longlist-cap false rejections", () => {
  const makeTrace = () => ({
    longlist: Array.from({ length: 50 }, (_, index) => ({
      rank: index + 1,
      specification_ref: `M2.3, specificatie ${index + 1}`
    })),
    primaryShortlist: [
      {
        specification_ref: "M2.3, specificatie 1",
        rationale: "Dit is de gekozen officiële specificatie uit de gegenereerde kandidatenlijst."
      },
      {
        specification_ref: "M2.3, specificatie 2",
        rationale: "Dit is een serieuze alternatieve specificatie uit dezelfde officiële lijst."
      }
    ],
    primaryFinal: { specification_ref: "M2.3, specificatie 1" }
  });

  const prepare = () => {
    const data = fixture();
    const fingerprint = data.manifest.questions["havo-2022-t1-q01"].sourceFingerprint;
    data.rubric.questions[0].detailed_2028_review = {
      status: "control_required",
      sourceFingerprint: fingerprint,
      reviewPromptVersion: 15,
      issues: ["selection_trace_longlist_invalid"],
      selectionTrace: makeTrace()
    };
    data.rubric.questions[1].detailed_2028_review = {
      status: "complete",
      sourceFingerprint: data.manifest.questions["havo-2022-t1-q02"].sourceFingerprint
    };
    data.rubric.questions[2].detailed_2028_review = {
      status: "complete",
      sourceFingerprint: data.manifest.questions["havo-2022-t1-q03"].sourceFingerprint
    };
    return data;
  };

  const eligible = prepare();
  const retried = build(eligible, "syllabus");
  assert.equal(retried.selectedQuestionCount, 1);
  assert.deepEqual(
    retried.groups.flatMap(group => group.questions.map(item => item.questionId)),
    ["havo-2022-t1-q01"]
  );

  const duplicate = prepare();
  duplicate.rubric.questions[0].detailed_2028_review.selectionTrace.longlist[49].specification_ref =
    duplicate.rubric.questions[0].detailed_2028_review.selectionTrace.longlist[48].specification_ref;
  assert.equal(build(duplicate, "syllabus").selectedQuestionCount, 0,
    "A duplicate candidate keeps the old control_required record terminal.");

  const mixed = prepare();
  mixed.rubric.questions[0].detailed_2028_review.issues.push("unknown_ce_2028_endterm_code");
  assert.equal(build(mixed, "syllabus").selectedQuestionCount, 0,
    "A substantive or additional validation error must not be hidden by this retry.");

  const missingTrace = prepare();
  delete missingTrace.rubric.questions[0].detailed_2028_review.selectionTrace;
  assert.equal(build(missingTrace, "syllabus").selectedQuestionCount, 0,
    "No stored candidate evidence means no automatic retry.");
});

test("syllabus planner requeues the exact legacy prompt failures once and records prompt versions", () => {
  const legacyIssues = [
    "primary_invalid_mastery_level",
    "primary_specification_ref_not_found_in_official_syllabus_text",
    "additional_matches_not_array",
    "primary_invalid_skill_specification_ref",
    "primary_invalid_skill_mastery_fields"
  ];
  const data = fixture();
  const id = "havo-2022-t1-q01";
  const fingerprint = data.manifest.questions[id].sourceFingerprint;
  data.rubric.questions[0].detailed_2028_review = {
    status: "control_required",
    sourceFingerprint: fingerprint,
    issues: legacyIssues
  };
  data.rubric.questions[1].detailed_2028_review = {
    status: "complete",
    sourceFingerprint: data.manifest.questions["havo-2022-t1-q02"].sourceFingerprint
  };
  data.rubric.questions[2].detailed_2028_review = {
    status: "complete",
    sourceFingerprint: data.manifest.questions["havo-2022-t1-q03"].sourceFingerprint
  };

  const legacy = build(data, "syllabus");
  assert.equal(legacy.selectedQuestionCount, 1);
  assert.deepEqual(legacy.groups.flatMap(group => group.questions.map(item => item.questionId)), [id]);

  data.rubric.questions[0].detailed_2028_review.reviewPromptVersion = 5;
  const stillLegacy = build(data, "syllabus");
  assert.equal(stillLegacy.selectedQuestionCount, 1,
    "Promptversie 5 is nog een oudere beoordeling en mag één keer opnieuw.");
  data.rubric.questions[0].detailed_2028_review.reviewPromptVersion = 6;
  const stillLegacyV6 = build(data, "syllabus");
  assert.equal(stillLegacyV6.selectedQuestionCount, 1,
    "Promptversie 6 bevat nog niet de bijlage-5-scheiding en mag opnieuw worden beoordeeld.");
  data.rubric.questions[0].detailed_2028_review.reviewPromptVersion = 7;
  const stillLegacyV7 = build(data, "syllabus");
  assert.equal(stillLegacyV7.selectedQuestionCount, 1,
    "Promptversie 7 bevat nog niet de specificatiegebonden wat/hoe-indeling en mag opnieuw worden beoordeeld.");
  data.rubric.questions[0].detailed_2028_review.reviewPromptVersion = 8;
  const stillLegacyV8 = build(data, "syllabus");
  assert.equal(stillLegacyV8.selectedQuestionCount, 1,
    "Promptversie 8 bevat nog niet de expliciete verschillen-toets en mag opnieuw worden beoordeeld.");
  data.rubric.questions[0].detailed_2028_review.reviewPromptVersion = 9;
  const stillLegacyV9 = build(data, "syllabus");
  assert.equal(stillLegacyV9.selectedQuestionCount, 1,
    "Promptversie 9 bevat nog geen controleerbaar longlist-shortlist-spoor en mag opnieuw worden beoordeeld.");
  data.rubric.questions[0].detailed_2028_review.reviewPromptVersion = 10;
  const prompt10 = build(data, "syllabus");
  assert.equal(prompt10.selectedQuestionCount, 1,
    "Promptversie 10 heeft de nieuwe retrieval- en Clef-masterypass-fixes nog niet.");
  data.rubric.questions[0].detailed_2028_review.reviewPromptVersion = 11;
  const priorV11OnlyLegacyIssues = build(data, "syllabus");
  assert.equal(priorV11OnlyLegacyIssues.selectedQuestionCount, 0,
    "v11 issues outside the three fixes in v12 are already terminal.");

  data.rubric.questions[0].detailed_2028_review.issues = [
    "selection_trace_shortlist_candidate_not_in_longlist",
    "primary_mastery_pair_not_bound_to_specification"
  ];
  const retryV11Contract = build(data, "syllabus");
  assert.equal(retryV11Contract.selectedQuestionCount, 1,
    "Only exact v11 longlist and primary-pair contract failures may be retried under v12.");
  data.rubric.questions[0].detailed_2028_review.reviewPromptVersion = 12;
  const alreadyRetried = build(data, "syllabus");
  assert.equal(alreadyRetried.selectedQuestionCount, 0,
    "The same validation issues become terminal after prompt version 12 has been tried.");

  delete data.rubric.questions[0].detailed_2028_review.reviewPromptVersion;
  data.rubric.questions[0].detailed_2028_review.issues = [...legacyIssues, "official_answer_alignment_uncertain"];
  const mixed = build(data, "syllabus");
  assert.equal(mixed.selectedQuestionCount, 0,
    "Any substantive uncertainty must keep the item in manual control.");
});

test("syllabus planner retries old uncertainty-format issues only before prompt version 11", () => {
  const data = fixture();
  const id = "havo-2022-t1-q01";
  const fingerprint = data.manifest.questions[id].sourceFingerprint;
  data.rubric.questions[0].detailed_2028_review = {
    status: "control_required",
    sourceFingerprint: fingerprint,
    reviewPromptVersion: 2,
    issues: ["syllabus_uncertainties_missing", "primary_mastery_verb_not_in_syllabus_taxonomy"]
  };
  data.rubric.questions[1].detailed_2028_review = {
    status: "complete",
    sourceFingerprint: data.manifest.questions["havo-2022-t1-q02"].sourceFingerprint
  };
  data.rubric.questions[2].detailed_2028_review = {
    status: "complete",
    sourceFingerprint: data.manifest.questions["havo-2022-t1-q03"].sourceFingerprint
  };
  const retry = build(data, "syllabus");
  assert.equal(retry.selectedQuestionCount, 1);
  data.rubric.questions[0].detailed_2028_review.reviewPromptVersion = 11;
  const terminal = build(data, "syllabus");
  assert.equal(terminal.selectedQuestionCount, 0);
});

test("syllabus planner reopens legacy AI-complete mappings once to add the longlist-shortlist trace", () => {
  const data = fixture();
  const id = "havo-2022-t1-q01";
  const fingerprint = data.manifest.questions[id].sourceFingerprint;
  data.rubric.questions[0].detailed_2028_review = {
    status: "complete",
    method: "gemma_clef_independent_review",
    reviewPromptVersion: 9,
    sourceFingerprint: fingerprint
  };
  const secondId = "havo-2022-t1-q02";
  data.rubric.questions[1].detailed_2028_review = {
    status: "complete",
    method: "gemma_clef_independent_review",
    reviewPromptVersion: 11,
    sourceFingerprint: data.manifest.questions[secondId].sourceFingerprint
  };
  const retry = build(data, "syllabus");
  assert.equal(retry.selectedQuestionCount, 1,
    "Een eerder machine-bevestigde koppeling zonder selectie-spoor moet één keer opnieuw worden beoordeeld.");

  data.rubric.questions[0].detailed_2028_review.reviewPromptVersion = 11;
  const terminal = build(data, "syllabus");
  assert.equal(terminal.selectedQuestionCount, 0,
    "Een beoordeling met het nieuwe selectie-spoor is daarna weer terminal.");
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
