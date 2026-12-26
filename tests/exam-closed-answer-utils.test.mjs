import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {resolveClosedAnswerGrading, resolveClosedAnswerItemCount} from "../scripts/exam-closed-answer-utils.mjs";

const dataset = JSON.parse(fs.readFileSync("exam-data/bioscope-examenoefenen.json", "utf8"));
const legacyKeys = JSON.parse(fs.readFileSync("scripts/legacy-binary-answer-keys.json", "utf8")).keys;
const reviewedScoreOverrides = JSON.parse(fs.readFileSync("scripts/closed-answer-score-overrides.json", "utf8")).questions;

function legacyKeyFor(question) {
  const level = question.level === "havo" ? "ha" : "vw";
  const year = String(question.year).slice(-2);
  return legacyKeys[level + year + "t" + question.period + "-open-" + Number(question.number)] || null;
}


test("resolves closed-answer item counts from reviewed source ranges before legacy overrides", () => {
  assert.equal(resolveClosedAnswerItemCount({
    questionId: "havo-2022-t1-q27",
    answerRange: "1-3"
  }), 3);
  assert.equal(resolveClosedAnswerItemCount({
    questionId: "vwo-2022-t2-q01",
    answerRange: "1–4"
  }), 4);
  assert.equal(resolveClosedAnswerItemCount({
    questionId: "havo-2021-t1-q04",
    answerRange: null,
    reviewedOverride: 3
  }), 3);
  assert.equal(resolveClosedAnswerItemCount({
    questionId: "vwo-2023-t1-q18",
    answerRange: "1-4",
    reviewedOverride: 4
  }), 4);
});

test("rejects malformed or contradictory closed-answer item counts", () => {
  assert.throws(() => resolveClosedAnswerItemCount({
    questionId: "bad-range",
    answerRange: "0-3"
  }), /ongeldig gecontroleerd bereik/);
  assert.throws(() => resolveClosedAnswerItemCount({
    questionId: "range-override-mismatch",
    answerRange: "1-4",
    reviewedOverride: 3
  }), /wijkt af van de bestaande onderdeeloverride/);
  assert.throws(() => resolveClosedAnswerItemCount({
    questionId: "missing-range",
    answerRange: null
  }), /geen expliciet vraagbereik of gecontroleerde override/);
});

test("every published closed question has a complete, unambiguous answer key and score map", () => {
  const closed = dataset.questions.filter(question => question.interactionType === "gesloten");
  // 122 is the reviewed baseline for the earlier 21-exam dataset. Newly published historical exams may increase this count.
  assert.ok(closed.length >= 122, "De gepubliceerde dataset bevat minder gesloten vragen dan de gecontroleerde basisset.");
  for (const question of closed) {
    const grading = resolveClosedAnswerGrading({
      questionId: question.id,
      answerText: question.answerText,
      answerForm: question.closedAnswerForm,
      itemCount: question.closedAnswerItemCount,
      maxPoints: question.maxPoints,
      legacyKey: legacyKeyFor(question),
      reviewedScoreOverride: reviewedScoreOverrides[question.id] || null
    });
    assert.equal(grading.correctOptions.length, question.closedAnswerItemCount, question.id);
    assert.deepEqual(grading.correctOptions, question.closedAnswerCorrectOptions, question.id);
    assert.equal(grading.scoreMap.length, question.closedAnswerItemCount + 1, question.id);
    assert.deepEqual(grading.scoreMap, question.closedAnswerScoreMap, question.id);
    assert.equal(grading.keySource, question.closedAnswerKeySource, question.id);
    assert.equal(grading.scoreSource, question.closedAnswerScoreSource, question.id);
    if (question.closedAnswerScoreSource === "official-cv-snippet-reviewed") {
      assert.deepEqual(grading.scoreEvidence, {
        sourcePdf: reviewedScoreOverrides[question.id].source_pdf,
        page: reviewedScoreOverrides[question.id].source_page
      }, question.id);
      assert.deepEqual(question.closedAnswerScoreEvidence, grading.scoreEvidence, question.id);
    } else {
      assert.equal(question.closedAnswerScoreEvidence, undefined, question.id);
    }
  }
});

test("uses the historical CvTE key and validates it against current answer text", () => {
  const grading = resolveClosedAnswerGrading({
    questionId: "havo-2024-t1-q08",
    answerText: "1. onjuist\n2. juist\n3. juist",
    answerForm: "juist / onjuist",
    itemCount: 3,
    maxPoints: 2,
    legacyKey: {correct: ["right", "left", "left"], scoreMap: [0, 0, 1, 2]}
  });
  assert.deepEqual(grading.correctOptions, ["onjuist", "juist", "juist"]);
  assert.deepEqual(grading.scoreMap, [0, 0, 1, 2]);
  assert.equal(grading.keySource, "cvte-historical-binary-key");
});

test("parses three-option and four-option answer forms and explicit partial-credit rules", () => {
  const threeOption = resolveClosedAnswerGrading({
    questionId: "havo-2023-t2-q07",
    answerText: "1   kleiner\n2   kleiner\n3   gelijk\nindien drie nummers correct 2\nindien twee nummers correct 1\nindien minder dan twee nummers correct 0",
    answerForm: "groter / kleiner / gelijk gebleven",
    itemCount: 3,
    maxPoints: 2
  });
  assert.deepEqual(threeOption.correctOptions, ["kleiner", "kleiner", "gelijk gebleven"]);
  assert.deepEqual(threeOption.scoreMap, [0, 0, 1, 2]);

  const fourOption = resolveClosedAnswerGrading({
    questionId: "havo-2023-t2-q35",
    answerText: "1   orgaan(-niveau)\n2   molecuul(-niveau)\n3  organisme(-niveau)\n4   cel(-niveau)\nindien vier nummers correct 2\nindien drie of twee nummers correct 1\nindien minder dan twee nummers correct 0",
    answerForm: "molecuul-niveau / cel-niveau / orgaan-niveau / organisme-niveau",
    itemCount: 4,
    maxPoints: 2
  });
  assert.deepEqual(fourOption.correctOptions, ["orgaan-niveau", "molecuul-niveau", "organisme-niveau", "cel-niveau"]);
  assert.deepEqual(fourOption.scoreMap, [0, 0, 1, 1, 2]);
});

test("retains named item labels for closed questions whose CV uses names", () => {
  const grading = resolveClosedAnswerGrading({
    questionId: "havo-2026-t2-q30",
    answerText: "Isa: juist\nKate: onjuist\nMounir: juist\nindien drie correct 2\nindien twee correct 1\nindien minder dan twee correct 0",
    answerForm: "juist / onjuist",
    itemCount: 3,
    maxPoints: 2
  });
  assert.deepEqual(grading.itemLabels, ["Isa", "Kate", "Mounir"]);
  assert.deepEqual(grading.correctOptions, ["juist", "onjuist", "juist"]);
});

test("requires an explicit or reviewed CV score map when the CV text contains no score rules", () => {
  assert.throws(() => resolveClosedAnswerGrading({
    questionId: "new-question-without-score-review",
    answerText: "1. juist\n2. onjuist\n3. juist",
    answerForm: "juist / onjuist",
    itemCount: 3,
    maxPoints: 2
  }), /geen gecontroleerde scoreverdeling/);
  const reviewed = resolveClosedAnswerGrading({
    questionId: "reviewed-question",
    answerText: "1. juist\n2. onjuist\n3. juist",
    answerForm: "juist / onjuist",
    itemCount: 3,
    maxPoints: 2,
    reviewedScoreOverride: {
      itemCount: 3,
      maxPoints: 2,
      scoreMap: [0, 0, 1, 2],
      source: "official-cv-snippet-reviewed",
      reviewed: true,
      source_pdf: "https://www.examenblad.nl/system/files/2023/ex2023/HA-1018-a-23-1-c.pdf",
      source_page: 11,
      evidence: "CvTE beoordelingsmodel, vraag 36, pagina 11; gecontroleerd 2026-12-20."
    }
  });
  assert.deepEqual(reviewed.scoreMap, [0, 0, 1, 2]);
  assert.equal(reviewed.scoreSource, "official-cv-snippet-reviewed");
});

test("validates the newly reviewed official score maps for the remaining 2021-2022 havo questions", () => {
  const cases = [
    {id:"havo-2021-t2-q04",answerText:"1. onjuist\\n2. juist\\n3. juist",answerForm:"juist / onjuist",itemCount:3,correct:["onjuist","juist","juist"],scoreMap:[0,0,1,2],sourcePage:5,sourcePdf:"https://www.examenblad.nl/system/files/2021/ex2021/HA-1018-a-21-2-c.pdf"},
    {id:"havo-2021-t2-q13",answerText:"1. niet\\n2. niet\\n3. niet",answerForm:"wel / niet",itemCount:3,correct:["niet","niet","niet"],scoreMap:[0,0,1,2],sourcePage:7,sourcePdf:"https://www.examenblad.nl/system/files/2021/ex2021/HA-1018-a-21-2-c.pdf"},
    {id:"havo-2021-t2-q14",answerText:"1. wel\\n2. wel\\n3. niet\\n4. wel\\n5. niet",answerForm:"wel / niet",itemCount:5,correct:["wel","wel","niet","wel","niet"],scoreMap:[0,0,0,1,1,2],sourcePage:7,sourcePdf:"https://www.examenblad.nl/system/files/2021/ex2021/HA-1018-a-21-2-c.pdf"},
    {id:"havo-2022-t2-q02",answerText:"1. juist\\n2. onjuist\\n3. juist",answerForm:"juist / onjuist",itemCount:3,correct:["juist","onjuist","juist"],scoreMap:[0,0,1,2],sourcePage:5,sourcePdf:"https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf"},
    {id:"havo-2022-t2-q07",answerText:"1. wel\\n2. wel\\n3. niet",answerForm:"wel / niet",itemCount:3,correct:["wel","wel","niet"],scoreMap:[0,0,1,2],sourcePage:6,sourcePdf:"https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf"},
    {id:"havo-2022-t2-q08",answerText:"1. onjuist\\n2. onjuist\\n3. juist",answerForm:"juist / onjuist",itemCount:3,correct:["onjuist","onjuist","juist"],scoreMap:[0,0,1,2],sourcePage:6,sourcePdf:"https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf"},
    {id:"havo-2022-t2-q16",answerText:"1. juist\\n2. juist\\n3. onjuist",answerForm:"juist / onjuist",itemCount:3,correct:["juist","juist","onjuist"],scoreMap:[0,0,1,2],sourcePage:7,sourcePdf:"https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf"},
    {id:"havo-2022-t2-q30",answerText:"1. onjuist\\n2. onjuist\\n3. juist",answerForm:"juist / onjuist",itemCount:3,correct:["onjuist","onjuist","juist"],scoreMap:[0,0,1,2],sourcePage:9,sourcePdf:"https://www.examenblad.nl/system/files/2022/ex2022/HA-1018-a-22-2-c.pdf"},
    {id:"havo-2021-t3-q10",answerText:"1. niet\\n2. niet\\n3. wel",answerForm:"wel / niet",itemCount:3,correct:["niet","niet","wel"],scoreMap:[0,0,1,2],sourcePage:6,sourcePdf:"https://www.examenblad.nl/system/files/2021/ex2021/HA-1018-a-21-3-c.pdf"},
    {id:"havo-2021-t3-q24",answerText:"1. niet\\n2. niet\\n3. wel\\n4. wel",answerForm:"wel / niet",itemCount:4,correct:["niet","niet","wel","wel"],scoreMap:[0,0,0,1,2],sourcePage:8,sourcePdf:"https://www.examenblad.nl/system/files/2021/ex2021/HA-1018-a-21-3-c.pdf"}
  ];

  assert.equal(cases.length, 10, "Alle tien ontbrekende scorekaarten moeten expliciet worden getest");
  for (const sample of cases) {
    const override = reviewedScoreOverrides[sample.id];
    assert.ok(override, sample.id + ": officiële scorekaart ontbreekt");
    assert.equal(override.reviewed, true, sample.id);
    assert.equal(override.source, "official-cv-snippet-reviewed", sample.id);
    assert.equal(override.itemCount, sample.itemCount, sample.id);
    assert.equal(override.maxPoints, 2, sample.id);
    assert.deepEqual(override.scoreMap, sample.scoreMap, sample.id);
    assert.equal(override.source_pdf, sample.sourcePdf, sample.id);
    assert.equal(override.source_page, sample.sourcePage, sample.id);
    assert.match(override.evidence, new RegExp("gedrukte pagina " + sample.sourcePage), sample.id);

    const grading = resolveClosedAnswerGrading({
      questionId: sample.id,
      answerText: sample.answerText,
      answerForm: sample.answerForm,
      itemCount: sample.itemCount,
      maxPoints: 2,
      reviewedScoreOverride: override
    });
    assert.deepEqual(grading.correctOptions, sample.correct, sample.id);
    assert.deepEqual(grading.scoreMap, sample.scoreMap, sample.id);
    assert.equal(grading.scoreSource, "official-cv-snippet-reviewed", sample.id);
    assert.deepEqual(grading.scoreEvidence, {sourcePdf:sample.sourcePdf,page:sample.sourcePage}, sample.id);
  }
});

test("fails closed when the key, option mapping, or score rules are ambiguous", () => {
  assert.throws(() => resolveClosedAnswerGrading({
    questionId: "bad-key",
    answerText: "1. onbekend\n2. juist\n3. onjuist",
    answerForm: "juist / onjuist",
    itemCount: 3,
    maxPoints: 2
  }), /kan niet eenduidig worden gekoppeld/);

  assert.throws(() => resolveClosedAnswerGrading({
    questionId: "bad-score",
    answerText: "1. juist\n2. onjuist\n3. juist\nindien drie nummers correct 2",
    answerForm: "juist / onjuist",
    itemCount: 3,
    maxPoints: 2
  }), /dekt niet ieder mogelijk aantal/);
});
