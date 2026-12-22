const NUMBER_WORDS = new Map([
  ["een", 1], ["twee", 2], ["drie", 3], ["vier", 4], ["vijf", 5],
  ["zes", 6], ["zeven", 7], ["acht", 8], ["negen", 9], ["tien", 10]
]);

function normalizeText(value) {
  return String(value ?? "")
    .toLocaleLowerCase("nl")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/\([^)]*\)/g, " ")
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim()
    .replace(/\s+/g, " ");
}

function answerMatchesOption(answerText, optionText) {
  const answer = normalizeText(String(answerText).split("/")[0]).split(" ").filter(Boolean);
  const option = normalizeText(optionText).split(" ").filter(Boolean);
  if (!answer.length || answer.length > option.length) return false;
  return answer.every((word, index) => {
    const candidate = option[index];
    return word === candidate || word === candidate.replace(/e$/, "") ||
      word.replace(/e$/, "") === candidate;
  });
}


/**
 * Resolve the number of items in a closed answer from the reviewed question
 * analysis. Historical overrides remain a fallback for older records that do
 * not contain an explicit range. If both sources exist, they must agree.
 */
export function resolveClosedAnswerItemCount({
  questionId,
  numberRange = null,
  numberRangeDetected = false,
  numberRangeSource = null,
  answerRange = undefined,
  answerText = "",
  reviewedOverride = null
} = {}) {
  const question = questionId || "onbekende gesloten vraag";

  let overrideCount = null;
  if (reviewedOverride !== null && reviewedOverride !== undefined) {
    if (!Number.isInteger(reviewedOverride) || reviewedOverride < 1 || reviewedOverride > 99) {
      throw new Error(
        question + ": de handmatig gecontroleerde hoeveelheid antwoordonderdelen is ongeldig."
      );
    }
    overrideCount = reviewedOverride;
  }

  // Backward compatibility: older mainline callers passed answerRange for a
  // reviewed explicit range. Keep accepting it, but never interpret 1-1 as
  // evidence because older records may contain that as an automatic default.
  let legacyRangeCount = null;
  if (answerRange !== undefined && answerRange !== null && String(answerRange).trim()) {
    const legacyRange = String(answerRange).trim().match(/^1\s*[-–—]\s*(\d{1,2})$/u);
    if (!legacyRange) {
      throw new Error(question + ": ongeldig gecontroleerd bereik van gesloten vraagonderdelen (" + answerRange + ").");
    }
    const last = Number(legacyRange[1]);
    if (!Number.isInteger(last) || last < 1 || last > 99) {
      throw new Error(question + ": ongeldig eindnummer in het bereik van gesloten vraagonderdelen.");
    }
    if (last > 1) legacyRangeCount = last;
  }

  // A teacher-reviewed count has highest priority over machine-derived ranges.
  // An older explicitly reviewed answerRange remains contradictory evidence
  // and must agree; the newer detector range is deliberately superseded.
  if (overrideCount !== null) {
    if (legacyRangeCount !== null && overrideCount !== legacyRangeCount) {
      throw new Error(question + ": het gecontroleerde vraagbereik wijkt af van de bestaande onderdeeloverride.");
    }
    return overrideCount;
  }

  // New 1.0 records store a detector provenance flag; older records may only
  // retain the source label. The default "standaard 1-1" is never trusted.
  const trustedRangeSource = numberRangeDetected === true ||
    ["PDF-tekst", "lokale OCR"].includes(String(numberRangeSource || ""));
  let detectedRangeCount = null;
  if (trustedRangeSource) {
    const detectedRange = String(numberRange ?? "").trim().match(/^(\d{1,2})\s*[-–—]\s*(\d{1,2})$/u);
    if (!detectedRange) {
      throw new Error(question + ": herkend nummerbereik is ongeldig (vraagbereik=" + String(numberRange ?? "ontbreekt") + ").");
    }
    const first = Number(detectedRange[1]);
    const last = Number(detectedRange[2]);
    if (first !== 1 || last < first || last > 99) {
      throw new Error(question + ": herkend nummerbereik moet vanaf 1 lopen (vraagbereik=" + numberRange + ").");
    }
    detectedRangeCount = last - first + 1;
  }

  if (legacyRangeCount !== null && detectedRangeCount !== null &&
      legacyRangeCount !== detectedRangeCount) {
    throw new Error(question + ": het oudere gecontroleerde bereik wijkt af van het expliciet herkende nummerbereik.");
  }
  const rangeCount = detectedRangeCount ?? legacyRangeCount;
  if (rangeCount !== null) return rangeCount;

  // A complete, sequential answer series in the official CV can independently
  // establish the number of items when older question-analysis evidence is absent.
  const lines = String(answerText ?? "").split(/\r?\n/).map(line => line.trim()).filter(Boolean);
  const numbered = lines.map(line => {
    const match = line.match(/^(\d{1,2})\s*(?:[.):]\s*|\s+)(.+?)\s*$/);
    return match ? Number(match[1]) : null;
  }).filter(Number.isInteger);

  let answerRowCount = null;
  if (numbered.length) {
    const unique = [...new Set(numbered)].sort((a, b) => a - b);
    const isComplete = unique.length === numbered.length &&
      unique[0] === 1 &&
      unique.every((value, index) => value === index + 1);
    if (isComplete) answerRowCount = unique.length;
  } else {
    const labelled = lines.filter(line => {
      const match = line.match(/^([^:]{1,50}):\s*(.+?)\s*$/);
      return match && !/^(aanvulling|toelichting|opmerking|let op)$/i.test(match[1].trim());
    });
    if (labelled.length === lines.length && labelled.length > 0) {
      answerRowCount = labelled.length;
    }
  }

  if (Number.isInteger(answerRowCount) && answerRowCount >= 1 && answerRowCount <= 99) {
    return answerRowCount;
  }

  throw new Error(
    question + ": geen expliciet vraagbereik of gecontroleerde override voor het aantal gesloten onderdelen " +
    "(vraagbereik=" + String(numberRange ?? answerRange ?? "ontbreekt") +
    ", bereik-herkend=" + String(numberRangeDetected === true) +
    ", bron=" + String(numberRangeSource ?? "niet opgeslagen") +
    ", herkende CV-antwoordeindregels=" + String(answerRowCount ?? "geen volledige reeks") + ")."
  );
}

function parseAnswerRows(answerText, itemCount) {
  const lines = String(answerText ?? "").split(/\r?\n/).map(line => line.trim()).filter(Boolean);
  const numbered = [];
  for (const line of lines) {
    const match = line.match(/^(\d{1,2})\s*(?:[.):]\s*|\s+)(.+?)\s*$/);
    if (!match) continue;
    const index = Number(match[1]);
    if (index >= 1 && index <= itemCount) numbered.push({index, label: "", answer: match[2].trim()});
  }
  if (numbered.length) {
    const byIndex = new Map(numbered.map(row => [row.index, row]));
    if (numbered.length !== itemCount || byIndex.size !== itemCount) {
      throw new Error("Antwoordsleutel bevat niet precies één antwoordregel per gesloten onderdeel.");
    }
    return {
      rows: Array.from({length: itemCount}, (_, index) => byIndex.get(index + 1)),
      labels: []
    };
  }

  const labelled = [];
  for (const line of lines) {
    const match = line.match(/^([^:]{1,50}):\s*(.+?)\s*$/);
    if (!match || /^(aanvulling|toelichting|opmerking|let op)$/i.test(match[1].trim())) continue;
    labelled.push({index: labelled.length + 1, label: match[1].trim(), answer: match[2].trim()});
  }
  if (labelled.length !== itemCount) {
    throw new Error("Antwoordsleutel bevat geen herkenbare nummering of labelreeks voor alle gesloten onderdelen.");
  }
  return {rows: labelled, labels: labelled.map(row => row.label)};
}

function resolveCorrectOptions(answerRows, options, questionId) {
  return answerRows.map((row, index) => {
    const matches = options.filter(option => answerMatchesOption(row.answer, option));
    if (matches.length !== 1) {
      throw new Error(questionId + ": antwoord onderdeel " + (index + 1) +
        " kan niet eenduidig worden gekoppeld aan de antwoordvorm (" + row.answer + ").");
    }
    return matches[0];
  });
}

function numberFromDutch(value) {
  const token = normalizeText(value).replace(/\s+(?:nummers?|onderdelen?)$/i, "").trim();
  if (/^\d+$/.test(token)) return Number(token);
  return NUMBER_WORDS.get(token) ?? null;
}

function parseExplicitScoreMap(answerText, itemCount, maxPoints, questionId) {
  const map = Array(itemCount + 1).fill(null);
  let ruleCount = 0;
  for (const line of String(answerText ?? "").split(/\r?\n/)) {
    const match = line.trim().match(/^indien\s+(.+?)\s+correct\s+(\d+)\s*$/i);
    if (!match) continue;
    ruleCount++;
    const condition = match[1].trim();
    const points = Number(match[2]);
    if (!Number.isInteger(points) || points < 0 || points > maxPoints) {
      throw new Error(questionId + ": ongeldige score in de CV-scoreverdeling.");
    }
    const lessThan = condition.match(/^minder\s+dan\s+(.+?)(?:\s+nummers?)?$/i);
    if (lessThan) {
      const threshold = numberFromDutch(lessThan[1]);
      if (!Number.isInteger(threshold)) throw new Error(questionId + ": onbekende grens in CV-scoreverdeling.");
      for (let count = 0; count < threshold && count <= itemCount; count++) map[count] = points;
      continue;
    }
    const values = condition.replace(/\s+nummers?$/i, "").split(/\s+of\s+/i);
    for (const value of values) {
      const count = numberFromDutch(value);
      if (!Number.isInteger(count) || count < 0 || count > itemCount) {
        throw new Error(questionId + ": onbekend aantal in CV-scoreverdeling (" + value + ").");
      }
      map[count] = points;
    }
  }
  if (!ruleCount) return null;
  if (map.some(value => !Number.isInteger(value))) {
    throw new Error(questionId + ": CV-scoreverdeling dekt niet ieder mogelijk aantal correcte onderdelen.");
  }
  if (map[itemCount] !== maxPoints) {
    throw new Error(questionId + ": volledig correct antwoord levert niet de maximumscore op.");
  }
  return map;
}

function validateScoreMap(map, itemCount, maxPoints, questionId) {
  if (!Array.isArray(map) || map.length !== itemCount + 1 ||
      map.some(value => !Number.isInteger(value) || value < 0 || value > maxPoints) ||
      map[itemCount] !== maxPoints) {
    throw new Error(questionId + ": ongeldige officiële scoreverdeling voor de gesloten vraag.");
  }
  return [...map];
}

/**
 * Resolve a closed-question key from its official CV answer text, checking
 * historical binary keys against the current answer text where one exists.
 * Every score map must come from an existing CvTE key, explicit score rules
 * in the CV text, or a separately reviewed CV-snippet override. Never guess
 * partial credit for a new question from its number of parts.
 */
export function resolveClosedAnswerGrading({
  questionId, answerText, answerForm, itemCount, maxPoints, legacyKey = null,
  reviewedScoreOverride = null
}) {
  const invalidFields = [];
  if (!questionId) invalidFields.push("vraag-ID");
  if (!Number.isInteger(itemCount) || itemCount < 1) invalidFields.push("aantal antwoordonderdelen");
  if (!Number.isInteger(maxPoints) || maxPoints < 1) invalidFields.push("maximumscore");
  if (invalidFields.length) {
    throw new Error(
      (questionId || "Gesloten vraag") + ": publicatie geblokkeerd; ontbreekt/ongeldig: " +
      invalidFields.join(", ") + " (aantal=" + String(itemCount) +
      ", maximumscore=" + String(maxPoints) + ")."
    );
  }
  const options = String(answerForm ?? "").split(/\s+\/\s+/).map(value => value.trim()).filter(Boolean);
  if (options.length < 2) throw new Error(questionId + ": gesloten antwoordvorm bevat onvoldoende opties.");

  const parsed = parseAnswerRows(answerText, itemCount);
  const parsedCorrect = resolveCorrectOptions(parsed.rows, options, questionId);
  let correctOptions = parsedCorrect;
  let keySource = "official-cv-answer-text";

  if (legacyKey) {
    if (options.length !== 2 || !Array.isArray(legacyKey.correct) ||
        legacyKey.correct.length !== itemCount ||
        !legacyKey.correct.every(value => value === "left" || value === "right")) {
      throw new Error(questionId + ": historische antwoordsleutel past niet bij de huidige gesloten antwoordvorm.");
    }
    const legacyCorrect = legacyKey.correct.map(value => options[value === "left" ? 0 : 1]);
    if (JSON.stringify(legacyCorrect) !== JSON.stringify(parsedCorrect)) {
      throw new Error(questionId + ": historische CV-antwoordsleutel wijkt af van de actuele antwoordtekst.");
    }
    correctOptions = legacyCorrect;
    keySource = "cvte-historical-binary-key";
  }

  const explicitScoreMap = parseExplicitScoreMap(answerText, itemCount, maxPoints, questionId);
  let scoreMap;
  let scoreSource;
  if (legacyKey) {
    scoreMap = validateScoreMap(legacyKey.scoreMap, itemCount, maxPoints, questionId);
    if (explicitScoreMap && JSON.stringify(explicitScoreMap) !== JSON.stringify(scoreMap)) {
      throw new Error(questionId + ": historische scoreverdeling wijkt af van expliciete CV-scorecriteria.");
    }
    scoreSource = "cvte-historical-binary-key";
  } else if (explicitScoreMap) {
    scoreMap = explicitScoreMap;
    scoreSource = "explicit-cv-score-criteria";
  } else if (reviewedScoreOverride) {
    if (reviewedScoreOverride.reviewed !== true ||
        reviewedScoreOverride.source !== "official-cv-snippet-reviewed" ||
        reviewedScoreOverride.itemCount !== itemCount ||
        reviewedScoreOverride.maxPoints !== maxPoints ||
        typeof reviewedScoreOverride.source_pdf !== "string" ||
        !/^https:\/\/www\.examenblad\.nl\/system\/files\//.test(reviewedScoreOverride.source_pdf) ||
        !Number.isInteger(reviewedScoreOverride.source_page) ||
        reviewedScoreOverride.source_page < 1 ||
        typeof reviewedScoreOverride.evidence !== "string" ||
        !reviewedScoreOverride.evidence.trim()) {
      throw new Error(questionId + ": CV-snippet-scoreoverride mist controleerbare officiële PDF-paginabron of past niet bij de vraag.");
    }
    scoreMap = validateScoreMap(reviewedScoreOverride.scoreMap, itemCount, maxPoints, questionId);
    scoreSource = reviewedScoreOverride.source;
  } else {
    throw new Error(questionId + ": geen gecontroleerde scoreverdeling; controleer het officiële CV-snippet.");
  }

  return {
    correctOptions,
    scoreMap,
    itemLabels: parsed.labels,
    keySource,
    scoreSource,
    ...(scoreSource === "official-cv-snippet-reviewed" ? {
      scoreEvidence: {
        sourcePdf: reviewedScoreOverride.source_pdf,
        page: reviewedScoreOverride.source_page
      }
    } : {})
  };
}
