/*
 * Regressietest voor de echte browserfunctie die PDF-bestanden groepeert.
 * Uitvoeren met: node tests/test_import_bundle_key.js
 */
"use strict";

const assert = require("node:assert/strict");
const { importBundleKey } = require("../static/import-bundles.js");

// De officiële havo-bestandsnamen uit de praktijksituatie van de docent.
// De broncode "spr" staat alleen achter het opgavenbestand en mag de
// gemeenschappelijke examenidentiteit dus niet veranderen.
const period2Base = "ha-1018-a-24-2";
const period1Base = "ha-1018-a-24-1";

const period2Files = [
  "ha-1018-a-24-2-o-spr.pdf",
  "ha-1018-a-24-2-c.pdf",
];
const period1Files = [
  "ha-1018-a-24-1-o-spr.pdf",
  "ha-1018-a-24-1-c.pdf",
];

for (const filename of period2Files) {
  assert.equal(importBundleKey(filename), period2Base, filename);
}
for (const filename of period1Files) {
  assert.equal(importBundleKey(filename), period1Base, filename);
}

// Tijdvak 1 en tijdvak 2 zijn twee afzonderlijke examens.
assert.notEqual(importBundleKey(period1Files[0]), importBundleKey(period2Files[0]));

// Vier geselecteerde bestanden moeten exact twee bundels vormen, met in elk
// tijdvak één opgavenbestand en één correctievoorschrift.
const selectedFiles = [...period2Files, ...period1Files];
const groups = new Map();
for (const filename of selectedFiles) {
  const key = importBundleKey(filename);
  if (!groups.has(key)) groups.set(key, []);
  groups.get(key).push(filename);
}
assert.equal(groups.size, 2, "de vier bestanden moeten twee examenbundels vormen");
assert.equal(groups.get(period2Base).length, 2, "tijdvak 2 moet twee documenten bevatten");
assert.equal(groups.get(period1Base).length, 2, "tijdvak 1 moet twee documenten bevatten");

// Bestaande, eenvoudigere bestandsnamen blijven ondersteund.
assert.equal(importBundleKey("biologie-vwo-2026-tv2-o.pdf"), "biologie-vwo-2026-tv2");
assert.equal(importBundleKey("VW-1018-a-19-1-o-E.pdf"), "vw-1018-a-19-1");
assert.equal(importBundleKey("biologie-vwo-2026-tv2-c-a-aanvulling.pdf"), "biologie-vwo-2026-tv2");
assert.equal(importBundleKey("Biologie-VWO-2026.pdf"), "biologie-vwo-2026");

process.stdout.write("Importbundeltests geslaagd: officiële havo-bestandsnamen vormen twee juiste examenbundels.\n");
