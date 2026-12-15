import fs from 'node:fs';
import assert from 'node:assert/strict';
const page=fs.readFileSync('toetsen.html','utf8');
const sql=fs.readFileSync('supabase/migrations/20261215000000_teacher_assessments.sql','utf8');
for(const rpc of ['create_teacher_assessment','publish_teacher_assessment','get_public_teacher_assessment','submit_teacher_assessment']) assert.ok(page.includes(rpc), 'Frontend mist RPC '+rpc);
for(const table of ['teacher_assessments','teacher_assessment_items','teacher_assessment_attempts']) {
 assert.ok(sql.includes('create table if not exists public.'+table), 'Migratie mist tabel '+table);
 assert.ok(sql.includes('alter table public.'+table+' enable row level security'), 'RLS ontbreekt voor '+table);
}
const publicFn=sql.split('create or replace function public.get_public_teacher_assessment')[1]?.split('create or replace function public.submit_teacher_assessment')[0]||'';
assert.ok(publicFn.includes('question_snapshot')&&!publicFn.includes('answer_key'),'Correctiesleutels lekken niet naar leerlingfunctie');
assert.ok(page.includes('answer_key:{correctAnswerLetter:q.correctAnswerLetter||null,answerText:q.answerText||""'), 'Docentinzending moet het officiële antwoordmodel bewaren');
assert.ok(page.includes('teacher_assessment_items(question_id,question_snapshot,answer_key,max_points)'), 'Beoordelingsscherm moet het antwoordmodel ophalen');
assert.ok(page.includes('Correctiemodel: ') && page.includes('item?.answer_key?.answerText'), 'Docent moet het correctiemodel bij leerlingantwoorden kunnen raadplegen');
assert.ok(!publicFn.includes('answer_key'), 'Publieke leerling-RPC mag geen antwoordmodel teruggeven');
assert.ok(page.includes('shouldCreateUser:false'),'Docentregistratie mag niet openbaar zijn');
assert.ok(page.includes('q.interactionType==="gesloten"') && page.includes('closedAnswerItemCount'), 'Leerlingafname moet gestructureerde gesloten antwoordvormen ondersteunen');
assert.ok(page.includes('session.user.app_metadata?.role') && sql.includes("in ('admin','teacher')"), 'Alleen accounts met een server-beheerde docent- of beheerdersrol mogen toetsen maken');
const moduleStart=page.indexOf('<script type="module">');
const moduleBodyStart=moduleStart+'<script type="module">'.length;
const moduleEnd=page.indexOf('</script>',moduleBodyStart);
const moduleSource=moduleStart>=0&&moduleEnd>moduleBodyStart?page.slice(moduleBodyStart,moduleEnd):'';
assert.ok(moduleSource,'Module-script ontbreekt');
new Function(moduleSource.replace('import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm";',''));
console.log('Toetsomgeving: frontendsyntax, RLS-tabellen, RPC-koppelingen en afscherming van antwoordmodellen gecontroleerd.');
