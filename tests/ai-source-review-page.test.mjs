import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const htmlPath = path.join(here, "..", "ai-exam-bundles", "review.html");
const html = fs.readFileSync(htmlPath, "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/gi)];

assert.equal(scripts.length, 1, "De reviewpagina moet één eigen inline script bevatten.");
const script = scripts[0][1];
assert.doesNotThrow(() => new Function(script), "Het reviewscript moet syntactisch geldig JavaScript zijn.");

assert.match(html, /AI-examenhulp — broncontrole/);
assert.match(html, /Alleen-lezen reviewomgeving/);
assert.match(html, /Er wordt niets naar GitHub, Supabase, Cloudflare of een andere server verstuurd/);
assert.match(script, /EXPECTED_REVIEW_COUNT\s*=\s*8/);
assert.match(script, /EXPECTED_EVALUATION_CASE_COUNT\s*=\s*10/);
assert.match(script, /reviewed-question-ids\.json/);
assert.match(script, /model-evaluation-cases\.json/);

assert.match(script, /JSON\.stringify\(ids\)\s*!==\s*JSON\.stringify\(evalIds\)/,
  "De acht reviewkandidaten moeten exact overeenkomen met de unieke vragen uit de tien benchmarkgevallen.");
assert.match(script, /entry\.bundleSha256/);
assert.match(script, /record\.sourceFingerprint\s*!==\s*entry\.sourceFingerprint/);
assert.match(script, /bundle\.sourceFingerprint\s*!==\s*entry\.sourceFingerprint/);
assert.match(script, /bundle\.review\.status\s*!==\s*\(isApproved\s*\?\s*"approved"\s*:\s*"pending"\)/,
  "Een reeds goedgekeurde kandidaat en een pending kandidaat moeten beide veilig kunnen worden ingelezen.");
assert.match(script, /crypto\.subtle\.digest\("SHA-256", bundleResult\.bytes\)/);
assert.match(script, /crypto\.subtle\.digest\("SHA-256", bytes\)/);
assert.match(script, /safeRawUrl\(asset\.url\)/);
assert.match(script, /safeRawUrl\(source\.url\)/);

assert.match(script, /checks\.some\(function \(item\) \{ return !decision\.checks\[item\.id\]; \}\)/,
  "Een goedkeuring vereist alle inhoudelijke checklistonderdelen.");
assert.match(script, /state\.imageStatus\.get\(asset\.url\)\s*!==\s*true/,
  "Een goedkeuring vereist SHA-256-controle van alle bronafbeeldingen.");
assert.match(script, /Score per aantal correct beantwoorde onderdelen/);
assert.match(script, /correctCount \+ " van " \+ itemCount/);
assert.match(script, /if \(d\.decision === "approved"\)/
  "Alleen een expliciete menselijke goedkeuringskeuze mag in de approval patch komen.");
assert.match(script, /candidate\.alreadyApproved\) return/,
  "Reeds gepubliceerde goedkeuringen mogen niet opnieuw worden gewijzigd.");
assert.match(script, /if \(d\.decision === "pending"\) return/,
  "Onbesliste kandidaten mogen niet als goedgekeurd worden geëxporteerd.");
assert.match(script, /decision\.decision = "changes_required"/);
assert.match(script, /reject\.textContent = "Controle nodig"/,
  "De reviewer registreert een aandachtspunt, geen definitief correctieverzoek.");
assert.match(script, /Controle nodig: dit aandachtspunt is opgeslagen/);
assert.match(script, /value\.correctionRequired = false/,
  "Oude lokaal opgeslagen blokkadevlaggen worden niet-blokkerend gemigreerd.");
assert.doesNotMatch(script, /decision\.correctionRequired === true\) return/,
  "Een controlepunt mag latere goedkeuring van dezelfde bronversie niet blokkeren.");
assert.doesNotMatch(script, /input\.disabled = Boolean\(decision\.correctionRequired\)/,
  "Een controlepunt mag de checklist niet vergrendelen.");
assert.match(script, /!decision\.notes\.trim\(\)/,
  "Een brongoedkeuring vereist een concrete menselijke reviewnotitie.");
assert.match(script, /localStorage\.setItem/);
assert.match(script, /sourceFingerprint:\s*state\.manifest\?\.questions\?\.\[id\]\?\.sourceFingerprint/,
  "Lokale beslissingen moeten aan de exacte bronfingerprint worden gekoppeld.");
assert.match(script, /saved\.sourceFingerprint\s*===\s*expectedFingerprint/,
  "Een lokale review mag nooit worden hergebruikt bij een gewijzigde bronfingerprint.");
assert.match(script, /!decision\.notes\.trim\(\)/,
  "Een brongoedkeuring vereist een inhoudelijke reviewnotitie.");
assert.match(script, /decision\.correctionRequired === true\) return/,
  "Een correctieverzoek moet blijvend blokkeren zolang dezelfde fingerprint actief is.");
assert.match(script, /decision\.correctionRequired = true/);
assert.match(script, /input\.disabled = Boolean\(decision\.correctionRequired\)/);

assert.match(script, /approvalPatch:\s*approvalPatch/);
assert.match(script, /approvalProblem\(/,
  "De export moet iedere lokale goedkeuring opnieuw valideren voordat hij wordt opgenomen.");
assert.match(script, /human_source_review_export_not_a_deployment/);

assert.equal((script.match(/function showMessage/g) || []).length, 1,
  "De reviewpagina mag maar één definitie van de statusmelding bevatten.");
assert.doesNotMatch(script, /\bXMLHttpRequest\b|\bsendBeacon\b|\.innerHTML\b/,
  "De reviewpagina mag geen alternatieve of onveilige schrijf-/HTML-invoerroute bevatten.");
assert.doesNotMatch(script, /method\s*:\s*["']POST["']/i,
  "De reviewpagina mag geen POST-verzoeken versturen.");

console.log("AI-bronreviewpagina: integriteits-, privacy- en exportcontroles geslaagd.");
