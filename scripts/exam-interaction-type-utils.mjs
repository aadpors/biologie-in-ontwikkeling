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

  const closedFormIsExplicit =
    Boolean(String(closedAnswerForm || analysis.closed_answer_form || "").trim());

  // A complete, reviewed closed answer form (for example stijgen / dalen)
  // identifies response categories, even when the CV extractor has produced
  // a stray A-F answer label.
  if (closedFormIsExplicit) return "gesloten";

  // The source question analysis can occasionally misclassify real MC tables
  // as closed. A verified CV MC kind, a single-letter key and multiple source
  // options together are stronger evidence for real A-F multiple choice.
  if (
    analysis.question_type === "gesloten" &&
    answer.answer_kind === "meerkeuze" &&
    /^[A-F]$/i.test(String(answerLetter || "")) &&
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
