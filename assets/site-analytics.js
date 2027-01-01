import("./problem-reports.js").catch(error => console.warn("BioScope-meldfunctie kon niet worden geladen:", error));

import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.121.0/+esm";

const SUPABASE_URL = "https://xhlkjruauimxrjyvqiac.supabase.co";
const SUPABASE_PUBLISHABLE_KEY = "sb_publishable_JMTRtNzb0FY30ukrmpvdRg_z2B9oRgt";
const supabase = createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
  auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false }
});

const path = window.location.pathname.toLowerCase();
const pageKey = path.endsWith("/examenoefenen.html") ? "practice"
  : path.endsWith("/bibliotheek.html") ? "library" : "home";

function record(eventType) {
  supabase.from("site_usage_events")
    .insert({ event_type: eventType, page_key: pageKey })
    .then(({ error }) => { if (error) console.debug("BioScope-gebruiksmeting niet beschikbaar."); });
}

record("page_view");

document.addEventListener("click", event => {
  const target = event.target instanceof Element ? event.target : null;
  if (!target) return;

  if (pageKey === "home") {
    const link = target.closest("a[href]");
    const href = link?.getAttribute("href") || "";
    if (href.includes("examenoefenen.html") || href.includes("bibliotheek.html")) record("module_open");
    return;
  }

  if (pageKey === "practice") {
    if (target.closest("[data-show-model]")) record("answer_model_open");
    else if (target.closest("#previousContext,#nextContext,.context-dot")) record("context_navigate");
    return;
  }

  if (pageKey === "library" && target.closest("#tab-science,#tab-education")) {
    record("library_tab_open");
  }
});
