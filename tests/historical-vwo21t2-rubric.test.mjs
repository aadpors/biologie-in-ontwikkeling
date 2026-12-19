import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const rubric = JSON.parse(fs.readFileSync("scripts/exam-rubricering.json", "utf8"));
const assignments = rubric.filter(item => /^vw21t2-\d+$/.test(item.id));

test("VWO 2021 TV2 has an explicit rubric assignment for all 39 questions", () => {
  assert.equal(assignments.length, 39);
  assert.deepEqual(assignments.map(item => Number(item.id.split("-").pop())).sort((a,b)=>a-b),
    Array.from({length:39},(_,i)=>i+1));
  for (const item of assignments) {
    assert.ok(item.theme);
    assert.ok(item.concept);
    assert.ok(item.end);
    assert.equal(item.source, "historical-curated-rubric");
    assert.equal(item.reviewed, false, "Historical AI-curated assignments must not masquerade as teacher-reviewed");
  }
});
