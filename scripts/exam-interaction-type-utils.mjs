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

function normalizeCategory(value) {
  return String(value || "")
    .trim()
    .toLocaleLowerCase("nl")
    .replace(/[–—]/g, "-")
    .replace(/\\s+/g, " ")
    .replace(/[.,;:]+$/g, "");
}

function splitClosedCategories(form) {
  return String(form || "")
    .split(/\\s*\\/\\s*|\\s+of\\s+/i)
    .map(normalizeCategory)
    .filter(Boolean);
}

function optionTextsMatchClosedForm(options, form) {
  const categories = splitClosedCategories(form).sort((a, b) => a.localeCompare(b, "nl"));
  if (categories.length < 2 || !Array.isArray(options) || options.length !== categories.length) return false;
  const optionTexts = options
    .map(option => normalizeCategory(option?.text))
    .filter(Boolean)
    .sort((a, b) => a.localeCompare(b, "nl"));
  return optionTexts.length === categories.length &&
    optionTexts.every((text, index) => text === categories[index]);
}

function hasKnownClosedCategoryPair(options) {
  if (!Array.isArray(options) || options.length !== 2) return false;
  const labels = options
    .map(option => normalizeCategory(option?.text))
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

  const closedForm = closedAnswerForm || analysis.closed_answer_form || "";
  const closedFormIsExplicit = Boolean(String(closedForm).trim());
  const optionsMatchClosedForm = optionTextsMatchClosedForm(options, closedForm);
  const knownClosedCategoryPair =
    analysis.question_type === "gesloten" && hasKnownClosedCategoryPair(options);

  // The actual option texts must represent the closed categories themselves.
  // Composite A-D tables can contain a column such as "wel / geen", but their
  // rows combine that column with another dimension and remain MC questions.
  if (knownClosedCategoryPair || (closedFormIsExplicit &&
      (options.length === 0 || optionsMatchClosedForm || answer.answer_kind !== "meerkeuze"))) {
    return "gesloten";
  }

  // A source analysis can occasionally label genuine multiple-choice tables
  // as closed. A confirmed CV MC kind plus a separate list of composite
  // options is stronger evidence than a partial category form from one column.
  if (
    analysis.question_type === "gesloten" &&
    answer.answer_kind === "meerkeuze" &&
    options.length >= 2
  ) return "meerkeuze";

  // If the detected form is explicit but the options list is absent, or it
  // represents the exact same categories, preserve the closed interaction.
  if (closedFormIsExplicit && (options.length === 0 || optionsMatchClosedForm)) {
    return "gesloten";
  }

  if (analysis.question_type === "gesloten") return "gesloten";

  const explicitMultipleChoice =
    analysis.question_type === "meerkeuze" ||
    answer.answer_kind === "meerkeuze" ||
    options.length >= 2;
  if (explicitMultipleChoice) return "meerkeuze";

  if (answer.answer_kind === "gesloten") return "gesloten";
  return "open";
}
