export const CLOUDFLARE_MODELS = Object.freeze({
  primary: "@cf/google/gemma-4-26b-a4b-it",
  verifier: "@cf/qwen/qwen3.8-27b"
});

export const REVIEW_LIMITS = Object.freeze({
  dailyEstimatedNeurons: 7000,
  maxQuestionsPerRun: 8,
  maxImagesPerQuestion: 8,
  maxOutputTokens: 1000,
  imageTokenReserve: 8192
});

export const REVIEWER_CHECKS = Object.freeze(["source_content", "taxonomy_or_table_index", "official_answer_alignment", "policy_and_uncertainty"]);

export function validateReviewerAttestation(verifier, question) {
  return verifier?.questionId === question.questionId &&
    verifier?.sourceFingerprint === question.sourceFingerprint &&
    verifier?.verdict === "pass" &&
    Array.isArray(verifier.issues) && verifier.issues.length === 0 &&
    typeof verifier.rationale === "string" && verifier.rationale.trim().length >= 40 &&
    Boolean(verifier.checks && REVIEWER_CHECKS.every(key => verifier.checks[key] === true));
}

export function sha256(value) {
  return createHash("sha256").update(value).digest("hex");
}

import { createHash } from "node:crypto";

export function extractResponseText(payload) {
  const result = payload?.result;
  if (typeof result?.response === "string") return result.response;
  if (typeof result?.choices?.[0]?.message?.content === "string") return result.choices[0].message.content;
  if (typeof payload?.choices?.[0]?.message?.content === "string") return payload.choices[0].message.content;
  throw new Error("Cloudflare AI response bevat geen herkenbare tekstuitvoer.");
}

export function parseJsonResponse(payload) {
  const raw = extractResponseText(payload).trim();
  const cleaned = raw.startsWith("```")
    ? raw.replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/, "")
    : raw;
  try {
    const value = JSON.parse(cleaned);
    if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error("JSON is geen object.");
    return value;
  } catch (error) {
    throw new Error("Modeluitvoer is geen geldig JSON-object: " + error.message);
  }
}

export function getAllowedImageUrl(url, { sourceCommit = null, expectedSha256 = null } = {}) {
  if (typeof url !== "string") return null;
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "https:" || parsed.hostname !== "raw.githubusercontent.com" ||
        parsed.username || parsed.password || parsed.port || parsed.hash) return null;
    const segments = parsed.pathname.split("/");
    if (segments[1] !== "aadpors" || segments[2] !== "biologie-in-ontwikkeling") return null;
    const expectedHash = /^[a-f0-9]{64}$/i.test(expectedSha256 || "") ? expectedSha256.toLowerCase() : null;
    if (/^[a-f0-9]{40}$/i.test(segments[3] || "")) {
      if (parsed.searchParams.size &&
          (parsed.searchParams.size !== 1 || parsed.searchParams.get("v") !== expectedHash)) return null;
    } else if (segments[3] === "main" &&
        /^[a-f0-9]{40}$/i.test(sourceCommit || "") &&
        expectedHash &&
        parsed.searchParams.size === 1 &&
        parsed.searchParams.get("v") === expectedHash) {
      // Generated answer-model snippets are built in the publication job and
      // referenced with a content-hash query. Pin them to the exact repository
      // commit checked out by this review run before passing them to a model.
      segments[3] = sourceCommit.toLowerCase();
    } else {
      return null;
    }
    parsed.pathname = segments.join("/");
    parsed.search = "";
    return parsed.toString();
  } catch {
    return null;
  }
}

export function collectQuestionImages(
  group,
  question,
  maxImages = REVIEW_LIMITS.maxImagesPerQuestion,
  { sourceCommit = null } = {}
) {
  const officialAnswerText = String(question?.officialAssessment?.answerText || "").trim();
  const needsAssessmentImage = officialAnswerText.length < 20;
  const candidates = [
    ...(group?.contextImages || []),
    ...(question?.questionImages || []),
    ...(needsAssessmentImage ? (question?.answerModelImages || []) : []),
    ...(needsAssessmentImage ? (question?.supplementImages || []) : [])
  ];
  // A text-only exam item is valid input. If the source bundle declares images,
  // however, every declared image must be reachable from the approved repository
  // origin; silently dropping a missing context/question image would corrupt review.
  if (candidates.length === 0) return { images: [], valid: true, reason: null, declaredImageCount: 0 };

  const seen = new Map();
  const images = [];
  for (const item of candidates) {
    const expectedSha256 = String(item?.sha256 || "").toLowerCase();
    const url = getAllowedImageUrl(item?.url, { sourceCommit, expectedSha256 });
    if (!url || !/^[a-f0-9]{64}$/i.test(expectedSha256)) {
      return { images: [], valid: false, reason: "inaccessible_or_unfingerprinted_source_image", declaredImageCount: candidates.length };
    }
    if (seen.has(url)) {
      if (seen.get(url) !== expectedSha256) {
        return { images: [], valid: false, reason: "duplicate_image_sha256_conflict", declaredImageCount: candidates.length };
      }
      continue;
    }
    seen.set(url, expectedSha256);
    images.push({
      url,
      kind: item.kind || "source_image",
      sha256: expectedSha256,
      contentType: item.contentType || null,
      sizeBytes: item.sizeBytes !== null && item.sizeBytes !== undefined && Number.isInteger(Number(item.sizeBytes))
        ? Number(item.sizeBytes)
        : null
    });
    if (images.length > maxImages) {
      return { images: [], valid: false, reason: "too_many_source_images", declaredImageCount: candidates.length };
    }
  }
  return { images, valid: true, reason: null, declaredImageCount: candidates.length };
}

export async function verifyQuestionImages(images, fetchImpl = globalThis.fetch, verifiedCache = new Map()) {
  if (!Array.isArray(images) || typeof fetchImpl !== "function" || !(verifiedCache instanceof Map)) {
    return { valid: false, retryable: false, reason: "invalid_image_verification_input" };
  }
  for (const image of images) {
    if (!/^[a-f0-9]{64}$/i.test(image?.sha256 || "")) {
      return { valid: false, retryable: false, reason: "source_image_missing_sha256" };
    }
    const cached = verifiedCache.get(image.url);
    if (cached) {
      if (cached.sha256 !== image.sha256.toLowerCase() ||
          (image.contentType && cached.contentType !== image.contentType) ||
          (image.sizeBytes !== null && image.sizeBytes !== cached.sizeBytes)) {
        return { valid: false, retryable: false, reason: "duplicate_image_metadata_conflict" };
      }
      continue;
    }
    let response;
    try {
      response = await fetchImpl(image.url, {
        method: "GET",
        headers: { Accept: "image/png,image/jpeg" },
        redirect: "follow",
        signal: AbortSignal.timeout(20_000)
      });
    } catch (error) {
      return {
        valid: false,
        retryable: true,
        reason: "source_image_fetch_failed",
        details: String(error?.message || error).slice(0, 240)
      };
    }
    if (response.status === 429 || response.status >= 500) {
      return { valid: false, retryable: true, reason: "source_image_fetch_temporary_failure" };
    }
    if (!response.ok) {
      return { valid: false, retryable: false, reason: "source_image_http_error_" + response.status };
    }
    const contentType = String(response.headers.get("content-type") || "").split(";", 1)[0].trim().toLowerCase();
    if (!["image/png", "image/jpeg"].includes(contentType) ||
        (image.contentType && contentType !== image.contentType)) {
      return { valid: false, retryable: false, reason: "source_image_content_type_mismatch" };
    }
    let bytes;
    try {
      bytes = Buffer.from(await response.arrayBuffer());
    } catch (error) {
      return {
        valid: false,
        retryable: true,
        reason: "source_image_body_read_failed",
        details: String(error?.message || error).slice(0, 240)
      };
    }
    if (!bytes.length || bytes.length > 1_000_000 ||
        (image.sizeBytes !== null && image.sizeBytes !== bytes.length)) {
      return { valid: false, retryable: false, reason: "source_image_size_mismatch" };
    }
    if (sha256(bytes) !== image.sha256.toLowerCase()) {
      return { valid: false, retryable: false, reason: "source_image_sha256_mismatch" };
    }
    verifiedCache.set(image.url, {
      sha256: image.sha256.toLowerCase(),
      contentType,
      sizeBytes: bytes.length
    });
  }
  return { valid: true, retryable: false, reason: null };
}

export function estimateNeuronReserve({ text, imageCount, maxOutputTokens = REVIEW_LIMITS.maxOutputTokens } = {}) {
  const inputTokens = Math.ceil(String(text || "").length / 3) +
    Math.max(0, Math.ceil(Number(imageCount || 0))) * REVIEW_LIMITS.imageTokenReserve;
  const primary = Math.ceil(inputTokens * 9091 / 1_000_000 + maxOutputTokens * 27273 / 1_000_000);
  // The verifier receives the primary model's JSON result as extra input.
  // Reserve up to the full primary output allowance for that second request.
  const verifierInputTokens = inputTokens + maxOutputTokens;
  const verifier = Math.ceil(verifierInputTokens * 40909 / 1_000_000 + maxOutputTokens * 290909 / 1_000_000);
  return Math.max(1, primary + verifier);
}

export function validateSyllabusResult(result, { question, taxonomy, specificationText, level: suppliedLevel }) {
  const errors = [];
  const level = suppliedLevel || (question?.rubric?.current?.framework_id?.startsWith("vwo-") ? "vwo" : "havo");
  const active = taxonomy?.levels?.[level]?.["2028"];
  if (!active || !Array.isArray(active.endterms)) errors.push("active_2028_taxonomy_missing");
  if (result?.questionId !== question?.questionId) errors.push("question_id_mismatch");
  if (result?.sourceFingerprint !== question?.sourceFingerprint) errors.push("source_fingerprint_mismatch");
  const current = result?.current;
  if (!current || typeof current !== "object") errors.push("current_mapping_missing");
  if (current && active) {
    const endterm = active.endterms.find(item => item.code === current.endterm_code);
    if (!endterm) errors.push("unknown_ce_2028_endterm_code");
    if (endterm && !endterm.concepts.includes(current.concept_code)) errors.push("unknown_concept_for_endterm");
    if (endterm && endterm.label !== current.endterm_label) errors.push("endterm_label_mismatch");
    if (endterm && ["A15", "A16"].includes(endterm.code) && level === "vwo") errors.push("vwo_a15_a16_source_inconsistency");
    if (String(current.rationale || "").trim().length < 20 || String(current.evidence || "").trim().length < 20) {
      errors.push("mapping_rationale_or_evidence_too_short");
    }
    const validateSpecificationAndMastery = (assignment, term, label) => {
      const specificationRef = String(assignment.specification_ref || "").trim();
      if (term.code.startsWith("A")) {
        if (specificationRef !== term.code) errors.push(label + "_invalid_skill_specification_ref");
        if (assignment.mastery_level !== "vaardigheid" || assignment.mastery_verb !== "n.v.t.") {
          errors.push(label + "_invalid_skill_mastery_fields");
        }
      } else {
        const match = specificationRef.match(/^([MOP]\d+\.\d+), specificatie (\d+)$/i);
        const conceptPrefix = String(assignment.concept_code || "").split(" ", 1)[0];
        const allowedConceptPrefixes = new Set((term.concepts || []).map(value => String(value).split(" ", 1)[0]));
        if (!match || !allowedConceptPrefixes.has(match?.[1]) || match?.[1] !== conceptPrefix) {
          errors.push(label + "_invalid_syllabus_specification_ref");
        }
        const levels = taxonomy?.rubriceringGuidance2028?.masteryLevels?.[level] || {};
        if (!Object.hasOwn(levels, assignment.mastery_level)) errors.push(label + "_invalid_mastery_level");
        else if (!levels[assignment.mastery_level].some(verb =>
          String(verb).toLowerCase() === String(assignment.mastery_verb || "").toLowerCase()
        )) errors.push(label + "_mastery_verb_not_in_syllabus_taxonomy");
      }
      if (!String(specificationText || "").toLowerCase().includes(specificationRef.toLowerCase())) {
        errors.push(label + "_specification_ref_not_found_in_official_syllabus_text");
      }
      if (String(assignment.rationale || "").trim().length < 20 || String(assignment.evidence || "").trim().length < 20) {
        errors.push(label + "_rationale_or_evidence_too_short");
      }
    };
    if (endterm) validateSpecificationAndMastery(current, endterm, "primary");
    if (!Array.isArray(current.additional_matches)) errors.push("additional_matches_not_array");
    else {
      if (current.additional_matches.length > 4) errors.push("too_many_additional_matches");
      const seen = new Set([current.endterm_code]);
      for (const [index, match] of current.additional_matches.entries()) {
        const extra = active.endterms.find(item => item.code === match.endterm_code);
        if (!extra || !extra.concepts.includes(match.concept_code)) {
          errors.push("invalid_additional_match");
          continue;
        }
        if (seen.has(extra.code)) errors.push("duplicate_additional_endterm");
        seen.add(extra.code);
        if (extra.label !== match.endterm_label) errors.push("additional_endterm_label_mismatch");
        if (level === "vwo" && ["A15", "A16"].includes(extra.code)) errors.push("vwo_a15_a16_source_inconsistency");
        validateSpecificationAndMastery(match, extra, "additional_" + (index + 1));
      }
    }
  }
  if (result?.status !== "ready") errors.push("model_did_not_return_ready_status");
  if (!Array.isArray(result?.uncertainties)) errors.push("syllabus_uncertainties_missing");
  else if (result.uncertainties.length > 0) errors.push("model_reported_syllabus_uncertainty");
  return { valid: errors.length === 0, errors };
}
export function validateBinasResult(result, { question, binasIndex }) {
  const errors = [];
  if (result?.questionId !== question?.questionId) errors.push("question_id_mismatch");
  if (result?.sourceFingerprint !== question?.sourceFingerprint) errors.push("source_fingerprint_mismatch");
  if (!["ready", "no_binas_needed", "control_required"].includes(result?.status)) errors.push("invalid_binas_status");
  if (!Array.isArray(result?.referenceTables)) errors.push("reference_tables_not_array");
  const known = new Set((binasIndex?.tables || []).map(item => item.table));
  for (const reference of result?.referenceTables || []) {
    if (!known.has(reference.table)) errors.push("unknown_binas_table_id");
    if (String(reference.rationale || "").trim().length < 20) errors.push("table_rationale_too_short");
  }
  if (!Array.isArray(result?.hints) || result.hints.length !== 2 ||
      result.hints.some((hint, index) => hint?.stage !== index + 1 || typeof hint.text !== "string" || !hint.text.trim())) {
    errors.push("exactly_two_ordered_hint_stages_required");
  } else if (result.hints.some(hint => hint.text.trim().length < 24)) {
    errors.push("hint_stage_too_short");
  }
  const combined = JSON.stringify(result || {}).toLowerCase();
  if (/(r2\.dev|workers\.dev|http)/i.test(combined)) errors.push("unexpected_url_in_binas_output");
  if (result?.status === "no_binas_needed" && (result.referenceTables || []).length) {
    errors.push("no_binas_status_with_table_references");
  }
  if (!Array.isArray(result?.uncertainties)) errors.push("binas_uncertainties_missing");
  else if (result.uncertainties.length > 0) errors.push("model_reported_binas_uncertainty");
  return { valid: errors.length === 0, errors };
}

export function reviewPrompts({ lane, question, group, taxonomy, binasIndex }) {
  const source = {
    questionId: question.questionId,
    sourceFingerprint: question.sourceFingerprint,
    exam: group.exam,
    context: group.context,
    currentRubric: question.rubric?.current || null,
    question: question.question,
    officialAssessment: question.officialAssessment,
    editorialNotes: question.editorialNotes,
    existingBiNaSResources: question.existingBiNaSResources,
    existingHints: question.preparedHints
  };
  if (lane === "syllabus") {
    const level = group.exam.level;
    const syllabus = taxonomy?.rubriceringGuidance2028?.specificationTextByLevel?.[level]?.content;
    const validCodes = taxonomy?.levels?.[level]?.["2028"]?.endterms || [];
    if (!syllabus || !validCodes.length) throw new Error("Actuele CvTE 2028-taxonomie ontbreekt voor " + level);
    return {
      system: [
        "Je bent een onafhankelijke inhoudsredacteur voor de BioScope-examenrubricering.",
        "Gebruik uitsluitend de meegeleverde CvTE-syllabus CE 2028 versie 2 voor het opgegeven niveau.",
        "Lees vraag, contextbeelden, officieel correctievoorschrift en aanvullingen samen.",
        "Kies exact één primaire eindterm en alleen aanvullende codes bij zelfstandige rechtstreeks getoetste handelingen.",
        "Gebruik geen SLO-indeling vanaf 2029 en geen uitsluitend-SE-onderdelen.",
        "Vwo A15/A16 heeft een broninconsistentie: wijs deze codes niet toe; geef control_required.",
        "Havo P4.4 blijft P4.4 met officiële crosswalk F2. Bedenk geen F2.4.",
        "Beheersingsniveau komt uit de specificatie, werkwoord uit de exacte kandidaat-specificatie, niet uit de vraagformulering.",
        "Geef uitsluitend JSON volgens het gevraagde schema. Verzin geen details. Bij twijfel: control_required."
      ].join("\n"),
      primary: {
        task: "Maak een detailrubricering aan de actieve CvTE-syllabus.",
        source,
        validEndterms: validCodes,
        officialSyllabusSpecificationText: syllabus,
        outputSchema: {
          status: "ready|control_required",
          questionId: question.questionId,
          sourceFingerprint: question.sourceFingerprint,
          current: {
            endterm_code: "exacte code uit validEndterms",
            endterm_label: "exact label uit validEndterms",
            concept_code: "exact concept uit deze eindterm",
            rationale: "minstens 20 tekens; inhoudelijke reden",
            specification_ref: "domein A: A-code; anders bijvoorbeeld O1.2, specificatie 1",
            mastery_level: "vaardigheid of exacte sleutel uit masteryLevels",
            mastery_verb: "n.v.t. voor domein A; anders exact toegestaan werkwoord",
            evidence: "minstens 20 tekens; concreet bewijs uit vraag/context/CV",
            additional_matches: [{
              endterm_code: "optionele tweede rechtstreeks getoetste eindterm",
              endterm_label: "exact label",
              concept_code: "exact concept",
              rationale: "minstens 20 tekens",
              specification_ref: "exacte specificatie",
              mastery_level: "exact niveau",
              mastery_verb: "exact toegestaan werkwoord",
              evidence: "minstens 20 tekens; concreet bewijs voor de aanvullende match",
              role: "waarom dit een zelfstandige tweede match is"
            }]
          },
          uncertainties: []
        }
      },
      reviewer: (primary) => ({
        task: "Voer eerst een eigen inhoudelijke beoordeling uit op basis van source, officiële syllabus, validEndterms en het correctievoorschrift; leid zelf de juiste code, specificatie, bewijs en beleidsstatus af voordat je proposedReview leest. Behandel proposedReview als een onbewezen kandidaat en niet als bron of autoriteit. Vergelijk je eigen afleiding daarna met proposedReview en probeer actief fouten of ontbrekende matches te vinden. Keur alleen goed als beide inhoudelijk overeenkomen en elke code en specificatie exact bestaat, de toetsing direct is, bewijs aansluit op CV en context, en geen CE/SE of havo/vwo-verwarring bestaat. Als je eigen beoordeling afwijkt of onzeker is: reject.",
        source,
        officialSyllabusSpecificationText: syllabus,
        validEndterms: validCodes,
        proposedReview: primary,
        outputSchema: { verdict: "pass|reject", questionId: question.questionId, sourceFingerprint: question.sourceFingerprint, checks: { source_content: true, taxonomy_or_table_index: true, official_answer_alignment: true, policy_and_uncertainty: true }, issues: [], rationale: "minstens 40 tekens met concrete bevindingen" }
      })
    };
  }
  if (lane === "binas") {
    const tables = (binasIndex?.tables || []).map(table => ({
      table: table.table,
      title: table.title,
      policies: table.policies,
      verifiedQuestionIds: table.verifiedQuestionIds,
      verificationStatus: table.verificationStatus
    }));
    return {
      system: [
        "Je bent een inhoudsredacteur voor BiNaS 7-hints in BioScope.",
        "De volledige BiNaS-PDF en de tabelpagina's zijn NIET beschikbaar in deze AI-run.",
        "Gebruik uitsluitend de meegeleverde eigen BioScope-tabelindex en bestaande metadata. Verzin nooit tabelnummers.",
        "Motiveer elke gekozen tabel met minstens 20 tekens eigen inhoudelijke reden.",
        "Een nieuwe tabelkoppeling is altijd een kandidaat en niet inhoudelijk gevalideerd tegen de originele pagina.",
        "Schrijf twee concrete Nederlandse hintstappen in eigen woorden (minstens 24 tekens per stap) die aansluiten op de vraag, context en officiële beoordeling.",
        "Kopieer geen BiNaS-tekst, waarden, afbeeldingen of andere beschermde tabelinhoud.",
        "Kies no_binas_needed alleen als geen tabel rechtstreeks iets toevoegt. Bij twijfel control_required.",
        "Geef uitsluitend JSON volgens het gevraagde schema."
      ].join("\n"),
      primary: {
        task: "Beoordeel of BiNaS 7 rechtstreeks nodig is en schrijf twee stapsgewijze hints.",
        source,
        tableIndex: tables,
        outputSchema: {
          status: "ready|no_binas_needed|control_required",
          questionId: question.questionId,
          sourceFingerprint: question.sourceFingerprint,
          referenceTables: [{ table: "bestaand tabel-ID", rationale: "minstens 20 tekens; eigen inhoudelijke reden waarom deze tabel rechtstreeks relevant is" }],
          hints: [{ stage: 1, text: "..." }, { stage: 2, text: "..." }],
          uncertainties: []
        }
      },
      reviewer: (primary) => ({
        task: "Beoordeel eerst source en tableIndex zelfstandig en bepaal zelf of BiNaS rechtstreeks nodig is en welke bekende tabel-ID eventueel relevant is, zonder proposedReview te volgen. Behandel proposedReview als een onbewezen kandidaat; vergelijk je eigen oordeel pas daarna met de voorgestelde koppeling en hints. Controleer expliciet: (1) vraag en context zijn correct gelezen, (2) iedere tabel-ID bestaat in tableIndex en past rechtstreeks bij de vraag, (3) hints sluiten aan op het officiële correctievoorschrift zonder het antwoord weg te geven, en (4) er wordt geen BiNaS-inhoud gekopieerd of beweerd dat de niet-beschikbare originele pagina is gecontroleerd. Zet alle vier checks alleen op true als je ze daadwerkelijk hebt uitgevoerd. Verwerp een niet-bestaand tabel-ID, een tabel die de vraag niet rechtstreeks helpt, hints die het antwoord weggeven, hints die BiNaS-tabelinhoud kopiëren of een onbewezen claim dat de originele BiNaS-pagina is gecontroleerd. De originele BiNaS-pagina is niet beschikbaar; erken die beperking. Als eigen beoordeling en kandidaat verschillen of onzeker zijn: reject.",
        source,
        tableIndex: tables,
        proposedReview: primary,
        outputSchema: {
          verdict: "pass|reject",
          questionId: question.questionId,
          sourceFingerprint: question.sourceFingerprint,
          checks: { source_content: true, taxonomy_or_table_index: true, official_answer_alignment: true, policy_and_uncertainty: true },
          issues: [],
          rationale: "minstens 40 tekens met concrete bevindingen"
        }
      })
    };
  }
  throw new Error("Onbekende review lane: " + lane);
}
