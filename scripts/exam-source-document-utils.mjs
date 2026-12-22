import assert from "node:assert/strict";

const LABELS = {
  opgaven: "Opgavenboekje (PDF)",
  correctievoorschrift: "Correctievoorschrift (PDF)",
  aanvulling_correctievoorschrift: "Aanvulling correctievoorschrift (PDF)",
  uitwerkbijlage: "Volledige uitwerkbijlage (PDF)",
  erratum: "Erratum (PDF)"
};

function documentTypeFor(filename, documentTypes) {
  return documentTypes[filename] ||
    Object.entries(documentTypes).find(([name]) => name.toLowerCase() === filename.toLowerCase())?.[1] ||
    "overig";
}

function checkedOfficialUrl(value, where, requirePdf = true) {
  let parsed;
  try {
    parsed = new URL(value);
  } catch {
    throw new Error(where + ": ongeldige URL");
  }
  assert.equal(parsed.protocol, "https:", where + ": bronlink moet HTTPS gebruiken");
  assert.equal(parsed.hostname, "www.examenblad.nl", where + ": externe bronlink moet naar Examenblad.nl verwijzen");
  if (requirePdf) assert.ok(parsed.pathname.toLowerCase().endsWith(".pdf"), where + ": bronlink moet naar een PDF verwijzen");
  assert.equal(parsed.username, "", where + ": URL mag geen gebruikersnaam bevatten");
  assert.equal(parsed.password, "", where + ": URL mag geen wachtwoord bevatten");
  return parsed.href;
}

/**
 * Compose published source-document links from the immutable synchronized
 * source files and narrowly-scoped, reviewed Examenblad fallbacks.
 *
 * External overrides are used only when the exact original Opgaven-PDF is
 * absent from the source manifest. They never replace a file that is present.
 */
export function resolveExamSourceDocuments({ examKey, files, documentTypes, rawBase, overrides = [] }) {
  assert.ok(typeof examKey === "string" && examKey.trim(), "examKey ontbreekt");
  assert.ok(Array.isArray(files), examKey + ": files moet een array zijn");
  assert.ok(documentTypes && typeof documentTypes === "object" && !Array.isArray(documentTypes),
    examKey + ": documentTypes moet een object zijn");
  assert.ok(Array.isArray(overrides), examKey + ": overrides moet een array zijn");

  const sourcePdfs = files
    .filter(file => /^sources\/.*\.pdf$/i.test(file))
    .map(file => {
      const filename = file.split("/").pop();
      const type = documentTypeFor(filename, documentTypes);
      return {
        type,
        label: LABELS[type] || "Examenmateriaal (PDF)",
        filename,
        url: rawBase + examKey + "/" + file
      };
    });

  const localNames = new Set(sourcePdfs.map(document => document.filename.toLowerCase()));
  const examOverrides = overrides.filter(item => item.examKey === examKey);
  const documentsByFilename = new Map(sourcePdfs.map(document => [document.filename.toLowerCase(), document]));
  const usedOverrideIds = [];

  for (const override of examOverrides) {
    const where = examKey + "/" + String(override.filename || "(filename ontbreekt)");
    assert.ok(typeof override.filename === "string" && override.filename.toLowerCase().endsWith(".pdf"),
      where + ": override moet een PDF-bestandsnaam bevatten");
    assert.equal(override.type, "opgaven", where + ": alleen ontbrekende opgaven-PDF's mogen extern worden aangevuld");
    assert.equal(documentTypeFor(override.filename, documentTypes), "opgaven",
      where + ": override-type wijkt af van de Examenverwerker-documentmetadata");
    assert.ok(!localNames.has(override.filename.toLowerCase()),
      where + ": override is overbodig omdat de originele PDF al in de bronmanifest staat");
    assert.equal(override.publisher, "Examenblad.nl", where + ": uitgever moet Examenblad.nl zijn");
    assert.equal(override.reviewed, true, where + ": externe bronlink is niet handmatig gecontroleerd");
    assert.ok(typeof override.evidence === "string" && override.evidence.trim().length >= 40,
      where + ": controlebewijs ontbreekt");
    const url = checkedOfficialUrl(override.url, where);
    if (override.officialPageUrl) checkedOfficialUrl(override.officialPageUrl, where + " (officiële verwijspagina)", false);
    assert.ok(override.evidence.toLowerCase().includes(override.filename.replace(/\.pdf$/i, "").toLowerCase()),
      where + ": bewijs moet de bestandsnaam noemen");

    const key = override.filename.toLowerCase();
    assert.ok(!documentsByFilename.has(key), where + ": dubbele bronvermelding");
    const document = {
      type: "opgaven",
      label: LABELS.opgaven,
      filename: override.filename,
      url,
      external: true,
      publisher: "Examenblad.nl",
      reviewed: true,
      evidence: override.evidence,
      officialPageUrl: override.officialPageUrl || url
    };
    documentsByFilename.set(key, document);
    usedOverrideIds.push(examKey + "/" + override.filename);
  }

  for (const [filename, type] of Object.entries(documentTypes)) {
    if (type !== "opgaven") continue;
    assert.ok(documentsByFilename.has(filename.toLowerCase()),
      examKey + ": oorspronkelijk opgavenbestand ontbreekt en heeft geen gecontroleerde Examenblad-fallback: " + filename);
  }

  const documents = [...documentsByFilename.values()].sort((a, b) => {
    const order = { opgaven: 0, correctievoorschrift: 1, aanvulling_correctievoorschrift: 2, uitwerkbijlage: 3 };
    return (order[a.type] ?? 9) - (order[b.type] ?? 9) || a.filename.localeCompare(b.filename, "nl");
  });

  return { documents, usedOverrideIds };
}
