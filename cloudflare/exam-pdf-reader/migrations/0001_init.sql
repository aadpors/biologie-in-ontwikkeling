-- BioScope exam PDF reader.
-- Only published opgaven-PDFs are indexed. Correction documents are excluded.
CREATE TABLE IF NOT EXISTS exam_documents (
  exam_key TEXT PRIMARY KEY,
  level TEXT NOT NULL CHECK(level IN ('havo','vwo')),
  exam_year INTEGER NOT NULL,
  period INTEGER NOT NULL CHECK(period BETWEEN 1 AND 3),
  filename TEXT NOT NULL,
  source_url TEXT NOT NULL,
  source_branch TEXT NOT NULL,
  source_commit TEXT NOT NULL,
  source_pdf_sha256 TEXT NOT NULL CHECK(length(source_pdf_sha256)=64),
  size_bytes INTEGER NOT NULL CHECK(size_bytes > 0),
  page_count INTEGER NOT NULL DEFAULT 0,
  imported_page_count INTEGER NOT NULL DEFAULT 0,
  extraction_status TEXT NOT NULL DEFAULT 'pending',
  imported_at TEXT,
  UNIQUE(level,exam_year,period)
);

CREATE TABLE IF NOT EXISTS exam_pages (
  id INTEGER PRIMARY KEY,
  exam_key TEXT NOT NULL REFERENCES exam_documents(exam_key) ON DELETE CASCADE,
  page_number INTEGER NOT NULL CHECK(page_number > 0),
  page_text TEXT NOT NULL,
  text_sha256 TEXT NOT NULL CHECK(length(text_sha256)=64),
  extraction_method TEXT NOT NULL CHECK(extraction_method IN ('pdf_text','ocr','mixed')),
  UNIQUE(exam_key,page_number)
);

CREATE INDEX IF NOT EXISTS idx_exam_pages_exam_page
  ON exam_pages(exam_key,page_number);

CREATE VIRTUAL TABLE IF NOT EXISTS exam_pages_fts
  USING fts5(
    exam_key UNINDEXED,
    page_number UNINDEXED,
    page_text,
    content='exam_pages',
    content_rowid='id',
    tokenize='unicode61'
  );

CREATE TRIGGER IF NOT EXISTS exam_pages_ai AFTER INSERT ON exam_pages BEGIN
  INSERT INTO exam_pages_fts(rowid,exam_key,page_number,page_text)
  VALUES(new.id,new.exam_key,new.page_number,new.page_text);
END;

CREATE TRIGGER IF NOT EXISTS exam_pages_ad AFTER DELETE ON exam_pages BEGIN
  INSERT INTO exam_pages_fts(exam_pages_fts,rowid,exam_key,page_number,page_text)
  VALUES('delete',old.id,old.exam_key,old.page_number,old.page_text);
END;

CREATE TRIGGER IF NOT EXISTS exam_pages_au AFTER UPDATE ON exam_pages BEGIN
  INSERT INTO exam_pages_fts(exam_pages_fts,rowid,exam_key,page_number,page_text)
  VALUES('delete',old.id,old.exam_key,old.page_number,old.page_text);
  INSERT INTO exam_pages_fts(rowid,exam_key,page_number,page_text)
  VALUES(new.id,new.exam_key,new.page_number,new.page_text);
END;
