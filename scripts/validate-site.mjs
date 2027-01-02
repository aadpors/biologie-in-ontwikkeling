import fs from 'node:fs';
import assert from 'node:assert/strict';
import { PUBLICATION_LOGIC_REVISION } from './exam-publication-revision.mjs';
import { firstOfficialMasteryPair, officialSpecificationStatement } from './cloudflare-content-review-utils.mjs';

const html = fs.readFileSync('bibliotheek.html', 'utf8');
const bioscopeHome = fs.readFileSync('index.html', 'utf8');
const examPage = fs.readFileSync('examenoefenen.html', 'utf8');
const assessmentPage = fs.readFileSync('toetsen.html', 'utf8');
const contextLibraryPage = fs.readFileSync('contextenbibliotheek.html', 'utf8');
const contextLibraryModule = fs.readFileSync('assets/js/contextenbibliotheek.mjs', 'utf8');
const contextLibraryData = JSON.parse(fs.readFileSync('assets/data/contextenbibliotheek.json', 'utf8'));
const sharedPracticePage = fs.readFileSync('gedeelde-oefenset.html', 'utf8');
const practiceSetReportPage = fs.readFileSync('oefenset-rapportage.html', 'utf8');
const adminPage = fs.readFileSync('beheer/index.html', 'utf8');
const publications = JSON.parse(fs.readFileSync('publicaties.json', 'utf8'));
// BioScope: validate the growing normalized dataset built from published Examenverwerker exams.
const sourceDataset = JSON.parse(fs.readFileSync('exam-data/bioscope-examenoefenen.json', 'utf8'));
const sourceTotals = sourceDataset.totals || {};
const officialContextTitles = JSON.parse(fs.readFileSync('scripts/exam-context-titles.json', 'utf8'));
const programmeTaxonomy = JSON.parse(fs.readFileSync('examenverwerker/0.19/rubricering-taxonomy.json', 'utf8'));
const programmeRubricOverrides = JSON.parse(fs.readFileSync('scripts/exam-programme-rubricering-overrides.json', 'utf8'));
const programmeOverridesByQuestion = new Map((programmeRubricOverrides.corrections || []).map(item => [
  [item.question_id, item.target, item.endterm_code || 'current'].join(':'), item
]));
for (const question of sourceDataset.questions || []) {
  const current = question.classification?.programmes?.current;
  if (!current) continue;
  const idMatch = String(question.id || '').match(/^(havo|vwo)-(20\d{2})-t([1-3])-q(\d{1,2})$/);
  const rubricQuestionId = idMatch
    ? (idMatch[1] === 'havo' ? 'ha' : 'vw') + idMatch[2].slice(-2) +
      't' + idMatch[3] + '-q' + String(Number(idMatch[4])).padStart(2, '0')
    : null;
  if (!rubricQuestionId) continue;
  const corrections = [
    programmeOverridesByQuestion.get([rubricQuestionId, 'current', 'current'].join(':')),
    ...(current.additional_matches || []).map(match =>
      programmeOverridesByQuestion.get([rubricQuestionId, 'additional', match.endterm_code].join(':'))
    )
  ].filter(Boolean);
  for (const correction of corrections) {
    const target = correction.target === 'current'
      ? current
      : (current.additional_matches || []).find(match => match.endterm_code === correction.endterm_code);
    if (!target) throw new Error('CE-rubriceringscorrectie verwijst naar een ontbrekende datasetkoppeling: ' + question.id);
    const alreadyApplied = target.mastery_level === correction.mastery_level &&
      String(target.mastery_verb || '').toLowerCase() === String(correction.mastery_verb || '').toLowerCase();
    if (alreadyApplied) continue;
    if (target.mastery_level !== correction.expected_before?.mastery_level ||
        String(target.mastery_verb || '').toLowerCase() !== String(correction.expected_before?.mastery_verb || '').toLowerCase()) {
      throw new Error('CE-rubriceringscorrectie weigert onverwachte datasetwaarde: ' + question.id + ' ' + correction.target);
    }
    target.mastery_level = correction.mastery_level;
    target.mastery_verb = correction.mastery_verb;
  }
}
const hasLegacyUnrefreshedDataset =
  sourceDataset.source.publicationLogicRevision !== PUBLICATION_LOGIC_REVISION;
assert.equal(sourceDataset.schemaVersion, '1.0', 'Onbekende schema-versie van de oefendatabase');
const sourceBranch = String(sourceDataset.source.branch || '');
const sourceCommit = String(sourceDataset.source.commit || '');
assert.ok(
  sourceBranch === 'data/examenverwerker-sync' ||
  (sourceBranch === 'bouw/examenverwerker-0.19-voorzichtig' && sourceCommit === 'af572c753057da60c3102a87dc7cceb444f14e02'),
  'De oefendatabase moet uit de vaste Examenverwerker-synchronisatiebranch komen; alleen de bestaande, exact vastgepinde migratiesnapshot mag nog de oude branchnaam bevatten'
);
assert.match(sourceCommit, /^[0-9a-f]{40}$/i, 'De broncommit moet exact vastgelegd zijn');
const hasProgrammeRubricSnapshot = Boolean(sourceDataset.source.programmeRubricPath);
if (hasProgrammeRubricSnapshot) {
  assert.equal(sourceDataset.source.programmeRubricPath, 'scripts/exam-programme-rubricering.json',
    'De onafhankelijke huidige CE-rubricering moet als publicatiebron zijn vastgelegd');
  assert.match(sourceDataset.source.programmeRubricSha || '', /^[0-9a-f]{40}$/i,
    'De huidige CE-rubricering moet met een controleerbare SHA zijn vastgelegd');
  assert.equal(sourceDataset.audit?.unresolvedPublishedRubricExamCount, 0,
    'Er mogen geen gepubliceerde examens met een open rubriceringsstatus overblijven');
}
assert.ok(Number.isInteger(sourceDataset.source.manifestFileCount) && sourceDataset.source.manifestFileCount > 0,
  'Het bronmanifest moet een positieve, gecontroleerde bestandsinventaris bevatten');
assert.equal(sourceTotals.examCount, sourceDataset.exams.length, 'Het examenaantal in de totalen wijkt af');
assert.equal(sourceTotals.questionCount, sourceDataset.questions.length, 'Het vraagaantal in de totalen wijkt af');
assert.equal(sourceTotals.contextGroupCount, sourceDataset.contextGroups.length, 'Het aantal contextgroepen in de totalen wijkt af');

// The page-14 heading "Zeeslak maakt pijnstiller" starts a new context.
// The legacy stitched crop before question 19 also included question 26,
// which used to connect these two independent contexts through overlap.
if (!hasLegacyUnrefreshedDataset) {
  const relevantGroups = sourceDataset.contextGroups.filter(group =>
    group.examId === 'havo-2021-t1' &&
    group.questionNumbers.some(number => number >= 19 && number <= 28)
  );
  assert.equal(relevantGroups.length, 2,
    'Havo 2021 t1 vragen 19–28 moeten uit precies twee contextgroepen bestaan');
  const chrysanthemumGroup = relevantGroups.find(group => group.questionNumbers.includes(19));
  const seaSlugGroup = relevantGroups.find(group => group.questionNumbers.includes(26));
  assert.ok(chrysanthemumGroup, 'Contextgroep Verdachte chrysanten ontbreekt');
  assert.ok(seaSlugGroup, 'Contextgroep Zeeslak maakt pijnstiller ontbreekt');
  assert.equal(chrysanthemumGroup.title, 'Verdachte chrysanten');
  assert.deepEqual(chrysanthemumGroup.questionNumbers, [19, 20, 21, 22, 23, 24, 25],
    'Vraag 26 hoort niet bij de context Verdachte chrysanten');
  assert.equal(seaSlugGroup.title, 'Zeeslak maakt pijnstiller');
  assert.deepEqual(seaSlugGroup.questionNumbers, [26, 27, 28],
    'De context Zeeslak maakt pijnstiller moet precies vragen 26–28 bevatten');
  assert.notEqual(chrysanthemumGroup.id, seaSlugGroup.id);
  for (const number of [19, 20, 21, 22, 23, 24, 25]) {
    const question = sourceDataset.questions.find(item =>
      item.examId === 'havo-2021-t1' && item.number === number
    );
    assert.equal(question?.contextGroupId, chrysanthemumGroup.id,
      'Vraag ' + number + ' is niet gekoppeld aan de juiste chrysantencontext');
  }
  for (const number of [26, 27, 28]) {
    const question = sourceDataset.questions.find(item =>
      item.examId === 'havo-2021-t1' && item.number === number
    );
    assert.equal(question?.contextGroupId, seaSlugGroup.id,
      'Vraag ' + number + ' is niet gekoppeld aan de juiste zeeslakcontext');
  }
}


const yearFilterMarkup = examPage.match(/<select id="year">([\s\S]*?)<\/select>/)?.[1] ?? "";
const yearFilterOptions = [...yearFilterMarkup.matchAll(/<option value="(\d{4})">/g)].map(match => match[1]);
for (const year of new Set(sourceDataset.exams.map(exam => String(exam.year)))) {
  assert.ok(yearFilterOptions.includes(year), "Examenjaar " + year + " ontbreekt in het oefenfilter");
}

const sourceCommitPath = '/' + sourceDataset.source.commit + '/';
const sourceQuestionById = new Map();
for (const question of sourceDataset.questions) {
  assert.ok(question.id && !sourceQuestionById.has(question.id), 'Ontbrekend of dubbel vraag-ID: ' + question.id);
  sourceQuestionById.set(question.id, question);
  assert.ok(['open', 'gesloten', 'meerkeuze'].includes(question.interactionType),
    question.id + ': onbekend interactietype ' + question.interactionType);
  assert.ok(typeof question.answerText === 'string' && question.answerText.trim(),
    question.id + ': antwoordmodel ontbreekt');
  assert.ok(Number.isInteger(question.maxPoints) && question.maxPoints > 0,
    question.id + ': maximumscore ontbreekt');
  assert.ok(Array.isArray(question.questionImages) && question.questionImages.length === 1,
    question.id + ': definitief vraagfragment ontbreekt');
  assert.ok(question.questionImages[0].url.includes(sourceCommitPath),
    question.id + ': vraagafbeelding verwijst niet naar de vastgelegde broncommit');
  assert.ok(question.contextGroupId, question.id + ': contextgroep ontbreekt');
  const classification = question.classification;
  assert.ok(classification && ['classified', 'no_direct_match'].includes(classification.status),
    question.id + ': gepubliceerde vraag heeft geen geldige rubriceringsbeslissing');
  if (classification.status === 'classified') {
    assert.ok(classification.theme && classification.concept && classification.end,
      question.id + ': thema, concept of eindterm ontbreekt');
  } else {
    assert.ok(classification.source === 'current-programme-ai-reviewed' ||
      (classification.source === 'dual-programme-ai-reviewed' && hasLegacyUnrefreshedDataset),
      question.id + ': een expliciete niet-match moet uit de huidige CE-rubricering komen');
    assert.equal(classification.programmes?.current?.status, 'no_direct_match',
      question.id + ': no_direct_match moet ook in het huidige examenprogramma zijn vastgelegd');
    assert.ok(String(classification.programmes.current.reason || '').trim().length >= 20,
      question.id + ': inhoudelijke CvTE-motivering voor no_direct_match ontbreekt');
  }
  assert.ok([
    'teacher-reviewed', 'legacy-curated-rubric', 'historical-curated-rubric',
    'reviewed-rubric-2023', 'existing-rubric-2024-2026',
    'current-programme-ai-reviewed', 'dual-programme-ai-reviewed'
  ].includes(classification.source),
    question.id + ': rubricering heeft geen toegestane gecontroleerde herkomst');
  if (classification.source === 'dual-programme-ai-reviewed') {
    // De reeds gepubliceerde snapshot in de repository is tijdelijk nog ouder
    // dan deze PR. De publication workflow bouwt vóór publicatie een nieuwe
    // dataset; alleen die nieuwe uitvoer moet current-only zijn.
    assert.ok(hasLegacyUnrefreshedDataset,
      question.id + ': oude dubbele rubricering mag niet terugkeren in een nieuwe dataset');
    const framework = programmeTaxonomy.programmeFrameworks?.[question.level];
    const current = classification.programmes?.current;
    assert.ok(framework?.current?.status === 'established' && framework.current.scope === 'CE',
      question.id + ': huidige CE-taxonomie ontbreekt voor legacy-controle');
    assert.ok(framework?.from2029?.active === false && framework.from2029.status === 'deferred',
      question.id + ': toekomstprogramma moet inactief blijven');
    assert.ok(current && ['mapped', 'no_direct_match'].includes(current.status),
      question.id + ': bestaande huidige CE-beslissing ontbreekt');
    if (current.status === 'mapped') {
      const term = framework.current.endterms.find(item => item.code === current.endterm_code);
      assert.ok(term, question.id + ': onbekende bestaande CE-eindterm');
      assert.equal(current.endterm, term.label,
        question.id + ': bestaande CE-eindtermtekst wijkt af');
      assert.ok(term.concepts?.includes(current.concept_code),
        question.id + ': onbekend bestaand deelconcept bij CE-eindterm');
    } else {
      assert.ok(String(current.reason || '').trim().length >= 20,
        question.id + ': bestaande CvTE-no-direct-match is onvoldoende gemotiveerd');
    }
  }
  if (classification.source === 'current-programme-ai-reviewed') {
    const framework = programmeTaxonomy.programmeFrameworks?.[question.level]?.current;
    const current = classification.programmes?.current;
    assert.ok(framework && framework.status === 'established' && framework.scope === 'CE',
      question.id + ': actieve CE-taxonomie ontbreekt voor het examenniveau');
    assert.equal(classification.programmes?.review_status === 'ai_reviewed' ||
      classification.programmes?.review_status === 'teacher_reviewed', true,
      question.id + ': huidige rubricering heeft geen toegestane reviewstatus');
    assert.equal(current?.framework_id, framework.id,
      question.id + ': huidige rubricering verwijst naar de verkeerde CvTE-bron');
    assert.equal(current?.reviewed, true,
      question.id + ': huidige CE-koppeling is niet gecontroleerd');
    const detailedReviewPending = String(current?.revalidation_status || '').includes('pending');
    if (detailedReviewPending) {
      assert.equal(classification.programmes?.detailed_2028_review, 'pending',
        question.id + ': openstaande detailcontrole is niet zichtbaar');
    } else if (current?.status === 'mapped') {
      assert.equal(classification.programmes?.detailed_2028_review, 'complete',
        question.id + ': volledig herbeoordeelde specificatie ontbreekt in de status');
      const conceptCode = String(current.concept_code || '').split(' ', 1)[0];
      const mastery = programmeTaxonomy.rubriceringGuidance2028.masteryLevels[question.level] || {};
      const specificationText = programmeTaxonomy.rubriceringGuidance2028
        ?.specificationTextByLevel?.[question.level]?.content || '';
      const masteryInterpretation = programmeTaxonomy.rubriceringGuidance2028
        ?.masteryVerbInterpretation2028 || {};
      if (String(current.endterm_code || '').startsWith('A')) {
        assert.equal(current.specification_ref, current.endterm_code,
          question.id + ': domein-A-specificatie verwijst niet naar de A-code');
        assert.equal(current.mastery_level, 'vaardigheid',
          question.id + ': domein-A-beheersingsniveau is ongeldig');
        assert.equal(current.mastery_verb, 'n.v.t.',
          question.id + ': domein-A-vaardigheid mag geen biologisch beheersingswerkwoord krijgen');
      } else {
        const conceptCodes = new Set((framework.endterms.find(term => term.code === current.endterm_code)?.concepts || [])
          .map(value => String(value).split(' ', 1)[0]));
        const references = String(current.specification_ref || '').split(';').map(value => value.trim()).filter(Boolean);
        assert.ok(references.length > 0, question.id + ': exacte M/O/P-specificatierij ontbreekt');
        for (const reference of references) {
          const parsed = reference.match(/^([MOP]\d+\.\d+), specificatie (\d+)$/);
          assert.ok(parsed && conceptCodes.has(parsed[1]),
            question.id + ': ongeldige specificatieverwijzing ' + reference);
        }
        const officialPairs = references.map(reference => firstOfficialMasteryPair(
          officialSpecificationStatement(specificationText, reference), mastery, masteryInterpretation
        )).filter(Boolean);
        assert.ok(officialPairs.some(pair =>
          pair.mastery_level === current.mastery_level &&
          String(pair.mastery_verb).toLowerCase() === String(current.mastery_verb || '').toLowerCase()
        ), question.id + ': huidige mastery-combinatie komt niet overeen met een exacte CvTE-specificatie');
      }
      assert.ok(String(current.evidence || '').trim().length >= 3,
        question.id + ': concrete brononderbouwing van de primaire koppeling ontbreekt');
      const additionalMatches = Array.isArray(current.additional_matches) ? current.additional_matches : [];
      assert.ok(additionalMatches.length <= 4, question.id + ': meer dan vier aanvullende CE-koppelingen');
      const seenAdditionalCodes = new Set([current.endterm_code]);
      for (const match of additionalMatches) {
        const term = framework.endterms.find(item => item.code === match.endterm_code);
        assert.ok(term, question.id + ': aanvullende koppeling verwijst naar onbekende CE-eindterm');
        assert.ok(!seenAdditionalCodes.has(match.endterm_code),
          question.id + ': dubbele aanvullende CE-eindterm ' + match.endterm_code);
        seenAdditionalCodes.add(match.endterm_code);
        assert.deepEqual(match.official_codes || [], term.official_codes || [],
          question.id + ': aanvullende officiële B–F-crosswalk wijkt af');
        assert.ok(String(match.role || '').trim().length >= 3,
          question.id + ': aanvullende koppeling mist haar inhoudelijke rol');
        assert.ok(term.concepts?.includes(match.concept_code),
          question.id + ': aanvullend deelconcept hoort niet bij de CE-eindterm');
        assert.ok(String(match.rationale || '').trim().length >= 20,
          question.id + ': aanvullende koppeling mist inhoudelijke motivering');
        assert.ok(String(match.evidence || '').trim().length >= 3,
          question.id + ': aanvullende koppeling mist concreet vraagbewijs');
        if (String(term.code).startsWith('A')) {
          assert.equal(match.specification_ref, term.code,
            question.id + ': aanvullende domein-A-koppeling mist de A-code');
          assert.equal(match.mastery_level, 'vaardigheid',
            question.id + ': aanvullend domein-A-beheersingsniveau is ongeldig');
          assert.equal(match.mastery_verb, 'n.v.t.',
            question.id + ': aanvullend domein-A-beheersingswerkwoord is ongeldig');
        } else {
          const allowedConceptCodes = new Set((term.concepts || []).map(value => String(value).split(' ', 1)[0]));
          const refs = String(match.specification_ref || '').split(';').map(value => value.trim()).filter(Boolean);
          assert.ok(refs.length > 0, question.id + ': aanvullende specificatieverwijzing ontbreekt');
          for (const reference of refs) {
            const parsed = reference.match(/^([MOP]\d+\.\d+), specificatie (\d+)$/);
            assert.ok(parsed && allowedConceptCodes.has(parsed[1]),
              question.id + ': ongeldige aanvullende specificatieverwijzing ' + reference);
          }
          const additionalOfficialPairs = refs.map(reference => firstOfficialMasteryPair(
            officialSpecificationStatement(specificationText, reference), mastery, masteryInterpretation
          )).filter(Boolean);
          assert.ok(additionalOfficialPairs.some(pair =>
            pair.mastery_level === match.mastery_level &&
            String(pair.mastery_verb).toLowerCase() === String(match.mastery_verb || '').toLowerCase()
          ), question.id + ': aanvullende mastery-combinatie komt niet overeen met een exacte CvTE-specificatie');
        }
      }
    } else {
      assert.equal(classification.programmes?.detailed_2028_review, 'complete',
        question.id + ': beoordeelde niet-match heeft geen afgeronde status');
    }
    assert.ok(!Object.prototype.hasOwnProperty.call(classification.programmes, 'from2029'),
      question.id + ': toekomstprogramma mag niet actief in de oefendataset staan');
    if (current.status === 'mapped') {
      const term = framework.endterms.find(item => item.code === current.endterm_code);
      assert.ok(term, question.id + ': onbekende CE-eindterm');
      assert.equal(current.endterm, term.label,
        question.id + ': CE-eindtermtekst wijkt af');
      assert.ok(term.concepts?.includes(current.concept_code),
        question.id + ': onbekend deelconcept bij de CE-eindterm');
      assert.deepEqual(current.official_codes || [], term.official_codes || [],
        question.id + ': officiële B–F-crosswalk wijkt af');
    } else {
      assert.equal(current.status, 'no_direct_match',
        question.id + ': ongeldige status voor de huidige CE-koppeling');
      assert.ok(String(current.reason || '').trim().length >= 20,
        question.id + ': huidige CE-no-direct-match is onvoldoende gemotiveerd');
    }
  }
  if (question.correctAnswerLetter) {
    assert.ok(question.interactionType === 'meerkeuze' && /^[A-F]$/.test(question.correctAnswerLetter),
      question.id + ': automatische nakijking mag alleen een eenduidige antwoordletter gebruiken');
  }
  if (question.correctAnswerLetters !== undefined) {
    assert.ok(question.interactionType === 'meerkeuze' && Array.isArray(question.correctAnswerLetters) &&
      question.correctAnswerLetters.length > 0 &&
      question.correctAnswerLetters.every(letter => /^[A-F]$/.test(letter)) &&
      new Set(question.correctAnswerLetters).size === question.correctAnswerLetters.length,
      question.id + ': geaccepteerde antwoordletters moeten een unieke lijst A-F zijn');
    assert.equal(question.correctAnswerLetters[0], question.correctAnswerLetter,
      question.id + ': oorspronkelijke antwoordletter moet als eerste in de lijst staan');
  }
}
assert.equal(sourceQuestionById.size, sourceDataset.questions.length, 'Niet alle vragen hebben een uniek ID');

// Gesloten antwoordvormen moeten expliciet uit de bron of de docentcontrole komen.
const closedQuestions = sourceDataset.questions.filter(question => question.interactionType === 'gesloten');
const unspecifiedClosedForms = closedQuestions.filter(question =>
  typeof question.closedAnswerForm !== 'string' || !question.closedAnswerForm.trim() ||
  !Number.isInteger(question.closedAnswerItemCount) || question.closedAnswerItemCount < 1
);
assert.equal(unspecifiedClosedForms.length, 0, 'Alle gesloten antwoordvormen en aantallen onderdelen moeten zijn gecontroleerd');
const incompleteClosedGrading = closedQuestions.filter(question =>
  !Array.isArray(question.closedAnswerCorrectOptions) ||
  question.closedAnswerCorrectOptions.length !== question.closedAnswerItemCount ||
  !Array.isArray(question.closedAnswerScoreMap) ||
  question.closedAnswerScoreMap.length !== question.closedAnswerItemCount + 1 ||
  question.closedAnswerCorrectOptions.some(option => !question.closedAnswerForm.split(/\s+\/\s+/).includes(option)) ||
  question.closedAnswerScoreMap.some(points => !Number.isInteger(points) || points < 0 || points > question.maxPoints) ||
  question.closedAnswerScoreMap.at(-1) !== question.maxPoints ||
  !['official-cv-answer-text', 'cvte-historical-binary-key'].includes(question.closedAnswerKeySource) ||
  !['explicit-cv-score-criteria', 'cvte-historical-binary-key', 'official-cv-snippet-reviewed'].includes(question.closedAnswerScoreSource) ||
  (question.closedAnswerScoreSource === 'official-cv-snippet-reviewed' &&
    (!question.closedAnswerScoreEvidence ||
     typeof question.closedAnswerScoreEvidence.sourcePdf !== 'string' ||
     !/^https:\/\/www\.examenblad\.nl\/system\/files\//.test(question.closedAnswerScoreEvidence.sourcePdf) ||
     !Number.isInteger(question.closedAnswerScoreEvidence.page) ||
     question.closedAnswerScoreEvidence.page < 1))
);
assert.equal(incompleteClosedGrading.length, 0,
  'Iedere gesloten vraag moet een gecontroleerde antwoordsleutel en officiële scoreverdeling bevatten');
for (const question of sourceDataset.questions.filter(item => item.interactionType === 'meerkeuze')) {
  assert.ok(Array.isArray(question.correctAnswerLetters) && question.correctAnswerLetters.length > 0,
    question.id + ': meerkeuzevraag mist een gecontroleerd automatisch nakijkantwoord');
}

const sourceGroupById = new Map();
const groupMembership = [];
let sourceFragmentCount = 0;
for (const group of sourceDataset.contextGroups) {
  assert.ok(group.id && !sourceGroupById.has(group.id), 'Ontbrekend of dubbel contextgroep-ID: ' + group.id);
  if (!group.standalone) {
    const contextNumber = Number((group.id.match(/-context-(\d+)$/) || [])[1] || 0);
    const expectedTitle = officialContextTitles[group.examId]?.[contextNumber - 1];
    if (expectedTitle) {
      assert.equal(group.title, expectedTitle, group.id + ': contexttitel wijkt af van de officiële opgavekop');
    } else {
      assert.ok(group.title && !/^(?:automatisch contextvoorstel|context bij vragen|handmatig geselecteerde context|titel niet beschikbaar)/i.test(group.title) && group.title.toLowerCase() !== "context",
        group.id + ': nieuwe context heeft nog geen docentbevestigde inhoudelijke titel');
    }
    assert.equal(group.description, '', group.id + ': interne bronbeschrijving hoort niet in de leerlingdataset');
  } else {
    assert.match(group.title || '', /^Losse vraag \d+$/, group.id + ': zelfstandige vraag heeft geen leerlingvriendelijke titel');
  }
  sourceGroupById.set(group.id, group);
  assert.ok(Array.isArray(group.fragments), group.id + ': fragmentlijst ontbreekt');
  assert.ok(Array.isArray(group.questionIds) && group.questionIds.length > 0, group.id + ': vragen ontbreken');
  if (group.standalone) {
    assert.equal(group.fragments.length, 0, group.id + ': zelfstandige vragen mogen geen contextfragmenten claimen');
    assert.equal(group.questionIds.length, 1, group.id + ': zelfstandige groep moet precies één vraag bevatten');
  } else {
    assert.ok(group.fragments.length > 0, group.id + ': contextfragmenten ontbreken');
  }
  sourceFragmentCount += group.fragments.length;
  for (const fragment of group.fragments) {
    assert.ok(fragment.imageUrl.includes(sourceCommitPath),
      group.id + ': contextafbeelding verwijst niet naar de vastgelegde broncommit');
  }
  for (const questionId of group.questionIds) {
    const question = sourceQuestionById.get(questionId);
    assert.ok(question, group.id + ': verwijzing naar onbekende vraag ' + questionId);
    assert.equal(question.contextGroupId, group.id, questionId + ': vraag en contextgroep verwijzen niet naar elkaar');
    groupMembership.push(questionId);
  }
}
assert.equal(sourceGroupById.size, sourceDataset.contextGroups.length, 'Contextgroep-ID’s zijn niet uniek');
assert.equal(sourceTotals.contextFragmentCount, sourceFragmentCount, 'Het aantal contextfragmenten wijkt af');
assert.equal(groupMembership.length, sourceDataset.questions.length, 'Iedere vraag moet aan een contextgroep zijn gekoppeld');
assert.equal(new Set(groupMembership).size, sourceDataset.questions.length, 'Een vraag mag niet dubbel in meerdere contextgroepen voorkomen');
assert.deepEqual(new Set(groupMembership), new Set(sourceQuestionById.keys()), 'Niet alle vragen zijn in de contextgroepen opgenomen');

const classifiedQuestions = sourceDataset.questions.filter(question => question.classification.status === 'classified');
const noDirectMatchQuestions = sourceDataset.questions.filter(question => question.classification.status === 'no_direct_match');
const unclassifiedQuestions = sourceDataset.questions.filter(question => !['classified', 'no_direct_match'].includes(question.classification.status));
assert.equal(classifiedQuestions.length + noDirectMatchQuestions.length, sourceDataset.questions.length,
  'Iedere gepubliceerde vraag moet een geldige rubriceringsbeslissing hebben');
assert.equal(unclassifiedQuestions.length, 0, 'Een ongeclassificeerde vraag mag niet online worden gepubliceerd');
assert.equal(sourceTotals.classifiedQuestionCount, classifiedQuestions.length, 'Het aantal directe rubriceringen in de totalen wijkt af');
assert.equal(sourceTotals.noDirectMatchQuestionCount ?? 0, noDirectMatchQuestions.length,
  'Het aantal expliciete curriculum-niet-matches in de totalen wijkt af');
assert.equal(sourceTotals.unclassifiedQuestionCount, unclassifiedQuestions.length, 'Het aantal ongeclassificeerde vragen in de totalen wijkt af');
if (hasProgrammeRubricSnapshot) {
  const validatedProgrammeQuestions = sourceDataset.questions.filter(question =>
    question.classification.source === 'current-programme-ai-reviewed' ||
    (hasLegacyUnrefreshedDataset &&
      question.classification.source === 'dual-programme-ai-reviewed')
  );
  assert.equal(sourceTotals.programmeRubricQuestionCount,
    validatedProgrammeQuestions.length,
    'Het aantal vragen met de actuele rubriceringsbron in de totalen wijkt af');
}
for (const question of noDirectMatchQuestions) {
  const programmes = question.classification.programmes || {};
  const decisions = [programmes.current].filter(Boolean);
  assert.ok(decisions.some(decision => decision.status === 'no_direct_match'),
    question.id + ': expliciete niet-match ontbreekt bij de curriculumkoppelingen');
  for (const decision of decisions.filter(item => item.status === 'no_direct_match')) {
    assert.ok(String(decision.reason || '').trim().length >= 20,
      question.id + ': niet-match mist een inhoudelijke reden');
    assert.ok(String(decision.rationale || '').trim().length >= 20,
      question.id + ': niet-match mist een inhoudelijke vraagmotivering');
  }
}
assert.equal(sourceTotals.questionImageCount, sourceDataset.questions.length, 'Niet iedere vraag heeft precies één afbeelding');
assert.equal(sourceTotals.questionTypeMismatchCount,
  sourceDataset.questions.filter(question => question.classificationConflict).length,
  'De brondata-audit van vraagtypeverschillen wijkt af');

// BioScope docentomgeving: contextgroep-leesvenster voor de oefensetbouwer.
assert.ok(assessmentPage.includes('id="context-reader"') && assessmentPage.includes('class="panel reader-pane"'),
  'De oefensetbouwer moet een apart contextleesvenster bevatten');
assert.ok(contextLibraryPage.includes('id="context-library-root"') && contextLibraryPage.includes('mountContextenbibliotheek') && contextLibraryModule.includes('buildContextenbibliotheekEntries'),
  'De afzonderlijke contextenbibliotheekpagina moet de contextindex gebruiken');
assert.ok(contextLibraryPage.includes('./assets/data/contextenbibliotheek.json') &&
  !contextLibraryPage.includes('bioscope-examenoefenen.json') &&
  !contextLibraryPage.includes('onUseContextQuestions'),
  'De zelfstandige onderwijsbibliotheek mag geen examendataset gebruiken of examenvragen doorzetten');
assert.ok(contextLibraryModule.includes('cohortGuidance') && contextLibraryModule.includes('havo-1') &&
  contextLibraryModule.includes('havo-2') && contextLibraryModule.includes('havo-3') &&
  contextLibraryModule.includes('vwo-1') && contextLibraryModule.includes('vwo-2') &&
  contextLibraryModule.includes('vwo-3') && contextLibraryModule.includes('havo-4') &&
  contextLibraryModule.includes('havo-5') && contextLibraryModule.includes('vwo-4') &&
  contextLibraryModule.includes('vwo-5') && contextLibraryModule.includes('vwo-6') &&
  contextLibraryModule.includes('syllabusLinks') && contextLibraryModule.includes('examSkills'),
  'De contextindex moet onderbouw- en bovenbouwprofielen en examenprogramma-koppelingen ondersteunen');
assert.equal(contextLibraryData.contexts.length, 100,
  'De zelfstandige contextenbibliotheek moet de 100 geredigeerde contexten bevatten');
const requiredAdditionalUpperContexts = [
  'lactase-enzymwerking', 'precisiefermentatie-micro-organismen',
  'dna-replicatie-foutcorrectie', 'celcyclus-controle-celdeling',
  'adrenaline-stressreactie', 'netvlies-lichtprikkel',
  'spiercontractie-actine-myosine', 'melkvee-fokkerij-selectie',
  'embryotransplantatie-melkvee', 'kwelder-successie-westerschelde',
  'stikstofkringloop-zeeuwse-akker', 'biologische-plaagbestrijding-kas',
  'biodiversiteit-oeverindex',
  'mrna-vaccin-eiwitsynthese',
  'mitochondriale-overerving-energie',
  'uv-schade-dna-herstel',
  'biologische-klok-licht-melatonine',
  'scholekster-gedrag-ethogram',
  'seksualiteit-gezondheid-grenzen',
  'botweefsel-remodellering-belasting',
  'mosselkweek-oosterschelde-nutriënten',
  'microalgen-omega3-voedselproductie',
  'influenza-antigene-verandering',
  'gehoor-evenwicht-prikkel-verwerking',
  'sikkelcelziekte-hemoglobine-selectie',
  'bruine-vetcellen-warmteproductie',
  'reukzintuig-gasodorant',
  'oesterlarven-broedval-oosterschelde',
  'kuiken-embryonale-ontwikkeling-incubatie'
];
const actualContextIds = new Set(contextLibraryData.contexts.map(context => context.id));
assert.equal(actualContextIds.size, 100, 'Alle 100 contexten moeten een uniek ID hebben');
for (const id of requiredAdditionalUpperContexts) {
  assert.ok(actualContextIds.has(id), 'Nieuwe bovenbouwcontext ontbreekt: ' + id);
}
const lowerContextCohorts = ['havo-1', 'havo-2', 'havo-3', 'vwo-1', 'vwo-2', 'vwo-3'];
const upperContextCohorts = ['havo-4', 'havo-5', 'vwo-4', 'vwo-5', 'vwo-6'];
const vwoOnlyCohorts = ['vwo-4', 'vwo-5', 'vwo-6'];
const requiredBiologyGoals = ['29A', '29B', '29C', '29D', '29E', '32A', '32B', '32C', '32D', '33A', '33B', '33C'];
const officialContextAreas = ['Duurzaamheid', 'Energie', 'Gezondheid of gezondheidszorg', 'Sport', 'Veiligheid', 'Voedselproductie', 'Voeding', 'Wereldbeeld'];
const officialExamSkillTitles = {
  A1: 'Informatievaardigheden',
  A2: 'Communiceren',
  A3: 'Reflecteren op leren',
  A4: 'Studie en beroep',
  A5: 'Onderzoeken',
  A6: 'Ontwerpen',
  A7: 'Modelvorming',
  A8: 'Natuurwetenschappelijke vaardigheden',
  A9: 'Waarderen en oordelen',
  A10: 'Beleven',
  A11: 'Vorm-functie denken',
  A12: 'Ecologisch denken',
  A13: 'Evolutionair denken',
  A14: 'Systeemdenken'
};
const officialVwoContextTypes = [
  'wetenschappelijke context',
  'beroepscontext waarvoor een wetenschappelijke opleiding is vereist',
  'leefwereldcontext'
];
const requiredHavoSyllabusCodes = [...Array(8)].map((_, i) => 'M' + (i + 1))
  .concat([...Array(9)].map((_, i) => 'O' + (i + 1)), [...Array(5)].map((_, i) => 'P' + (i + 1)));
const requiredVwoSyllabusCodes = [...Array(8)].map((_, i) => 'M' + (i + 1))
  .concat([...Array(9)].map((_, i) => 'O' + (i + 1)), [...Array(6)].map((_, i) => 'P' + (i + 1)));
for (const [track, requiredCodes] of [['havo', requiredHavoSyllabusCodes], ['vwo', requiredVwoSyllabusCodes]]) {
  const presentCodes = new Set(contextLibraryData.contexts.flatMap(context =>
    (context.syllabusLinks || []).filter(link => link.track === track).map(link => link.newCode)));
  for (const code of requiredCodes) {
    assert.ok(presentCodes.has(code), track.toUpperCase() + ': geen bovenbouwcontext gekoppeld aan syllabuscode ' + code);
  }
}
for (const context of contextLibraryData.contexts) {
  const hasLowerProfiles = Boolean(context.cohortGuidance?.['havo-1']);
  const expectedCohorts = hasLowerProfiles ? lowerContextCohorts
    : context.levels?.length === 1 && context.levels[0] === 'vwo' ? vwoOnlyCohorts : upperContextCohorts;
  for (const cohort of expectedCohorts) {
    const profile = context.cohortGuidance?.[cohort];
    assert.ok(profile?.priorKnowledge && profile?.contentFocus && profile?.lessonApproach &&
      profile?.assignmentDemand && profile?.assessmentExpectation,
      context.id + ': onvolledig profiel ' + cohort);
    const [track, year] = cohort.split('-');
    const levelLabel = track === 'havo' ? 'Havo' : 'Vwo';
    const repeatedCohortHeading = new RegExp('^' + levelLabel + '\\s+' + year + '\\s*(?:–|:)', 'i');
    for (const field of ['priorKnowledge', 'lessonApproach', 'assignmentDemand', 'assessmentExpectation']) {
      assert.doesNotMatch(profile[field], repeatedCohortHeading,
        context.id + ': leerjaarkop wordt dubbel herhaald in ' + cohort + ' / ' + field);
    }
  }
  assert.ok(Array.isArray(context.sources) && context.sources.length >= 2,
    context.id + ': iedere context moet ten minste twee onderbouwende bronnen bevatten');
  assert.equal(new Set(context.sources.map(source => source.url)).size, context.sources.length,
    context.id + ': dubbele bron-URL gevonden');
  assert.equal(new Set(context.sources.map(source => source.label)).size, context.sources.length,
    context.id + ': bronlabels moeten per context onderscheidend zijn');
  for (const source of context.sources) {
    assert.ok(source.label && /^https:\/\//i.test(source.url),
      context.id + ': bronlabel of HTTPS-link ontbreekt');
    assert.doesNotMatch(source.label, /^(bron|achtergrond|informatie|onderzoek|website|artikel)(?:\s|$)/i,
      context.id + ': te algemeen bronlabel ' + source.label);
  }
  assert.ok(Array.isArray(context.contextAreas), context.id + ': contextAreas moet altijd een array zijn');
  assert.ok(Array.isArray(context.syllabusLinks), context.id + ': syllabusLinks moet altijd een array zijn');
  assert.ok(Array.isArray(context.examSkills), context.id + ': examSkills moet altijd een array zijn');
  if (!hasLowerProfiles) {
    assert.ok(context.learnerRole && context.learnerRole.length > 50,
      context.id + ': bovenbouwcontext mist het wetenschappelijke deelnemersperspectief');
    assert.ok(context.contextRoles && typeof context.contextRoles === 'object',
      context.id + ': deelnemersrollen per niveau ontbreken');
    assert.ok(officialVwoContextTypes.includes(context.contextRoles.vwo?.type) &&
      context.contextRoles.vwo?.role?.length > 40,
      context.id + ': vwo-deelnemersrol moet passen bij een officiële A16-contextsoort');
    const hasHavoCohort = Boolean(context.cohortGuidance?.['havo-4']);
    if (hasHavoCohort) {
      assert.ok(['beroepscontext', 'leefwereldcontext'].includes(context.contextRoles.havo?.type) &&
        context.contextRoles.havo?.role?.length > 40,
        context.id + ': havo-deelnemersrol moet een beroeps- of leefwereldcontext zijn');
    } else {
      assert.equal(context.contextRoles.havo, null,
        context.id + ': een vwo-only-context mag geen havo-deelnemersrol krijgen');
    }
    for (const [cohort, profile] of Object.entries(context.cohortGuidance || {})) {
      const track = cohort.startsWith('havo') ? 'havo' : 'vwo';
      assert.equal(profile.participantRole, context.contextRoles[track]?.role || '',
        context.id + ': deelnemersrol past niet bij ' + cohort);
    }
    assert.ok(context.conceptualPath && context.conceptualPath.includes('→'),
      context.id + ': bovenbouwcontext mist de conceptuele lijn');
    assert.ok(context.transferTask && context.transferTask.length > 60,
      context.id + ': bovenbouwcontext mist de transfer naar een tweede context');
    const cohortKeys = Object.keys(context.cohortGuidance || {});
    for (const field of ['priorKnowledge', 'lessonApproach']) {
      const fieldTexts = cohortKeys.map(key => context.cohortGuidance[key][field]);
      assert.equal(new Set(fieldTexts).size, cohortKeys.length,
        context.id + ': ' + field + ' moet per cohort inhoudelijk onderscheiden zijn');
    }
    assert.ok(Array.isArray(context.syllabusLinks) && context.syllabusLinks.length > 0,
      context.id + ': bovenbouwcontext moet een examenprogramma-koppeling hebben');
    const supportingSources = context.sources.filter(source =>
      !/(examenblad\.nl|slo\.nl)/i.test(source.url));
    assert.ok(supportingSources.length >= 2,
      context.id + ': bovenbouwcontext moet ten minste twee inhoudelijke of contextuele bronnen naast syllabus en SLO hebben');
    assert.doesNotMatch(JSON.stringify(context.sources),
      /Onderzoeksinformatie|Biologische en gezondheidskundige informatie|Natuurwetenschappelijke achtergrond/i,
      context.id + ': bronlabels moeten concreet en herkenbaar zijn');
    assert.ok(Array.isArray(context.contextAreas) && context.contextAreas.length > 0,
      context.id + ': bovenbouwcontext moet een syllabus-contextgebied hebben');
    for (const area of context.contextAreas) {
      assert.ok(officialContextAreas.includes(area),
        context.id + ': onbekend SLO-contextgebied ' + area);
    }
    assert.ok(Array.isArray(context.examSkills) && context.examSkills.length > 0,
      context.id + ': bovenbouwcontext moet biologische vaardigheden zichtbaar maken');
    for (const skill of context.examSkills) {
      assert.ok(skill.code && skill.title && skill.rationale,
        context.id + ': onvolledige vaardigheidskoppeling');
      if (officialExamSkillTitles[skill.code]) {
        assert.equal(skill.title, officialExamSkillTitles[skill.code],
          context.id + ': onjuiste officiële naam voor ' + skill.code);
      }
      if (skill.track) {
        assert.ok(['havo', 'vwo'].includes(skill.track),
          context.id + ': onbekend niveau bij een domein-A-vaardigheid');
      }
      if (['A15', 'A16'].includes(skill.code)) {
        assert.ok(skill.track,
          context.id + ': A15/A16 moet niveaugebonden worden vastgelegd');
        const isContextsSkill = (skill.code === 'A15' && skill.track === 'havo') ||
          (skill.code === 'A16' && skill.track === 'vwo');
        assert.equal(skill.title, isContextsSkill ? 'Contexten' : 'Kennisontwikkeling en -toepassing',
          context.id + ': A15/A16 heeft voor dit niveau een onjuiste betekenis');
      }
    }
    for (const link of context.syllabusLinks) {
      assert.ok(['havo', 'vwo'].includes(link.track) && ['CE', 'SE'].includes(link.assessmentPart),
        context.id + ': onbekende niveau- of CE/SE-koppeling');
      assert.ok(link.newCode && link.oldCode && link.title && link.rationale && link.reference,
        context.id + ': onvolledige syllabusverwijzing');
      if (link.assessmentPart === 'CE') {
        assert.match(link.reference, /CvTE-syllabus.*2028.*versie 2/i,
          context.id + ': CE moet naar de syllabus 2028 versie 2 verwijzen');
      } else {
        assert.match(link.reference, /Examenprogramma.*schoolexamen/i,
          context.id + ': SE mag niet als CE-syllabuskoppeling worden gepresenteerd');
      }
    }
  }
  for (const forbidden of ['contextGroupId', 'questionIds', 'examId']) {
    assert.ok(!(forbidden in context), context.id + ': examendatasetveld ' + forbidden + ' hoort niet in de onderwijsbibliotheek');
  }
}

// Bovenbouwprofielen moeten per cohort inhoudelijk per context verschillen.
// Dit voorkomt dat de docent slechts generieke vaardigheidsteksten ziet bij 50 verschillende onderwerpen.
const upperContextData = contextLibraryData.contexts.filter(context => (context.syllabusLinks || []).length > 0);
const vwoContextTypeCounts = Object.fromEntries(officialVwoContextTypes.map(type => [
  type, upperContextData.filter(context => context.contextRoles?.vwo?.type === type).length
]));
for (const type of officialVwoContextTypes) {
  assert.ok(vwoContextTypeCounts[type] > 0,
    'VWO-contextbibliotheek mist contextsoort ' + type);
}
for (const cohort of upperContextCohorts) {
  const applicable = upperContextData.filter(context => context.cohortGuidance?.[cohort]);
  for (const field of ['lessonApproach', 'assignmentDemand', 'assessmentExpectation']) {
    const values = applicable.map(context => context.cohortGuidance[cohort][field] || '');
    assert.equal(new Set(values).size, applicable.length,
      cohort + ': ' + field + ' moet per bovenbouwcontext inhoudelijk eigen zijn');
  }
}
for (const context of upperContextData) {
  for (const [cohort, profile] of Object.entries(context.cohortGuidance || {})) {
    assert.ok(cohort === 'havo-5'
      ? /kernvraag/i.test(profile.lessonApproach)
      : profile.lessonApproach.includes(context.centralQuestion),
      context.id + ': bovenbouwlesaanpak ' + cohort + ' sluit niet aan op de centrale vraag');
    if (cohort === 'havo-5') {
      assert.ok(profile.participantRole === context.contextRoles.havo?.role,
        context.id + ': havo-5-cohortprofiel moet de juiste deelnemersrol apart tonen');
      assert.ok(/kernvraag/i.test(profile.lessonApproach) &&
        !profile.lessonApproach.includes(profile.participantRole),
        context.id + ': havo-5-lesaanpak moet de kernvraag begeleiden zonder de deelnemersrol te herhalen');
      assert.notEqual(profile.lessonApproach, profile.assignmentDemand,
        context.id + ': havo-5-lesaanpak mag niet identiek zijn aan de leerlingopdracht');
    }
    assert.doesNotMatch(JSON.stringify(profile), /\\bdNA\\b|\\baTP\\b/,
      context.id + ': profiel bevat een fout gespelde DNA- of ATP-afkorting');
    assert.ok(profile.assignmentDemand.includes(context.biologyConcepts[0]),
      context.id + ': bovenbouwopdrachtdemand ' + cohort + ' benut het eerste kernconcept niet');
    assert.ok(profile.assessmentExpectation.includes(context.centralQuestion),
      context.id + ': bovenbouwtoetsverwachting ' + cohort + ' sluit niet aan op de centrale vraag');
  }
}
// Onderbouwprofielen moeten niet alleen per leerjaar verschillen, maar ook per context.
// Zo voorkomt de validator dat één generieke lesaanpak of toetsverwachting op 50 onderwerpen staat.
const lowerContextData = contextLibraryData.contexts.filter(context => !(context.syllabusLinks || []).length);
for (const cohort of lowerContextCohorts) {
  for (const field of ['lessonApproach', 'assignmentDemand', 'assessmentExpectation']) {
    const values = lowerContextData.map(context => context.cohortGuidance?.[cohort]?.[field] || '');
    assert.equal(new Set(values).size, lowerContextData.length,
      cohort + ': ' + field + ' moet per onderbouwcontext inhoudelijk eigen zijn');
  }
}
for (const context of lowerContextData) {
  for (const cohort of lowerContextCohorts) {
    const profile = context.cohortGuidance[cohort];
    assert.ok(profile.lessonApproach.includes(context.centralQuestion),
      context.id + ': lesaanpak ' + cohort + ' sluit niet aan op de centrale vraag');
    assert.ok(profile.assignmentDemand.includes(context.biologyConcepts[0]),
      context.id + ': opdrachtdemand ' + cohort + ' benut het eerste kernconcept niet');
    assert.ok(profile.assessmentExpectation.includes(context.centralQuestion),
      context.id + ': toetsverwachting ' + cohort + ' sluit niet aan op de centrale vraag');
  }
  if (/seksualiteit|soa|hpv|menstruatie|puberteit|grenzen/i.test(context.id)) {
    for (const cohort of lowerContextCohorts) {
      assert.match(context.cohortGuidance[cohort].lessonApproach, /vraag nooit naar persoonlijke ervaringen/i,
        context.id + ': docentregie rond persoonlijke gegevens ontbreekt');
    }
  }
}
const contextGoalCodes = new Set(contextLibraryData.contexts.flatMap(context =>
  (context.goalLinks || []).map(goal => goal.code)
));
for (const goal of requiredBiologyGoals) {
  assert.ok(contextGoalCodes.has(goal), 'Geen onderwijscontext dekt biologierelevant kerndoel ' + goal);
}
assert.ok(assessmentPage.includes('function renderContextReader(groupId)') && assessmentPage.includes('read.textContent="Lees context"'),
  'Iedere contextgroep moet het contextleesvenster kunnen openen');
assert.ok(assessmentPage.includes('const fragments=g.fragments||[]') && assessmentPage.includes('(f.questionNumbers||[])') &&
  assessmentPage.includes('emittedFragments') && assessmentPage.includes('leadingFragments'),
  'Contextfragmenten moeten volgens dezelfde vraaggebonden volgorde als in de oefenmodule worden weergegeven');
assert.ok(assessmentPage.includes('.sort((a,b)=>Number(a.number)-Number(b.number))') && assessmentPage.includes('q.questionImages||[]'),
  'Vraagfragmenten moeten met gekoppelde vragen in nummer-volgorde worden weergegeven');
assert.ok(assessmentPage.includes('link.target="_blank"') && assessmentPage.includes('rel="noopener noreferrer"'),
  'Context- en vraagfragmenten moeten veilig vergrootbaar zijn in een nieuw tabblad');
assert.ok(assessmentPage.includes("flex-wrap:wrap"),
  'De knoppen van contextgroepen moeten op smalle schermen kunnen doorlopen');
assert.ok(!/<iframe\b/i.test(examPage), 'De oefenmodule mag geen iframe/frame-in-frame gebruiken');
assert.ok(examPage.includes('id="groupDots"') && examPage.includes('context-fragments'),
  'De oefenmodule moet contextgroepen met hun afzonderlijke contextfragmenten tonen');
assert.ok(examPage.includes('id="theme"') && examPage.includes('id="concept"'),
  'De thema- en conceptfilters ontbreken');
assert.ok(examPage.includes('value="2023"') && examPage.includes('value="gesloten"'),
  'De filters moeten 2023 en gesloten vragen ondersteunen');
assert.ok(examPage.includes('questionImages') && examPage.includes('answerText') && examPage.includes('sourceDocuments'),
  'De module moet de nieuwe vraagafbeeldingen, antwoordmodellen en brondocumenten gebruiken');
const sourceDocumentTypes = new Set(sourceDataset.exams.flatMap(exam =>
  (exam.sourceDocuments || []).map(document => document.type)
));
assert.ok(sourceDocumentTypes.has('uitwerkbijlage') && sourceDocumentTypes.has('aanvulling_correctievoorschrift'),
  'De bronset moet aanwezige uitwerkbijlagen en aanvullingen bevatten');
assert.ok(examPage.includes('function sourceLinks(q)') && examPage.includes('const docs=q.sourceDocuments||[]'),
  'De leerlingmodule moet beschikbare brondocumenten bij de vragen kunnen aanbieden');

// The current practice module uses one canonical set: official answer-model snippets.
// Question and context images are source-pinned in the Examenverwerker snapshot.
const expectedSnippetNames = [];
const sourceExamById = new Map((sourceDataset.exams || []).map(exam => [exam.examId, exam]));
for (const question of sourceDataset.questions) {
  const level = question.level === 'havo' ? 'ha' : question.level === 'vwo' ? 'vw' : null;
  const kind = { open: 'open', meerkeuze: 'mcq', gesloten: 'closed' }[question.interactionType];
  assert.ok(level && kind, question.id + ': kan geen canonieke CV-snippetnaam bepalen');
  const filename = 'cv-' + level + String(question.year).slice(-2) + 't' + question.period + '-' + kind + '-' + Number(question.number) + '.jpg';
  expectedSnippetNames.push(filename);
  const sourceExam = sourceExamById.get(question.examId);
  const hasAmendment =
    /\baanvulling(?:\s*\([^)]*\))?\s*:/i.test(question.answerText || '') &&
    (sourceExam?.sourceDocuments || []).some(document => document.type === 'aanvulling_correctievoorschrift');
  if (hasAmendment) expectedSnippetNames.push(filename.replace(/\.jpg$/i, '-amendment.jpg'));
}
assert.equal(new Set(expectedSnippetNames).size, expectedSnippetNames.length,
  'De actuele examendataset bevat dubbele namen voor officiële CV-snippets');
const actualSnippetNames = fs.readdirSync('exam-snippets').sort();
assert.deepEqual(actualSnippetNames, [...expectedSnippetNames].sort(),
  'exam-snippets moet uitsluitend de actuele, officiële CV-snippetset bevatten');
assert.ok(examPage.includes('function answerSnippetPath(q)') && examPage.includes('const SNIPPET_RENDER_VERSION'),
  'De leerlingmodule moet de actuele versiegebonden CV-snippetset gebruiken');

assert.ok(Array.isArray(publications), 'publicaties.json moet een array bevatten');
assert.ok(publications.length > 0, 'publicatiedatabase mag niet leeg zijn');

// Regression checks for the homepage search/filter redesign.
for (const id of ['publication-controls', 'science-filter-groups', 'science-content-group', 'science-assessment-group', 'science-filters', 'science-assessment-filters', 'education-filter-group', 'education-filters', 'search', 'rating-filter', 'lesson-role-filter', 'cluster-filter', 'clear', 'count']) {
  assert.ok(html.includes(`id="${id}"`), `Homepage mist filteronderdeel #${id}`);
}
assert.ok(html.includes('class="filter-groups"'), 'De wetenschappelijke filters moeten in één gegroepeerd paneel staan');
assert.ok(html.includes('.filter-groups{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))'), 'Desktopindeling van de filtergroepen ontbreekt');
assert.ok(html.includes('@media(max-width:430px)'), 'Mobiele filterindeling ontbreekt');
assert.ok(html.includes('function matchesSearch(') && html.includes('item.concept') && html.includes('item.subdomain') && html.includes('item.alignment'),
  'Zoeken moet ook hoofdthema, syllabuscode en curriculumkoppeling doorzoeken');
const conceptFilter = html.match(/<select id="concept">([\s\S]*?)<\/select>/)?.[1] || '';
const conceptOptions = [...conceptFilter.matchAll(/<option(?:\s+value="[^"]*")?>([^<]+)<\/option>/g)].map(match => match[1].trim());
const scienceConcepts = [...new Set(publications.filter(item => item.page === 'science').map(item => item.concept))];
for (const concept of scienceConcepts) assert.ok(conceptOptions.includes(concept), `Hoofdthema ontbreekt in de filterlijst: ${concept}`);
const studyTypeFilter = html.match(/<select id="study-type">([\s\S]*?)<\/select>/)?.[1] || '';
const studyTypeOptions = [...studyTypeFilter.matchAll(/<option(?:\s+value="[^"]*")?>([^<]+)<\/option>/g)].map(match => match[1].trim());
const scienceStudyTypes = [...new Set(publications.filter(item => item.page === 'science').map(item => item.studyType))];
for (const studyType of scienceStudyTypes) assert.ok(studyTypeOptions.includes(studyType), `Onderzoekstype ontbreekt in de filterlijst: ${studyType}`);
const scienceRecords = publications.filter(item => item.page === 'science');
const lessonRoles = new Set(['Kernleskaart', 'Vwo-verdieping', 'Docentachtergrond']);
const lessonRoleFilter = html.match(/<select id="lesson-role-filter">([\s\S]*?)<\/select>/)?.[1] || '';
const lessonRoleOptions = [...lessonRoleFilter.matchAll(/<option\b([^>]*)>([^<]+)<\/option>/g)].map(match => (match[1].match(/\bvalue="([^"]*)"/)?.[1] || match[2]).trim());
const clusterFilter = html.match(/<select id="cluster-filter">([\s\S]*?)<\/select>/)?.[1] || '';
const clusterOptions = [...clusterFilter.matchAll(/<option(?:\s+value="[^"]*")?>([^<]+)<\/option>/g)].map(match => match[1].trim());
for (const item of scienceRecords) {
  assert.ok(lessonRoles.has(item.lessonRole), `Wetenschapskaart ${item.id}: ontbrekende of onbekende didactische lesrol`);
  assert.ok(typeof item.lessonRoleNote === 'string' && item.lessonRoleNote.trim(), `Wetenschapskaart ${item.id}: toelichting lesrol ontbreekt`);
  assert.ok(typeof item.themeCluster === 'string' && item.themeCluster.trim(), `Wetenschapskaart ${item.id}: thematische cluster ontbreekt`);
  assert.ok(lessonRoleOptions.includes(item.lessonRole), `Lesrol ontbreekt in filterlijst: ${item.lessonRole}`);
  assert.ok(clusterOptions.includes(item.themeCluster), `Thematische cluster ontbreekt in filterlijst: ${item.themeCluster}`);
}
assert.ok(html.includes("x.lessonRole===value('lesson-role-filter')") && html.includes("x.themeCluster===value('cluster-filter')"),
  'De filters voor didactische lesrol en thematische cluster moeten daadwerkelijk filteren');
assert.ok(html.includes('${escapeHtml(x.lessonRole)}') && html.includes('${escapeHtml(x.themeCluster)}'),
  'Publicatiekaarten moeten lesrol en thematische cluster veilig zichtbaar tonen');

assert.ok(html.includes("$('science-filter-groups').hidden=p!=='science'") && html.includes("$('education-filter-group').hidden=p!=='education'"),
  'Paginawisseling moet volledige filtergroepen tonen/verbergen, niet losse filteronderdelen');
const siteVersion = JSON.parse(fs.readFileSync('site-version.json', 'utf8')).version;
assert.ok(html.includes(`const currentSiteVersion='${siteVersion}'`), 'Siteversie in index.html loopt niet gelijk met site-version.json');
assert.ok(html.includes(`./publicaties.json?v=${siteVersion.replace('.000Z', 'Z')}`), 'Databasecache moet met dezelfde siteversie worden vernieuwd');


const ids = new Set();
for (const [index, item] of publications.entries()) {
  const where = `publicaties.json item ${index + 1}`;
  for (const field of ['id', 'page', 'date', 'title', 'summary', 'article', 'why', 'evidenceLevel', 'evidenceNote', 'relevanceLevel', 'relevanceNote', 'sourceQualityLevel', 'sourceQualityNote']) {
    assert.equal(typeof item[field], 'string', `${where}: veld "${field}" ontbreekt of is geen tekst`);
    assert.ok(item[field].trim(), `${where}: veld "${field}" is leeg`);
  }
  assert.ok(['science', 'education'].includes(item.page), `${where}: onbekende pagina "${item.page}"`);
  assert.ok(['Peer-reviewed tijdschrift', 'Institutionele kennisbron', 'Professionele praktijkbron'].includes(item.sourceQualityLevel), `${where}: onbekende bronkwaliteitsindicatie "${item.sourceQualityLevel}"`);
  // Strikte ISO-datumcontrole: Date.parse alleen accepteert soms onmogelijke kalenderdatums.
  assert.ok(/^\d{4}-\d{2}-\d{2}$/.test(item.date), `${where}: datum moet YYYY-MM-DD zijn`);
  const parsedDate = new Date(item.date + 'T00:00:00.000Z');
  assert.equal(parsedDate.toISOString().slice(0, 10), item.date, `${where}: ongeldige kalenderdatum ${item.date}`);

  for (const field of ['article']) {
    let url;
    try { url = new URL(item[field]); }
    catch { throw new Error(`${where}: ongeldige URL in veld "${field}"`); }
    assert.equal(url.protocol, 'https:', `${where}: veld "${field}" moet HTTPS gebruiken`);
  }
  if (item.pdf) {
    let pdfUrl;
    try { pdfUrl = new URL(item.pdf); }
    catch { throw new Error(`${where}: ongeldige PDF-URL`); }
    assert.equal(pdfUrl.protocol, 'https:', `${where}: PDF-link moet HTTPS gebruiken`);
  }
  if (item.doi) assert.ok(/^10\.\d{4,9}\/.+/.test(item.doi), `${where}: ongeldige DOI ${item.doi}`);

  assert.ok(!ids.has(item.id), `Dubbel publicatie-ID: ${item.id}`);
  ids.add(item.id);
  assert.ok(!Number.isNaN(Date.parse(item.date)), `${where}: ongeldige datum ${item.date}`);
  assert.ok(/^https:\/\//.test(item.article), `${where}: artikelbron moet HTTPS gebruiken`);
  if (item.doi) assert.ok(/^10\.\d{4,9}\//.test(item.doi), `${where}: ongeldige DOI ${item.doi}`);
  if (item.pdf) assert.ok(/^https:\/\//.test(item.pdf), `${where}: PDF-link moet HTTPS gebruiken`);
  if (item.page === 'science') {
    assert.ok(['Havo', 'Vwo', 'Havo/vwo'].includes(item.level), `${where}: onbekend niveau "${item.level}"`);
    assert.ok(['Primair onderzoek', 'Review / synthese', 'Perspectiefartikel', 'Primair sociaalwetenschappelijk onderzoek'].includes(item.studyType), `${where}: onbekend onderzoekstype "${item.studyType}"`);
    assert.ok(['Huidig', 'Toekomstig', 'Beide'].includes(item.programme), `${where}: onbekend programma "${item.programme}"`);
    assert.ok(['Direct', 'Aansluitend', 'Verdieping'].includes(item.relevanceLevel), `${where}: onbekende relevantie-indicatie "${item.relevanceLevel}"`);
    for (const field of ['level', 'programme', 'concept', 'studyType', 'alignment', 'evidence', 'evidenceNote', 'relevanceNote', 'themeCluster', 'lessonRole', 'lessonRoleNote']) {
      assert.equal(typeof item[field], 'string', `${where}: vakinhoudelijk veld "${field}" ontbreekt`);
    }
  } else {
    assert.ok(['Nederlands', 'Engels'].includes(item.language), `${where}: onbekende taal "${item.language}"`);
    assert.ok(['Wetenschappelijk onderzoek', 'Vakdidactiek', 'Praktijkonderzoek', 'Kennisplatform'].includes(item.source), `${where}: onbekend brontype "${item.source}"`);
    for (const field of ['language', 'source', 'theme']) {
      assert.equal(typeof item[field], 'string', `${where}: didactisch veld "${field}" ontbreekt`);
    }
  }
}


const scienceEvidenceLevels = [...new Set(publications.filter(item => item.page === 'science').map(item => item.evidenceLevel))];
const evidenceFilter = html.match(/<select id="evidence-filter">([\s\S]*?)<\/select>/)?.[1] || '';
const evidenceOptions = [...evidenceFilter.matchAll(/<option(?:\s+value="([^"]*)")?>([^<]+)<\/option>/g)].map(match => (match[1] || match[2]).trim());
for (const level of scienceEvidenceLevels) assert.ok(evidenceOptions.includes(level), 'Bewijssterkte ontbreekt in de filterlijst: ' + level);
const relevanceLevels = new Set(['Direct', 'Aansluitend', 'Verdieping']);
const evidenceLevels = new Set(['Breed onderbouwd', 'Ondersteunend bewijs', 'Achtergrondbron', 'Voorzichtig interpreteren', 'Voorlopig bewijs', 'Praktijkbron', 'Kennisoverzicht']);
const doiSet = new Set(), articleSet = new Set();
for (const item of publications) {
  assert.ok(evidenceLevels.has(item.evidenceLevel), 'Publicatie ' + item.id + ': onbekende bewijssterkte ' + item.evidenceLevel);
  assert.ok(relevanceLevels.has(item.relevanceLevel), 'Publicatie ' + item.id + ': onbekende relevantie ' + item.relevanceLevel);
  if (item.doi) { const doi = item.doi.trim().toLowerCase(); assert.ok(!doiSet.has(doi), 'Dubbele DOI: ' + doi); doiSet.add(doi); }
  const article = item.article.trim().replace(/\/$/, '').toLowerCase();
  assert.ok(!articleSet.has(article), 'Dubbele artikel-URL: ' + article); articleSet.add(article);
}
assert.ok(html.includes('<option value="Kernleskaart" selected>Kernleskaarten</option>'), 'Standaardweergave moet starten met kernleskaarten');
assert.ok(html.includes('function updateRoleFilterSummary()') && html.includes('Alle kaarten ('), 'Aantallen en zichtbaarheid van de verdiepingslaag moeten dynamisch worden toegelicht');
assert.ok(html.includes('function normaliseSearchText(') && html.includes('function matchesSearch('), 'Zoeken moet genormaliseerd en op afzonderlijke zoektermen werken');

assert.ok(bioscopeHome.includes('<section id="home">'), 'BioScope-startpagina ontbreekt');
assert.ok(bioscopeHome.includes('href="./examenoefenen.html"') && bioscopeHome.includes('href="./bibliotheek.html"'), 'BioScope-startpagina moet rechtstreeks naar de leerling- en docentomgeving verwijzen');
assert.ok(!/<iframe\b/i.test(bioscopeHome + html), 'Startpagina en docentbibliotheek mogen niet met iframes worden ingebed');
assert.ok(!bioscopeHome.includes('bioscope-frame-height'), 'De BioScope-startpagina mag geen iframe-hoogtekoppeling bevatten');
assert.ok(html.includes('class="bs-topbar"') && html.includes('class="bs-page-hero"') && html.includes('id="tab-science"') && html.includes('id="tab-education"'), 'Docentomgeving moet de gedeelde navigatie en beide publicatieonderdelen bevatten');
const teacherTabsStart = html.indexOf('<nav class="bs-section-tabs" aria-label="Onderdelen van de docentomgeving">');
const teacherTabsEnd = html.indexOf('</nav>', teacherTabsStart);
const scienceTabPosition = html.indexOf('id="tab-science"', teacherTabsStart);
const contextTabPosition = html.indexOf('href="./contextenbibliotheek.html"', teacherTabsStart);
const educationTabPosition = html.indexOf('id="tab-education"', teacherTabsStart);
const examQuestionsTabPosition = html.indexOf('href="./toetsen.html?docent=1"', teacherTabsStart);
const teacherTabsMarkup = html.slice(teacherTabsStart, teacherTabsEnd);
assert.ok(teacherTabsStart >= 0 && scienceTabPosition > teacherTabsStart && contextTabPosition > scienceTabPosition &&
  educationTabPosition > contextTabPosition && examQuestionsTabPosition > educationTabPosition && teacherTabsEnd > examQuestionsTabPosition &&
  teacherTabsMarkup.includes('Contexten') && teacherTabsMarkup.includes('Oefensets examenopgaven'),
  'Docentonderdelen moeten in deze volgorde staan: Biologie & actualiteit, Contexten, Pedagogiek & didactiek, Oefensets examenopgaven');
assert.ok(html.includes('id="tab-science"') && html.includes('Biologie &amp; actualiteit') && html.includes('id="tab-education"') && html.includes('Pedagogiek &amp; didactiek'),
  'De twee bestaande bibliotheekonderdelen moeten de nieuwe, consistente titels behouden');
assert.ok(!html.includes('<a href="./toetsen.html">Oefensets samenstellen</a>'), 'De oefensetbouwer mag niet als los hoofdonderdeel in de bovenste navigatie staan');
assert.ok(!html.includes('<h2>Oefensets samenstellen</h2>'), 'De losse oefenset-informatiekaart onder de docenttabs moet verwijderd blijven');
const shellCss = fs.readFileSync('assets/css/bioscope-shell.css', 'utf8');
assert.ok(shellCss.includes('.bs-topbar') && shellCss.includes('.bs-page-hero') && shellCss.includes('.library-page'), 'Gedeelde BioScope-ontwerplaag ontbreekt of mist bibliotheekondersteuning');

const inlineScripts = [html, examPage, assessmentPage, contextLibraryPage, sharedPracticePage, practiceSetReportPage, adminPage]
  .flatMap(page => [...page.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].map(match => match[1]))
  .map(source => source
    .replace('import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.121.0/+esm";', '')
    .replace('import { mountContextenbibliotheek } from "./assets/js/contextenbibliotheek.mjs";', ''))
  .filter(source => source.trim());
assert.ok(inlineScripts.length, 'Geen inline JavaScript gevonden');
for (const [index, source] of inlineScripts.entries()) {
  // Compileert JavaScript zonder browsercode uit te voeren.
  try { new Function(source); }
  catch (error) { throw new Error(`JavaScript-blok ${index + 1} bevat een syntaxfout: ${error.message}`); }
}

assert.ok(assessmentPage.includes('create_teacher_practice_set') && assessmentPage.includes('publish_teacher_practice_set'), 'Docent moet formatieve oefensets via beveiligde RPCs kunnen opslaan en delen');
assert.ok(sharedPracticePage.includes('examenoefenen.html?oefenen=') && sharedPracticePage.includes('location.replace'), 'Oude gedeelde oefenlinks moeten naar de normale oefenmodule doorsturen');
assert.ok(examPage.includes('get_public_teacher_practice_set') && examPage.includes('renderQuestion(q,index)'), 'Gedeelde oefensets moeten in de normale oefenmodule worden opgehaald en weergegeven');
assert.ok(examPage.includes('record_teacher_practice_set_progress') && examPage.includes('record_teacher_practice_set_first_attempt'), 'De normale oefenmodule moet voortgang en eerste pogingen per gedeelde set registreren');
assert.ok(examPage.includes('Verlaat deze oefenset') && examPage.includes('practice-set-pending'), 'Setmodus moet een duidelijke uitgang en een vergrendelde starttoestand bieden');
assert.ok(practiceSetReportPage.includes('get_teacher_practice_set_report') && practiceSetReportPage.includes('first_attempts') && practiceSetReportPage.includes('ai_used_before_attempt'), 'Docentrapportage moet eerste pogingen en AI-gebruik tonen');
assert.ok(!assessmentPage.includes('get_public_teacher_practice_set') && !assessmentPage.includes('Bekijk feedback'), 'De docentbouwer mag geen gedeelde leerlingomgeving bevatten');
assert.ok(assessmentPage.includes('shouldCreateUser:false'), 'Oefensetomgeving mag geen openbare docentregistratie toestaan');
assert.ok(assessmentPage.includes('app_metadata?.role'), 'Docentinterface moet een server-beheerde docentrol controleren');
assert.ok(adminPage.includes('function isAdmin(user)') && adminPage.includes('user?.app_metadata?.role==="admin"'), 'Beheeromgeving moet de server-beheerde adminrol controleren');
assert.ok(adminPage.includes('signInWithPassword') && !adminPage.includes('signUp('), 'Beheeromgeving mag geen openbare registratie aanbieden');
assert.ok(adminPage.includes('WORKFLOW_API') && adminPage.includes('site_usage_events'), 'Beheeromgeving moet de actuele Examenverwerker-download en gebruiksstatistieken tonen');
assert.ok(!/exam_ingest_jobs|inventory-exam-upload|ChatGPT-verwerkingspakket|id="files"/i.test(adminPage), 'Beheeromgeving mag geen tweede exameninvoerroute bevatten');
const usageScript = fs.readFileSync('assets/site-analytics.js', 'utf8').replace('import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.121.0/+esm";', '');
new Function(usageScript);
const usageMigration = fs.readFileSync('supabase/migrations/20261215205158_site_usage_analytics.sql', 'utf8');
assert.ok(usageMigration.includes('enable row level security') && usageMigration.includes('Permanent BioScope admins can read usage events'), 'Gebruiksregistratie moet RLS en admin-only inzage afdwingen');
assert.ok(usageMigration.includes('grant usage on sequence public.site_usage_events_id_seq to anon, authenticated'), 'Anonieme en aangemelde bezoekers moeten alleen de identity-sequence kunnen gebruiken voor toegestane events');
assert.ok(!/user_id|session_id|ip_address|device_id/i.test(usageMigration), 'Gebruiksregistratie mag geen bezoekersidentificatoren opslaan');
assert.ok(sharedPracticePage.includes('kan je docent je voortgang') && sharedPracticePage.includes('Er wordt geen cijfer gegeven'), 'Gedeelde oefensets moeten vooraf duidelijk maken welke voortgangs- en poginggegevens de docent kan zien en dat er geen cijfer wordt gegeven');
assert.ok(!/teacher_assessment_attempts|submit_teacher_assessment|manual_points|teacher_feedback/i.test(sharedPracticePage), 'Gedeelde leerlingomgeving mag geen summatieve inzendings- of beoordelingslogica bevatten');
const practiceMigration = fs.readFileSync('supabase/migrations/20261215183155_teacher_practice_sets.sql', 'utf8');
assert.ok(practiceMigration.includes("in ('admin','teacher')"), 'Migratie moet server-beheerde docent- en beheerdersrollen afdwingen');
for (const table of ['teacher_practice_sets', 'teacher_practice_set_items']) {
  assert.ok(practiceMigration.includes('create table if not exists public.' + table), 'Migratie mist tabel ' + table);
  assert.ok(practiceMigration.includes('alter table public.' + table + ' enable row level security'), 'RLS ontbreekt voor ' + table);
}
assert.ok(html.includes('publication_feedback'), 'Supabase-feedbacktabel ontbreekt in frontend');
assert.ok(html.includes('publication_feedback_totals'), 'Supabase-totalenfunctie ontbreekt in frontend');
assert.ok(html.includes('signInAnonymously'), 'Anonieme authenticatie ontbreekt in frontend');

const counts = publications.reduce((result, item) => {
  result[item.page] = (result[item.page] || 0) + 1;
  return result;
}, {});
console.log(`Validatie geslaagd: ${publications.length} publicaties; actuele oefendatabase ${sourceTotals.examCount} examens, ${sourceTotals.questionCount} vragen en ${sourceTotals.contextGroupCount} contextgroepen; ${expectedSnippetNames.length} officiële CV-snippets; ${inlineScripts.length} JavaScript-blok(ken) syntactisch geldig.`);
