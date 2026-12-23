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


test("a visually verified publication override splits an incorrectly overlapping context fragment", () => {
  const selection = {
    id: "auto-context-before-p11-q19",
    question_numbers: [19, 20, 21, 22, 23, 24, 25, 26]
  };
  const overrides = {
    "auto-context-before-p11-q19": [19, 20, 21, 22, 23, 24, 25],
    "auto-context-before-p14-q26": [26, 27, 28]
  };
  assert.deepEqual(
    resolveContextGroupQuestionNumbers(selection, overrides),
    [19, 20, 21, 22, 23, 24, 25]
  );
  assert.deepEqual(
    resolveContextGroupQuestionNumbers({
      id: "auto-context-before-p14-q26",
      question_numbers: [26, 27, 28]
    }, overrides),
    [26, 27, 28]
  );
});

test("explicit publication correction takes precedence over a stale source group-membership field", () => {
  const selection = {
    id: "auto-context-before-p11-q19",
    question_numbers: [19, 20, 21, 22, 23, 24, 25, 26],
    context_group_question_numbers: [19, 20, 21, 22, 23, 24, 25, 26]
  };
  assert.deepEqual(
    resolveContextGroupQuestionNumbers(selection, {
      "auto-context-before-p11-q19": [19, 20, 21, 22, 23, 24, 25]
    }),
    [19, 20, 21, 22, 23, 24, 25]
  );
});
