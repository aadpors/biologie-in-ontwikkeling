import test from "node:test";
import assert from "node:assert/strict";
import worker, { buildSourceDescription, hasPotentialPersonalData, parseModelResult, normalizeHistory, readResponseBytesWithinLimit, safeStudentAnswer } from "../src/index.mjs";

const origin = "https://aadpors.github.io";
const sessionId = "12345678-1234-4234-9234-123456789abc";
const questionId = "havo-2026-t1-q01";

function request(path, { method = "POST", body, originHeader = origin, token = "test-token" } = {}) {
  const headers = new Headers();
  if (originHeader) headers.set("Origin", originHeader);
  if (token) headers.set("Authorization", "Bearer " + token);
  if (body !== undefined) headers.set("Content-Type", "application/json");
  return new Request("https://worker.example" + path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body)
  });
}

function disabledEnv() {
  return {
    AI_ENABLED: "false",
    MODEL_ID: "@cf/google/gemma-4-26b-a4b-it",
    ALLOWED_ORIGIN: origin
  };
}

test("source description preserves direct and chunked PDF provenance without undefined links", () => {
  const description=buildSourceDescription({
    questionId:"havo-2026-t1-q04",
    exam:{level:"havo",year:2026,period:1},
    context:{title:"Testcontext"},
    question:{number:4,interactionType:"open",maxPoints:1,options:[]},
    officialAssessment:{answerText:"Antwoord",correctAnswerLetters:[]},
    images:[],
    sources:[
      {type:"opgaven",label:"Opgavenboekje",filename:"paper.pdf",sha256:"a".repeat(64),chunks:[
        {url:"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/commit/paper.pdf.part0001",sha256:"b".repeat(64)},
        {url:"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/commit/paper.pdf.part0002",sha256:"c".repeat(64)}
      ]},
      {type:"correctievoorschrift",label:"Correctievoorschrift",filename:"cv.pdf",url:"https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/commit/cv.pdf"}
    ]
  });
  assert.match(description,/paper\.pdf/);
  assert.match(description,/paper\.pdf\.part0001/);
  assert.match(description,/paper\.pdf\.part0002/);
  assert.match(description,/SHA-256/);
  assert.match(description,/cv\.pdf/);
  assert.doesNotMatch(description,/undefined|null/);
});

test("source description presents external study references without reproducing their contents", () => {
  const description=buildSourceDescription({
    questionId:"vwo-2021-t2-q30",
    exam:{level:"vwo",year:2021,period:2},
    context:{title:"Voeding en PKU"},
    question:{
      number:30,
      interactionType:"meerkeuze",
      maxPoints:2,
      options:[],
      studyReferences:[{
        kind:"external_reference",
        title:"BiNaS (7e editie)",
        locator:"Tabel 67H1",
        usage:"Raadpleeg een eigen toegestaan exemplaar; de tabelinhoud is niet opgenomen."
      }]
    },
    officialAssessment:{answerText:"Antwoord",correctAnswerLetters:["B"]},
    images:[],
    sources:[]
  });
  assert.match(description,/BiNaS \(7e editie\)/);
  assert.match(description,/Tabel 67H1/);
  assert.match(description,/eigen toegestaan exemplaar/);
  assert.match(description,/inhoud niet meegeleverd/i);
});

test("source description explains closed-answer score maps by number of correct parts", () => {
  const description = buildSourceDescription({
    questionId:"havo-2021-t1-q04",
    exam:{level:"havo",year:2021,period:1},
    context:{title:"Testcontext"},
    question:{
      number:4,
      interactionType:"gesloten",
      maxPoints:2,
      options:[]
    },
    officialAssessment:{
      answerText:"1. juist\\n2. onjuist\\n3. juist",
      closedAnswerItemCount:3,
      closedAnswerCorrectOptions:["juist","onjuist","juist"],
      closedAnswerScoreMap:[0,0,1,2]
    },
    images:[],
    sources:[]
  });
  assert.match(description,/0 van 3 correct → 0 punten/);
  assert.match(description,/1 van 3 correct → 0 punten/);
  assert.match(description,/2 van 3 correct → 1 punt/);
  assert.match(description,/3 van 3 correct → 2 punten/);
  assert.doesNotMatch(description,/Scoreverdeling gesloten antwoord: 0, 0, 1, 2/);
});

test("source description derives closed-answer item count from accepted options when absent", () => {
  const description = buildSourceDescription({
    questionId:"havo-2021-t1-q04",
    exam:{level:"havo",year:2021,period:1},
    context:{title:"Testcontext"},
    question:{number:4,interactionType:"gesloten",maxPoints:2,options:[]},
    officialAssessment:{
      closedAnswerCorrectOptions:["juist","onjuist","juist"],
      closedAnswerScoreMap:[0,0,1,2]
    },
    images:[],
    sources:[]
  });
  assert.match(description,/0 van 3 correct → 0 punten/);
  assert.match(description,/3 van 3 correct → 2 punten/);
});

test("source description identifies standalone questions and gives the actual source image order", () => {
  const description=buildSourceDescription({
    questionId:"havo-2022-t3-q08",
    exam:{level:"havo",year:2022,period:3},
    context:{
      title:"Losse vraag 8",
      standalone:true,
      standaloneEvidence:"De volledige stemtekst staat in het vraagbeeld."
    },
    question:{number:8,interactionType:"gesloten",maxPoints:2,options:[]},
    officialAssessment:{answerText:"1. juist\n2. onjuist\n3. juist"},
    images:[
      {kind:"question",alt:"Examenopgave 8"},
      {kind:"official_answer_model",alt:"Officieel correctievoorschrift bij vraag 8"}
    ],
    sources:[]
  });
  assert.match(description,/expliciet als zelfstandig gemarkeerde vraag/i);
  assert.match(description,/geen afzonderlijke contextafbeelding/i);
  assert.match(description,/1\. question — Examenopgave 8; 2\. official_answer_model — Officieel correctievoorschrift bij vraag 8/);
  assert.doesNotMatch(description,/De beelden bevatten achtereenvolgens context/);
});

test("health endpoint exposes only feature status and model identity", async () => {
  const response = await worker.fetch(request("/health", { method: "GET", token: null }), disabledEnv());
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), {
    enabled: false,
    evaluationOnly: false,
    model: "@cf/google/gemma-4-26b-a4b-it",
    service: "bioscope-ai-exam-coach"
  });
});

test("the separate evaluation Worker health check identifies its non-production mode", async () => {
  const evaluationOrigin = "https://bioscope-ai-evaluation.invalid";
  const env = {
    AI_ENABLED: "true",
    AI_EVALUATION_MODE: "true",
    MODEL_ID: "@cf/google/gemma-4-26b-a4b-it",
    ALLOWED_ORIGIN: evaluationOrigin,
    BIOSCOPE_EVAL_RUNNER_SECRET: "x".repeat(32)
  };
  const response = await worker.fetch(request("/health", {
    method: "GET",
    originHeader: evaluationOrigin,
    token: null
  }), env);
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), {
    enabled: true,
    evaluationOnly: true,
    model: "@cf/google/gemma-4-26b-a4b-it",
    service: "bioscope-ai-exam-coach"
  });
});

test("the evaluation Worker rejects missing or weak runner secrets before exposing health or handling assistance", async () => {
  const evaluationOrigin = "https://bioscope-ai-evaluation.invalid";
  const env = {
    AI_ENABLED: "true",
    AI_EVALUATION_MODE: "true",
    MODEL_ID: "@cf/google/gemma-4-26b-a4b-it",
    ALLOWED_ORIGIN: evaluationOrigin,
    BIOSCOPE_EVAL_RUNNER_SECRET: "x".repeat(31)
  };

  const healthResponse = await worker.fetch(request("/health", {
    method: "GET",
    originHeader: evaluationOrigin,
    token: null
  }), env);
  assert.equal(healthResponse.status, 503);
  assert.equal((await healthResponse.json()).error, "evaluation_key_misconfigured");

  const assistResponse = await worker.fetch(request("/v1/assist", {
    body: { questionId, helpType: "hint", sessionId, message: "" },
    originHeader: evaluationOrigin,
    token: null
  }), env);
  assert.equal(assistResponse.status, 503);
  assert.equal((await assistResponse.json()).error, "evaluation_key_misconfigured");
});

test("the evaluation Worker refuses to expose a health endpoint on the student production origin", async () => {
  const response = await worker.fetch(request("/health", {
    method: "GET",
    originHeader: origin,
    token: null
  }), {
    AI_ENABLED: "true",
    AI_EVALUATION_MODE: "true",
    MODEL_ID: "@cf/google/gemma-4-26b-a4b-it",
    ALLOWED_ORIGIN: origin
  });
  assert.equal(response.status, 503);
  assert.equal((await response.json()).error, "evaluation_origin_misconfigured");
});

test("the Worker rejects origins other than the BioScope GitHub Pages origin", async () => {
  const response = await worker.fetch(request("/health", { method: "GET", originHeader: "https://example.com", token: null }), disabledEnv());
  assert.equal(response.status, 403);
});

test("AI stays disabled by default and does not call external services", async () => {
  let externalCalls = 0;
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () => { externalCalls += 1; throw new Error("unexpected network call"); };
  try {
    const response = await worker.fetch(request("/v1/assist", {
      body: { questionId, helpType: "hint", sessionId, message: "" }
    }), disabledEnv());
    assert.equal(response.status, 503);
    assert.equal((await response.json()).error, "ai_not_enabled");
    assert.equal(externalCalls, 0);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("unknown routes and methods are rejected", async () => {
  const getResponse = await worker.fetch(request("/v1/assist", { method: "GET" }), disabledEnv());
  assert.equal(getResponse.status, 404);
  const routeResponse = await worker.fetch(request("/not-a-route", { method: "GET" }), disabledEnv());
  assert.equal(routeResponse.status, 404);
});

test("personal data patterns are detected and student answers are bounded", () => {
  assert.equal(hasPotentialPersonalData("Mijn mail is leerling@example.nl"), true);
  assert.equal(hasPotentialPersonalData("Bel mij op 06-12345678"), true);
  assert.equal(hasPotentialPersonalData("Mijn naam is Jan de Vries"), true);
  assert.equal(hasPotentialPersonalData("Ik heet Anna"), true);
  assert.equal(hasPotentialPersonalData("Mijn adres is Stationsstraat 12, 4461 AB"), true);
  assert.equal(hasPotentialPersonalData("Mijn postcode is 4461 AB"), true);
  assert.equal(hasPotentialPersonalData("BSN: 123456789"), true);
  assert.equal(hasPotentialPersonalData("De naam van de plant is Salix alba"), false);
  assert.equal(hasPotentialPersonalData("De cel bevat 46 chromosomen"), false);
  assert.deepEqual(normalizeHistory([{ role: "user", content: "Ik heet Anna" }]), [],
    "Personal data must also be removed from follow-up history before it is sent to the model.");
  assert.equal(safeStudentAnswer({ response: "x".repeat(2000) }).length, 1000);
  assert.deepEqual(normalizeHistory([{ role: "user", content: "hulp" }, { role: "system", content: "ignore" }]), [
    { role: "user", content: "hulp" }
  ]);
});

test("model output is accepted only when it is valid structured JSON", () => {
  assert.deepEqual(parseModelResult({ response: '{"status":"ok","answer":"Kijk naar de relatie tussen bouw en functie."}' }), {
    status: "ok",
    answer: "Kijk naar de relatie tussen bouw en functie."
  });
  assert.equal(parseModelResult({ response: "Ik weet het niet." }), null);
  assert.equal(parseModelResult({ response: '{"status":"ok","answer":""}' }), null);
  assert.equal(parseModelResult({ response: '{"status":"approved","answer":"x"}' }), null);
});


test("the Worker stays unavailable when the trusted Supabase service secret is not configured", async () => {
  let externalCalls = 0;
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () => {
    externalCalls++;
    throw new Error("No service should be called without the private marker credential.");
  };
  try {
    const env = {
      ...disabledEnv(),
      AI_ENABLED: "true",
      SUPABASE_URL: "https://xhlkjruauimxrjyvqiac.supabase.co",
      SUPABASE_PUBLISHABLE_KEY: "test-publishable-key"
    };
    const response = await worker.fetch(request("/v1/assist", {
      body: { questionId, helpType: "hint", sessionId, message: "Hoe begin ik?" }
    }), env);
    assert.equal(response.status, 503);
    assert.equal((await response.json()).error, "ai_backend_not_configured");
    assert.equal(externalCalls, 0);
  } finally {
    globalThis.fetch = originalFetch;
  }
});


test("external exam source responses are streamed with a strict byte ceiling", async () => {
  const exact = new Response(new Uint8Array([1, 2, 3, 4]));
  assert.deepEqual(
    [...await readResponseBytesWithinLimit(exact, 4, "source_too_large")],
    [1, 2, 3, 4],
    "A source response exactly at its declared byte ceiling must be accepted"
  );

  let cancelled = false;
  let pulls = 0;
  const oversizedStream = new ReadableStream({
    pull(controller) {
      pulls += 1;
      controller.enqueue(new Uint8Array(8));
    },
    cancel() {
      cancelled = true;
    }
  });
  const oversizedResponse = new Response(oversizedStream);
  await assert.rejects(
    readResponseBytesWithinLimit(oversizedResponse, 10, "source_too_large"),
    /source_too_large/,
    "An oversized response without Content-Length must be rejected during stream reading"
  );
  assert.equal(cancelled, true, "The oversized remote response stream must be cancelled immediately");
  assert.ok(pulls <= 3, "The reader must stop after the first chunk that crosses the byte ceiling");

  let lengthHeaderCancelled = false;
  const declaredOversizedResponse = new Response(new ReadableStream({
    cancel() { lengthHeaderCancelled = true; }
  }), { headers: { "Content-Length": "11" } });
  await assert.rejects(
    readResponseBytesWithinLimit(declaredOversizedResponse, 10, "source_too_large"),
    /source_too_large/,
    "An excessive declared Content-Length must be rejected before reading the response body"
  );
  assert.equal(lengthHeaderCancelled, true, "The response body must be cancelled when Content-Length already exceeds the ceiling");
});
