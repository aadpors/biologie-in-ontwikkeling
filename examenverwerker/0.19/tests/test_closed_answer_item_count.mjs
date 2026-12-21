import assert from "node:assert/strict";
import {
  resolveClosedAnswerItemCount,
  resolveClosedAnswerGrading
} from "../../../scripts/exam-closed-answer-utils.mjs";

// A teacher-reviewed count always takes precedence over inferred evidence.
assert.equal(resolveClosedAnswerItemCount({
  questionId: "havo-2024-t1-q01",
  numberRange: "1-4",
  numberRangeSource: "PDF-tekst",
  answerText: "1 stijgt\n2 daalt",
  reviewedOverride: 3
}), 3);

// Only explicit PDF/OCR ranges are used as source evidence.
assert.equal(resolveClosedAnswerItemCount({
  questionId: "vwo-2025-t1-q12",
  numberRange: "1-4",
  numberRangeDetected: true
}), 4);
assert.equal(resolveClosedAnswerItemCount({
  questionId: "vwo-2025-t1-q13",
  numberRange: "1-3",
  numberRangeSource: "lokale OCR"
}), 3);

// The standard fallback range 1-1 is not treated as evidence for one item.
// A complete sequential list in the official CV can independently establish it.
assert.equal(resolveClosedAnswerItemCount({
  questionId: "havo-2024-t2-q05",
  numberRange: "1-1",
  numberRangeSource: "standaard 1-1",
  answerText: "1 stijgt\n2 blijft gelijk\n3 daalt"
}), 3);

// Complete labelled answer rows are also countable using the same structure
// accepted by the official-answer parser.
assert.equal(resolveClosedAnswerItemCount({
  questionId: "vwo-2024-t2-q07",
  answerText: "A: stijgen\nB: gelijk blijven\nC: dalen"
}), 3);

// Non-one-based ranges are deliberately not coerced into 1..N answer rows.
assert.throws(
  () => resolveClosedAnswerItemCount({
    questionId: "vwo-2024-t2-q08",
    numberRange: "4-6",
    numberRangeSource: "PDF-tekst"
  }),
  /vwo-2024-t2-q08.*vraagbereik=4-6/
);

// Missing information is surfaced with the exact question and fields; no
// answer key or score distribution is guessed.
assert.throws(
  () => resolveClosedAnswerGrading({
    questionId: "havo-2024-t1-q09",
    answerText: "",
    answerForm: "juist / onjuist",
    itemCount: null,
    maxPoints: null
  }),
  /havo-2024-t1-q09.*aantal antwoordonderdelen.*maximumscore.*aantal=null.*maximumscore=null/
);

console.log("Closed-answer item-count evidence tests succeeded.");
