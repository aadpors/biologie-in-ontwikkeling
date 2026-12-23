#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function fail(message) {
  throw new Error("AI-programmarubricering: " + message);
}

function expectedFrameworkId(level) {
  return level === "havo" ? "havo-current-ce-2028" :
    level === "vwo" ? "vwo-current-ce-2028" : null;
}

function validateMatch(match, level, taxonomy, framework, questionKey) {
  const code = String(match.code || "").trim();
  const term = framework.endterms.find(item => item.code === code);
  if (!term) fail(questionKey + ": onbekende CE-eindterm " + code);
  const concept = String(match.concept || "").trim();
  if (!term.concepts?.includes(concept)) {
    fail(questionKey + ": deelconcept " + concept + " hoort niet bij " + code);
  }
  if (JSON.stringify(match.official_codes || []) !== JSON.stringify(term.official_codes || [])) {
    fail(questionKey + ": officiële B-F-crosswalk wijkt af voor " + code);
  }

  const guidance = taxonomy.rubriceringGuidance2028;
  const index = guidance.specificationTextByLevel?.[level]?.specification_index || {};
  let requiresHumanReview = match.requires_human_review === true;
  let humanReviewReason = String(match.human_review_reason || "").trim();
  let masteryLevel = "";
  let masteryVerb = "";
  let masteryVerbs = [];
  let specificationRef = String(match.specification_ref || "").trim();

  if (code.startsWith("A")) {
    const entry = index[code];
    if (!entry || entry.kind !== "domain_a") fail(questionKey + ": A-specificatie " + code + " ontbreekt");
    if (specificationRef !== code) fail(questionKey + ": domein-A-specificatie moet exact " + code + " zijn");
    masteryLevel = "vaardigheid";
    masteryVerb = "n.v.t.";
    if (level === "vwo" && ["A15", "A16"].includes(code)) {
      requiresHumanReview = true;
      humanReviewReason ||= "vwo A15/A16 heeft een broninconsistentie tussen tabel 1.4 en hoofdstuk 3.";
    }
  } else {
    const conceptCode = concept.split(" ", 1)[0];
    const refMatch = specificationRef.match(/^([MOP]\d+\.\d+), specificatie (\d+)$/);
    if (!refMatch || refMatch[1] !== conceptCode) {
      fail(questionKey + ": ongeldige specificatieverwijzing " + specificationRef);
    }
    const entry = index[conceptCode];
    if (!entry || entry.kind !== "biology") fail(questionKey + ": CE-deelconcept " + conceptCode + " ontbreekt");
    const rowNumber = Number(refMatch[2]);
    const row = entry.rows.find(item => Number(item.number) === rowNumber);
    if (!row) fail(questionKey + ": specificatierij " + specificationRef + " bestaat niet");

    masteryLevel = String(row.mastery_level || "niet_in_tabel");
    masteryVerbs = Array.isArray(row.mastery_verbs) ? row.mastery_verbs.map(String) : [];
    masteryVerb = masteryVerbs.length ? masteryVerbs.join(" / ") :
      String(row.unmapped_action || "niet_in_tabel");
    if (Boolean(row.requires_human_review)) {
      requiresHumanReview = true;
      humanReviewReason ||= String(row.human_review_reason || "") ||
        "De handelingshandeling van deze CvTE-specificatierij vereist menselijke controle.";
    }
  }

  const confidence = Number(match.confidence ?? 0);
  if (!Number.isFinite(confidence) || confidence < 0 || confidence > 1) {
    fail(questionKey + ": ongeldige betrouwbaarheidswaarde");
  }
  if (confidence < 0.75) {
    requiresHumanReview = true;
    humanReviewReason ||= "AI-betrouwbaarheid ligt onder de controledrempel 0,75.";
  }
  if (requiresHumanReview && humanReviewReason.length < 20) {
    fail(questionKey + ": menselijke controle mist een inhoudelijke reden");
  }

  return {
    code,
    endterm_code: code,
    end: String(term.label || ""),
    endterm: String(term.label || ""),
    concept,
    concept_code: concept,
    official_codes: [...(term.official_codes || [])],
    specification_ref: specificationRef,
    mastery_level: masteryLevel,
    mastery_verb: masteryVerb,
    mastery_verbs: masteryVerbs,
    theme: String(match.theme || term.suggestedTheme || ""),
    confidence,
    rationale: String(match.rationale || "").trim(),
    evidence: String(match.evidence || "").trim(),
    requires_human_review: requiresHumanReview,
    human_review_reason: humanReviewReason || null,
  };
}

function mapQuestionResult(aiQuestion, level, taxonomy, framework, key, examEvidence) {
  const current = aiQuestion.current_programme;
  if (!current || typeof current !== "object") fail(key + ": current_programme ontbreekt");
  const matches = Array.isArray(current.matches) ? current.matches : [];
  const status = String(current.status || "");
  if (status === "no_direct_match") {
    const reason = String(current.reason || aiQuestion.current_no_match_reason || "").trim();
    if (reason.length < 20) fail(key + ": no_direct_match mist een inhoudelijke reden");
    if (matches.length) fail(key + ": no_direct_match mag geen eindtermmatches bevatten");
    return {
      status: "no_direct_match",
      framework_id: framework.id,
      endterm_code: null,
      endterm_label: null,
      concept_code: null,
      official_codes: [],
      specification_ref: null,
      matches: [],
      rationale: reason,
      reason,
      requires_human_review: true,
      human_review_reason: String(current.human_review_reason || reason),
      revalidation_status: "human_review_required",
      previous_framework_id: null,
      ai_revision: examEvidence.ai_revision || null,
      ai_model: examEvidence.ai_model || null,
      ai_input_fingerprint: examEvidence.ai_input_fingerprint || null,
      ai_taxonomy_fingerprint: examEvidence.ai_taxonomy_fingerprint || null,
    };
  }
  if (status !== "mapped" || !matches.length) fail(key + ": status mapped vereist ten minste één match");
  if (matches.length > 5) fail(key + ": meer dan vijf CE-eindtermmatches");

  const mappedMatches = matches.map(match => validateMatch(match, level, taxonomy, framework, key));
  const aggregateHumanReview = current.requires_human_review === true ||
    mappedMatches.some(match => match.requires_human_review);
  const primary = mappedMatches[0];
  const aggregateReason = String(current.human_review_reason || "").trim() ||
    mappedMatches.map(match => match.human_review_reason).filter(Boolean).join(" | ");
  if (aggregateHumanReview && aggregateReason.length < 20) {
    fail(key + ": geaggregeerde menselijke controle mist een reden");
  }
  return {
    status: "mapped",
    framework_id: framework.id,
    endterm_code: primary.endterm_code,
    endterm_label: primary.endterm,
    concept_code: primary.concept_code,
    official_codes: primary.official_codes,
    specification_ref: primary.specification_ref,
    mastery_level: primary.mastery_level,
    mastery_verb: primary.mastery_verb,
    mastery_verbs: primary.mastery_verbs,
    matches: mappedMatches,
    rationale: primary.rationale,
    requires_human_review: aggregateHumanReview,
    human_review_reason: aggregateReason || null,
    revalidation_status: aggregateHumanReview
      ? "human_review_required"
      : "reviewed_against_ce_2028_specifications",
    previous_framework_id: null,
    ai_revision: examEvidence.ai_revision || null,
    ai_model: examEvidence.ai_model || null,
    ai_input_fingerprint: examEvidence.ai_input_fingerprint || null,
    ai_taxonomy_fingerprint: examEvidence.ai_taxonomy_fingerprint || null,
  };
}

export function mergeAiExamProgrammeRubrics({ learning, rubric, taxonomy }) {
  if (!Array.isArray(learning?.exams) || !Array.isArray(rubric?.questions) || !Array.isArray(rubric?.exams)) {
    fail("bronbestanden hebben een ongeldige structuur");
  }
  const output = clone(rubric);
  const learningByKey = new Map(learning.exams.map(exam => [String(exam.exam_key || ""), exam]));
  const rubricByKey = new Map(output.questions.map(item => [
    String(item.exam_key) + "-" + Number(item.question_number), item
  ]));
  if (rubricByKey.size !== output.questions.length) fail("statische rubricering bevat dubbele vragen");

  const summary = {
    updatedExams: 0,
    updatedQuestions: 0,
    humanReviewQuestions: 0,
    fullyRevalidatedQuestions: 0,
    skippedLegacyExams: 0,
    skippedUnchangedQuestions: 0,
  };

  for (const [examKey, exam] of learningByKey.entries()) {
    const step = exam.steps?.rubricering;
    const evidence = step?.evidence;
    if (evidence?.source !== "ai-rubricering") {
      summary.skippedLegacyExams += 1;
      continue;
    }
    if (step.status !== "complete") fail(examKey + ": AI-rubricering is niet volledig opgeslagen");
    if (evidence.reviewed_all_questions !== true || evidence.reviewed !== true) {
      fail(examKey + ": AI-rubricering is niet als volledig gecontroleerd gemarkeerd");
    }
    const metadata = exam.metadata || {};
    const level = String(metadata.level || "").toLowerCase();
    const expectedId = expectedFrameworkId(level);
    if (!expectedId) fail(examKey + ": onbekend examenniveau " + level);
    const framework = taxonomy.programmeFrameworks?.[level]?.current;
    if (!framework || framework.id !== expectedId || framework.status !== "established" || framework.scope !== "CE") {
      fail(examKey + ": actuele CvTE CE 2028-taxonomie ontbreekt");
    }
    if (evidence.current_programme_id !== framework.id || evidence.rubricering_mode !== "current_only") {
      fail(examKey + ": AI-rubricering gebruikt niet uitsluitend het huidige CE 2028-programma");
    }
    if (evidence.future_programme_id) fail(examKey + ": onverwachte koppeling aan programma vanaf 2029");
    const analysis = exam.steps?.opgaven_analyse?.evidence?.questions || [];
    const answers = exam.steps?.antwoorden?.evidence?.questions || [];
    const expectedNumbers = [...new Set(analysis.map(q => Number(q.question_number)))].sort((a, b) => a - b);
    const answerNumbers = [...new Set(answers.map(q => Number(q.question_number)))].sort((a, b) => a - b);
    const aiQuestions = evidence.questions || [];
    const aiNumbers = aiQuestions.map(q => Number(q.question_number)).sort((a, b) => a - b);
    if (!expectedNumbers.length || JSON.stringify(expectedNumbers) !== JSON.stringify(answerNumbers) ||
        JSON.stringify(expectedNumbers) !== JSON.stringify(aiNumbers) || aiQuestions.length !== expectedNumbers.length) {
      fail(examKey + ": AI-resultaten dekken niet exact alle bronvragen en correctiemodellen");
    }

    const rubricExam = output.exams.find(item => item.exam_key === examKey);
    if (!rubricExam) fail(examKey + ": examen ontbreekt in de vaste CE-rubriceringsinventaris");
    if (rubricExam.level !== level || Number(rubricExam.year) !== Number(metadata.year) ||
        Number(rubricExam.period) !== Number(metadata.period)) {
      fail(examKey + ": examenmetadata wijkt af van de vaste rubriceringsinventaris");
    }
    let examUpdated = false;
    for (const aiQuestion of aiQuestions) {
      const questionNumber = Number(aiQuestion.question_number);
      const key = examKey + "-" + questionNumber;
      const record = rubricByKey.get(key);
      if (!record) fail(key + ": vraag ontbreekt in de vaste rubriceringsinventaris");
      const next = mapQuestionResult(aiQuestion, level, taxonomy, framework, key, evidence);
      const oldCurrent = record.current || {};
      next.previous_framework_id = oldCurrent.previous_framework_id ||
        (oldCurrent.framework_id && oldCurrent.framework_id !== framework.id ? oldCurrent.framework_id : null);

      const nextCurrent = {
        ...oldCurrent,
        ...next,
      };
      const unchanged = JSON.stringify(oldCurrent) === JSON.stringify(nextCurrent) &&
        record.review_status === "ai_reviewed" && record.reviewed === true;
      if (unchanged) {
        summary.skippedUnchangedQuestions += 1;
        continue;
      }
      record.current = nextCurrent;
      record.review_status = "ai_reviewed";
      record.reviewed = true;
      record.ai_revision = evidence.ai_revision || null;
      record.ai_model = evidence.ai_model || null;
      record.ai_generated_at = evidence.generated_at || null;
      if (!record.from2029) {
        record.from2029 = {status:"deferred", active:false, retained_for_archive:true};
      }
      record.from2029.active = false;
      record.from2029.retained_for_archive = true;
      summary.updatedQuestions += 1;
      examUpdated = true;
      if (nextCurrent.revalidation_status === "human_review_required") summary.humanReviewQuestions += 1;
      else summary.fullyRevalidatedQuestions += 1;
    }
    if (examUpdated) summary.updatedExams += 1;
  }
  return {rubric: output, summary};
}

function main() {
  const [learningPath, rubricPath, taxonomyPath] = process.argv.slice(2);
  if (!learningPath || !rubricPath || !taxonomyPath) {
    console.error("Gebruik: node scripts/merge-ai-exam-programme-rubrics.mjs <leerdataset.json> <exam-programme-rubricering.json> <rubricering-taxonomy.json>");
    process.exit(2);
  }
  const learning = JSON.parse(fs.readFileSync(path.resolve(learningPath), "utf8"));
  const rubric = JSON.parse(fs.readFileSync(path.resolve(rubricPath), "utf8"));
  const taxonomy = JSON.parse(fs.readFileSync(path.resolve(taxonomyPath), "utf8"));
  const {rubric: updatedRubric, summary} = mergeAiExamProgrammeRubrics({learning, rubric, taxonomy});
  fs.writeFileSync(path.resolve(rubricPath), JSON.stringify(updatedRubric, null, 2) + "\n", "utf8");
  console.log(JSON.stringify(summary, null, 2));
}

const calledPath = process.argv[1] ? pathToFileURL(path.resolve(process.argv[1])).href : "";
if (calledPath === import.meta.url) main();
