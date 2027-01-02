import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "npm:@supabase/supabase-js@2.121.0";
import * as pdfjs from "npm:pdfjs-dist@4.10.38/legacy/build/pdf.mjs";

const SUPABASE_URL = Deno.env.get("SUPABASE_URL")!;
const ANON_KEY = Deno.env.get("SUPABASE_ANON_KEY")!;
const SERVICE_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const BUCKET = "exam-inbox";
const MAX_REQUEST_BODY_BYTES = 8 * 1024;
const MAX_UPLOAD_BYTES = 16 * 1024 * 1024;
const MAX_PDF_PAGES = 250;
const MAX_PDF_TEXT_CHARACTERS = 2_000_000;

const PRODUCTION_ORIGINS = new Set([
  "https://bioscope.edu.eu.org",
  "https://aadpors.github.io"
]);
const LOCAL_DEVELOPMENT_ORIGINS = new Set([
  "http://localhost:3000",
  "http://127.0.0.1:3000",
  "http://localhost:8000",
  "http://127.0.0.1:8000"
]);
const HOSTED_EDGE_RUNTIME = Boolean(
  Deno.env.get("SB_REGION") || Deno.env.get("DENO_DEPLOYMENT_ID")
);

class RequestError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

function isAllowedOrigin(origin: string) {
  return PRODUCTION_ORIGINS.has(origin) ||
    (!HOSTED_EDGE_RUNTIME && LOCAL_DEVELOPMENT_ORIGINS.has(origin));
}

function json(body: unknown, status = 200, origin = "") {
  const headers = new Headers({
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer"
  });
  if (isAllowedOrigin(origin)) {
    headers.set("access-control-allow-origin", origin);
    headers.set("access-control-allow-methods", "POST, OPTIONS");
    headers.set("access-control-allow-headers", "authorization, apikey, content-type");
    headers.set("access-control-max-age", "600");
    headers.set("vary", "Origin");
  }
  return new Response(JSON.stringify(body), { status, headers });
}

async function parseLimitedJson(req: Request) {
  const contentType = req.headers.get("Content-Type") || "";
  if (!/^application\/json(?:\s*;\s*charset=utf-8)?$/i.test(contentType)) {
    throw new RequestError(415, "Gebruik application/json.");
  }
  if (!req.body) throw new RequestError(400, "JSON-invoer ontbreekt.");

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
        throw new RequestError(413, "De aanvraag is groter dan 8 KiB.");
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  if (total === 0) throw new RequestError(400, "JSON-invoer ontbreekt.");

  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  try {
    const body = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
    if (!body || typeof body !== "object" || Array.isArray(body)) {
      throw new RequestError(400, "Ongeldige JSON-invoer.");
    }
    return body as Record<string, unknown>;
  } catch (error) {
    if (error instanceof RequestError) throw error;
    throw new RequestError(400, "Ongeldige JSON-invoer.");
  }
}

function filenameMeta(name: string) {
  const lower = name.split("/").pop()!.toLowerCase();
  const m = lower.match(/^(ha|vw)[-_]?1018[-_]a[-_]?(\d{2})[-_]?(\d)[-_]?([a-z0-9-]+)\.pdf$/i);
  const year = m ? 2000 + Number(m[2]) : null;
  const level = m ? (m[1] === "ha" ? "havo" : "vwo") : null;
  const period = m ? Number(m[3]) : null;
  let documentType = "onbekend";
  if (/(^|[-_])c(?:[-_]|\.|$)/i.test(lower)) documentType = "correctievoorschrift";
  else if (/(^|[-_])o(?:[-_]|\.|$)/i.test(lower)) documentType = "opgaven";
  else if (/(^|[-_])u(?:[-_]|\.|$)/i.test(lower)) documentType = "uitwerkbijlage";
  else if (/aanvulling|addendum|a1_?0/i.test(lower)) documentType = "aanvulling_correctievoorschrift";
  return { level, year, period, documentType };
}

async function inspectPdf(bytes: Uint8Array, name: string) {
  const task = pdfjs.getDocument({
    data: bytes,
    useSystemFonts: true,
    isEvalSupported: false,
    disableFontFace: true,
    verbosity: 0
  });
  const pdf = await task.promise;
  if (pdf.numPages < 1 || pdf.numPages > MAX_PDF_PAGES) {
    await pdf.destroy();
    throw new RequestError(413, "De PDF moet tussen 1 en 250 pagina's bevatten.");
  }

  const pages = [];
  let totalChars = 0;
  try {
    for (let n = 1; n <= pdf.numPages; n++) {
      const page = await pdf.getPage(n);
      try {
        const content = await page.getTextContent();
        const items = (content.items || []).filter((x: any) => typeof x.str === "string");
        const text = items.map((x: any) => x.str).join(" ").replace(/\s+/g, " ").trim();
        totalChars += text.length;
        if (totalChars > MAX_PDF_TEXT_CHARACTERS) {
          throw new RequestError(413, "De PDF bevat meer dan 2 miljoen tekens aan uitleesbare tekst.");
        }
        const viewport = page.getViewport({ scale: 1 });
        pages.push({
          page: n,
          width: Math.round(viewport.width),
          height: Math.round(viewport.height),
          text,
          textCharacters: text.length,
          hasExtractableText: text.length >= 20
        });
      } finally {
        page.cleanup();
      }
    }
  } finally {
    await pdf.destroy();
  }
  return {
    filename: name,
    ...filenameMeta(name),
    pageCount: pages.length,
    totalTextCharacters: totalChars,
    pages
  };
}

Deno.serve(async (req) => {
  const origin = req.headers.get("Origin") || "";
  if (!isAllowedOrigin(origin)) {
    return json({ error: "Deze website mag geen exameninventarisatie starten." }, 403, origin);
  }
  if (req.method === "OPTIONS") return json({ ok: true }, 200, origin);
  if (req.method !== "POST") return json({ error: "Gebruik POST." }, 405, origin);

  let jobId: string | null = null;
  let claimed = false;
  let admin: ReturnType<typeof createClient> | null = null;
  try {
    const authHeader = req.headers.get("Authorization") || "";
    const tokenMatch = authHeader.match(/^Bearer\s+([^\s]+)$/i);
    if (!tokenMatch) return json({ error: "Aanmelden vereist." }, 401, origin);
    const token = tokenMatch[1];

    const authClient = createClient(SUPABASE_URL, ANON_KEY, {
      auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
      global: { headers: { Authorization: "Bearer " + token } }
    });
    const { data: userData, error: authError } = await authClient.auth.getUser(token);
    if (authError || !userData.user) {
      return json({ error: "Ongeldige of verlopen aanmelding." }, 401, origin);
    }
    if (userData.user.is_anonymous === true || userData.user.app_metadata?.role !== "admin") {
      return json({ error: "Alleen een permanente BioScope-beheerder mag examens verwerken." }, 403, origin);
    }

    const body = await parseLimitedJson(req);
    jobId = typeof body.job_id === "string" ? body.job_id : null;
    if (!jobId || !/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(jobId)) {
      throw new RequestError(400, "Een geldige job_id ontbreekt.");
    }

    admin = createClient(SUPABASE_URL, SERVICE_KEY, {
      auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false }
    });
    const { data: job, error: jobError } = await admin
      .from("exam_ingest_jobs")
      .select("id,status,original_filename,storage_path,file_size_bytes")
      .eq("id", jobId)
      .maybeSingle();
    if (jobError) throw new Error("Uploadstatus kon niet worden gecontroleerd.");
    if (!job) return json({ error: "Upload niet gevonden." }, 404, origin);

    const filename = typeof job.original_filename === "string" ? job.original_filename : "";
    const lowerFilename = filename.toLowerCase();
    if (lowerFilename.endsWith(".zip")) {
      return json({
        error: "ZIP-inventarisatie is tijdelijk uitgeschakeld. Upload PDF-bestanden afzonderlijk; veilige streamingverwerking wordt eerst toegevoegd."
      }, 415, origin);
    }
    if (!lowerFilename.endsWith(".pdf")) {
      throw new RequestError(415, "Alleen PDF-bestanden worden ondersteund.");
    }
    if (typeof job.storage_path !== "string" || !job.storage_path) {
      throw new RequestError(400, "De opslaglocatie van de upload ontbreekt.");
    }
    const declaredBytes = Number(job.file_size_bytes);
    if (!Number.isSafeInteger(declaredBytes) || declaredBytes < 1 || declaredBytes > MAX_UPLOAD_BYTES) {
      throw new RequestError(413, "PDF-bestanden mogen maximaal 16 MiB groot zijn.");
    }
    if (!["uploaded", "failed"].includes(job.status)) {
      return json({ error: "Deze upload is niet beschikbaar om te inventariseren." }, 409, origin);
    }

    const { data: claim, error: claimError } = await admin
      .from("exam_ingest_jobs")
      .update({
        status: "processing",
        stage: "PDF-inventarisatie",
        progress: 5,
        message: "Bronbestand wordt gecontroleerd en geïnventariseerd.",
        error_details: null,
        updated_at: new Date().toISOString()
      })
      .eq("id", jobId)
      .in("status", ["uploaded", "failed"])
      .select("id")
      .maybeSingle();
    if (claimError) throw new Error("De upload kon niet exclusief worden geclaimd.");
    if (!claim) return json({ error: "Deze upload wordt al verwerkt of is niet meer beschikbaar." }, 409, origin);
    claimed = true;

    const { error: startEventError } = await admin.from("exam_ingest_events").insert({
      job_id: jobId,
      level: "info",
      stage: "PDF-inventarisatie",
      message: "Inventarisatie gestart."
    });
    if (startEventError) throw new Error("De start van de inventarisatie kon niet worden vastgelegd.");

    const { data: source, error: downloadError } = await admin.storage.from(BUCKET).download(job.storage_path);
    if (downloadError || !source) throw new Error("Bronbestand kon niet uit de privéopslag worden gelezen.");
    if (source.size !== declaredBytes || source.size > MAX_UPLOAD_BYTES) {
      throw new RequestError(413, "De bestandsgrootte komt niet overeen met de uploadregistratie of overschrijdt 16 MiB.");
    }

    const sourceBytes = new Uint8Array(await source.arrayBuffer());
    const result = await inspectPdf(sourceBytes, filename);
    const manifest = {
      schemaVersion: 1,
      generatedAt: new Date().toISOString(),
      jobId,
      originalFilename: filename,
      files: [{ ...result, storagePath: job.storage_path }]
    };
    const manifestPath = jobId + "/inventory.json";
    const { error: manifestError } = await admin.storage.from(BUCKET).upload(
      manifestPath,
      new Blob([JSON.stringify(manifest, null, 2)], { type: "application/json" }),
      { contentType: "application/json", upsert: true }
    );
    if (manifestError) throw new Error("Inventaris kon niet worden opgeslagen.");

    const summary = {
      ...result,
      inventoryPath: manifestPath,
      pdfCount: 1,
      totalPages: result.pageCount,
      totalTextCharacters: result.totalTextCharacters,
      filesWithScannedPages: result.pages.some((page: { hasExtractableText: boolean }) => !page.hasExtractableText) ? 1 : 0
    };
    const { error: successEventError } = await admin.from("exam_ingest_events").insert({
      job_id: jobId,
      level: "success",
      stage: "Inventarisatie afgerond",
      message: "Eén PDF en " + summary.totalPages + " pagina's geïnventariseerd.",
      details: summary
    });
    if (successEventError) throw new Error("De afronding van de inventarisatie kon niet worden vastgelegd.");

    const { error: finishError } = await admin.from("exam_ingest_jobs")
      .update({
        status: "review_required",
        stage: "Inventarisatie afgerond",
        progress: 100,
        message: "Inventarisatie klaar: 1 PDF, " + summary.totalPages + " pagina's. Inhoudelijke vraag/contextanalyse en beeldsamenstelling volgen nog.",
        detected_metadata: summary,
        error_details: null,
        updated_at: new Date().toISOString()
      })
      .eq("id", jobId)
      .eq("status", "processing");
    if (finishError) throw new Error("De afronding van de uploadstatus kon niet worden opgeslagen.");

    claimed = false;
    return json({ ok: true, job_id: jobId, summary, manifest_path: manifestPath }, 200, origin);
  } catch (error) {
    const status = error instanceof RequestError ? error.status : 500;
    const internalMessage = error instanceof Error ? error.message.slice(0, 1000) : "Onbekende fout";
    if (claimed && jobId && admin) {
      try {
        await admin.from("exam_ingest_jobs")
          .update({
            status: "failed",
            stage: "Inventarisatie mislukt",
            message: "Inventarisatie mislukt.",
            error_details: { message: internalMessage },
            updated_at: new Date().toISOString()
          })
          .eq("id", jobId)
          .eq("status", "processing");
        await admin.from("exam_ingest_events").insert({
          job_id: jobId,
          level: "error",
          stage: "Inventarisatie mislukt",
          message: "Inventarisatie mislukt."
        });
      } catch {
        // Do not leak or log internal storage, database or PDF parser errors.
      }
    }
    return json({
      error: error instanceof RequestError
        ? error.message
        : "De inventarisatie is mislukt. Controleer het PDF-bestand en probeer opnieuw."
    }, status, origin);
  }
});