/**
 * Normalize narrowly identified private-use glyphs found in synchronized
 * official correction models. Each mapping is supported by its recurring
 * mathematical/list context in the source text. Unknown private-use glyphs
 * are intentionally preserved until their meaning is established.
 */
const OFFICIAL_ANSWER_GLYPHS = new Map([
  ["\uF02D", "–"], // list dash
  ["\uF0E0", "×"], // multiplication
  ["\uF0B4", "→"], // result/transition arrow
  ["\uF044", "Δ"], // Greek delta in delta notation
  ["\uF02B", "+"]  // plus in algebraic expressions
]);

const KNOWN_GLYPH_PATTERN = /[\uF02D\uF0E0\uF0B4\uF044\uF02B]/g;

export function normalizeOfficialAnswerText(value) {
  return String(value ?? "").replace(KNOWN_GLYPH_PATTERN, glyph => OFFICIAL_ANSWER_GLYPHS.get(glyph));
}
