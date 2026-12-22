import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createHash } from "node:crypto";
import { reassembleChunkedFiles } from "../scripts/reassemble-examenverwerker-source.mjs";

function sha256(buffer) {
  return createHash("sha256").update(buffer).digest("hex");
}

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "bioscope-source-chunks-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  return root;
}

function writeJson(file, value) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, JSON.stringify(value, null, 2) + "\n");
}

const SYNC_DATA_PREFIX = "examenverwerker/0.19/synced-data/";

function checkoutRelativePath(repositoryPath) {
  return repositoryPath.startsWith(SYNC_DATA_PREFIX)
    ? repositoryPath.slice(SYNC_DATA_PREFIX.length)
    : repositoryPath;
}

function writeManifest(root, logicalPath, buffers) {
  const chunks = [];
  const files = [];
  buffers.forEach((buffer, index) => {
    const relative = `${logicalPath}.part${String(index + 1).padStart(4, "0")}`;
    const file = path.join(root, checkoutRelativePath(relative));
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, buffer);
    const record = { path: relative, size_bytes: buffer.length, sha256: sha256(buffer) };
    chunks.push(record);
    files.push(record);
  });
  const combined = Buffer.concat(buffers);
  writeJson(path.join(root, "sync-manifest.json"), {
    file_count: files.length,
    files,
    chunked_files: [{
      path: logicalPath,
      size_bytes: combined.length,
      sha256: sha256(combined),
      source_sha256: sha256(combined),
      chunks
    }]
  });
  return combined;
}

test("reassembles ordered chunks and replaces a stale logical copy only after hash checks", t => {
  const root = fixture(t);
  const logical = SYNC_DATA_PREFIX + "learning/examenverwerker-leerdataset.json";
  const buffers = [Buffer.from('{"exams":[', "utf8"), Buffer.from('{"id":1}],"ok":true}\n', "utf8")];
  const expected = writeManifest(root, logical, buffers);
  const target = path.join(root, "learning/examenverwerker-leerdataset.json");
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.writeFileSync(target, "stale copy");

  const result = reassembleChunkedFiles(root);
  assert.equal(result.reassembled_count, 1);
  assert.deepEqual(fs.readFileSync(target), expected);
  assert.equal(JSON.parse(fs.readFileSync(target, "utf8")).ok, true);
});

test("refuses a tampered chunk and leaves the prior logical file untouched", t => {
  const root = fixture(t);
  const logical = "learning/data.json";
  const original = Buffer.from('{"safe":true}', "utf8");
  writeManifest(root, logical, [original]);
  fs.writeFileSync(path.join(root, `${logical}.part0001`), Buffer.alloc(original.length));
  const target = path.join(root, logical);
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.writeFileSync(target, "do not replace");

  assert.throws(() => reassembleChunkedFiles(root), /SHA-256-controle mislukt/);
  assert.equal(fs.readFileSync(target, "utf8"), "do not replace");
});

test("rejects chunk paths that escape the synced-data root", t => {
  const root = fixture(t);
  const logical = "learning/data.json";
  const chunk = Buffer.from("{}", "utf8");
  writeManifest(root, logical, [chunk]);
  const manifestPath = path.join(root, "sync-manifest.json");
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
  manifest.chunked_files[0].chunks[0].path = "../outside.part0001";
  manifest.files[0].path = "../outside.part0001";
  writeJson(manifestPath, manifest);

  assert.throws(() => reassembleChunkedFiles(root), /valt buiten de bronmap/);
});
