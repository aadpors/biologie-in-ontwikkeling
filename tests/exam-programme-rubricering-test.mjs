import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";

const sourceRoot = path.resolve(process.argv[2] || "../examenverwerker-source/examenverwerker/0.19/synced-data");
const manifest = JSON.parse(fs.readFileSync(path.join(sourceRoot, "sync-manifest.json"), "utf8"));
const learning = JSON.parse(fs.readFileSync(path.join(sourceRoot, "learning", "examenverwerker-leerdataset.json"), "utf8"));
const taxonomy = JSON.parse(fs.readFileSync("examenverwerker/0.19/rubricering-taxonomy.json", "utf8"));
const rubric = JSON.parse(fs.readFileSync("scripts/exam-programme-rubricering.json", "utf8"));

assert.equal(rubric.schemaVersion, 1, "Onbekende programmarubriceringsversie");
assert.ok(Array.isArray(rubric.questions), "De programmarubricering heeft geen vragen");
assert.equal(manifest.files.length, manifest.file_count, "Bronmanifest is onvolledig");
const manifestPaths = new Set(manifest.files.map(file => file.path));
const examsByKey = new Map(learning.exams.map(exam => [exam.exam_key, exam]));
const seen = new Set();

for (const item of rubric.questions) {
  const key = item.exam_key + "-" + item.question_number;
  assert.ok(!seen.has(key), "Dubbele rubricering: " + key);
  seen.add(key);

  const exam = examsByKey.get(item.exam_key);
  assert.ok(exam, key + ": bronexamen ontbreekt");
  assert.equal(exam.steps?.publicatie?.status, "complete", key + ": examendossier niet volledig");
  assert.equal(exam.steps?.publicatie?.evidence?.published, true, key + ": examen niet gepubliceerd");
  assert.equal(item.level, exam.metadata.level, key + ": examenniveau wijkt af");
  assert.equal(Number(item.year), Number(exam.metadata.year), key + ": examenjaar wijkt af");
  assert.equal(Number(item.period), Number(exam.metadata.period), key + ": tijdvak wijkt af");
  assert.equal(item.reviewed, true, key + ": rubricering niet als gecontroleerd gemarkeerd");
  assert.ok(["ai_reviewed", "teacher_reviewed"].includes(item.review_status), key + ": onbekende reviewstatus");

  const answers = exam.steps?.antwoorden?.evidence?.questions || [];
  const analyses = exam.steps?.opgaven_analyse?.evidence?.questions || [];
  const answer = answers.find(question => Number(question.question_number) === Number(item.question_number));
  const analysis = analyses.find(question => Number(question.question_number) === Number(item.question_number));
  assert.ok(answer?.reviewed === true && String(answer.answer_text || "").trim(), key + ": gecontroleerd correctiemodel ontbreekt");
  assert.ok(analysis?.reviewed === true, key + ": vraaganalyse ontbreekt");

  const frameworks = taxonomy.programmeFrameworks?.[item.level];
  assert.ok(frameworks?.current && frameworks?.from2029, key + ": curriculumraamwerken ontbreken");
  assert.equal(item.current?.framework_id, frameworks.current.id, key + ": verkeerde CvTE-bron");
  assert.ok(String(item.current.rationale || "").trim().length >= 20, key + ": CvTE-motivering ontbreekt");
  if (item.current.status === "no_direct_match") {
    assert.ok(String(item.current.reason || "").trim().length >= 20, key + ": CvTE no_direct_match zonder motivering");
  } else {
    const currentMappings = Array.isArray(item.current.mappings)
      ? item.current.mappings
      : [item.current, ...(Array.isArray(item.current.additional_mappings) ? item.current.additional_mappings : [])];
    assert.ok(currentMappings.length > 0, key + ": CvTE-mappinglijst is leeg");
    assert.equal(currentMappings[0].endterm_code, item.current.endterm_code, key + ": primaire CvTE-eindterm wijkt af van de eerste mapping");
    assert.equal(currentMappings[0].concept_code, item.current.concept_code, key + ": primair CvTE-concept wijkt af van de eerste mapping");
    for (const [index, mapping] of currentMappings.entries()) {
      const currentTerm = frameworks.current.endterms.find(term => term.code === mapping.endterm_code);
      assert.ok(currentTerm, key + ": onbekende CvTE-eindterm in mapping " + (index + 1));
      if (mapping.endterm_label) assert.equal(mapping.endterm_label, currentTerm.label, key + ": afwijkend CvTE-label");
      assert.ok(currentTerm.concepts?.includes(mapping.concept_code), key + ": ongeldig CvTE-subconcept in mapping " + (index + 1));
      assert.ok(String(mapping.rationale || (index === 0 ? item.current.rationale : "")).trim().length >= 20,
        key + ": inhoudelijke motivering ontbreekt voor CvTE-mapping " + (index + 1));
    }
  }

  assert.equal(item.from2029?.framework_id, frameworks.from2029.id, key + ": verkeerde SLO-bron");
  assert.ok(String(item.from2029.rationale || "").trim().length >= 20, key + ": SLO-motivering ontbreekt");
  if (item.from2029.status === "mapped") {
    const futureMappings = Array.isArray(item.from2029.mappings)
      ? item.from2029.mappings
      : [item.from2029, ...(Array.isArray(item.from2029.additional_mappings) ? item.from2029.additional_mappings : [])];
    assert.ok(futureMappings.length > 0, key + ": SLO-mappinglijst is leeg");
    assert.equal(futureMappings[0].endterm_id, item.from2029.endterm_id, key + ": primaire SLO-eindterm wijkt af van de eerste mapping");
    for (const [index, mapping] of futureMappings.entries()) {
      const term = frameworks.from2029.endterms.find(candidate => candidate.id === mapping.endterm_id);
      assert.ok(term, key + ": onbekende SLO-eindterm in mapping " + (index + 1));
      if (mapping.endterm_label) assert.equal(mapping.endterm_label, term.label, key + ": afwijkend SLO-label");
      if (mapping.subdomain_code) assert.equal(mapping.subdomain_code, term.subdomain_code, key + ": afwijkende SLO-subdomeincode");
      if (mapping.subdomain) assert.equal(mapping.subdomain, term.subdomain, key + ": afwijkend SLO-subdomein");
      assert.ok(String(mapping.rationale || (index === 0 ? item.from2029.rationale : "")).trim().length >= 20,
        key + ": inhoudelijke motivering ontbreekt voor SLO-mapping " + (index + 1));
    }
  } else {
    assert.equal(item.from2029.status, "no_direct_match", key + ": ongeldige SLO-status");
    assert.ok(String(item.from2029.reason || "").trim().length >= 20, key + ": no_direct_match zonder motivering");
  }

  const evidence = item.evidence || {};
  assert.ok(manifestPaths.has(evidence.question_image), key + ": vraagbeeld ontbreekt in het bronmanifest");
  for (const contextImage of evidence.context_images || []) {
    assert.ok(manifestPaths.has(contextImage), key + ": contextbeeld ontbreekt in het bronmanifest: " + contextImage);
  }
  assert.equal(evidence.answer_model?.path, "examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json",
    key + ": verwijzing naar correctiemodel ontbreekt");
  assert.equal(Number(evidence.answer_model?.question_number), Number(item.question_number), key + ": correctiemodel verwijst naar verkeerd vraagnummer");
  assert.equal(Number(evidence.question_analysis?.question_number), Number(item.question_number), key + ": vraaganalyse verwijst naar verkeerd vraagnummer");
}


const externalReferenceQuestions = [
  { level: "havo", year: 2021, period: 1, number: 3 },
  { level: "vwo", year: 2021, period: 1, number: 1 },
  { level: "vwo", year: 2021, period: 2, number: 30 }
];
for (const expected of externalReferenceQuestions) {
  const item = rubric.questions.find(question =>
    question.level === expected.level &&
    Number(question.year) === expected.year &&
    Number(question.period) === expected.period &&
    Number(question.question_number) === expected.number
  );
  assert.ok(item, "Externe naslagverwijzing mist bij " + JSON.stringify(expected));
  assert.equal(item.study_references?.length, 1, "Externe naslagverwijzing moet expliciet zijn geregistreerd");
  for (const reference of item.study_references) {
    assert.equal(reference.kind, "external_reference");
    assert.ok(String(reference.title || "").trim());
    assert.ok(reference.locator == null || typeof reference.locator === "string");
    assert.ok(String(reference.usage || "").trim().length >= 20);
    assert.deepEqual(Object.keys(reference).sort(), ["kind", "locator", "title", "usage"],
      "Een externe verwijzing bevat uitsluitend beperkte metadata, geen gekopieerde naslaginhoud");
  }
}

const reviewedMultiMappingRecords = [
  { label: "vwo-2021-t1-q03", level: "vwo", year: 2021, period: 1, number: 3, current: 2, from2029: 2 },
  { label: "vwo-2021-t1-q20", level: "vwo", year: 2021, period: 1, number: 20, current: 2, from2029: 1 }
];
for (const expected of reviewedMultiMappingRecords) {
  const item = rubric.questions.find(question =>
    question.level === expected.level &&
    Number(question.year) === expected.year &&
    Number(question.period) === expected.period &&
    Number(question.question_number) === expected.number
  );
  assert.ok(item, expected.label + ": aanvullende rubricering ontbreekt");
  const currentMappings = Array.isArray(item.current.mappings)
    ? item.current.mappings
    : [item.current, ...(item.current.additional_mappings || [])];
  const futureMappings = Array.isArray(item.from2029.mappings)
    ? item.from2029.mappings
    : [item.from2029, ...(item.from2029.additional_mappings || [])];
  assert.equal(currentMappings.length, expected.current, expected.label + ": CvTE-aanvullende koppeling ontbreekt");
  assert.equal(futureMappings.length, expected.from2029, expected.label + ": SLO-aanvullende koppeling ontbreekt");
}

// Curriculum rationales explain the mapping; they must never reproduce
// answers, scoring criteria or supplement text from the official CV.
const answerModelLeakPatterns = [
  /het correctievoorschrift vraagt om/i,
  /voorbeelden van een juist antwoord/i,
  /uit het antwoord moet blijken/i,
  /aanvulling\s*:/i,
  /scorepunten?\b/i
];
for (const item of rubric.questions) {
  const questionId = item.id || [
    item.level, item.year, "t" + item.period, "q" + item.question_number
  ].join("-");
  for (const program of ["current", "from2029"]) {
    const assignment = item[program];
    if (!assignment) continue;
    const mappings = Array.isArray(assignment.mappings)
      ? assignment.mappings
      : [assignment, ...(assignment.additional_mappings || [])];
    for (const mapping of mappings) {
      const rationale = String(mapping?.rationale || "");
      assert.ok(
        !answerModelLeakPatterns.some(pattern => pattern.test(rationale)),
        questionId + " (" + program + "): curriculum rationale bevat tekst uit het officiële correctievoorschrift"
      );
    }
  }
}

for (const listedExam of rubric.exams) {
  const exam = examsByKey.get(listedExam.exam_key);
  assert.ok(exam, listedExam.exam_key + ": opgenomen bronexamen ontbreekt");
  assert.equal(exam.steps?.publicatie?.status, "complete", listedExam.exam_key + ": bronexamen niet volledig gepubliceerd");
  assert.equal(exam.steps?.publicatie?.evidence?.published, true, listedExam.exam_key + ": bronexamen niet gepubliceerd");
  assert.equal(listedExam.level, exam.metadata.level, listedExam.exam_key + ": niveau wijkt af");
  assert.equal(Number(listedExam.year), Number(exam.metadata.year), listedExam.exam_key + ": jaar wijkt af");
  assert.equal(Number(listedExam.period), Number(exam.metadata.period), listedExam.exam_key + ": tijdvak wijkt af");
  const sourceNumbers = (exam.steps?.antwoorden?.evidence?.questions || [])
    .map(question => Number(question.question_number)).sort((a, b) => a - b);
  const mappedNumbers = rubric.questions
    .filter(question => question.exam_key === listedExam.exam_key)
    .map(question => Number(question.question_number)).sort((a, b) => a - b);
  assert.equal(mappedNumbers.length, Number(listedExam.question_count),
    listedExam.exam_key + ": niet alle vragen zijn gerubriceerd");
  assert.deepEqual(mappedNumbers, sourceNumbers,
    listedExam.exam_key + ": de set gerubriceerde vragen komt niet overeen met het bronexamen");
}

// Published exam dossiers whose local rubric step is still pending or absent must
// have a complete independent dual-programme rubric before the practice module is built.
const listedExams = new Map(rubric.exams.map(exam => [exam.exam_key, exam]));
const allPublishedExams = learning.exams.filter(exam =>
  exam.steps?.publicatie?.status === "complete" &&
  exam.steps?.publicatie?.evidence?.published === true
);
assert.equal(listedExams.size, allPublishedExams.length,
  "Ieder volledig gepubliceerd examen moet één record in de programmarubricering hebben");
for (const exam of allPublishedExams) {
  const record = listedExams.get(exam.exam_key);
  assert.ok(record, exam.exam_key + ": volledig gepubliceerd examen mist een rubriceringsrecord");
  const sourceNumbers = (exam.steps?.antwoorden?.evidence?.questions || [])
    .map(question => Number(question.question_number)).sort((a, b) => a - b);
  const mappedNumbers = rubric.questions
    .filter(question => question.exam_key === exam.exam_key)
    .map(question => Number(question.question_number)).sort((a, b) => a - b);
  assert.deepEqual(mappedNumbers, sourceNumbers,
    exam.exam_key + ": niet alle bronvragen zijn gedekt door beide curricula");
}
const unresolvedRubricExams = learning.exams.filter(exam =>
  exam.steps?.publicatie?.status === "complete" &&
  exam.steps?.publicatie?.evidence?.published === true &&
  exam.steps?.rubricering?.status !== "complete"
);
for (const exam of unresolvedRubricExams) {
  const record = listedExams.get(exam.exam_key);
  assert.ok(record, exam.exam_key + ": openstaande rubricering ontbreekt");
  const sourceCount = (exam.steps?.antwoorden?.evidence?.questions || []).length;
  const assignedCount = rubric.questions.filter(item => item.exam_key === exam.exam_key).length;
  assert.equal(Number(record.question_count), sourceCount, exam.exam_key + ": record bevat niet het volledige vraagaantal");
  assert.equal(assignedCount, sourceCount, exam.exam_key + ": niet alle vragen met een open rubricering zijn dubbel gerubriceerd");
}

const grouped = new Map();
for (const item of rubric.questions) {
  const key = item.exam_key;
  grouped.set(key, (grouped.get(key) || 0) + 1);
}
console.log(JSON.stringify({
  status: "passed",
  questionRubrics: rubric.questions.length,
  exams: [...grouped.entries()].map(([exam_key, question_count]) => ({ exam_key, question_count }))
}, null, 2));
