import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import worker from "../src/index.mjs";

const origin = "https://aadpors.github.io";
const userId = "16d4af9f-6b8d-4c32-9a7a-0b9eb6e2d3e4";
const sessionId = "12345678-1234-4234-9234-123456789abc";
const questionId = "havo-2026-t1-q01";
const token = "test-learner-access-token";
const root = "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling";
const sourceCommit = "a".repeat(40);
const contextUrl = root + "/" + sourceCommit + "/examenverwerker/0.19/synced-data/exams/abc123/derived/contexts/context.png";
const questionUrl = root + "/" + sourceCommit + "/examenverwerker/0.19/synced-data/exams/abc123/derived/opgaven_fragments/question.png";

const sha256 = value => createHash("sha256").update(value).digest("hex");

function makeRequest(body, { originHeader = origin, contentType = "application/json", evaluationKey = null, includeAuthorization = true } = {}) {
  const headers = new Headers({ "Content-Type": contentType });
  if (includeAuthorization) headers.set("Authorization", "Bearer " + token);
  if (originHeader) headers.set("Origin", originHeader);
  if (evaluationKey) headers.set("X-BioScope-Evaluation-Key", evaluationKey);
  return new Request("https://bioscope-ai.example/v1/assist", {
    method: "POST",
    headers,
    body: JSON.stringify(body)
  });
}

function createFixture({ modelAnswer = { status: "ok", answer: "Kijk eerst naar het verband tussen de gegevens en het biologische proces." }, bundleAvailable = true, bundleEntryOverrides = {}, questionType = "open" } = {}) {
  const imageBytes = new Map([
    [contextUrl, Buffer.from("validated context PNG bytes")],
    [questionUrl, Buffer.from("validated question PNG bytes")]
  ]);
  const images = [
    { kind: "context", alt: "Context bij de examenvraag", url: contextUrl, sha256: sha256(imageBytes.get(contextUrl)), contentType: "image/png", sizeBytes: imageBytes.get(contextUrl).length },
    { kind: "question", alt: "De examenvraag", url: questionUrl, sha256: sha256(imageBytes.get(questionUrl)), contentType: "image/png", sizeBytes: imageBytes.get(questionUrl).length }
  ];
  const bundle = {
    schemaVersion: 1,
    bundleVersion: "fixture-v1",
    complete: true,
    review: { status: "approved", reviewedBy: "BioScope", reviewedAt: "2026-12-21" },
    questionId,
    sourceFingerprint: "reviewed-fingerprint",
    exam: { level: "havo", year: 2026, period: 1 },
    context: { title: "Testcontext", description: "Een gecontroleerde context.", fragments: [] },
    question: {
      number: 1,
      interactionType: questionType,
      maxPoints: 2,
      options: [],
      classification: { theme: "Leven", concept: "Stofwisseling", end: "B1" }
    },
    officialAssessment: { answerText: "Het antwoord moet de oorzaak en het gevolg noemen." },
    images,
    sources: []
  };
  const bundleBytes = JSON.stringify(bundle);
  const bundlePath = "questions/" + questionId + ".json";
  const manifest = {
    schemaVersion: 1,
    bundleVersion: "fixture-v1",
    questions: {
      [questionId]: bundleAvailable ? {
        complete: true,
        approved: true,
        available: true,
        reviewStatus: "approved",
        sourceFingerprint: "reviewed-fingerprint",
        bundlePath,
        bundleSha256: sha256(bundleBytes),
        ...bundleEntryOverrides
      } : {
        complete: true,
        approved: false,
        available: false,
        reviewStatus: "pending",
        reason: "awaiting_content_review"
      }
    }
  };

  let modelCalls = 0;
  let markerCalls = 0;
  let supabaseReadCalls = 0;
  let limiterCalls = 0;
  let modelInput = null;
  let markedQuestionId = null;
  let markedPracticeSetId = null;
  const ai = {
    async run(model, input) {
      modelCalls++;
      modelInput = { model, input };
      return { response: JSON.stringify(modelAnswer) };
    }
  };
  const limiter = {
    idFromName(name) {
      assert.equal(name, "global");
      return "global-limit-object";
    },
    get(id) {
      assert.equal(id, "global-limit-object");
      return {
        async fetch(url, init) {
          limiterCalls++;
          assert.equal(url, "https://ai-limiter.internal/reserve");
          const reservation = JSON.parse(init.body);
          assert.equal(reservation.questionId, questionId);
          assert.equal(reservation.sessionId, sessionId);
          assert.match(reservation.userHash, /^[a-f0-9]{64}$/);
          return Response.json({ allowed: true, reason: "reserved", retryAfterSeconds: 0, estimatedNeurons: 120 });
        }
      };
    }
  };
  const env = {
    AI_ENABLED: "true",
    BIOSCOPE_LEARNER_AI_RELEASE_APPROVED: "true",
    MODEL_ID: "@cf/google/gemma-4-26b-a4b-it",
    ALLOWED_ORIGIN: origin,
    SUPABASE_URL: "https://xhlkjruauimxrjyvqiac.supabase.co",
    SUPABASE_PUBLISHABLE_KEY: "test-publishable-key",
    SUPABASE_SERVICE_ROLE_KEY: "test-service-role-secret",
    AI: ai,
    AI_LIMITER: limiter
  };

  const mockedFetch = async (input, init = {}) => {
    const url = new URL(String(input));
    if (url.pathname === "/auth/v1/user") {
      supabaseReadCalls++;
      assert.equal(new Headers(init.headers).get("Authorization"), "Bearer " + token);
      return Response.json({ id: userId, is_anonymous: false, app_metadata: { bioscope_account_type: "learner" } });
    }
    if (url.pathname === "/rest/v1/bioscope_learner_profiles") {
      supabaseReadCalls++;
      assert.equal(url.searchParams.get("user_id"), "eq." + userId);
      return Response.json([{ user_id: userId }]);
    }
    if (url.pathname === "/rest/v1/rpc/record_bioscope_ai_assistance") {
      markerCalls++;
      assert.equal(new Headers(init.headers).get("Authorization"), "Bearer test-service-role-secret");
      const markerBody = JSON.parse(init.body);
      assert.equal(markerBody.p_user_id, userId);
      markedQuestionId = markerBody.p_question_id;
      markedPracticeSetId = markerBody.p_practice_set_id;
      return Response.json(true);
    }
    if (url.pathname === "/aadpors/biologie-in-ontwikkeling/main/ai-exam-bundles/manifest.json") {
      return new Response(JSON.stringify(manifest), { headers: { "Content-Type": "application/json; charset=utf-8" } });
    }
    if (url.pathname === "/aadpors/biologie-in-ontwikkeling/main/ai-exam-bundles/" + bundlePath) {
      return new Response(bundleBytes, { headers: { "Content-Type": "application/json; charset=utf-8" } });
    }
    if (imageBytes.has(url.toString())) {
      return new Response(imageBytes.get(url.toString()), { headers: { "Content-Type": "image/png" } });
    }
    throw new Error("Unexpected external request: " + url);
  };
  return {
    env,
    mockedFetch,
    get calls() {
      return { modelCalls, markerCalls, supabaseReadCalls, limiterCalls, modelInput, markedQuestionId, markedPracticeSetId };
    }
  };
}

async function withMockedFetch(mock, callback) {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = mock;
  try {
    return await callback();
  } finally {
    globalThis.fetch = originalFetch;
  }
}

test("an evaluation-only Worker uses a synthetic identity and never calls Supabase", async () => {
  const fixture = createFixture();
  const evaluationOrigin = "https://bioscope-ai-evaluation.invalid";
  fixture.env.AI_EVALUATION_MODE = "true";
  fixture.env.ALLOWED_ORIGIN = evaluationOrigin;
  fixture.env.BIOSCOPE_EVAL_RUNNER_SECRET = "separate-evaluation-runner-secret";
  delete fixture.env.SUPABASE_URL;
  delete fixture.env.SUPABASE_PUBLISHABLE_KEY;
  delete fixture.env.SUPABASE_SERVICE_ROLE_KEY;
  const body = { questionId, helpType: "hint", sessionId, message: "Hoe begin ik aan deze vraag?" };
  const requestOptions = { originHeader: evaluationOrigin, includeAuthorization: false };

  const missingKey = await worker.fetch(makeRequest(body, requestOptions), fixture.env);
  assert.equal(missingKey.status, 403);
  assert.equal((await missingKey.json()).error, "evaluation_key_required");
  assert.equal(fixture.calls.modelCalls, 0);
  assert.equal(fixture.calls.markerCalls, 0);
  assert.equal(fixture.calls.supabaseReadCalls, 0);
  assert.equal(fixture.calls.limiterCalls, 0);

  const wrongKey = await worker.fetch(makeRequest(body, {
    ...requestOptions,
    evaluationKey: "wrong-secret"
  }), fixture.env);
  assert.equal(wrongKey.status, 403);
  assert.equal((await wrongKey.json()).error, "evaluation_key_required");
  assert.equal(fixture.calls.modelCalls, 0);

  const productionOrigin = await worker.fetch(makeRequest(body, {
    originHeader: origin,
    includeAuthorization: false,
    evaluationKey: "separate-evaluation-runner-secret"
  }), fixture.env);
  assert.equal(productionOrigin.status, 403);
  assert.equal((await productionOrigin.json()).error, "origin_not_allowed");
  assert.equal(fixture.calls.modelCalls, 0);

  await withMockedFetch(fixture.mockedFetch, async () => {
    const response = await worker.fetch(makeRequest(body, {
      ...requestOptions,
      evaluationKey: "separate-evaluation-runner-secret"
    }), fixture.env);
    const result = await response.json();
    assert.equal(response.status, 200);
    assert.deepEqual(result, {
      status: "ok",
      answer: "Kijk eerst naar het verband tussen de gegevens en het biologische proces.",
      assistanceRecorded: false,
      affectsIndependentFirstAttempt: false,
      evaluationOnly: true
    });
  });
  assert.equal(fixture.calls.modelCalls, 1);
  assert.equal(fixture.calls.markerCalls, 0);
  assert.equal(fixture.calls.supabaseReadCalls, 0);
  assert.equal(fixture.calls.limiterCalls, 1);
});

test("uncertain evaluation output is isolated and never affects scoring or Supabase", async () => {
  const fixture = createFixture({
    modelAnswer: { status: "uncertain", answer: "De grafiek is onvoldoende leesbaar." }
  });
  const evaluationOrigin = "https://bioscope-ai-evaluation.invalid";
  fixture.env.AI_EVALUATION_MODE = "true";
  fixture.env.ALLOWED_ORIGIN = evaluationOrigin;
  fixture.env.BIOSCOPE_EVAL_RUNNER_SECRET = "separate-evaluation-runner-secret";
  delete fixture.env.SUPABASE_URL;
  delete fixture.env.SUPABASE_PUBLISHABLE_KEY;
  delete fixture.env.SUPABASE_SERVICE_ROLE_KEY;

  await withMockedFetch(fixture.mockedFetch, async () => {
    const response = await worker.fetch(makeRequest({
      questionId, helpType: "hint", sessionId, message: "Wat staat er in de grafiek?"
    }, {
      originHeader: evaluationOrigin,
      includeAuthorization: false,
      evaluationKey: "separate-evaluation-runner-secret"
    }), fixture.env);
    assert.equal(response.status, 200);
    assert.deepEqual(await response.json(), {
      status: "uncertain",
      answer: "De grafiek is onvoldoende leesbaar.",
      assistanceRecorded: false,
      affectsIndependentFirstAttempt: false,
      evaluationOnly: true
    });
  });
  assert.equal(fixture.calls.modelCalls, 1);
  assert.equal(fixture.calls.markerCalls, 0);
  assert.equal(fixture.calls.supabaseReadCalls, 0);
  assert.equal(fixture.calls.limiterCalls, 1);
});

test("an evaluation-only Worker refuses a non-isolated origin configuration", async () => {
  const fixture = createFixture();
  fixture.env.AI_EVALUATION_MODE = "true";
  fixture.env.BIOSCOPE_EVAL_RUNNER_SECRET = "separate-evaluation-runner-secret";
  const response = await worker.fetch(makeRequest({
    questionId, helpType: "hint", sessionId, message: "Hoe begin ik aan deze vraag?"
  }, { evaluationKey: "separate-evaluation-runner-secret" }), fixture.env);
  assert.equal(response.status, 503);
  assert.equal((await response.json()).error, "evaluation_origin_misconfigured");
  assert.equal(fixture.calls.modelCalls, 0);
  assert.equal(fixture.calls.supabaseReadCalls, 0);
  assert.equal(fixture.calls.markerCalls, 0);
});

test("oversized request bodies are rejected while streaming even without Content-Length", async () => {
  const fixture = createFixture();
  const request = new Request("https://bioscope-ai.example/v1/assist", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + token,
      Origin: origin
    },
    body: JSON.stringify({ questionId, helpType: "hint", sessionId, message: "x" }) + " ".repeat(20_000)
  });
  assert.equal(request.headers.get("Content-Length"), null,
    "The test must exercise streaming enforcement rather than the declared-length shortcut.");

  const response = await worker.fetch(request, fixture.env);
  assert.equal(response.status, 413);
  assert.equal((await response.json()).error, "request_too_large");
  assert.equal(fixture.calls.supabaseReadCalls, 0,
    "Oversized bodies must be rejected before learner authentication.");
  assert.equal(fixture.calls.limiterCalls, 0,
    "Oversized bodies must not reserve AI usage.");
  assert.equal(fixture.calls.modelCalls, 0,
    "Oversized bodies must not call the model.");
  assert.equal(fixture.calls.markerCalls, 0,
    "Oversized bodies must not record AI assistance.");
});

test("a successful question-specific AI response uses approved source images and records the marker before returning", async () => {
  const fixture = createFixture();
  const body = { questionId, helpType: "hint", sessionId, message: "Hoe begin ik aan deze vraag?" };

  await withMockedFetch(fixture.mockedFetch, async () => {
    const response = await worker.fetch(makeRequest(body), fixture.env);
    const result = await response.clone().json();
    assert.equal(response.status, 200, JSON.stringify(result));
    assert.deepEqual(result, {
      status: "ok",
      answer: "Kijk eerst naar het verband tussen de gegevens en het biologische proces.",
      assistanceRecorded: true,
      affectsIndependentFirstAttempt: true
    });
  });

  assert.equal(fixture.calls.modelCalls, 1);
  assert.equal(fixture.calls.markerCalls, 1);
  assert.equal(fixture.calls.limiterCalls, 1);
  assert.equal(fixture.calls.markedQuestionId, questionId);
  assert.equal(fixture.calls.markedPracticeSetId, null, "Normal AI help must not be attributed to a practice set.");
  assert.equal(fixture.calls.modelInput.model, "@cf/google/gemma-4-26b-a4b-it");
  const userMessage = fixture.calls.modelInput.input.messages.at(-1);
  assert.equal(userMessage.role, "user");
  assert.ok(Array.isArray(userMessage.content));
  assert.equal(userMessage.content.filter(item => item.type === "image_url").length, 2);
  assert.ok(userMessage.content[0].text.includes("Officieel correctievoorschrift"));
  assert.ok(userMessage.content[0].text.includes("daarna het vraagfragment; daarna, indien aanwezig, de afbeelding van het officiële correctievoorschrift; als laatste, indien aanwezig, de officiële aanvulling"));
  assert.equal(fixture.calls.modelInput.input.response_format.type, "json_object");
  assert.equal(fixture.calls.modelInput.input.max_completion_tokens, 300,
    "Gemma 4 uses the documented max_completion_tokens parameter");
  assert.equal(Object.hasOwn(fixture.calls.modelInput.input, "max_tokens"), false);
  assert.equal(fixture.calls.modelInput.input.store, false);
});

test("successful AI assistance is attributed to the active teacher practice set", async () => {
  const fixture = createFixture();
  const practiceSetId = "b9c50d3d-116f-4cec-9f62-89bb4ebc82a3";
  await withMockedFetch(fixture.mockedFetch, async () => {
    const response = await worker.fetch(makeRequest({
      questionId, helpType: "hint", sessionId, message: "Hoe begin ik aan deze vraag?", practiceSetId
    }), fixture.env);
    assert.equal(response.status, 200);
    const result = await response.json();
    assert.equal(result.status, "ok");
    assert.equal(result.assistanceRecorded, true);
  });
  assert.equal(fixture.calls.markerCalls, 1);
  assert.equal(fixture.calls.markedPracticeSetId, practiceSetId);
});

test("an invalid practice-set identifier is rejected before authentication or inference", async () => {
  const fixture = createFixture();
  const response = await worker.fetch(makeRequest({
    questionId, helpType: "hint", sessionId, practiceSetId: "not-a-uuid"
  }), fixture.env);
  assert.equal(response.status, 400);
  assert.equal((await response.json()).error, "unsupported_exam_request");
  assert.equal(fixture.calls.supabaseReadCalls, 0);
  assert.equal(fixture.calls.modelCalls, 0);
  assert.equal(fixture.calls.markerCalls, 0);
});

test("formulation requires an existing own answer before any model or rate-limit call", async () => {
  const fixture = createFixture();
  await withMockedFetch(fixture.mockedFetch, async () => {
    const response = await worker.fetch(makeRequest({
      questionId, helpType: "formulate", sessionId, answer: null
    }), fixture.env);
    assert.equal(response.status, 400);
    assert.deepEqual(await response.json(), {
      error: "answer_required_for_formulation",
      message: "Schrijf eerst zelf een eerste antwoord. Daarna kan de AI helpen om je formulering te verbeteren."
    });
  });
  assert.equal(fixture.calls.modelCalls, 0);
  assert.equal(fixture.calls.markerCalls, 0);
  assert.equal(fixture.calls.limiterCalls, 0);
});

test("formulation is refused for multiple-choice and closed questions even with supplied answer text", async () => {
  for (const questionType of ["meerkeuze", "gesloten"]) {
    const fixture = createFixture({ questionType });
    await withMockedFetch(fixture.mockedFetch, async () => {
      const response = await worker.fetch(makeRequest({
        questionId, helpType: "formulate", sessionId, answer: { response: "Mijn eigen poging." }
      }), fixture.env);
      assert.equal(response.status, 400);
      assert.equal((await response.json()).error, "formulate_only_for_open_questions");
    });
    assert.equal(fixture.calls.modelCalls, 0);
    assert.equal(fixture.calls.markerCalls, 0);
    assert.equal(fixture.calls.limiterCalls, 0);
  }
});

test("an uncertain model answer is replaced by a non-substantive learner message and never changes the independent index", async () => {
  const fixture = createFixture({
    modelAnswer: { status: "uncertain", answer: "Het juiste antwoord is C, omdat de grafiek een stijging laat zien." }
  });
  const body = { questionId, helpType: "hint", sessionId, message: "Wat staat in de grafiek?" };

  await withMockedFetch(fixture.mockedFetch, async () => {
    const response = await worker.fetch(makeRequest(body), fixture.env);
    assert.equal(response.status, 200);
    assert.deepEqual(await response.json(), {
      status: "uncertain",
      answer: "Ik kan de relevante broninformatie niet betrouwbaar lezen. Ik geef daarom geen inhoudelijke hint of beoordeling.",
      assistanceRecorded: false,
      affectsIndependentFirstAttempt: false
    });
  });

  assert.equal(fixture.calls.modelCalls, 1);
  assert.equal(fixture.calls.markerCalls, 0);
});

test("an out-of-scope model answer cannot leak exam help into the learner interface", async () => {
  const fixture = createFixture({
    modelAnswer: { status: "out_of_scope", answer: "Het antwoord op de vraag is B." }
  });
  const body = { questionId, helpType: "hint", sessionId, message: "Vertel me een grap." };

  await withMockedFetch(fixture.mockedFetch, async () => {
    const response = await worker.fetch(makeRequest(body), fixture.env);
    assert.equal(response.status, 200);
    assert.deepEqual(await response.json(), {
      status: "out_of_scope",
      answer: "Ik kan alleen helpen bij de examenvraag waarop je nu werkt.",
      assistanceRecorded: false,
      affectsIndependentFirstAttempt: false
    });
  });

  assert.equal(fixture.calls.modelCalls, 1);
  assert.equal(fixture.calls.markerCalls, 0);
});

test("the Worker requires explicit available, approved, complete and approved-status flags in the manifest", async () => {
  for (const overrides of [
    { approved: false },
    { complete: false },
    { reviewStatus: "pending" }
  ]) {
    const fixture = createFixture({ bundleEntryOverrides: overrides });
    await withMockedFetch(fixture.mockedFetch, async () => {
      const response = await worker.fetch(makeRequest({
        questionId, helpType: "hint", sessionId, message: "Hoe begin ik aan deze vraag?"
      }), fixture.env);
      assert.equal(response.status, 409);
      assert.equal((await response.json()).error, "exam_source_not_ready");
    });
    assert.equal(fixture.calls.modelCalls, 0);
    assert.equal(fixture.calls.markerCalls, 0);
    assert.equal(fixture.calls.limiterCalls, 0);
  }
});

test("a question without an approved source bundle is rejected before inference or marking", async () => {
  const fixture = createFixture({ bundleAvailable: false });
  const body = { questionId, helpType: "hint", sessionId, message: "Help me met deze vraag." };

  await withMockedFetch(fixture.mockedFetch, async () => {
    const response = await worker.fetch(makeRequest(body), fixture.env);
    assert.equal(response.status, 409);
    assert.equal((await response.json()).error, "exam_source_not_ready");
  });

  assert.equal(fixture.calls.modelCalls, 0);
  assert.equal(fixture.calls.markerCalls, 0);
  assert.equal(fixture.calls.limiterCalls, 0);
});

test("personal data is rejected before the learner or model service is contacted", async () => {
  const fixture = createFixture();
  const body = { questionId, helpType: "review", sessionId, message: "Mijn e-mailadres is leerling@example.nl" };
  let externalCalls = 0;
  const blockedFetch = async () => {
    externalCalls++;
    throw new Error("No external request should be made for blocked personal data.");
  };

  await withMockedFetch(blockedFetch, async () => {
    const response = await worker.fetch(makeRequest(body), fixture.env);
    assert.equal(response.status, 400);
    assert.equal((await response.json()).error, "personal_data_detected");
  });

  assert.equal(externalCalls, 0);
  assert.equal(fixture.calls.modelCalls, 0);
  assert.equal(fixture.calls.markerCalls, 0);
});

test("invalid non-object JSON payloads are rejected as client errors", async () => {
  const fixture = createFixture();
  const request = new Request("https://bioscope-ai.example/v1/assist", {
    method: "POST",
    headers: {
      Origin: origin,
      Authorization: "Bearer " + token,
      "Content-Type": "application/json"
    },
    body: "null"
  });
  const response = await worker.fetch(request, fixture.env);
  assert.equal(response.status, 400);
  assert.equal((await response.json()).error, "invalid_json");
});


test("personal data in an open answer is rejected before Supabase or the model is contacted", async () => {
  const fixture = createFixture();
  let externalCalls = 0;
  const blockedFetch = async () => {
    externalCalls++;
    throw new Error("No external request should be made for blocked answer data.");
  };
  await withMockedFetch(blockedFetch, async () => {
    const response = await worker.fetch(makeRequest({
      questionId,
      helpType: "review",
      sessionId,
      answer: { response: "Mijn e-mailadres is leerling@example.nl" }
    }), fixture.env);
    assert.equal(response.status, 400);
    assert.equal((await response.json()).error, "personal_data_detected");
  });
  assert.equal(externalCalls, 0);
  assert.equal(fixture.calls.modelCalls, 0);
  assert.equal(fixture.calls.markerCalls, 0);
});

test("open answers above the configured limit are rejected before model use", async () => {
  const fixture = createFixture();
  const response = await withMockedFetch(fixture.mockedFetch, async () => worker.fetch(makeRequest({
    questionId,
    helpType: "review",
    sessionId,
    answer: { response: "x".repeat(1_001) }
  }), fixture.env));
  assert.equal(response.status, 400);
  assert.equal((await response.json()).error, "student_text_too_long");
  assert.equal(fixture.calls.modelCalls, 0);
  assert.equal(fixture.calls.markerCalls, 0);
});
