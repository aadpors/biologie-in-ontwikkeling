// Bump when publication/build logic changes can alter the public question dataset
// without changing the source exam evidence. This forces the scheduled publisher
// to rebuild and validate the checked-in exercise data after code-only fixes.
const PUBLICATION_LOGIC_REVISION = 4;

const PUBLISHED_EVIDENCE_STEPS = [
  "opgaven_analyse",
  "antwoorden",
  "relaties",
  "rubricering",
  "opgaven_fragments",
  "snippets",
  "cv_fragments",
  "supplement_fragments",
  "cv_aanvulling",
  "erratum"
];

/**
 * Canonical exam projection used by both publication fingerprinting and
 * the dataset builder. Keep every content-affecting review evidence here.
 */
export function publishedExamContentFor(exam) {
  return {
    publication_logic_revision: PUBLICATION_LOGIC_REVISION,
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
