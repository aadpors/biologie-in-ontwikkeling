import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import { runInNewContext } from "node:vm";

const html = fs.readFileSync("bibliotheek.html", "utf8");
const rendererStart = html.indexOf("list.forEach(x=>{");
const rendererEnd = html.indexOf("\n$('source-heading')", rendererStart);
assert.ok(rendererStart >= 0 && rendererEnd > rendererStart, "Publication renderer must be present.");
const renderer = html.slice(rendererStart, rendererEnd);
const helperBlock = html.match(
  /function escapeHtml\(value\)\{[\s\S]*?\n\}\nfunction safeExternalUrl\(value\)\{[\s\S]*?\n\}/
);
assert.ok(helperBlock, "HTML and URL safety helpers must be present.");

const sandbox = { URL };
runInNewContext(
  helperBlock[0] +
    "; globalThis.escapeHtml = escapeHtml; globalThis.safeExternalUrl = safeExternalUrl;",
  sandbox
);

test("publication text is encoded before it reaches innerHTML", () => {
  assert.equal(
    sandbox.escapeHtml('<img src=x onerror="alert(1)"> & it\'s'),
    "&lt;img src=x onerror=&quot;alert(1)&quot;&gt; &amp; it&#39;s"
  );
});

test("publication links accept HTTPS only", () => {
  assert.equal(sandbox.safeExternalUrl("https://example.org/article"), "https://example.org/article");
  assert.equal(sandbox.safeExternalUrl("javascript:alert(1)"), "");
  assert.equal(sandbox.safeExternalUrl("data:text/html,<script>alert(1)</script>"), "");
  assert.equal(sandbox.safeExternalUrl("http://example.org/article"), "");
});

test("dynamic publication fields and URLs are escaped in the card renderer", () => {
  for (const field of [
    "sourceQualityNote", "sourceQualityLevel", "evidenceNote", "evidenceLevel",
    "relevanceNote", "relevanceLevel", "level", "concept", "evidence",
    "lessonRoleNote", "lessonRole", "themeCluster", "language", "source",
    "theme", "title", "summary", "alignment", "why", "id", "article", "pdf", "doi"
  ]) {
    assert.ok(
      renderer.includes("${escapeHtml(x." + field + ")}") ||
        (field === "evidenceLevel" && renderer.includes("evidenceLabels[x.evidenceLevel]")) ||
        (field === "article" && renderer.includes("safeExternalUrl(x.article)")) ||
        (field === "pdf" && renderer.includes("safeExternalUrl(x.pdf)")) ||
        (field === "doi" && renderer.includes('safeExternalUrl("https://doi.org/"')),
      "Publication field must be escaped or validated: " + field
    );
    assert.ok(!renderer.includes("${x." + field + "}"), "Raw HTML interpolation remains for " + field);
  }
  assert.ok(renderer.includes("${escapeHtml(programmeLabel)}"));
  assert.ok(renderer.includes("${escapeHtml(date)}"));
  assert.ok(renderer.includes("${escapeHtml(audience)}"));
  assert.ok(renderer.includes('href="${escapeHtml(safeExternalUrl(x.article))}"'));
  assert.ok(renderer.includes('href="${escapeHtml(safeExternalUrl(x.pdf))}"'));
});

test("stored audience preference is restricted to known choices", () => {
  assert.ok(html.includes("audience=['Havo','Vwo','Beide'].includes(storedAudience)?storedAudience:''"));
});
