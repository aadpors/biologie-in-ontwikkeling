import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { publishedExamContentFor } from "./exam-publish-content.mjs";
import { createHash } from "node:crypto";
import { PUBLICATION_LOGIC_REVISION } from "./exam-publication-revision.mjs";

const examOrder = { havo: 0, vwo: 1 };

function gitBlobSha(content) {
  const bytes = Buffer.from(content, "utf8");
  return createHash("sha1").update("blob " + bytes.length + "\0").update(bytes).digest("hex");
}

export function calculatePublishedExamFingerprint(
  manifest,
  learning,
  rubricText = "",
  contextTitlesText = "",
  programmeRubricText = "",
  programmeTaxonomyText = "",
  sourceDocumentOverridesText = "",
  publicationLogicRevision = PUBLICATION_LOGIC_REVISION,
  contextGroupOverridesText = "",
  programmeRubricOverridesText = ""
) {
  const sourceExams = [...(learning.exams || [])]
    .filter(exam =>
      exam.steps?.publicatie?.status === "complete" &&
      exam.steps?.publicatie?.evidence?.published === true
    )
    .sort((a, b) =>
      examOrder[a.metadata.level] - examOrder[b.metadata.level] ||
      a.metadata.year - b.metadata.year ||
      a.metadata.period - b.metadata.period
    );

  const publishedExamKeys = [...new Set(sourceExams.map(exam => exam.exam_key))].sort();
  const publishedKeySet = new Set(publishedExamKeys);
  const publishedFiles = (manifest.files || [])
    .filter(file => {
      const match = file.path.match(/\/exams\/([^/]+)\//);
      return match && publishedKeySet.has(match[1]);
    })
    .map(file => ({ path: file.path, sha256: file.sha256 }))
    .sort((a, b) => a.path.localeCompare(b.path));
  const publishedExamContent = sourceExams.map(publishedExamContentFor);
  const publishedFingerprint = createHash("sha256")
    .update(JSON.stringify({
      exams: publishedExamContent,
      files: publishedFiles,
      rubricSha: gitBlobSha(rubricText),
      programmeRubricSha: gitBlobSha(programmeRubricText),
      ...(programmeRubricOverridesText ? { programmeRubricOverridesSha: gitBlobSha(programmeRubricOverridesText) } : {}),
      programmeTaxonomySha: gitBlobSha(programmeTaxonomyText),
      contextTitlesSha: gitBlobSha(contextTitlesText),
      sourceDocumentOverridesSha: gitBlobSha(sourceDocumentOverridesText),
      contextGroupOverridesSha: gitBlobSha(contextGroupOverridesText),
      publicationLogicRevision
    }))
    .digest("hex");
  const programmeRubric = programmeRubricText ? JSON.parse(programmeRubricText) : {};
  const programmeRubricQuestionCount = Array.isArray(programmeRubric.questions) ? programmeRubric.questions.length : 0;
  const programmeRubricExamCount = Array.isArray(programmeRubric.exams) ? programmeRubric.exams.length : 0;
  return { sourceExams, publishedExamKeys, publishedFingerprint, programmeRubricQuestionCount, programmeRubricExamCount, publicationLogicRevision };
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  const sourceRoot = path.resolve(process.argv[2] || "");
  if (!process.argv[2]) {
    console.error("Gebruik: node scripts/exam-publish-fingerprint.mjs <pad-naar-synced-data> [rubricbestand] [contexttitelbestand] [programmarubric] [curriculumtaxonomie] [bron-PDF-overrides] [contextgroepscorrecties]");
    process.exit(2);
  }
  const manifest = JSON.parse(fs.readFileSync(path.join(sourceRoot, "sync-manifest.json"), "utf8"));
  const learning = JSON.parse(fs.readFileSync(path.join(sourceRoot, "learning", "examenverwerker-leerdataset.json"), "utf8"));
  const rubricPath = path.resolve(process.argv[3] || "scripts/exam-rubricering.json");
  const contextTitlesPath = path.resolve(process.argv[4] || "scripts/exam-context-titles.json");
  const programmeRubricPath = path.resolve(process.argv[5] || "scripts/exam-programme-rubricering.json");
  const programmeTaxonomyPath = path.resolve(process.argv[6] || "examenverwerker/0.19/rubricering-taxonomy.json");
  const sourceDocumentOverridesPath = path.resolve(process.argv[7] || "scripts/exam-source-document-overrides.json");
  const contextGroupOverridesPath = path.resolve(process.argv[8] || "scripts/exam-context-group-overrides.json");
  const programmeRubricOverridesPath = path.resolve("scripts/exam-programme-rubricering-overrides.json");
  const rubricText = fs.readFileSync(rubricPath, "utf8");
  const contextTitlesText = fs.readFileSync(contextTitlesPath, "utf8");
  const programmeRubricText = fs.readFileSync(programmeRubricPath, "utf8");
  const programmeTaxonomyText = fs.readFileSync(programmeTaxonomyPath, "utf8");
  const sourceDocumentOverridesText = fs.readFileSync(sourceDocumentOverridesPath, "utf8");
  const contextGroupOverridesText = fs.readFileSync(contextGroupOverridesPath, "utf8");
  const programmeRubricOverridesText = fs.readFileSync(programmeRubricOverridesPath, "utf8");
  const result = calculatePublishedExamFingerprint(
    manifest, learning, rubricText, contextTitlesText, programmeRubricText, programmeTaxonomyText,
    sourceDocumentOverridesText, PUBLICATION_LOGIC_REVISION, contextGroupOverridesText, programmeRubricOverridesText
  );
  process.stdout.write(JSON.stringify({
    publishedFingerprint: result.publishedFingerprint,
    publishedExamKeys: result.publishedExamKeys,
    publishedExamCount: result.sourceExams.length,
    programmeRubricQuestionCount: result.programmeRubricQuestionCount,
    programmeRubricExamCount: result.programmeRubricExamCount,
    publicationLogicRevision: result.publicationLogicRevision
  }) + "\n");
}
