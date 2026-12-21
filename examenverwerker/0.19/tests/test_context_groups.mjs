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

const mixed = groupContextFragments([
  {
    id: "automatic-context", order: 1, questionNumbers: [1, 2, 3],
    contextGroupId: "context-a", contextGroupQuestionNumbers: [1, 2, 3]
  },
  {
    id: "manual-context-q2", order: 2, questionNumbers: [2],
    pageAnchorQuestionNumber: 1
  },
  {
    id: "manual-context-q3", order: 3, questionNumbers: [3]
  },
  {
    id: "independent-context", order: 4, questionNumbers: [5]
  }
]);

assert.equal(mixed.length, 2);
assert.deepEqual(mixed[0].questionNumbers, [1, 2, 3]);
assert.deepEqual(
  mixed[0].fragments.map(item => item.id),
  ["automatic-context", "manual-context-q2", "manual-context-q3"]
);
assert.deepEqual(mixed[1].questionNumbers, [5]);
assert.deepEqual(mixed[1].fragments.map(item => item.id), ["independent-context"]);

const anchorResolved = groupContextFragments([
  {
    id: "context-left", order: 1, questionNumbers: [1],
    contextGroupId: "left", contextGroupQuestionNumbers: [1, 2]
  },
  {
    id: "context-right", order: 2, questionNumbers: [3],
    contextGroupId: "right", contextGroupQuestionNumbers: [2, 3]
  },
  {
    id: "manual-context", order: 3, questionNumbers: [2],
    pageAnchorQuestionNumber: 3
  }
]);
assert.equal(anchorResolved.length, 2);
assert.deepEqual(anchorResolved[1].fragments.map(item => item.id), ["context-right", "manual-context"]);

assert.throws(
  () => groupContextFragments([
    {
      id: "context-left", order: 1, questionNumbers: [1],
      contextGroupId: "left", contextGroupQuestionNumbers: [1, 2]
    },
    {
      id: "context-right", order: 2, questionNumbers: [3],
      contextGroupId: "right", contextGroupQuestionNumbers: [2, 3]
    },
    { id: "ambiguous-manual-context", order: 3, questionNumbers: [2] }
  ]),
  /overlapt meerdere expliciete contextgroepen/
);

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
