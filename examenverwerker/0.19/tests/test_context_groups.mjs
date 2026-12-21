import assert from "node:assert/strict";
import { groupContextFragments } from "../../../scripts/lib/context-groups.mjs";

const explicit = groupContextFragments([
  {
    id: "group-a-1", order: 1, questionNumbers: [1],
    contextGroupId: "group-a", contextGroupQuestionNumbers: [1, 2]
  },
  {
    id: "group-a-2", order: 2, questionNumbers: [2],
    contextGroupId: "group-a", contextGroupQuestionNumbers: [1, 2]
  },
  {
    id: "group-b-1", order: 3, questionNumbers: [3],
    contextGroupId: "group-b", contextGroupQuestionNumbers: [3]
  }
]);

assert.equal(explicit.length, 2);
assert.deepEqual(explicit[0].questionNumbers, [1, 2]);
assert.deepEqual(explicit[0].fragments.map(item => item.id), ["group-a-1", "group-a-2"]);
assert.deepEqual(explicit[1].questionNumbers, [3]);

const legacy = groupContextFragments([
  { id: "legacy-1", order: 1, questionNumbers: [1] },
  { id: "legacy-2", order: 2, questionNumbers: [1, 2] },
  { id: "legacy-3", order: 3, questionNumbers: [3] }
]);

assert.equal(legacy.length, 2);
assert.deepEqual(legacy[0].questionNumbers, [1, 2]);
assert.deepEqual(legacy[0].fragments.map(item => item.id), ["legacy-1", "legacy-2"]);
assert.deepEqual(legacy[1].questionNumbers, [3]);

assert.deepEqual(groupContextFragments([]), []);
console.log("Contextgroepregressies geslaagd (expliciete en legacy metadata).");
