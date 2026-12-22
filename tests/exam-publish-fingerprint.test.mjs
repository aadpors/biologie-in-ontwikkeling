import test from "node:test";
import assert from "node:assert/strict";
import { calculatePublishedExamFingerprint } from "../scripts/exam-publish-fingerprint.mjs";
import { PUBLICATION_LOGIC_REVISION } from "../scripts/exam-publication-revision.mjs";

const manifest = { files: [] };
const learning = { exams: [] };
const stableInputs = ["rubric", "context titles", JSON.stringify({ questions: [], exams: [] }), "taxonomy"];

test("external source-document overrides participate in the published fingerprint", () => {
  const first = calculatePublishedExamFingerprint(
    manifest, learning, ...stableInputs, JSON.stringify({source:"https://www.examenblad.nl/a.pdf"})
  );
  const same = calculatePublishedExamFingerprint(
    manifest, learning, ...stableInputs, JSON.stringify({source:"https://www.examenblad.nl/a.pdf"})
  );
  const changed = calculatePublishedExamFingerprint(
    manifest, learning, ...stableInputs, JSON.stringify({source:"https://www.examenblad.nl/b.pdf"})
  );
  assert.equal(first.publishedFingerprint, same.publishedFingerprint,
    "Dezelfde fallbacklijst moet een reproduceerbare fingerprint geven");
  assert.notEqual(first.publishedFingerprint, changed.publishedFingerprint,
    "Een gewijzigde officiële bron-PDF moet een nieuwe publicatiefingerprint geven");
});


test("publication logic revision participates in the published fingerprint", () => {
  const current = calculatePublishedExamFingerprint(
    manifest, learning, ...stableInputs, JSON.stringify({source:"https://www.examenblad.nl/a.pdf"})
  );
  const priorLogic = calculatePublishedExamFingerprint(
    manifest, learning, ...stableInputs, JSON.stringify({source:"https://www.examenblad.nl/a.pdf"}), "previous-logic-revision"
  );
  assert.equal(current.publicationLogicRevision, PUBLICATION_LOGIC_REVISION);
  assert.notEqual(current.publishedFingerprint, priorLogic.publishedFingerprint,
    "Een wijziging aan de publicatielogica moet de datasetpreview opnieuw laten bouwen");
});
