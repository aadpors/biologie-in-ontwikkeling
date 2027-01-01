import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm";
import { PROBLEM_REPORTS_TURNSTILE_SITE_KEY } from "./problem-reports-config.js";

const SUPABASE_URL = "https://xhlkjruauimxrjyvqiac.supabase.co";
const SUPABASE_PUBLISHABLE_KEY = "sb_publishable_JMTRtNzb0FY30ukrmpvdRg_z2B9oRgt";
const supabase = createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
  auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false }
});

const categoryLabels = {
  content_error: "Inhoudelijke fout",
  unclear_content: "Vraag of uitleg is onduidelijk",
  technical_issue: "Technisch probleem",
  image_or_source: "Ontbrekende of verkeerde afbeelding/bron",
  other: "Anders"
};
const pageKeys = {
  "index.html": "home",
  "examenoefenen.html": "practice",
  "bibliotheek.html": "teacher",
  "contextenbibliotheek.html": "teacher",
  "toetsen.html": "teacher",
  "gedeelde-oefenset.html": "shared_practice",
  "oefenset-rapportage.html": "teacher_report",
  "oefenset-gesprek.html": "conversation"
};
const filename = location.pathname.split("/").filter(Boolean).at(-1) || "index.html";
const pageKey = pageKeys[filename] || "other";
const stylesheet = document.createElement("link");
stylesheet.rel = "stylesheet";
const loaderScript = [...document.scripts].find(script => {
  try {
    const path = new URL(script.src, document.baseURI).pathname;
    return path.endsWith("/problem-reports.js") || path.endsWith("/site-analytics.js");
  } catch {
    return false;
  }
});
const assetRoot = loaderScript ? new URL(".", loaderScript.src) : new URL("./assets/", document.baseURI);
stylesheet.href = new URL("css/problem-reports.css", assetRoot).href;
document.head.append(stylesheet);

const element = (tag, className, text) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
};

const dialog = element("dialog", "bs-problem-dialog");
dialog.id = "bs-problem-dialog";
dialog.setAttribute("aria-labelledby", "bs-problem-title");
const form = element("form", "bs-problem-form");
form.noValidate = true;
const header = element("div", "bs-problem-header");
const headingGroup = element("div", "bs-problem-heading");
const heading = element("h2", "", "Meld een probleem");
heading.id = "bs-problem-title";
headingGroup.append(
  element("span", "bs-problem-eyebrow", "BioScope-feedback"),
  heading
);
const closeButton = element("button", "bs-problem-close", "×");
closeButton.type = "button";
closeButton.setAttribute("aria-label", "Melding sluiten");
header.append(headingGroup, closeButton);
const intro = element("p", "bs-problem-intro", "Beschrijf wat er niet klopt of niet werkt. BioScope voegt de pagina- en vraaggegevens automatisch toe.");
intro.id = "bs-problem-intro";
dialog.setAttribute("aria-describedby", "bs-problem-intro bs-problem-context");
const context = element("p", "bs-problem-context");
context.id = "bs-problem-context";
context.setAttribute("aria-live", "polite");
const turnstileContainer = element("div", "bs-problem-turnstile");
turnstileContainer.id = "bs-problem-turnstile";
const turnstileHelper = element("p", "bs-problem-turnstile-helper", "Rond de botcontrole af voordat je de melding verstuurt.");
const turnstileSiteKey = String(
  window.__BIOSCOPE_PROBLEM_REPORTS_CONFIG__?.turnstileSiteKey || PROBLEM_REPORTS_TURNSTILE_SITE_KEY || ""
).trim();

const categoryLabel = element("label", "bs-problem-label", "Wat voor probleem wil je melden?");
categoryLabel.htmlFor = "bs-problem-category";
const category = element("select", "bs-problem-category");
category.id = "bs-problem-category";
category.required = true;
const categoryPlaceholder = element("option", "", "Kies een categorie");
categoryPlaceholder.value = "";
categoryPlaceholder.disabled = true;
categoryPlaceholder.defaultSelected = true;
categoryPlaceholder.selected = true;
category.append(categoryPlaceholder);
for (const [value, label] of Object.entries(categoryLabels)) {
  const option = element("option", "", label);
  option.value = value;
  category.append(option);
}
const descriptionLabel = element("label", "bs-problem-label", "Wat is er aan de hand?");
descriptionLabel.htmlFor = "bs-problem-description";
const description = element("textarea", "bs-problem-description");
description.id = "bs-problem-description";
description.required = true;
description.minLength = 10;
description.maxLength = 3000;
description.rows = 5;
description.placeholder = "Beschrijf kort wat er niet klopt of niet werkt…";
const helper = element("span", "bs-problem-helper", "10–3000 tekens. Deel geen namen of andere persoonsgegevens. Alleen BioScope-beheerders kunnen deze melding inzien.");
const honeypotWrap = element("div", "bs-problem-honeypot");
honeypotWrap.setAttribute("aria-hidden", "true");
const honeypotLabel = element("label", "", "Laat dit veld leeg");
const honeypot = element("input");
honeypot.type = "text";
honeypot.name = "website";
honeypot.autocomplete = "off";
honeypot.tabIndex = -1;
honeypotLabel.append(honeypot);
honeypotWrap.append(honeypotLabel);
const status = element("p", "bs-problem-status");
status.setAttribute("role", "status");
status.setAttribute("aria-live", "polite");
const actions = element("div", "bs-problem-actions");
const cancelButton = element("button", "bs-problem-cancel", "Annuleren");
cancelButton.type = "button";
const submitButton = element("button", "bs-problem-submit", "Melding versturen");
submitButton.type = "submit";
actions.append(cancelButton, submitButton);
form.append(header, intro, context, turnstileContainer, turnstileHelper, categoryLabel, category, descriptionLabel, description, helper, honeypotWrap, status, actions);
dialog.append(form);
document.body.append(dialog);

const pageButton = element("button", "bs-problem-page-trigger", "Meld een probleem");
pageButton.type = "button";
pageButton.setAttribute("aria-haspopup", "dialog");
pageButton.setAttribute("aria-controls", "bs-problem-dialog");
document.body.append(pageButton);

let currentQuestion = null;
let sending = false;
let turnstileWidgetId = null;
let turnstileToken = "";
let turnstileScriptPromise = null;
let reportSubmitted = false;

function describeContext(questionCard) {
  if (!questionCard) return "Pagina: " + (document.title || "BioScope");
  const questionId = questionCard.dataset.questionId || "";
  const numberMatch = questionId.match(/-q(\d{1,2})$/i);
  const number = numberMatch ? Number(numberMatch[1]) : null;
  const label = number ? "Vraag " + number : "Deze examenvraag";
  return label + " · " + questionId;
}

function setReportStatus(message, kind = "") {
  status.textContent = message;
  status.className = "bs-problem-status" + (kind ? " is-" + kind : "");
}
const missingCategoryMessage = "Kies eerst een categorie voor je melding.";
category.addEventListener("change", () => {
  if (status.classList.contains("is-error") && status.textContent === missingCategoryMessage) {
    setReportStatus("");
  }
});
function onTurnstileToken(token) {
  turnstileToken = typeof token === "string" ? token : "";
  submitButton.disabled = !turnstileToken || sending || reportSubmitted;
  if (turnstileToken && status.classList.contains("is-error")) setReportStatus("");
}
function ensureTurnstileScript() {
  if (window.turnstile) return Promise.resolve();
  if (turnstileScriptPromise) return turnstileScriptPromise;
  turnstileScriptPromise = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    script.async = true;
    script.defer = true;
    script.onload = () => window.turnstile ? resolve() : reject(new Error("Turnstile API ontbreekt."));
    script.onerror = () => reject(new Error("Turnstile kon niet worden geladen."));
    document.head.append(script);
  });
  return turnstileScriptPromise;
}
async function prepareTurnstile() {
  turnstileToken = "";
  submitButton.disabled = true;
  if (!turnstileSiteKey) {
    setReportStatus("De botcontrole is nog niet ingericht. Meldingen versturen is daarom tijdelijk uitgeschakeld.", "error");
    return;
  }
  try {
    await ensureTurnstileScript();
    const options = {
      sitekey: turnstileSiteKey,
      action: "problem_report",
      callback: onTurnstileToken,
      "expired-callback": () => {
        turnstileToken = "";
        submitButton.disabled = true;
        setReportStatus("De botcontrole is verlopen. Voer de controle opnieuw uit.", "error");
      },
      "error-callback": () => {
        turnstileToken = "";
        submitButton.disabled = true;
        setReportStatus("De botcontrole kon niet worden afgerond. Probeer het opnieuw.", "error");
      }
    };
    if (turnstileWidgetId === null) {
      turnstileWidgetId = window.turnstile.render(turnstileContainer, options);
    } else {
      window.turnstile.reset(turnstileWidgetId);
    }
  } catch {
    turnstileScriptPromise = null;
    setReportStatus("De botcontrole kon niet worden geladen. Probeer het later opnieuw.", "error");
  }
}

function openReport(questionCard = null) {
  currentQuestion = questionCard;
  form.reset();
  reportSubmitted = false;
  turnstileToken = "";
  status.textContent = "";
  status.className = "bs-problem-status";
  submitButton.disabled = true;
  submitButton.textContent = "Melding versturen";
  context.textContent = describeContext(questionCard);
  if (typeof dialog.showModal === "function") dialog.showModal();
  else dialog.setAttribute("open", "");
  category.focus();
  prepareTurnstile();
}

function closeReport() {
  if (turnstileWidgetId !== null && window.turnstile) {
    turnstileToken = "";
    window.turnstile.reset(turnstileWidgetId);
  }
  if (typeof dialog.close === "function" && dialog.open) dialog.close();
  else dialog.removeAttribute("open");
}

pageButton.addEventListener("click", () => openReport());
dialog.addEventListener("cancel", event => {
  event.preventDefault();
  closeReport();
});
closeButton.addEventListener("click", closeReport);
cancelButton.addEventListener("click", closeReport);
dialog.addEventListener("click", event => {
  if (event.target === dialog) closeReport();
});

function pageMetadata(questionCard) {
  const questionId = questionCard?.dataset.questionId || null;
  const match = questionId?.match(/^(havo|vwo)-(20\d{2})-t([1-3])-q(\d{1,2})$/i) || null;
  const contextLabel = questionCard
    ? [questionCard.dataset.theme, questionCard.dataset.concept].filter(Boolean).join(" · ").slice(0, 240) || null
    : null;
  return {
    category: category.value,
    description: description.value.trim(),
    page_key: pageKey,
    page_path: location.pathname.slice(0, 240),
    page_title: (document.title || "BioScope").slice(0, 180),
    report_origin: questionCard ? "question" : "page",
    question_id: questionId,
    question_number: match ? Number(match[4]) : null,
    exam_level: match ? match[1].toLowerCase() : null,
    exam_year: match ? Number(match[2]) : null,
    exam_period: match ? Number(match[3]) : null,
    context_label: contextLabel
  };
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  if (sending) return;
  if (!Object.hasOwn(categoryLabels, category.value)) {
    setReportStatus(missingCategoryMessage, "error");
    category.focus();
    return;
  }
  const body = description.value.trim();
  if (body.length < 10 || body.length > 3000) {
    setReportStatus("Beschrijf het probleem in minimaal 10 en maximaal 3000 tekens.", "error");
    description.focus();
    return;
  }
  if (honeypot.value.trim()) {
    setReportStatus("Bedankt. Je melding is ontvangen.", "success");
    submitButton.disabled = true;
    return;
  }
  if (!turnstileToken) {
    setReportStatus("Rond eerst de botcontrole af.", "error");
    return;
  }
  sending = true;
  submitButton.disabled = true;
  submitButton.textContent = "Versturen…";
  setReportStatus("De melding wordt verstuurd…");
  try {
    const { data, error } = await supabase.functions.invoke("bioscope-submit-problem-report", {
      body: { ...pageMetadata(currentQuestion), turnstileToken }
    });
    if (error || data?.ok !== true) throw error || new Error("Melding niet bevestigd.");
    reportSubmitted = true;
    setReportStatus("Bedankt. Je melding is ontvangen en wordt meegenomen in de kwaliteitscontrole.", "success");
    submitButton.textContent = "Verstuurd";
  } catch (error) {
    console.warn("BioScope-probleemmelding kon niet worden opgeslagen:", error?.message || "Onbekende fout");
    setReportStatus("Versturen is nu niet gelukt. Controleer de botcontrole en probeer het opnieuw.", "error");
    submitButton.textContent = "Opnieuw proberen";
  } finally {
    sending = false;
    if (turnstileWidgetId !== null && window.turnstile) {
      turnstileToken = "";
      submitButton.disabled = true;
      window.turnstile.reset(turnstileWidgetId);
    } else {
      submitButton.disabled = true;
    }
  }
});

function attachQuestionButton(card) {
  if (!(card instanceof HTMLElement) || card.querySelector(".bs-problem-question-trigger")) return;
  const footer = element("div", "bs-problem-question-footer");
  const button = element("button", "bs-problem-question-trigger", "Probleem melden");
  const questionId = card.dataset.questionId || "";
  if (!/^(havo|vwo)-20\d{2}-t[1-3]-q\d{1,2}$/i.test(questionId)) return;
  const match = questionId.match(/-q(\d{1,2})$/i);
  button.type = "button";
  button.setAttribute("aria-haspopup", "dialog");
  button.setAttribute("aria-controls", "bs-problem-dialog");
  button.setAttribute("aria-label", "Meld een probleem bij " + (match ? "vraag " + Number(match[1]) : "deze examenvraag"));
  button.addEventListener("click", () => openReport(card));
  footer.append(button);
  card.append(footer);
}

function scanQuestions(root = document) {
  root.querySelectorAll?.(".question-item[data-question-id]").forEach(attachQuestionButton);
  if (root instanceof Element && root.matches(".question-item[data-question-id]")) attachQuestionButton(root);
}
scanQuestions();
const observer = new MutationObserver(records => {
  for (const record of records) {
    for (const node of record.addedNodes) {
      if (node instanceof Element) scanQuestions(node);
    }
  }
});
observer.observe(document.body, { childList: true, subtree: true });
