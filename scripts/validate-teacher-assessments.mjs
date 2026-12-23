import fs from 'node:fs';
import assert from 'node:assert/strict';
const page=fs.readFileSync('toetsen.html','utf8');
const studentPage=fs.readFileSync('gedeelde-oefenset.html','utf8');
const examPage=fs.readFileSync('examenoefenen.html','utf8');
const reportPage=fs.readFileSync('oefenset-rapportage.html','utf8');
const reporting=fs.readFileSync('supabase/migrations/20261223120000_teacher_practice_set_progress_reporting.sql','utf8');
const sql=fs.readFileSync('supabase/migrations/20261215183155_teacher_practice_sets.sql','utf8');
const updates=fs.readFileSync('supabase/migrations/20261222190000_allow_published_practice_set_updates.sql','utf8');
for(const rpc of ['create_teacher_practice_set','update_teacher_practice_set','publish_teacher_practice_set']) assert.ok(page.includes(rpc),'Docentfrontend mist RPC '+rpc);
assert.ok(studentPage.includes('examenoefenen.html?oefenen=')&&studentPage.includes('location.replace'),'Gedeelde oefenlinks moeten naar de normale oefenmodule doorsturen');
assert.ok(examPage.includes('get_public_teacher_practice_set')&&examPage.includes('question_id'),'Normale leerlingomgeving moet de gedeelde set als lijst met vraag-ID\'s ophalen');
assert.ok(examPage.includes('record_teacher_practice_set_progress')&&examPage.includes('record_teacher_practice_set_first_attempt'),'Normale leerlingomgeving mist setgebonden voortgangs- of eerste-pogingenregistratie');
const answerSaveStart=examPage.indexOf('function saveAnswer(id,value){');
const answerSave=answerSaveStart>=0?examPage.slice(answerSaveStart,examPage.indexOf('\n',answerSaveStart)):'';
assert.ok(answerSave.includes('queueLearnerProgressSync(id)')&&answerSave.includes('queueLearnerFirstAttempt(question)')&&!answerSave.includes('queuePracticeSetProgress')&&!answerSave.includes('queuePracticeSetFirstAttempt'),'Gewijzigde antwoorden moeten via de bestaande leerlingroutering worden opgeslagen, zonder dubbele setregistratie');
const progressDispatcher=examPage.slice(examPage.indexOf('function queueLearnerProgressSync'),examPage.indexOf('function readLearnerPending'));
assert.ok(progressDispatcher.includes('if(activePracticeSet){queuePracticeSetProgress(questionId);return;}'),'De centrale voortgangsrouter moet setvoortgang registreren in setmodus');
const firstAttemptDispatcher=examPage.slice(examPage.indexOf('function queueLearnerFirstAttempt'),examPage.indexOf('async function syncPendingLearnerFirstAttempts'));
assert.ok(firstAttemptDispatcher.includes('if(activePracticeSet&&!forceGlobal)return queuePracticeSetFirstAttempt(q);'),'De centrale eerste-pogingsrouter moet setpogingen registreren in setmodus');
const controlBinding=examPage.slice(examPage.indexOf('function bindQuestionControls'),examPage.indexOf('function bindAiCoach'));
assert.ok(controlBinding.includes('queueLearnerProgressSync(q.id)')&&controlBinding.includes('queueLearnerFirstAttempt(q)'),'Antwoordmodel- en scoreacties moeten via dezelfde leerlingroutering lopen');

assert.ok(examPage.includes('practiceSetPreparing')&&examPage.includes('Verlaat deze oefenset'),'Setmodus moet toegang en een expliciete uitgang afhandelen');
assert.ok(examPage.includes('async function leavePracticeSet()')&&examPage.includes('await syncPendingPracticeSetFirstAttempts()')&&examPage.includes('Niet alle eerste pogingen konden online worden opgeslagen'),'Verlaten moet openstaande voortgang en eerste pogingen veilig wegschrijven vóór navigatie');
assert.ok(examPage.includes('document.querySelectorAll("#examFilters select,#examFilters input,#examFilters button").forEach(control=>{control.disabled=true;})'),'Alle filters en resetacties moeten tijdens een docentgestuurde oefenset uitgeschakeld zijn');

assert.ok(reportPage.includes('get_teacher_practice_set_report')&&reportPage.includes('AI vóór eerste poging'),'Docentrapportage mist veilige rapportage van eerste pogingen en AI-indicator');
assert.ok(reporting.includes("'independent_earned_points'")&&reporting.includes("'independent_possible_points'")&&reporting.includes('not a.ai_used_before_attempt'),'Rapportage moet punten met AI vooraf afzonderen van zelfstandige eerste-pogingspunten');
assert.ok(reportPage.includes('independent_earned_points')&&reportPage.includes('Punten totaal')&&reportPage.includes('Zelfstandig')&&reportPage.includes('niet meegeteld als zelfstandig'),'Docentrapportage moet totaalscore en zelfstandige score afzonderlijk tonen en AI vóór de eerste poging duidelijk markeren');
assert.ok(reporting.includes('create or replace function public.record_bioscope_ai_assistance(p_user_id uuid,p_question_id text)') &&
 reporting.includes('create or replace function public.record_bioscope_ai_assistance(p_user_id uuid,p_question_id text,p_practice_set_id uuid)') &&
 reporting.includes('grant execute on function public.record_bioscope_ai_assistance(uuid,text) to service_role;'),
 'AI-registratie moet zowel de bestaande twee-argumenten Worker-RPC als de nieuwe setgebonden variant ondersteunen');
assert.ok(page.includes('oefenset-rapportage.html?id=')&&page.includes('Rapportage'),'Mijn oefensets moet gepubliceerde sets naar hun rapportage kunnen openen');
assert.ok(page.includes('return dataset.questions.filter(q=>chosen.has(q.id)).map(q=>({question_id:q.id}))'),'Oefensets moeten alleen vraag-ID\'s opslaan, geen snapshots of feedbackkopieën');
assert.ok(
 reporting.includes('alter column question_snapshot drop not null') &&
 reporting.includes("jsonb_build_object('question_id',i.question_id,'position',i.position)") &&
 reporting.includes("case when i.question_snapshot is not null then jsonb_build_object('question',i.question_snapshot,'feedback',i.feedback) else '{}'::jsonb end"),
 'Nieuwe oefensets moeten alleen vraag-ID\'s teruggeven; oude snapshots blijven uitsluitend voor bestaande sets compatibel'
);
for(const table of ['teacher_practice_sets','teacher_practice_set_items']) {
 assert.ok(sql.includes('create table if not exists public.'+table),'Migratie mist tabel '+table);
 assert.ok(sql.includes('alter table public.'+table+' enable row level security'),'RLS ontbreekt voor '+table);
}
assert.ok(!/teacher_assessment_attempts|submit_teacher_assessment|manual_points|teacher_feedback|beoordeling opslaan/i.test(studentPage),'Gedeelde oefenmodule bevat nog summatieve inlever- of beoordelingslogica');
assert.ok(studentPage.includes('kan je docent je voortgang')&&studentPage.includes('Er wordt geen cijfer gegeven'),'Leerling moet vooraf geïnformeerd worden over zichtbare voortgang en dat de set geen cijfer oplevert');
assert.ok(examPage.includes('function renderQuestion(q,index)')&&examPage.includes('answerModelMarkup(q)'),'De gedeelde set moet de bestaande vraagweergave en antwoordmodellen gebruiken');
assert.ok(page.includes('filter-end') && page.includes('matches("end",c.end)'),'Docent moet ook op eindterm kunnen filteren');
assert.ok(page.includes('const filterOptions=new Map(),filterSelections=new Map()') && page.includes('filterOptions.set(def.id,values)') && page.includes('chosen.has(String(value??""))'),'Alle filters moeten hun meerkeuzeselecties uit de examendataset verwerken');
assert.ok(['level','year','type','theme','concept','end'].every(id=>page.includes('id="filter-'+id+'"')) && page.includes('class="multi-filter-all"') && page.includes('label.className="multi-filter-option"') && page.includes('input.type="checkbox"'),'Alle zes filtervelden moeten selectievakjes en een bovenste alles-schakelaar gebruiken');
assert.ok(page.includes('masterText.textContent=all?"Deselecteer alles":"Selecteer alles"') && page.includes('master.indeterminate=chosen.size>0&&!all'),'De alles-schakelaar moet alle/gedeeltelijke selectie herkenbaar tonen');
assert.ok(page.includes('read:q=>q.year') && page.includes('Number(a)-Number(b)'),'Jaartalfilter moet alle beschikbare examenjaren dynamisch en chronologisch uit de dataset vullen');
assert.ok(!['<option>2021</option>','<option>2022</option>','<option>2023</option>','<option>2024</option>','<option>2025</option>','<option>2026</option>'].some(option=>page.includes(option)),'Examenjaren mogen niet hardcoded in de HTML staan');
assert.ok(page.includes('class="set-builder"') && page.includes('class="panel set-meta"') && page.indexOf('class="set-meta"')<page.indexOf('class="set-builder"') && page.indexOf('class="set-builder"')<page.indexOf('id="filter-level"') && page.includes('class="layout"'),'Oefenset-bediening moet onderdeel zijn van het bovenste Nieuwe oefenset-kader, boven de filters en de vraagbank');
assert.ok(!page.includes('<h2>Oefenset</h2>'),'Het dubbele kopje Oefenset mag niet onder de scheidingslijn in het bovenste kader staan');
assert.ok(page.includes('grid-template-columns:minmax(0,1.22fr) minmax(0,1.97fr)'),'Desktop moet de vrijgekomen middelste kolomruimte aan het contextleesvenster toewijzen');
assert.ok(page.includes('.set-builder-actions{display:flex') && page.includes('.set-builder{display:grid;'),'Oefenset-bediening moet horizontaal worden opgebouwd');
assert.ok(page.includes('className="reader-images"') && page.includes('gap:12px'),'Context- en vraagfragmenten moeten compact als afbeeldingen met iets ruimere tussenruimte worden gestapeld');
assert.ok(page.includes('questionNumbers||[]') && page.includes('emittedFragments') && page.includes('leadingFragments'),'Het contextleesvenster moet de contextfragmenten per vraag verweven zoals in de oefenmodule');
assert.ok(!page.includes('reader-fragment') && !page.includes('reader-label'),'Het contextleesvenster mag geen overbodige tekstblokken rond fragmenten tonen');
assert.ok(page.includes('"Deselecteer context"') && page.includes('items.every(q=>selected.has(q.id))') && page.includes('selected.delete(q.id)'),'Een volledig geselecteerde context moet met dezelfde knop in één keer kunnen worden gedeselecteerd');
assert.ok(page.includes('return dataset.questions.filter(q=>chosen.has(q.id)).map(q=>({question_id:q.id}))'),'Oefensets moeten alleen vraag-ID\'s opslaan en mogen geen antwoordmodel of feedback kopiëren');
assert.ok(page.includes('./docentomgeving.html?next=')&&!page.includes('signInWithOtp')&&!page.includes('teacher-email'),'De oefensetbouwer mag geen eigen registratie- of loginformulier bevatten; toegang loopt via de centrale docentomgeving');
assert.ok(examPage.includes('signInAnonymously()') && examPage.includes('storageKey:"bioscope-learner-auth"'),'Leerling moet de bestaande leerlingauthenticatie gebruiken voor de deelcode-RPC');
assert.ok(studentPage.includes('id="student-code"') && studentPage.includes('id="open-student-set"'),'Leerling moet in de leerlingomgeving een oefencode kunnen invoeren');
assert.ok(!page.includes('id="student-code"')&&!page.includes('id="student-view"'),'De docentomgeving mag geen leerlingcode-invoer of leerling-oefenomgeving tonen');
assert.ok(page.includes('location.replace("./examenoefenen.html?oefenen="'),'Oude gedeelde links moeten naar de normale leerlingmodule doorsturen');
assert.ok(page.includes('teacherMode=new URLSearchParams(location.search).get("docent")==="1"') && page.includes('location.replace(teacherMode?portalTarget:"./gedeelde-oefenset.html")') && page.includes('supabase.auth.getUser()') && page.includes('user.app_metadata?.role'),'Een bezoeker op de docentroute moet via de centrale login en servergeverifieerde rolcontrole gaan; de oude leerlingroute blijft intact');
assert.ok(fs.readFileSync('bibliotheek.html','utf8').includes('href="./toetsen.html?docent=1"'),'De interne docentnavigatie moet expliciet de docentomgeving openen');
assert.ok(fs.readFileSync('examenoefenen.html','utf8').includes('href="./gedeelde-oefenset.html"'),'De leerlingingang moet rechtstreeks naar de aparte gedeelde-oefensetpagina verwijzen');
assert.ok(updates.includes("status in ('draft','published')") && updates.includes('returning status into v_status'),'De update-RPC moet concepten en gedeelde sets kunnen bijwerken en hun status behouden');
assert.ok(!/access_code\s*=|published_at\s*=/.test(updates),'Bijwerken mag deelcode en publicatiedatum niet wijzigen');
assert.ok(sql.includes('bioscope_private.get_public_teacher_practice_set') && sql.includes('security definer set search_path=\'\''),'De beperkte deelcode-opvraag moet via een private, afgeschermde helper lopen');
for(const rpc of ['create_teacher_practice_set','update_teacher_practice_set','publish_teacher_practice_set']) {
 const source=rpc==='update_teacher_practice_set'?updates:sql;
 const start=source.indexOf('create or replace function public.'+rpc);
 const end=source.indexOf('$fn$;',start);
 assert.ok(start>=0&&end>start&&source.slice(start,end).includes("security definer set search_path=''"),'RPC '+rpc+' moet als SECURITY DEFINER met lege search_path draaien');
}
assert.ok(sql.includes("returns jsonb language sql stable security invoker set search_path=''"),'De publieke deelcode-wrapper moet SECURITY INVOKER blijven');
assert.ok(sql.includes('revoke insert,update,delete on public.teacher_practice_sets,public.teacher_practice_set_items from authenticated'),'Docenten mogen tabellen niet rechtstreeks wijzigen; schrijfacties lopen via gecontroleerde RPCs');
assert.ok(sql.includes('grant select on public.teacher_practice_sets,public.teacher_practice_set_items to authenticated'),'Docenten moeten hun eigen oefensets via RLS kunnen uitlezen');
assert.ok(page.includes('app_metadata?.role')&&sql.includes("in ('admin','teacher')"),'Alleen server-beheerde docentrollen mogen sets maken');
const start=page.indexOf('<script type="module">')+'<script type="module">'.length,end=page.indexOf('</script>',start);
assert.ok(end>start,'Module-script ontbreekt');
new Function(page.slice(start,end).replace('import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm";',''));
const studentStart=studentPage.indexOf('<script>')+'<script>'.length,studentEnd=studentPage.indexOf('</script>',studentStart);
assert.ok(studentStart>= '<script>'.length && studentEnd>studentStart,'Doorstuur-script van gedeelde oefensets ontbreekt');
new Function(studentPage.slice(studentStart,studentEnd));
console.log('BioScope oefensets: docent-/leerlingroutes, syntaxis, rollen, RLS, deelcode, bewerken van gedeelde sets en feedback gecontroleerd; geen inlever- of cijferlogica.');

assert.ok(page.includes('document.querySelectorAll(".multi-filter-dropdown[open]")') && page.includes('if(!details.contains(event.target))details.open=false'),'Dropdownfilters moeten sluiten bij klikken buiten de dropdown');
assert.ok(page.includes('id="set-meta"') || page.includes('class="panel set-meta"'),'Naam en instructie moeten in een apart bovenste kader staan');
assert.ok(page.includes('for="set-title"') && page.includes('for="set-instructions"') && page.indexOf('class="panel set-meta"')<page.indexOf('id="filter-level"'),'Naam en leerdoel moeten boven het filterkader staan');
assert.ok(page.indexOf('id="filter-level"')<page.indexOf('id="source-count"') && page.indexOf('id="source-count"')<page.indexOf('id="visible-count"'),'Database-totalen moeten onder de filters staan en de zichtbare-vragenteller bij de vraagbank');
assert.ok(page.indexOf('Vragen zijn per examencontext gegroepeerd.')<page.indexOf('id="visible-count"') && page.indexOf('id="visible-count"')<page.indexOf('class="question-selection-actions"'),'De zichtbare-vragenteller moet bij de vraagbank staan, boven de selectieknoppen');
assert.ok(/<div class="set-builder-heading" id="set-builder-heading">[\s\S]*?<button id="clear-selection"/.test(page),'Wis selectie moet onder de teller van geselecteerde vragen staan');
assert.ok(page.includes('id="select-visible"') && page.includes('id="deselect-visible"') && page.includes('class="question-selection-actions"'),'Vraagbank moet Selecteer alles en Deselecteer alles naast elkaar tonen');
assert.ok(page.includes('flex-direction:column') && page.includes('class="set-builder-actions"'),'Concept opslaan en Oefenset delen moeten onder elkaar staan');
assert.ok(page.includes('id="shuffle" type="checkbox"> Vraagvolgorde willekeurig'),'Willekeurige vraagvolgorde moet standaard uit staan');
assert.ok(page.includes('id="tab-my-sets"') && page.includes('id="tab-new-set"') && page.indexOf('id="tab-my-sets"')<page.indexOf('id="tab-new-set"'),'Docentomgeving moet tabbladen Mijn oefensets en Nieuwe oefenset bevatten');
assert.ok(page.includes('id="my-sets-panel" class="teacher-tab-panel"') && page.includes('id="new-set-panel" class="teacher-tab-panel hidden"'),'Mijn oefensets moet standaard zichtbaar zijn en Nieuwe oefenset standaard verborgen');
assert.ok(page.includes('aria-selected="true" aria-controls="my-sets-panel"'),'Mijn oefensets moet bij binnenkomst als actief tabblad zijn gemarkeerd');
assert.ok(page.includes('row.className="result-card practice-set-row"') && page.includes('title.className="practice-set-title"') && page.includes('state.className="practice-set-status"') && page.includes('count.className="practice-set-count"') && page.includes('actions.className="practice-set-actions"'),'Bestaande oefensets moeten naam, status, aantal vragen en actie als afzonderlijke naast-elkaar-velden tonen');
assert.ok(page.includes('function showTeacherTab(tab)') && page.includes('showTeacherTab("mine")') && page.includes('showTeacherTab("new")'),'Tabwissel moet worden gebruikt bij opslaan en conceptbewerking');
assert.ok(page.includes('function updateEditorTabLabel()') && page.includes('editingId?"Oefenset bewerken":"Oefenset maken"') && page.includes('updateEditorTabLabel();const mine=tab==="mine"'),'Tweede tab moet Oefenset maken of Oefenset bewerken heten afhankelijk van de bewerkstatus');
assert.ok(page.includes('editingId=null;editingPublished=false;updateEditorTabLabel();'),'Na opslaan of delen moet de tabnaam terugschakelen naar Oefenset maken');
assert.ok(page.includes('function markEditorChanged()')&&page.includes('function performAutosave(state)')&&page.includes('scheduleAutosave()'),'Wijzigingen in de oefenseteditor moeten automatisch worden opgeslagen');
assert.ok(page.includes('localStorage.setItem(recoveryKey')&&page.includes('function restoreEditorRecovery()')&&page.includes('id="recovery-notice"'),'Een lokale herstelkopie moet na herladen kunnen worden teruggezet');
assert.ok(page.includes('state.editingPublished||editingPublished')&&page.includes('gaan pas live na'),'Wijzigingen aan een gepubliceerde oefenset mogen niet automatisch live gaan');

