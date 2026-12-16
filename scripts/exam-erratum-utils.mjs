/**
 * Shared, independently testable filtering rules for erratum exclusions.
 * The stored source records remain untouched; only publication projections
 * are filtered.
 */
export function getExcludedQuestionNumbers(exam) {
  const values = exam?.steps?.erratum?.evidence?.excluded_question_numbers || [];
  return new Set(values.filter(number =>
    Number.isInteger(number) && number > 0 && number <= 60
  ));
}

export function filterQuestionNumbers(questionNumbers, excluded) {
  return (Array.isArray(questionNumbers) ? questionNumbers : [])
    .filter(number => !excluded.has(Number(number)));
}

export function filterQuestionRecords(questions, excluded) {
  return (Array.isArray(questions) ? questions : [])
    .filter(question => !excluded.has(Number(question?.question_number)));
}
