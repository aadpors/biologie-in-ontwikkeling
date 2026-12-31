import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm";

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
const context = element("p", "bs-problem-context");
context.setAttribute("aria-live", "polite");

const categoryLabel = element("label", "bs-problem-label", "Wat voor probleem wil je melden?");
categoryLabel.htmlFor = "bs-problem-category";
const category = element("select", "bs-problem-category");
category.id = "bs-problem-category";
category.required = true;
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
const helper = element("span", "bs-problem-helper", "10–3000 tekens. Vermeld geen namen of andere persoonsgegevens.");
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
form.append(header, intro, context, categoryLabel, category, descriptionLabel, description, helper, honeypotWrap, status, actions);
dialog.append(form);
document.body.append(dialog);

const pageButton = element("button", "bs-problem-page-trigger", "Meld een probleem");
pageButton.type = "button";
pageButton.setAttribute("aria-haspopup", "dialog");
pageButton.setAttribute("aria-controls", "bs-problem-title");
document.body.append(pageButton);

let currentQuestion = null;
let sending = false;

function describeContext(questionCard) {
  if (!questionCard) return "Pagina: " + (document.title || "BioScope");
  const questionId = questionCard.dataset.questionId || "";
  const numberMatch = questionId.match(/-q(\d{1,2})$/i);
  const number = numberMatch ? Number(numberMatch[1]) : null;
  const label = number ? "Vraag " + number : "Deze examenvraag";
  return label + " · " + questionId;
}

function openReport(questionCard = null) {
  currentQuestion = questionCard;
  form.reset();
  status.textContent = "";
  status.className = "bs-problem-status";
  submitButton.disabled = false;
  submitButton.textContent = "Melding versturen";
  context.textContent = describeContext(questionCard);
  if (typeof dialog.showModal === "function") dialog.showModal();
  else dialog.setAttribute("open", "");
  description.focus();
}

function closeReport() {
  if (typeof dialog.close === "function" && dialog.open) dialog.close();
  else dialog.removeAttribute("open");
}

pageButton.addEventListener("click", () => openReport());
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
  const body = description.value.trim();
  if (body.length < 10 || body.length > 3000) {
    status.textContent = "Beschrijf het probleem in minimaal 10 en maximaal 3000 tekens.";
    status.className = "bs-problem-status is-error";
    description.focus();
    return;
  }
  if (honeypot.value.trim()) {
    status.textContent = "Bedankt. Je melding is ontvangen.";
    status.className = "bs-problem-status is-success";
    submitButton.disabled = true;
    return;
  }
  sending = true;
  submitButton.disabled = true;
  submitButton.textContent = "Versturen…";
  status.textContent = "De melding wordt verstuurd…";
  status.className = "bs-problem-status";
  try {
    const { error } = await supabase.from("bioscope_problem_reports").insert(pageMetadata(currentQuestion));
    if (error) throw error;
    status.textContent = "Bedankt. Je melding is ontvangen en wordt meegenomen in de kwaliteitscontrole.";
    status.className = "bs-problem-status is-success";
    submitButton.textContent = "Verstuurd";
  } catch (error) {
    console.warn("BioScope-probleemmelding kon niet worden opgeslagen:", error);
    status.textContent = "Versturen is nu niet gelukt. Probeer het later opnieuw.";
    status.className = "bs-problem-status is-error";
    submitButton.disabled = false;
    submitButton.textContent = "Opnieuw proberen";
  } finally {
    sending = false;
  }
});

function attachQuestionButton(card) {
  if (!(card instanceof HTMLElement) || card.querySelector(".bs-problem-question-trigger")) return;
  const footer = element("div", "bs-problem-question-footer");
  const button = element("button", "bs-problem-question-trigger", "Probleem melden");
  const questionId = card.dataset.questionId || "";
  const match = questionId.match(/-q(\d{1,2})$/i);
  button.type = "button";
  button.setAttribute("aria-haspopup", "dialog");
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
