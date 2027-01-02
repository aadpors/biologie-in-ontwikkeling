import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "npm:@supabase/supabase-js@2.121.0";

const SUPABASE_URL = (Deno.env.get("SUPABASE_URL") || "").replace(/\/$/, "");
const HOSTED_EDGE_RUNTIME = Boolean(
  Deno.env.get("SB_REGION") || Deno.env.get("DENO_DEPLOYMENT_ID")
);
const TURNSTILE_SECRET = (Deno.env.get("CLOUDFLARE_TURNSTILE_SECRET_KEY") || "").trim();
const TURNSTILE_TEST_SECRET = "1x0000000000000000000000000000000AA";
const TURNSTILE_TEST_TOKEN = "XXXX.DUMMY.TOKEN.XXXX";
const LOCAL_TURNSTILE_TEST_MODE =
  !HOSTED_EDGE_RUNTIME &&
  Deno.env.get("BIOSCOPE_TURNSTILE_TEST_MODE") === "true" &&
  TURNSTILE_SECRET === TURNSTILE_TEST_SECRET;

function getDefaultApiKey(envName, prefix, localFallbackNames) {
  try {
    const namedKeys = JSON.parse(Deno.env.get(envName) || "{}");
    const defaultKey = typeof namedKeys?.default === "string" ? namedKeys.default.trim() : "";
    if (defaultKey.startsWith(prefix)) return defaultKey;
  } catch {
    // Older/local CLI environments may not expose named API-key dictionaries.
  }

  if (!HOSTED_EDGE_RUNTIME) {
    for (const name of localFallbackNames) {
      const fallback = (Deno.env.get(name) || "").trim();
      if (fallback) return fallback;
    }
  }
  return "";
}

const SECRET_API_KEY = getDefaultApiKey("SUPABASE_SECRET_KEYS", "sb_secret_", [
  "BIOSCOPE_AUTH_SECRET_KEY",
  "SUPABASE_SECRET_KEY",
  "SUPABASE_SERVICE_ROLE_KEY"
]);
const ADMIN = SUPABASE_URL && SECRET_API_KEY
  ? createClient(SUPABASE_URL, SECRET_API_KEY, { auth: { autoRefreshToken: false, persistSession: false } })
  : null;

const PRODUCTION_ORIGINS = new Set([
  "https://bioscope.edu.eu.org",
  "https://aadpors.github.io"
]);
const LOCAL_DEVELOPMENT_ORIGINS = new Set([
  "http://localhost:3000",
  "http://127.0.0.1:3000"
]);

function isAllowedOrigin(origin) {
  return PRODUCTION_ORIGINS.has(origin) ||
    (!HOSTED_EDGE_RUNTIME && LOCAL_DEVELOPMENT_ORIGINS.has(origin));
}

function json(body, status = 200, origin = "") {
  const allowedOrigin = isAllowedOrigin(origin) ? origin : "null";
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      "x-content-type-options": "nosniff",
      "referrer-policy": "no-referrer",
      "access-control-allow-origin": allowedOrigin,
      "access-control-allow-headers": "authorization, apikey, content-type, x-client-info",
      "access-control-allow-methods": "POST, OPTIONS",
      "vary": "Origin"
    }
  });
}

function isText(value, min, max) {
  return typeof value === "string" && value.trim().length >= min && value.trim().length <= max;
}

const MAX_REQUEST_BODY_BYTES = 8192;

function validateReport(body) {
  const categories = new Set(["content_error", "unclear_content", "technical_issue", "image_or_source", "other"]);
  const pageKeys = new Set(["home", "practice", "teacher", "shared_practice", "teacher_report", "conversation", "other"]);
  if (!body || typeof body !== "object" || Array.isArray(body)) return null;
  const allowedFields = new Set([
    "category", "description", "page_key", "page_path", "page_title",
    "report_origin", "question_id", "question_number", "exam_level",
    "exam_year", "exam_period", "context_label", "turnstileToken"
  ]);
  if (Object.keys(body).some(field => !allowedFields.has(field))) return null;
  if (!categories.has(body.category) || !pageKeys.has(body.page_key)) return null;
  if (!isText(body.description, 10, 3000)) return null;
  if (!isText(body.page_path, 1, 240) || !body.page_path.startsWith("/") ||
      body.page_path.includes("?") || body.page_path.includes("#") || body.page_path.includes("\\")) return null;
  if (!isText(body.page_title, 1, 180)) return null;
  if (!["page", "question"].includes(body.report_origin)) return null;

  const report = {
    category: body.category,
    description: body.description.trim(),
    page_key: body.page_key,
    page_path: body.page_path,
    page_title: body.page_title.trim(),
    report_origin: body.report_origin,
    question_id: null,
    question_number: null,
    exam_level: null,
    exam_year: null,
    exam_period: null,
    context_label: isText(body.context_label, 1, 240) ? body.context_label.trim() : null
  };

  if (body.report_origin === "question") {
    const match = typeof body.question_id === "string"
      ? body.question_id.match(/^(havo|vwo)-(20\d{2})-t([1-3])-q(\d{1,2})$/)
      : null;
    if (!match) return null;
    const questionNumber = Number(match[4]);
    if (questionNumber < 1 || questionNumber > 99 ||
        Number(body.question_number) !== questionNumber ||
        String(body.exam_level || "").toLowerCase() !== match[1] ||
        Number(body.exam_year) !== Number(match[2]) ||
        Number(body.exam_period) !== Number(match[3])) return null;
    report.question_id = body.question_id;
    report.question_number = questionNumber;
    report.exam_level = match[1];
    report.exam_year = Number(match[2]);
    report.exam_period = Number(match[3]);
  } else if (body.question_id || body.question_number || body.exam_level || body.exam_year || body.exam_period) {
    return null;
  }

  return report;
}

async function readJsonBody(req) {
  const reader = req.body?.getReader();
  if (!reader) return { body: null, tooLarge: false };

  const chunks = [];
  let totalBytes = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      totalBytes += value.byteLength;
      if (totalBytes > MAX_REQUEST_BODY_BYTES) {
        await reader.cancel();
        return { body: null, tooLarge: true };
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }

  const bytes = new Uint8Array(totalBytes);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  const source = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  return { body: JSON.parse(source), tooLarge: false };
}

async function hashIp(ip) {
  // Domain-separate the limiter key from the Supabase API credential. This avoids
  // using the API key itself directly as an HMAC key for application identifiers.
  const keyContext = "bioscope:problem-reports:ip-rate-limit:v1\\n";
  const keyMaterial = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(keyContext + SECRET_API_KEY)
  );
  const key = await crypto.subtle.importKey(
    "raw",
    keyMaterial,
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const signature = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(ip));
  return [...new Uint8Array(signature)].map(value => value.toString(16).padStart(2, "0")).join("");
}

async function hashToken(token) {
  const digest = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(token)
  );
  return [...new Uint8Array(digest)].map(value => value.toString(16).padStart(2, "0")).join("");
}

async function verifyTurnstile(token, expectedHostname) {
  if (!TURNSTILE_SECRET || !isText(token, 1, 2048)) return { ok: false, unavailable: !TURNSTILE_SECRET };
  let result;
  try {
    // Cloudflare's documented test secret only accepts its fixed dummy token.
    // In local CI, every synthetic token maps to that fixed upstream token while
    // retaining a unique application token hash for replay/concurrency tests.
    const siteVerifyToken = LOCAL_TURNSTILE_TEST_MODE ? TURNSTILE_TEST_TOKEN : token;
    const payload = new URLSearchParams({ secret: TURNSTILE_SECRET, response: siteVerifyToken });
    const response = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
      method: "POST",
      headers: { "content-type": "application/x-www-form-urlencoded" },
      body: payload,
      signal: AbortSignal.timeout(10000)
    });
    if (!response.ok) return { ok: false, unavailable: true };
    result = await response.json();
  } catch {
    return { ok: false, unavailable: true };
  }

  if (result?.success !== true) return { ok: false, unavailable: false };
  if (LOCAL_TURNSTILE_TEST_MODE) {
    // Cloudflare's documented test keys use one fixed dummy token and return
    // hostname=example.com without an action claim. Restrict the local-only
    // shortcut to that exact token so arbitrary strings never pass CI.
    const testPrefix = TURNSTILE_TEST_TOKEN + ".";
    const hasUniqueTestSuffix = token.startsWith(testPrefix) &&
      /^[A-Za-z0-9_-]{1,64}$/.test(token.slice(testPrefix.length));
    return {
      ok: result.hostname === "example.com" &&
        (token === TURNSTILE_TEST_TOKEN || hasUniqueTestSuffix)
    };
  }
  return {
    ok: result.hostname === expectedHostname && result.action === "problem_report"
  };
}

Deno.serve(async req => {
  const origin = req.headers.get("origin") || "";
  if (req.method === "OPTIONS") {
    if (!isAllowedOrigin(origin)) return json({ error: "Origin niet toegestaan." }, 403, origin);
    return json({ ok: true }, 200, origin);
  }
  if (!isAllowedOrigin(origin)) return json({ error: "Origin niet toegestaan." }, 403, origin);
  if (req.method !== "POST") return json({ error: "Gebruik POST." }, 405, origin);
  const requestContentType = (req.headers.get("content-type") || "").split(";")[0].trim().toLowerCase();
  if (requestContentType !== "application/json") {
    return json({ error: "Verstuur de melding als JSON." }, 415, origin);
  }

  if (!ADMIN || !SUPABASE_URL || !SECRET_API_KEY ||
      (HOSTED_EDGE_RUNTIME && !SECRET_API_KEY.startsWith("sb_secret_"))) {
    return json({ error: "De meldservice is tijdelijk niet beschikbaar." }, 503, origin);
  }
  if (!TURNSTILE_SECRET || (HOSTED_EDGE_RUNTIME && TURNSTILE_SECRET === TURNSTILE_TEST_SECRET)) {
    return json({ error: "De botcontrole is tijdelijk niet beschikbaar." }, 503, origin);
  }

  try {
    const contentLengthHeader = req.headers.get("content-length");
    if (contentLengthHeader !== null && Number(contentLengthHeader) > MAX_REQUEST_BODY_BYTES) {
      return json({ error: "De melding is te groot." }, 413, origin);
    }
    const parsedBody = await readJsonBody(req);
    if (parsedBody.tooLarge) return json({ error: "De melding is te groot." }, 413, origin);
    const body = parsedBody.body;
    const report = validateReport(body);
    if (!report) return json({ error: "De melding bevat ongeldige of onvolledige gegevens." }, 400, origin);

    // Existing BioScope Edge Functions use CF-Connecting-IP. Do not trust
    // caller-supplied X-Forwarded-For values.
    const ip = (req.headers.get("cf-connecting-ip") || "").trim();
    if (!ip || ip.length > 64 || /[,\s]/.test(ip)) {
      return json({ error: "De meldservice kan de verbinding niet veilig controleren." }, 503, origin);
    }

    const ipHash = await hashIp(ip);
    // Reserve a network-wide attempt before calling Cloudflare. This prevents
    // invalid-token floods from turning Siteverify into an unthrottled outbound
    // dependency. Failed Turnstile checks count as attempts by design.
    const { data: rateLimitResult, error: rateLimitError } = await ADMIN.rpc("reserve_bioscope_problem_report_slot", {
      p_ip_hash: ipHash
    });
    if (rateLimitError) {
      console.error("BioScope problem-report rate limiter unavailable");
      return json({ error: "De meldservice is tijdelijk niet beschikbaar." }, 503, origin);
    }
    if (rateLimitResult === "rate_limited") {
      return json({ error: "Er zijn vanaf deze verbinding te veel meldingen verstuurd. Probeer het later opnieuw." }, 429, origin);
    }
    if (rateLimitResult !== "accepted") {
      console.error("BioScope problem-report rate limiter returned an unexpected result");
      return json({ error: "De meldservice is tijdelijk niet beschikbaar." }, 503, origin);
    }

    const expectedHostname = new URL(origin).hostname.toLowerCase();
    const verification = await verifyTurnstile(body.turnstileToken, expectedHostname);
    if (!verification.ok) {
      return json({
        error: verification.unavailable
          ? "De botcontrole is tijdelijk niet bereikbaar. Probeer het later opnieuw."
          : "De botcontrole is niet geslaagd. Voer de controle opnieuw uit."
      }, verification.unavailable ? 503 : 403, origin);
    }

    const tokenHash = await hashToken(body.turnstileToken);
    const { data: claimResult, error: claimError } = await ADMIN.rpc("claim_bioscope_problem_report_token", {
      p_token_hash: tokenHash
    });
    if (claimError) {
      console.error("BioScope problem-report token claim unavailable");
      return json({ error: "De meldservice is tijdelijk niet beschikbaar." }, 503, origin);
    }
    if (claimResult === "duplicate_token") {
      return json({ error: "Deze botcontrole is al gebruikt. Voer de controle opnieuw uit." }, 409, origin);
    }
    if (claimResult !== "claimed") {
      console.error("BioScope problem-report token claim returned an unexpected result");
      return json({ error: "De meldservice is tijdelijk niet beschikbaar." }, 503, origin);
    }

    const { error: insertError } = await ADMIN
      .from("bioscope_problem_reports")
      .insert(report);
    if (insertError) {
      console.error("BioScope problem-report insert failed");
      return json({ error: "De melding kon niet worden opgeslagen. Probeer het later opnieuw." }, 500, origin);
    }
    return json({ ok: true }, 200, origin);
  } catch {
    return json({ error: "De melding kon niet worden verwerkt." }, 400, origin);
  }
});
