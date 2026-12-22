import fs from 'node:fs';
import assert from 'node:assert/strict';
const page=fs.readFileSync('toetsen.html','utf8');
const sql=fs.readFileSync('supabase/migrations/20261215183155_teacher_practice_sets.sql','utf8');
for(const rpc of ['create_teacher_practice_set','update_teacher_practice_set','publish_teacher_practice_set','get_public_teacher_practice_set']) assert.ok(page.includes(rpc),'Frontend mist RPC '+rpc);
for(const table of ['teacher_practice_sets','teacher_practice_set_items']) {
 assert.ok(sql.includes('create table if not exists public.'+table),'Migratie mist tabel '+table);
 assert.ok(sql.includes('alter table public.'+table+' enable row level security'),'RLS ontbreekt voor '+table);
}
assert.ok(!/teacher_assessment_attempts|submit_teacher_assessment|manual_points|teacher_feedback|beoordeling opslaan/i.test(page),'Oefenmodule bevat nog summatieve inlever- of beoordelingslogica');
assert.ok(page.includes('Er wordt niets ingeleverd of becijferd'),'Leerling moet weten dat het om oefenen gaat, zonder inlevering of cijfer');
assert.ok(page.includes('Bekijk feedback')&&page.includes('answerText'),'Leerling moet feedback en antwoordmodel kunnen bekijken');
assert.ok(page.includes('correctAnswerLetter'),'Meerkeuze-feedback moet het juiste antwoord kunnen tonen');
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
assert.ok(page.includes('q.optionsReviewed===false?null:'),'Niet-gecontroleerde meerkeuze-antwoorden mogen niet als correctiemodel worden getoond');
assert.ok(page.includes('shouldCreateUser:false'),'Docentregistratie mag niet openbaar zijn');
assert.ok(page.includes('signInAnonymously()'),'Leerling moet een anonieme sessie starten voor de deelcode-RPC');
assert.ok(page.includes('id="student-code"') && page.includes('id="open-student-set"'),'Leerling moet een oefencode handmatig kunnen invoeren');
assert.ok(sql.includes('bioscope_private.get_public_teacher_practice_set') && sql.includes('security definer set search_path=\'\''),'De beperkte deelcode-opvraag moet via een private, afgeschermde helper lopen');
for(const rpc of ['create_teacher_practice_set','update_teacher_practice_set','publish_teacher_practice_set']) {
 const start=sql.indexOf('create or replace function public.'+rpc);
 const end=sql.indexOf('$fn$;',start);
 assert.ok(start>=0&&end>start&&sql.slice(start,end).includes("security definer set search_path=''"),'RPC '+rpc+' moet als SECURITY DEFINER met lege search_path draaien');
}
assert.ok(sql.includes("returns jsonb language sql stable security invoker set search_path=''"),'De publieke deelcode-wrapper moet SECURITY INVOKER blijven');
assert.ok(sql.includes('revoke insert,update,delete on public.teacher_practice_sets,public.teacher_practice_set_items from authenticated'),'Docenten mogen tabellen niet rechtstreeks wijzigen; schrijfacties lopen via gecontroleerde RPCs');
assert.ok(sql.includes('grant select on public.teacher_practice_sets,public.teacher_practice_set_items to authenticated'),'Docenten moeten hun eigen oefensets via RLS kunnen uitlezen');
assert.ok(page.includes('app_metadata?.role')&&sql.includes("in ('admin','teacher')"),'Alleen server-beheerde docentrollen mogen sets maken');
const start=page.indexOf('<script type="module">')+'<script type="module">'.length,end=page.indexOf('</script>',start);
assert.ok(end>start,'Module-script ontbreekt');
new Function(page.slice(start,end).replace('import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm";',''));
console.log('BioScope oefensets: syntaxis, rollen, RLS, deelcode en feedback gecontroleerd; geen inlever- of cijferlogica.');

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
assert.ok(page.includes('editingId=null;updateEditorTabLabel();'),'Na opslaan of delen moet de tabnaam terugschakelen naar Oefenset maken');

