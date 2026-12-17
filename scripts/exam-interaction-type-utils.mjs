/**
 * Resolve the learner-facing interaction for an exam question.
 *
 * A reviewed closed-answer classification has priority over two or more
 * detected alternatives. Those alternatives are categories (for example
 * "stijgen / dalen"), not labelled multiple-choice options.
 */
const KNOWN_CLOSED_BINARY_CATEGORIES = new Set([
  "dalen|stijgen",
  "afnemen|toenemen",
  "hoger|lager",
  "ja|nee",
  "juist|onjuist",
  "niet|wel",
  "aangeboren|verworven",
  "periode a|periode b"
]);

function hasKnownClosedCategoryPair(options) {
  if (!Array.isArray(options) || options.length !== 2) return false;
  const labels = options
    .map(option => String(option?.text || "").trim().toLocaleLowerCase("nl"))
    .filter(Boolean)
    .sort((a, b) => a.localeCompare(b, "nl"));
  return labels.length === 2 && KNOWN_CLOSED_BINARY_CATEGORIES.has(labels.join("|"));
}

export function resolvePublishedInteractionType({
  analysis = {},
  answer = {},
  options = [],
  answerLetter = null,
  closedAnswerForm = null,
  override = null
} = {}) {
  if (["open", "gesloten", "meerkeuze"].includes(override)) return override;

  const closedFormIsExplicit =
    Boolean(String(closedAnswerForm || analysis.closed_answer_form || "").trim());

  // A reviewed closed answer form (or a recognized binary category pair such
  // as stijgen/dalen) identifies response categories even when the answer key
  // contains an accidental A/B label.
  if (closedFormIsExplicit ||
      (analysis.question_type === "gesloten" && hasKnownClosedCategoryPair(options))) {
    return "gesloten";
  }

  // A source analysis can occasionally label genuine multiple-choice tables
  // as closed. A confirmed CV MC kind plus a separate option list is stronger
  // evidence, provided there is no explicit closed form/category pair above.
  if (
    analysis.question_type === "gesloten" &&
    answer.answer_kind === "meerkeuze" &&
    options.length >= 2
  ) return "meerkeuze";

  if (analysis.question_type === "gesloten") return "gesloten";

  const explicitMultipleChoice =
    analysis.question_type === "meerkeuze" ||
    answer.answer_kind === "meerkeuze" ||
    options.length >= 2;
  if (explicitMultipleChoice) return "meerkeuze";

  if (answer.answer_kind === "gesloten") return "gesloten";
  return "open";
}
