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

function assertCurrentMatches(current, level, taxonomy, key) {
  assert.ok(Array.isArray(current.matches) && current.matches.length > 0,
    key + ": alle actuele CE-eindtermmatches moeten worden bewaard");
  assert.equal(current.matches[0].endterm_code, current.endterm_code,
    key + ": primaire rubricering komt niet overeen met de eerste CE-match");
  const framework = taxonomy.programmeFrameworks[level].current;
  const index = taxonomy.rubriceringGuidance2028.specificationTextByLevel[level].specification_index;
  for (const match of current.matches) {
    const term = framework.endterms.find(item => item.code === match.endterm_code);
    assert.ok(term, key + ": onbekende CE-eindterm in aanvullende match");
    assert.ok(term.concepts?.includes(match.concept_code), key + ": onbekend deelconcept in aanvullende match");
    assert.deepEqual(match.official_codes || [], term.official_codes || [], key + ": B-F-crosswalk wijkt af");
    if (match.endterm_code.startsWith("A")) {
      assert.ok(index[match.endterm_code]?.kind === "domain_a", key + ": A-specificatie ontbreekt");
      assert.equal(match.specification_ref, match.endterm_code, key + ": A-specificatieverwijzing wijkt af");
      assert.equal(match.mastery_level, "vaardigheid", key + ": A-beheersingsniveau wijkt af");
      assert.equal(match.mastery_verb, "n.v.t.", key + ": A-werkwoord is ongeldig");
      if (level === "vwo" && ["A15", "A16"].includes(match.endterm_code)) {
        assert.equal(match.requires_human_review, true, key + ": vwo A15/A16 vereist menselijke controle");
      }
    } else {
      const conceptCode = String(match.concept_code || "").split(" ", 1)[0];
      const entry = index[conceptCode];
      assert.ok(entry?.kind === "biology", key + ": deelconcept ontbreekt in index");
      const reference = String(match.specification_ref || "").match(/^([MOP]\d+\.\d+), specificatie (\d+)$/);
      assert.ok(reference && reference[1] === conceptCode, key + ": exacte specificatierij ontbreekt");
      const row = entry.rows.find(candidate => Number(candidate.number) === Number(reference[2]));
      assert.ok(row, key + ": specificatierij bestaat niet");
      assert.equal(match.mastery_level, row.mastery_level, key + ": beheersingsniveau wijkt af");
      assert.deepEqual(match.mastery_verbs || [], row.mastery_verbs || [], key + ": beheersingswerkwoorden wijken af");
      assert.equal(match.mastery_verb,
        row.mastery_verbs?.length ? row.mastery_verbs.join(" / ") : (row.unmapped_action || "niet_in_tabel"),
        key + ": handelingswerkwoord wijkt af");
      if (row.requires_human_review || Number(match.confidence) < 0.75) {
        assert.equal(match.requires_human_review, true, key + ": bronregel/lage betrouwbaarheid vereist menselijke controle");
        assert.ok(String(match.human_review_reason || "").trim().length >= 20,
          key + ": menselijke controle mist een reden");
      }
    }
  }
}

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
  const manualReviewRequired = item.current.requires_human_review === true ||
    item.current.status === "no_direct_match" ||
    item.current.revalidation_status === "human_review_required";
  const specificationIndex = taxonomy.rubriceringGuidance2028.specificationTextByLevel[item.level].specification_index;
  if (manualReviewRequired) {
    assert.ok(String(item.current.human_review_reason || item.current.reason || "").trim().length >= 20,
      key + ": menselijke controle mist een inhoudelijke reden");
    if (item.current.status === "mapped") {
      assertCurrentMatches(item.current, item.level, taxonomy, key);
      const conceptCode = String(item.current.concept_code || "").split(" ", 1)[0];
      if (String(item.current.endterm_code || "").startsWith("A")) {
        assert.equal(item.current.specification_ref, item.current.endterm_code,
          key + ": handmatige domein-A-koppeling mist de A-code als verwijzing");
        assert.ok(specificationIndex[item.current.endterm_code]?.kind === "domain_a",
          key + ": handmatige domein-A-code ontbreekt in de index");
        if (item.level === "vwo" && ["A15", "A16"].includes(item.current.endterm_code)) {
          assert.equal(item.current.requires_human_review, true,
            key + ": vwo A15/A16 moet handmatig worden gecontroleerd");
        }
      } else {
        const entry = specificationIndex[conceptCode];
        assert.ok(entry?.kind === "biology", key + ": deelconcept ontbreekt in index");
        const match = String(item.current.specification_ref || "").match(/^([MOP]\d+\.\d+), specificatie (\d+)$/);
        assert.ok(match && match[1] === conceptCode, key + ": handmatige koppeling mist exacte rij");
        const row = entry.rows.find(candidate => Number(candidate.number) === Number(match[2]));
        assert.ok(row, key + ": handmatige specificatierij bestaat niet");
        assert.equal(item.current.mastery_level, row.mastery_level, key + ": handmatig werkwoordniveau wijkt af");
        assert.deepEqual(item.current.mastery_verbs || [], row.mastery_verbs || [], key + ": handmatige werkwoorden wijken af");
        assert.equal(item.current.mastery_verb,
          row.mastery_verbs?.length ? row.mastery_verbs.join(" / ") : (row.unmapped_action || "niet_in_tabel"),
          key + ": handmatig handelingswerkwoord wijkt af");
        assert.equal(item.current.requires_human_review, true,
          key + ": handmatige controlemarkering ontbreekt");
      }
    } else {
      assert.equal(item.current.status, "no_direct_match", key + ": handmatige controle heeft ongeldige status");
    }
  } else if (detailedReviewPending) {
    // De 1.189 bestaande rubriceringen zijn overgezet; hun nieuwe detailcontrole loopt nog.
  } else {
    assert.equal(item.current.status, "mapped", key + ": onbekende status na detailcontrole");
    assertCurrentMatches(item.current, item.level, taxonomy, key);
    const currentTerm = frameworks.current.endterms.find(term => term.code === item.current.endterm_code);
    assert.ok(currentTerm, key + ": onbekende CvTE-eindterm");
    assert.equal(item.current.endterm_label, currentTerm.label, key + ": afwijkend CvTE-label");
    assert.ok(currentTerm.concepts?.includes(item.current.concept_code), key + ": ongeldig CvTE-subconcept");
    const conceptCode = String(item.current.concept_code || "").split(" ", 1)[0];
    if (String(item.current.endterm_code || "").startsWith("A")) {
      assert.ok(specificationIndex[item.current.endterm_code]?.kind === "domain_a", key + ": domein-A-code ontbreekt in de index");
      assert.equal(item.current.specification_ref, item.current.endterm_code, key + ": domein-A-specificatiereferentie ontbreekt");
      assert.equal(item.current.mastery_level, "vaardigheid", key + ": domein-A-beheersingsniveau ontbreekt");
      assert.equal(item.current.mastery_verb, "n.v.t.", key + ": domein-A-beheersingswerkwoord is ongeldig");
    } else {
      const entry = specificationIndex[conceptCode];
      assert.ok(entry?.kind === "biology", key + ": deelconcept ontbreekt in specificatie-index");
      const match = String(item.current.specification_ref || "").match(/^([MOP]\d+\.\d+), specificatie (\d+)$/);
      assert.ok(match && match[1] === conceptCode, key + ": exacte syllabus-specificatierij ontbreekt");
      const row = entry.rows.find(candidate => Number(candidate.number) === Number(match[2]));
      assert.ok(row, key + ": specificatierij bestaat niet");
      assert.equal(item.current.mastery_level, row.mastery_level, key + ": beheersingsniveau wijkt af van CvTE-rij");
      assert.deepEqual(item.current.mastery_verbs || [], row.mastery_verbs || [], key + ": handelingswerkwoorden wijken af");
      assert.equal(item.current.mastery_verb,
        row.mastery_verbs?.length ? row.mastery_verbs.join(" / ") : (row.unmapped_action || "niet_in_tabel"),
        key + ": handelingswerkwoord wijkt af van CvTE-rij");
      assert.equal(row.requires_human_review, false, key + ": specificatierij vereist menselijke controle");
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
