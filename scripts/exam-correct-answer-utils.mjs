/**
 * Extract explicitly approved multiple-choice answers from the official CV text.
 * Keep parsing narrow: never infer a second correct option from unrelated letters
 * in explanatory prose. The standard answer remains first in the returned array.
 */
export function resolveCorrectAnswerLetters(answerText, answerKind) {
  const text = String(answerText ?? "");
  const primaryMatch = text.match(/^\s*([A-F])\s*(?:\n|$)/i);
  const primary = primaryMatch ? primaryMatch[1].toUpperCase() : null;
  if (answerKind !== "meerkeuze" || !primary) return [];

  const letters = [primary];
  // Explicit CV supplement wording: "naast antwoord D ook voor antwoord B ..."
  const additional = text.match(/naast\s+antwoord\s+([A-F])\s+ook\s+(?:voor\s+)?antwoord\s+([A-F])\b/i);
  if (additional) {
    const first = additional[1].toUpperCase();
    const second = additional[2].toUpperCase();
    if (first === primary && second !== primary) letters.push(second);
    else if (second === primary && first !== primary) letters.push(first);
  }
  return [...new Set(letters)];
}
