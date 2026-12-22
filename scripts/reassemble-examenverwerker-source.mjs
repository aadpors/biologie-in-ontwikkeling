import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

function sha256(buffer) {
  return createHash("sha256").update(buffer).digest("hex");
}

const SYNC_DATA_PREFIX = "examenverwerker/0.19/synced-data/";

function pathInsideSyncedData(repositoryPath, label) {
  if (typeof repositoryPath !== "string" || !repositoryPath.trim()) {
    throw new Error(`${label}: leeg of ongeldig bestandspad`);
  }
  // Manifestpaden zijn repository-root-relatief, terwijl deze helper de
  // checkout van synced-data als bronmap ontvangt. Verwijder uitsluitend
  // de bekende, vaste prefix; een ander pad onder examenverwerker/ wordt
  // niet stilzwijgend naar een alternatieve locatie omgeleid.
  if (repositoryPath.startsWith(SYNC_DATA_PREFIX)) {
    return repositoryPath.slice(SYNC_DATA_PREFIX.length);
  }
  if (repositoryPath.startsWith("examenverwerker/")) {
    throw new Error(`${label}: manifestpad verwijst buiten de verwachte synced-data-map`);
  }
  return repositoryPath;
}

function safePath(root, relativePath, label) {
  if (typeof relativePath !== "string" || !relativePath.trim()) {
    throw new Error(`${label}: leeg of ongeldig bestandspad`);
  }
  if (path.isAbsolute(relativePath)) {
    throw new Error(`${label}: absoluut bestandspad geweigerd`);
  }
  const resolvedRoot = path.resolve(root);
  const resolved = path.resolve(resolvedRoot, relativePath);
  if (resolved !== resolvedRoot && !resolved.startsWith(resolvedRoot + path.sep)) {
    throw new Error(`${label}: bestandspad valt buiten de bronmap`);
  }
  return resolved;
}

/**
 * Restore the logical files described by sync-manifest.chunked_files.
 *
 * Examenverwerker deliberately splits large JSON files into Git-friendly
 * chunks. A checkout can still contain an older unsplit copy at the logical
 * path. The manifest is authoritative: verify every chunk against both the
 * manifest and chunked-file metadata, then atomically replace the logical file.
 */
export function reassembleChunkedFiles(sourceRoot) {
  const root = path.resolve(sourceRoot);
  const manifestPath = path.join(root, "sync-manifest.json");
  if (!fs.existsSync(manifestPath)) {
    throw new Error(`Synchronisatiemanifest ontbreekt: ${manifestPath}`);
  }

  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
  if (!Array.isArray(manifest.files) || !Array.isArray(manifest.chunked_files)) {
    throw new Error("Synchronisatiemanifest bevat geen geldige files- of chunked_files-lijst");
  }

  const manifestFiles = new Map();
  for (const item of manifest.files) {
    if (!item || typeof item.path !== "string") {
      throw new Error("Synchronisatiemanifest bevat een ongeldig bestandsrecord");
    }
    if (manifestFiles.has(item.path)) {
      throw new Error(`Dubbel bestand in synchronisatiemanifest: ${item.path}`);
    }
    manifestFiles.set(item.path, item);
  }

  const logicalPaths = new Set();
  const results = [];
  for (const logical of manifest.chunked_files) {
    if (!logical || typeof logical.path !== "string" || !Array.isArray(logical.chunks) || logical.chunks.length === 0) {
      throw new Error("Synchronisatiemanifest bevat een ongeldig chunked-file-record");
    }
    if (logicalPaths.has(logical.path)) {
      throw new Error(`Dubbele logische chunkfile: ${logical.path}`);
    }
    logicalPaths.add(logical.path);

    const chunks = [];
    let totalBytes = 0;
    for (const chunk of logical.chunks) {
      const declared = manifestFiles.get(chunk.path);
      if (!declared) {
        throw new Error(`${logical.path}: chunk ontbreekt in manifest.files: ${chunk.path}`);
      }
      if (declared.sha256 !== chunk.sha256 || Number(declared.size_bytes) !== Number(chunk.size_bytes)) {
        throw new Error(`${logical.path}: chunkmetadata wijkt af tussen manifestsecties: ${chunk.path}`);
      }

      const chunkRelativePath = pathInsideSyncedData(chunk.path, logical.path);
      const chunkPath = safePath(root, chunkRelativePath, logical.path);
      if (!fs.existsSync(chunkPath) || !fs.statSync(chunkPath).isFile()) {
        throw new Error(`${logical.path}: bronchunk ontbreekt: ${chunk.path}`);
      }
      const bytes = fs.readFileSync(chunkPath);
      if (bytes.length !== Number(chunk.size_bytes)) {
        throw new Error(`${logical.path}: onjuiste chunkgrootte voor ${chunk.path}`);
      }
      const digest = sha256(bytes);
      if (digest !== chunk.sha256) {
        throw new Error(`${logical.path}: SHA-256-controle mislukt voor ${chunk.path}`);
      }
      chunks.push(bytes);
      totalBytes += bytes.length;
    }

    if (totalBytes !== Number(logical.size_bytes)) {
      throw new Error(`${logical.path}: totale chunkgrootte wijkt af van het manifest`);
    }
    const combined = Buffer.concat(chunks, totalBytes);
    const digest = sha256(combined);
    if (digest !== logical.sha256 || (logical.source_sha256 && digest !== logical.source_sha256)) {
      throw new Error(`${logical.path}: SHA-256-controle van het samengevoegde bestand mislukt`);
    }

    const targetRelativePath = pathInsideSyncedData(logical.path, "Doelbestand");
    const target = safePath(root, targetRelativePath, "Doelbestand");
    fs.mkdirSync(path.dirname(target), { recursive: true });
    const temporary = `${target}.reassemble-${process.pid}.tmp`;
    try {
      fs.writeFileSync(temporary, combined, { flag: "wx" });
      fs.renameSync(temporary, target);
    } catch (error) {
      fs.rmSync(temporary, { force: true });
      throw error;
    }
    results.push({ path: logical.path, bytes: totalBytes, sha256: digest, chunks: chunks.length });
  }

  return { reassembled_count: results.length, files: results };
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  const sourceRoot = process.argv[2];
  if (!sourceRoot) {
    console.error("Gebruik: node scripts/reassemble-examenverwerker-source.mjs <pad-naar-synced-data>");
    process.exit(2);
  }
  try {
    const result = reassembleChunkedFiles(sourceRoot);
    process.stdout.write(JSON.stringify(result, null, 2) + "\n");
  } catch (error) {
    console.error(error instanceof Error ? error.message : String(error));
    process.exit(1);
  }
}
