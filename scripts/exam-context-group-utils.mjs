/**
 * Returns the complete reviewed question membership for a selected context
 * fragment. question_numbers identifies the questions visually intersecting
 * that individual image crop; context_group_question_numbers is the explicit
 * group membership for the context and is authoritative when present.
 *
 * A checked-in publication override is applied first when a legacy stitched
 * selection has a known, visually verified membership error.
 */
export function resolveContextGroupQuestionNumbers(selection, questionNumbersBySelectionId = {}) {
  if (!selection || typeof selection !== "object") return [];
  const override = selection.id ? questionNumbersBySelectionId[selection.id] : null;
  if (Array.isArray(override)) return override;
  if (Array.isArray(selection.context_group_question_numbers)) {
    return selection.context_group_question_numbers;
  }
  return Array.isArray(selection.question_numbers) ? selection.question_numbers : [];
}
