import re
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATASET_PATHS = {
    # The snippet workflow validates freshly generated root inventories;
    # the website workflow validates the checked-in legacy exports. Prefer
    # generated files when present, otherwise fall back to the archived source.
    "exam-mcq.json": "exam-mcq.json" if (ROOT / "exam-mcq.json").is_file() else "archive/legacy-exam-exports/exam-mcq.json",
    "exam-open.json": "exam-open.json" if (ROOT / "exam-open.json").is_file() else "archive/legacy-exam-exports/exam-open.json",
    "exam-contexts.json": "exam-contexts.json",
}
DATASETS = [
    ("exam-mcq.json", "meerkeuzevragen"),
    ("exam-open.json", "open vragen"),
    ("exam-contexts.json", "open vragen"),
]

errors = []
total = 0
# Original PDFs now live on the pinned Examenverwerker sync branch. Only
# check local legacy attachment paths in older checkouts that still carry
# the removed examens/ directory; the active dataset validates sourceDocuments. 
HAS_LEGACY_EXAM_PDF_DIRECTORY = (ROOT / "examens").is_dir()
for filename, label in DATASETS:
    records = json.loads((ROOT / DATASET_PATHS.get(filename, filename)).read_text(encoding="utf-8"))
    for record in records:
        total += 1
        qid = record.get("id") or f'{record.get("level")} {record.get("year")}-{record.get("period")} vraag {record.get("n")}'
        paths = record.get("images") or []
        primary = record.get("image")
        if (
            record.get("level") == "Havo"
            and str(record.get("year")) == "2024"
            and str(record.get("period")) == "1"
            and int(record.get("n", 0)) == 3
            and filename in {"exam-contexts.json", "exam-open.json"}
            and (not paths or paths[0] != "exam-snippets/context-ha24t1-q1-complete.jpg")
        ):
            errors.append(
                f"{label} {qid}: gedeelde algemene hartklepcontext ontbreekt "
                "of staat niet vóór de vraagafbeelding"
            )
        # A numbered statement list is part of the question whenever the
        # response asks students to judge/identify those statements. It must
        # not remain in the general context text; the renderer starts the
        # question crop at the detected lead-in.
        question_prompt = record.get("q", "")
        numbered_answer = bool(
            __import__("re").search(
                r"(?i)(schrijf|noteer)\s+de\s+nummers|welke\s+uitspraak|"
                r"welk\s+van\s+deze\s+uitspraken|welke\s+van\s+deze\s+uitspraken",
                question_prompt,
            )
        )
        source_text = record.get("source", "")
        has_statement_block = bool(
            __import__("re").search(
                r"(?is)(?:uitspraken?|situaties?|onderdelen|processen|stoffen|"
                r"kenmerken|gevolgen|conclusies|gegevens)[^\n]*:?\s*"
                r"(?:\n[^\n]*){0,2}\n\s*1(?:[.)]\s+|\s+\S).*?"
                r"\n\s*2(?:[.)]\s+|\s+\S)",
                source_text,
            )
        )
        if numbered_answer and has_statement_block:
            errors.append(
                f"{label} {qid}: genummerde vraagonderdelen staan nog in de algemene contexttekst"
            )
        if HAS_LEGACY_EXAM_PDF_DIRECTORY:
            for attachment in record.get("attachmentPdfs", []):
                if not (ROOT / attachment).is_file():
                    errors.append(f"{label} {qid}: ontbrekende volledige uitwerkbijlage {attachment}")
        if not primary:
            errors.append(f"{label} {qid}: geen primaire samengestelde afbeelding")
        complete_single_page = (
            len(paths) == 1
            and paths[0] == primary
            and "question-complete-" in paths[0].lower()
        )
        if len(paths) < 2 and not complete_single_page:
            errors.append(f"{label} {qid}: verwacht aparte context- en vraagafbeelding of één volledige bronpagina, kreeg {len(paths)}")
        if len(paths) != len(set(paths)):
            errors.append(f"{label} {qid}: dubbele afbeelding in images-array")
        if not paths:
            errors.append(f"{label} {qid}: geen losse context-/vraagafbeeldingen gekoppeld")
        else:
            # The frontend labels every image before the final one as context;
            # the final image must therefore be the question crop itself.
            if not all("context" in p.lower() for p in paths[:-1]):
                errors.append(f"{label} {qid}: een tussenafbeelding is geen contextafbeelding: {paths[:-1]}")
            if not any(("question" in paths[-1].lower() or "mcq-" in paths[-1].lower()) for _ in [0]):
                errors.append(f"{label} {qid}: laatste afbeelding is geen vraagafbeelding: {paths[-1]}")
        # Targeted visual regressions for known source-page boundary failures.
        if (
            filename in {"exam-open.json", "exam-contexts.json"}
            and record.get("level") == "Havo"
            and str(record.get("year")) == "2024"
            and str(record.get("period")) == "1"
            and int(record.get("n", 0)) == 3
            and len(paths) >= 2
        ):
            question_image = ROOT / paths[-1]
            with Image.open(question_image) as image:
                gray = image.convert("L")
                pixels = gray.load()
                width, height = gray.size
                for y in range(max(0, height - 12), height):
                    if sum(1 for x in range(width) if pixels[x, y] < 235) >= width * 0.70:
                        errors.append(f"{label} {qid}: horizontale paginascheidingslijn blijft aan de onderrand van de vraagafbeelding staan")
                        break
                gray.close()
        visual_minimums = {
            ("Havo", "2024", "1", 27): 500,
            ("Vwo", "2025", "1", 11): 600,
        }
        visual_key = (record.get("level"), str(record.get("year")), str(record.get("period")), int(record.get("n", 0)))
        if filename in {"exam-open.json", "exam-contexts.json"} and visual_key in visual_minimums and paths:
            with Image.open(ROOT / paths[0]) as image:
                if image.height < visual_minimums[visual_key]:
                    errors.append(
                        f"{label} {qid}: contextafbeelding lijkt een doorlopende figuur af te snijden "
                        f"({image.height}px; verwacht minstens {visual_minimums[visual_key]}px)"
                    )

        for rel in ([primary] if primary else []) + paths:
            path = ROOT / rel
            if not path.is_file():
                errors.append(f"{label} {qid}: ontbrekend bestand {rel}")
                continue
            try:
                with Image.open(path) as image:
                    image.verify()
                with Image.open(path) as image:
                    if image.width < 100 or image.height < 30:
                        errors.append(f"{label} {qid}: onwaarschijnlijk kleine afbeelding {rel} ({image.size})")
            except Exception as exc:
                errors.append(f"{label} {qid}: ongeldige afbeelding {rel}: {exc}")

# Regression: a lead-in introducing numbered statements belongs to the
# question, never to its general context. This scans every generated exam card,
# not only individually named exceptions.
list_heading_re = __import__("re").compile(
    r"^\\s*(?:hieronder|hierna)\\s+(?:staan|staat|is|zijn|volgt|volgen|wordt|worden)\\b",
    __import__("re").I,
)
numbered_item_re = __import__("re").compile(r"^\\s*([1-4])(?:[.)]\\s+|\\s+\\S)")
for filename in ("exam-mcq.json", "exam-open.json"):
    records = json.loads((ROOT / DATASET_PATHS.get(filename, filename)).read_text(encoding="utf-8"))
    for record in records:
        source_lines = [line.strip() for line in str(record.get("source", "")).splitlines() if line.strip()]
        question_text = str(record.get("q", ""))
        for index, line in enumerate(source_lines):
            if not list_heading_re.match(line):
                continue
            following = source_lines[index + 1:index + 18]
            numbers = {
                int(match.group(1))
                for item in following
                if (match := numbered_item_re.match(item))
            }
            if len(numbers) >= 2:
                errors.append(
                    f"{filename} {record.get('id')}: vraaginleiding met genummerde uitspraken staat nog in de algemene context: {line}"
                )
                if line not in question_text:
                    errors.append(
                        f"{filename} {record.get('id')}: verplaatste vraaginleiding ontbreekt in het vraagveld: {line}"
                    )

# Havo 2025-I question 26 is the original reported regression and must remain
# correct after the generalized extraction pass.
q26_regression = next(
    (q for q in json.loads((ROOT / DATASET_PATHS["exam-open.json"]).read_text(encoding="utf-8"))
     if q.get("id") == "ha25t1-open-26"),
    None,
)
if q26_regression:
    if "Hieronder staan drie uitspraken." in str(q26_regression.get("source", "")):
        errors.append("Havo 2025-I vraag 26: de vraaginleiding staat nog in source/context")
    if "Hieronder staan drie uitspraken." not in str(q26_regression.get("q", "")):
        errors.append("Havo 2025-I vraag 26: de vraaginleiding ontbreekt in de vraag")
    if q26_regression.get("images", [])[-1:] != ["exam-snippets/question-ha25t1-26-only.jpg"]:
        errors.append("Havo 2025-I vraag 26: de vraagafbeelding is niet als laatste afbeelding gekoppeld")


open_by_id = {
    record.get("id"): record
    for record in json.loads((ROOT / DATASET_PATHS["exam-open.json"]).read_text(encoding="utf-8"))
}

# Havo 2025-I q34 shares q33's information framework, but not q33's question.
q34 = open_by_id.get("ha25t1-open-34")
q33 = open_by_id.get("ha25t1-open-33")
if not q34 or not q33:
    errors.append("Havo 2025-I vraag 34: gegevensrecord ontbreekt")
else:
    q30 = open_by_id.get("ha25t1-open-30")
    q32 = open_by_id.get("ha25t1-open-32")
    expected_source = "\n\n".join(
        record.get("source", "").strip()
        for record in (q30, q32, q33)
        if record and record.get("source")
    )
    if not q30 or not q32 or q34.get("source") != expected_source:
        errors.append("Havo 2025-I vraag 34: volledige onderzoeksopzet, erfelijkheidsbewijs en genetische context ontbreken of wijken af")
    if "Hieronder staan uitspraken" in q34.get("q", "") or "mutante allel" in q34.get("q", ""):
        errors.append("Havo 2025-I vraag 34: vraag 33 is nog opgenomen in de vraagtekst")
    if "Beschrijf hoe evolutie tot een grotere milt kan hebben geleid." not in q34.get("q", ""):
        errors.append("Havo 2025-I vraag 34: eigen evolutievraag ontbreekt")
    expected = [
        "exam-snippets/context-ha25t1-q30-complete.jpg",
        "exam-snippets/context-ha25t1-q32-complete.jpg",
        "exam-snippets/context-ha25t1-q33-complete.jpg",
        "exam-snippets/question-ha25t1-34-only.jpg",
    ]
    if q34.get("images") != expected:
        errors.append("Havo 2025-I vraag 34: context- en vraagafbeelding zijn niet correct gescheiden")
    else:
        with Image.open(ROOT / expected[3]) as image:
            if image.height < 90 or image.height > 220:
                errors.append(
                    f"Havo 2025-I vraag 34: vraaguitsnede heeft {image.height}px hoogte; "
                    "verwacht een compacte uitsnede van 90–220px zonder paginavoettekst"
                )

# Audit the lower edge of every generated question crop.
for image_path in sorted((ROOT / "exam-snippets").glob("question-*.jpg")):
    try:
        with Image.open(image_path) as source:
            gray = source.convert("L")
            pixels = gray.load()
            width, height = gray.size
            for y in range(max(0, height - 12), height):
                if sum(1 for x in range(width) if pixels[x, y] < 235) >= width * 0.70:
                    errors.append(
                        f"{image_path.name}: horizontale paginascheidingslijn of rand "
                        "blijft aan de onderrand van de vraagafbeelding staan"
                    )
                    break
            gray.close()
    except Exception as exc:
        errors.append(f"{image_path.name}: kan vraagafbeelding niet visueel controleren: {exc}")

# Every official correction-scheme manifest entry must resolve to a readable generated image.
cv_manifest = json.loads((ROOT / "scripts" / "cv-snippets.json").read_text(encoding="utf-8"))
for item in cv_manifest:
    for key in ("output", "amendment_output"):
        rel = item.get(key)
        if not rel:
            continue
        path = ROOT / "exam-snippets" / rel if not str(rel).startswith("exam-snippets/") else ROOT / rel
        if not path.is_file():
            errors.append(f"correctievoorschrift {item.get('id')}: ontbrekende snippet {path.relative_to(ROOT)}")
            continue
        try:
            with Image.open(path) as image:
                image.verify()
            with Image.open(path) as image:
                if image.width < 100 or image.height < 30:
                    errors.append(f"correctievoorschrift {item.get('id')}: onwaarschijnlijk kleine afbeelding {rel} ({image.size})")
        except Exception as exc:
            errors.append(f"correctievoorschrift {item.get('id')}: ongeldige afbeelding {rel}: {exc}")

# Explicit visual regressions reported during the Havo 2025-I audit.
def audit_crop_height(rel, minimum, label, maximum=None):
    path = ROOT / rel
    if not path.is_file():
        errors.append(f"{label}: ontbrekende uitsnede {rel}")
        return
    try:
        with Image.open(path) as image:
            height = image.height
        if height < minimum or (maximum is not None and height > maximum):
            bound = f"minimaal {minimum}px" if maximum is None else f"tussen {minimum} en {maximum}px"
            errors.append(f"{label}: uitsnede heeft {height}px hoogte; verwacht {bound}")
    except Exception as exc:
        errors.append(f"{label}: uitsnede kan niet worden gelezen: {exc}")

mcq_by_id = {
    record.get("id"): record
    for record in json.loads((ROOT / DATASET_PATHS["exam-mcq.json"]).read_text(encoding="utf-8"))
}
q26 = open_by_id.get("ha25t1-open-26")
if not q26 or len(q26.get("images", [])) < 2:
    errors.append("Havo 2025-I vraag 26: context- en vraaguitsnede ontbreken")
else:
    if q26["images"][0] != "exam-snippets/context-ha25t1-q26-complete.jpg":
        errors.append("Havo 2025-I vraag 26: algemene Bajau-context is niet apart gekoppeld")
    if q26["images"][-1] != "exam-snippets/question-ha25t1-26-only.jpg":
        errors.append("Havo 2025-I vraag 26: vraaguitsnede met drie uitspraken ontbreekt")
    audit_crop_height(q26["images"][-1], 200, "Havo 2025-I vraag 26: drie uitspraken en instructie")

q27 = mcq_by_id.get("ha25t1-mcq-27")
if not q27 or not q27.get("images") or q27["images"][0] != "exam-snippets/context-ha25t1-q27-complete.jpg":
    errors.append("Havo 2025-I vraag 27: eigen zeehondencontext ontbreekt of is vervangen door de Bajau-context")
elif "Uit onderzoek bij zeehonden" not in q27.get("source", "") or "De Bajau" in q27.get("source", ""):
    errors.append("Havo 2025-I vraag 27: de tekstuele context is niet exclusief de zeehondencontext")

# The question-specific statement lists must be moved out of shared context
# and remain attached to the question text and question image.
q23 = mcq_by_id.get("ha26t1-mcq-23")
if not q23 or q23.get("q", "").strip() != "Welke uitspraak is juist?":
    errors.append("Havo 2026-I vraag 23: vraagprompt ontbreekt")
if q23 and "Hieronder staan uitspraken over de vergelijking" in q23.get("source", ""):
    errors.append("Havo 2026-I vraag 23: vraaguitspraken staan nog in de algemene context")
if not q23 or len(q23.get("images", [])) < 2 or q23["images"][-1] != "exam-snippets/question-ha26t1-23-only.jpg":
    errors.append("Havo 2026-I vraag 23: aparte vraaguitsnede ontbreekt")
else:
    audit_crop_height(q23["images"][-1], 200, "Havo 2026-I vraag 23: inleiding en twee uitspraken")

q2 = open_by_id.get("vw24t2-open-2")
if not q2 or "Over het cladogram worden de volgende uitspraken gedaan" not in q2.get("q", ""):
    errors.append("Vwo 2024-II vraag 2: uitspraken ontbreken bij de vraagtekst")
elif "Over het cladogram worden de volgende uitspraken gedaan" in q2.get("source", ""):
    errors.append("Vwo 2024-II vraag 2: vraaguitspraken staan nog in de algemene context")
if not q2 or len(q2.get("images", [])) < 2 or q2["images"][-1] != "exam-snippets/question-vw24t2-2-only.jpg":
    errors.append("Vwo 2024-II vraag 2: aparte vraaguitsnede ontbreekt")
else:
    audit_crop_height(q2["images"][-1], 100, "Vwo 2024-II vraag 2: inleiding en drie uitspraken")

q29 = open_by_id.get("ha25t1-open-29")
if not q29 or len(q29.get("images", [])) < 2:
    errors.append("Havo 2025-I vraag 29: aparte vraaguitsnede ontbreekt")
else:
    audit_crop_height(
        q29["images"][-1], 30,
        "Havo 2025-I vraag 29: onderrand van de vraaguitsnede",
        maximum=120,
    )

q18_cv = next((item for item in cv_manifest if item.get("id") == "vw26t1-open-18"), None)
if not q18_cv:
    errors.append("Vwo 2026-I vraag 18: CV-koppeling ontbreekt")
else:
    audit_crop_height(
        f"exam-snippets/{q18_cv['output']}", 100,
        "Vwo 2026-I vraag 18: beide beoordelingscriteria",
    )


# The legacy static exports contain only the 2024–2026 questions.
# The additional 2023 rubric records belong to the normalized Examenverwerker
# dataset and must not be required in exam-open.json / exam-mcq.json.
rubric_records = json.loads((ROOT / "scripts" / "exam-rubricering.json").read_text(encoding="utf-8"))
rubric_by_id = {item.get("id"): item for item in rubric_records}
legacy_rubric_by_id = {
    qid: item for qid, item in rubric_by_id.items()
    if not qid.startswith(("ha23", "vw23")) and not re.fullmatch(r"vw21t2-\d+", qid or "")
}
classified_ids = set()
for filename in ("exam-open.json", "exam-mcq.json"):
    records = json.loads((ROOT / DATASET_PATHS.get(filename, filename)).read_text(encoding="utf-8"))
    for record in records:
        qid = record.get("id")
        if qid in classified_ids:
            errors.append(f"{filename} {qid}: dubbel vraag-ID in exameninventaris")
        classified_ids.add(qid)
        expected = legacy_rubric_by_id.get(qid)
        if expected is None:
            errors.append(f"{filename} {qid}: geen rubricering in exam-rubricering.json")
            continue
        for field in ("theme", "concept", "end"):
            if record.get(field) != expected.get(field) or record.get(field) in (None, "", "Nog te rubriceren"):
                errors.append(f"{filename} {qid}: {field}-rubricering ontbreekt of wijkt af van de gecontroleerde indeling")
if len(legacy_rubric_by_id) != 519 or classified_ids != set(legacy_rubric_by_id):
    errors.append(
        f"Legacy-rubricering dekt niet exact alle 519 vragen uit 2024–2026 "
        f"(rubricering={len(legacy_rubric_by_id)}, vragen={len(classified_ids)})"
    )

if errors:
    print("\n".join(errors))
    raise SystemExit(f"Controle mislukt: {len(errors)} fouten in {total} vragen.")
print(f"Controle geslaagd: {total} vragen; alle primaire, context- en vraagafbeeldingen bestaan en zijn leesbare afbeeldingen.")
