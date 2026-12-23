/**
 * Build the reading order for context fragments and visible exam questions.
 *
 * The complete question list is deliberately used when questions are filtered
 * or a teacher shares only part of a context. Fragments belonging to hidden
 * questions therefore keep their original place instead of jumping to the top.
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
    unmatchedAtStart = false
  } = {}) {
    const visibleIds = new Set(visibleQuestionIds);
    const emittedFragments = new Set();
    const leadingFragments = [];
    const sequence = [];
    const trailingFragments = [];

    for (const question of questions) {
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

      if (visibleIds.has(question.id)) {
        sequence.push({ type: "question", questionId: question.id });
      }
    }

    for (const [fragmentIndex, fragment] of fragments.entries()) {
      if (emittedFragments.has(fragmentIndex)) continue;
      emittedFragments.add(fragmentIndex);
      const questionNumbers = Array.isArray(fragment?.questionNumbers)
        ? fragment.questionNumbers.map(Number).filter(Number.isFinite)
        : [];

      if (unmatchedAtStart || questionNumbers.length === 0) {
        leadingFragments.push({ type: "context", fragmentIndex });
      } else {
        // A fragment linked to a question outside this group's question list is
        // exceptional; keep it visible without moving it ahead of earlier items.
        trailingFragments.push({ type: "context", fragmentIndex });
      }
    }

    return [...leadingFragments, ...sequence, ...trailingFragments];
  };
});
