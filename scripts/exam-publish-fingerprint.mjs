import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";

const examOrder = { havo: 0, vwo: 1 };

function gitBlobSha(content) {
  const bytes = Buffer.from(content, "utf8");
  return createHash("sha1").update("blob " + bytes.length + "\0").update(bytes).digest("hex");
}

export function calculatePublishedExamFingerprint(manifest, learning, rubricText = "", contextTitlesText = "") {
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
      const match = file.path.match(/\\/exams\\/([^/]+)\\//);
      return match && publishedKeySet.has(match[1]);
    })
    .map(file => ({ path: file.path, sha256: file.sha256 }))
    .sort((a, b) => a.path.localeCompare(b.path));
  const publishedExamContent = sourceExams.map(exam => ({
    exam_key: exam.exam_key,
    metadata: exam.metadata,
    documents: exam.documents,
    steps: Object.fromEntries([
      "opgaven_analyse", "antwoorden", "relaties", "rubricering",
      "opgaven_fragments", "snippets"
    ].map(key => [key, exam.steps?.[key]?.evidence || null]))
  }));
  const publishedFingerprint = createHash("sha256")
    .update(JSON.stringify({
      exams: publishedExamContent,
      files: publishedFiles,
      rubricSha: gitBlobSha(rubricText),
      contextTitlesSha: gitBlobSha(contextTitlesText)
    }))
    .digest("hex");
  return { sourceExams, publishedExamKeys, publishedFingerprint };
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  const sourceRoot = path.resolve(process.argv[2] || "");
  if (!process.argv[2]) {
    console.error("Gebruik: node scripts/exam-publish-fingerprint.mjs <pad-naar-synced-data> [rubricbestand] [contexttitelbestand]");
    process.exit(2);
  }
  const manifest = JSON.parse(fs.readFileSync(path.join(sourceRoot, "sync-manifest.json"), "utf8"));
  const learning = JSON.parse(fs.readFileSync(path.join(sourceRoot, "learning", "examenverwerker-leerdataset.json"), "utf8"));
  const rubricPath = path.resolve(process.argv[3] || "scripts/exam-rubricering.json");
  const contextTitlesPath = path.resolve(process.argv[4] || "scripts/exam-context-titles.json");
  const rubricText = fs.readFileSync(rubricPath, "utf8");
  const contextTitlesText = fs.readFileSync(contextTitlesPath, "utf8");
  const result = calculatePublishedExamFingerprint(manifest, learning, rubricText, contextTitlesText);
  process.stdout.write(JSON.stringify({
    publishedFingerprint: result.publishedFingerprint,
    publishedExamKeys: result.publishedExamKeys,
    publishedExamCount: result.sourceExams.length
  }) + "\n");
}
