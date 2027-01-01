import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { buildAiBundles, answerSnippetFilename, normalizeCvText, applyEditorialOverride } from "../scripts/build-ai-exam-bundles.mjs";

test("OCR private-use bullet glyphs are normalized without rewriting answer content", () => {
  assert.equal(normalizeCvText("Voorbeeld:\n\uF0AD eerste criterium\n\uF0AD tweede criterium"), "Voorbeeld:\n• eerste criterium\n• tweede criterium");
  assert.equal(normalizeCvText("A\u00A0B\r\nC"), "A B\nC");
});

test("editorial overrides merge programme links and private reference pointers without erasing base metadata", () => {
  const original = {
    classification: {
      theme: "Bestaand thema",
      programmes: {
        current: { endterm: "O1 · Stofwisseling van het organisme", source: "CvTE" }
      }
    }
  };
  const revised = applyEditorialOverride(original, {
    classification: {
      theme: "Bijgesteld thema",
      programmes: {
        current: {
          endterms: [
            { endterm_code: "O1", concept_code: "O1.1", role: "primary" },
            { endterm_code: "O1", concept_code: "O1.6", role: "primary" }
          ]
        }
      }
    },
    referenceResources: [{ title: "BiNaS", edition: "7e editie", table: "67H1" }],
    preparedHints: [
      { stage: 1, text: "Zoek de relevante aminozuren op." },
      { stage: 2, text: "Verbind de tabel met de context." }
    ],
    editorialNotes: ["De officiële aanvulling accepteert twee antwoorden."]
  });
  assert.equal(revised.classification.theme, "Bijgesteld thema");
  assert.equal(revised.classification.programmes.current.endterm, "O1 · Stofwisseling van het organisme");
  assert.equal(revised.classification.programmes.current.source, "CvTE");
  assert.deepEqual(revised.classification.programmes.current.endterms.map(item => item.concept_code), ["O1.1", "O1.6"]);
  assert.deepEqual(revised.referenceResources, [{ title: "BiNaS", edition: "7e editie", table: "67H1" }]);
  assert.deepEqual(revised.preparedHints, [
    { stage: 1, text: "Zoek de relevante aminozuren op." },
    { stage: 2, text: "Verbind de tabel met de context." }
  ]);
  assert.deepEqual(revised.editorialNotes, ["De officiële aanvulling accepteert twee antwoorden."]);
  assert.equal(original.classification.theme, "Bestaand thema", "Overrides must not mutate the source dataset object");
});


test("verified BiNaS hint batches contain explicit tables and two ordered steps", () => {
  const activePath = new URL("../ai-exam-bundles/editorial-overrides.json", import.meta.url);
  const active = JSON.parse(fs.readFileSync(activePath, "utf8"));
  const expected = {
    "havo-2022-t1-q22": ["85B", "85C"],
    "havo-2022-t1-q23": ["89A"],
    "havo-2022-t1-q24": ["89A", "89B"],
    "havo-2022-t1-q25": ["71E"],
    "havo-2022-t1-q32": ["88C1"],
    "havo-2022-t1-q34": ["67G3", "67H2"],
    "havo-2022-t1-q35": ["84A", "84N"],
    "havo-2022-t1-q36": ["84J2"],
    "havo-2022-t1-q37": ["83A"],
    "havo-2022-t1-q38": ["84J3", "84L2"],
    "havo-2022-t1-q39": ["93B"],
    "havo-2022-t1-q41": ["87A", "87B"],
    "havo-2022-t1-q42": ["82F"],
    "havo-2022-t1-q28": ["76B"],
    "havo-2022-t1-q29": ["76B"],
    "havo-2022-t1-q02": ["69A"],
    "havo-2022-t1-q03": ["78"],
    "havo-2022-t1-q04": ["75"],
    "havo-2022-t1-q05": ["69A"],
    "havo-2022-t1-q07": ["67G2", "67H1"],
    "havo-2022-t1-q08": ["71M1"],
    "havo-2022-t1-q09": ["88A", "88B"],
    "havo-2022-t1-q10": ["88A", "88B"],
    "havo-2022-t1-q12": ["71F"],
    "havo-2022-t1-q13": ["88A", "88B"],
    "havo-2022-t1-q14": ["81E"],
    "havo-2022-t2-q01": ["83E", "68A"]
  };
  for (const [questionId, tables] of Object.entries(expected)) {
    const override = active.questions[questionId];
    assert.ok(override, questionId + ": de gecontroleerde BiNaS-koppeling ontbreekt.");
    assert.deepEqual(override.referenceResources.map(resource => resource.table), tables);
    assert.deepEqual(override.preparedHints.map(hint => hint.stage), [1, 2]);
    assert.ok(override.preparedHints.every(hint => typeof hint.text === "string" && hint.text.trim()));
    assert.ok(override.editorialNotes?.length, questionId + ": een CV-gerelateerd aandachtspunt ontbreekt.");
  }
  const activeImmunization = active.questions["havo-2022-t1-q31"];
  assert.ok(activeImmunization?.preparedHints?.length === 2);
  assert.equal(activeImmunization.referenceResources, undefined,
    "Vraag 31 mag geen BiNaS-tabel krijgen als er geen directe tabelbron is.");
  assert.ok(activeImmunization.editorialNotes?.some(note => note.includes("verzin daarom geen tabelnummer")));
  assert.ok(!active.questions["havo-2022-t1-q33"],
    "Vraag 33 blijft ongemapt omdat de normale respiratiegrafiek de niesreflex/buikspieren niet rechtstreeks onderbouwt.");
  for (const id of ["havo-2022-t1-q40", "havo-2022-t1-q43", "havo-2022-t1-q44", "havo-2022-t1-q27", "havo-2022-t1-q30", "havo-2022-t1-q01", "havo-2022-t1-q06", "havo-2022-t1-q11", "havo-2022-t1-q15", "havo-2022-t1-q16", "havo-2022-t1-q17", "havo-2022-t1-q18", "havo-2022-t1-q19", "havo-2022-t1-q20"]) {
    assert.equal(active.questions[id]?.referenceResources, undefined,
      id + ": er mag geen niet-onderbouwde BiNaS-verwijzing worden toegevoegd.");
    assert.deepEqual(active.questions[id]?.preparedHints?.map(hint => hint.stage), [1, 2]);
  }
  assert.ok(active.questions["havo-2022-t1-q39"].editorialNotes.some(note => note.includes("1 scorepunt")));
  assert.ok(active.questions["havo-2022-t1-q41"].editorialNotes.some(note => note.includes("87A/87B")));
  assert.ok(active.questions["havo-2022-t1-q42"].editorialNotes.some(note => note.includes("82F")));
  assert.ok(active.questions["havo-2022-t1-q28"].editorialNotes.some(note => note.includes("alternatieve uitwerking")));
  assert.ok(active.questions["havo-2022-t1-q29"].editorialNotes.some(note => note.includes("antwoord C")));
  assert.ok(active.questions["havo-2022-t1-q27"].editorialNotes.some(note => note.includes("1 onjuist, 2 onjuist, 3 juist")));
  assert.ok(active.questions["havo-2022-t1-q30"].editorialNotes.some(note => note.includes("seksuele selectie")));
  assert.ok(active.questions["havo-2022-t1-q04"].editorialNotes.some(note => note.includes("hypertoon")));
  assert.ok(active.questions["havo-2022-t1-q05"].editorialNotes.some(note => note.includes("alleen een heterotrofe levenswijze")));
  assert.ok(active.questions["havo-2022-t1-q06"].editorialNotes.some(note => note.includes("nitraat")));
  assert.ok(active.questions["havo-2022-t1-q07"].editorialNotes.some(note => note.includes("hoge C/N-verhouding")));
  assert.ok(active.questions["havo-2022-t1-q08"].editorialNotes.some(note => note.includes("71M1")));
  assert.ok(active.questions["havo-2022-t1-q09"].editorialNotes.some(note => note.includes("kniepeesreflex")));
  assert.ok(active.questions["havo-2022-t1-q10"].editorialNotes.some(note => note.includes("motorische zenuwcellen")));
  assert.ok(active.questions["havo-2022-t1-q11"].editorialNotes.some(note => note.includes("stamcellen")));
  assert.ok(active.questions["havo-2022-t1-q12"].editorialNotes.some(note => note.includes("genexpressie")));
  assert.ok(active.questions["havo-2022-t1-q13"].editorialNotes.some(note => note.includes("Schwann")) || active.questions["havo-2022-t1-q13"].editorialNotes.some(note => note.includes("Schwanncellen")));
  assert.ok(active.questions["havo-2022-t1-q14"].editorialNotes.some(note => note.includes("zeefvaten")));
  assert.ok(active.questions["havo-2022-t1-q15"].editorialNotes.some(note => note.includes("0,11")));
  assert.ok(active.questions["havo-2022-t1-q16"].editorialNotes.some(note => note.includes("bestuiving")));
  assert.ok(active.questions["havo-2022-t1-q17"].editorialNotes.some(note => note.includes("weggeconcurreerd")));
  assert.ok(active.questions["havo-2022-t1-q18"].editorialNotes.some(note => note.includes("andere variabelen")));
  assert.ok(active.questions["havo-2022-t1-q19"].editorialNotes.some(note => note.includes("minder concurrentie")));
  assert.ok(active.questions["havo-2022-t1-q20"].editorialNotes.some(note => note.includes("overige omstandigheden gelijk")));
  assert.ok(active.questions["havo-2022-t1-q43"].editorialNotes.some(note => note.includes("1 wel, 2 niet, 3 niet, 4 wel")));
  assert.match(active.questions["havo-2022-t2-q01"].preparedHints[0].text, /hemoglobine.*zuurstof/s);
  assert.match(active.questions["havo-2022-t2-q01"].preparedHints[1].text, /68A.*aerobe dissimilatie/s);
  assert.ok(active.questions["havo-2022-t2-q01"].editorialNotes[0].includes("beide schakels"));
});

test("active AI source-review overrides contain no deferred 2029 programme links", () => {
  const activePath = new URL("../ai-exam-bundles/editorial-overrides.json", import.meta.url);
  const archivePath = new URL("../ai-exam-bundles/editorial-overrides-2029-archive.json", import.meta.url);
  const active = JSON.parse(fs.readFileSync(activePath, "utf8"));
  const archived = JSON.parse(fs.readFileSync(archivePath, "utf8"));
  for (const [questionId, override] of Object.entries(active.questions)) {
    assert.equal(
      Object.prototype.hasOwnProperty.call(override.classification?.programmes || {}, "from2029"),
      false,
      questionId + ": uitgesteld 2029-programma mag niet in actieve AI-bronbundels worden geladen"
    );
  }
  assert.equal(archived.active, false);
  assert.equal(archived.scope, "archive_only");
  assert.ok(Object.keys(archived.questions).length > 0);
  assert.ok(Object.values(archived.questions).every(question =>
    Boolean(question.classification?.programmes?.from2029)
  ));
});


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
  fs.mkdirSync(outputDir,{recursive:true});
  const editorialOverridesPath=path.join(outputDir,"editorial-overrides.json");
  const editorialOverrides={
    schemaVersion:1,
    questions:{
      "havo-2026-t1-q04":{
        preparedHints:[{stage:1,text:"Zoek eerst de relevante variabele in de grafiek."}],
        editorialNotes:["De richting van de verandering moet uit de brongegevens blijken."]
      }
    }
  };
  fs.writeFileSync(editorialOverridesPath,JSON.stringify(editorialOverrides,null,2)+"\n");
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
    exams:[{examId:"havo-2026-t1",level:"havo",year:2026,period:1,sourceDocuments:[
      {type:"opgaven",label:"Opgaven",filename:"paper.pdf",sha256:"a".repeat(64),sizeBytes:12,chunks:[
        {url:"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/fixture/examenverwerker/0.19/synced-data/exams/fixture/sources/paper.pdf.part0001",sha256:"b".repeat(64),sizeBytes:7},
        {url:"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/fixture/examenverwerker/0.19/synced-data/exams/fixture/sources/paper.pdf.part0002",sha256:"c".repeat(64),sizeBytes:5}
      ]},
      {type:"correctievoorschrift",label:"Correctievoorschrift",filename:"cv.pdf",url:"https://example.test/cv.pdf"}
    ]}],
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
  assert.equal(bundle.sources[0].url,null,"A chunked PDF must not expose a missing direct URL");
  assert.equal(bundle.sources[0].sha256,"a".repeat(64));
  assert.equal(bundle.sources[0].chunks.length,2);
  assert.equal(bundle.sources[0].chunks[0].sizeBytes,7);
  assert.equal(bundle.complete,true);
  assert.deepEqual(bundle.preparedHints,editorialOverrides.questions["havo-2026-t1-q04"].preparedHints);
  assert.deepEqual(bundle.editorialNotes,editorialOverrides.questions["havo-2026-t1-q04"].editorialNotes);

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

  // Generated hints are editorial output, not source material: they must not invalidate their own review fingerprint.
  const approvedFingerprint=second.questions["havo-2026-t1-q04"].sourceFingerprint;
  editorialOverrides.questions["havo-2026-t1-q04"].preparedHints[0].text =
    "Zoek eerst welke grootheid in de grafiek verandert.";
  fs.writeFileSync(editorialOverridesPath,JSON.stringify(editorialOverrides,null,2)+"\n");
  const changedHint=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(changedHint.questions["havo-2026-t1-q04"].sourceFingerprint,approvedFingerprint);
  assert.equal(changedHint.questions["havo-2026-t1-q04"].approved,true,
    "A generated hint change must not make a reviewed source look new");
  assert.equal(changedHint.questions["havo-2026-t1-q04"].available,true);

  // A change to a chunked official source invalidates the previous content review.
  const hintFingerprint=changedHint.questions["havo-2026-t1-q04"].sourceFingerprint;
  dataset.exams[0].sourceDocuments[0].chunks[0].sha256="d".repeat(64);
  fs.writeFileSync(datasetPath,JSON.stringify(dataset));
  const changedSource=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(changedSource.questions["havo-2026-t1-q04"].complete,true);
  assert.equal(changedSource.questions["havo-2026-t1-q04"].approved,false);
  assert.equal(changedSource.questions["havo-2026-t1-q04"].available,false);
  assert.notEqual(changedSource.questions["havo-2026-t1-q04"].sourceFingerprint,hintFingerprint,
    "Changing a source-PDF chunk must invalidate the prior bundle approval");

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


test("the reviewed self-contained havo 2022 t3 question is complete without a separate context crop", async () => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),"bioscope-ai-standalone-"));
  const sourceRoot=path.join(root,"synced-data");
  const repositoryRoot=path.join(root,"site");
  const outputDir=path.join(repositoryRoot,"ai-exam-bundles");
  fs.mkdirSync(path.join(sourceRoot,"exams","fixture","derived","opgaven_fragments"),{recursive:true});
  fs.mkdirSync(path.join(repositoryRoot,"exam-snippets"),{recursive:true});
  const questionImage=path.join(sourceRoot,"exams","fixture","derived","opgaven_fragments","question-08.png");
  fs.writeFileSync(questionImage,"complete question stem including Brandon context and all three statements");
  fs.writeFileSync(path.join(repositoryRoot,"exam-snippets","cv-ha22t3-closed-8.jpg"),"official CV snippet");
  const commit="a".repeat(40);
  const dataset={
    dataVersion:"standalone-fixture",
    source:{commit,branch:"source"},
    exams:[{
      examId:"havo-2022-t3",level:"havo",year:2022,period:3,
      sourceDocuments:[{type:"opgaven",label:"Opgavenboekje",filename:"paper.pdf",url:"https://example.test/paper.pdf"}]
    }],
    contextGroups:[{
      id:"exam-standalone-08",examId:"havo-2022-t3",level:"havo",year:2022,period:3,
      title:"Losse vraag 8",description:"",questionNumbers:[8],questionIds:[],sourcePages:[],fragments:[],standalone:true
    }],
    questions:[{
      id:"havo-2022-t3-q08",examId:"havo-2022-t3",contextGroupId:"exam-standalone-08",
      level:"havo",year:2022,period:3,number:8,interactionType:"gesloten",answerKind:"gesloten",
      maxPoints:2,cvMaxPoints:2,options:[],classification:{theme:"Regeling en homeostase"},
      answerText:"1. juist\n2. onjuist\n3. juist",
      closedAnswerForm:"juist / onjuist",
      closedAnswerCorrectOptions:["juist","onjuist","juist"],
      closedAnswerScoreMap:[0,0,1,2],
      questionImages:[{url:"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"+commit+"/examenverwerker/0.19/synced-data/exams/fixture/derived/opgaven_fragments/question-08.png"}]
    }]
  };
  const datasetPath=path.join(root,"dataset.json");
  const reviewPath=path.join(root,"review.json");
  fs.writeFileSync(datasetPath,JSON.stringify(dataset));
  fs.writeFileSync(reviewPath,JSON.stringify({schemaVersion:1,questions:{}}));
  const manifest=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  const entry=manifest.questions["havo-2022-t3-q08"];
  assert.equal(entry.complete,true);
  assert.equal(entry.approved,false);
  assert.equal(entry.available,false);
  const bundle=JSON.parse(fs.readFileSync(path.join(outputDir,entry.bundlePath),"utf8"));
  assert.equal(bundle.context.standalone,true);
  assert.match(bundle.context.standaloneEvidence,/volledige stemtekst/i);
  assert.equal(bundle.officialAssessment.closedAnswerPositionCount, 3);
  assert.deepEqual(bundle.officialAssessment.closedAnswerScoreByCorrectCount, [
    { correctCount: 0, points: 0 },
    { correctCount: 1, points: 0 },
    { correctCount: 2, points: 1 },
    { correctCount: 3, points: 2 }
  ]);
  assert.deepEqual(bundle.images.map(image=>image.kind),["question","official_answer_model"]);
  // A second standalone question must not inherit the one reviewed exception.
  const secondQuestionImage=path.join(sourceRoot,"exams","fixture","derived","opgaven_fragments","question-09.png");
  fs.writeFileSync(secondQuestionImage,"question 9 crop");
  fs.writeFileSync(path.join(repositoryRoot,"exam-snippets","cv-ha22t3-closed-9.jpg"),"official CV snippet for question 9");
  const otherStandaloneQuestion={
    ...dataset.questions[0],
    id:"havo-2022-t3-q09",
    number:9,
    answerText:"1. onjuist\n2. juist\n3. onjuist",
    questionImages:[{url:"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"+commit+"/examenverwerker/0.19/synced-data/exams/fixture/derived/opgaven_fragments/question-09.png"}]
  };
  dataset.contextGroups[0].questionNumbers.push(9);
  dataset.questions.push(otherStandaloneQuestion);
  fs.writeFileSync(datasetPath,JSON.stringify(dataset));
  const secondManifest=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(secondManifest.questions["havo-2022-t3-q08"].complete,true);
  assert.equal(secondManifest.questions["havo-2022-t3-q09"].complete,false,
    "A standalone question outside the explicit source-evidence allowlist remains incomplete");
  assert.equal(secondManifest.questions["havo-2022-t3-q09"].available,false);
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


test("multiple-choice amendments remain complete and invalidate stale source approvals", async () => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),"bioscope-ai-mcq-amendment-"));
  const sourceRoot=path.join(root,"synced-data");
  const repositoryRoot=path.join(root,"site");
  const outputDir=path.join(repositoryRoot,"ai-exam-bundles");
  fs.mkdirSync(path.join(sourceRoot,"exams","fixture","derived","contexts"),{recursive:true});
  fs.mkdirSync(path.join(sourceRoot,"exams","fixture","derived","opgaven_fragments"),{recursive:true});
  fs.mkdirSync(path.join(repositoryRoot,"exam-snippets"),{recursive:true});
  const put=(base,relative,content)=>{
    const full=path.join(base,relative);
    fs.mkdirSync(path.dirname(full),{recursive:true});
    fs.writeFileSync(full,content);
  };
  put(sourceRoot,"exams/fixture/derived/contexts/context.png","context bytes");
  put(sourceRoot,"exams/fixture/derived/opgaven_fragments/question.png","question bytes");
  put(repositoryRoot,"exam-snippets/cv-vw21t2-mcq-30.jpg","official correction scheme bytes");
  put(repositoryRoot,"exam-snippets/cv-vw21t2-mcq-30-amendment.jpg","official correction supplement bytes");

  const commit="c".repeat(40);
  const imageUrl=relative=>"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"+commit+"/examenverwerker/0.19/synced-data/"+relative;
  const questionId="vwo-2021-t2-q30";
  const supplementText="Aanvulling: naast antwoord D moet ook antwoord B twee scorepunten krijgen.";
  const dataset={
    dataVersion:"fixture-mcq-supplement-v1",
    source:{commit,branch:"source"},
    exams:[{
      examId:"vwo-2021-t2",level:"vwo",year:2021,period:2,
      sourceDocuments:[
        {type:"opgaven",label:"Opgaven",filename:"opgaven.pdf",url:"https://example.test/opgaven.pdf"},
        {type:"correctievoorschrift",label:"Correctievoorschrift",filename:"cv.pdf",url:"https://example.test/cv.pdf"},
        {type:"aanvulling_correctievoorschrift",label:"Aanvulling correctievoorschrift",filename:"cv-aanvulling.pdf",url:"https://example.test/cv-aanvulling.pdf"}
      ]
    }],
    contextGroups:[{
      id:"context-pku",examId:"vwo-2021-t2",title:"De hielprik en PKU",
      fragments:[{id:"ctx-1",order:1,questionNumbers:[30],imageUrl:imageUrl("exams/fixture/derived/contexts/context.png")}]
    }],
    questions:[{
      id:questionId,examId:"vwo-2021-t2",contextGroupId:"context-pku",
      level:"vwo",year:2021,period:2,number:30,
      interactionType:"meerkeuze",answerKind:"meerkeuze",
      maxPoints:2,options:[{letter:"A"},{letter:"B"},{letter:"C"},{letter:"D"}],
      correctAnswerLetters:["D","B"],correctAnswerLetter:"D",
      classification:{theme:"Stofwisseling en transport",concept:"Eiwitten"},
      answerText:"D\\n\\n"+supplementText,
      questionImages:[{url:imageUrl("exams/fixture/derived/opgaven_fragments/question.png")}]
    }]
  };
  const datasetPath=path.join(root,"dataset.json");
  const reviewPath=path.join(root,"review.json");
  fs.writeFileSync(datasetPath,JSON.stringify(dataset));
  fs.writeFileSync(reviewPath,JSON.stringify({schemaVersion:1,questions:{}}));

  const first=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  const firstEntry=first.questions[questionId];
  const bundlePath=path.join(outputDir,firstEntry.bundlePath);
  const firstBundle=JSON.parse(fs.readFileSync(bundlePath,"utf8"));
  assert.equal(firstEntry.available,false,"A complete bundle must remain unavailable until reviewed");
  assert.equal(firstBundle.complete,true,"A multiple-choice amendment must count as complete only when rendered");
  assert.equal(firstEntry.complete,true,"The manifest must expose source completeness separately from approval");
  assert.deepEqual(firstBundle.officialAssessment.correctAnswerLetters,["D","B"],
    "The original answer and the official accepted alternative must both remain in the answer key");
  assert.ok(firstBundle.officialAssessment.answerText.includes(supplementText));
  assert.deepEqual(firstBundle.images.map(image=>image.kind),[
    "context","question","official_answer_model","official_correction_supplement"
  ]);

  fs.writeFileSync(reviewPath,JSON.stringify({
    schemaVersion:1,
    questions:{
      [questionId]:{
        sourceFingerprint:firstEntry.sourceFingerprint,
        reviewedBy:"ChatGPT GPT-6 (broncontrole)",
        reviewedAt:"2026-12-21",
        reviewNotes:"Gecontroleerde testfixture voor een meerkeuze-aanvulling."
      }
    }
  }));
  const approved=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(approved.questions[questionId].available,true);

  dataset.questions[0].answerText += "\\nAanvulling: er geldt nog een tweede, gewijzigde toelichting.";
  fs.writeFileSync(datasetPath,JSON.stringify(dataset));
  const changed=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(changed.questions[questionId].complete,true);
  assert.equal(changed.questions[questionId].available,false,
    "Changing the official amendment must invalidate its earlier approval fingerprint");

  fs.rmSync(root,{recursive:true,force:true});
});


test("source bundles exceeding the free Worker image-byte budget remain unavailable", async () => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),"bioscope-ai-image-budget-"));
  const sourceRoot=path.join(root,"synced-data");
  const repositoryRoot=path.join(root,"site");
  const outputDir=path.join(repositoryRoot,"ai-exam-bundles");
  fs.mkdirSync(path.join(sourceRoot,"exams","fixture","derived","contexts"),{recursive:true});
  fs.mkdirSync(path.join(sourceRoot,"exams","fixture","derived","opgaven_fragments"),{recursive:true});
  fs.mkdirSync(path.join(repositoryRoot,"exam-snippets"),{recursive:true});
  const put=(base,relative,bytes)=>{
    const full=path.join(base,relative);
    fs.mkdirSync(path.dirname(full),{recursive:true});
    fs.writeFileSync(full,bytes);
  };
  put(repositoryRoot,"exam-snippets/cv-ha26t1-open-1.jpg",Buffer.from("official CV bytes"));
  const commit="d".repeat(40);
  const imageUrl=relative=>"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"+commit+"/examenverwerker/0.19/synced-data/"+relative;
  const questionId="havo-2026-t1-q01";
  const dataset={
    dataVersion:"fixture-image-budget-v1",
    source:{commit,branch:"source"},
    exams:[{
      examId:"havo-2026-t1",level:"havo",year:2026,period:1,
      sourceDocuments:[{type:"correctievoorschrift",filename:"cv.pdf",url:"https://example.test/cv.pdf"}]
    }],
    contextGroups:[{
      id:"context-budget",examId:"havo-2026-t1",title:"Testcontext",
      fragments:[
        {id:"c1",order:1,questionNumbers:[1],imageUrl:imageUrl("exams/fixture/derived/contexts/context-1.png")},
        {id:"c2",order:2,questionNumbers:[1],imageUrl:imageUrl("exams/fixture/derived/contexts/context-2.png")}
      ]
    }],
    questions:[{
      id:questionId,examId:"havo-2026-t1",contextGroupId:"context-budget",
      level:"havo",year:2026,period:1,number:1,interactionType:"open",
      maxPoints:1,answerText:"Het antwoord moet de relatie tussen bouw en functie beschrijven.",
      classification:{theme:"Leven",concept:"Bouw en functie"},
      questionImages:[{url:imageUrl("exams/fixture/derived/opgaven_fragments/question.png")}]
    }]
  };
  const datasetPath=path.join(root,"dataset.json");
  const reviewPath=path.join(root,"review.json");
  fs.writeFileSync(datasetPath,JSON.stringify(dataset));
  fs.writeFileSync(reviewPath,JSON.stringify({schemaVersion:1,questions:{}}));

  // One individually oversized image must make the candidate incomplete.
  put(sourceRoot,"exams/fixture/derived/contexts/context-1.png",Buffer.alloc(1_000_001,65));
  put(sourceRoot,"exams/fixture/derived/contexts/context-2.png",Buffer.alloc(100,65));
  put(sourceRoot,"exams/fixture/derived/opgaven_fragments/question.png",Buffer.alloc(100,65));
  let manifest=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(manifest.questions[questionId].available,false);
  assert.equal(manifest.questions[questionId].reason,"incomplete_source_bundle");

  // Individually small files whose combined size exceeds 2 MB must also fail.
  put(sourceRoot,"exams/fixture/derived/contexts/context-1.png",Buffer.alloc(400_000,65));
  put(sourceRoot,"exams/fixture/derived/contexts/context-2.png",Buffer.alloc(400_000,66));
  put(sourceRoot,"exams/fixture/derived/opgaven_fragments/question.png",Buffer.alloc(400_000,67));
  manifest=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(manifest.questions[questionId].available,false);
  assert.equal(manifest.questions[questionId].reason,"incomplete_source_bundle");

  const bundlePath=path.join(outputDir,manifest.questions[questionId].bundlePath);
  const bundle=JSON.parse(fs.readFileSync(bundlePath,"utf8"));
  assert.deepEqual(bundle.images.slice(0,3).map(image=>image.sizeBytes),[400_000,400_000,400_000]);

  fs.rmSync(root,{recursive:true,force:true});
});


test("a missing relevant context fragment or question image keeps the bundle incomplete", async () => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),"bioscope-ai-missing-fragments-"));
  const sourceRoot=path.join(root,"synced-data");
  const repositoryRoot=path.join(root,"site");
  const outputDir=path.join(repositoryRoot,"ai-exam-bundles");
  fs.mkdirSync(path.join(sourceRoot,"exams","fixture","derived","contexts"),{recursive:true});
  fs.mkdirSync(path.join(sourceRoot,"exams","fixture","derived","opgaven_fragments"),{recursive:true});
  fs.mkdirSync(path.join(repositoryRoot,"exam-snippets"),{recursive:true});
  const put=(base,relative,content)=>{
    const full=path.join(base,relative);
    fs.mkdirSync(path.dirname(full),{recursive:true});
    fs.writeFileSync(full,content);
  };

  const commit="e".repeat(40);
  const imageUrl=relative=>"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"+commit+"/examenverwerker/0.19/synced-data/"+relative;
  const contextOne="exams/fixture/derived/contexts/context-1.png";
  const contextTwo="exams/fixture/derived/contexts/context-2.png";
  const questionOne="exams/fixture/derived/opgaven_fragments/question-1.png";
  const questionTwo="exams/fixture/derived/opgaven_fragments/question-2.png";
  put(sourceRoot,contextOne,"context one");
  put(sourceRoot,questionOne,"question one");
  put(repositoryRoot,"exam-snippets/cv-ha26t1-open-1.jpg","official answer model");

  const questionId="havo-2026-t1-q01";
  const dataset={
    dataVersion:"fixture-missing-fragments-v1",
    source:{commit,branch:"source"},
    exams:[{
      examId:"havo-2026-t1",level:"havo",year:2026,period:1,
      sourceDocuments:[
        {type:"opgaven",label:"Opgaven",filename:"opgaven.pdf",url:"https://example.test/opgaven.pdf"},
        {type:"correctievoorschrift",label:"Correctievoorschrift",filename:"cv.pdf",url:"https://example.test/cv.pdf"}
      ]
    }],
    contextGroups:[{
      id:"context-two-fragments",examId:"havo-2026-t1",title:"Context met twee fragmenten",
      questionNumbers:[1],
      fragments:[
        {id:"fragment-1797839386949-65",order:1,questionNumbers:[1],imageUrl:imageUrl(contextOne)},
        {id:"fragment-1797839386949-66",order:2,questionNumbers:[1],imageUrl:imageUrl(contextTwo)}
      ]
    }],
    questions:[{
      id:questionId,examId:"havo-2026-t1",contextGroupId:"context-two-fragments",
      level:"havo",year:2026,period:1,number:1,interactionType:"open",
      maxPoints:1,answerText:"Het antwoord moet de relatie beschrijven.",
      questionImages:[
        {url:imageUrl(questionOne)},
        {url:imageUrl(questionTwo)}
      ]
    }]
  };
  const datasetPath=path.join(root,"dataset.json");
  const reviewPath=path.join(root,"review.json");
  fs.writeFileSync(datasetPath,JSON.stringify(dataset));
  fs.writeFileSync(reviewPath,JSON.stringify({schemaVersion:1,questions:{}}));

  let manifest=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(manifest.questions[questionId].complete,false,
    "One present context image and one present question image must not conceal missing second fragments");

  put(sourceRoot,contextTwo,"context two");
  manifest=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(manifest.questions[questionId].complete,false,
    "All context fragments being present must not conceal a missing question image");

  put(sourceRoot,questionTwo,"question two");
  manifest=await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.equal(manifest.questions[questionId].complete,true,
    "The bundle becomes complete only after every relevant context and question image is present");
  const bundle=JSON.parse(fs.readFileSync(path.join(outputDir,manifest.questions[questionId].bundlePath),"utf8"));
  assert.deepEqual(bundle.images.map(image=>image.kind),[
    "context","context","question","question","official_answer_model"
  ]);
  assert.deepEqual(
    bundle.context.fragments.map(fragment => fragment.questionNumbers),
    [[1], [1]],
    "Unanchored/manual fragment identifiers retain their explicit question scope in the immutable bundle."
  );
  const firstSourceFingerprint = manifest.questions[questionId].sourceFingerprint;
  dataset.contextGroups[0].fragments[1].questionNumbers = [1, 2];
  fs.writeFileSync(datasetPath, JSON.stringify(dataset));
  manifest = await buildAiBundles({datasetPath,sourceRoot,outputDir,repositoryRoot,reviewPath});
  assert.notEqual(
    manifest.questions[questionId].sourceFingerprint,
    firstSourceFingerprint,
    "Changing explicit question scope must invalidate the source fingerprint."
  );
  const revisedBundle = JSON.parse(fs.readFileSync(path.join(outputDir,manifest.questions[questionId].bundlePath),"utf8"));
  assert.deepEqual(revisedBundle.context.fragments.map(fragment => fragment.questionNumbers), [[1], [1, 2]]);

  fs.rmSync(root,{recursive:true,force:true});
});
