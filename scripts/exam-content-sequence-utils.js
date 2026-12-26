/**
 * Build the reading order for context fragments and visible exam questions.
 *
 * The complete context-group membership is used when questions are filtered
 * or a teacher shares only part of a context. Fragments linked only to hidden
 * questions are omitted instead of appearing after the last visible question.
 */
(function (root, factory) {
  const buildExamContentSequence = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = { buildExamContentSequence };
  } else {
    root.BioScopeExamContentSequence = { buildExamContentSequence };
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  return function buildExamContentSequence({
    questions = [],
    visibleQuestionIds = [],
    fragments = [],
    unmatchedAtStart = false,
    groupQuestionNumbers = questions.map(question => question.number)
  } = {}) {
    const visibleIds = new Set(visibleQuestionIds);
    const groupQuestionNumberSet = new Set(
      (Array.isArray(groupQuestionNumbers) ? groupQuestionNumbers : [])
        .map(Number)
        .filter(Number.isFinite)
    );
    const emittedFragments = new Set();
    const leadingFragments = [];
    const sequence = [];
    const trailingFragments = [];

    for (const question of questions) {
      if (!visibleIds.has(question.id)) continue;

      for (const [fragmentIndex, fragment] of fragments.entries()) {
        if (emittedFragments.has(fragmentIndex)) continue;
        const questionNumbers = Array.isArray(fragment?.questionNumbers)
          ? fragment.questionNumbers.map(Number).filter(Number.isFinite)
          : [];
        if (questionNumbers.includes(Number(question.number))) {
          emittedFragments.add(fragmentIndex);
          sequence.push({ type: "context", fragmentIndex });
        }
      }

      sequence.push({ type: "question", questionId: question.id });
    }

    for (const [fragmentIndex, fragment] of fragments.entries()) {
      if (emittedFragments.has(fragmentIndex)) continue;
      emittedFragments.add(fragmentIndex);
      const questionNumbers = Array.isArray(fragment?.questionNumbers)
        ? fragment.questionNumbers.map(Number).filter(Number.isFinite)
        : [];

      // This fragment belongs to a question in the complete context group, but
      // none of those questions is visible in the current selection.
      if (questionNumbers.some(number => groupQuestionNumberSet.has(number))) continue;

      if (unmatchedAtStart || questionNumbers.length === 0) {
        leadingFragments.push({ type: "context", fragmentIndex });
      } else {
        // A fragment linked only to questions outside this group is exceptional;
        // keep it visible without moving it ahead of earlier items.
        trailingFragments.push({ type: "context", fragmentIndex });
      }
    }

    return [...leadingFragments, ...sequence, ...trailingFragments];
  };
});
