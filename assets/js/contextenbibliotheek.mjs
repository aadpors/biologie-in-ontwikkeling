const GOAL_META = Object.freeze({
  "29A": { parent: "29", title: "Vraagstukken" },
  "29B": { parent: "29", title: "Denkwijzen" },
  "29C": { parent: "29", title: "Werkwijzen" },
  "29D": { parent: "29", title: "Aard van natuurwetenschappen en technologie" },
  "29E": { parent: "29", title: "Veiligheid" },
  "32A": { parent: "32", title: "Organismen" },
  "32B": { parent: "32", title: "Voortbestaan van leven op aarde" },
  "32C": { parent: "32", title: "Gezond leven" },
  "32D": { parent: "32", title: "Relationele en seksuele gezondheid" },
  "33A": { parent: "33", title: "Aarde" },
  "33B": { parent: "33", title: "Weer, klimaat en water" },
  "33C": { parent: "33", title: "Ecosystemen" }
});

const PURPOSE_LABELS = Object.freeze({
  les: "Lesinhoud",
  opdracht: "Leerlingopdracht",
  toetsvraag: "Toetsvraag"
});

const ORIGIN_LABELS = Object.freeze({
  bioscope: "Zelf ontwikkeld",
  source: "Bestaande onderzoeksbron"
});

const COHORTS = Object.freeze([
  { value: "havo-1", label: "HAVO 1" },
  { value: "havo-2", label: "HAVO 2" },
  { value: "havo-3", label: "HAVO 3" },
  { value: "vwo-1", label: "VWO 1" },
  { value: "vwo-2", label: "VWO 2" },
  { value: "vwo-3", label: "VWO 3" },
  { value: "havo-4", label: "HAVO 4" },
  { value: "havo-5", label: "HAVO 5" },
  { value: "vwo-4", label: "VWO 4" },
  { value: "vwo-5", label: "VWO 5" },
  { value: "vwo-6", label: "VWO 6" }
]);

function unique(values) {
  return Array.from(new Set((Array.isArray(values) ? values : [])
    .filter(value => value !== null && value !== undefined && String(value).trim() !== "")));
}

function escapeHtml(value) {
  return String(value === null || value === undefined ? "" : value).replace(/[&<>"']/g, character => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[character]);
}

function displayLevel(level) {
  if (level === "havo") return "HAVO";
  if (level === "vwo") return "VWO";
  return level ? String(level).toUpperCase() : "Niveau niet vermeld";
}

function levelLabel(levels) {
  return unique(levels).map(displayLevel).join(" / ") || "Niveau niet vermeld";
}

function purposeLabel(purpose) {
  return PURPOSE_LABELS[purpose] || purpose;
}

function safeExternalUrl(value) {
  try {
    const url = new URL(String(value));
    return url.protocol === "https:" ? url.href : "";
  } catch {
    return "";
  }
}

/**
 * Builds an independent, curriculum-oriented index.
 * It deliberately does not accept or read the Examenverwerker exam dataset.
 */
export function buildContextenbibliotheekEntries(data) {
  const contexts = Array.isArray(data) ? data : (data && Array.isArray(data.contexts) ? data.contexts : []);
  return contexts
    .filter(context => context && context.id && context.title)
    .map(context => {
      const levels = unique(context.levels).filter(level => ["havo", "vwo"].includes(level));
      const useFor = unique(context.useFor).filter(purpose => Object.hasOwn(PURPOSE_LABELS, purpose));
      const goalLinks = (Array.isArray(context.goalLinks) ? context.goalLinks : [])
        .filter(link => link && GOAL_META[link.code] && link.rationale)
        .map(link => ({
          code: link.code,
          parent: GOAL_META[link.code].parent,
          title: GOAL_META[link.code].title,
          rationale: String(link.rationale)
        }))
        .sort((a, b) => a.code.localeCompare(b.code, "nl"));
      const entry = {
        ...context,
        levels,
        useFor,
        goalLinks,
        biologyConcepts: unique(context.biologyConcepts),
        contextAreas: unique(context.contextAreas),
        syllabusLinks: Array.isArray(context.syllabusLinks) ? context.syllabusLinks : [],
        examSkills: Array.isArray(context.examSkills) ? context.examSkills : [],
        contextRoles: context.contextRoles && typeof context.contextRoles === "object"
          ? context.contextRoles : { havo: null, vwo: null },
        learnerRole: String(context.learnerRole || ""),
        conceptualPath: String(context.conceptualPath || ""),
        transferTask: String(context.transferTask || ""),
        sources: (Array.isArray(context.sources) ? context.sources : [])
          .filter(source => source && source.label && safeExternalUrl(source.url))
          .map(source => ({ label: String(source.label), url: safeExternalUrl(source.url) })),
        cohortGuidance: Object.fromEntries(COHORTS
          .filter(cohort => context.cohortGuidance && context.cohortGuidance[cohort.value])
          .map(cohort => [cohort.value, context.cohortGuidance[cohort.value]]))
      };
      entry.searchText = [
        entry.title, entry.originLabel, entry.centralQuestion, entry.context,
        entry.learnerRole, entry.conceptualPath, entry.transferTask,
        ...["havo", "vwo"].flatMap(track => {
          const role = entry.contextRoles[track];
          return role ? [track, role.type, role.role] : [];
        }),
        entry.lessonIdea, entry.assignmentIdea, entry.assessmentIdea, entry.sourceNote,
        ...entry.levels, ...entry.useFor.map(purposeLabel), ...entry.biologyConcepts,
        ...entry.goalLinks.flatMap(goal => [goal.code, goal.title, goal.rationale]),
        ...(Array.isArray(entry.contextAreas) ? entry.contextAreas : []),
        ...(Array.isArray(entry.syllabusLinks) ? entry.syllabusLinks.flatMap(link =>
          [link.track, link.assessmentPart, link.newCode, link.oldCode, link.title, link.rationale, link.reference]) : []),
        ...(Array.isArray(entry.examSkills) ? entry.examSkills.flatMap(item =>
          [item.code, item.track, item.title, item.rationale]) : []),
        ...Object.values(entry.cohortGuidance).flatMap(profile =>
          [profile.label, profile.expectedLevel, profile.priorKnowledge, profile.contentFocus,
           profile.lessonApproach, profile.assignmentDemand, profile.assessmentExpectation]),
        ...entry.sources.map(source => source.label)
      ].filter(Boolean).join(" ").toLocaleLowerCase("nl");
      return entry;
    })
    .sort((a, b) => a.title.localeCompare(b.title, "nl"));
}

function fillSelect(select, placeholder, options) {
  const selected = select.value;
  select.innerHTML = '<option value="">' + escapeHtml(placeholder) + '</option>' +
    options.map(option => '<option value="' + escapeHtml(option.value) + '">' + escapeHtml(option.label) + '</option>').join("");
  if (options.some(option => option.value === selected)) select.value = selected;
}

function uniqueOptions(entries, key, label) {
  const options = new Map();
  for (const entry of entries) {
    for (const item of entry[key] || []) {
      const value = typeof item === "string" ? item : item.code || item.value;
      if (value && !options.has(value)) options.set(value, label(entry, item));
    }
  }
  return Array.from(options.entries())
    .map(([value, text]) => ({ value, label: text }))
    .sort((a, b) => a.label.localeCompare(b.label, "nl"));
}

export function mountContextenbibliotheek(options) {
  const root = options && options.root;
  if (!root) return { entries: [] };

  const entries = buildContextenbibliotheekEntries(options.contexts || options.data || []);
  const search = root.querySelector("#cb-filter-search");
  const originFilter = root.querySelector("#cb-filter-origin");
  const levelFilter = root.querySelector("#cb-filter-level");
  const purposeFilter = root.querySelector("#cb-filter-purpose");
  const goalFilter = root.querySelector("#cb-filter-goal");
  const conceptFilter = root.querySelector("#cb-filter-concept");
  const cohortFilter = root.querySelector("#cb-filter-cohort");
  const contextAreaFilter = root.querySelector("#cb-filter-context-area");
  const syllabusPartFilter = root.querySelector("#cb-filter-syllabus-part");
  const resultsRoot = root.querySelector("#cb-context-results");
  const detailRoot = root.querySelector("#cb-context-detail");
  const resultCount = root.querySelector("#cb-library-count");

  if (!search || !originFilter || !levelFilter || !purposeFilter || !goalFilter ||
      !conceptFilter || !cohortFilter || !contextAreaFilter || !syllabusPartFilter ||
      !resultsRoot || !detailRoot || !resultCount) {
    return { entries };
  }

  fillSelect(originFilter, "Alle herkomsten", [
    { value: "bioscope", label: ORIGIN_LABELS.bioscope },
    { value: "source", label: ORIGIN_LABELS.source }
  ]);
  fillSelect(levelFilter, "Alle niveaus", [
    { value: "havo", label: "HAVO" },
    { value: "vwo", label: "VWO" }
  ]);
  fillSelect(purposeFilter, "Alle toepassingen", [
    { value: "les", label: PURPOSE_LABELS.les },
    { value: "opdracht", label: PURPOSE_LABELS.opdracht },
    { value: "toetsvraag", label: PURPOSE_LABELS.toetsvraag }
  ]);

  const goalOptions = uniqueOptions(entries, "goalLinks", (entry, goal) =>
    "Deelkerndoel " + goal.code + " · " + GOAL_META[goal.code].title + " (concept 2026)");
  const parentGoalOptions = unique(entries.flatMap(entry => entry.goalLinks.map(goal => goal.parent)))
    .map(parent => ({ value: "parent:" + parent, label: "SLO 2026 · kerndoel " + parent + " (concept)" }));
  fillSelect(goalFilter, "Alle doelkoppelingen", goalOptions.concat(parentGoalOptions)
    .sort((a, b) => a.label.localeCompare(b.label, "nl")));
  fillSelect(conceptFilter, "Alle biologische concepten",
    uniqueOptions(entries, "biologyConcepts", (entry, concept) => concept));
  fillSelect(cohortFilter, "Alle leerjaren", COHORTS.map(cohort => ({
    value: cohort.value, label: cohort.label
  })));
  fillSelect(contextAreaFilter, "Alle contextgebieden",
    uniqueOptions(entries, "contextAreas", (entry, area) => area));
  fillSelect(syllabusPartFilter, "CE en SE", [
    { value: "CE", label: "Centraal examen (CE)" },
    { value: "SE", label: "Schoolexamen (SE)" }
  ]);

  let selectedId = null;

  function visibleEntries() {
    const term = String(search.value || "").trim().toLocaleLowerCase("nl");
    const origin = originFilter.value;
    const level = levelFilter.value;
    const purpose = purposeFilter.value;
    const goal = goalFilter.value;
    const concept = conceptFilter.value;
    const cohort = cohortFilter.value;
    const contextArea = contextAreaFilter.value;
    const syllabusPart = syllabusPartFilter.value;

    return entries.filter(entry => {
      if (origin && entry.origin !== origin) return false;
      if (level && !entry.levels.includes(level)) return false;
      if (purpose && !entry.useFor.includes(purpose)) return false;
      if (goal) {
        if (goal.startsWith("parent:")) {
          if (!entry.goalLinks.some(item => item.parent === goal.slice(7))) return false;
        } else if (!entry.goalLinks.some(item => item.code === goal)) {
          return false;
        }
      }
      if (concept && !entry.biologyConcepts.includes(concept)) return false;
      if (cohort && !entry.cohortGuidance[cohort]) return false;
      if (contextArea && !entry.contextAreas.includes(contextArea)) return false;
      if (syllabusPart && !entry.syllabusLinks.some(link =>
        link.assessmentPart === syllabusPart && (!level || link.track === level))) return false;
      if (term && !entry.searchText.includes(term)) return false;
      return true;
    });
  }

  function renderResults(visible) {
    resultCount.textContent = visible.length + " van " + entries.length + " contexten";
    if (!visible.length) {
      resultsRoot.innerHTML = '<div class="cb-empty-state"><h3>Geen contexten gevonden</h3><p>Pas de zoekterm of filters aan.</p></div>';
      return;
    }

    resultsRoot.innerHTML = visible.map(entry => {
      const tags = entry.goalLinks.slice(0, 3).map(goal =>
        '<span class="cb-tag cb-tag-goal">SLO 2026 · ' + escapeHtml(goal.code) + '</span>');
      const concepts = entry.biologyConcepts.slice(0, 3).map(escapeHtml).join(" · ");
      const applications = entry.useFor.map(purposeLabel).join(" · ");
      const metadata = escapeHtml(entry.originLabel || ORIGIN_LABELS[entry.origin] || "Herkomst niet vermeld") +
        " · " + escapeHtml(levelLabel(entry.levels));
      return '<button type="button" class="cb-context-card' +
        (entry.id === selectedId ? ' is-selected' : '') +
        '" data-cb-select="' + escapeHtml(entry.id) + '" aria-pressed="' +
        String(entry.id === selectedId) +
        '" data-tip="Open deze context voor de inhoudelijke uitwerking, lesideeën en kerndoelkoppelingen.">' +
        '<span class="cb-card-main"><strong>' + escapeHtml(entry.title) + '</strong>' +
        '<span class="cb-card-meta">' + metadata + '</span>' +
        '<p class="cb-card-concepts">' + escapeHtml(concepts) + '</p>' +
        '<span class="cb-card-meta">' + escapeHtml(applications) + '</span>' +
        '<span class="cb-card-tags">' + tags.join("") + '</span></span>' +
        '<span class="cb-card-arrow" aria-hidden="true">›</span></button>';
    }).join("");
  }

  function renderDetail(entry) {
    if (!entry) {
      detailRoot.innerHTML = '<div class="cb-empty-state"><h3>Selecteer een context</h3><p>Bekijk de centrale vraag, biologische concepten, lesideeën en beargumenteerde kerndoelkoppelingen.</p></div>';
      return;
    }

    const goalHtml = entry.goalLinks.length
      ? '<section class="cb-detail-section"><h4>Waarom deze context bij de SLO-conceptkerndoelen 2026 past</h4>' +
        entry.goalLinks.map(goal =>
          '<article class="cb-goal-row"><strong>SLO-conceptkerndoel ' + escapeHtml(goal.code) + ' · ' +
          escapeHtml(goal.title) + '</strong><p>' + escapeHtml(goal.rationale) +
          '</p></article>').join("") + '</section>'
      : "";

    const contextAreasHtml = Array.isArray(entry.contextAreas) && entry.contextAreas.length
      ? '<section class="cb-detail-section"><h4>Contextgebieden uit het examenprogramma</h4><div class="cb-card-tags">' +
        entry.contextAreas.map(area => '<span class="cb-tag cb-tag-syllabus">' + escapeHtml(area) + '</span>').join("") +
        '</div></section>'
      : "";
    const syllabusHtml = Array.isArray(entry.syllabusLinks) && entry.syllabusLinks.length
      ? '<section class="cb-detail-section"><h4>Aansluiting op examenprogramma en syllabus</h4>' +
        '<p class="cb-muted">CE verwijst naar de CvTE-syllabus biologie 2028 versie 2 (april 2026). SE verwijst naar onderdelen van het examenprogramma die aan het schoolexamen zijn toegewezen. Een koppeling is een inhoudelijke aansluiting, geen volledige afdekking van een eindterm.</p>' +
        '<div class="cb-syllabus-list">' + entry.syllabusLinks.map(link =>
          '<article class="cb-syllabus-item"><strong>' + escapeHtml(link.track.toUpperCase()) + ' · ' +
          escapeHtml(link.assessmentPart) + ' · ' + escapeHtml(link.newCode) + ' (' + escapeHtml(link.oldCode) + ') · ' +
          escapeHtml(link.title) + '</strong><small>' + escapeHtml(link.rationale) +
          '<br>' + escapeHtml(link.reference) + '</small></article>').join("") + '</div></section>'
      : "";
    const examSkillsHtml = Array.isArray(entry.examSkills) && entry.examSkills.length
      ? '<section class="cb-detail-section"><h4>Vaardigheden uit domein A</h4>' +
        entry.examSkills.map(item => '<article class="cb-goal-row"><strong>' +
          escapeHtml(item.code) + (item.track ? ' · ' + escapeHtml(item.track.toUpperCase()) : '') + ' · ' + escapeHtml(item.title) + '</strong><p>' +
          escapeHtml(item.rationale) + '</p></article>').join("") + '</section>'
      : "";
    const applicationSection = (heading, body) => body
      ? '<section class="cb-detail-section"><h4>' + escapeHtml(heading) + '</h4><p class="cb-detail-copy">' +
        escapeHtml(body) + '</p></section>'
      : "";

    const selectedCohort = cohortFilter.value;
    const roleLabels = { beroepscontext: "beroepscontext", leefwereldcontext: "leefwereldcontext", "wetenschappelijke context": "wetenschappelijke context", "beroepscontext waarvoor een wetenschappelijke opleiding is vereist": "beroepscontext waarvoor een wetenschappelijke opleiding is vereist" };
    const participantRolesHtml = (selectedCohort ? [] : ["havo", "vwo"]).map(track => {
      const role = entry.contextRoles[track];
      if (!role || !role.role) return "";
      const skillCode = track === "havo" ? "A15" : "A16";
      return '<p><b>' + track.toUpperCase() + ' · ' + skillCode + ' · ' + escapeHtml(roleLabels[role.type] || role.type) +
        '</b> ' + escapeHtml(role.role) + '</p>';
    }).join("");

    const contextDesignHtml = participantRolesHtml || entry.conceptualPath || entry.transferTask
      ? '<section class="cb-detail-section cb-context-design"><h4>Van context naar biologische verklaring</h4>' +
        participantRolesHtml +
        (entry.conceptualPath ? '<p><b>Conceptuele lijn</b> <span class="cb-concept-path">' + escapeHtml(entry.conceptualPath) + '</span></p>' : '') +
        (entry.transferTask ? '<p><b>Transfer naar een tweede context</b> ' + escapeHtml(entry.transferTask) + '</p>' : '') +
        '</section>'
      : "";

    const sourceLinks = entry.sources.length
      ? '<ul class="cb-source-list">' + entry.sources.map(source =>
          '<li><a href="' + escapeHtml(source.url) + '" target="_blank" rel="noopener noreferrer">' +
          escapeHtml(source.label) + ' ↗</a></li>').join("") + '</ul>'
      : '<p class="cb-muted">Dit is een zelfstandig ontwikkelde BioScope-casus; er zijn geen externe onderzoeksresultaten aan toegeschreven.</p>';

    const cohortCards = COHORTS
      .filter(cohort => !selectedCohort || cohort.value === selectedCohort)
      .map(cohort => {
        const profile = entry.cohortGuidance[cohort.value];
        if (!profile) return "";
        return '<article class="cb-cohort-card"><div class="cb-cohort-card-head"><strong>' +
          escapeHtml(cohort.label) + '</strong><span>' +
          escapeHtml(profile.expectedLevel || "") + '</span></div>' +
          (selectedCohort && profile.participantRole ? '<p><b>Deelnemersrol</b> ' + escapeHtml(profile.participantRole) + '</p>' : '') +
          '<p><b>Voorkennis</b> ' + escapeHtml(profile.priorKnowledge || "") + '</p>' +
          '<p><b>Inhoudelijke focus</b> ' + escapeHtml(profile.contentFocus || "") + '</p>' +
          '<p><b>Lesaanpak</b> ' + escapeHtml(profile.lessonApproach || "") + '</p>' +
          '<p><b>Opdrachtniveau</b> ' + escapeHtml(profile.assignmentDemand || "") + '</p>' +
          '<p><b>Wat verwacht je bij toetsing?</b> ' + escapeHtml(profile.assessmentExpectation || "") + '</p></article>';
      }).join("");

    const useHtml = entry.useFor.map(purpose =>
      '<span class="cb-tag">' + escapeHtml(purposeLabel(purpose)) + '</span>').join("");

    detailRoot.innerHTML =
      '<div class="cb-detail-head"><p class="cb-eyebrow">' +
      escapeHtml(entry.originLabel || ORIGIN_LABELS[entry.origin] || "Context") +
      '</p><h3>' + escapeHtml(entry.title) + '</h3>' +
      '<p class="cb-detail-meta">' + escapeHtml(levelLabel(entry.levels)) +
      ' · ' + escapeHtml(entry.useFor.map(purposeLabel).join(" · ")) + '</p>' +
      '<div class="cb-card-tags cb-detail-tags">' + useHtml + '</div></div>' +
      '<section class="cb-detail-section"><h4>Centrale vraag</h4><p class="cb-detail-question">' +
      escapeHtml(entry.centralQuestion || "") + '</p></section>' +
      '<section class="cb-detail-section"><h4>De context</h4><p class="cb-detail-copy">' +
      escapeHtml(entry.context || "") + '</p></section>' +
      contextDesignHtml +
      '<section class="cb-detail-section"><h4>Biologische concepten</h4><div class="cb-card-tags">' +
      entry.biologyConcepts.map(concept => '<span class="cb-tag">' + escapeHtml(concept) +
      '</span>').join("") + '</div></section>' +
      goalHtml +
      contextAreasHtml +
      syllabusHtml +
      examSkillsHtml +
      applicationSection("Mogelijke lesingang", entry.lessonIdea) +
      applicationSection("Mogelijke leerlingopdracht", entry.assignmentIdea) +
      applicationSection("Aanknopingspunt voor een toetsvraag", entry.assessmentIdea) +
      (Object.keys(entry.cohortGuidance).some(key => ["havo-4","havo-5","vwo-4","vwo-5","vwo-6"].includes(key))
        ? '<section class="cb-detail-section"><h4>Opbouw van begin havo 4 tot eind vwo 6</h4>' +
          '<p class="cb-cohort-intro">De bovenbouwprofielen zijn uitgewerkt van startniveau havo 4 via havo 5 en vwo 4–5 tot eindexamenniveau vwo 6. De zelfstandigheid, mechanistische diepgang en integratie van gegevens nemen per leerjaar toe. Dit is een didactische opbouw van BioScope, geen voorgeschreven jaarplanning.</p>' +
          '<div class="cb-cohort-grid">' + cohortCards + '</div></section>'
        : '<section class="cb-detail-section"><h4>Opbouw per leerjaar</h4>' +
          '<p class="cb-cohort-intro">De zes uitwerkingen zijn BioScope-didactische voorstellen. De SLO-kerndoelen schrijven geen vaste verdeling per schooljaar voor; stem de instap af op de voorkennis van je klas.</p>' +
          '<div class="cb-cohort-grid">' + cohortCards + '</div></section>') +
      '<section class="cb-detail-section"><h4>Bronnen en herkomst</h4>' + sourceLinks +
      (entry.sourceNote ? '<p class="cb-source-note">' + escapeHtml(entry.sourceNote) + '</p>' : '') +
      '</section>' +
      '<p class="cb-editorial-note">De context is een startpunt. De docent bepaalt zelf de uiteindelijke lesinhoud, opdracht en toetsing.</p>';
  }

  function render() {
    const visible = visibleEntries();
    if (!visible.some(entry => entry.id === selectedId)) selectedId = visible.length ? visible[0].id : null;
    renderResults(visible);
    renderDetail(visible.find(entry => entry.id === selectedId) || null);
  }

  resultsRoot.addEventListener("click", event => {
    const button = event.target.closest("[data-cb-select]");
    if (!button) return;
    selectedId = button.getAttribute("data-cb-select");
    render();
  });

  for (const control of [search, originFilter, levelFilter, purposeFilter, goalFilter, conceptFilter, cohortFilter, contextAreaFilter, syllabusPartFilter]) {
    control.addEventListener(control === search ? "input" : "change", render);
  }

  render();
  return { entries, refresh: render, getVisibleEntries: visibleEntries };
}
