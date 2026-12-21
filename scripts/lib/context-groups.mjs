/**
 * Groepeer contextfragmenten voor de oefenmodule.
 *
 * Nieuwe Examenverwerker-exports bevatten een expliciete context_group_id
 * en context_group_question_numbers. Oudere exports bevatten die metadata
 * niet; daarvoor blijft de historische groepering op overlappende vragen
 * intact.
 */
export function groupContextFragments(fragments) {
  const components = new Map();
  const hasExplicitContextGroups = fragments.some(fragment => fragment.contextGroupId);

  if (hasExplicitContextGroups) {
    fragments.forEach((fragment, index) => {
      const key = fragment.contextGroupId || "legacy-context-" + index;
      if (!components.has(key)) components.set(key, []);
      components.get(key).push(fragment);
    });
  } else {
    const parent = fragments.map((_, index) => index);
    const root = index => parent[index] === index
      ? index
      : (parent[index] = root(parent[index]));
    const join = (left, right) => {
      const leftRoot = root(left);
      const rightRoot = root(right);
      if (leftRoot !== rightRoot) parent[rightRoot] = leftRoot;
    };

    for (let left = 0; left < fragments.length; left++) {
      for (let right = left + 1; right < fragments.length; right++) {
        const questionSet = new Set(fragments[left].questionNumbers || []);
        if ((fragments[right].questionNumbers || []).some(number => questionSet.has(number))) {
          join(left, right);
        }
      }
    }

    fragments.forEach((fragment, index) => {
      const key = "legacy-context-" + root(index);
      if (!components.has(key)) components.set(key, []);
      components.get(key).push(fragment);
    });
  }

  return [...components.values()].map((items, originalIndex) => ({
    originalIndex,
    fragments: items.sort((a, b) => a.order - b.order),
    questionNumbers: [...new Set(items.flatMap(item =>
      item.contextGroupQuestionNumbers?.length
        ? item.contextGroupQuestionNumbers
        : (item.questionNumbers || [])
    ))].sort((a, b) => a - b)
  })).filter(group => group.questionNumbers.length > 0)
    .sort((a, b) => a.questionNumbers[0] - b.questionNumbers[0]);
}
