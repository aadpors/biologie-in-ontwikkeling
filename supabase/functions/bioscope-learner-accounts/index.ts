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
const ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ";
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
      "access-control-allow-origin": allowedOrigin,
      "access-control-allow-headers": "authorization, apikey, content-type, x-client-info",
      "access-control-allow-methods": "POST, OPTIONS",
      "vary": "Origin"
    }
  });
}
function isWeakPin(pin: string) {
  if (/^(\d)\1+$/.test(pin) || /^(\d{1,4})\1+$/.test(pin)) return true;
  if ("0123456789".includes(pin) || "9876543210".includes(pin)) return true;
  const digits = [...pin].map(Number);
  if (digits.every((digit, index) => digit === (digits[0] + index) % 10)) return true;
  if (digits.every((digit, index) => digit === (digits[0] - index + 10) % 10)) return true;
  if ([1, 2, 3].some(step => digits.every((digit, index) => index === 0 || digit === (digits[index - 1] + step) % 10))) return true;
  return false;
}
function makeCode() {
  const bytes = new Uint8Array(10);
  crypto.getRandomValues(bytes);
  return [...bytes].map(value => ALPHABET[value % ALPHABET.length]).join("");
}
async function hashIp(ip: string) {
  const key = await crypto.subtle.importKey(
    "raw", new TextEncoder().encode(SECRET_API_KEY), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]
  );
  const signature = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(ip));
  return [...new Uint8Array(signature)].map(value => value.toString(16).padStart(2, "0")).join("");
}
Deno.serve(async req => {
  const origin = req.headers.get("origin") || "";
  if (req.method === "OPTIONS") return json({ ok: true }, 200, origin);
  if (!isAllowedOrigin(origin)) return json({ error: "Deze website mag geen leerlingaccount aanmaken." }, 403, origin);
  if (req.method !== "POST") return json({ error: "Gebruik POST." }, 405, origin);
  if (!ADMIN || !SECRET_API_KEY || !SUPABASE_URL ||
      (HOSTED_EDGE_RUNTIME && !SECRET_API_KEY.startsWith("sb_secret_"))) {
    return json({ error: "Account aanmaken is tijdelijk niet beschikbaar." }, 503, origin);
  }

  try {
    const body = await readJsonBody(req);
    const pin = typeof body.pin === "string" ? body.pin : "";
    if (!/^\d{8,12}$/.test(pin) || isWeakPin(pin)) {
      return json({ error: "Kies een pincode van 8 tot 12 cijfers. Gebruik geen herhaling of eenvoudige telreeks." }, 400, origin);
    }

    // Cloudflare-provided client IP. Do not trust the first X-Forwarded-For value: callers may spoof it.
    const ip = (req.headers.get("cf-connecting-ip") || "").trim();
    if (!ip) return json({ error: "Account aanmaken is tijdelijk niet beschikbaar." }, 503, origin);
    const ipHash = await hashIp(ip);
    const { data: allowed, error: limitError } = await ADMIN.rpc("consume_bioscope_learner_signup_slot", { p_ip_hash: ipHash });
    if (limitError || allowed !== true) return json({ error: "Er zijn vanaf deze verbinding te veel profielen aangemaakt. Probeer het later opnieuw." }, 429, origin);

    let code = "";
    let createdUser: { id: string } | null = null;
    for (let attempt = 0; attempt < 4; attempt++) {
      code = makeCode();
      const email = code.toLowerCase() + "@learners.bioscope.invalid";
      const { data, error } = await ADMIN.auth.admin.createUser({
        email,
        password: pin,
        email_confirm: true,
        app_metadata: { bioscope_account_type: "learner" }
      });
      if (!error && data.user) {
        createdUser = { id: data.user.id };
        break;
      }
      const duplicateEmail = error?.code === "email_exists" || /user already registered|email already exists/i.test(String(error?.message || ""));
      if (!duplicateEmail) {
        return json({ error: "Het leerlingprofiel kon niet worden aangemaakt. Probeer het opnieuw." }, 500, origin);
      }
    }
    if (!createdUser) return json({ error: "Er kon geen unieke leerlingcode worden gemaakt. Probeer het opnieuw." }, 503, origin);

    const { error: profileError } = await ADMIN.from("bioscope_learner_profiles").insert({ user_id: createdUser.id });
    if (profileError) {
      // Roll back the Auth user if profile creation failed. Never silently report
      // an ordinary provisioning failure when cleanup itself also failed.
      const { error: cleanupError } = await ADMIN.auth.admin.deleteUser(createdUser.id);
      if (cleanupError) {
        console.error("Learner provisioning rollback failed", {
          userId: createdUser.id,
          profileError: profileError.message,
          cleanupError: cleanupError.message
        });
        return json({ error: "Het profiel kon niet worden opgeslagen en de tijdelijke account kon niet automatisch worden opgeruimd. Probeer het later opnieuw." }, 500, origin);
      }
      return json({ error: "Het leerlingprofiel kon niet veilig worden opgeslagen." }, 500, origin);
    }
    return json({ learner_code: code }, 201, origin);
  } catch (error) {
    if (error instanceof RequestBodyError) {
      return json({ error: error.message }, error.status, origin);
    }
    return json({ error: "Het verzoek kon niet worden verwerkt." }, 400, origin);
  }
});
