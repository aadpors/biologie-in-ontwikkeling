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


test("context-group membership and fragment-title overrides participate in the published fingerprint", () => {
  const sourceDocumentOverrides = JSON.stringify({source:"https://www.examenblad.nl/a.pdf"});
  const firstOverrides = JSON.stringify({
    schemaVersion: 1,
    exams: {
      "havo-2021-t1": {
        questionNumbersBySelectionId: {
          "auto-context-before-p11-q19": [19, 20, 21, 22, 23, 24, 25]
        },
        titlesBySelectionId: {
          "auto-context-before-p14-q26": "Zeeslak maakt pijnstiller"
        }
      }
    }
  });
  const changedOverrides = JSON.stringify({
    schemaVersion: 1,
    exams: {
      "havo-2021-t1": {
        questionNumbersBySelectionId: {
          "auto-context-before-p11-q19": [19, 20, 21, 22, 23, 24, 25, 26]
        },
        titlesBySelectionId: {
          "auto-context-before-p14-q26": "Verdachte chrysanten"
        }
      }
    }
  });
  const first = calculatePublishedExamFingerprint(
    manifest, learning, ...stableInputs, sourceDocumentOverrides,
    PUBLICATION_LOGIC_REVISION, firstOverrides
  );
  const same = calculatePublishedExamFingerprint(
    manifest, learning, ...stableInputs, sourceDocumentOverrides,
    PUBLICATION_LOGIC_REVISION, firstOverrides
  );
  const changed = calculatePublishedExamFingerprint(
    manifest, learning, ...stableInputs, sourceDocumentOverrides,
    PUBLICATION_LOGIC_REVISION, changedOverrides
  );
  assert.equal(first.publishedFingerprint, same.publishedFingerprint,
    "Dezelfde visueel gecontroleerde groepsgrenzen moeten reproduceerbaar zijn");
  assert.notEqual(first.publishedFingerprint, changed.publishedFingerprint,
    "Een gewijzigde contextgrens of fragmenttitel moet een nieuwe dataset afdwingen");
});
