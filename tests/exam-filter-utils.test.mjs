import test from "node:test";
import assert from "node:assert/strict";
import {filterExamGroups} from "../scripts/exam-filter-utils.mjs";

const questions = [
  {id:"havo-2024-t1-q01",number:1,level:"havo",year:2024,period:1,interactionType:"open",
   classification:{status:"classified",theme:"Thema A",concept:"Concept 1",end:"Eindterm X"}},
  {id:"havo-2024-t1-q02",number:2,level:"havo",year:2024,period:1,interactionType:"meerkeuze",
   classification:{status:"classified",theme:"Thema B",concept:"Concept 2",end:"Eindterm Y"}},
  {id:"vwo-2025-t2-q03",number:3,level:"vwo",year:2025,period:2,interactionType:"gesloten",
   classification:{status:"no_direct_match",theme:null,concept:null,end:null}}
];
const groups = [{
  id:"exam-context-1",examId:"havo-2024-t1",level:"havo",year:2024,period:1,
  context:{title:"Hartklep en bloedsomloop",description:"Een biologische context",fragments:[
    {id:"ctx-1",questionNumbers:[1],imageUrl:"context-1.png"},
    {id:"ctx-2",questionNumbers:[2],imageUrl:"context-2.png"}
  ]},
  questions:questions.slice(0,2)
},{
  id:"exam-context-2",examId:"vwo-2025-t2",level:"vwo",year:2025,period:2,
  context:{title:"DNA en erfelijkheid",description:"Een VWO-context",fragments:[
    {id:"ctx-3",questionNumbers:[3],imageUrl:"context-3.png"}
  ]},
  questions:questions.slice(2)
}];

test("level, year, period and interaction type filters combine at question level",()=>{
  assert.deepEqual(filterExamGroups(groups,{level:"havo"}).flatMap(g=>g.questions).map(q=>q.id),
    ["havo-2024-t1-q01","havo-2024-t1-q02"]);
  assert.deepEqual(filterExamGroups(groups,{year:"2025"}).flatMap(g=>g.questions).map(q=>q.id),
    ["vwo-2025-t2-q03"]);
  assert.deepEqual(filterExamGroups(groups,{period:"2"}).flatMap(g=>g.questions).map(q=>q.id),
    ["vwo-2025-t2-q03"]);
  assert.deepEqual(filterExamGroups(groups,{questionType:"meerkeuze"}).flatMap(g=>g.questions).map(q=>q.id),
    ["havo-2024-t1-q02"]);
  assert.deepEqual(filterExamGroups(groups,{level:"havo",year:"2024",period:"1",questionType:"open"}).flatMap(g=>g.questions).map(q=>q.id),
    ["havo-2024-t1-q01"]);
});

test("theme and concept filters narrow the question list and context fragments",()=>{
  const result=filterExamGroups(groups,{theme:"Thema B",concept:"Concept 2"});
  assert.equal(result.length,1);
  assert.deepEqual(result[0].questions.map(q=>q.id),["havo-2024-t1-q02"]);
  assert.deepEqual(result[0].context.fragments.map(f=>f.id),["ctx-2"]);
});

test("the not-classified theme option includes explicit no-direct-match questions",()=>{
  assert.deepEqual(filterExamGroups(groups,{theme:"__unclassified__"}).flatMap(g=>g.questions).map(q=>q.id),
    ["vwo-2025-t2-q03"]);
});

test("question search matches number and accented context titles, and prunes fragments",()=>{
  assert.deepEqual(filterExamGroups(groups,{search:"2"}).flatMap(g=>g.questions).map(q=>q.id),
    ["havo-2024-t1-q02"]);
  assert.deepEqual(filterExamGroups(groups,{search:"hartklep"}).flatMap(g=>g.questions).map(q=>q.id),
    ["havo-2024-t1-q01","havo-2024-t1-q02"]);
  assert.deepEqual(filterExamGroups(groups,{search:"bloedsomloop"}).flatMap(g=>g.context.fragments).map(f=>f.id),
    ["ctx-1","ctx-2"]);
});

test("a question-specific search returns no context groups for unmatched questions",()=>{
  assert.deepEqual(filterExamGroups(groups,{search:"bestaat niet"}),[]);
});
