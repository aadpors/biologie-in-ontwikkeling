import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import { runInNewContext } from "node:vm";

const html = fs.readFileSync("examenoefenen.html", "utf8");
const helperStart = html.indexOf("function esc(");
const helperEnd = html.indexOf("\nfunction unique", helperStart);
assert.ok(helperStart >= 0 && helperEnd > helperStart, "Output helpers must be present.");
const helperBlock = html.slice(helperStart, helperEnd);
assert.ok(helperBlock.includes("function safeResourceUrl(value)"), "URL validation helper must be present.");

function loadUrlHelper(href) {
  const sandbox = { window: { location: { href } }, URL };
  runInNewContext(
    helperBlock + "; globalThis.safeResourceUrl = safeResourceUrl; globalThis.esc = esc;",
    sandbox
  );
  return sandbox;
}

test("exam image and PDF source URLs allow HTTPS and safe same-origin paths only", () => {
  const helper = loadUrlHelper("https://bioscope.edu.eu.org/examenoefenen.html");
  assert.equal(helper.safeResourceUrl("https://raw.githubusercontent.com/aadpors/repo/main/source.pdf"),
    "https://raw.githubusercontent.com/aadpors/repo/main/source.pdf");
  assert.equal(helper.safeResourceUrl("./assets/exam-fragment.png"),
    "https://bioscope.edu.eu.org/assets/exam-fragment.png");
  assert.equal(helper.safeResourceUrl("javascript:alert(1)"), "");
  assert.equal(helper.safeResourceUrl("data:text/html,<script>alert(1)</script>"), "");
  assert.equal(helper.safeResourceUrl("blob:https://bioscope.edu.eu.org/id"), "");
  assert.equal(helper.safeResourceUrl("ftp://example.org/source.pdf"), "");
  assert.equal(helper.safeResourceUrl("https://user:pass@example.org/file.pdf"), "");
});

test("HTTP URLs are permitted only for local development hosts", () => {
  const helper = loadUrlHelper("http://localhost:3000/examenoefenen.html");
  assert.equal(helper.safeResourceUrl("./images/a.png"), "http://localhost:3000/images/a.png");
  assert.equal(helper.safeResourceUrl("http://example.org/a.png"), "");
});

test("question images and source documents use validated URLs before creating anchors", () => {
  const sourceAnchorStart = html.indexOf("function sourceDocumentAnchor(");
  const sourceAnchorEnd = html.indexOf("\nasync function openChunkedSourcePdf", sourceAnchorStart);
  const sourceAnchor = html.slice(sourceAnchorStart, sourceAnchorEnd);
  assert.ok(sourceAnchor.includes("safeResourceUrl(doc.url)"));
  assert.ok(sourceAnchor.includes("rel=\"noopener noreferrer\""));

  const imageStart = html.indexOf("function snippetImageMarkup(");
  const imageEnd = html.indexOf("\nconst SNIPPET_IMAGE_RETRY_DELAYS", imageStart);
  const imageRenderer = html.slice(imageStart, imageEnd);
  assert.ok(imageRenderer.includes("safeResourceUrl(url)"));
  assert.ok(imageRenderer.includes("esc(safeUrl)"));
  assert.ok(imageRenderer.includes("rel=\"noopener noreferrer\""));
  assert.ok(html.includes("const imageLinks=(q.questionImages||[]).map(item=>{const url=safeResourceUrl(item.url)"));
  assert.ok(html.includes("const imageUrl=safeResourceUrl(fragment.imageUrl)"));
});

test("escaping prevents attribute-breaking text from becoming markup", () => {
  const helper = loadUrlHelper("https://bioscope.edu.eu.org/");
  assert.equal(helper.esc('\"><svg onload=alert(1)>'),
    "&quot;&gt;&lt;svg onload=alert(1)&gt;");
});
