export function applyExamProgrammeRubricOverrides(rubric, overrides) {
  if (!rubric || !Array.isArray(rubric.questions) ||
      overrides?.schemaVersion !== 1 || !Array.isArray(overrides.corrections)) {
    throw new Error("Ongeldige CE-programmarubricering of correctiebron.");
  }
  const questions = new Map(rubric.questions.map(question => [question.id, question]));
  const seen = new Set();
  for (const correction of overrides.corrections) {
    const key = [
      correction.question_id,
      correction.target,
      correction.endterm_code || "current"
    ].join(":");
    if (seen.has(key)) throw new Error("Dubbele CE-rubriceringscorrectie: " + key);
    seen.add(key);
    const question = questions.get(correction.question_id);
    if (!question?.current) throw new Error("CE-rubriceringscorrectie verwijst naar onbekende vraag: " + key);
    let target;
    if (correction.target === "current") {
      target = question.current;
    } else if (correction.target === "additional" && typeof correction.endterm_code === "string") {
      target = (question.current.additional_matches || [])
        .find(match => match.endterm_code === correction.endterm_code);
    } else {
      throw new Error("Onbekend doel voor CE-rubriceringscorrectie: " + key);
    }
    if (!target) throw new Error("CE-rubriceringsdoel ontbreekt: " + key);
    const alreadyApplied =
      target.mastery_level === correction.mastery_level &&
      String(target.mastery_verb || "").toLowerCase() === String(correction.mastery_verb || "").toLowerCase();
    if (alreadyApplied) continue;
    if (target.mastery_level !== correction.expected_before?.mastery_level ||
        String(target.mastery_verb || "").toLowerCase() !==
          String(correction.expected_before?.mastery_verb || "").toLowerCase()) {
      throw new Error("CE-rubriceringscorrectie weigert onverwachte bronwaarde: " + key);
    }
    if (!correction.reason || typeof correction.reason !== "string" ||
        !correction.mastery_level || !correction.mastery_verb) {
      throw new Error("CE-rubriceringscorrectie mist motivering of nieuwe mastery-combinatie: " + key);
    }
    target.mastery_level = correction.mastery_level;
    target.mastery_verb = correction.mastery_verb;
  }
  return rubric;
}
