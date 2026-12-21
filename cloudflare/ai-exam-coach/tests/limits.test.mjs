import test from "node:test";
import assert from "node:assert/strict";
import { AiUsageLimiter, DEFAULT_LIMITS, estimateNeuronReservation, reserveAiUsage } from "../src/limits.mjs";

const user = "a".repeat(64);
const session = "12345678-1234-4234-9234-123456789abc";
const question = "havo-2026-t1-q01";
const now = Date.UTC(2026, 11, 21, 10, 0, 0);

function reserve(globalState, userState, offsetMs = 0, extra = {}) {
  return reserveAiUsage(globalState, userState, {
    userHash: user,
    sessionId: session,
    questionId: question,
    estimatedNeurons: 50,
    ...extra
  }, now + offsetMs);
}

test("a request reserves global and learner usage counters", () => {
  const result = reserve(null, null);
  assert.equal(result.allowed, true);
  assert.equal(result.globalState.minuteRequests, 1);
  assert.equal(result.globalState.estimatedNeurons, 50);
  assert.equal(result.userState.sessionRequests, 1);
  assert.equal(result.userState.questionCounts[question], 1);
});

test("a learner must wait at least ten seconds between successful AI reservations", () => {
  const first = reserve(null, null);
  const tooSoon = reserve(first.globalState, first.userState, 9_999);
  assert.equal(tooSoon.allowed, false);
  assert.equal(tooSoon.reason, "minimum_interval");
  assert.equal(tooSoon.retryAfterSeconds, 1);
  const ready = reserve(first.globalState, first.userState, 10_000);
  assert.equal(ready.allowed, true);
});

test("a question is capped at five successful AI reservations per UTC day", () => {
  let globalState = null;
  let userState = null;
  for (let i = 0; i < 5; i++) {
    const result = reserve(globalState, userState, i * 10_000);
    assert.equal(result.allowed, true);
    globalState = result.globalState;
    userState = result.userState;
  }
  const denied = reserve(globalState, userState, 50_000);
  assert.equal(denied.allowed, false);
  assert.equal(denied.reason, "question_limit");
});

test("a session is capped at twenty AI requests", () => {
  let globalState = null;
  let userState = null;
  for (let i = 0; i < DEFAULT_LIMITS.maximumPerSession; i++) {
    const result = reserve(globalState, userState, i * 10_000, {
      questionId: `havo-2026-t1-q${String(i + 1).padStart(2, "0")}`
    });
    assert.equal(result.allowed, true);
    globalState = result.globalState;
    userState = result.userState;
  }
  const denied = reserve(globalState, userState, 210_000, {
    questionId: "havo-2026-t1-q21"
  });
  assert.equal(denied.allowed, false);
  assert.equal(denied.reason, "session_limit");
});

test("the global per-minute rate and daily neuron budget are enforced", () => {
  const minuteLimited = reserveAiUsage(
    { dayKey: "2026-12-21", estimatedNeurons: 0, minuteKey: Math.floor(now / 60_000), minuteRequests: 240 },
    null,
    { userHash: user, sessionId: session, questionId: question, estimatedNeurons: 50 },
    now
  );
  assert.equal(minuteLimited.allowed, false);
  assert.equal(minuteLimited.reason, "global_minute_limit");

  const budgetLimited = reserveAiUsage(
    { dayKey: "2026-12-21", estimatedNeurons: 8_980, minuteKey: Math.floor(now / 60_000), minuteRequests: 1 },
    null,
    { userHash: user, sessionId: session, questionId: question, estimatedNeurons: 50 },
    now
  );
  assert.equal(budgetLimited.allowed, false);
  assert.equal(budgetLimited.reason, "daily_budget");
});

test("daily and session counters reset at the appropriate boundary", () => {
  const previous = reserve(null, null);
  const nextDayTime = Date.UTC(2026, 11, 22, 0, 0, 1);
  const nextDay = reserveAiUsage(
    previous.globalState,
    previous.userState,
    { userHash: user, sessionId: "22345678-1234-4234-9234-123456789abc", questionId: question, estimatedNeurons: 50 },
    nextDayTime
  );
  assert.equal(nextDay.allowed, true);
  assert.equal(nextDay.globalState.estimatedNeurons, 50);
  assert.equal(nextDay.userState.questionCounts[question], 1);
  assert.equal(nextDay.userState.sessionRequests, 1);
});

test("neuron reservation conservatively includes image and response allowance", () => {
  const textOnly = estimateNeuronReservation({ promptCharacters: 1000, bundleCharacters: 500, studentCharacters: 200, imageCount: 0 });
  const withOneImage = estimateNeuronReservation({ promptCharacters: 1000, bundleCharacters: 500, studentCharacters: 200, imageCount: 1 });
  const withThreeImages = estimateNeuronReservation({ promptCharacters: 1000, bundleCharacters: 500, studentCharacters: 200, imageCount: 3 });
  assert.ok(withOneImage > textOnly);
  assert.ok(withThreeImages > withOneImage);
  assert.ok(withOneImage > 0);
  assert.equal(
    estimateNeuronReservation({ imageCount: 1, promptCharacters: 0, bundleCharacters: 0, studentCharacters: 0, historyCharacters: 0, maximumOutputTokens: 0 }),
    73,
    "The image reservation must conservatively budget 8,000 image tokens per image."
  );
  assert.equal(
    estimateNeuronReservation({ imageCount: 3, promptCharacters: 0, bundleCharacters: 0, studentCharacters: 0, historyCharacters: 0, maximumOutputTokens: 0 }),
    219,
    "The daily Neuron estimate must scale with every source image."
  );
});

test("a learner cannot bypass the daily cap by starting new sessions", () => {
  let globalState = null;
  let userState = null;
  for (let i = 0; i < DEFAULT_LIMITS.maximumPerDay; i++) {
    const result = reserve(globalState, userState, i * 10_000, {
      sessionId: i % 2 === 0 ? session : "22345678-1234-4234-9234-123456789abc",
      questionId: `havo-2026-t1-q${String(i + 1).padStart(2, "0")}`
    });
    assert.equal(result.allowed, true);
    globalState = result.globalState;
    userState = result.userState;
  }
  const denied = reserve(globalState, userState, 310_000, {
    sessionId: "32345678-1234-4234-9234-123456789abc",
    questionId: "havo-2026-t1-q31"
  });
  assert.equal(denied.allowed, false);
  assert.equal(denied.reason, "daily_user_limit");
});

test("the Durable Object reserves usage atomically and schedules privacy cleanup", async () => {
  const values = new Map();
  let alarmAt = null;
  const kv = {
    get: key => values.get(key),
    put: (key, value) => values.set(key, value),
    delete: key => values.delete(key),
    list: ({ prefix = "", startAfter = "", limit = 500 } = {}) => new Map(
      [...values.entries()]
        .filter(([key]) => key.startsWith(prefix) && key > startAfter)
        .sort(([a], [b]) => a.localeCompare(b))
        .slice(0, limit)
    )
  };
  const ctx = {
    storage: {
      kv,
      transactionSync: callback => callback(),
      getAlarm: async () => alarmAt,
      setAlarm: async value => { alarmAt = value; }
    }
  };
  const oldNow = Date.now;
  Date.now = () => now;
  try {
    const limiter = new AiUsageLimiter(ctx, { DAILY_ESTIMATED_NEURON_BUDGET: "9000" });
    const response = await limiter.fetch(new Request("https://limit.example/reserve", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ userHash: user, sessionId: session, questionId: question, estimatedNeurons: 50 })
    }));
    assert.equal(response.status, 200);
    assert.equal((await response.json()).allowed, true);
    assert.equal(values.get("global").estimatedNeurons, 50);
    assert.equal(values.get("user:" + user).dailyRequests, 1);
    assert.equal(alarmAt, now + 24 * 60 * 60 * 1000);
  } finally {
    Date.now = oldNow;
  }
});

test("the Durable Object removes expired user limiter records but preserves recent users", async () => {
  const values = new Map([
    ["user:" + "a".repeat(64), { lastRequestAt: now - 24 * 60 * 60 * 1000 - 1 }],
    ["user:" + "b".repeat(64), { lastRequestAt: now - 60_000 }]
  ]);
  let alarmAt = null;
  const kv = {
    delete: key => values.delete(key),
    list: ({ prefix = "", startAfter = "", limit = 500 } = {}) => new Map(
      [...values.entries()]
        .filter(([key]) => key.startsWith(prefix) && key > startAfter)
        .sort(([a], [b]) => a.localeCompare(b))
        .slice(0, limit)
    )
  };
  const limiter = new AiUsageLimiter({
    storage: {
      kv,
      setAlarm: async value => { alarmAt = value; }
    }
  }, {});
  const oldNow = Date.now;
  Date.now = () => now;
  try {
    await limiter.alarm();
    assert.equal(values.size, 1);
    assert.equal(values.has("user:" + "b".repeat(64)), true);
    assert.equal(alarmAt, now + 24 * 60 * 60 * 1000);
  } finally {
    Date.now = oldNow;
  }
});
