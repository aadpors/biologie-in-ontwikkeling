function normalizeSearchText(value) {
  return String(value ?? "")
    .toLocaleLowerCase("nl")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim()
    .replace(/\s+/g, " ");
}

function matchesQuestion(question, filters) {
  const classification = question.classification || {};
  if (filters.level && question.level !== filters.level) return false;
  if (filters.year && String(question.year) !== String(filters.year)) return false;
  if (filters.period && String(question.period) !== String(filters.period)) return false;
  if (filters.questionType && question.interactionType !== filters.questionType) return false;
  if (filters.theme === "__unclassified__") {
    if (classification.status === "classified" && classification.theme) return false;
  } else if (filters.theme && classification.theme !== filters.theme) {
    return false;
  }
  if (filters.concept && classification.concept !== filters.concept) return false;
  return true;
}

function questionSearchText(question) {
  const classification = question.classification || {};
  return normalizeSearchText([
    question.number,
    question.id,
    classification.theme,
    classification.concept,
    classification.end,
    question.closedAnswerForm,
    question.contextTitle
  ].join(" "));
}

/**
 * Filter question cards first, then retain only the context fragments that
 * are linked to at least one remaining question. Context-title search is
 * intentionally group-wide; a question-specific search keeps only matching
 * questions and their associated fragments.
 */
export function filterExamGroups(groups, filters = {}) {
  const search = normalizeSearchText(filters.search);
  return groups.map(group => {
    const context = group.context || {};
    const contextSearchText = normalizeSearchText([
      context.title, context.description
    ].join(" "));
    const contextMatchesSearch = Boolean(search) && contextSearchText.includes(search);
    const questions = (group.questions || []).filter(question => {
      if (!matchesQuestion(question, filters)) return false;
      if (!search || contextMatchesSearch) return true;
      // A numeric search is a question number, not a substring of the exam ID
      // (e.g. "2" must not match the year 2024 in every question ID).
      if (/^\\d+$/.test(search)) return String(question.number) === search;
      return questionSearchText(question).includes(search);
    });
    if (!questions.length) return null;

    const matchingNumbers = new Set(questions.map(question => Number(question.number)));
    const fragments = (context.fragments || []).filter(fragment => {
      const numbers = (fragment.questionNumbers || []).map(Number);
      return numbers.some(number => matchingNumbers.has(number));
    });
    return {
      ...group,
      questions,
      context: { ...context, fragments }
    };
  }).filter(Boolean);
}
