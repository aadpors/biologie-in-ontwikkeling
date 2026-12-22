import assert from "node:assert/strict";

const LABELS = {
  opgaven: "Opgavenboekje (PDF)",
  correctievoorschrift: "Correctievoorschrift (PDF)",
  aanvulling_correctievoorschrift: "Aanvulling correctievoorschrift (PDF)",
  uitwerkbijlage: "Volledige uitwerkbijlage (PDF)",
  erratum: "Erratum (PDF)"
};
const SYNCED_EXAM_PREFIX = "examenverwerker/0.19/synced-data/exams/";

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

function sourceDocumentId(examKey, filename) {
  return examKey + "/" + filename.toLowerCase();
}

/**
 * Compose published source-document links from the immutable synchronized
 * source files, verified split-PDF chunks, and narrowly-scoped reviewed
 * Examenblad fallbacks. A chunked PDF stays pinned to its source commit:
 * the browser assembles it and verifies each chunk plus the complete PDF.
 */
export function resolveExamSourceDocuments({
  examKey, files, chunkedFiles = [], documentTypes, rawBase, overrides = []
}) {
  assert.ok(typeof examKey === "string" && examKey.trim(), "examKey ontbreekt");
  assert.ok(Array.isArray(files), examKey + ": files moet een array zijn");
  assert.ok(Array.isArray(chunkedFiles), examKey + ": chunkedFiles moet een array zijn");
  assert.ok(documentTypes && typeof documentTypes === "object" && !Array.isArray(documentTypes),
    examKey + ": documentTypes moet een object zijn");
  assert.ok(Array.isArray(overrides), examKey + ": overrides moet een array zijn");
  assert.ok(typeof rawBase === "string" && rawBase.startsWith("https://raw.githubusercontent.com/"),
    examKey + ": rawBase moet naar de vastgelegde GitHub-bron verwijzen");

  const documentsByFilename = new Map();
  const localNames = new Set();

  const directPdfs = files
    .filter(file => typeof file === "string" && file.startsWith("sources/") && file.toLowerCase().endsWith(".pdf"))
    .sort((a, b) => a.localeCompare(b, "en"));
  for (const file of directPdfs) {
    const filename = file.split("/").pop();
    const type = documentTypeFor(filename, documentTypes);
    const key = filename.toLowerCase();
    assert.ok(!documentsByFilename.has(key), examKey + ": dubbel bronbestand " + filename);
    documentsByFilename.set(key, {
      id: sourceDocumentId(examKey, filename),
      type,
      label: LABELS[type] || "Examenmateriaal (PDF)",
      filename,
      url: rawBase + examKey + "/" + file
    });
    localNames.add(key);
  }

  const sourcePrefix = SYNCED_EXAM_PREFIX + examKey + "/";
  const chunkedPdfs = chunkedFiles
    .filter(item => item && typeof item.path === "string" &&
      item.path.startsWith(sourcePrefix + "sources/") &&
      item.path.slice(sourcePrefix.length).startsWith("sources/") && item.path.toLowerCase().endsWith(".pdf"))
    .sort((a, b) => a.path.localeCompare(b.path, "en"));

  for (const logical of chunkedPdfs) {
    const relativePath = logical.path.slice(sourcePrefix.length);
    const filename = relativePath.split("/").pop();
    const key = filename.toLowerCase();
    const where = examKey + "/" + filename;
    assert.ok(!documentsByFilename.has(key), where + ": PDF staat zowel als direct bestand als chunked bestand in het manifest");
    assert.ok(/^[a-f0-9]{64}$/i.test(logical.sha256 || ""), where + ": ongeldige SHA-256 van het volledige PDF-bestand");
    if (logical.source_sha256) {
      assert.equal(logical.source_sha256, logical.sha256, where + ": bronhash wijkt af van de samengestelde PDF-hash");
    }
    assert.ok(Number.isInteger(Number(logical.size_bytes)) && Number(logical.size_bytes) > 0,
      where + ": ongeldige totale PDF-bestandsgrootte");
    assert.ok(Array.isArray(logical.chunks) && logical.chunks.length > 0,
      where + ": chunked PDF bevat geen bronchunks");

    let combinedSize = 0;
    const chunks = logical.chunks.map((chunk, index) => {
      const expectedRelativePrefix = relativePath + ".part";
      assert.ok(chunk && typeof chunk.path === "string" &&
        chunk.path.startsWith(sourcePrefix) &&
        chunk.path.slice(sourcePrefix.length).startsWith(expectedRelativePrefix),
      where + ": chunk " + (index + 1) + " verwijst niet naar het juiste PDF-bestand");
      assert.ok(/^[a-f0-9]{64}$/i.test(chunk.sha256 || ""),
        where + ": ongeldige SHA-256 voor chunk " + (index + 1));
      const sizeBytes = Number(chunk.size_bytes);
      assert.ok(Number.isInteger(sizeBytes) && sizeBytes > 0,
        where + ": ongeldige bestandsgrootte voor chunk " + (index + 1));
      combinedSize += sizeBytes;
      return {
        url: rawBase + examKey + "/" + chunk.path.slice(sourcePrefix.length),
        sha256: chunk.sha256,
        sizeBytes
      };
    });
    assert.equal(combinedSize, Number(logical.size_bytes), where + ": chunksom komt niet overeen met de volledige PDF-grootte");

    const type = documentTypeFor(filename, documentTypes);
    documentsByFilename.set(key, {
      id: sourceDocumentId(examKey, filename),
      type,
      label: LABELS[type] || "Examenmateriaal (PDF)",
      filename,
      sha256: logical.sha256,
      sizeBytes: Number(logical.size_bytes),
      chunks
    });
    localNames.add(key);
  }

  const examOverrides = overrides.filter(item => item.examKey === examKey);
  const usedOverrideIds = [];
  for (const override of examOverrides) {
    const where = examKey + "/" + String(override.filename || "(filename ontbreekt)");
    assert.ok(typeof override.filename === "string" && override.filename.toLowerCase().endsWith(".pdf"),
      where + ": override moet een PDF-bestandsnaam bevatten");
    assert.equal(override.type, "opgaven", where + ": alleen ontbrekende opgaven-PDF's mogen extern worden aangevuld");
    assert.equal(documentTypeFor(override.filename, documentTypes), "opgaven",
      where + ": override-type wijkt af van de Examenverwerker-documentmetadata");
    assert.ok(!localNames.has(override.filename.toLowerCase()),
      where + ": override is overbodig omdat de originele PDF al in het bronmanifest staat");
    assert.equal(override.publisher, "Examenblad.nl", where + ": uitgever moet Examenblad.nl zijn");
    assert.equal(override.reviewed, true, where + ": externe bronlink is niet handmatig gecontroleerd");
    assert.ok(typeof override.evidence === "string" && override.evidence.trim().length >= 40,
      where + ": controlebewijs ontbreekt");
    const url = checkedOfficialUrl(override.url, where);
    if (override.officialPageUrl) checkedOfficialUrl(override.officialPageUrl, where + " (officiële verwijspagina)", false);
    assert.ok(override.evidence.toLowerCase().includes(override.filename.slice(0, -4).toLowerCase()),
      where + ": bewijs moet de bestandsnaam noemen");

    const key = override.filename.toLowerCase();
    assert.ok(!documentsByFilename.has(key), where + ": dubbele bronvermelding");
    documentsByFilename.set(key, {
      id: sourceDocumentId(examKey, override.filename),
      type: "opgaven",
      label: LABELS.opgaven,
      filename: override.filename,
      url,
      external: true,
      publisher: "Examenblad.nl",
      reviewed: true,
      evidence: override.evidence,
      officialPageUrl: override.officialPageUrl || url
    });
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
