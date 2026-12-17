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
    answer.answer_kind === "gesloten" ||
    Boolean(String(closedAnswerForm || analysis.closed_answer_form || "").trim());
  if (explicitClosed) return "gesloten";

  const explicitMultipleChoice =
    analysis.question_type === "meerkeuze" ||
    answer.answer_kind === "meerkeuze" ||
    options.length >= 2 ||
    (answer.answer_kind === "meerkeuze" && Boolean(answerLetter));
  if (explicitMultipleChoice) return "meerkeuze";

  return "open";
}
