import fs from 'node:fs';
import assert from 'node:assert/strict';

const html = fs.readFileSync('bibliotheek.html', 'utf8');
const bioscopeHome = fs.readFileSync('index.html', 'utf8');
const examPage = fs.readFileSync('examenoefenen.html', 'utf8');
const publications = JSON.parse(fs.readFileSync('publicaties.json', 'utf8'));
const examQuestions = JSON.parse(fs.readFileSync('exam-mcq.json', 'utf8'));
const openExamQuestions = JSON.parse(fs.readFileSync('exam-open.json', 'utf8'));
const examContexts = JSON.parse(fs.readFileSync('exam-contexts.json', 'utf8'));


// BioScope v12: validate the new grouped question/context dataset independently
// from the retained legacy snippet inventory.
const datasetRoot = 'exam-data/claude-2024-2026';
const datasetManifest = JSON.parse(fs.readFileSync(datasetRoot + '/manifest.json', 'utf8'));
const rubricRecords = JSON.parse(fs.readFileSync('scripts/exam-rubricering.json', 'utf8'));
const datasetExamIds = [
  'havo-2024-t1','havo-2024-t2','havo-2025-t1','havo-2025-t2','havo-2026-t1','havo-2026-t2',
  'vwo-2024-t1','vwo-2024-t2','vwo-2025-t1','vwo-2025-t2','vwo-2026-t1','vwo-2026-t2'
];
assert.equal(datasetManifest.complete, true, 'Nieuwe examendataset moet als compleet zijn gemarkeerd');
assert.equal(datasetManifest.exams_expected, 12, 'Manifest verwacht twaalf examens');
assert.equal(datasetManifest.exams_included.length, 12, 'Alle twaalf examenbestanden moeten in het manifest staan');
assert.equal(datasetManifest.questions_expected_total, 519, 'Manifest moet 519 vragen verwachten');
assert.equal(datasetManifest.questions_included, 519, 'Manifest moet alle 519 vragen bevatten');

const rubricById = new Map(rubricRecords.map(item => [item.id.replace(/-(?:open|mcq)-(?=\\d+$)/, '-'), item]));
assert.equal(rubricById.size, 519, 'De thematische rubricering moet 519 unieke vraagrecords bevatten');
const datasetQuestionIds = new Set();
const datasetGroupIds = new Set();
const datasetThemeSet = new Set();
const datasetConceptSet = new Set();
const datasetTypeCounts = {};
let newExamQuestionCount = 0;
let newExamContextCount = 0;
for (const examId of datasetExamIds) {
  const file = datasetRoot + '/data/' + examId + '.json';
  assert.ok(fs.existsSync(file), 'Datasetbestand ontbreekt: ' + file);
  const exam = JSON.parse(fs.readFileSync(file, 'utf8'));
  assert.ok(Array.isArray(exam.contexts) && Array.isArray(exam.questions), examId + ': contexten of vragen ontbreken');
  assert.equal(exam.contexts.length > 0, true, examId + ': geen contextgroepen gevonden');
  const contextById = new Map(exam.contexts.map(context => [context.id, context]));
  assert.equal(contextById.size, exam.contexts.length, examId + ': dubbel context-ID');
  newExamContextCount += exam.contexts.length;
  for (const context of exam.contexts) {
    const groupKey = examId + '::' + context.id;
    assert.ok(!datasetGroupIds.has(groupKey), 'Dubbele contextgroep: ' + groupKey);
    datasetGroupIds.add(groupKey);
    assert.ok(context.title && Array.isArray(context.question_numbers) && context.question_numbers.length,
      groupKey + ': titel of vraagkoppeling ontbreekt');
  }
  for (const question of exam.questions) {
    const where = examId + ' vraag ' + question.number;
    newExamQuestionCount++;
    assert.ok(question.id && !datasetQuestionIds.has(question.id), where + ': ontbrekend of dubbel vraag-ID');
    datasetQuestionIds.add(question.id);
    assert.ok(['open', 'mcq'].includes(question.type), where + ': onbekend vraagtype ' + question.type);
    datasetTypeCounts[question.type] = (datasetTypeCounts[question.type] || 0) + 1;
    assert.equal(Array.isArray(question.context_ids) && question.context_ids.length === 1, true,
      where + ': iedere vraag moet aan precies één contextgroep gekoppeld zijn');
    const context = contextById.get(question.context_ids[0]);
    assert.ok(context, where + ': contextkoppeling verwijst naar een onbekend context-ID');
    assert.ok(context.question_numbers.includes(question.number), where + ': vraagnummer ontbreekt in de contextmetadata');
    const rubricId = question.id.replace(/-(\d+)$/, '-' + question.type + '-$1');
    const rubric = rubricById.get(rubricId);
    assert.ok(rubric, where + ': thematische rubriek ontbreekt (' + rubricId + ')');
    assert.ok(rubric.theme && rubric.concept, where + ': thema of concept ontbreekt');
    datasetThemeSet.add(rubric.theme);
    datasetConceptSet.add(rubric.concept);
    assert.ok(typeof question.snippet_file === 'string' && question.snippet_file.startsWith('snippets/'),
      where + ': nieuw vraagfragment ontbreekt');
    assert.ok(fs.existsSync(datasetRoot + '/' + question.snippet_file),
      where + ': nieuw PNG-fragment ontbreekt: ' + question.snippet_file);
    assert.equal(question.quality_check?.complete_question, true, where + ': vraagfragment is niet compleet verklaard');
    assert.equal(question.quality_check?.all_context_included, true, where + ': contextcontrole is niet geslaagd');
    assert.equal(question.quality_check?.all_figures_and_tables_included, true, where + ': figuren-/tabelcontrole is niet geslaagd');
  }
  for (const document of exam.source_documents || []) {
    const filePath = 'examens/' + document.filename;
    assert.ok(fs.existsSync(filePath), examId + ': bron-PDF ontbreekt: ' + filePath);
  }
}
assert.equal(newExamQuestionCount, 519, 'De nieuwe oefendatabase moet exact 519 vragen bevatten');
assert.equal(newExamContextCount, 73, 'De nieuwe oefendatabase moet exact 73 contextgroepen bevatten');
assert.equal(datasetGroupIds.size, 73, 'Elke contextgroep moet een uniek ID hebben');
assert.deepEqual(datasetTypeCounts, { open: 369, mcq: 150 }, 'Het aantal open en meerkeuzevragen wijkt af');
assert.equal(datasetThemeSet.size, 12, 'De vragen moeten een volledige thematische indeling bevatten');
assert.equal(datasetConceptSet.size, 16, 'De vragen moeten een volledige conceptindeling bevatten');
assert.ok(examPage.includes('id="groupDots"') && examPage.includes('context_ids') && examPage.includes('group.questions.map(renderQuestion)'),
  'De examenoefenmodule moet de expliciete contextkoppelingen gebruiken en vragen binnen een contextgroep tonen');
assert.ok(examPage.includes('id="theme"') && examPage.includes('id="concept"'),
  'De oefenmodule mist een thema- of conceptfilter');
assert.ok(examPage.includes('const matching=group.questions.filter(q=>'),
  'Thema- en conceptfilters moeten de vragen binnen een contextgroep filteren, niet alleen de contextselectie');
assert.ok(examPage.includes('exam-data/claude-2024-2026/') && examPage.includes('snippet_file'),
  'De nieuwe oefenmodule moet de nieuwe vraagfragmenten laden');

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
assert.ok(examPage.includes('id="groupDots"') && examPage.includes('class="context-navigation bs-panel"'),
  'De contextnavigatie moet één navigatiepunt per contextgroep bieden');
assert.ok(examPage.includes('id="theme"') && examPage.includes('id="concept"'),
  'De nieuwe thema- en conceptfilters ontbreken');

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

assert.ok(examPage.includes('Volledige uitwerkbijlage (PDF)') && examPage.includes('Aanvulling correctievoorschrift (PDF)'), 'De module moet aanwezige uitwerkbijlagen en aanvullingen kunnen tonen');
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
assert.ok(bioscopeHome.includes('href="./examenoefenen.html"') && bioscopeHome.includes('href="./bibliotheek.html"'), 'BioScope-startpagina moet rechtstreeks naar de leerling- en docentomgeving verwijzen');
assert.ok(!/<iframe\b/i.test(bioscopeHome + html), 'Startpagina en docentbibliotheek mogen niet met iframes worden ingebed');
assert.ok(!bioscopeHome.includes('bioscope-frame-height'), 'De BioScope-startpagina mag geen iframe-hoogtekoppeling bevatten');
assert.ok(html.includes('class="bs-topbar"') && html.includes('class="bs-page-hero"') && html.includes('id="tab-science"') && html.includes('id="tab-education"'), 'Docentomgeving moet de gedeelde navigatie en beide publicatieonderdelen bevatten');
const shellCss = fs.readFileSync('assets/css/bioscope-shell.css', 'utf8');
assert.ok(shellCss.includes('.bs-topbar') && shellCss.includes('.bs-page-hero') && shellCss.includes('.library-page'), 'Gedeelde BioScope-ontwerplaag ontbreekt of mist bibliotheekondersteuning');

const inlineScripts = [html, examPage]
  .flatMap(page => [...page.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].map(match => match[1]))
  .filter(source => source.trim());
assert.ok(inlineScripts.length, 'Geen inline JavaScript gevonden');
for (const [index, source] of inlineScripts.entries()) {
  // Compileert JavaScript zonder browsercode uit te voeren.
  try { new Function(source); }
  catch (error) { throw new Error(`JavaScript-blok ${index + 1} bevat een syntaxfout: ${error.message}`); }
}

assert.ok(html.includes('publication_feedback'), 'Supabase-feedbacktabel ontbreekt in frontend');
assert.ok(html.includes('publication_feedback_totals'), 'Supabase-totalenfunctie ontbreekt in frontend');
assert.ok(html.includes('signInAnonymously'), 'Anonieme authenticatie ontbreekt in frontend');

const counts = publications.reduce((result, item) => {
  result[item.page] = (result[item.page] || 0) + 1;
  return result;
}, {});
console.log('Validatie geslaagd: ' + publications.length + ' publicaties (' + (counts.science || 0) + ' vakinhoudelijk, ' + (counts.education || 0) + ' pedagogisch-didactisch); BioScope v12 ' + newExamQuestionCount + ' vragen (' + datasetTypeCounts.mcq + ' meerkeuze, ' + datasetTypeCounts.open + ' open) in ' + newExamContextCount + ' contextgroepen; ' + datasetThemeSet.size + ' thema\'s en ' + datasetConceptSet.size + ' concepten; legacy-archief gecontroleerd; ' + inlineScripts.length + ' JavaScript-blok(ken) syntactisch geldig.');
