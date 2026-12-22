/**
 * Normalize narrowly identified PDF-font glyphs in official answer text.
 * U+F02D is the recurring private-use glyph used for dash-style list markers
 * in the synchronized CvTE text extraction. Other private-use characters are
 * deliberately preserved until their meaning is established from source PDFs.
 */
export function normalizeOfficialAnswerText(value) {
  return String(value ?? "").replace(/\uF02D/g, "–");
}
