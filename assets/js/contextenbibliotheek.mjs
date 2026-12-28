const GOAL_META = Object.freeze({
  "29A": { parent: "29", title: "Vraagstukken", summary: "De leefomgeving verkennen en vraagstukken over natuur, gezondheid, veiligheid en duurzaamheid onderzoeken." },
  "29B": { parent: "29", title: "Denkwijzen", summary: "Redeneren met onder meer oorzaak en gevolg, vorm en functie, schaal, systemen, modellen, kringlopen en transport." },
  "29C": { parent: "29", title: "Werkwijzen", summary: "Onderzoeks- en ontwerpstappen toepassen, meten, waarnemingen interpreteren en conclusies onderbouwen." },
  "29D": { parent: "29", title: "Aard van natuurwetenschappen en technologie", summary: "Reflecteren op wetenschappelijke kennis, modellen, betrouwbaarheid, ethiek en de betekenis van wetenschap en technologie." },
  "29E": { parent: "29", title: "Veiligheid", summary: "Gevaren van natuurwetenschappelijke verschijnselen herkennen en passende voorzorgsmaatregelen en handelingen kennen." },
  "32A": { parent: "32", title: "Organismen", summary: "Bouw, werking en gebruik van bacteriën, schimmels, planten en dieren, van cellen tot orgaanstelsels." },
  "32B": { parent: "32", title: "Voortbestaan van leven op aarde", summary: "Levenscycli, voortplanting, genetica, evolutie, biodiversiteit en menselijke beïnvloeding van erfelijke eigenschappen." },
  "32C": { parent: "32", title: "Gezond leven", summary: "Leefstijl, lichamelijke en mentale gezondheid, ziekte, preventie, behandeling en de invloed van omgeving en keuzes." },
  "32D": { parent: "32", title: "Relationele en seksuele gezondheid", summary: "Seksuele ontwikkeling, diversiteit, gewenste relaties, consent, grenzen en sociale veiligheid." },
  "33A": { parent: "33", title: "Aarde", summary: "Veranderingen in geosfeer, atmosfeer, hydrosfeer en biosfeer en processen die het aardoppervlak vormen." },
  "33B": { parent: "33", title: "Weer, klimaat en water", summary: "Weer- en klimaatsystemen, klimaatverandering en de kwaliteit en beschikbaarheid van water." },
  "33C": { parent: "33", title: "Ecosystemen", summary: "Biotische en abiotische factoren, voedselrelaties, kringlopen, dynamisch evenwicht, successie en de afhankelijkheid van mensen van ecosystemen." }
});

const SUBDOMAIN_TO_GOALS = Object.freeze({
  A5: ["29C"],
  A7: ["29B"],
  A8: ["29C"],
  A9: ["29A", "29D"],
  A11: ["29B"],
  A12: ["29B", "33C"],
  A13: ["29B", "32B"],
  A14: ["29B", "33C"],
  A16: ["29D"],
  M1: ["32A"],
  M2: ["32A"],
  M3: ["32A"],
  M4: ["32A"],
  M7: ["32B"],
  M8: ["32B"],
  O1: ["32A"],
  O2: ["32A"],
  O3: ["32A", "32C"],
  O4: ["32A"],
  O5: ["32A"],
  O6: ["32A"],
  O8: ["32D"],
  O9: ["32B"],
  P1: ["33C"],
  P2: ["33C"],
  P3: ["33C"],
  P4: ["32B"],
  P5: ["32B", "33C"],
  P6: ["32B"]
});

const CONCEPT_TO_GOALS = Object.freeze({
  "M1.1 DNA": ["32B"],
  "M1.2 Eiwitsynthese": ["32A"],
  "M7.1 Erfelijke eigenschap": ["32B"],
  "M8.1 DNA": ["32B"],
  "M8.2 Mutatie": ["32B"],
  "M8.3 Recombinatie": ["32B"],
  "M8.4 Genetische variatie": ["32B"],
  "M8.4 Variatie": ["32B"],
  "O3.1 Afweer": ["32A", "32C"],
  "O8.1 Seksualiteit": ["32D"],
  "O9.1 Voortplanting": ["32B"],
  "P4.4 Soortvorming": ["32B"],
  "Ecologisch denken": ["29B", "33C"],
  "Evolutionair denken": ["29B", "32B"],
  "Vorm-functie denken": ["29B", "32A"],
  "Systeemdenken": ["29B", "33C"],
  "Modelvorming": ["29B"],
  "Onderzoeken": ["29C"],
  "Natuurwetenschappelijk instrumentarium": ["29C"],
  "Waarderen en oordelen": ["29A", "29D"],
  "Kennisontwikkeling en -toepassing": ["29D"]
});

function unique(values) {
  return Array.from(new Set((values || []).filter(value => value !== null && value !== undefined && String(value).trim() !== "")));
}

function sortedNumbers(values) {
  return unique(values).sort((a, b) => Number(a) - Number(b));
}

function addQuestion(target, number) {
  if (number !== null && number !== undefined) target.add(Number(number));
}

function getMappedMatches(question) {
  const current = question && question.classification && question.classification.programmes
    ? question.classification.programmes.current
    : null;
  if (!current) return [];
  const matches = [];
  if (current.status === "mapped") matches.push({ match: current, additional: false });
  for (const match of current.additional_matches || []) {
    if (match && match.status === "mapped") matches.push({ match, additional: true });
  }
  return matches;
}

function goalKeysForMatch(match, fallbackConcept) {
  const concept = match.concept_code || fallbackConcept || "";
  const keys = new Set();
  const specificGoals = CONCEPT_TO_GOALS[concept];
  const mappedGoals = specificGoals || SUBDOMAIN_TO_GOALS[match.endterm_code] || [];
  for (const key of mappedGoals) keys.add(key);
  return Array.from(keys).filter(key => GOAL_META[key]);
}

/**
 * Builds a context-first index from the published Examenverwerker dataset.
 * Kerndoel links are editorial signposts inferred from syllabus links, not an
 * official SLO/CvTE equivalence table.
 */
export function buildContextenbibliotheekEntries(dataset) {
  const questionsByGroup = new Map();
  for (const question of dataset && Array.isArray(dataset.questions) ? dataset.questions : []) {
    if (!question.contextGroupId) continue;
    if (!questionsByGroup.has(question.contextGroupId)) questionsByGroup.set(question.contextGroupId, []);
    questionsByGroup.get(question.contextGroupId).push(question);
  }

  const entries = [];
  for (const group of dataset && Array.isArray(dataset.contextGroups) ? dataset.contextGroups : []) {
    const linkedQuestions = questionsByGroup.get(group.id) || [];
    const themes = new Map();
    const concepts = new Map();
    const syllabusParts = new Map();
    const goals = new Map();

    for (const question of linkedQuestions) {
      const classification = question.classification || {};
      const current = classification.programmes && classification.programmes.current;
      const fallbackConcept = current && current.concept_code
        ? current.concept_code
        : classification.concept || "";
      const level = String(group.level || question.level || "").toLowerCase();
      if (classification.theme) {
        const themeKey = level + "|theme|" + classification.theme;
        if (!themes.has(themeKey)) themes.set(themeKey, {
          key: themeKey, level, label: classification.theme, questionNumbers: new Set()
        });
        addQuestion(themes.get(themeKey).questionNumbers, question.number);
      }

      if (fallbackConcept) {
        const conceptKey = level + "|concept|" + fallbackConcept;
        if (!concepts.has(conceptKey)) {
          concepts.set(conceptKey, {
            key: conceptKey,
            level,
            label: fallbackConcept,
            questionNumbers: new Set(),
            syllabusCodes: new Set()
          });
        }
        addQuestion(concepts.get(conceptKey).questionNumbers, question.number);
      }

      for (const item of getMappedMatches(question)) {
        const match = item.match;
        const matchLevel = String(group.level || question.level || "").toLowerCase();
        const conceptLabel = match.concept_code || fallbackConcept;
        if (conceptLabel) {
          const conceptKey = matchLevel + "|concept|" + conceptLabel;
          if (!concepts.has(conceptKey)) {
            concepts.set(conceptKey, {
              key: conceptKey,
              level: matchLevel,
              label: conceptLabel,
              questionNumbers: new Set(),
              syllabusCodes: new Set()
            });
          }
          addQuestion(concepts.get(conceptKey).questionNumbers, question.number);
        }

        if (match.endterm_code) {
          const frameworkId = match.framework_id || (matchLevel + "-current-ce-2028");
          const partKey = matchLevel + "|" + frameworkId + "|" + match.endterm_code;
          if (!syllabusParts.has(partKey)) {
            syllabusParts.set(partKey, {
              key: partKey,
              level: matchLevel,
              frameworkId,
              code: match.endterm_code,
              label: match.endterm || match.endterm_code,
              officialCodes: new Set(),
              specificationRefs: new Set(),
              conceptLabels: new Set(),
              questionNumbers: new Set(),
              includesAdditionalMatch: false
            });
          }
          const part = syllabusParts.get(partKey);
          for (const code of match.official_codes || []) part.officialCodes.add(code);
          if (match.specification_ref) part.specificationRefs.add(match.specification_ref);
          if (conceptLabel) part.conceptLabels.add(conceptLabel);
          addQuestion(part.questionNumbers, question.number);
          if (item.additional) part.includesAdditionalMatch = true;
          if (conceptLabel && concepts.has(matchLevel + "|concept|" + conceptLabel)) {
            concepts.get(matchLevel + "|concept|" + conceptLabel).syllabusCodes.add(match.endterm_code);
          }
        }

        for (const key of goalKeysForMatch(match, fallbackConcept)) {
          if (!goals.has(key)) {
            const meta = GOAL_META[key];
            goals.set(key, {
              key,
              parent: meta.parent,
              title: meta.title,
              summary: meta.summary,
              questionNumbers: new Set(),
              syllabusCodes: new Set(),
              evidenceConcepts: new Set()
            });
          }
          const goal = goals.get(key);
          addQuestion(goal.questionNumbers, question.number);
          if (match.endterm_code) goal.syllabusCodes.add(match.endterm_code);
          if (conceptLabel) goal.evidenceConcepts.add(conceptLabel);
        }
      }
    }

    const questionIds = unique(
      Array.isArray(group.questionIds) && group.questionIds.length
        ? group.questionIds
        : linkedQuestions.map(question => question.id)
    );
    const entry = {
      id: group.id,
      group,
      title: group.title || "Naamloze context",
      level: String(group.level || "").toLowerCase(),
      year: Number(group.year) || null,
      period: Number(group.period) || null,
      questionIds,
      questionCount: questionIds.length || linkedQuestions.length,
      fragmentCount: Array.isArray(group.fragments) ? group.fragments.length : 0,
      sourcePages: sortedNumbers(group.sourcePages || []),
      themes: Array.from(themes.values()).map(item => ({
        ...item,
        questionNumbers: sortedNumbers(Array.from(item.questionNumbers))
      })).sort((a, b) => a.label.localeCompare(b.label, "nl")),
      concepts: Array.from(concepts.values()).map(item => ({
        ...item,
        questionNumbers: sortedNumbers(Array.from(item.questionNumbers)),
        syllabusCodes: Array.from(item.syllabusCodes).sort()
      })).sort((a, b) => a.label.localeCompare(b.label, "nl")),
      syllabusParts: Array.from(syllabusParts.values()).map(item => ({
        ...item,
        officialCodes: Array.from(item.officialCodes).sort(),
        specificationRefs: Array.from(item.specificationRefs).sort(),
        conceptLabels: Array.from(item.conceptLabels).sort((a, b) => a.localeCompare(b, "nl")),
        questionNumbers: sortedNumbers(Array.from(item.questionNumbers))
      })).sort((a, b) => (a.code + a.label).localeCompare(b.code + b.label, "nl")),
      kerndoelen: Array.from(goals.values()).map(item => ({
        ...item,
        questionNumbers: sortedNumbers(Array.from(item.questionNumbers)),
        syllabusCodes: Array.from(item.syllabusCodes).sort(),
        evidenceConcepts: Array.from(item.evidenceConcepts).sort((a, b) => a.localeCompare(b, "nl"))
      })).sort((a, b) => a.key.localeCompare(b.key, "nl"))
    };

    const searchable = [
      entry.title, group.description, group.examId, entry.level, entry.year, entry.period,
      ...entry.themes.map(item => item.label),
      ...entry.concepts.map(item => item.label),
      ...entry.syllabusParts.flatMap(item => [item.code, item.label, item.officialCodes.join(" "), item.specificationRefs.join(" ")]),
      ...entry.kerndoelen.flatMap(item => [item.key, item.title, item.summary])
    ];
    entry.searchText = searchable.filter(Boolean).join(" ").toLocaleLowerCase("nl");
    entries.push(entry);
  }

  return entries.sort((a, b) => {
    const yearDifference = (b.year || 0) - (a.year || 0);
    if (yearDifference) return yearDifference;
    const levelDifference = a.level.localeCompare(b.level, "nl");
    if (levelDifference) return levelDifference;
    return a.title.localeCompare(b.title, "nl");
  });
}

function escapeHtml(value) {
  return String(value === null || value === undefined ? "" : value).replace(/[&<>"']/g, character => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[character]);
}

function displayLevel(level) {
  if (level === "havo") return "HAVO";
  if (level === "vwo") return "VWO";
  return level ? level.toUpperCase() : "Niveau onbekend";
}

function uniqueOptions(entries, key, label) {
  const options = new Map();
  for (const entry of entries) {
    for (const item of entry[key] || []) {
      const value = item.key;
      if (!options.has(value)) options.set(value, label(entry, item));
    }
  }
  return Array.from(options.entries())
    .map(([value, text]) => ({ value, label: text }))
    .sort((a, b) => a.label.localeCompare(b.label, "nl"));
}

function fillSelect(select, placeholder, options) {
  const selected = select.value;
  select.innerHTML = '<option value="">' + escapeHtml(placeholder) + '</option>' +
    options.map(option => '<option value="' + escapeHtml(option.value) + '">' + escapeHtml(option.label) + '</option>').join("");
  if (options.some(option => option.value === selected)) select.value = selected;
}

function formatQuestionNumbers(numbers) {
  if (!numbers || !numbers.length) return "geen vraagkoppeling";
  return "vraag " + numbers.join(", ");
}

export function mountContextenbibliotheek(options) {
  const root = options && options.root;
  if (!root) return { entries: [] };

  const entries = buildContextenbibliotheekEntries(options.dataset || {});
  const search = root.querySelector("#cb-filter-search");
  const levelFilter = root.querySelector("#cb-filter-level");
  const themeFilter = root.querySelector("#cb-filter-theme");
  const conceptFilter = root.querySelector("#cb-filter-concept");
  const goalFilter = root.querySelector("#cb-filter-goal");
  const syllabusFilter = root.querySelector("#cb-filter-syllabus");
  const resultsRoot = root.querySelector("#cb-context-results");
  const detailRoot = root.querySelector("#cb-context-detail");
  const resultCount = root.querySelector("#cb-library-count");

  if (!search || !levelFilter || !themeFilter || !conceptFilter || !goalFilter || !syllabusFilter || !resultsRoot || !detailRoot || !resultCount) {
    return { entries };
  }

  fillSelect(levelFilter, "Alle niveaus", [
    { value: "havo", label: "HAVO" },
    { value: "vwo", label: "VWO" }
  ]);
  fillSelect(themeFilter, "Alle thema's", uniqueOptions(entries, "themes", (entry, item) => displayLevel(entry.level) + " · " + item.label));
  fillSelect(conceptFilter, "Alle concepten", uniqueOptions(entries, "concepts", (entry, item) => displayLevel(entry.level) + " · " + item.label));
  const goalOptions = uniqueOptions(entries, "kerndoelen", (entry, item) => "Deelkerndoel " + item.key + " · " + item.title);
  const parentGoalOptions = unique(entries.flatMap(entry => entry.kerndoelen.map(item => item.parent)))
    .map(parent => ({ value: "parent:" + parent, label: "Kerndoel " + parent }));
  fillSelect(goalFilter, "Alle kerndoelen", goalOptions.concat(parentGoalOptions).sort((a, b) => a.label.localeCompare(b.label, "nl")));
  fillSelect(syllabusFilter, "Alle syllabusonderdelen", uniqueOptions(entries, "syllabusParts", (entry, item) => displayLevel(item.level) + " · " + item.label));

  let selectedId = null;

  function visibleEntries() {
    const term = String(search.value || "").trim().toLocaleLowerCase("nl");
    const level = levelFilter.value;
    const theme = themeFilter.value;
    const concept = conceptFilter.value;
    const goal = goalFilter.value;
    const syllabus = syllabusFilter.value;
    return entries.filter(entry => {
      if (level && entry.level !== level) return false;
      if (theme && !entry.themes.some(item => item.key === theme)) return false;
      if (concept && !entry.concepts.some(item => item.key === concept)) return false;
      if (goal) {
        if (goal.startsWith("parent:")) {
          const parent = goal.slice("parent:".length);
          if (!entry.kerndoelen.some(item => item.parent === parent)) return false;
        } else if (!entry.kerndoelen.some(item => item.key === goal)) {
          return false;
        }
      }
      if (syllabus && !entry.syllabusParts.some(item => item.key === syllabus)) return false;
      if (term && !entry.searchText.includes(term)) return false;
      return true;
    });
  }

  function renderResults(visible) {
    resultCount.textContent = visible.length + " van " + entries.length + " contexten";
    if (!visible.length) {
      resultsRoot.innerHTML = '<p class="cb-empty">Geen contexten gevonden. Pas de filters of zoekterm aan.</p>';
      return;
    }
    resultsRoot.innerHTML = visible.map(entry => {
      const tags = [];
      for (const part of entry.syllabusParts.slice(0, 2)) tags.push('<span class="cb-tag">' + escapeHtml(part.code + " · " + part.label.replace(part.code + " · ", "")) + '</span>');
      for (const goal of entry.kerndoelen.slice(0, 2)) tags.push('<span class="cb-tag cb-tag-goal">' + escapeHtml(goal.key) + '</span>');
      const cardLabels = entry.themes.slice(0, 1).map(item => "Thema: " + item.label)
        .concat(entry.concepts.slice(0, 2).map(item => item.label));
      const more = cardLabels.length > 0
        ? '<p class="cb-card-concepts">' + escapeHtml(cardLabels.join(" · ")) + (entry.concepts.length > 2 ? " +" + (entry.concepts.length - 2) : "") + '</p>'
        : '<p class="cb-card-concepts">Nog geen thema of concept gekoppeld</p>';
      const metadata = displayLevel(entry.level) + (entry.year ? " · " + entry.year : "") + (entry.period ? " · tijdvak " + entry.period : "");
      return '<button type="button" class="cb-context-card' + (entry.id === selectedId ? ' is-selected' : '') + '" data-cb-select="' + escapeHtml(entry.id) + '" aria-pressed="' + String(entry.id === selectedId) + '" data-tip="Selecteer deze context om de fragmenten en curriculumkoppelingen te bekijken.">' +
        '<span class="cb-card-main"><strong>' + escapeHtml(entry.title) + '</strong><span class="cb-card-meta">' + escapeHtml(metadata) + ' · ' + entry.fragmentCount + ' fragmenten · ' + entry.questionCount + ' vragen</span>' +
        more + '<span class="cb-card-tags">' + tags.join("") + '</span></span><span class="cb-card-arrow" aria-hidden="true">›</span></button>';
    }).join("");
  }

  function renderDetail(entry) {
    if (!entry) {
      detailRoot.innerHTML = '<div class="cb-empty-state"><h3>Selecteer een context</h3><p>De contextfragmenten en de inhoudelijke koppelingen verschijnen hier.</p></div>';
      return;
    }
    const group = entry.group || {};
    const source = (group.examId || "Examenbron onbekend").replace(/-/g, " ");
    const goalHtml = entry.kerndoelen.length
      ? '<section class="cb-detail-section"><h4>Inhoudelijke aanknopingspunten bij SLO-kerndoelen</h4>' + entry.kerndoelen.map(goal =>
          '<article class="cb-goal-row"><strong>Kerndoel ' + escapeHtml(goal.key) + ' · ' + escapeHtml(goal.title) + '</strong><p>' + escapeHtml(goal.summary) + '</p><small>Onderbouwd via: ' + escapeHtml(goal.evidenceConcepts.join(", ")) + '</small></article>'
        ).join("") + '</section>'
      : '<section class="cb-detail-section"><h4>SLO-kerndoelen</h4><p class="cb-muted">Voor deze context is nog geen inhoudelijk aanknopingspunt afgeleid.</p></section>';
    const themeHtml = entry.themes.length
      ? '<div class="cb-tag-row">' + entry.themes.map(item => '<span class="cb-tag">' + escapeHtml(item.label) + '</span>').join("") + '</div>'
      : '<p class="cb-muted">Geen BioScope-thema gekoppeld.</p>';
    const conceptHtml = entry.concepts.length
      ? '<div class="cb-tag-row">' + entry.concepts.map(item => '<span class="cb-tag">' + escapeHtml(item.label) + '</span>').join("") + '</div>'
      : '<p class="cb-muted">Geen conceptkoppeling beschikbaar.</p>';
    const syllabusHtml = entry.syllabusParts.length
      ? '<div class="cb-syllabus-list">' + entry.syllabusParts.map(part =>
          '<div class="cb-syllabus-item"><strong>' + escapeHtml(displayLevel(part.level) + " · " + part.label) + '</strong>' +
          (part.officialCodes.length ? '<small>Officiële code: ' + escapeHtml(part.officialCodes.join(", ")) + '</small>' : '') +
          (part.specificationRefs.length ? '<small>Specificatie: ' + escapeHtml(part.specificationRefs.join("; ")) + '</small>' : '') +
          '<small>' + escapeHtml(formatQuestionNumbers(part.questionNumbers)) + '</small></div>'
        ).join("") + '</div>'
      : '<p class="cb-muted">Geen syllabusonderdeel gekoppeld.</p>';
    const fragments = (Array.isArray(group.fragments) ? group.fragments : []).slice().sort((a, b) => Number(a.order || 0) - Number(b.order || 0));
    const fragmentHtml = fragments.map((fragment, index) => {
      const url = fragment.imageUrl || fragment.url || "";
      const safeUrl = /^https:\/\//i.test(url) ? url : "";
      if (!safeUrl) return "";
      const title = fragment.title || "Contextfragment " + (index + 1);
      const page = fragment.pageNumber ? " · examenpagina " + fragment.pageNumber : "";
      return '<a class="cb-fragment" href="' + escapeHtml(safeUrl) + '" target="_blank" rel="noopener noreferrer" title="Open fragment op volledige grootte" data-tip="Open dit examenfragment op ware grootte in een nieuw tabblad.">' +
        '<span>' + escapeHtml(title + page) + '</span><img src="' + escapeHtml(safeUrl) + '" alt="' + escapeHtml(title) + '" loading="lazy"></a>';
    }).join("");
    const pageMeta = entry.sourcePages.length ? " · examenpagina's " + entry.sourcePages.join(", ") : "";
    const questionNumbers = Array.isArray(group.questionNumbers) ? group.questionNumbers : [];
    const numberMeta = questionNumbers.length ? " · vragen " + questionNumbers.join(", ") : "";
    detailRoot.innerHTML =
      '<div class="cb-detail-head"><p class="cb-eyebrow">Contextbron</p><h3>' + escapeHtml(entry.title) + '</h3>' +
      '<p class="cb-detail-meta">' + escapeHtml(displayLevel(entry.level) + " · " + (entry.year || "jaar onbekend") + (entry.period ? " · tijdvak " + entry.period : "") + " · " + source + pageMeta + numberMeta) + '</p></div>' +
      '<section class="cb-detail-section"><h4>BioScope-thema</h4>' + themeHtml + '</section>' +
      '<section class="cb-detail-section"><h4>Concepten en deelconcepten</h4>' + conceptHtml + '</section>' +
      '<section class="cb-detail-section"><h4>Syllabusonderdelen</h4>' + syllabusHtml + '</section>' +
      goalHtml +
      '<section class="cb-detail-section"><h4>Contextfragmenten</h4>' + (fragmentHtml || '<p class="cb-muted">Voor deze context zijn geen bronfragmentafbeeldingen beschikbaar.</p>') + '</section>' +
      '<div class="cb-detail-actions"><button type="button" class="btn primary" id="cb-use-questions" data-tip="Open Oefensets examenopgaven met de vragen uit deze context alvast geselecteerd."' + (entry.questionIds.length ? "" : " disabled") + '>Voeg bijbehorende examenvragen toe aan oefenset</button></div>';
    const useButton = detailRoot.querySelector("#cb-use-questions");
    if (useButton && typeof options.onUseContextQuestions === "function") {
      useButton.addEventListener("click", () => options.onUseContextQuestions(entry.id, entry.questionIds.slice()));
    } else if (useButton) {
      useButton.disabled = true;
    }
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
  for (const control of [search, levelFilter, themeFilter, conceptFilter, goalFilter, syllabusFilter]) {
    control.addEventListener(control === search ? "input" : "change", render);
  }

  render();
  return {
    entries,
    refresh: render,
    getVisibleEntries: visibleEntries
  };
}
