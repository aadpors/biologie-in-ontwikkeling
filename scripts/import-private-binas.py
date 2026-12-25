#!/usr/bin/env python3
"""Private, resumable BiNaS 7 page importer for Cloudflare D1.

The PDF is processed locally. Only compressed page images, OCR navigation text,
and page hashes are sent to the configured private D1 database. No source pages
are written to the Git repository or to a public URL.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ACCOUNT_ID = "20cf25e5c37e0461fcaaa454abe928f6"
DATABASE_ID = "c959e405-2fe2-4a93-b3c4-a4881b3ff4ed"
D1_URL = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/d1/database/{DATABASE_ID}/query"
DEFAULT_CACHE_SUFFIX = ".binas-private-import.sqlite3"
CHUNK_BYTES = 24_000
PAGES_PER_BATCH = 2


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Importeer BiNaS-pagina's privé en hervatbaar in Cloudflare D1.")
    parser.add_argument("pdf", type=Path, help="Pad naar de lokale BiNaS 7 PDF")
    parser.add_argument("--start-page", type=int, default=1, help="Eerste PDF-pagina (1-based)")
    parser.add_argument("--max-pages", type=int, default=0, help="Beperk voor een test; 0 = alle resterende pagina's")
    parser.add_argument("--dpi", type=int, default=144, help="Renderresolutie; standaard 144 dpi")
    parser.add_argument("--jpeg-quality", type=int, default=78, help="JPEG-kwaliteit 40-95")
    parser.add_argument("--cache", type=Path, help="Lokale hervatbare cache; standaard naast de PDF")
    parser.add_argument("--tesseract", default=os.environ.get("TESSERACT_CMD", "tesseract"), help="Pad naar tesseract.exe")
    parser.add_argument("--dry-run", action="store_true", help="Verwerk lokaal, maar schrijf niets naar Cloudflare")
    parser.add_argument("--force", action="store_true", help="Upload pagina's opnieuw, ook als de hash al bestaat")
    return parser.parse_args()


def open_cache(path: Path, source_hash: str) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    previous = db.execute("SELECT value FROM metadata WHERE key='source_pdf_sha256'").fetchone()
    if previous and previous[0] != source_hash:
        db.execute("DELETE FROM pages")
    db.execute("INSERT INTO metadata(key,value) VALUES('source_pdf_sha256',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (source_hash,))
    db.execute("""CREATE TABLE IF NOT EXISTS pages (
        page_number INTEGER PRIMARY KEY,
        ocr_text TEXT NOT NULL,
        image_sha256 TEXT NOT NULL,
        image_bytes BLOB NOT NULL,
        image_size INTEGER NOT NULL,
        ocr_status TEXT NOT NULL,
        processed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    db.commit()
    return db


def check_tesseract(command: str) -> None:
    executable = shutil.which(command) if os.path.basename(command) == command else command
    if not executable or (os.path.basename(command) == command and not shutil.which(command)):
        raise RuntimeError("Tesseract is niet gevonden. Installeer Tesseract OCR met de Nederlandse taaldata (nld) en probeer opnieuw.")
    result = subprocess.run([executable, "--list-langs"], capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise RuntimeError("Tesseract kon niet worden gestart: " + (result.stderr or result.stdout)[-1000:])
    languages = set((result.stdout or "").splitlines())
    if "nld" not in languages or "eng" not in languages:
        raise RuntimeError("Tesseract moet zowel taaldata 'nld' als 'eng' hebben. Gevonden: " + ", ".join(sorted(languages)))


def render_and_ocr(pdf_path: Path, page_index: int, dpi: int, quality: int, tesseract: str) -> tuple[bytes, str]:
    import fitz
    from PIL import Image
    import io

    with fitz.open(pdf_path) as document:
        page = document.load_page(page_index)
        scale = dpi / 72.0
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False, colorspace=fitz.csRGB)
        image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=quality, optimize=True, progressive=True)
        jpeg = output.getvalue()

    executable = shutil.which(tesseract) if os.path.basename(tesseract) == tesseract else tesseract
    proc = subprocess.run(
        [executable, "stdin", "stdout", "-l", "nld+eng", "--psm", "3"],
        input=jpeg,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=180,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Tesseract-fout op PDF-pagina {page_index + 1}: {proc.stderr.decode('utf-8', 'replace')[-1000:]}")
    return jpeg, proc.stdout.decode("utf-8", "replace").strip()


def cloudflare_query(token: str, payload: dict[str, Any], retries: int = 5) -> dict[str, Any]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        D1_URL,
        data=data,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                result = json.loads(response.read().decode("utf-8"))
            if not result.get("success"):
                raise RuntimeError("D1 API-fout: " + json.dumps(result.get("errors", []), ensure_ascii=False))
            for item in result.get("result", []):
                if item.get("success") is False:
                    raise RuntimeError("D1-queryfout: " + json.dumps(item.get("error"), ensure_ascii=False))
            return result
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", "replace")
            if error.code not in (429, 500, 502, 503, 504) or attempt == retries - 1:
                raise RuntimeError(f"D1 HTTP {error.code}: {body[:2000]}") from error
            time.sleep(min(60, 2 ** attempt * 3))
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt == retries - 1:
                raise RuntimeError("D1-verbinding mislukt: " + str(error)) from error
            time.sleep(min(60, 2 ** attempt * 3))
    raise RuntimeError("D1-query is na retries niet voltooid.")


def fetch_remote_state(token: str) -> dict[int, tuple[str, str, str, int]]:
    sql = ("SELECT p.page_number, p.source_pdf_sha256, p.image_sha256, p.ocr_status, COUNT(c.chunk_number) AS chunk_count "
           "FROM binas_pages p LEFT JOIN binas_page_image_chunks c ON c.page_number = p.page_number "
           "GROUP BY p.page_number, p.source_pdf_sha256, p.image_sha256, p.ocr_status ORDER BY p.page_number")
    result = cloudflare_query(token, {"sql": sql})
    rows = result.get("result", [{}])[0].get("results", [])
    return {
        int(row["page_number"]): (str(row["source_pdf_sha256"] or ""), str(row["image_sha256"] or ""),
                                  str(row["ocr_status"] or ""), int(row["chunk_count"] or 0))
        for row in rows
    }


def cache_page(cache: sqlite3.Connection, page_number: int, jpeg: bytes, ocr_text: str) -> tuple[str, str]:
    digest = hashlib.sha256(jpeg).hexdigest()
    status = "indexed" if len(ocr_text.strip()) >= 30 else "ocr_review_required"
    cache.execute(
        "INSERT INTO pages(page_number,ocr_text,image_sha256,image_bytes,image_size,ocr_status) VALUES(?,?,?,?,?,?) "
        "ON CONFLICT(page_number) DO UPDATE SET ocr_text=excluded.ocr_text,image_sha256=excluded.image_sha256,"
        "image_bytes=excluded.image_bytes,image_size=excluded.image_size,ocr_status=excluded.ocr_status,processed_at=CURRENT_TIMESTAMP",
        (page_number, ocr_text, digest, sqlite3.Binary(jpeg), len(jpeg), status),
    )
    cache.commit()
    return digest, status


def upload_pages(token: str, source_hash: str, pages: list[tuple[int, str, str, str, bytes, int]]) -> None:
    statements: list[dict[str, Any]] = []
    for page_number, digest, status, ocr_text, jpeg, image_size in pages:
        statements.append({
            "sql": "INSERT INTO binas_pages(page_number,ocr_text,ocr_status,image_sha256,image_bytes,source_pdf_sha256,updated_at) "
                   "VALUES(?,?,?,?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(page_number) DO UPDATE SET "
                   "ocr_text=excluded.ocr_text,ocr_status=excluded.ocr_status,image_sha256=excluded.image_sha256,"
                   "image_bytes=excluded.image_bytes,source_pdf_sha256=excluded.source_pdf_sha256,updated_at=CURRENT_TIMESTAMP",
            "params": [str(page_number), ocr_text, status, digest, str(image_size), source_hash],
        })
        statements.append({"sql": "DELETE FROM binas_page_image_chunks WHERE page_number = ?", "params": [str(page_number)]})
        for chunk_number, start in enumerate(range(0, len(jpeg), CHUNK_BYTES)):
            chunk = jpeg[start:start + CHUNK_BYTES]
            encoded = base64.b64encode(chunk).decode("ascii")
            statements.append({
                "sql": "INSERT INTO binas_page_image_chunks(page_number,chunk_number,chunk_base64) VALUES(?,?,?)",
                "params": [str(page_number), str(chunk_number), encoded],
            })
    cloudflare_query(token, {"batch": statements})


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    args = parse_args()
    pdf_path = args.pdf.expanduser().resolve()
    if not pdf_path.is_file():
        raise RuntimeError("PDF niet gevonden: " + str(pdf_path))
    source_hash = file_sha256(pdf_path)
    if not 72 <= args.dpi <= 240:
        raise RuntimeError("DPI moet tussen 72 en 240 liggen.")
    if not 40 <= args.jpeg_quality <= 95:
        raise RuntimeError("JPEG-kwaliteit moet tussen 40 en 95 liggen.")
    if args.start_page < 1:
        raise RuntimeError("start-page begint bij 1.")

    try:
        import fitz  # noqa: F401
        from PIL import Image  # noqa: F401
    except ImportError as error:
        raise RuntimeError("Installeer eerst: py -m pip install pymupdf pillow") from error
    check_tesseract(args.tesseract)

    import fitz
    with fitz.open(pdf_path) as document:
        total_pages = document.page_count
    if args.start_page > total_pages:
        raise RuntimeError(f"PDF heeft slechts {total_pages} pagina's.")
    last_page = total_pages if args.max_pages <= 0 else min(total_pages, args.start_page + args.max_pages - 1)
    cache_path = args.cache or pdf_path.with_name(pdf_path.stem + "." + source_hash[:12] + DEFAULT_CACHE_SUFFIX)
    cache = open_cache(cache_path, source_hash)

    token = ""
    remote: dict[int, tuple[str, str, str, int]] = {}
    if not args.dry_run:
        token = os.environ.get("BIOSCOPE_D1_API_TOKEN", "").strip()
        if not token:
            token = getpass.getpass("Cloudflare D1 API-token (wordt niet opgeslagen): ").strip()
        if not token:
            raise RuntimeError("Geen D1 API-token opgegeven.")
        remote = fetch_remote_state(token)

    print(f"BiNaS PDF: {pdf_path.name} ({total_pages} pagina's)")
    print(f"Lokale hervatbare cache: {cache_path}")
    print(f"Verwerking: pagina {args.start_page} t/m {last_page}; {args.dpi} dpi; JPEG {args.jpeg_quality}")
    print("Doel: private Cloudflare D1 in EU; geen R2-bucket en geen GitHub-bronbestand.")

    pending: list[tuple[int, str, str, str, bytes, int]] = []
    done = 0
    total = last_page - args.start_page + 1
    for page_number in range(args.start_page, last_page + 1):
        cached = cache.execute(
            "SELECT ocr_text,image_sha256,image_bytes,image_size,ocr_status FROM pages WHERE page_number=?",
            (page_number,),
        ).fetchone()
        if cached:
            ocr_text, digest, jpeg, image_size, status = cached
            jpeg = bytes(jpeg)
        else:
            jpeg, ocr_text = render_and_ocr(pdf_path, page_number - 1, args.dpi, args.jpeg_quality, args.tesseract)
            digest, status = cache_page(cache, page_number, jpeg, ocr_text)
            image_size = len(jpeg)
        expected_chunks = max(1, (len(jpeg) + CHUNK_BYTES - 1) // CHUNK_BYTES)
        if not args.force and remote.get(page_number) == (source_hash, digest, status, expected_chunks):
            done += 1
            print(f"[{done}/{total}] pagina {page_number}: al aanwezig, overgeslagen")
            continue
        pending.append((page_number, digest, status, ocr_text, jpeg, image_size))
        if args.dry_run:
            done += 1
            print(f"[{done}/{total}] pagina {page_number}: lokaal verwerkt ({len(ocr_text)} OCR-tekens, {image_size} bytes)")
            continue
        if len(pending) >= PAGES_PER_BATCH:
            upload_pages(token, source_hash, pending)
            done += len(pending)
            print(f"[{done}/{total}] D1 bijgewerkt t/m pagina {pending[-1][0]}")
            pending.clear()
    if pending and not args.dry_run:
        upload_pages(token, source_hash, pending)
        done += len(pending)
        print(f"[{done}/{total}] D1 bijgewerkt t/m pagina {pending[-1][0]}")
    if args.dry_run:
        print("DRY-RUN: er is niets naar Cloudflare verzonden.")
    else:
        print("Importbatch afgerond. Voortgang blijft in D1 en de lokale cache; opnieuw starten hervat veilig.")
    cache.close()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Afgebroken. Start later opnieuw; reeds opgeslagen pagina's worden overgeslagen.", file=sys.stderr)
        raise SystemExit(130)
    except Exception as error:
        print("FOUT: " + str(error), file=sys.stderr)
        raise SystemExit(1)
