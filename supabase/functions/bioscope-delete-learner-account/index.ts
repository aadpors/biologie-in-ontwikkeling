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

Deno.serve(async req => {
  const origin = req.headers.get("origin") || "";
  if (req.method === "OPTIONS") return json({ ok: true }, 200, origin);
  if (!isAllowedOrigin(origin)) return json({ error: "Deze website mag geen leerlingprofielen verwijderen." }, 403, origin);
  if (req.method !== "POST") return json({ error: "Gebruik POST." }, 405, origin);

  const authorization = req.headers.get("authorization") || "";
  if (!/^Bearer\s+\S+$/i.test(authorization)) return json({ error: "Je moet ingelogd zijn om je profiel te verwijderen." }, 401, origin);

  try {
    if (!ADMIN || !AUTH || !SECRET_API_KEY || !PUBLISHABLE_API_KEY || !SUPABASE_URL ||
        (HOSTED_EDGE_RUNTIME &&
          (!SECRET_API_KEY.startsWith("sb_secret_") || !PUBLISHABLE_API_KEY.startsWith("sb_publishable_")))) {
      return json({ error: "Profiel verwijderen is tijdelijk niet beschikbaar." }, 503, origin);
    }
    const accessToken = authorization.replace(/^Bearer\s+/i, "");
    const { data: { user }, error: userError } = await AUTH.auth.getUser(accessToken);
    if (userError || !user) return json({ error: "Je aanmelding is verlopen. Log opnieuw in." }, 401, origin);
    if (user.is_anonymous || user.app_metadata?.bioscope_account_type !== "learner" ||
        ["admin", "teacher"].includes(String(user.app_metadata?.role || ""))) {
      return json({ error: "Dit account is geen verwijderbaar leerlingprofiel." }, 403, origin);
    }

    const { data: profile, error: profileError } = await ADMIN
      .from("bioscope_learner_profiles")
      .select("user_id")
      .eq("user_id", user.id)
      .maybeSingle();
    if (profileError || !profile) return json({ error: "Er is geen leerlingprofiel aan deze aanmelding gekoppeld." }, 403, origin);

    const { error: deleteError } = await ADMIN.auth.admin.deleteUser(user.id);
    if (deleteError) return json({ error: "Het profiel kon niet worden verwijderd. Probeer het later opnieuw." }, 500, origin);
    return json({ deleted: true }, 200, origin);
  } catch {
    return json({ error: "Het verzoek kon niet worden verwerkt." }, 400, origin);
  }
});
