/**
 * Resolve the learner-facing interaction for an exam question.
 *
 * A reviewed closed-answer classification has priority over two or more
 * detected alternatives. Those alternatives are categories (for example
 * "stijgen / dalen"), not labelled multiple-choice options.
 */
export function resolvePublishedInteractionType({
  analysis = {},
  answer = {},
  options = [],
  answerLetter = null,
  closedAnswerForm = null,
  override = null
} = {}) {
  if (["open", "gesloten", "meerkeuze"].includes(override)) return override;

  const explicitClosed =
    analysis.question_type === "gesloten" ||
    Boolean(String(closedAnswerForm || analysis.closed_answer_form || "").trim());
  if (explicitClosed) return "gesloten";

  // Preserve the established option-list fallback when the CV answer-kind
  // is merely "gesloten" but the source analysis supplies two or more
  // separate options. An explicit closed analysis/form above still wins.
  const explicitMultipleChoice =
    analysis.question_type === "meerkeuze" ||
    answer.answer_kind === "meerkeuze" ||
    options.length >= 2;
  if (explicitMultipleChoice) return "meerkeuze";

  if (answer.answer_kind === "gesloten") return "gesloten";
  return "open";
}
