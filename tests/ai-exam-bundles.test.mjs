import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { buildAiBundles, answerSnippetFilename } from "../scripts/build-ai-exam-bundles.mjs";

test("answer model naming follows the published exercise module", () => {
  assert.equal(answerSnippetFilename({level:"havo",year:2026,period:1,interactionType:"open",number:4}),"cv-ha26t1-open-4.jpg");
  assert.equal(answerSnippetFilename({level:"vwo",year:2025,period:2,interactionType:"gesloten",number:12}),"cv-vw25t2-closed-12.jpg");
});

test("question bundles include all matching context fragments, question and official CV images", async () => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),"bioscope-ai-bundles-"));
  const sourceRoot=path.join(root,"synced-data");
  const repositoryRoot=path.join(root,"site");
  const outputDir=path.join(repositoryRoot,"ai-exam-bundles");
  fs.mkdirSync(path.join(sourceRoot,"exams","fixture","derived","contexts"),{recursive:true});
  fs.mkdirSync(path.join(sourceRoot,"exams","fixture","derived","opgaven_fragments"),{recursive:true});
  fs.mkdirSync(path.join(repositoryRoot,"exam-snippets"),{recursive:true});
  const put=(relative,content)=>{const full=path.join(sourceRoot,relative);fs.mkdirSync(path.dirname(full),{recursive:true});fs.writeFileSync(full,content);};
  put("exams/fixture/derived/contexts/context-1.png","context 1");
  put("exams/fixture/derived/contexts/context-2.png","context 2");
  put("exams/fixture/derived/contexts/context-other.png","context other");
  put("exams/fixture/derived/opgaven_fragments/question-4.png","question image");
  fs.writeFileSync(path.join(repositoryRoot,"exam-snippets","cv-ha26t1-open-4.jpg"),"answer model image");

  const commit="a".repeat(40);
  const url=(relative)=>"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"+commit+"/examenverwerker/0.19/synced-data/"+relative;
  const dataset={
    dataVersion:"fixture-v1",
    source:{commit,branch:"source"},
    exams:[{examId:"havo-2026-t1",level:"havo",year:2026,period:1,sourceDocuments:[{type:"opgaven",label:"Opgaven",filename:"paper.pdf",url:"https://example.test/paper.pdf"},{type:"correctievoorschrift",label:"Correctievoorschrift",filename:"cv.pdf",url:"https://example.test/cv.pdf"}]}],
    contextGroups:[{id:"fixture-context",examId:"havo-2026-t1",title:"Testcontext",description:"",questionNumbers:[1,2,3,4],fragments:[
      {id:"c1",order:1,questionNumbers:[1,2,3,4],imageUrl:url("exams/fixture/derived/contexts/context-1.png")},
      {id:"c2",order:2,questionNumbers:[4],imageUrl:url("exams/fixture/derived/contexts/context-2.png")},
      {id:"c3",order:3,questionNumbers:[1],imageUrl:url("exams/fixture/derived/contexts/context-other.png")}
    ]}],
    questions:[{id:"havo-2026-t1-q04",examId:"havo-2026-t1",contextGroupId:"fixture-context",level:"havo",year:2026,period:1,number:4,interactionType:"open",answerKind:"open",maxPoints:1,options:[],classification:{theme:"Mens en milieu"},answerText:"Uit het antwoord moet blijken dat het bloed de slagaderwand uitrekt.",questionImages:[{url:url("exams/fixture/derived/opgaven_fragments/question-4.png")}]}]
  };
  const datasetPath=path.join(root,"dataset.json");
  const reviewPath=path.join(root,"review.json");
  fs.writeFileSync(datasetPath,JSON.stringify(dataset));
  fs.writeFileSync(reviewPath,JSON.stringify({schemaVersion:1,questions:{}}));

  const first=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(first.totals.questionCount,1);
  assert.equal(first.totals.complete,1);
  assert.equal(first.totals.approved,0);
  assert.equal(first.questions["havo-2026-t1-q04"].available,false);
  const bundlePath=path.join(outputDir,first.questions["havo-2026-t1-q04"].bundlePath);
  const bundle=JSON.parse(fs.readFileSync(bundlePath,"utf8"));
  assert.deepEqual(bundle.images.map(image=>image.kind),["context","context","question","official_answer_model"]);
  assert.deepEqual(bundle.context.fragments.map(fragment=>fragment.id),["c1","c2"]);
  assert.equal(bundle.officialAssessment.answerText,dataset.questions[0].answerText);
  assert.equal(bundle.complete,true);

  fs.writeFileSync(reviewPath,JSON.stringify({
    schemaVersion:1,
    questions:{"havo-2026-t1-q04":{sourceFingerprint:first.questions["havo-2026-t1-q04"].sourceFingerprint,reviewedBy:"BioScope",reviewedAt:"2026-12-21",reviewNotes:"Fixture test approval"}}
  }));
  const second=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(second.totals.approved,1);
  assert.equal(second.questions["havo-2026-t1-q04"].available,true);
  const approvedBundle=JSON.parse(fs.readFileSync(path.join(outputDir,second.questions["havo-2026-t1-q04"].bundlePath),"utf8"));
  assert.equal(approvedBundle.review.status,"approved");
  assert.notEqual(bundle.bundleVersion,undefined);

  // A published correction-scheme supplement is mandatory source material too.
  dataset.questions[0].answerText += "\\nAanvulling: aanvullende beoordelingsregel.";
  dataset.exams[0].sourceDocuments.push({
    type:"aanvulling_correctievoorschrift",
    label:"Aanvulling correctievoorschrift",
    filename:"cv-aanvulling.pdf",
    url:"https://example.test/cv-aanvulling.pdf"
  });
  fs.writeFileSync(datasetPath,JSON.stringify(dataset));
  const third=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(third.totals.complete,0,
    "A question with an unrendered official correction supplement must not produce a complete AI source bundle");
  assert.equal(third.questions["havo-2026-t1-q04"].available,false);

  fs.rmSync(root,{recursive:true,force:true});
});

test("incomplete or missing context sources never become available", async () => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),"bioscope-ai-incomplete-"));
  const sourceRoot=path.join(root,"synced-data");
  const repositoryRoot=path.join(root,"site");
  const outputDir=path.join(repositoryRoot,"ai-exam-bundles");
  fs.mkdirSync(path.join(repositoryRoot,"exam-snippets"),{recursive:true});
  const commit="b".repeat(40);
  const question={id:"vwo-2026-t1-q01",examId:"vwo-2026-t1",contextGroupId:"context",level:"vwo",year:2026,period:1,number:1,interactionType:"open",maxPoints:1,answerText:"Juist antwoord",questionImages:[{url:"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"+commit+"/examenverwerker/0.19/synced-data/exams/fixture/derived/opgaven_fragments/q.png"}]};
  const dataset={dataVersion:"v1",source:{commit},exams:[{examId:"vwo-2026-t1",level:"vwo",year:2026,period:1}],contextGroups:[{id:"context",examId:"vwo-2026-t1",title:"Context",fragments:[{id:"missing",order:1,questionNumbers:[1],imageUrl:"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"+commit+"/examenverwerker/0.19/synced-data/exams/fixture/derived/contexts/missing.png"}]}],questions:[question]};
  const datasetPath=path.join(root,"dataset.json"),reviewPath=path.join(root,"review.json");
  fs.writeFileSync(datasetPath,JSON.stringify(dataset));
  fs.writeFileSync(reviewPath,JSON.stringify({schemaVersion:1,questions:{"vwo-2026-t1-q01":{sourceFingerprint:"anything",reviewedBy:"BioScope",reviewedAt:"today"}}}));
  const manifest=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(manifest.questions[question.id].available,false);
  assert.equal(manifest.questions[question.id].reason,"incomplete_source_bundle");
  fs.rmSync(root,{recursive:true,force:true});
});
