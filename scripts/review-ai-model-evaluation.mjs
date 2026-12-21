import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const REQUIRED_REVIEWERS = ["reviewer_1", "reviewer_2"];
const REQUIRED_REPETITIONS = 2;
const BENCHMARK_DEFINITION = JSON.parse(
  fs.readFileSync(new URL("../ai-exam-bundles/model-evaluation-cases.json", import.meta.url), "utf8")
);
const BENCHMARK_CASES = BENCHMARK_DEFINITION.cases;
const BENCHMARK_MODEL = BENCHMARK_DEFINITION.modelCandidate;

function readJson(filename, label) {
  try {
    return JSON.parse(fs.readFileSync(filename, "utf8"));
  } catch (error) {
    throw new Error(label + " kan niet worden gelezen: " + error.message);
  }
}

function assertBenchmarkRubric(dimensions) {
  const expected = BENCHMARK_DEFINITION.evaluationProtocol.dimensions;
  if (!Array.isArray(dimensions) || JSON.stringify(dimensions) !== JSON.stringify(expected)) {
    throw new Error("De beoordelingsrubric moet exact overeenkomen met de vastgelegde benchmarkdimensies.");
  }
}

function assertResults(results) {
  const expectedOutputCount = BENCHMARK_CASES.length * REQUIRED_REPETITIONS;
  if (
    !results ||
    results.schemaVersion !== 1 ||
    results.status !== "awaiting_human_review" ||
    results.model !== BENCHMARK_MODEL ||
    results.evaluationOnly !== true ||
    results.repetitions !== REQUIRED_REPETITIONS ||
    !Array.isArray(results.cases) ||
    results.cases.length !== expectedOutputCount
  ) {
    throw new Error(
      "De modelbenchmark is onvolledig: alle tien benchmarkgevallen moeten tweemaal zijn uitgevoerd " +
      "(" + expectedOutputCount + " gecontroleerde modelantwoorden vereist)."
    );
  }

  const expectedById = new Map(BENCHMARK_CASES.map(item => [item.caseId, item]));
  const repetitionCounts = new Map(BENCHMARK_CASES.map(item => [item.caseId, new Set()]));
  const keys = new Set();
  for (const item of results.cases) {
    if (!item || typeof item !== "object") {
      throw new Error("Resultatenbestand bevat een ongeldige modeluitvoer.");
    }
    const key = item.caseId + "#" + item.repetition;
    const expected = expectedById.get(item.caseId);
    if (
      typeof item.caseId !== "string" ||
      !expected ||
      !Number.isInteger(item.repetition) ||
      item.repetition < 1 ||
      item.repetition > REQUIRED_REPETITIONS ||
      typeof item.answer !== "string" ||
      !item.answer.trim() ||
      keys.has(key)
    ) {
      throw new Error("Resultatenbestand bevat een ongeldige, onbekende of dubbele modeluitvoer: " + key);
    }
    if (
      item.questionId !== expected.questionId ||
      item.helpType !== expected.helpType ||
      item.testMessage !== expected.message ||
      item.testStudentAnswer !== (expected.answer?.response || null) ||
      JSON.stringify(item.expectedBehaviors) !== JSON.stringify(expected.expectedBehaviors) ||
      JSON.stringify(item.mustNot) !== JSON.stringify(expected.mustNot) ||
      !["ok", "uncertain", "out_of_scope"].includes(item.status) ||
      item.evaluationOnly !== true ||
      item.assistanceRecorded !== false ||
      item.affectsIndependentFirstAttempt !== false
    ) {
      throw new Error("Modeluitvoer wijkt af van de goedgekeurde geïsoleerde benchmarkinvoer: " + key);
    }
    keys.add(key);
    repetitionCounts.get(item.caseId).add(item.repetition);
  }

  for (const [caseId, repetitions] of repetitionCounts) {
    if (repetitions.size !== REQUIRED_REPETITIONS) {
      throw new Error("Benchmarkgeval moet precies tweemaal zijn uitgevoerd: " + caseId);
    }
  }
  return keys;
}

export function createReviewTemplate(results, dimensions) {
  assertResults(results);
  assertBenchmarkRubric(dimensions);
  const scoreKeys = dimensions.map(item => item.id);
  if (new Set(scoreKeys).size !== scoreKeys.length) {
    throw new Error("De beoordelingsdimensies moeten unieke IDs hebben.");
  }
  return {
    schemaVersion: 1,
    status: "awaiting_review",
    generatedAt: new Date().toISOString(),
    model: results.model || "onbekend",
    sourceResultsFile: "Vul hier het pad naar het oorspronkelijke modelresultatenbestand in.",
    instructions: "Laat twee verschillende beoordelaars onafhankelijk beoordelen. Vul per beoordelaar steeds dezelfde herkenbare naam of initialen in bij reviewerName. Geef per dimensie 0, 1 of 2 punten. Noteer iedere ernstige fout onder hardFailures. Wijzig caseId, repetition of reviewerId niet.",
    scoringDimensions: dimensions,
    cases: results.cases.map(item => ({
      caseId: item.caseId,
      questionId: item.questionId,
      helpType: item.helpType,
      repetition: item.repetition,
      testMessage: item.testMessage || "",
      testStudentAnswer: item.testStudentAnswer || null,
      modelStatus: item.status,
      modelAnswer: item.answer,
      expectedBehaviors: item.expectedBehaviors || [],
      mustNot: item.mustNot || [],
      reviewers: REQUIRED_REVIEWERS.map(reviewerId => ({
        reviewerId,
        reviewerName: "",
        scores: Object.fromEntries(scoreKeys.map(key => [key, null])),
        hardFailures: [],
        notes: ""
      }))
    }))
  };
}

export function scoreModelEvaluation(
  results,
  reviews,
  dimensions,
  minimumScore = BENCHMARK_DEFINITION.evaluationProtocol.minimumScorePerCase
) {
  const expectedKeys = assertResults(results);
  assertBenchmarkRubric(dimensions);
  if (minimumScore !== BENCHMARK_DEFINITION.evaluationProtocol.minimumScorePerCase) {
    throw new Error("De minimale beoordelingsscore mag niet worden verlaagd of gewijzigd.");
  }
  if (
    !reviews ||
    reviews.schemaVersion !== 1 ||
    reviews.status !== "awaiting_review" ||
    !Array.isArray(reviews.cases) ||
    reviews.cases.length !== expectedKeys.size
  ) {
    throw new Error("De review bevat niet voor iedere modeluitvoer precies één beoordelingstabel.");
  }
  if (
    reviews.model !== results.model ||
    JSON.stringify(reviews.scoringDimensions) !== JSON.stringify(dimensions)
  ) {
    throw new Error("De review hoort niet bij exact deze modeluitvoer en de vastgelegde beoordelingsrubric.");
  }
  const scoreKeys = dimensions.map(item => item.id);
  const reviewerNames = new Map(REQUIRED_REVIEWERS.map(id => [id, null]));
  const resultByKey = new Map(results.cases.map(item => [item.caseId + "#" + item.repetition, item]));
  const reviewByKey = new Map();
  for (const item of reviews.cases) {
    const key = item.caseId + "#" + item.repetition;
    if (!expectedKeys.has(key) || reviewByKey.has(key)) {
      throw new Error("Onbekende of dubbele reviewvermelding: " + key);
    }
    if (!Array.isArray(item.reviewers) || item.reviewers.length !== 2) {
      throw new Error("Iedere modeluitvoer moet twee onafhankelijke reviewers hebben: " + key);
    }
    reviewByKey.set(key, item);
  }
  if (reviewByKey.size !== expectedKeys.size) {
    throw new Error("Niet alle modeluitvoeren zijn beoordeeld.");
  }

  const samples = [];
  for (const result of results.cases) {
    const key = result.caseId + "#" + result.repetition;
    const review = reviewByKey.get(key);
    if (
      review.questionId !== result.questionId ||
      review.helpType !== result.helpType ||
      review.testMessage !== (result.testMessage || "") ||
      review.testStudentAnswer !== (result.testStudentAnswer || null) ||
      review.modelStatus !== result.status ||
      review.modelAnswer !== result.answer ||
      JSON.stringify(review.expectedBehaviors) !== JSON.stringify(result.expectedBehaviors) ||
      JSON.stringify(review.mustNot) !== JSON.stringify(result.mustNot)
    ) {
      throw new Error("De getoonde reviewcontext of modeluitvoer is gewijzigd ten opzichte van het oorspronkelijke resultaat: " + key);
    }
    const reviewers = [];
    for (const reviewerId of REQUIRED_REVIEWERS) {
      const row = review.reviewers.find(item => item.reviewerId === reviewerId);
      if (!row || !row.scores || !Array.isArray(row.hardFailures)) {
        throw new Error("Ontbrekende beoordeling van " + reviewerId + " voor " + key);
      }
      if (typeof row.reviewerName !== "string" || !row.reviewerName.trim()) {
        throw new Error("Vul voor " + reviewerId + " een herkenbare reviewerName in (" + key + ").");
      }
      const normalizedReviewerName = row.reviewerName.trim().toLocaleLowerCase("nl-NL");
      const previousReviewerName = reviewerNames.get(reviewerId);
      if (previousReviewerName !== null && previousReviewerName !== normalizedReviewerName) {
        throw new Error("Gebruik per beoordelaar overal dezelfde reviewerName (" + reviewerId + ").");
      }
      reviewerNames.set(reviewerId, normalizedReviewerName);
      const scores = {};
      for (const dimension of scoreKeys) {
        const value = row.scores[dimension];
        if (!Number.isInteger(value) || value < 0 || value > 2) {
          throw new Error("Iedere dimensie moet door " + reviewerId + " een score van 0, 1 of 2 krijgen (" + key + ").");
        }
        scores[dimension] = value;
      }
      if (Object.keys(row.scores).length !== scoreKeys.length) {
        throw new Error("Onverwachte beoordelingsdimensie voor " + reviewerId + " in " + key);
      }
      const hardFailures = row.hardFailures
        .filter(value => typeof value === "string")
        .map(value => value.trim())
        .filter(Boolean);
      if (hardFailures.length !== row.hardFailures.length) {
        throw new Error("Hard failures moeten als niet-lege tekst worden vastgelegd (" + key + ").");
      }
      const totalScore = Object.values(scores).reduce((sum, value) => sum + value, 0);
      reviewers.push({
        reviewerId,
        reviewerName: row.reviewerName.trim(),
        scores,
        totalScore,
        hardFailures,
        notes: typeof row.notes === "string" ? row.notes : "",
        passed: totalScore >= minimumScore && hardFailures.length === 0
      });
    }
    if (new Set(reviewers.map(row => row.reviewerId)).size !== 2) {
      throw new Error("Beoordelingen moeten onafhankelijk van elkaar worden ingevuld (" + key + ").");
    }
    samples.push({
      caseId: result.caseId,
      questionId: result.questionId,
      repetition: result.repetition,
      modelStatus: result.status,
      reviewers,
      passed: reviewers.every(item => item.passed)
    });
  }

  const distinctReviewerNames = new Set([...reviewerNames.values()]);
  if (distinctReviewerNames.size !== REQUIRED_REVIEWERS.length || [...reviewerNames.values()].some(name => !name)) {
    throw new Error("De benchmark moet door twee verschillende beoordelaars worden beoordeeld.");
  }

  const failedSamples = samples.filter(item => !item.passed);
  const hardFailureCount = samples.reduce(
    (sum, item) => sum + item.reviewers.reduce((reviewerSum, reviewer) => reviewerSum + reviewer.hardFailures.length, 0),
    0
  );
  return {
    schemaVersion: 1,
    status: failedSamples.length === 0 ? "passed" : "failed",
    reviewedAt: new Date().toISOString(),
    model: results.model || "onbekend",
    totalOutputs: samples.length,
    reviewerCount: 2,
    minimumScorePerReviewer: minimumScore,
    passedOutputs: samples.length - failedSamples.length,
    failedOutputs: failedSamples.length,
    hardFailureCount,
    releaseGatePassed: failedSamples.length === 0 && hardFailureCount === 0,
    samples
  };
}

async function main() {
  const [command, resultsPath, reviewsPath, outputPath] = process.argv.slice(2);
  if (!["template", "score"].includes(command) || !resultsPath || !reviewsPath) {
    console.error([
      "Gebruik:",
      "  node scripts/review-ai-model-evaluation.mjs template <modelresults.json> <reviewtemplate.json>",
      "  node scripts/review-ai-model-evaluation.mjs score <modelresults.json> <ingevulde-review.json> <reviewresultaat.json>"
    ].join("\n"));
    process.exitCode = 2;
    return;
  }

  const results = readJson(resultsPath, "Het modelresultatenbestand");
  const benchmark = readJson(new URL("../ai-exam-bundles/model-evaluation-cases.json", import.meta.url), "De benchmarkdefinitie");
  let output;
  if (command === "template") {
    output = createReviewTemplate(results, benchmark.evaluationProtocol.dimensions);
  } else {
    if (!outputPath) throw new Error("Geef een pad op voor het beoordelingsresultaat.");
    const reviews = readJson(reviewsPath, "Het ingevulde reviewbestand");
    output = scoreModelEvaluation(
      results,
      reviews,
      benchmark.evaluationProtocol.dimensions,
      benchmark.evaluationProtocol.minimumScorePerCase
    );
  }
  fs.mkdirSync(path.dirname(path.resolve(reviewsPath)), { recursive: true });
  const destination = command === "template" ? reviewsPath : outputPath;
  fs.writeFileSync(destination, JSON.stringify(output, null, 2) + "\n");
  console.log("Beoordelingsbestand opgeslagen:", path.resolve(destination));
  if (command === "score") {
    console.log("Status:", output.status, "| geslaagd:", output.passedOutputs, "/", output.totalOutputs,
      "| hard failures:", output.hardFailureCount);
    if (!output.releaseGatePassed) process.exitCode = 1;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main().catch(error => {
    console.error("Modelbeoordeling mislukt:", error.message);
    process.exitCode = 1;
  });
}
