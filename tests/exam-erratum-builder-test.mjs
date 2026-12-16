import assert from "node:assert/strict";
import {
  getExcludedQuestionNumbers,
  filterQuestionNumbers,
  filterQuestionRecords
} from "../scripts/exam-erratum-utils.mjs";

const exam = {
  steps: {
    erratum: {
      evidence: {
        excluded_question_numbers: [22, 22, "23", 0, -1, 61]
      }
    }
  }
};
const excluded = getExcludedQuestionNumbers(exam);
assert.deepEqual([...excluded], [22, 61]);
assert.deepEqual(filterQuestionNumbers([21, 22, 23, 61], excluded), [21, 23]);
assert.deepEqual(
  filterQuestionRecords([
    {question_number: 21},
    {question_number: 22},
    {question_number: 23},
    {question_number: 61}
  ], excluded),
  [{question_number: 21}, {question_number: 23}]
);
assert.deepEqual(filterQuestionNumbers([22], excluded), []);
process.stdout.write("Erratum publication filters: vraag 22 wordt uitgesloten, overige vragen blijven behouden.\n");
