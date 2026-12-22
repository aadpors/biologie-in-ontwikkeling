import test from "node:test";
import assert from "node:assert/strict";
import { normalizeOfficialAnswerText } from "../scripts/exam-answer-text-utils.mjs";

test("converts the recurring private-use dash glyph into a readable list marker", () => {
  const source = "Voorbeelden:\n\uF02D  eerste punt\n\uF02D tweede punt\n• gewoon bolletje";
  assert.equal(
    normalizeOfficialAnswerText(source),
    "Voorbeelden:\n–  eerste punt\n– tweede punt\n• gewoon bolletje"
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
