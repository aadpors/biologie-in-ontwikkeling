import test from "node:test";
import assert from "node:assert/strict";
import { resolveCorrectAnswerLetters } from "../scripts/exam-correct-answer-utils.mjs";

test("keeps a standard single-letter multiple-choice answer", () => {
  assert.deepEqual(resolveCorrectAnswerLetters("D", "meerkeuze"), ["D"]);
});

test("extracts a second answer only from explicit supplement wording", () => {
  const cv = "D\n\nAanvulling: naast antwoord D ook voor antwoord B twee scorepunten toekennen.\nToelichting: kandidaat kan voor B kiezen.";
  assert.deepEqual(resolveCorrectAnswerLetters(cv, "meerkeuze"), ["D", "B"]);
});

test("does not mistake explanatory letters for extra correct answers", () => {
  const cv = "D\n\nToelichting: kandidaat kan bij vraag 30 voor alternatief B kiezen.";
  assert.deepEqual(resolveCorrectAnswerLetters(cv, "meerkeuze"), ["D"]);
});

test("does not parse open or closed response keys as MC choices", () => {
  assert.deepEqual(resolveCorrectAnswerLetters("D", "open"), []);
  assert.deepEqual(resolveCorrectAnswerLetters("1 D\n2 B", "gesloten"), []);
});
