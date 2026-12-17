import assert from "node:assert/strict";
import { resolvePublishedInteractionType } from "../scripts/exam-interaction-type-utils.mjs";

const categoryOptions = [
  {letter: "A", text: "stijgen"},
  {letter: "B", text: "dalen"}
];

assert.equal(
  resolvePublishedInteractionType({
    analysis: {question_type: "gesloten", closed_answer_form: "stijgen / dalen"},
    answer: {answer_kind: "meerkeuze", answer_text: "A"},
    options: categoryOptions,
    answerLetter: "A"
  }),
  "gesloten",
  "A closed stijgen/dalen classification must not become A/B multiple choice."
);

assert.equal(
  resolvePublishedInteractionType({
    analysis: {question_type: "gesloten"},
    answer: {answer_kind: "meerkeuze", answer_text: "A"},
    options: categoryOptions,
    answerLetter: "A"
  }),
  "gesloten",
  "The stijgen/dalen category pair is kept closed even when the answer form was not separately serialized."
);

assert.equal(
  resolvePublishedInteractionType({
    analysis: {question_type: "gesloten"},
    answer: {answer_kind: "meerkeuze", answer_text: "D"},
    options: ["A", "B", "C", "D"].map(letter => ({letter})),
    answerLetter: "D"
  }),
  "meerkeuze",
  "A verified CV single-letter key and source options correct a false closed-type detection."
);

assert.equal(
  resolvePublishedInteractionType({
    analysis: {question_type: "gesloten"},
    answer: {answer_kind: "meerkeuze", answer_text: "A"},
    options: categoryOptions,
    answerLetter: "A",
    closedAnswerForm: "stijgen / dalen"
  }),
  "gesloten",
  "An explicit closed answer form wins over an accidental MC key."
);

assert.equal(
  resolvePublishedInteractionType({
    analysis: {},
    answer: {answer_kind: "gesloten"},
    options: categoryOptions
  }),
  "meerkeuze",
  "Without an explicit closed analysis/form, two source options keep the established multiple-choice fallback."
);

assert.equal(
  resolvePublishedInteractionType({
    analysis: {},
    answer: {answer_kind: "gesloten"},
    options: []
  }),
  "gesloten",
  "A closed CV answer kind remains closed when there is no separate option list."
);

assert.equal(
  resolvePublishedInteractionType({
    analysis: {question_type: "open"},
    answer: {answer_kind: "meerkeuze", answer_text: "A"},
    options: categoryOptions,
    closedAnswerForm: "stijgen / dalen",
    answerLetter: "A"
  }),
  "gesloten",
  "A reviewed closed-answer form also protects categories when another source field conflicts."
);

assert.equal(
  resolvePublishedInteractionType({
    analysis: {question_type: "meerkeuze"},
    answer: {answer_kind: "meerkeuze", answer_text: "D"},
    options: ["A", "B", "C", "D"].map(letter => ({letter}))
  }),
  "meerkeuze",
  "A real multiple-choice question remains multiple choice."
);

assert.equal(
  resolvePublishedInteractionType({
    analysis: {},
    answer: {},
    options: ["A", "B", "C", "D", "E", "F"].map(letter => ({letter}))
  }),
  "meerkeuze",
  "Unclassified questions with a complete A-F option set retain the existing fallback."
);

assert.equal(
  resolvePublishedInteractionType({
    analysis: {question_type: "gesloten", closed_answer_form: "stijgen / dalen"},
    override: "open",
    options: categoryOptions
  }),
  "open",
  "An explicit reviewed publication override still has the highest priority."
);

assert.equal(
  resolvePublishedInteractionType({analysis: {question_type: "open"}, answer: {}, options: []}),
  "open"
);

process.stdout.write("Published question interaction type rules: passed.\n");
