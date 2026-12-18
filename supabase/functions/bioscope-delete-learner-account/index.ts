import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2.49.1";

const SUPABASE_URL = Deno.env.get("SUPABASE_URL")!;
const SERVICE_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ANON_KEY = Deno.env.get("SUPABASE_ANON_KEY")!;
const ADMIN = createClient(SUPABASE_URL, SERVICE_KEY, { auth: { autoRefreshToken: false, persistSession: false } });
const ALLOWED_ORIGINS = new Set([
  "https://aadpors.github.io",
  "http://localhost:3000",
  "http://127.0.0.1:3000"
]);

function json(body: unknown, status = 200, origin = "") {
  const allowedOrigin = ALLOWED_ORIGINS.has(origin) ? origin : "null";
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
  if (!ALLOWED_ORIGINS.has(origin)) return json({ error: "Deze website mag geen leerlingprofielen verwijderen." }, 403, origin);
  if (req.method !== "POST") return json({ error: "Gebruik POST." }, 405, origin);

  const authorization = req.headers.get("authorization") || "";
  if (!/^Bearer\s+\S+$/i.test(authorization)) return json({ error: "Je moet ingelogd zijn om je profiel te verwijderen." }, 401, origin);

  try {
    const accessToken = authorization.replace(/^Bearer\s+/i, "");
    const userClient = createClient(SUPABASE_URL, ANON_KEY, {
      auth: { autoRefreshToken: false, persistSession: false }
    });
    const { data: { user }, error: userError } = await userClient.auth.getUser(accessToken);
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
