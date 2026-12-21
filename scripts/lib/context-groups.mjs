/**
 * Groepeer contextfragmenten voor de oefenmodule.
 *
 * Nieuwe Examenverwerker-exports bevatten een expliciete context_group_id
 * en context_group_question_numbers. Een selectie die binnen zo'n expliciete
 * groep handmatig is aangevuld, kan zelf nog geen group-ID hebben. Die losse
 * fragmenten worden aan precies één passende expliciete groep gekoppeld.
 * Oudere exports zonder expliciete IDs behouden de historische groepering
 * op overlappende vragen.
 */
export function groupContextFragments(fragments) {
  const components = new Map();
  const explicitGroups = fragments.filter(fragment => fragment.contextGroupId);
  const explicitGroupIds = new Set(explicitGroups.map(fragment => fragment.contextGroupId));

  if (explicitGroups.length) {
    for (const fragment of explicitGroups) {
      const key = fragment.contextGroupId;
      if (!components.has(key)) components.set(key, []);
      components.get(key).push(fragment);
    }

    fragments.forEach((fragment, index) => {
      if (fragment.contextGroupId) return;

      const questionNumbers = new Set(fragment.questionNumbers || []);
      const overlappingGroups = [...explicitGroupIds].map(key => [key, components.get(key)]).filter(([, items]) => {
        const groupQuestions = new Set(items.flatMap(item =>
          item.contextGroupQuestionNumbers?.length
            ? item.contextGroupQuestionNumbers
            : (item.questionNumbers || [])
        ));
        return [...questionNumbers].some(number => groupQuestions.has(number));
      });

      let targetGroup = null;
      if (overlappingGroups.length === 1) {
        targetGroup = overlappingGroups[0][0];
      } else if (overlappingGroups.length > 1) {
        const anchor = Number(fragment.pageAnchorQuestionNumber);
        const anchorGroups = Number.isInteger(anchor)
          ? overlappingGroups.filter(([, items]) => items.some(item =>
              (item.contextGroupQuestionNumbers?.length
                ? item.contextGroupQuestionNumbers
                : (item.questionNumbers || [])
              ).includes(anchor)
            ))
          : [];
        if (anchorGroups.length === 1) {
          targetGroup = anchorGroups[0][0];
        } else {
          throw new Error(
            "Contextfragment '" + (fragment.id || index + 1) +
            "' overlapt meerdere expliciete contextgroepen; controleer de handmatige contextkoppeling."
          );
        }
      }

      // Een contextfragment zonder overlap met een expliciete groep is een
      // afzonderlijke context, niet een reden om andere groepen samen te voegen.
      const key = targetGroup || "legacy-context-" + index;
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
