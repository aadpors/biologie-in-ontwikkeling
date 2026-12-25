#!/usr/bin/env python3
"""Import the published original exam question PDFs into the separate EU D1 reader.

The PDFs stay on the pinned GitHub source commit. Only page text, hashes and
source metadata are written to D1. Correction PDFs and learner data are excluded.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ACCOUNT_ID = "20cf25e5c37e0461fcaaa454abe928f6"
DATABASE_ID = "4d1108f7-213c-460b-b3df-01692ae14f22"
REPOSITORY = "aadpors/biologie-in-ontwikkeling"
EXPECTED_BRANCH = "data/examenverwerker-sync"
D1_URL = (
    "https://api.cloudflare.com/client/v4/accounts/"
    + ACCOUNT_ID + "/d1/database/" + DATABASE_ID + "/query"
)
MAX_D1_TEXT_BYTES = 1_800_000
MIN_TEXT_CHARS = 50
INSERT_BATCH_SIZE = 12


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Importeer uitsluitend gepubliceerde opgaven-PDF's naar de aparte EU-D1-leesmodule."
    )
    parser.add_argument("--dataset", type=Path, default=Path("exam-data/bioscope-examenoefenen.json"))
    parser.add_argument("--source-root", type=Path, required=True,
                        help="Lokale checkout van de exacte source.commit uit de examendataset.")
    parser.add_argument("--limit", type=int, default=0, help="Beperk het aantal examens voor een test; 0 = alles.")
    parser.add_argument("--dry-run", action="store_true", help="Extraheer en controleer lokaal, maar schrijf niets naar D1.")
    parser.add_argument("--force", action="store_true", help="Importeer ook documenten met een gelijke bronhash opnieuw.")
    parser.add_argument("--tesseract", default=os.environ.get("TESSERACT_CMD", "tesseract"))
    parser.add_argument("--skip-ocr", action="store_true", help="Gebruik uitsluitend aanwezige PDF-tekstlagen.")
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalize_text(value: str) -> str:
    value = (value or "").replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    value = re.sub(r"[\u00a0\u2007\u202f]", " ", value)
    value = re.sub(r"[ \t]+\n", "\n", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def repo_relative_path(url: str, expected_commit: str, expected_exam_key: str) -> Path:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != "raw.githubusercontent.com":
        raise RuntimeError("Bron-PDF verwijst niet naar raw.githubusercontent.com.")
    parts = parsed.path.lstrip("/").split("/")
    if len(parts) < 5 or "/".join(parts[:2]) != REPOSITORY:
        raise RuntimeError("Bron-PDF verwijst niet naar de vastgelegde repository.")
    if parts[2] != expected_commit:
        raise RuntimeError("Bron-PDF gebruikt een andere commit dan de gepubliceerde dataset.")
    relative = Path(*[urllib.parse.unquote(part) for part in parts[3:]])
    prefix = Path("examenverwerker/0.19/synced-data/exams") / expected_exam_key / "sources"
    try:
        relative.relative_to(prefix)
    except ValueError as error:
        raise RuntimeError("Bron-PDF valt buiten de bronnenmap van het opgegeven examen.") from error
    if relative.suffix.lower() not in {".pdf", ".part0001", ".part0002", ".part0003"}:
        raise RuntimeError("Onverwacht bestandstype in examenbron.")
    return relative


def resolve_pdf_document(document: dict[str, Any], exam: dict[str, Any],
                         source_root: Path, source_commit: str) -> tuple[Path, bool]:
    """Resolve a direct PDF or rebuild a chunked PDF and verify every SHA-256."""
    exam_key = str(exam.get("examKey") or "")
    filename = str(document.get("filename") or "")
    if not re.fullmatch(r"[a-f0-9]{20}", exam_key) or not filename.lower().endswith(".pdf"):
        raise RuntimeError("Ongeldige examKey of PDF-bestandsnaam.")

    temporary = False
    if isinstance(document.get("url"), str):
        relative = repo_relative_path(document["url"], source_commit, exam_key)
        path = (source_root / relative).resolve()
        if not path.is_relative_to(source_root.resolve()):
            raise RuntimeError("PDF-pad valt buiten de source-checkout.")
    else:
        chunks = document.get("chunks")
        if not isinstance(chunks, list) or not chunks:
            raise RuntimeError(exam_key + ": directe PDF-URL of gecontroleerde chunks ontbreken.")
        descriptor, temp_name = tempfile.mkstemp(prefix="bioscope-exam-", suffix=".pdf")
        os.close(descriptor)
        path = Path(temp_name)
        temporary = True
        digest = hashlib.sha256()
        total_bytes = 0
        try:
            with path.open("wb") as target:
                for chunk in chunks:
                    chunk_url = chunk.get("url")
                    relative = repo_relative_path(str(chunk_url or ""), source_commit, exam_key)
                    chunk_path = (source_root / relative).resolve()
                    if not chunk_path.is_relative_to(source_root.resolve()) or not chunk_path.is_file():
                        raise RuntimeError(exam_key + ": bronchunk ontbreekt: " + relative.as_posix())
                    if chunk_path.stat().st_size != int(chunk.get("sizeBytes") or 0):
                        raise RuntimeError(exam_key + ": bestandsgrootte van een bronchunk wijkt af.")
                    if sha256_file(chunk_path) != str(chunk.get("sha256") or "").lower():
                        raise RuntimeError(exam_key + ": SHA-256 van een bronchunk wijkt af.")
                    with chunk_path.open("rb") as source:
                        for block in iter(lambda: source.read(1024 * 1024), b""):
                            target.write(block)
                            digest.update(block)
                            total_bytes += len(block)
            if total_bytes != int(document.get("sizeBytes") or 0):
                raise RuntimeError(exam_key + ": samengestelde PDF heeft een onjuiste bestandsgrootte.")
            if digest.hexdigest() != str(document.get("sha256") or "").lower():
                raise RuntimeError(exam_key + ": SHA-256 van de samengestelde PDF wijkt af.")
            return path, temporary
        except Exception:
            path.unlink(missing_ok=True)
            raise

    if not path.is_file():
        raise RuntimeError(exam_key + ": oorspronkelijke PDF ontbreekt in de source-checkout.")
    if document.get("sizeBytes") and path.stat().st_size != int(document["sizeBytes"]):
        raise RuntimeError(exam_key + ": PDF-bestandsgrootte wijkt af van het publicatiemanifest.")
    if document.get("sha256") and sha256_file(path) != str(document["sha256"]).lower():
        raise RuntimeError(exam_key + ": PDF-SHA-256 wijkt af van het publicatiemanifest.")
    return path, temporary


def tesseract_ready(command: str) -> bool:
    executable = shutil.which(command) if os.path.basename(command) == command else command
    if not executable or (os.path.basename(command) == command and not shutil.which(command)):
        return False
    try:
        result = subprocess.run([executable, "--list-langs"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    languages = set((result.stdout or "").splitlines())
    return result.returncode == 0 and "nld" in languages and "eng" in languages


def pdf_page_count(pdf_path: Path) -> int:
    try:
        import fitz
    except ImportError as error:
        raise RuntimeError("Installeer PyMuPDF met: python -m pip install pymupdf") from error
    with fitz.open(pdf_path) as document:
        if document.page_count < 1:
            raise RuntimeError("De examen-PDF bevat geen pagina's.")
        return document.page_count


def extract_pdf_pages(pdf_path: Path, tesseract: str, allow_ocr: bool) -> tuple[list[dict[str, Any]], int]:
    try:
        import fitz
    except ImportError as error:
        raise RuntimeError("Installeer PyMuPDF met: python -m pip install pymupdf") from error

    use_ocr = allow_ocr and tesseract_ready(tesseract)
    executable = shutil.which(tesseract) if os.path.basename(tesseract) == tesseract else tesseract
    pages: list[dict[str, Any]] = []
    low_text_count = 0
    with fitz.open(pdf_path) as document:
        if document.page_count < 1:
            raise RuntimeError("De examen-PDF bevat geen pagina's.")
        for index in range(document.page_count):
            page = document.load_page(index)
            pdf_text = normalize_text(page.get_text("text"))
            text = pdf_text
            method = "pdf_text"
            if len(re.sub(r"\s+", "", pdf_text)) < MIN_TEXT_CHARS and use_ocr:
                pixmap = page.get_pixmap(
                    matrix=fitz.Matrix(1.7, 1.7),
                    colorspace=fitz.csGRAY,
                    alpha=False
                )
                proc = subprocess.run(
                    [executable, "stdin", "stdout", "-l", "nld+eng", "--psm", "3"],
                    input=pixmap.tobytes("png"),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=180
                )
                if proc.returncode != 0:
                    raise RuntimeError(
                        f"Tesseract-fout bij PDF-pagina {index + 1}: "
                        + proc.stderr.decode("utf-8", "replace")[-800:]
                    )
                ocr_text = normalize_text(proc.stdout.decode("utf-8", "replace"))
                if ocr_text:
                    if pdf_text:
                        text = normalize_text(pdf_text + "\n" + ocr_text)
                        method = "mixed"
                    else:
                        text = ocr_text
                        method = "ocr"
            if len(re.sub(r"\s+", "", text)) < MIN_TEXT_CHARS:
                low_text_count += 1
            byte_count = len(text.encode("utf-8"))
            if byte_count > MAX_D1_TEXT_BYTES:
                raise RuntimeError(
                    f"PDF-pagina {index + 1} bevat {byte_count} tekstbytes; dit overschrijdt de veilige D1-rijlimiet."
                )
            pages.append({
                "page_number": index + 1,
                "page_text": text,
                "text_sha256": sha256_text(text),
                "extraction_method": method
            })
    return pages, low_text_count


def d1_query(token: str, payload: dict[str, Any], retries: int = 5) -> dict[str, Any]:
    request = urllib.request.Request(
        D1_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        method="POST"
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                result = json.loads(response.read().decode("utf-8"))
            if not result.get("success"):
                raise RuntimeError("D1 API-fout: " + json.dumps(result.get("errors", []), ensure_ascii=False))
            for item in result.get("result", []):
                if item.get("success") is False:
                    raise RuntimeError("D1-queryfout: " + str(item.get("error")))
            return result
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", "replace")
            if error.code not in (429, 500, 502, 503, 504) or attempt == retries - 1:
                raise RuntimeError(f"D1 HTTP {error.code}: {body[:1200]}") from error
            time.sleep(min(45, 2 ** attempt * 3))
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt == retries - 1:
                raise RuntimeError("D1-verbinding mislukt: " + str(error)) from error
            time.sleep(min(45, 2 ** attempt * 3))
    raise RuntimeError("D1-query is na retries niet voltooid.")


def result_rows(response: dict[str, Any]) -> list[dict[str, Any]]:
    result = response.get("result") or []
    return result[0].get("results") or [] if result else []


def remote_documents(token: str) -> dict[str, dict[str, Any]]:
    sql = (
        "SELECT exam_key, source_pdf_sha256, source_commit, page_count, imported_page_count, extraction_status "
        "FROM exam_documents"
    )
    return {
        str(row["exam_key"]): row
        for row in result_rows(d1_query(token, {"sql": sql}))
    }


def begin_document_import(token: str, exam: dict[str, Any], document: dict[str, Any],
                          source_branch: str, source_commit: str, pdf_hash: str,
                          size_bytes: int, page_count: int) -> None:
    params = [
        exam["examKey"], exam["level"], str(exam["year"]), str(exam["period"]),
        document["filename"], document.get("url") or document["chunks"][0]["url"],
        source_branch, source_commit, pdf_hash, str(size_bytes), str(page_count)
    ]
    statements = [
        {
            "sql": (
                "INSERT INTO exam_documents(exam_key,level,exam_year,period,filename,source_url,"
                "source_branch,source_commit,source_pdf_sha256,size_bytes,page_count,"
                "imported_page_count,extraction_status,imported_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,0,'importing',NULL) "
                "ON CONFLICT(exam_key) DO UPDATE SET level=excluded.level,exam_year=excluded.exam_year,"
                "period=excluded.period,filename=excluded.filename,source_url=excluded.source_url,"
                "source_branch=excluded.source_branch,source_commit=excluded.source_commit,"
                "source_pdf_sha256=excluded.source_pdf_sha256,size_bytes=excluded.size_bytes,"
                "page_count=excluded.page_count,imported_page_count=0,extraction_status='importing',"
                "imported_at=NULL"
            ),
            "params": params
        },
        {"sql": "DELETE FROM exam_pages WHERE exam_key = ?", "params": [exam["examKey"]]}
    ]
    d1_query(token, {"batch": statements})


def insert_page_batch(token: str, exam_key: str, pages: list[dict[str, Any]]) -> None:
    statements = [{
        "sql": (
            "INSERT INTO exam_pages(exam_key,page_number,page_text,text_sha256,extraction_method) "
            "VALUES(?,?,?,?,?)"
        ),
        "params": [
            exam_key, str(page["page_number"]), page["page_text"],
            page["text_sha256"], page["extraction_method"]
        ]
    } for page in pages]
    if statements:
        d1_query(token, {"batch": statements})


def finish_document_import(token: str, exam_key: str, page_count: int, low_text_count: int) -> None:
    status = "ready_with_low_text" if low_text_count else "ready"
    d1_query(token, {
        "sql": (
            "UPDATE exam_documents SET imported_page_count=?, extraction_status=?, "
            "imported_at=CURRENT_TIMESTAMP WHERE exam_key=?"
        ),
        "params": [str(page_count), status, exam_key]
    })


def load_published_documents(dataset_path: Path, source_root: Path) -> tuple[dict[str, Any], list[tuple[dict[str, Any], dict[str, Any]]]]:
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    source = dataset.get("source") or {}
    if source.get("repository") != REPOSITORY or source.get("branch") != EXPECTED_BRANCH:
        raise RuntimeError("De dataset verwijst niet naar de verwachte Examenverwerker-synchronisatiebranch.")
    source_commit = str(source.get("commit") or "")
    if not re.fullmatch(r"[a-f0-9]{40}", source_commit):
        raise RuntimeError("De dataset bevat geen geldige, versievaste source.commit.")
    published = set(source.get("publishedExamKeys") or [])
    if not published:
        raise RuntimeError("De dataset bevat geen gepubliceerde examKey-lijst.")

    source_root = source_root.expanduser().resolve()
    selected = []
    for exam in dataset.get("exams") or []:
        if exam.get("examKey") not in published:
            continue
        documents = [
            doc for doc in (exam.get("sourceDocuments") or [])
            if doc.get("type") == "opgaven" and str(doc.get("filename") or "").lower().endswith(".pdf")
        ]
        if len(documents) != 1:
            raise RuntimeError(str(exam.get("examKey")) + ": verwacht precies één gepubliceerde opgaven-PDF.")
        selected.append((exam, documents[0]))
    if len(selected) != len(published):
        raise RuntimeError(
            f"Publicatiemanifest noemt {len(published)} examens, maar slechts {len(selected)} "
            "hebben precies één opgaven-PDF."
        )
    selected.sort(key=lambda pair: (
        pair[0]["level"], int(pair[0]["year"]), int(pair[0]["period"]), pair[0]["examKey"]
    ))
    return {"source_commit": source_commit, "source_branch": source["branch"], "source_root": source_root}, selected


def main() -> int:
    args = parse_args()
    if args.limit < 0:
        raise RuntimeError("--limit mag niet negatief zijn.")
    dataset_path = args.dataset.expanduser().resolve()
    if not dataset_path.is_file():
        raise RuntimeError("Gepubliceerde examendataset niet gevonden: " + str(dataset_path))
    source, documents = load_published_documents(dataset_path, args.source_root)
    source_commit = source["source_commit"]
    source_root = source["source_root"]
    if args.limit:
        documents = documents[:args.limit]

    token = ""
    remote: dict[str, dict[str, Any]] = {}
    if not args.dry_run:
        token = os.environ.get("CLOUDFLARE_D1_EXAM_WRITE_TOKEN", "").strip()
        if not token:
            token = getpass.getpass("Afzonderlijk Cloudflare D1-write-token voor examen-PDF's: ").strip()
        if not token:
            raise RuntimeError("Geen D1-write-token opgegeven.")
        remote = remote_documents(token)

    print(
        f"Bron: {source['source_branch']} @ {source_commit}; "
        f"{len(documents)} gepubliceerde opgaven-PDF's; doel: bioscope-exam-reader (EU)."
    )
    print("Alleen pagina-tekst en bronhashes worden opgeslagen; geen PDF-bestanden of correctievoorschriften.")

    imported = skipped = pages_total = low_text_total = 0
    for exam, descriptor in documents:
        exam_key = exam["examKey"]
        pdf_path, temporary = resolve_pdf_document(descriptor, exam, source_root, source_commit)
        try:
            pdf_hash = sha256_file(pdf_path)
            size_bytes = pdf_path.stat().st_size
            if descriptor.get("sha256") and pdf_hash != str(descriptor["sha256"]).lower():
                raise RuntimeError(exam_key + ": PDF-SHA-256 wijkt af van de gepubliceerde bronhash.")
            if descriptor.get("sizeBytes") and size_bytes != int(descriptor["sizeBytes"]):
                raise RuntimeError(exam_key + ": PDF-bestandsgrootte wijkt af van de publicatiebron.")
            page_count = pdf_page_count(pdf_path)
            previous = remote.get(exam_key, {})
            is_current = (
                previous.get("source_pdf_sha256") == pdf_hash
                and previous.get("source_commit") == source_commit
                and int(previous.get("page_count") or 0) == page_count
                and int(previous.get("imported_page_count") or 0) == page_count
                and previous.get("extraction_status") in ("ready", "ready_with_low_text")
            )
            if is_current and not args.force:
                skipped += 1
                pages_total += page_count
                print(
                    f"[{imported + skipped}/{len(documents)}] {exam['level']} {exam['year']} t{exam['period']}: "
                    f"ongewijzigd, {page_count} pagina's al aanwezig."
                )
                continue
            pages, low_text = extract_pdf_pages(pdf_path, args.tesseract, not args.skip_ocr)
            if len(pages) != page_count:
                raise RuntimeError(exam_key + ": paginatelling veranderde tijdens de PDF-extractie.")
            if args.dry_run:
                imported += 1
                pages_total += len(pages)
                low_text_total += low_text
                print(
                    f"[DRY-RUN {imported}/{len(documents)}] {exam['level']} {exam['year']} t{exam['period']}: "
                    f"{len(pages)} pagina's; {low_text} met weinig leesbare tekst."
                )
                continue

            begin_document_import(
                token, exam, descriptor, source["source_branch"], source_commit,
                pdf_hash, size_bytes, len(pages)
            )
            for offset in range(0, len(pages), INSERT_BATCH_SIZE):
                insert_page_batch(token, exam_key, pages[offset:offset + INSERT_BATCH_SIZE])
            finish_document_import(token, exam_key, len(pages), low_text)
            imported += 1
            pages_total += len(pages)
            low_text_total += low_text
            remote[exam_key] = {
                "source_pdf_sha256": pdf_hash,
                "page_count": len(pages),
                "imported_page_count": len(pages),
                "extraction_status": "ready_with_low_text" if low_text else "ready"
            }
            print(
                f"[{imported + skipped}/{len(documents)}] {exam['level']} {exam['year']} t{exam['period']}: "
                f"{len(pages)} pagina's geïndexeerd; {low_text} met weinig leesbare tekst."
            )
        finally:
            if temporary:
                pdf_path.unlink(missing_ok=True)

    print(json.dumps({
        "sourceCommit": source_commit,
        "documentsSelected": len(documents),
        "documentsImported": imported,
        "documentsSkippedUnchanged": skipped,
        "pagesProcessed": pages_total,
        "pagesWithLowText": low_text_total,
        "dryRun": args.dry_run
    }, indent=2))
    if args.dry_run:
        print("DRY-RUN: D1 is niet gewijzigd.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Afgebroken; documenten met status 'importing' worden bij de volgende run veilig opnieuw opgebouwd.", file=sys.stderr)
        raise SystemExit(130)
    except Exception as error:
        print("FOUT: " + str(error), file=sys.stderr)
        raise SystemExit(1)
