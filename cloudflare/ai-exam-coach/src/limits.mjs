export const DEFAULT_LIMITS = Object.freeze({
  minimumIntervalMs: 10_000,
  maximumPerSession: 20,
  maximumPerDay: 30,
  maximumPerQuestionPerDay: 5,
  maximumGlobalPerMinute: 240,
  dailyEstimatedNeuronBudget: 9_000
});

const utcDayKey = nowMs => new Date(nowMs).toISOString().slice(0, 10);
const minuteKey = nowMs => Math.floor(nowMs / 60_000);

function secondsUntilNextUtcDay(nowMs) {
  const now = new Date(nowMs);
  const next = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1);
  return Math.max(1, Math.ceil((next - nowMs) / 1000));
}

export function estimateNeuronReservation({
  promptCharacters = 0,
  bundleCharacters = 0,
  studentCharacters = 0,
  historyCharacters = 0,
  hasImage = true,
  imageCount = hasImage ? 1 : 0,
  imageTokensPerImage = 8_000,
  maximumOutputTokens = 300
} = {}) {
  const textCharacters = promptCharacters + bundleCharacters + studentCharacters + historyCharacters;
  // Conservative approximation: three characters per text token plus a per-image vision reserve.
  // Cloudflare enforces its own account-level neuron limit as the final safety boundary.
  const estimatedInputTokens = Math.ceil(textCharacters / 3) + Math.max(0, Math.ceil(imageCount)) * imageTokensPerImage;
  const inputNeurons = estimatedInputTokens * 9_091 / 1_000_000;
  const outputNeurons = maximumOutputTokens * 27_273 / 1_000_000;
  return Math.max(1, Math.ceil(inputNeurons + outputNeurons));
}

export function reserveAiUsage(globalState, userState, request, nowMs, limits = DEFAULT_LIMITS) {
  const day = utcDayKey(nowMs);
  const minute = minuteKey(nowMs);
  const global = {
    dayKey: globalState?.dayKey === day ? globalState.dayKey : day,
    estimatedNeurons: globalState?.dayKey === day ? Number(globalState.estimatedNeurons || 0) : 0,
    minuteKey: globalState?.minuteKey === minute ? globalState.minuteKey : minute,
    minuteRequests: globalState?.minuteKey === minute ? Number(globalState.minuteRequests || 0) : 0
  };

  let user = userState || {
    dayKey: day,
    lastRequestAt: 0,
    sessionId: request.sessionId,
    sessionStartedAt: nowMs,
    sessionRequests: 0,
    dailyRequests: 0,
    questionCounts: {}
  };

  if (user.dayKey !== day) {
    user = { ...user, dayKey: day, questionCounts: {}, dailyRequests: 0, sessionRequests: 0, sessionId: request.sessionId, sessionStartedAt: nowMs };
  }

  if (user.sessionId !== request.sessionId || nowMs - Number(user.sessionStartedAt || 0) > 12 * 60 * 60 * 1000) {
    user = {
      ...user,
      sessionId: request.sessionId,
      sessionStartedAt: nowMs,
      sessionRequests: 0
    };
  }

  const questionCount = Number(user.questionCounts?.[request.questionId] || 0);
  const estimatedNeurons = Math.max(1, Math.ceil(Number(request.estimatedNeurons || 1)));

  if (user.lastRequestAt && nowMs - Number(user.lastRequestAt || 0) < limits.minimumIntervalMs) {
    return {
      allowed: false,
      reason: "minimum_interval",
      retryAfterSeconds: Math.max(1, Math.ceil((limits.minimumIntervalMs - (nowMs - Number(user.lastRequestAt || 0))) / 1000)),
      globalState: global,
      userState: user
    };
  }

  if (Number(user.dailyRequests || 0) >= limits.maximumPerDay) {
    return { allowed: false, reason: "daily_user_limit", retryAfterSeconds: secondsUntilNextUtcDay(nowMs), globalState: global, userState: user };
  }

  if (Number(user.sessionRequests || 0) >= limits.maximumPerSession) {
    return { allowed: false, reason: "session_limit", retryAfterSeconds: 0, globalState: global, userState: user };
  }

  if (questionCount >= limits.maximumPerQuestionPerDay) {
    return { allowed: false, reason: "question_limit", retryAfterSeconds: secondsUntilNextUtcDay(nowMs), globalState: global, userState: user };
  }

  if (global.minuteRequests >= limits.maximumGlobalPerMinute) {
    return {
      allowed: false,
      reason: "global_minute_limit",
      retryAfterSeconds: Math.max(1, 60 - Math.floor((nowMs % 60_000) / 1000)),
      globalState: global,
      userState: user
    };
  }

  if (global.estimatedNeurons + estimatedNeurons > limits.dailyEstimatedNeuronBudget) {
    return {
      allowed: false,
      reason: "daily_budget",
      retryAfterSeconds: secondsUntilNextUtcDay(nowMs),
      globalState: global,
      userState: user
    };
  }

  global.minuteRequests += 1;
  global.estimatedNeurons += estimatedNeurons;
  user = {
    ...user,
    lastRequestAt: nowMs,
    sessionRequests: Number(user.sessionRequests || 0) + 1,
    dailyRequests: Number(user.dailyRequests || 0) + 1,
    questionCounts: { ...(user.questionCounts || {}), [request.questionId]: questionCount + 1 }
  };

  return {
    allowed: true,
    reason: "reserved",
    retryAfterSeconds: 0,
    estimatedNeurons,
    globalState: global,
    userState: user
  };
}

export class AiUsageLimiter {
  constructor(ctx, env) {
    this.ctx = ctx;
    this.env = env;
  }

  async schedulePrivacyCleanup() {
    const alarm = await this.ctx.storage.getAlarm();
    if (alarm === null) {
      await this.ctx.storage.setAlarm(Date.now() + 24 * 60 * 60 * 1000);
    }
  }

  async alarm() {
    const cutoff = Date.now() - 24 * 60 * 60 * 1000;
    let retained = false;
    let startAfter;
    for (;;) {
      const options = { prefix: "user:", limit: 500 };
      if (startAfter) options.startAfter = startAfter;
      const entries = [...this.ctx.storage.kv.list(options)];
      if (!entries.length) break;
      for (const [key, state] of entries) {
        if (!state || Number(state.lastRequestAt || 0) < cutoff) {
          this.ctx.storage.kv.delete(key);
        } else {
          retained = true;
        }
      }
      startAfter = entries[entries.length - 1][0];
      if (entries.length < 500) break;
    }
    if (retained) {
      await this.ctx.storage.setAlarm(Date.now() + 24 * 60 * 60 * 1000);
    }
  }

  async fetch(request) {
    if (request.method !== "POST") {
      return Response.json({ error: "method_not_allowed" }, { status: 405 });
    }

    let body;
    try {
      body = await request.json();
    } catch {
      return Response.json({ error: "invalid_json" }, { status: 400 });
    }

    if (
      typeof body.userHash !== "string" ||
      !/^[a-f0-9]{64}$/.test(body.userHash) ||
      typeof body.sessionId !== "string" ||
      !/^[a-f0-9-]{36}$/.test(body.sessionId) ||
      typeof body.questionId !== "string" ||
      !/^(havo|vwo)-20[0-9]{2}-t[0-9]{1,2}-q[0-9]{1,2}$/.test(body.questionId) ||
      !Number.isFinite(body.estimatedNeurons)
    ) {
      return Response.json({ error: "invalid_limit_request" }, { status: 400 });
    }

    const configuredBudget = Number(this.env.DAILY_ESTIMATED_NEURON_BUDGET || DEFAULT_LIMITS.dailyEstimatedNeuronBudget);
    const limits = {
      ...DEFAULT_LIMITS,
      dailyEstimatedNeuronBudget: Number.isFinite(configuredBudget) && configuredBudget > 0
        ? Math.min(DEFAULT_LIMITS.dailyEstimatedNeuronBudget, Math.floor(configuredBudget))
        : DEFAULT_LIMITS.dailyEstimatedNeuronBudget
    };

    // SQLite-backed Durable Objects can make this compound read/modify/write atomic
    // with synchronous KV operations inside transactionSync.
    const result = this.ctx.storage.transactionSync(() => {
      const globalState = this.ctx.storage.kv.get("global") || {};
      const userKey = "user:" + body.userHash;
      const userState = this.ctx.storage.kv.get(userKey) || null;
      const reserved = reserveAiUsage(globalState, userState, body, Date.now(), limits);
      if (reserved.allowed) {
        this.ctx.storage.kv.put("global", reserved.globalState);
        this.ctx.storage.kv.put(userKey, reserved.userState);
      }
      return reserved;
    });

    await this.schedulePrivacyCleanup();

    return Response.json({
      allowed: result.allowed,
      reason: result.reason,
      retryAfterSeconds: result.retryAfterSeconds,
      estimatedNeurons: result.estimatedNeurons || 0
    }, { status: result.allowed ? 200 : 429 });
  }
}
