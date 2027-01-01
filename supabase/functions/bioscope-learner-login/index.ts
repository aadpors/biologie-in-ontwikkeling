import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "npm:@supabase/supabase-js@2.121.0";

const SUPABASE_URL = (Deno.env.get("SUPABASE_URL") || "").replace(/\/$/, "");
const HOSTED_EDGE_RUNTIME = Boolean(
  Deno.env.get("SB_REGION") || Deno.env.get("DENO_DEPLOYMENT_ID")
);

function getDefaultApiKey(envName: string, prefix: string, localFallbackNames: string[]) {
  try {
    const namedKeys = JSON.parse(Deno.env.get(envName) || "{}");
    const defaultKey = typeof namedKeys?.default === "string" ? namedKeys.default.trim() : "";
    if (defaultKey.startsWith(prefix)) return defaultKey;
  } catch {
    // Older/local CLI environments may not expose named API-key dictionaries.
  }

  // Legacy credentials remain a local-only compatibility fallback.
  // Hosted Edge Functions must use the platform-injected sb_ API keys.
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
const PUBLISHABLE_API_KEY = getDefaultApiKey("SUPABASE_PUBLISHABLE_KEYS", "sb_publishable_", [
  "SUPABASE_ANON_KEY"
]);
const ADMIN = SUPABASE_URL && SECRET_API_KEY
  ? createClient(SUPABASE_URL, SECRET_API_KEY, { auth: { autoRefreshToken: false, persistSession: false } })
  : null;
const AUTH = SUPABASE_URL && PUBLISHABLE_API_KEY
  ? createClient(SUPABASE_URL, PUBLISHABLE_API_KEY, { auth: { autoRefreshToken: false, persistSession: false } })
  : null;
const MAX_REQUEST_BODY_BYTES = 8 * 1024;

class RequestBodyError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function readJsonBody(req: Request) {
  const contentType = req.headers.get("content-type") || "";
  if (!/^application\/json(?:\s*;\s*charset=utf-8)?$/i.test(contentType)) {
    throw new RequestBodyError(415, "Verstuur de aanmeldgegevens als JSON.");
  }
  if (!req.body) throw new RequestBodyError(400, "JSON-invoer ontbreekt.");

  const reader = req.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > MAX_REQUEST_BODY_BYTES) {
        await reader.cancel();
        throw new RequestBodyError(413, "De aanvraag is groter dan 8 KiB.");
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  if (total === 0) throw new RequestBodyError(400, "JSON-invoer ontbreekt.");

  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  try {
    const body = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
    if (!body || typeof body !== "object" || Array.isArray(body)) {
      throw new RequestBodyError(400, "Ongeldige JSON-invoer.");
    }
    return body as Record<string, unknown>;
  } catch (error) {
    if (error instanceof RequestBodyError) throw error;
    throw new RequestBodyError(400, "Ongeldige JSON-invoer.");
  }
}

const PRODUCTION_ORIGINS = new Set([
  "https://bioscope.edu.eu.org",
  "https://aadpors.github.io"
]);
const LOCAL_DEVELOPMENT_ORIGINS = new Set([
  "http://localhost:3000",
  "http://127.0.0.1:3000"
]);
function isAllowedOrigin(origin: string) {
  return PRODUCTION_ORIGINS.has(origin) ||
    (!HOSTED_EDGE_RUNTIME && LOCAL_DEVELOPMENT_ORIGINS.has(origin));
}

function json(body: unknown, status = 200, origin = "") {
  const allowedOrigin = isAllowedOrigin(origin) ? origin : "null";
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "content-type": "application/json",
      "cache-control": "no-store",
      "access-control-allow-origin": allowedOrigin,
      "access-control-allow-headers": "authorization, apikey, content-type, x-client-info",
      "access-control-allow-methods": "POST, OPTIONS",
      "vary": "Origin"
    }
  });
}

async function hashLoginKey(ip: string, code: string) {
  const key = await crypto.subtle.importKey(
    "raw", new TextEncoder().encode(SECRET_API_KEY), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]
  );
  const value = new TextEncoder().encode(ip + "\n" + code);
  const signature = await crypto.subtle.sign("HMAC", key, value);
  return [...new Uint8Array(signature)].map(value => value.toString(16).padStart(2, "0")).join("");
}

Deno.serve(async req => {
  const origin = req.headers.get("origin") || "";
  if (req.method === "OPTIONS") return json({ ok: true }, 200, origin);
  if (!isAllowedOrigin(origin)) return json({ error: "Deze website mag niet inloggen op leerlingprofielen." }, 403, origin);
  if (req.method !== "POST") return json({ error: "Gebruik POST." }, 405, origin);
  if (!ADMIN || !AUTH || !SECRET_API_KEY || !PUBLISHABLE_API_KEY || !SUPABASE_URL ||
      (HOSTED_EDGE_RUNTIME &&
        (!SECRET_API_KEY.startsWith("sb_secret_") || !PUBLISHABLE_API_KEY.startsWith("sb_publishable_")))) {
    return json({ error: "Inloggen is tijdelijk niet beschikbaar." }, 503, origin);
  }

  try {
    const body = await readJsonBody(req);
    const code = typeof body?.code === "string" ? body.code.trim().toUpperCase().replace(/\s/g, "") : "";
    const pin = typeof body?.pin === "string" ? body.pin : "";
    if (!/^[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{10}$/.test(code) || !/^\d{8,12}$/.test(pin)) {
      return json({ error: "Leerlingcode of pincode is niet juist." }, 401, origin);
    }

    // Use the platform-provided client IP, matching the existing signup limiter.
    // Never trust a caller-supplied X-Forwarded-For value.
    const ip = (req.headers.get("cf-connecting-ip") || "").trim();
    if (!ip) return json({ error: "Inloggen is tijdelijk niet beschikbaar." }, 503, origin);

    // Supabase Auth otherwise sees the Edge Function's egress IP for password
    // login. Hosted deployments use the secret API key plus Sb-Forwarded-For.
    // The dashboard's IP Address Forwarding setting must also be enabled.
    const loginHash = await hashLoginKey(ip, code);
    const { data: allowed, error: limitError } = await ADMIN.rpc("consume_bioscope_learner_login_slot", {
      p_login_hash: loginHash
    });
    if (limitError) return json({ error: "Inloggen is tijdelijk niet beschikbaar." }, 503, origin);
    if (allowed !== true) {
      return json({ error: "Te veel onjuiste aanmeldpogingen. Probeer het over 15 minuten opnieuw." }, 429, origin);
    }

    const authResponse = await fetch(SUPABASE_URL + "/auth/v1/token?grant_type=password", {
      method: "POST",
      headers: SECRET_API_KEY.startsWith("sb_secret_")
        ? {
            apikey: SECRET_API_KEY,
            "Sb-Forwarded-For": ip,
            "content-type": "application/json"
          }
        : {
            // Legacy-key compatibility is allowed only in local CLI runs.
            apikey: PUBLISHABLE_API_KEY,
            Authorization: "Bearer " + PUBLISHABLE_API_KEY,
            "content-type": "application/json"
          },
      body: JSON.stringify({
        email: code.toLowerCase() + "@learners.bioscope.invalid",
        password: pin
      })
    });
    const authData = await authResponse.json().catch(() => null);
    if (!authResponse.ok || !authData?.access_token || !authData?.refresh_token) {
      const rateLimited = authResponse.status === 429;
      const temporarilyUnavailable = rateLimited || authResponse.status >= 500;
      const message = rateLimited
        ? "Inloggen is tijdelijk beperkt. Probeer het later opnieuw."
        : authResponse.status >= 500
          ? "Inloggen is tijdelijk niet beschikbaar."
          : "Leerlingcode of pincode is niet juist.";
      return json({ error: message }, temporarilyUnavailable ? 503 : 401, origin);
    }

    // Never return a token solely because Auth accepted the password.
    // The server also requires a real, provisioned learner profile and learner role.
    const { data: { user }, error: userError } = await AUTH.auth.getUser(authData.access_token);
    if (userError || !user || user.is_anonymous ||
        user.app_metadata?.bioscope_account_type !== "learner" ||
        ["admin", "teacher"].includes(String(user.app_metadata?.role || ""))) {
      return json({ error: "Leerlingcode of pincode is niet juist." }, 401, origin);
    }

    const { data: profile, error: profileError } = await ADMIN
      .from("bioscope_learner_profiles")
      .select("user_id")
      .eq("user_id", user.id)
      .maybeSingle();
    if (profileError) return json({ error: "Inloggen is tijdelijk niet beschikbaar." }, 503, origin);
    if (!profile) return json({ error: "Leerlingcode of pincode is niet juist." }, 401, origin);

    const { error: clearError } = await ADMIN.rpc("clear_bioscope_learner_login_slots", {
      p_login_hash: loginHash
    });
    if (clearError) console.error("Could not clear learner login attempt bucket after successful sign-in.");

    // Return only the session fields needed by supabase.auth.setSession.
    return json({
      access_token: authData.access_token,
      refresh_token: authData.refresh_token
    }, 200, origin);
  } catch (error) {
    if (error instanceof RequestBodyError) {
      return json({ error: error.message }, error.status, origin);
    }
    return json({ error: "Inloggen is tijdelijk niet beschikbaar." }, 503, origin);
  }
});
