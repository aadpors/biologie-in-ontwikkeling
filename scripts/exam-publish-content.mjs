const PUBLISHED_EVIDENCE_STEPS = [
  "opgaven_analyse",
  "antwoorden",
  "relaties",
  "rubricering",
  "opgaven_fragments",
  "snippets",
  "cv_aanvulling",
  "erratum"
];

/**
 * Canonical exam projection used by both publication fingerprinting and
 * the dataset builder. Keep every content-affecting review evidence here.
 */
export function publishedExamContentFor(exam) {
  return {
    exam_key: exam.exam_key,
    metadata: exam.metadata,
    documents: exam.documents,
    steps: Object.fromEntries(
      PUBLISHED_EVIDENCE_STEPS.map(key => [
        key,
        exam.steps?.[key]?.evidence || null
      ])
    )
  };
}
