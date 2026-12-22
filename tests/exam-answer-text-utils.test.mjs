import test from "node:test";
import assert from "node:assert/strict";
import { normalizeOfficialAnswerText } from "../scripts/exam-answer-text-utils.mjs";

test("converts the identified private-use list and mathematical glyphs", () => {
  const glyph = code => String.fromCodePoint(code);
  const source = [
    "Opsomming: " + glyph(0xF02D) + " punt",
    "2 " + glyph(0xF0E0) + " 60 = 120 " + glyph(0xF0B4) + " uitkomst",
    "p " + glyph(0xF02B) + " 2pq; " + glyph(0xF044) + "c / " + glyph(0xF044) + "x",
    "• rond bolletje"
  ].join("\n");
  assert.equal(
    normalizeOfficialAnswerText(source),
    [
      "Opsomming: – punt",
      "2 × 60 = 120 → uitkomst",
      "p + 2pq; Δc / Δx",
      "• rond bolletje"
    ].join("\n")
  );
});

test("preserves unrelated private-use characters until their meaning is verified", () => {
  const source = "A" + String.fromCodePoint(0xF020) + "B";
  assert.equal(normalizeOfficialAnswerText(source), source);
});

test("accepts nullish input as an empty string", () => {
  assert.equal(normalizeOfficialAnswerText(null), "");
  assert.equal(normalizeOfficialAnswerText(undefined), "");
});
