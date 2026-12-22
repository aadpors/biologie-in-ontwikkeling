/**
 * Returns the complete reviewed question membership for a selected context
 * fragment. question_numbers identifies the questions visually intersecting
 * that individual image crop; context_group_question_numbers is the explicit
 * group membership for the context and is authoritative when present.
 */
export function resolveContextGroupQuestionNumbers(selection) {
  if (!selection || typeof selection !== "object") return [];
  if (Array.isArray(selection.context_group_question_numbers)) {
    return selection.context_group_question_numbers;
  }
  return Array.isArray(selection.question_numbers) ? selection.question_numbers : [];
}
