import fs from 'node:fs';
import assert from 'node:assert/strict';
import { PUBLICATION_LOGIC_REVISION } from './exam-publication-revision.mjs';

const html = fs.readFileSync('bibliotheek.html', 'utf8');
const bioscopeHome = fs.readFileSync('index.html', 'utf8');
const teacherPortalPage = fs.readFileSync('docentomgeving.html', 'utf8');
const examPage = fs.readFileSync('examenoefenen.html', 'utf8');
const assessmentPage = fs.readFileSync('toetsen.html', 'utf8');
const sharedPracticePage = fs.readFileSync('gedeelde-oefenset.html', 'utf8');
const practiceSetReportPage = fs.readFileSync('oefenset-rapportage.html', 'utf8');
const adminPage = fs.readFileSync('beheer/index.html', 'utf8');
const publications = JSON.parse(fs.readFileSync('publicaties.json', 'utf8'));
const examQuestions = JSON.parse(fs.readFileSync('archive/legacy-exam-exports/exam-mcq.json', 'utf8'));
const openExamQuestions = JSON.parse(fs.readFileSync('archive/legacy-exam-exports/exam-open.json', 'utf8'));
const examContexts = JSON.parse(fs.readFileSync('exam-contexts.json', 'utf8'));

function assertSnippetExists(path, where) {
  assert.equal(typeof path, 'string', `${where}: snippetverwijzing ontbreekt`);
  assert.ok(path.startsWith('exam-snippets/'), `${where}: snippet moet uit exam-snippets komen`);
  assert.ok(fs.existsSync(path), `${where}: afbeelding ontbreekt: ${path}`);
}

assert.ok(Array.isArray(examQuestions) && examQuestions.length > 0, 'exam-mcq.json moet examenvragen bevatten');
assert.ok(Array.isArray(openExamQuestions), 'exam-open.json moet open examenvragen bevatten');
assert.ok(Array.isArray(examContexts) && examContexts.length > 0, 'exam-contexts.json moet contexten bevatten');
const examYears = new Set(examQuestions.map(question => question.year));
const sourceExamFiles = fs.readdirSync('examens');
const discoveredExamYears = new Set(
  sourceExamFiles
    .map(name => name.match(/^(?:ha|vw)-1018-a-(\d{2})-\d-o(?:-[a-z0-9]+)?\.pdf$/i))
    .filter(Boolean)
    .map(match => `20${match[1]}`)
    .filter(year => ["2024", "2025", "2026"].includes(year))
);
assert.ok(discoveredExamYears.size > 0, 'Geen examen-PDF’s gevonden');
for (const year of discoveredExamYears) {
  assert.ok(examYears.has(year), `Meerkeuzevragen voor beschikbaar examenjaar ${year} ontbreken`);
}
// BioScope: validate the growing normalized dataset built from published Examenverwerker exams.
const sourceDataset = JSON.parse(fs.readFileSync('exam-data/bioscope-examenoefenen.json', 'utf8'));
const sourceTotals = sourceDataset.totals || {};
const officialContextTitles = JSON.parse(fs.readFileSync('scripts/exam-context-titles.json', 'utf8'));
const programmeTaxonomy = JSON.parse(fs.readFileSync('examenverwerker/0.19/rubricering-taxonomy.json', 'utf8'));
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
        assert.ok((mastery[current.mastery_level] || []).some(verb =>
          String(verb).toLowerCase() === String(current.mastery_verb || '').toLowerCase()),
          question.id + ': beheersingswerkwoord komt niet voor bij het gekozen niveau');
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
          assert.ok((mastery[match.mastery_level] || []).some(verb =>
            String(verb).toLowerCase() === String(match.mastery_verb || '').toLowerCase()
          ), question.id + ': aanvullend beheersingswerkwoord past niet bij het niveau');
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

const sortKey = question => [Number(question.year), Number(question.period), Number(question.n), question.level].join("|");
const sortedExamQuestions = [...examQuestions].sort((a, b) =>
  Number(a.year) - Number(b.year) ||
  Number(a.period) - Number(b.period) ||
  Number(a.n) - Number(b.n) ||
  a.level.localeCompare(b.level, 'nl')
);
assert.deepEqual(examQuestions.map(sortKey), sortedExamQuestions.map(sortKey),
  'Meerkeuzevragen moeten oplopend op examenjaar, tijdvak en vraagnummer staan');

const openIds = new Set();
for (const [index, question] of openExamQuestions.entries()) {
  const where = `exam-open.json vraag ${index + 1}`;
  assert.ok(question.id && !openIds.has(question.id), `${where}: ontbrekend of dubbel vraag-ID`);
  openIds.add(question.id);
  assert.ok(['Havo', 'Vwo'].includes(question.level), `${where}: onbekend niveau`);
  assert.ok(['2024', '2025', '2026'].includes(question.year), `${where}: examenjaar buiten de opdracht`);
  assert.ok(['1', '2'].includes(question.period), `${where}: ongeldig tijdvak`);
  assert.ok(Number.isInteger(question.n) && question.n > 0, `${where}: ongeldig vraagnummer`);
  assert.ok(Number.isInteger(question.points) && question.points > 0, `${where}: ontbrekende score`);
  assert.ok(typeof question.q === 'string' && question.q.trim(), `${where}: vraagtekst ontbreekt`);
  assertSnippetExists(question.image, where);
  for (const path of question.images || []) assertSnippetExists(path, where);
  const questionImages = question.images || [];
  const hasSeparateContextAndQuestionImages = questionImages.length >= 2;
  const hasSingleCompleteSourcePage =
    questionImages.length === 1 &&
    questionImages[0] === question.image &&
    questionImages[0].endsWith(`question-complete-${question.id}.jpg`);
  assert.ok(
    hasSeparateContextAndQuestionImages || hasSingleCompleteSourcePage,
    `${where}: aparte context-/vraagafbeeldingen of één volledige bronpagina ontbreken`
  );
  assert.ok(question.pdf && question.cv, `${where}: originele opgave of correctievoorschrift ontbreekt`);
}
const allQuestionKeys = [...examQuestions, ...openExamQuestions].map(q => [q.level, q.year, q.period, q.n].join('|'));
assert.equal(new Set(allQuestionKeys).size, allQuestionKeys.length, 'Een examenvraag staat dubbel als open en/of meerkeuzevraag');
assert.ok(openExamQuestions.length > 0, 'Geen open vragen uit de volledige examenextractie gevonden');

assert.ok(sourceDocumentTypes.has('uitwerkbijlage') && examPage.includes('doc.label'), 'De leerlingmodule moet beschikbare uitwerkbijlagen via de documentlinks kunnen aanbieden');
for (const [index, question] of [...examQuestions, ...openExamQuestions].entries()) {
  for (const attachment of question.attachmentPdfs || []) {
    assert.equal(typeof attachment, 'string', `examenvraag ${index + 1}: ongeldige uitwerkbijlageverwijzing`);
    assert.ok(attachment.startsWith('examens/'), `examenvraag ${index + 1}: uitwerkbijlage moet uit examens komen`);
    assert.ok(fs.existsSync(attachment), `examenvraag ${index + 1}: volledige uitwerkbijlage ontbreekt: ${attachment}`);
  }
}

const examIds = new Set();
for (const [index, question] of examQuestions.entries()) {
  const where = `exam-mcq.json vraag ${index + 1}`;
  assert.ok(question.id && !examIds.has(question.id), `${where}: ontbrekend of dubbel vraag-ID`);
  examIds.add(question.id);
  assertSnippetExists(question.image, where);
  for (const path of question.images || []) assertSnippetExists(path, where);
  assert.ok(Array.isArray(question.options) && question.options.length >= 3, `${where}: antwoordopties ontbreken`);
  const keys = question.options.map(option => option.key);
  assert.equal(new Set(keys).size, keys.length, `${where}: dubbele antwoordletter`);
  assert.deepEqual(keys, [...'ABCDEF'].slice(0, keys.length), `${where}: antwoordletters moeten aaneengesloten van A t/m F lopen`);
  for (const option of question.options) {
    assert.equal(typeof option.text, 'string', `${where}: antwoordtekst ${option.key} ontbreekt`);
    assert.ok(option.text.trim(), `${where}: antwoordtekst ${option.key} is leeg`);
  }
  assert.ok(question.options.length <= 6, `${where}: meer dan zes antwoordopties`);
  assert.ok(keys.includes(question.correct), `${where}: correct antwoord ${question.correct} ontbreekt bij de opties`);
}
for (const [index, context] of examContexts.entries()) {
  const where = `exam-contexts.json context ${index + 1}`;
  assertSnippetExists(context.image, where);
  const images = context.images || [];
  const hasSeparateContextAndQuestion = images.length >= 2 && images[0] !== images.at(-1);
  const hasSingleCompleteSourcePage = images.length === 1 &&
    /question-complete-.*\.jpg$/i.test(images[0]);
  assert.ok(hasSeparateContextAndQuestion || hasSingleCompleteSourcePage,
    `${where}: aparte context-/vraagafbeeldingen of één volledige bronpagina ontbreken`);
  for (const path of images) assertSnippetExists(path, where);
}
// Every one of the 519 indexed questions must have a matching image-based
// context record. This prevents OCR text from silently replacing source art.
for (const [index, question] of [...examQuestions, ...openExamQuestions].entries()) {
  const context = examContexts.find(item =>
    item.level === question.level && item.year === question.year &&
    item.period === question.period && item.n === question.n
  );
  assert.ok(context, `examenvraag ${index + 1}: contextrecord ontbreekt`);
  const images = context.images || [];
  const hasSeparateContextAndQuestion = images.length >= 2 && images[0] !== images.at(-1);
  const hasSingleCompleteSourcePage = images.length === 1 &&
    /question-complete-.*\.jpg$/i.test(images[0]);
  assert.ok(hasSeparateContextAndQuestion || hasSingleCompleteSourcePage,
    `examenvraag ${index + 1}: context moet als uitsnede of volledige bronpagina beschikbaar zijn`);
}

// Every question in both inventories must have a local official CV snippet.
const cvManifest = JSON.parse(fs.readFileSync('scripts/cv-snippets.json', 'utf8'));
assert.ok(Array.isArray(cvManifest), 'CV-snippetsmanifest moet een array zijn');
const cvById = new Map(cvManifest.map(item => [item.id, item]));
assert.equal(cvById.size, cvManifest.length, 'Dubbele vraag-ID in CV-snippetsmanifest');
for (const question of openExamQuestions) {
  const item = cvById.get(question.id);
  assert.ok(item, `Officiële CV-snippet ontbreekt voor ${question.id}`);
  assert.ok(item.pdf && fs.existsSync(item.pdf), `Bron-PDF correctievoorschrift ontbreekt voor ${question.id}`);
  assert.ok(typeof item.output === 'string' && item.output.endsWith('.jpg'), `Ongeldige lokale CV-snippetnaam voor ${question.id}`);
  assertSnippetExists(`exam-snippets/${item.output}`, `Lokale CV-afbeelding voor ${question.id}`);
  if (item.amendment_pdf) {
    assert.ok(fs.existsSync(item.amendment_pdf), `Aanvulling correctievoorschrift ontbreekt voor ${question.id}`);
    assert.ok(typeof item.amendment_output === 'string' && item.amendment_output.endsWith('.jpg'), `Ongeldige lokale CV-aanvulling voor ${question.id}`);
    assertSnippetExists(`exam-snippets/${item.amendment_output}`, `Lokale CV-aanvulling voor ${question.id}`);
  }
}
assert.ok(!examPage.includes('window.open(cv,\"_blank\"'), 'CV-knop mag niet terugvallen op een externe PDF in plaats van de lokale snippet');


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
assert.ok(html.includes('${x.lessonRole}') && html.includes('${x.themeCluster}'),
  'Publicatiekaarten moeten lesrol en thematische cluster zichtbaar tonen');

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
assert.ok(bioscopeHome.includes('href="./examenoefenen.html"') && bioscopeHome.includes('href="./docentomgeving.html"'), 'BioScope-startpagina moet naar de leerlingomgeving en de centrale docentlandingspagina verwijzen');
assert.ok(teacherPortalPage.includes('id="visitor-panel"') && teacherPortalPage.includes('id="member-panel"') && teacherPortalPage.includes('id="access-denied"'), 'Centrale docentomgeving moet bezoeker-, ingelogde- en geweigerde toestanden bevatten');
assert.ok(teacherPortalPage.includes('shouldCreateUser: mode === "signup"') && teacherPortalPage.includes('persistSession: true') && teacherPortalPage.includes('supabase.auth.getUser()'), 'Docentportal moet accountaanmaak, persistente sessie en servergevalideerde rolcontrole gebruiken');
assert.ok(!/<iframe\b/i.test(bioscopeHome + html), 'Startpagina en docentbibliotheek mogen niet met iframes worden ingebed');
assert.ok(!bioscopeHome.includes('bioscope-frame-height'), 'De BioScope-startpagina mag geen iframe-hoogtekoppeling bevatten');
assert.ok(html.includes('class="bs-topbar"') && html.includes('class="bs-page-hero"') && html.includes('id="tab-science"') && html.includes('id="tab-education"'), 'Docentomgeving moet de gedeelde navigatie en beide publicatieonderdelen bevatten');
const examQuestionsTab = '<a class="tab tab-link" href="./toetsen.html?docent=1" data-tip="Stel oefensets samen met vragen uit de centrale examens en deel ze met leerlingen.">Examenvragen samenstellen</a>';
const teacherTabsStart = html.indexOf('<nav class="tabs" aria-label="Onderdelen van de docentomgeving">');
const teacherTabsEnd = html.indexOf('</nav>', teacherTabsStart);
const examQuestionsTabPosition = html.indexOf(examQuestionsTab, teacherTabsStart);
assert.ok(teacherTabsStart >= 0 && examQuestionsTabPosition > teacherTabsStart && teacherTabsEnd > examQuestionsTabPosition, 'Docentomgeving moet Examenvragen samenstellen als derde onderdeel naast de twee bestaande onderdelen aanbieden');
assert.ok(!html.includes('<a href="./toetsen.html">Oefensets samenstellen</a>'), 'De oefensetbouwer mag niet als los hoofdonderdeel in de bovenste navigatie staan');
assert.ok(!html.includes('<h2>Oefensets samenstellen</h2>'), 'De losse oefenset-informatiekaart onder de docenttabs moet verwijderd blijven');
const shellCss = fs.readFileSync('assets/css/bioscope-shell.css', 'utf8');
assert.ok(shellCss.includes('.bs-topbar') && shellCss.includes('.bs-page-hero') && shellCss.includes('.library-page'), 'Gedeelde BioScope-ontwerplaag ontbreekt of mist bibliotheekondersteuning');

const inlineScripts = [html, examPage, assessmentPage, sharedPracticePage, practiceSetReportPage, adminPage]
  .flatMap(page => [...page.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].map(match => match[1]))
  .map(source => source.replace('import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm";', ''))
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
assert.ok(assessmentPage.includes('./docentomgeving.html?next=') && !assessmentPage.includes('signInWithOtp'), 'Oefensetbouwer moet aanmelden via de centrale docentomgeving en mag geen eigen loginflow meer bevatten');
assert.ok(assessmentPage.includes('app_metadata?.role'), 'Docentinterface moet een server-beheerde docentrol controleren');
assert.ok(adminPage.includes('function isAdmin(user)') && adminPage.includes('user?.app_metadata?.role==="admin"'), 'Beheeromgeving moet de server-beheerde adminrol controleren');
assert.ok(adminPage.includes('signInWithPassword') && !adminPage.includes('signUp('), 'Beheeromgeving mag geen openbare registratie aanbieden');
assert.ok(adminPage.includes('WORKFLOW_API') && adminPage.includes('site_usage_events'), 'Beheeromgeving moet de actuele Examenverwerker-download en gebruiksstatistieken tonen');
assert.ok(!/exam_ingest_jobs|inventory-exam-upload|ChatGPT-verwerkingspakket|id="files"/i.test(adminPage), 'Beheeromgeving mag geen tweede exameninvoerroute bevatten');
const usageScript = fs.readFileSync('assets/site-analytics.js', 'utf8').replace('import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm";', '');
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
assert.ok(html.includes('feedback-login-link') && html.includes('app_metadata?.role') && html.includes('auth.getUser()'), 'Publicatiestemmen moeten gekoppeld zijn aan een servergeverifieerd docentaccount');
assert.ok(!html.includes('signInAnonymously'), 'De openbare bibliotheek mag voor het stemmen geen anonieme Auth-accounts aanmaken');
assert.ok(html.includes('persistSession:true') && html.includes('autoRefreshToken:true'), 'De bibliotheek moet dezelfde persistente docentauthenticatie gebruiken als de centrale omgeving');
assert.ok(practiceSetReportPage.includes('./docentomgeving.html?next=') && !practiceSetReportPage.includes('signInWithOtp'), 'Rapportage moet via de centrale docentaanmelding worden geopend'); 
const publicationFeedbackMigration = fs.readFileSync('supabase/migrations/20261223213000_publication_feedback_teacher_votes.sql', 'utf8');
assert.ok(publicationFeedbackMigration.includes('Teachers can insert their own publication feedback') && publicationFeedbackMigration.includes('app_metadata'), 'Publicatiestemmen moeten RLS-beveiligd zijn voor eigen docentaccounts');
assert.ok(publicationFeedbackMigration.includes('primary key (user_id, publication_id, audience)'), 'Elke docent moet per publicatie en doelgroep een afzonderlijke stem kunnen bewaren');
assert.ok(publicationFeedbackMigration.includes('grant execute on function public.publication_feedback_totals() to anon, authenticated'), 'De openbare bibliotheek moet alleen geaggregeerde stemtotalen kunnen ophalen');
assert.ok(!/delete\\s+from\\s+public\\.publication_feedback/i.test(publicationFeedbackMigration), 'Historische anonieme publicatiestemmen mogen niet worden verwijderd');

const counts = publications.reduce((result, item) => {
  result[item.page] = (result[item.page] || 0) + 1;
  return result;
}, {});
console.log(`Validatie geslaagd: ${publications.length} publicaties; nieuwe oefendatabase ${sourceTotals.examCount} examens, ${sourceTotals.questionCount} vragen en ${sourceTotals.contextGroupCount} contextgroepen; legacy-inventaris ${examQuestions.length + openExamQuestions.length} vragen en ${examContexts.length} contextrecords; ${inlineScripts.length} JavaScript-blok(ken) syntactisch geldig.`);
