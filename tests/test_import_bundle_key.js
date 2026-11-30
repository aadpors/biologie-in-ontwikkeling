/*
 * Regressietest voor de echte browserfunctie die PDF-bestanden groepeert.
 * Uitvoeren met: node tests/test_import_bundle_key.js
 */
"use strict";

const assert = require("node:assert/strict");
const { importBundleKey } = require("../static/import-bundles.js");

const examBase = "biologie-vwo-2026-tv2";
const expected = examBase.toLocaleLowerCase("nl-NL");

const sameExamFiles = [
  "biologie-vwo-2026-tv2-o.pdf",
  "biologie-vwo-2026-tv2-c.pdf",
  "biologie-vwo-2026-tv2-u.pdf",
  "biologie-vwo-2026-tv2-a.pdf",
  "biologie-vwo-2026-tv2-c-a.pdf",
  "biologie-vwo-2026-tv2-c-a-aanvulling.pdf",
  "BIOLOGIE-VWO-2026-TV2-O.PDF",
];

for (const filename of sameExamFiles) {
  assert.equal(importBundleKey(filename), expected, filename);
}

// Verschillende examenbasissen mogen nooit onbedoeld samenkomen.
assert.notEqual(
  importBundleKey("biologie-vwo-2026-tv1-o.pdf"),
  importBundleKey("biologie-vwo-2026-tv2-c.pdf")
);

// Een PDF zonder documentcode behoudt de volledige bestandsbasis.
assert.equal(importBundleKey("Biologie-VWO-2026.pdf"), "biologie-vwo-2026");

// Een selectie met vier documenttypen moet daadwerkelijk één bundel opleveren.
const selectedFiles = [
  "biologie-vwo-2026-tv2-o.pdf",
  "biologie-vwo-2026-tv2-c.pdf",
  "biologie-vwo-2026-tv2-u.pdf",
  "biologie-vwo-2026-tv2-a.pdf",
];
const groups = new Map();
for (const filename of selectedFiles) {
  const key = importBundleKey(filename);
  if (!groups.has(key)) groups.set(key, []);
  groups.get(key).push(filename);
}
assert.equal(groups.size, 1, "één examen moet één importbundel vormen");
assert.equal(groups.get(expected).length, 4, "alle vier documenten moeten samen blijven");

process.stdout.write("Importbundeltests geslaagd: documentcodes en examenbasissen correct gegroepeerd.\n");
