import assert from "node:assert/strict";
import { publishedExamContentFor } from "../scripts/exam-publish-content.mjs";

const base = {
  exam_key: "exam-2019-t1",
  metadata: {level: "havo", year: 2019, period: 1},
  documents: [{filename: "HA-1018-a-19-1-c-A2.pdf", document_type: "aanvulling_correctievoorschrift"}],
  steps: {
    opgaven_analyse: {status: "complete", evidence: {questions: [{question_number: 5}]}},
    antwoorden: {status: "complete", evidence: {questions: [{question_number: 5, cv_max_points: 2}]}},
    cv_fragments: {status: "complete", evidence: {
      stitched_selections: [{id: "cv-q5", question_numbers: [5], type: "vraag", top: 100, bottom: 200}]
    }},
    supplement_fragments: {status: "complete", evidence: {
      stitched_selections: [{id: "supp-q5", question_numbers: [5], type: "vraag", top: 50, bottom: 90}]
    }},
    cv_aanvulling: {status: "complete", evidence: {
      document_sha256: "abc123",
      fragments: [{selection_id: "frag-5", action: "score_override", reviewed: true}]
    }},
    erratum: {status: "complete", evidence: {excluded_question_numbers: []}}
  }
};

const projection = publishedExamContentFor(base);
assert.equal(projection.publication_logic_revision, 4, "Publication logic changes must invalidate the scheduled rebuild fingerprint.");
assert.equal(projection.steps.cv_fragments?.stitched_selections[0]?.id, "cv-q5");
assert.equal(projection.steps.supplement_fragments?.stitched_selections[0]?.id, "supp-q5");
assert.equal(projection.steps.cv_aanvulling?.document_sha256, "abc123");
assert.equal(projection.steps.erratum?.excluded_question_numbers.length, 0);

// The publication detector and builder share this exact projection, so changes
// to the approved CV-A2 review cannot be missed by the scheduled fingerprint.
const changed = structuredClone(base);
changed.steps.cv_aanvulling.evidence.fragments[0].action = "negeren";
const changedProjection = publishedExamContentFor(changed);
assert.notDeepEqual(
  changedProjection,
  projection,
  "A changed approved CV supplement review must change the publication fingerprint input."
);
assert.deepEqual(
  publishedExamContentFor({...base, steps: {}}).steps,
  {
    opgaven_analyse: null,
    antwoorden: null,
    relaties: null,
    rubricering: null,
    opgaven_fragments: null,
    snippets: null,
    cv_fragments: null,
    supplement_fragments: null,
    cv_aanvulling: null,
    erratum: null
  },
  "All content-affecting step keys must have a stable null representation."
);

process.stdout.write("Canonical published exam content projection: passed.\n");
