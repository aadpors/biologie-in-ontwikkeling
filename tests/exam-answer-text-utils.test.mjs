import test from "node:test";
import assert from "node:assert/strict";
import { normalizeOfficialAnswerText } from "../scripts/exam-answer-text-utils.mjs";

test("converts the identified private-use list and mathematical glyphs", () => {
  const source = "Opsomming: \\uF02D punt\\n2 \\uF0E0 60 = 120 \\uF0B4 uitkomst\\np \\uF02B 2pq; \\uF044c / \\uF044x\\n• rond bolletje";
  assert.equal(
    normalizeOfficialAnswerText(source),
    "Opsomming: – punt\\n2 × 60 = 120 → uitkomst\\np + 2pq; Δc / Δx\\n• rond bolletje"
  );
});

test("preserves unrelated private-use characters until their meaning is verified", () => {
  const source = "A\uF020B\uF044C";
  assert.equal(normalizeOfficialAnswerText(source), source);
});

test("accepts nullish input as an empty string", () => {
  assert.equal(normalizeOfficialAnswerText(null), "");
  assert.equal(normalizeOfficialAnswerText(undefined), "");
});
