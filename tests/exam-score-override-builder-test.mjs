import assert from "node:assert/strict";
import {
  getUnconditionalScoreOverride,
  resolveEffectiveCvMaxPoints,
  resolveQuestionMaxPoints
} from "../scripts/exam-score-override-utils.mjs";

const confirmed = getUnconditionalScoreOverride({
  action: "score_override",
  score_points: 2,
  award: "always",
  confidence: "explicit",
  source: "HA-1018-a-19-1-c-A2.pdf",
  evidence: "Vraag 5: altijd 2 scorepunten toekennen, ongeacht het antwoord."
});
assert.deepEqual(confirmed, {
  award: "always",
  scorePoints: 2,
  source: "HA-1018-a-19-1-c-A2.pdf",
  evidence: "Vraag 5: altijd 2 scorepunten toekennen, ongeacht het antwoord."
});

assert.equal(
  resolveQuestionMaxPoints({max_points: 1}, {opgaven_max_points: 1, cv_max_points: 1}, confirmed),
  2,
  "The confirmed CV supplement rule must override the source question's maximum score."
);
assert.equal(
  resolveEffectiveCvMaxPoints({cv_max_points: 1}, confirmed),
  2,
  "The published CV maximum must also reflect the confirmed supplement rule."
);
assert.equal(
  resolveEffectiveCvMaxPoints({cv_max_points: 1}, null),
  1,
  "Without a confirmed override, the original CV maximum remains unchanged."
);
assert.equal(
  resolveQuestionMaxPoints({max_points: 1}, {opgaven_max_points: 1, cv_max_points: 2}, null),
  1,
  "Without a confirmed override, the original question maximum remains authoritative."
);
assert.equal(
  getUnconditionalScoreOverride({...confirmed, confidence: "low"}),
  null,
  "A non-explicit suggestion must not affect publication."
);
assert.equal(
  getUnconditionalScoreOverride({...confirmed, award: "conditional"}),
  null,
  "A conditional score rule must not affect publication."
);
assert.equal(
  getUnconditionalScoreOverride({...confirmed, score_points: 21}),
  null,
  "Out-of-range score values must not affect publication."
);

process.stdout.write("CV supplement score override publication rules: passed.\n");
