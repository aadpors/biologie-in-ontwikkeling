import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
import { firstOfficialMasteryPair, officialSpecificationStatement } from "../scripts/cloudflare-content-review-utils.mjs";
import { applyExamProgrammeRubricOverrides } from "../scripts/exam-programme-rubricering-overrides.mjs";

const sourceRoot = path.resolve(process.argv[2] || "../examenverwerker-source/examenverwerker/0.19/synced-data");
const manifest = JSON.parse(fs.readFileSync(path.join(sourceRoot, "sync-manifest.json"), "utf8"));
const learning = JSON.parse(fs.readFileSync(path.join(sourceRoot, "learning", "examenverwerker-leerdataset.json"), "utf8"));
const taxonomy = JSON.parse(fs.readFileSync("examenverwerker/0.19/rubricering-taxonomy.json", "utf8"));
const rubric = applyExamProgrammeRubricOverrides(
  JSON.parse(fs.readFileSync("scripts/exam-programme-rubricering.json", "utf8")),
  JSON.parse(fs.readFileSync("scripts/exam-programme-rubricering-overrides.json", "utf8"))
);

assert.equal(rubric.schemaVersion, 1, "Onbekende programmarubriceringsversie");
assert.ok(Array.isArray(rubric.questions), "De programmarubricering heeft geen vragen");
assert.equal(manifest.files.length, manifest.file_count, "Bronmanifest is onvolledig");
const manifestPaths = new Set(manifest.files.map(file => file.path));
const examsByKey = new Map(learning.exams.map(exam => [exam.exam_key, exam]));
const seen = new Set();

// Validate the exact mastery pair against the official numbered CvTE statement.
// A context-dependent action such as "beschrijven hoe" can map to verklaren;
// a flat verb allowlist would incorrectly reject that official interpretation.
function assertOfficialMasteryPair(assignment, term, level, taxonomy, label) {
  let expected;
  if (String(term.code || "").startsWith("A")) {
    expected = { mastery_level: "vaardigheid", mastery_verb: "n.v.t." };
  } else {
    const specificationText = taxonomy.rubriceringGuidance2028?.specificationTextByLevel?.[level]?.content || "";
    const references = String(assignment.specification_ref || "").split(";").map(value => value.trim()).filter(Boolean);
    const officialPairs = references.map(reference => firstOfficialMasteryPair(
      officialSpecificationStatement(specificationText, reference),
      taxonomy.rubriceringGuidance2028?.masteryLevels?.[level] || {},
      taxonomy.rubriceringGuidance2028?.masteryVerbInterpretation2028 || {}
    )).filter(Boolean);
    expected = officialPairs.find(pair =>
      pair.mastery_level === assignment.mastery_level &&
      String(pair.mastery_verb).toLowerCase() === String(assignment.mastery_verb || "").toLowerCase()
    ) || null;
  }
  assert.ok(expected, label + ": beheersingsniveau/-werkwoord past niet bij een van de exacte CvTE-specificaties");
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
  if (item.current.status === "no_direct_match") {
    assert.ok(String(item.current.reason || "").trim().length >= 20, key + ": CvTE no_direct_match zonder motivering");
  } else {
    const currentTerm = frameworks.current.endterms.find(term => term.code === item.current.endterm_code);
    assert.ok(currentTerm, key + ": onbekende CvTE-eindterm");
    assert.equal(item.current.endterm_label, currentTerm.label, key + ": afwijkend CvTE-label");
    assert.ok(currentTerm.concepts?.includes(item.current.concept_code), key + ": ongeldig CvTE-subconcept");
    if (!detailedReviewPending) {
      const conceptCode = String(item.current.concept_code || "").split(" ", 1)[0];
      if (String(item.current.endterm_code || "").startsWith("A")) {
        assert.equal(item.current.specification_ref, item.current.endterm_code, key + ": domein-A-specificatiereferentie ontbreekt");
        assert.equal(item.current.mastery_level, "vaardigheid", key + ": domein-A-beheersingsniveau ontbreekt");
        assert.equal(item.current.mastery_verb, "n.v.t.", key + ": domein-A-beheersingswerkwoord is ongeldig");
      } else {
        const conceptCodes = new Set((currentTerm.concepts || []).map(value => String(value).split(" ", 1)[0]));
        const references = String(item.current.specification_ref || "").split(";").map(value => value.trim()).filter(Boolean);
        assert.ok(references.length > 0, key + ": exacte syllabus-specificatierij ontbreekt");
        for (const reference of references) {
          const parsed = reference.match(/^([MOP]\d+\.\d+), specificatie (\d+)$/);
          assert.ok(parsed && conceptCodes.has(parsed[1]), key + ": ongeldige syllabus-specificatie " + reference);
        }
        assertOfficialMasteryPair(item.current, currentTerm, item.level, taxonomy, key);
      }
      assert.ok(String(item.current.evidence || "").trim().length >= 3, key + ": bronbewijs voor primaire koppeling ontbreekt");
      const additionalMatches = Array.isArray(item.current.additional_matches) ? item.current.additional_matches : [];
      assert.ok(additionalMatches.length <= 4, key + ": te veel aanvullende koppelingen");
      const seenAdditionalCodes = new Set([item.current.endterm_code]);
      for (const match of additionalMatches) {
        const term = frameworks.current.endterms.find(value => value.code === match.endterm_code);
        assert.ok(term, key + ": aanvullende CE-eindterm bestaat niet");
        assert.ok(!seenAdditionalCodes.has(match.endterm_code), key + ": dubbele CE-eindterm in aanvullende koppeling");
        seenAdditionalCodes.add(match.endterm_code);
        assert.deepEqual(match.official_codes || [], term.official_codes || [], key + ": aanvullende officiële crosswalk wijkt af");
        assert.ok(term.concepts?.includes(match.concept_code), key + ": aanvullend concept hoort niet bij de eindterm");
        assert.ok(String(match.role || "").trim().length >= 3, key + ": rol van aanvullende koppeling ontbreekt");
        assert.ok(String(match.rationale || "").trim().length >= 20, key + ": aanvullende motivering ontbreekt");
        assert.ok(String(match.evidence || "").trim().length >= 3, key + ": aanvullend bronbewijs ontbreekt");
        if (String(term.code).startsWith("A")) {
          assert.equal(match.specification_ref, term.code, key + ": aanvullende domein-A-specificatie ontbreekt");
          assert.equal(match.mastery_level, "vaardigheid", key + ": aanvullende domein-A-beheersingsniveau ontbreekt");
          assert.equal(match.mastery_verb, "n.v.t.", key + ": aanvullend domein-A-werkwoord is ongeldig");
        } else {
          const conceptCodes = new Set((term.concepts || []).map(value => String(value).split(" ", 1)[0]));
          const refs = String(match.specification_ref || "").split(";").map(value => value.trim()).filter(Boolean);
          assert.ok(refs.length > 0, key + ": aanvullende specifieke syllabusrij ontbreekt");
          for (const reference of refs) {
            const parsed = reference.match(/^([MOP]\d+\.\d+), specificatie (\d+)$/);
            assert.ok(parsed && conceptCodes.has(parsed[1]), key + ": ongeldige aanvullende syllabusrij " + reference);
          }
          assertOfficialMasteryPair(match, term, item.level, taxonomy, key + ": aanvullende koppeling");
        }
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



const reviewedHavo2021T1 = rubric.questions.filter(item =>
  item.exam_key === "04315bb45dd3ca224cf1" && Number(item.question_number) >= 1 && Number(item.question_number) <= 7
);
assert.equal(reviewedHavo2021T1.length, 7, "De eerste havo-contextgroep moet zeven detailbeoordeelde vragen bevatten");
assert.ok(reviewedHavo2021T1.every(item =>
  item.current.revalidation_status === "reviewed_against_ce_2028_specifications"
), "Alle zeven vragen van havo 2021 tijdvak 1 moeten de detailcontrole CE 2028 hebben afgerond");
const reviewedQ6 = reviewedHavo2021T1.find(item => Number(item.question_number) === 6);
assert.equal(reviewedQ6.current.endterm_code, "M8");
assert.equal(reviewedQ6.current.additional_matches?.[0]?.endterm_code, "O3",
  "Vraag 6 moet mutatie en verworven afweer als twee rechtstreeks getoetste eindtermen bewaren");
const reviewedQ7 = reviewedHavo2021T1.find(item => Number(item.question_number) === 7);
assert.ok(reviewedQ7.current.specification_ref.includes("P4.2, specificatie 1"),
  "Vraag 7 moet ook de rechtstreekse specificatie over genetische variatie bewaren");
assert.ok(reviewedQ7.current.specification_ref.includes("P4.3, specificatie 1"),
  "Vraag 7 moet de rechtstreekse specificatie over selectie bewaren");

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
