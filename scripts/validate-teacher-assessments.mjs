import fs from 'node:fs';
import assert from 'node:assert/strict';
const page=fs.readFileSync('toetsen.html','utf8');
const sql=fs.readFileSync('supabase/migrations/20261215000000_teacher_practice_sets.sql','utf8');
for(const rpc of ['create_teacher_practice_set','update_teacher_practice_set','publish_teacher_practice_set','get_public_teacher_practice_set']) assert.ok(page.includes(rpc),'Frontend mist RPC '+rpc);
for(const table of ['teacher_practice_sets','teacher_practice_set_items']) {
 assert.ok(sql.includes('create table if not exists public.'+table),'Migratie mist tabel '+table);
 assert.ok(sql.includes('alter table public.'+table+' enable row level security'),'RLS ontbreekt voor '+table);
}
assert.ok(!/teacher_assessment_attempts|submit_teacher_assessment|manual_points|teacher_feedback|beoordeling opslaan/i.test(page),'Oefenmodule bevat nog summatieve inlever- of beoordelingslogica');
assert.ok(page.includes('Er wordt niets ingeleverd of becijferd'),'Leerling moet weten dat het om oefenen gaat, zonder inlevering of cijfer');
assert.ok(page.includes('Bekijk feedback')&&page.includes('answerText'),'Leerling moet feedback en antwoordmodel kunnen bekijken');
assert.ok(page.includes('correctAnswerLetter'),'Meerkeuze-feedback moet het juiste antwoord kunnen tonen');
assert.ok(page.includes('filter-end') && page.includes('c.end===end'),'Docent moet ook op eindterm kunnen filteren');
assert.ok(page.includes('q.optionsReviewed===false?null:'),'Niet-gecontroleerde meerkeuze-antwoorden mogen niet als correctiemodel worden getoond');
assert.ok(page.includes('shouldCreateUser:false'),'Docentregistratie mag niet openbaar zijn');
assert.ok(page.includes('signInAnonymously()'),'Leerling moet een anonieme sessie starten voor de deelcode-RPC');
assert.ok(page.includes('id="student-code"') && page.includes('id="open-student-set"'),'Leerling moet een oefencode handmatig kunnen invoeren');
assert.ok(sql.includes('bioscope_private.get_public_teacher_practice_set') && sql.includes('security definer set search_path=\'\''),'De beperkte deelcode-opvraag moet via een private, afgeschermde helper lopen');
assert.ok(sql.includes('security invoker set search_path=\'\''),'Docent-RPCs moeten SECURITY INVOKER gebruiken');
assert.ok(page.includes('app_metadata?.role')&&sql.includes("in ('admin','teacher')"),'Alleen server-beheerde docentrollen mogen sets maken');
const start=page.indexOf('<script type="module">')+'<script type="module">'.length,end=page.indexOf('</script>',start);
assert.ok(end>start,'Module-script ontbreekt');
new Function(page.slice(start,end).replace('import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm";',''));
console.log('BioScope oefensets: syntaxis, rollen, RLS, deelcode en feedback gecontroleerd; geen inlever- of cijferlogica.');
