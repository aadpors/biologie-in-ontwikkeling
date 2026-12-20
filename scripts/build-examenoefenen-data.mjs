import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
import { getExcludedQuestionNumbers, filterQuestionNumbers, filterQuestionRecords } from "./exam-erratum-utils.mjs";
import {
  getUnconditionalScoreOverride,
  resolveEffectiveCvMaxPoints,
  resolveQuestionMaxPoints
} from "./exam-score-override-utils.mjs";
import { publishedExamContentFor } from "./exam-publish-content.mjs";
import { resolvePublishedInteractionType } from "./exam-interaction-type-utils.mjs";
import { resolveCorrectAnswerLetters } from "./exam-correct-answer-utils.mjs";

const [sourceRootArg, sourceCommit, outputArg] = process.argv.slice(2);
if (!sourceRootArg || !sourceCommit) {
  console.error("Gebruik: node scripts/build-examenoefenen-data.mjs <pad-naar-synced-data> <bron-commit-sha> [uitvoerbestand]");
  process.exit(2);
}

const sourceRoot = path.resolve(sourceRootArg);
const outputPath = path.resolve(outputArg || "exam-data/bioscope-examenoefenen.json");
const repository = process.env.EXAM_DATA_REPOSITORY || "aadpors/biologie-in-ontwikkeling";
const sourceBranch = process.env.EXAM_DATA_SOURCE_BRANCH || "bouw/examenverwerker-0.19-voorzichtig";
const rubricPath = path.resolve("scripts/exam-rubricering.json");
const contextTitlesPath = path.resolve("scripts/exam-context-titles.json");
const programmeRubricPath = path.resolve("scripts/exam-programme-rubricering.json");
const manifestPath = path.join(sourceRoot, "sync-manifest.json");
const learningPath = path.join(sourceRoot, "learning", "examenverwerker-leerdataset.json");

const manifestText = fs.readFileSync(manifestPath, "utf8");
const learningText = fs.readFileSync(learningPath, "utf8");
const rubricText = fs.readFileSync(rubricPath, "utf8");
const contextTitlesText = fs.readFileSync(contextTitlesPath, "utf8");
const programmeRubricText = fs.readFileSync(programmeRubricPath, "utf8");
const manifest = JSON.parse(manifestText);
const learning = JSON.parse(learningText);
const rubric = JSON.parse(rubricText);
const programmeTaxonomyPath = path.resolve("examenverwerker/0.19/rubricering-taxonomy.json");
const programmeTaxonomyText = fs.readFileSync(programmeTaxonomyPath, "utf8");
const programmeTaxonomies = JSON.parse(programmeTaxonomyText);
const contextTitles = JSON.parse(contextTitlesText);
const programmeRubric = JSON.parse(programmeRubricText);
assert.equal(programmeRubric.schemaVersion, 1, "De programmarubricering heeft een onbekende schemaversie");
assert.ok(Array.isArray(programmeRubric.questions), "De programmarubricering bevat geen vragen");
const programmeRubricByKey = new Map(programmeRubric.questions.map(item => [
  String(item.exam_key) + "-" + Number(item.question_number), item
]));
assert.equal(programmeRubricByKey.size, programmeRubric.questions.length,
  "De programmarubricering bevat dubbele examenvraagkoppelingen");

function gitBlobSha(content) {
  const bytes = Buffer.from(content, "utf8");
  return createHash("sha1").update("blob " + bytes.length + "\0").update(bytes).digest("hex");
}
function pad(number) { return String(number).padStart(2, "0"); }
function root(parent, index) { return parent[index] === index ? index : (parent[index] = root(parent, parent[index])); }
function join(parent, left, right) {
  left = root(parent, left);
  right = root(parent, right);
  if (left !== right) parent[right] = left;
}
function rangeLabel(numbers) {
  const sorted = [...new Set(numbers)].sort((a, b) => a - b);
  if (sorted.length === 1) return String(sorted[0]);
  const ranges = [];
  let start = sorted[0], previous = sorted[0];
  for (let i = 1; i < sorted.length; i++) {
    if (sorted[i] === previous + 1) { previous = sorted[i]; continue; }
    ranges.push(start === previous ? String(start) : start + "–" + previous);
    start = previous = sorted[i];
  }
  ranges.push(start === previous ? String(start) : start + "–" + previous);
  return ranges.join(", ");
}

const rubricByKey = new Map(rubric.map(item => [
  String(item.id).replace(/-(?:open|mcq|closed)-(?=\d+$)/, "-"),
  item
]));
const rawBase = "https://raw.githubusercontent.com/" + repository + "/" + sourceCommit +
  "/examenverwerker/0.19/synced-data/exams/";
const selectedQuestionOverrides = {
  "564b6b3a936efeb7cc0b": {
    "3": "selected-question-03-0b5bcb7ac78a.png",
    "5": "selected-question-05-d563e8440883.png"
  },
  // Visueel gecontroleerde complete selectie; de standaardselectie bevat alleen de instructieregel.
  "dec33635fcfd2ac1562f": {
    "32": "selected-question-32-f9ffffbe536a.png"
  }
};
// Handmatig gecontroleerde antwoordvormen die niet als apart veld in de bronanalyse zijn opgeslagen.
 // De formuleringen zijn letterlijk afgeleid van de definitieve vraagfragmenten.
const interactionTypeOverrides = {
  // The source image asks for a higher/lower choice plus an explanation;
  // the correction model requires a reason, so this is an open response.
  "vwo-2025-t2-q24": "open"
};
const closedAnswerFormOverrides = {
  "0f7289667395649db252": {
    11: "juist / onjuist",
    25: "juist / onjuist",
    44: "juist / onjuist"
  },
  "fbb8b2b8145b9e89f6a4": {
    8: "juist / onjuist",
    14: "juist / onjuist",
    17: "juist / onjuist",
    28: "juist / onjuist"
  },
  "b2fdee7aa9f3e3a51f34": {
    2: "juist / onjuist",
    12: "juist / onjuist",
    36: "juist / onjuist"
  },
  "6ff10e6da5b33b42cac2": {
    6: "juist / onjuist",
    19: "juist / onjuist",
    22: "juist / onjuist",
    24: "juist / onjuist",
    38: "juist / onjuist",
    40: "juist / onjuist",
    45: "juist / onjuist"
  },
  "0f7289667395649db252": {
    8: "juist / onjuist",
    11: "juist / onjuist",
    25: "juist / onjuist",
    44: "juist / onjuist"
  },
  "6ff10e6da5b33b42cac2": {
    6: "juist / onjuist",
    15: "wel een conclusie / geen conclusie",
    19: "juist / onjuist",
    22: "juist / onjuist",
    24: "juist / onjuist",
    30: "juist / onjuist",
    38: "juist / onjuist",
    40: "juist / onjuist",
    45: "juist / onjuist"
  },
  "7f26bfa4f9c0d327c232": {
    3: "juist / onjuist",
    6: "wel / niet",
    7: "juist / onjuist",
    25: "juist / onjuist",
    29: "juist / onjuist",
    35: "wel / niet"
  },
  "aabc9d111d7b4b5ba4fc": {
    1: "juist / onjuist",
    7: "juist / onjuist",
    12: "wel / niet",
    14: "juist / onjuist",
    16: "juist / onjuist",
    21: "juist / onjuist",
    31: "juist / onjuist"
  },
  "7bb76280054b93554797": {
    2: "wel / niet",
    4: "juist / onjuist",
    12: "juist / onjuist",
    15: "juist / onjuist",
    21: "juist / onjuist",
    26: "wel / niet",
    30: "juist / onjuist"
  },
  "9ef3ccfcdb1a06722ecb": {
    1: "juist / onjuist",
    7: "juist / onjuist",
    12: "wel / niet",
    14: "juist / onjuist",
    23: "wel / niet",
    25: "wel / niet",
    36: "wel / niet"
  },
  "f525a72f519f8e8d725a": {
    8: "juist / onjuist",
    18: "juist / onjuist",
    26: "juist / onjuist",
    30: "juist / onjuist",
    31: "juist / onjuist",
    32: "juist / onjuist",
    38: "juist / onjuist"
  },
  "17d02f9047462a871354": {
    5: "juist / onjuist",
    9: "juist / onjuist",
    10: "juist / onjuist",
    16: "juist / onjuist",
    17: "periode a / periode b",
    18: "aangeboren / verworven",
    20: "stimulering (+) / remming (−)",
    29: "juist / onjuist",
    33: "juist / onjuist"
  },
  "564b6b3a936efeb7cc0b": {
    6: "juist / onjuist",
    27: "wel / geen",
    38: "juist / onjuist",
    39: "juist / onjuist",
    41: "juist / onjuist"
  },
  "dec33635fcfd2ac1562f": {
    9: "juist / onjuist",
    12: "juist / onjuist",
    18: "juist / onjuist",
    19: "wel / geen",
    23: "wel / geen",
    26: "juist / onjuist",
    32: "juist / onjuist",
    36: "juist / onjuist"
  }
};
const closedAnswerItemCountOverrides = {
  "0f7289667395649db252": { "11": 3, "25": 3, "44": 3 },
  "fbb8b2b8145b9e89f6a4": { "8": 3, "14": 3, "17": 3, "28": 3 },
  "b2fdee7aa9f3e3a51f34": { "2": 3, "12": 3, "36": 3 },
  "6ff10e6da5b33b42cac2": { "6": 3, "19": 3, "22": 3, "24": 3, "38": 3, "40": 3, "45": 3 },
  "0f7289667395649db252": {
    "8": 3,
    "11": 3,
    "25": 3,
    "44": 3
  },
  "6ff10e6da5b33b42cac2": {
    "6": 3,
    "15": 3,
    "19": 3,
    "22": 3,
    "24": 3,
    "30": 3,
    "38": 3,
    "40": 3,
    "45": 3
  },
  "7f26bfa4f9c0d327c232": {
    "3": 3,
    "6": 4,
    "7": 3,
    "25": 3,
    "29": 3,
    "35": 3
  },
  "aabc9d111d7b4b5ba4fc": { "1": 3, "7": 3, "12": 3, "14": 3, "16": 3, "21": 3, "31": 3 },
  "7bb76280054b93554797": { "2": 3, "4": 3, "12": 3, "15": 3, "21": 3, "26": 4, "30": 3 },
  "9ef3ccfcdb1a06722ecb": { "1": 3, "7": 3, "12": 3, "14": 3, "23": 4, "25": 3, "36": 4 },
  "f525a72f519f8e8d725a": { "8": 3, "18": 3, "26": 3, "30": 3, "31": 3, "32": 3, "38": 3 },
  "02bc2c7b77e88f1a4a02": {
    "36": 3,
    "43": 3,
    "44": 3
  },
  "7460367b61ceebaac46b": {
    "7": 3,
    "21": 3,
    "35": 4,
    "40": 3
  },
  "a48e776ab50b1fb414a3": {
    "4": 3,
    "19": 3,
    "21": 4,
    "26": 3,
    "33": 3
  },
  "6c725b2b6305bb4deb8d": {
    "5": 3,
    "29": 3,
    "32": 3,
    "36": 3,
    "39": 3
  },
  "17d02f9047462a871354": {
    "5": 3,
    "9": 3,
    "10": 3,
    "16": 3,
    "17": 3,
    "18": 4,
    "20": 4,
    "29": 3,
    "33": 3
  },
  "564b6b3a936efeb7cc0b": {
    "6": 3,
    "27": 4,
    "38": 3,
    "39": 3,
    "41": 3
  },
  "dec33635fcfd2ac1562f": {
    "9": 3,
    "12": 3,
    "18": 3,
    "19": 3,
    "23": 3,
    "26": 3,
    "32": 3,
    "36": 3
  },
  "d1d5775d212505481244": { "3": 4, "4": 3, "7": 3, "10": 3, "32": 3, "38": 3, "39": 3 }

  // Visueel gecontroleerde aantallen deelantwoorden voor de resterende examens zonder complete vraagbereikmetadata.
  "04315bb45dd3ca224cf1": { "4": 3, "9": 3, "11": 3, "22": 3, "42": 3 },
  "45ac916f16f8fb8a7e46": { "2": 4, "5": 4, "24": 3, "27": 3 },
  "4c161da4556ff0632f6d": { "2": 3, "11": 3, "13": 3, "15": 3, "19": 3, "24": 3, "27": 3, "33": 4, "36": 3, "40": 3 },
  "f0a2f11e42b6c02f96bc": { "20": 3, "23": 3, "35": 3 }
};
const examOrder = { havo: 0, vwo: 1 };
const sourceExams = [...learning.exams]
  .filter(exam =>
    exam.steps?.publicatie?.status === "complete" &&
    exam.steps?.publicatie?.evidence?.published === true
  )
  .sort((a, b) =>
    examOrder[a.metadata.level] - examOrder[b.metadata.level] ||
    a.metadata.year - b.metadata.year ||
    a.metadata.period - b.metadata.period
  );
assert.ok(sourceExams.length > 0, "Er zijn geen volledig gepubliceerde examens in de leerdataset");
assert.ok(Number.isInteger(manifest.file_count) && manifest.file_count > 0, "Het bronmanifest heeft geen geldige bestandsinventaris");
assert.equal(manifest.files.length, manifest.file_count, "Het bronmanifest bevat niet het opgegeven aantal bestanden");
assert.equal(new Set(manifest.files.map(file => file.path)).size, manifest.files.length,
  "Het bronmanifest bevat dubbele bestandspaden");

const publishedExamKeys = [...new Set(sourceExams.map(exam => exam.exam_key))].sort();
const publishedKeySet = new Set(publishedExamKeys);
const publishedFiles = manifest.files
  .filter(file => {
    const match = file.path.match(/\/exams\/([^/]+)\//);
    return match && publishedKeySet.has(match[1]);
  })
  .map(file => ({ path: file.path, sha256: file.sha256 }))
  .sort((a, b) => a.path.localeCompare(b.path));
const publishedExamContent = sourceExams.map(publishedExamContentFor);
const publishedFingerprint = createHash("sha256")
  .update(JSON.stringify({ exams: publishedExamContent, files: publishedFiles, rubricSha: gitBlobSha(rubricText), programmeTaxonomySha: gitBlobSha(programmeTaxonomyText), programmeRubricSha: gitBlobSha(programmeRubricText), contextTitlesSha: gitBlobSha(contextTitlesText) }))
  .digest("hex");

const exams = [];
const contextGroups = [];
const questions = [];
let contextFragmentCount = 0;
let questionTypeMismatchCount = 0;

for (const exam of sourceExams) {
  const examKey = exam.exam_key;
  const metadata = exam.metadata;
  const examId = metadata.level + "-" + metadata.year + "-t" + metadata.period;
  const prefix = "examenverwerker/0.19/synced-data/exams/" + examKey + "/";
  const files = manifest.files
    .filter(file => file.path.startsWith(prefix))
    .map(file => file.path.slice(prefix.length));
  const fileSet = new Set(files);

  const sourceDocuments = files.filter(file => /^sources\/.*\.pdf$/i.test(file)).map(file => {
    const filename = path.basename(file);
    const exactType = metadata.document_types?.[filename];
    const caseInsensitiveType = Object.entries(metadata.document_types || {})
      .find(([name]) => name.toLowerCase() === filename.toLowerCase())?.[1];
    const type = exactType || caseInsensitiveType || "overig";
    const labels = {
      opgaven: "Opgavenboekje (PDF)",
      correctievoorschrift: "Correctievoorschrift (PDF)",
      aanvulling_correctievoorschrift: "Aanvulling correctievoorschrift (PDF)",
      uitwerkbijlage: "Volledige uitwerkbijlage (PDF)",
      erratum: "Erratum (PDF)"
    };
    return {
      type,
      label: labels[type] || "Examenmateriaal (PDF)",
      filename,
      url: rawBase + examKey + "/" + file
    };
  }).sort((a, b) => {
    const order = { opgaven: 0, correctievoorschrift: 1, aanvulling_correctievoorschrift: 2, uitwerkbijlage: 3 };
    return (order[a.type] ?? 9) - (order[b.type] ?? 9);
  });

  const excludedQuestionNumbers = getExcludedQuestionNumbers(exam);
  const contextRecords = exam.steps?.snippets?.evidence?.contexts || [];
  const contextSelections = (exam.steps?.opgaven_fragments?.evidence?.stitched_selections || [])
    .filter(selection => selection.type === "context");
  assert.equal(contextRecords.length, contextSelections.length, examId + ": contextrecords en contextselecties verschillen");

  const fragments = contextRecords.map((record, index) => {
    const selection = contextSelections[index];
    assert.equal(record.id, selection.id, examId + ": contextvolgorde/ID wijkt af bij fragment " + (index + 1));
    const relativePath = "derived/contexts/selected-context-" + pad(index + 1) + ".png";
    assert.ok(fileSet.has(relativePath), examId + ": contextafbeelding ontbreekt: " + relativePath);
    return {
      id: record.id,
      title: String(record.title || "").trim(),
      questionNumbers: filterQuestionNumbers(selection.question_numbers, excludedQuestionNumbers)
        .sort((a, b) => a - b),
      pageNumber: selection.page_number ?? null,
      top: selection.top ?? null,
      bottom: selection.bottom ?? null,
      imageUrl: rawBase + examKey + "/" + relativePath,
      order: index + 1
    };
  });
  contextFragmentCount += fragments.filter(fragment => fragment.questionNumbers.length > 0).length;

  const parent = fragments.map((_, index) => index);
  for (let left = 0; left < fragments.length; left++) {
    for (let right = left + 1; right < fragments.length; right++) {
      const questionSet = new Set(fragments[left].questionNumbers);
      if (fragments[right].questionNumbers.some(number => questionSet.has(number))) {
        join(parent, left, right);
      }
    }
  }
  const components = new Map();
  fragments.forEach((fragment, index) => {
    const component = root(parent, index);
    if (!components.has(component)) components.set(component, []);
    components.get(component).push(fragment);
  });
  const groupedFragments = [...components.values()].map((items, originalIndex) => ({
    originalIndex,
    fragments: items.sort((a, b) => a.order - b.order),
    questionNumbers: [...new Set(items.flatMap(item => item.questionNumbers))].sort((a, b) => a - b)
  })).filter(group => group.questionNumbers.length > 0)
    .sort((a, b) => a.questionNumbers[0] - b.questionNumbers[0]);

  const officialContextTitles = contextTitles[examId];
  if (officialContextTitles) {
    assert.ok(officialContextTitles.length >= groupedFragments.length,
      examId + ": er ontbreken officiële contexttitels voor de overgebleven contextgroepen");
  }

  const groupIdByQuestion = new Map();
  const examGroups = groupedFragments.map((group, index) => {
    const id = examKey + "-context-" + pad(index + 1);
    for (const number of group.questionNumbers) {
      assert.ok(!groupIdByQuestion.has(number), examId + ": vraag " + number + " hoort bij meerdere contextgroepen");
      groupIdByQuestion.set(number, id);
    }
    const title = officialContextTitles?.[group.originalIndex] || group.fragments[0]?.title || "";
    assert.ok(title && !/^(?:automatisch contextvoorstel|context bij vragen|handmatig geselecteerde context|titel niet beschikbaar)/i.test(title) && title.toLowerCase() !== "context",
      examId + ": context " + (index + 1) + " heeft nog geen herkenbare inhoudelijke titel");
    return {
      id,
      examKey,
      examId,
      level: metadata.level,
      year: metadata.year,
      period: metadata.period,
      title,
      description: "",
      questionNumbers: group.questionNumbers,
      questionIds: [],
      sourcePages: [...new Set(group.fragments.map(fragment => fragment.pageNumber)
        .filter(Number.isInteger))].sort((a, b) => a - b),
      fragments: group.fragments
    };
  });

  const analyses = new Map((exam.steps?.opgaven_analyse?.evidence?.questions || [])
    .map(question => [question.question_number, question]));
  const answerQuestions = filterQuestionRecords(
    exam.steps?.antwoorden?.evidence?.questions || [], excludedQuestionNumbers
  );
  const rubricAssignments = new Map(
    (exam.steps?.rubricering?.evidence?.questions || [])
      .map(item => [Number(item.question_number), item])
  );
  // Niet iedere examenvraag heeft een afzonderlijk contextfragment. Houd ook
  // die vragen oefenbaar door ze in een expliciete zelfstandige groep te plaatsen.
  for (const answer of answerQuestions) {
    const number = Number(answer.question_number);
    if (!groupIdByQuestion.has(number)) {
      const id = examKey + "-standalone-" + pad(number);
      groupIdByQuestion.set(number, id);
      examGroups.push({
        id, examKey, examId,
        level: metadata.level, year: metadata.year, period: metadata.period,
        title: "Losse vraag " + number,
        description: "",
        questionNumbers: [number], questionIds: [], sourcePages: [], fragments: [],
        standalone: true
      });
    }
  }
  examGroups.sort((a, b) => a.questionNumbers[0] - b.questionNumbers[0]);
  for (const answer of answerQuestions) {
    const number = answer.question_number;
    const analysis = analyses.get(number);
    assert.ok(analysis, examId + ": vraaganalyse ontbreekt voor vraag " + number);
    const imagePrefix = "selected-question-" + pad(number);
    const candidates = files.filter(file =>
      file.startsWith("derived/opgaven_fragments/" + imagePrefix) && file.endsWith(".png")
    ).map(file => path.basename(file));

    let selectedImage = selectedQuestionOverrides[examKey]?.[number] || null;
    if (!selectedImage) {
      const unhashed = candidates.filter(name => name === imagePrefix + ".png");
      const hashed = candidates.filter(name => name !== imagePrefix + ".png");
      if (unhashed.length === 1) selectedImage = unhashed[0];
      else if (unhashed.length === 0 && hashed.length === 1) selectedImage = hashed[0];
      else {
        throw new Error(examId + ": vraag " + number + " heeft geen unieke definitieve vraagafbeelding: " + candidates.join(", "));
      }
    }
    assert.ok(fileSet.has("derived/opgaven_fragments/" + selectedImage),
      examId + ": geselecteerde vraagafbeelding ontbreekt: " + selectedImage);

    const sourcePages = files.map(file => {
      const match = file.match(/^derived\/opgaven_fragments\/question-(\d+)-\1-page-(\d+)\.png$/);
      return match && Number(match[1]) === number ? Number(match[2]) : null;
    }).filter(Number.isInteger).sort((a, b) => a - b);

    const answerText = String(answer.answer_text ?? "");
    const correctAnswerLetters = resolveCorrectAnswerLetters(answerText, answer.answer_kind);
    const answerLetter = correctAnswerLetters[0] || null;
    const scoreOverride = getUnconditionalScoreOverride(answer.score_override ?? answer.erratum_score_override);
    const options = analysis.options || [];
    const closedAnswerForm = analysis.closed_answer_form || closedAnswerFormOverrides[examKey]?.[number] || null;
    const interactionType = resolvePublishedInteractionType({
      analysis,
      answer,
      options,
      answerLetter,
      closedAnswerForm,
      override: interactionTypeOverrides[metadata.level + "-" + metadata.year + "-t" + metadata.period + "-q" + pad(number)]
    });

    const rubricKey = (metadata.level === "havo" ? "ha" : "vw") +
      String(metadata.year).slice(-2) + "t" + metadata.period + "-" + number;
    const programmeRubricItem = programmeRubricByKey.get(examKey + "-" + Number(number));
    const programmeCurrentFramework = programmeTaxonomies.programmeFrameworks?.[metadata.level]?.current;
    const programmeCurrentAssignment = programmeRubricItem?.current;
    const programmeCurrentTerm = programmeCurrentAssignment?.status === "no_direct_match"
      ? null
      : programmeCurrentFramework?.endterms.find(term => term.code === programmeCurrentAssignment?.endterm_code);
    const legacyRubricItem = rubricAssignments.get(Number(number)) || rubricByKey.get(rubricKey);
    // A reviewed dual-programme classification takes precedence over an older
    // historical/legacy theme assignment. The latter remains fallback-only.
    const rubricItem = programmeRubricItem ? {
      theme: programmeCurrentTerm?.suggestedTheme || null,
      concept: programmeCurrentAssignment?.concept_code || null,
      end: programmeCurrentTerm?.label || null,
      source: programmeCurrentAssignment?.status === "no_direct_match"
        ? "dual-programme-rubric-no-direct-match"
        : "dual-programme-rubric",
      reviewed: programmeRubricItem.reviewed === true
    } : legacyRubricItem;
    const isCurrentNoDirectMatch = programmeCurrentAssignment?.status === "no_direct_match";
    if (!rubricItem || (!isCurrentNoDirectMatch && (!rubricItem.theme || !rubricItem.concept || !rubricItem.end))) {
      throw new Error(examId + ": vraag " + number + " is gepubliceerd zonder volledige thema-/eindtermrubricering");
    }
    if (["docent-review", "legacy-curated-rubric"].includes(rubricItem.source) && rubricItem.reviewed !== true) {
      throw new Error(examId + ": vraag " + number + " heeft een rubricering die nog niet is bevestigd");
    }
    if (rubricItem.source && !["docent-review", "legacy-curated-rubric", "historical-curated-rubric", "dual-programme-rubric", "dual-programme-rubric-no-direct-match"].includes(rubricItem.source)) {
      throw new Error(examId + ": vraag " + number + " heeft een onbekende rubriceringsherkomst");
    }
    if (rubricItem.source === "automatic-keyword-suggestion") {
      throw new Error(examId + ": vraag " + number + " bevat alleen een automatische suggestie en is niet docentbevestigd");
    }
    const classificationSource = rubricItem.source === "docent-review"
      ? "teacher-reviewed"
      : rubricItem.source === "legacy-curated-rubric"
        ? "legacy-curated-rubric"
        : rubricItem.source === "historical-curated-rubric"
          ? "historical-curated-rubric"
          : rubricItem.source === "dual-programme-rubric" || rubricItem.source === "dual-programme-rubric-no-direct-match"
            ? "dual-programme-ai-reviewed"
            : metadata.year === 2023 ? "reviewed-rubric-2023" : "existing-rubric-2024-2026";
    let futureClassification = null;
    const rubricEvidence = exam.steps?.rubricering?.evidence || {};
    const requiresDualProgramme = metadata.level === "havo" && [2021, 2022].includes(Number(metadata.year)) && !programmeRubricItem;
    if (requiresDualProgramme) {
      assert.equal(rubricEvidence.rubricering_mode, "dual_programme",
        examId + ": historisch havo-examen kan niet worden gepubliceerd zonder beide curriculumkoppelingen");
    }
    if (rubricEvidence.rubricering_mode === "dual_programme") {
      const currentFramework = programmeTaxonomies.programmeFrameworks?.[metadata.level]?.current;
      const futureFramework = programmeTaxonomies.programmeFrameworks?.[metadata.level]?.from2029;
      const futureAssignment = rubricItem.future_programme;
      assert.ok(["havo", "vwo"].includes(metadata.level),
        examId + ": dubbele rubricering vereist een bekend examenniveau (havo/vwo)");
      assert.ok(currentFramework && futureFramework,
        examId + ": curriculumbronnen voor de dubbele rubricering ontbreken");
      assert.equal(rubricEvidence.current_programme_id, currentFramework.id,
        examId + ": de huidige curriculumbron is veranderd");
      const currentTerm = currentFramework.endterms.find(item => item.label === rubricItem.end);
      assert.ok(currentTerm, examId + ": vraag " + number + " heeft geen geldige eindterm uit het huidige programma");
      assert.ok(currentTerm.concepts?.includes(rubricItem.concept),
        examId + ": vraag " + number + " heeft geen geldig concept uit de huidige syllabus");
      assert.ok(programmeTaxonomies.themes?.includes(rubricItem.theme),
        examId + ": vraag " + number + " heeft geen geldig BioScope-thema");
      assert.equal(rubricEvidence.future_programme_id, futureFramework.id,
        examId + ": de SLO-curriculumbron is veranderd");
      assert.ok(futureAssignment?.reviewed === true,
        examId + ": vraag " + number + " heeft geen gecontroleerde koppeling aan het nieuwe programma");
      assert.equal(futureAssignment.source, futureFramework.id,
        examId + ": vraag " + number + " verwijst naar een onbekende curriculumbron");
      if (futureAssignment.status === "mapped") {
        const term = futureFramework.endterms.find(item => item.id === futureAssignment.endterm_id);
        assert.ok(term, examId + ": vraag " + number + " verwijst naar een onbekende SLO-eindterm");
        assert.equal(futureAssignment.endterm_label, term.label);
        assert.equal(futureAssignment.subdomain_code, term.subdomain_code);
        assert.equal(futureAssignment.subdomain, term.subdomain);
        futureClassification = {
          status: "mapped",
          endterm_id: term.id,
          endterm_label: term.label,
          subdomain_code: term.subdomain_code,
          subdomain: term.subdomain,
          allocation: term.allocation ?? null,
          framework_id: futureFramework.id,
          framework_label: futureFramework.label,
          source: futureFramework.source,
          reviewed: true
        };
      } else if (futureAssignment.status === "no_direct_match") {
        const reason = String(futureAssignment.reason || "").trim();
        assert.ok(reason && reason.length <= 1000,
          examId + ": vraag " + number + " heeft geen onderbouwde reden voor een ontbrekende directe koppeling");
        futureClassification = {
          status: "no_direct_match",
          reason,
          framework_id: futureFramework.id,
          framework_label: futureFramework.label,
          source: futureFramework.source,
          reviewed: true
        };
      } else {
        throw new Error(examId + ": vraag " + number + " heeft geen geldige toekomstige programmakoppeling");
      }
    }

    let programmeClassification = null;
    if (programmeRubricItem) {
      assert.equal(programmeRubricItem.exam_key, examKey, examId + ": programmarubricering verwijst naar een verkeerd examendossier");
      assert.equal(programmeRubricItem.level, metadata.level, examId + ": programmarubricering heeft een verkeerd niveau");
      assert.equal(Number(programmeRubricItem.year), Number(metadata.year), examId + ": programmarubricering heeft een verkeerd jaar");
      assert.equal(Number(programmeRubricItem.period), Number(metadata.period), examId + ": programmarubricering heeft een verkeerd tijdvak");
      assert.equal(Number(programmeRubricItem.question_number), Number(number), examId + ": programmarubricering heeft een verkeerd vraagnummer");
      assert.ok(programmeRubricItem.reviewed === true &&
        ["ai_reviewed", "teacher_reviewed"].includes(programmeRubricItem.review_status),
        examId + ": vraag " + number + " heeft geen expliciet gecontroleerde programmarubricering");
      const currentFramework = programmeTaxonomies.programmeFrameworks?.[metadata.level]?.current;
      const futureFramework = programmeTaxonomies.programmeFrameworks?.[metadata.level]?.from2029;
      assert.ok(currentFramework && futureFramework, examId + ": curriculumbronnen ontbreken voor " + metadata.level);
      const currentAssignment = programmeRubricItem.current;
      assert.equal(currentAssignment?.framework_id, currentFramework.id,
        examId + ": vraag " + number + " verwijst naar een onbekend huidig examenprogramma");
      assert.ok(String(currentAssignment.rationale || "").trim().length >= 20,
        examId + ": vraag " + number + " mist een inhoudelijke motivering voor het huidige programma");
      let currentResult;
      if (currentAssignment.status === "no_direct_match") {
        const reason = String(currentAssignment.reason || "").trim();
        assert.ok(reason.length >= 20 && reason.length <= 1000,
          examId + ": vraag " + number + " heeft geen onderbouwde reden voor een ontbrekende CvTE-koppeling");
        currentResult = {
          status: "no_direct_match",
          reason,
          framework_id: currentFramework.id,
          framework_label: currentFramework.label,
          source: currentFramework.source,
          rationale: currentAssignment.rationale,
          reviewed: true
        };
      } else {
        const currentTerm = currentFramework.endterms.find(term => term.code === currentAssignment.endterm_code);
        assert.ok(currentTerm, examId + ": vraag " + number + " bevat een onbekende CvTE-eindtermcode");
        assert.equal(currentAssignment.endterm_label, currentTerm.label,
          examId + ": vraag " + number + " heeft een afwijkend label bij de CvTE-eindterm");
        assert.ok(currentTerm.concepts?.includes(currentAssignment.concept_code),
          examId + ": vraag " + number + " bevat een onbekend sub-concept bij de CvTE-eindterm");
        currentResult = {
          status: "mapped",
          framework_id: currentFramework.id,
          framework_label: currentFramework.label,
          source: currentFramework.source,
          endterm_code: currentTerm.code,
          endterm: currentTerm.label,
          concept_code: currentAssignment.concept_code,
          rationale: currentAssignment.rationale,
          reviewed: true
        };
      }
      const futureAssignment = programmeRubricItem.from2029;
      assert.equal(futureAssignment?.framework_id, futureFramework.id,
        examId + ": vraag " + number + " verwijst naar een onbekend SLO-programma");
      assert.ok(String(futureAssignment.rationale || "").trim().length >= 20,
        examId + ": vraag " + number + " mist een inhoudelijke motivering voor het SLO-programma");
      let futureResult;
      if (futureAssignment.status === "mapped") {
        const term = futureFramework.endterms.find(item => item.id === futureAssignment.endterm_id);
        assert.ok(term, examId + ": vraag " + number + " verwijst naar een onbekende SLO-eindterm");
        assert.equal(futureAssignment.endterm_label, term.label);
        assert.equal(futureAssignment.subdomain_code, term.subdomain_code);
        assert.equal(futureAssignment.subdomain, term.subdomain);
        futureResult = {
          status: "mapped",
          endterm_id: term.id,
          endterm_label: term.label,
          subdomain_code: term.subdomain_code,
          subdomain: term.subdomain,
          framework_id: futureFramework.id,
          framework_label: futureFramework.label,
          source: futureFramework.source,
          rationale: futureAssignment.rationale,
          reviewed: true
        };
      } else if (futureAssignment.status === "no_direct_match") {
        const reason = String(futureAssignment.reason || "").trim();
        assert.ok(reason.length >= 20 && reason.length <= 1000,
          examId + ": vraag " + number + " heeft geen onderbouwde reden voor no_direct_match");
        futureResult = {
          status: "no_direct_match",
          reason,
          framework_id: futureFramework.id,
          framework_label: futureFramework.label,
          source: futureFramework.source,
          rationale: futureAssignment.rationale,
          reviewed: true
        };
      } else {
        throw new Error(examId + ": vraag " + number + " heeft geen geldige SLO-status");
      }
      const evidence = programmeRubricItem.evidence || {};
      assert.ok(fileSet.has(String(evidence.question_image || "").replace(prefix, "")),
        examId + ": vraag " + number + " verwijst naar een vraagbeeld dat niet bij dit bronexamen hoort");
      for (const contextImage of evidence.context_images || []) {
        assert.ok(fileSet.has(String(contextImage).replace(prefix, "")),
          examId + ": vraag " + number + " verwijst naar een contextbeeld dat niet bij dit bronexamen hoort");
      }
      assert.equal(evidence.answer_model?.path, "examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json",
        examId + ": vraag " + number + " mist de verwijzing naar het correctiemodel");
      programmeClassification = {
        current: currentResult,
        from2029: futureResult,
        review_status: programmeRubricItem.review_status
      };
    }
    const questionId = examId + "-q" + pad(number);
    const contextGroupId = groupIdByQuestion.get(number);
    assert.ok(contextGroupId, examId + ": vraag " + number + " heeft geen contextgroep");

    const question = {
      id: questionId,
      examKey,
      examId,
      level: metadata.level,
      year: metadata.year,
      period: metadata.period,
      number,
      questionType: analysis.question_type || null,
      answerKind: answer.answer_kind || null,
      interactionType,
      closedAnswerForm,
      closedAnswerItemCount: interactionType === "gesloten" ? (closedAnswerItemCountOverrides[examKey]?.[number] ?? null) : null,
      maxPoints: resolveQuestionMaxPoints(analysis, answer, scoreOverride),
      options,
      optionsReviewed: Boolean(analysis.options_reviewed),
      answerText,
      cvMaxPoints: resolveEffectiveCvMaxPoints(answer, scoreOverride),
      opgavenMaxPoints: answer.opgaven_max_points ?? null,
      pointsMatch: answer.points_match ?? null,
      scoreOverride,
      supplementPages: answer.supplement_pages || [],
      correctAnswerLetter: interactionType === "meerkeuze" && answerLetter ? answerLetter : null,
      // Do not serialize empty accepted-answer lists: only MC items with an explicitly
      // parsed answer set get this property; open/closed items keep the old schema.
      ...(interactionType === "meerkeuze" && correctAnswerLetters.length ? { correctAnswerLetters } : {}),
      classification: rubricItem ? {
        status: isCurrentNoDirectMatch ? "no_direct_match" : "classified",
        theme: rubricItem.theme || null,
        concept: rubricItem.concept || null,
        end: rubricItem.end || null,
        source: isCurrentNoDirectMatch ? "dual-programme-ai-reviewed" : classificationSource,
        ...(programmeClassification ? { programmes: programmeClassification } : futureClassification ? {
          programmes: {
            current: {
              framework_id: programmeTaxonomies.programmeFrameworks[metadata.level].current.id,
              framework_label: programmeTaxonomies.programmeFrameworks[metadata.level].current.label,
              endterm_code: currentTerm.code,
              endterm: rubricItem.end,
              concept: rubricItem.concept,
              source: programmeTaxonomies.programmeFrameworks[metadata.level].current.source
            },
            from2029: futureClassification
          }
        } : {})
      } : {
        status: "not_classified",
        theme: null,
        concept: null,
        end: null,
        source: null
      },
      classificationConflict: analysis.question_type !== answer.answer_kind,
      contextGroupId,
      sourcePages,
      questionImages: [{
        url: rawBase + examKey + "/derived/opgaven_fragments/" + selectedImage,
        kind: "selected-question"
      }]
    };
    if (question.classificationConflict) questionTypeMismatchCount++;
    questions.push(question);
    examGroups.find(group => group.id === contextGroupId).questionIds.push(questionId);
  }

  for (const group of examGroups) {
    group.questionIds.sort((a, b) =>
      Number(a.slice(a.lastIndexOf("q") + 1)) - Number(b.slice(b.lastIndexOf("q") + 1))
    );
  }
  contextGroups.push(...examGroups);
  exams.push({
    examKey,
    examId,
    level: metadata.level,
    year: metadata.year,
    period: metadata.period,
    questionCount: answerQuestions.length,
    contextFragmentCount: fragments.filter(fragment => fragment.questionNumbers.length > 0).length,
    contextGroupCount: examGroups.length,
    sourceDocuments
  });
}

assert.ok(questions.length > 0, "De gepubliceerde dataset bevat geen vragen");
const classifiedQuestionCount = questions.filter(question => question.classification.status === "classified").length;
const noDirectMatchQuestionCount = questions.filter(question => question.classification.status === "no_direct_match").length;
const unclassifiedQuestionCount = questions.filter(question => question.classification.status === "not_classified").length;
assert.equal(unclassifiedQuestionCount, 0, "Een gepubliceerd examen bevat vragen zonder rubriceringsbeslissing");
assert.equal(classifiedQuestionCount + noDirectMatchQuestionCount + unclassifiedQuestionCount, questions.length,
  "Niet iedere gepubliceerde vraag heeft een geldige rubriceringsstatus");
const closedInteractions = questions.filter(question => question.interactionType === "gesloten");
assert.equal(closedInteractions.filter(question => question.closedAnswerForm).length, closedInteractions.length,
  "Alle gesloten antwoordvormen moeten brongecontroleerd zijn");
assert.equal(questions.filter(question => question.questionImages.length === 1).length, questions.length,
  "Iedere vraag moet precies één geselecteerde vraagafbeelding hebben");
const groupedQuestionIds = contextGroups.flatMap(group => group.questionIds);
assert.equal(groupedQuestionIds.length, questions.length, "Niet iedere vraag is aan een contextgroep gekoppeld");
assert.equal(new Set(groupedQuestionIds).size, questions.length, "Een vraag is dubbel in contextgroepen opgenomen");
assert.deepEqual(new Set(groupedQuestionIds), new Set(questions.map(question => question.id)), "Contextgroepen en vraaginventaris zijn niet gelijk");
const documentCounts = {};
for (const exam of exams) for (const document of exam.sourceDocuments) documentCounts[document.type] = (documentCounts[document.type] || 0) + 1;
assert.equal(documentCounts.opgaven, exams.length, "Niet ieder gepubliceerd examen heeft een origineel opgavenbestand");
assert.equal(documentCounts.correctievoorschrift, exams.length, "Niet ieder gepubliceerd examen heeft een correctievoorschrift");

const bundle = {
  schemaVersion: "1.0",
  dataVersion: process.env.EXAM_DATA_VERSION || (new Date().toISOString().slice(0, 10) + "-" + sourceCommit.slice(0, 7)),
  source: {
    repository,
    branch: sourceBranch,
    commit: sourceCommit,
    manifestPath: "examenverwerker/0.19/synced-data/sync-manifest.json",
    manifestSha: gitBlobSha(manifestText),
    manifestFileCount: manifest.file_count,
    publishedFingerprint,
    publishedExamKeys,
    learningDatasetPath: "examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json",
    learningDatasetSha: gitBlobSha(learningText),
    rubricPath: "scripts/exam-rubricering.json",
    rubricSha: gitBlobSha(rubricText),
    contextTitlesPath: "scripts/exam-context-titles.json",
    contextTitlesSha: gitBlobSha(contextTitlesText),
    programmeRubricPath: "scripts/exam-programme-rubricering.json",
    programmeRubricSha: gitBlobSha(programmeRubricText),
    rubricStepPath: "examenverwerker/0.19/synced-data/learning/examenverwerker-leerdataset.json"
  },
  totals: {
    examCount: exams.length,
    questionCount: questions.length,
    contextFragmentCount,
    contextGroupCount: contextGroups.length,
    questionImageCount: questions.reduce((sum, question) => sum + question.questionImages.length, 0),
    classifiedQuestionCount,
    noDirectMatchQuestionCount,
    unclassifiedQuestionCount,
    questionTypeMismatchCount,
    programmeRubricQuestionCount: questions.filter(question => Boolean(question.classification?.programmes)).length
  },
  audit: {
    allQuestionsHaveSelectedImages: true,
    allQuestionsHaveContext: true,
    allContextFragmentsHaveImages: true,
    contextFragmentIdsMatchReviewedContextRecords: true,
    questionAndAnswerRecordsJoinedByQuestionNumber: true,
    allQuestionNumbersBelongToExactlyOneContextGroup: true,
    themeRubricExactMatches: classifiedQuestionCount,
    unclassified2023Questions: questions.filter(question =>
      question.year === 2023 && question.classification.status === "not_classified"
    ).length,
    answerTypeConflictsPreserved: true,
    automaticGradingForExplicitAcceptedAnswerLetters: true,
    programmeRubricFileSha: gitBlobSha(programmeRubricText),
    excludedPublishedExamKeysUntilRubricComplete: [],
    questionImageOverrides: {
      "vwo-2026-t1-q03": "selected-question-03-0b5bcb7ac78a.png",
      "vwo-2026-t1-q05": "selected-question-05-d563e8440883.png"
    }
  },
  exams,
  contextGroups,
  questions
};

fs.mkdirSync(path.dirname(outputPath), { recursive: true });
fs.writeFileSync(outputPath, JSON.stringify(bundle, null, 2) + "\n", "utf8");
console.log(JSON.stringify({
  outputPath,
  bytes: fs.statSync(outputPath).size,
  totals: bundle.totals,
  sourceCommit,
  sourceBranch
}, null, 2));
