/**
 * Normalize a server-confirmed, unconditional score correction for publication.
 * Only reviewed overrides stored by the Examenverwerker are accepted.
 */
export function getUnconditionalScoreOverride(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return null;
  const points = value.score_points;
  if (
    value.action !== "score_override" ||
    value.award !== "always" ||
    value.confidence !== "explicit" ||
    !Number.isInteger(points) ||
    points < 0 ||
    points > 20
  ) {
    return null;
  }
  return {
    award: "always",
    scorePoints: points,
    source: typeof value.source === "string" ? value.source : "",
    evidence: typeof value.evidence === "string" ? value.evidence : ""
  };
}

/** The effective CV maximum follows the confirmed unconditional supplement rule. */
export function resolveEffectiveCvMaxPoints(answer, scoreOverride = null) {
  if (scoreOverride?.award === "always") return scoreOverride.scorePoints;
  return answer?.cv_max_points ?? null;
}

/**
 * The confirmed correction is the effective exam maximum score.
 * Without one, preserve the established opgaven/CV fallback order.
 */
export function resolveQuestionMaxPoints(analysis, answer, scoreOverride = null) {
  if (scoreOverride?.award === "always") return scoreOverride.scorePoints;
  return analysis?.max_points ?? answer?.opgaven_max_points ?? answer?.cv_max_points ?? null;
}
