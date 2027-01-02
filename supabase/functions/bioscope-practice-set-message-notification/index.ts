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
  if (!HOSTED_EDGE_RUNTIME) {
    for (const name of localFallbackNames) {
      const fallback = (Deno.env.get(name) || "").trim();
      if (fallback) return fallback;
    }
  }
  return "";
}

const SECRET_API_KEY = getDefaultApiKey("SUPABASE_SECRET_KEYS", "sb_secret_", [
  "BIOSCOPE_AUTH_SECRET_KEY", "SUPABASE_SECRET_KEY", "SUPABASE_SERVICE_ROLE_KEY"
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
function escapeHtml(value: string) {
  return value.replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[char] || char));
}
const MAX_REQUEST_BODY_BYTES = 8192;

async function readJsonBody(req: Request) {
  const contentLength = req.headers.get("content-length");
  if (contentLength !== null && Number(contentLength) > MAX_REQUEST_BODY_BYTES) {
    throw new Error("request_too_large");
  }
  const reader = req.body?.getReader();
  if (!reader) throw new Error("missing_request_body");
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > MAX_REQUEST_BODY_BYTES) {
        await reader.cancel();
        throw new Error("request_too_large");
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
}

function questionLabel(id: string) {
  const match = /^(havo|vwo)-(\d{4})-t(\d)-q(\d+)$/i.exec(id);
  return match ? "Vraag " + Number(match[4]) + " · " + match[1].toUpperCase() + " " + match[2] + " · tijdvak " + match[3] : id;
}

Deno.serve(async req => {
  const origin = req.headers.get("origin") || "";
  if (req.method === "OPTIONS") return json({ ok: true }, 200, origin);
  if (!isAllowedOrigin(origin)) return json({ error: "Deze website mag geen notificaties versturen." }, 403, origin);
  if (req.method !== "POST") return json({ error: "Gebruik POST." }, 405, origin);
  const requestContentType = (req.headers.get("content-type") || "").split(";")[0].trim().toLowerCase();
  if (requestContentType !== "application/json") {
    return json({ error: "Verstuur de notificatiegegevens als JSON." }, 415, origin);
  }
  if (!ADMIN || !AUTH || !SECRET_API_KEY || !PUBLISHABLE_API_KEY ||
      (HOSTED_EDGE_RUNTIME && !SECRET_API_KEY.startsWith("sb_secret_"))) {
    return json({ error: "De notificatieservice is tijdelijk niet beschikbaar." }, 503, origin);
  }

  const authorization = req.headers.get("authorization") || "";
  const tokenMatch = /^Bearer\s+(.+)$/i.exec(authorization);
  if (!tokenMatch) return json({ error: "Een actieve leerlingaanmelding is vereist." }, 401, origin);

  try {
    const { data: { user }, error: userError } = await AUTH.auth.getUser(tokenMatch[1]);
    if (userError || !user || user.is_anonymous ||
        user.app_metadata?.bioscope_account_type !== "learner" ||
        ["admin", "teacher"].includes(String(user.app_metadata?.role || ""))) {
      return json({ error: "Alleen een aangemelde leerling kan een docentnotificatie versturen." }, 403, origin);
    }

    const body = await readJsonBody(req);
    if (!body || typeof body !== "object" || Array.isArray(body)) {
      return json({ error: "De notificatie bevat ongeldige gegevens." }, 400, origin);
    }
    const conversationId = typeof body.conversation_id === "string" ? body.conversation_id : "";
    const messageId = typeof body.message_id === "string" ? body.message_id : "";
    if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(conversationId) ||
        !/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(messageId)) {
      return json({ error: "De gespreksverwijzing is ongeldig." }, 400, origin);
    }

    const notification = await ADMIN.rpc("get_practice_set_message_notification", {
      p_conversation_id: conversationId,
      p_message_id: messageId,
      p_learner_id: user.id
    });
    if (notification.error) {
      console.error("BioScope notification message lookup failed.");
      return json({ error: "De bijbehorende leerlingvraag kon niet worden gecontroleerd." }, 503, origin);
    }
    if (!notification.data) {
      return json({ error: "Voor dit bericht is al een notificatie verwerkt of het bericht komt niet in aanmerking." }, 409, origin);
    }

    const mailjetApiKey = (Deno.env.get("MAILJET_API_KEY") || "").trim();
    const mailjetSecretKey = (Deno.env.get("MAILJET_SECRET_KEY") || "").trim();
    const fromEmail = (Deno.env.get("MAILJET_FROM_EMAIL") || "").trim();
    const fromName = (Deno.env.get("MAILJET_FROM_NAME") || "BioScope").trim();
    const siteUrl = (Deno.env.get("BIOSCOPE_SITE_URL") || "https://aadpors.github.io/biologie-in-ontwikkeling/").trim();
    if (!mailjetApiKey || !mailjetSecretKey || !fromEmail || !notification.teacher_email) {
      return json({ error: "De e-mailnotificatie is nog niet volledig geconfigureerd." }, 503, origin);
    }

    const threadUrl = new URL(
      "oefenset-gesprek.html?conversation=" + encodeURIComponent(conversationId) + "&set=" + encodeURIComponent(String(notification.practice_set_id || "")),
      siteUrl.endsWith("/") ? siteUrl : siteUrl + "/"
    ).toString();
    const learnerCode = String(notification.learner_code || "leerling");
    const setTitle = String(notification.set_title || "Oefenset");
    const label = questionLabel(String(notification.question_id || ""));
    const messageBody = String(notification.message_body || "");
    const html = `<div style="font-family:Arial,sans-serif;line-height:1.55;color:#182820;max-width:640px">
      <h2 style="color:#123b32">Nieuwe leerlingvraag in BioScope</h2>
      <p>Leerling <strong>${escapeHtml(learnerCode)}</strong> heeft een bericht geplaatst in een gesprek over een examenvraag.</p>
      <p><strong>Oefenset:</strong> ${escapeHtml(setTitle)}<br><strong>Examenvraag:</strong> ${escapeHtml(label)}</p>
      <blockquote style="margin:18px 0;padding:12px 16px;background:#f5f7f3;border-left:3px solid #b8dc69;white-space:pre-wrap">${escapeHtml(messageBody)}</blockquote>
      <p><a href="${escapeHtml(threadUrl)}" style="display:inline-block;padding:10px 15px;background:#123b32;color:#fff;text-decoration:none;border-radius:6px">Open gesprek in BioScope</a></p>
    </div>`;
    const plain = [
      "Nieuwe leerlingvraag in BioScope",
      "Leerling: " + learnerCode,
      "Oefenset: " + setTitle,
      "Examenvraag: " + label,
      "",
      messageBody,
      "",
      "Open het gesprek: " + threadUrl
    ].join("\n");

    const mailResponse = await fetch("https://api.mailjet.com/v3.1/send", {
      method: "POST",
      headers: {
        "authorization": "Basic " + btoa(mailjetApiKey + ":" + mailjetSecretKey),
        "content-type": "application/json"
      },
      body: JSON.stringify({
        Messages: [{
          From: { Email: fromEmail, Name: fromName },
          To: [{ Email: notification.teacher_email, Name: notification.teacher_name || "Docent" }],
          Subject: "Nieuwe leerlingvraag · " + setTitle + " · " + label,
          TextPart: plain,
          HTMLPart: html,
          CustomID: "bioscope-practice-set-" + conversationId + "-" + messageId
        }]
      }),
      signal: AbortSignal.timeout(10000)
    });
    if (!mailResponse.ok) {
      // Do not log provider response bodies: they can contain recipient or message metadata.
      console.error("BioScope teacher notification provider returned a non-success status:", mailResponse.status);
      return json({ error: "Het bericht is opgeslagen, maar de e-mail aan de docent kon niet worden verstuurd." }, 502, origin);
    }

    const marked = await ADMIN.rpc("mark_practice_set_message_notification_sent", {
      p_conversation_id: conversationId,
      p_message_id: messageId,
      p_learner_id: user.id
    });
    if (marked.error || marked.data !== true) {
      // The email was delivered; do not make the browser retry the send operation.
      console.error("BioScope teacher notification delivery marker could not be confirmed.");
    }
    return json({ sent: true }, 200, origin);
  } catch (error) {
    // Keep exception details and request data out of platform logs.
    if (error instanceof Error && error.message === "request_too_large") {
      return json({ error: "De notificatie is te groot." }, 413, origin);
    }
    if (error instanceof SyntaxError) {
      return json({ error: "De notificatie bevat ongeldige JSON." }, 400, origin);
    }
    console.error("BioScope teacher notification could not be completed.");
    return json({ error: "Het bericht is opgeslagen, maar de e-mailnotificatie kon niet worden verstuurd." }, 503, origin);
  }
});
