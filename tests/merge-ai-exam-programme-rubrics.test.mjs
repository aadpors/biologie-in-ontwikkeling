import test from "node:test";
import assert from "node:assert/strict";
import {mergeAiExamProgrammeRubrics} from "../scripts/merge-ai-exam-programme-rubrics.mjs";

function taxonomy() {
  return {
    programmeFrameworks: {
      havo: {
        current: {
          id: "havo-current-ce-2028",
          status: "established",
          scope: "CE",
          endterms: [
            {
              code: "M2",
              label: "M2 · Stofwisseling van de cel",
              concepts: ["M2.1 Homeostase"],
              official_codes: ["B2"],
              suggestedTheme: "Regeling en homeostase"
            },
            {
              code: "P4",
              label: "P4 · Soortvorming",
              concepts: ["P4.1 Populatie"],
              official_codes: ["F2"],
              suggestedTheme: "Ecologie en evolutie"
            }
          ]
        }
      }
    },
    rubriceringGuidance2028: {
      specificationTextByLevel: {
        havo: {
          specification_index: {
            "M2.1": {
              code: "M2.1", kind: "biology",
              rows: [{
                number: 4, mastery_level: "benoemen", mastery_verbs: ["Herkennen"],
                unmapped_action: "", requires_human_review: false
              }]
            },
            "P4.1": {
              code: "P4.1", kind: "biology",
              rows: [{
                number: 1, mastery_level: "niet_in_tabel", mastery_verbs: [],
                unmapped_action: "omschrijven", requires_human_review: true,
                human_review_reason: "Het werkwoord omschrijven staat niet in de niveautabel van paragraaf 2.4."
              }]
            }
          }
        }
      }
    }
  };
}

function aiQuestion(number) {
  const match = number === 1 ? {
    code: "M2", end: "M2 · Stofwisseling van de cel", concept: "M2.1 Homeostase",
    official_codes: ["B2"], specification_ref: "M2.1, specificatie 4",
    mastery_level: "benoemen", mastery_verb: "Herkennen", mastery_verbs: ["Herkennen"],
    requires_human_review: false, human_review_reason: "",
    theme: "Regeling en homeostase", confidence: 0.94,
    rationale: "De vraag vraagt om herkenning van de regulatie van de cel.",
    evidence: "De vraag toetst homeostase in de cel."
  } : {
    code: "P4", end: "P4 · Soortvorming", concept: "P4.1 Populatie",
    official_codes: ["F2"], specification_ref: "P4.1, specificatie 1",
    mastery_level: "niet_in_tabel", mastery_verb: "omschrijven", mastery_verbs: [],
    requires_human_review: true,
    human_review_reason: "Het werkwoord omschrijven staat niet in de niveautabel van paragraaf 2.4.",
    theme: "Ecologie en evolutie", confidence: 0.94,
    rationale: "De vraag vraagt om de betekenis van een populatie te omschrijven.",
    evidence: "De vraag vraagt wat een populatie is."
  };
  return {
    question_number: number,
    theme: match.theme,
    end: match.end,
    concept: match.concept,
    current_programme_matches: [match],
    current_programme: {
      status: "mapped", matches: [match], reason: "",
      source: "havo-current-ce-2028", reviewed: true,
      requires_human_review: match.requires_human_review,
      human_review_reason: match.human_review_reason
    }
  };
}

function sourceLearningExam({source = "ai-rubricering", questions, futureId = null, rubricStatus = "complete"} = {}) {
  const aiQuestions = questions || [aiQuestion(1), aiQuestion(2)];
  const numbers = [1, 2];
  return {
    exams: [{
      exam_key: "exam-key",
      metadata: {level: "havo", year: 2021, period: 1},
      steps: {
        opgaven_analyse: {
          status: "complete",
          evidence: {questions: numbers.map(question_number => ({question_number, extracted_text: "vraag"}))}
        },
        antwoorden: {
          status: "complete",
          evidence: {questions: numbers.map(question_number => ({question_number, answer_text: "antwoord"}))}
        },
        rubricering: {
          status: rubricStatus,
          evidence: {
            source, reviewed: true, reviewed_all_questions: true,
            rubricering_mode: "current_only",
            current_programme_id: "havo-current-ce-2028",
            future_programme_id: futureId,
            ai_revision: "rubricering-ai-v6-validated-specification-index-ce-2028",
            ai_model: "qwen3:8b",
            ai_input_fingerprint: "input-hash",
            ai_taxonomy_fingerprint: "taxonomy-hash",
            generated_at: "2026-12-23T21:00:00Z",
            questions: aiQuestions
          }
        }
      }
    }]
  };
}

function baseRubric() {
  return {
    schemaVersion: 1,
    exams: [{exam_key: "exam-key", level: "havo", year: 2021, period: 1, question_count: 2}],
    questions: [1, 2].map(question_number => ({
      id: "ha21t1-q" + String(question_number).padStart(2, "0"),
      exam_key: "exam-key", level: "havo", year: 2021, period: 1, question_number,
      current: {
        framework_id: "havo-current-ce-2028",
        endterm_code: "M2",
        endterm_label: "M2 · Stofwisseling van de cel",
        concept_code: "M2.1 Homeostase",
        previous_framework_id: "havo-current-ce-2024",
        revalidation_status: "carried_forward_from_previous_current_framework; detailed_review_against_2028_specifications_pending"
      },
      from2029: {
        status: "mapped", framework_id: "slo-havo-concept-v2-2029",
        endterm_id: "ET25", active: false, retained_for_archive: true
      },
      evidence: {question_image: "question.png"}
    }))
  };
}

test("complete AI rubricering updates current CE 2028 records and preserves archived 2029 fields", () => {
  const rubric = baseRubric();
  const archived = structuredClone(rubric.questions[0].from2029);
  const result = mergeAiExamProgrammeRubrics({
    learning: sourceLearningExam(), rubric, taxonomy: taxonomy()
  });
  const merged = result.rubric;
  assert.deepEqual(result.summary, {
    updatedExams: 1, updatedQuestions: 2, humanReviewQuestions: 1,
    fullyRevalidatedQuestions: 1, skippedLegacyExams: 0, skippedUnchangedQuestions: 0
  });
  const primary = merged.questions[0];
  assert.equal(primary.current.status, "mapped");
  assert.equal(primary.current.framework_id, "havo-current-ce-2028");
  assert.equal(primary.current.endterm_code, "M2");
  assert.equal(primary.current.official_codes[0], "B2");
  assert.equal(primary.current.specification_ref, "M2.1, specificatie 4");
  assert.equal(primary.current.mastery_level, "benoemen");
  assert.equal(primary.current.mastery_verb, "Herkennen");
  assert.equal(primary.current.revalidation_status, "reviewed_against_ce_2028_specifications");
  assert.equal(primary.current.previous_framework_id, "havo-current-ce-2024");
  assert.equal(primary.ai_revision, "rubricering-ai-v6-validated-specification-index-ce-2028");
  assert.deepEqual(primary.from2029, archived);
  assert.equal(primary.evidence.question_image, "question.png");

  const manual = merged.questions[1].current;
  assert.equal(manual.status, "mapped");
  assert.equal(manual.mastery_level, "niet_in_tabel");
  assert.equal(manual.mastery_verb, "omschrijven");
  assert.equal(manual.requires_human_review, true);
  assert.equal(manual.revalidation_status, "human_review_required");
  assert.ok(manual.human_review_reason.includes("omschrijven"));
});

test("no direct CE match is retained but marked for human review", () => {
  const noDirect = {
    question_number: 1,
    current_programme: {
      status: "no_direct_match", matches: [],
      reason: "De vraag valt niet aantoonbaar onder een afzonderlijke CE-specificatie."
    }
  };
  const result = mergeAiExamProgrammeRubrics({
    learning: sourceLearningExam({questions:[noDirect, aiQuestion(2)]}),
    rubric: baseRubric(),
    taxonomy: taxonomy()
  });
  assert.equal(result.summary.humanReviewQuestions, 2);
  assert.equal(result.rubric.questions[0].current.status, "no_direct_match");
  assert.equal(result.rubric.questions[0].current.requires_human_review, true);
  assert.equal(result.rubric.questions[0].current.revalidation_status, "human_review_required");
  assert.ok(result.rubric.questions[0].current.reason.length >= 20);
});

test("legacy-curated rubricering is not overwritten", () => {
  const rubric = baseRubric();
  const before = structuredClone(rubric);
  const result = mergeAiExamProgrammeRubrics({
    learning: sourceLearningExam({source:"legacy-curated-rubric"}),
    rubric, taxonomy: taxonomy()
  });
  assert.deepEqual(result.summary, {
    updatedExams: 0, updatedQuestions: 0, humanReviewQuestions: 0,
    fullyRevalidatedQuestions: 0, skippedLegacyExams: 1, skippedUnchangedQuestions: 0
  });
  assert.deepEqual(result.rubric, before);
});

test("incomplete AI results abort the complete merge without partial changes", () => {
  const rubric = baseRubric();
  const before = structuredClone(rubric);
  const learning = sourceLearningExam({questions:[aiQuestion(1)]});
  assert.throws(
    () => mergeAiExamProgrammeRubrics({learning, rubric, taxonomy:taxonomy()}),
    /dekken niet exact alle bronvragen/
  );
  assert.deepEqual(rubric, before);
});

test("invalid specification row aborts merge", () => {
  const learning = sourceLearningExam();
  learning.exams[0].steps.rubricering.evidence.questions[0].current_programme.matches[0].specification_ref =
    "M2.1, specificatie 99";
  assert.throws(
    () => mergeAiExamProgrammeRubrics({learning, rubric:baseRubric(), taxonomy:taxonomy()}),
    /specificatierij M2.1, specificatie 99 bestaat niet/
  );
});

test("future-programme evidence is rejected instead of imported", () => {
  const learning = sourceLearningExam({futureId:"slo-havo-concept-v2-2029"});
  assert.throws(
    () => mergeAiExamProgrammeRubrics({learning, rubric:baseRubric(), taxonomy:taxonomy()}),
    /onverwachte koppeling aan programma vanaf 2029/
  );
});
