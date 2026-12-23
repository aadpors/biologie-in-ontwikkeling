import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";

const sourceRoot = path.resolve(process.argv[2] || "../examenverwerker-source/examenverwerker/0.19/synced-data");
const manifest = JSON.parse(fs.readFileSync(path.join(sourceRoot, "sync-manifest.json"), "utf8"));
const learning = JSON.parse(fs.readFileSync(path.join(sourceRoot, "learning", "examenverwerker-leerdataset.json"), "utf8"));
const taxonomy = JSON.parse(fs.readFileSync("examenverwerker/0.19/rubricering-taxonomy.json", "utf8"));
const rubric = JSON.parse(fs.readFileSync("scripts/exam-programme-rubricering.json", "utf8"));
const specificationIndex = taxonomy.rubriceringGuidance2028.specificationIndexByLevel;
assert.deepEqual(
  ["havo", "vwo"].map(level => [
    Object.keys(specificationIndex[level].mop).length,
    Object.values(specificationIndex[level].mop).reduce((sum, item) => sum + item.specifications.length, 0),
    Object.keys(specificationIndex[level].domain_a).length
  ]),
  [[29, 103, 15], [35, 167, 15]],
  "De exacte CE-specificatie-index wijkt af van de twee officiële syllabi"
);
assert.deepEqual(
  specificationIndex.havo.domain_a.A6.specifications.map(item => item.number),
  [1, 4, 9],
  "Grijze/cursieve SE-regels van havo A6 mogen niet in de CE-index staan"
);
assert.deepEqual(
  specificationIndex.vwo.domain_a.A7.specifications.map(item => item.number),
  [1, 2, 3, 4, 5, 7, 8],
  "Grijze/cursieve SE-regels van vwo A7 mogen niet in de CE-index staan"
);
assert.equal(specificationIndex.havo.domain_a.A10, undefined, "A10 is uitsluitend SE");
assert.equal(specificationIndex.vwo.domain_a.A15.manual_review_required, true);
assert.equal(specificationIndex.vwo.domain_a.A16.manual_review_required, true);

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
  assert.ok(frameworks?.current, key + ": actieve CE-curriculumbron ontbreekt");
  assert.equal(frameworks.current.status, "established", key + ": huidig programma is niet actief");
  assert.equal(frameworks.current.scope, "CE", key + ": rubricering is niet tot CE afgebakend");
  assert.equal(item.current?.framework_id, frameworks.current.id, key + ": verkeerde CvTE-bron");
  assert.ok(String(item.current.rationale || "").trim().length >= 20, key + ": CvTE-motivering ontbreekt");
  const detailedReviewPending = String(item.current.revalidation_status || "").includes("pending");
  if (item.current.status === "no_direct_match") {
    assert.ok(String(item.current.reason || "").trim().length >= 20, key + ": CvTE no_direct_match zonder motivering");
  } else {
    const currentTerm = frameworks.current.endterms.find(term => term.code === item.current.endterm_code);
    assert.ok(currentTerm, key + ": onbekende CvTE-eindterm");
    assert.equal(item.current.endterm_label, currentTerm.label, key + ": afwijkend CvTE-label");
    assert.ok(currentTerm.concepts?.includes(item.current.concept_code), key + ": ongeldig CvTE-subconcept");
    if (!detailedReviewPending) {
      assert.notEqual(item.current.manual_review_required, true,
        key + ": handmatige controle kan niet als afgerond gelden");
      const conceptCode = String(item.current.concept_code || "").split(" ", 1)[0];
      const index = specificationIndex[item.level];
      const containsPhrase = (source, phrase) =>
        String(source || "").toLowerCase().includes(String(phrase || "").toLowerCase());
      if (String(item.current.endterm_code || "").startsWith("A")) {
        const domainSkill = index.domain_a?.[item.current.endterm_code];
        assert.ok(domainSkill, key + ": domein-A-code ontbreekt in de CE-index");
        assert.notEqual(domainSkill.manual_review_required, true,
          key + ": vwo A15/A16 vereist menselijke controle");
        assert.equal(item.current.mastery_level, "vaardigheid", key + ": domein-A-beheersingsniveau ontbreekt");
        if ((domainSkill.specifications || []).length) {
          const match = String(item.current.specification_ref || "").match(/^A\d+,\s*specificatie\s+(\d+)$/i);
          assert.ok(match, key + ": domein-A-specificatie mist het exacte CE-rijnummer");
          const row = domainSkill.specifications.find(spec => Number(spec.number) === Number(match[1]));
          assert.ok(row, key + ": domein-A-specificatierij bestaat niet of is SE-only");
          assert.ok(containsPhrase(row.candidate_action, item.current.mastery_verb),
            key + ": domein-A-handelingswerkwoord staat niet in de gekozen CE-rij");
        } else {
          assert.equal(item.current.specification_ref, item.current.endterm_code,
            key + ": ongespecificeerd domein-A-skilldoel moet naar de A-code verwijzen");
          assert.equal(item.current.mastery_verb, "n.v.t.",
            key + ": ongespecificeerd domein-A-skilldoel mag geen werkwoord claimen");
        }
      } else {
        const match = String(item.current.specification_ref || "").match(/^([MOP]\d+\.\d+),\s*specificatie\s+(\d+)$/i);
        assert.ok(match && match[1] === conceptCode, key + ": exacte M/O/P-specificatiecode en -rij ontbreken");
        const source = index.mop?.[conceptCode];
        assert.ok(source, key + ": M/O/P-code ontbreekt in de CE-index");
        const row = source.specifications?.find(spec => Number(spec.number) === Number(match[2]));
        assert.ok(row, key + ": specificatierij bestaat niet in de CvTE-syllabus 2028");
        assert.ok(containsPhrase(row.candidate_action, item.current.mastery_verb),
          key + ": handelingswerkwoord staat niet in de gekozen CE-specificatierij");
        const mastery = taxonomy.rubriceringGuidance2028.masteryLevels[item.level] || {};
        const aliases = {
          "verbanden leggen": "relaties/verbanden leggen",
          "relaties leggen": "relaties/verbanden leggen",
          "conclusies trekken": "conclusie trekken",
          "hypothesen opstellen": "hypothese opstellen",
          "keuzes maken": "keuze maken",
          "een voorstel doen": "voorstel doen"
        };
        const verb = aliases[String(item.current.mastery_verb || "").toLowerCase()] ||
          String(item.current.mastery_verb || "").toLowerCase();
        const levels = Object.entries(mastery)
          .filter(([, verbs]) => (verbs || []).some(value => String(value).toLowerCase() === verb))
          .map(([level]) => level);
        assert.ok(levels.includes(item.current.mastery_level),
          key + ": beheersingsniveau past niet bij het werkwoord uit de CE-specificatierij");
      }
    }
  }
  assert.equal(item.from2029?.active, false, key + ": toekomstprogramma is niet inactief gearchiveerd");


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
    listedExam.exam_key + ": de set vragen met huidige CE-rubricering komt niet overeen met het bronexamen");
}

// Published exam dossiers whose local rubric step is still pending or absent must
// have a complete current-CE rubric before the practice module is built.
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
    exam.exam_key + ": niet alle bronvragen zijn gedekt door de huidige CE-rubricering");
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
  assert.equal(assignedCount, sourceCount, exam.exam_key + ": niet alle vragen met een open rubricering zijn aan het huidige CE-programma gekoppeld");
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
