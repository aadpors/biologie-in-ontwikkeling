import test from "node:test";
import assert from "node:assert/strict";
import { resolveContextGroupQuestionNumbers } from "../scripts/exam-context-group-utils.mjs";
import { filterQuestionNumbers } from "../scripts/exam-erratum-utils.mjs";

test("uses the reviewed full context-group membership instead of the narrower crop anchor numbers", () => {
  const selection = {
    question_numbers: [12],
    context_group_question_numbers: [12, 13, 14, 15, 16, 17]
  };
  assert.deepEqual(resolveContextGroupQuestionNumbers(selection), [12, 13, 14, 15, 16, 17]);
  assert.deepEqual(
    filterQuestionNumbers(resolveContextGroupQuestionNumbers(selection), new Set([16])),
    [12, 13, 14, 15, 17]
  );
});

test("preserves compatibility with older context selections that have no group membership field", () => {
  assert.deepEqual(
    resolveContextGroupQuestionNumbers({ question_numbers: [4, 5, 6] }),
    [4, 5, 6]
  );
  assert.deepEqual(resolveContextGroupQuestionNumbers({}), []);
  assert.deepEqual(resolveContextGroupQuestionNumbers(null), []);
});
