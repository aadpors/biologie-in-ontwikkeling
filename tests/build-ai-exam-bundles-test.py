import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import build_ai_exam_bundles as builder


class AiBundleBuilderTests(unittest.TestCase):
    def make_source(self, root: Path, relative: str, color: str) -> str:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (40, 30), color=color).save(path, format="PNG")
        return "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/" + "a" * 40 + "/examenverwerker/0.19/synced-data/" + relative

    def test_builds_pinned_context_and_question_sources(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_root = root / "synced-data"
            source_root.mkdir()
            context_url = self.make_source(source_root, "exams/test/contexts/context.png", "white")
            question_url = self.make_source(source_root, "exams/test/questions/question.png", "black")
            dataset = {
                "schemaVersion": "1.0",
                "dataVersion": "test-version",
                "source": {"commit": "b" * 40},
                "exams": [{"id": "havo-2026-t1", "title": "Testexamen"}],
                "questions": [{
                    "id": "havo-2026-t1-q01",
                    "examId": "havo-2026-t1",
                    "contextGroupId": "group-1",
                    "level": "havo",
                    "year": 2026,
                    "period": 1,
                    "number": 1,
                    "interactionType": "open",
                    "questionType": "open",
                    "answerKind": "text",
                    "maxPoints": 2,
                    "answerText": "Een juist antwoord bevat een uitleg.",
                    "pointsMatch": True,
                    "classification": {"status": "classified", "theme": "Leven", "concept": "Stofwisseling", "end": "B1"},
                    "questionImages": [{"url": question_url, "kind": "selected-question"}],
                }],
                "contextGroups": [{
                    "id": "group-1",
                    "title": "Testcontext",
                    "description": "",
                    "questionNumbers": [1],
                    "fragments": [{"title": "Context", "questionNumbers": [1], "pageNumber": 1, "order": 1, "imageUrl": context_url}],
                }],
            }
            data_path = root / "dataset.json"
            data_path.write_text(json.dumps(dataset), encoding="utf-8")
            output = root / "output"
            summary = builder.build(data_path, source_root, output)
            self.assertEqual(summary["availableQuestionCount"], 1)
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            entry = manifest["questions"]["havo-2026-t1-q01"]
            self.assertTrue(entry["available"])
            bundle = json.loads((output / entry["bundlePath"]).read_text(encoding="utf-8"))
            self.assertEqual(bundle["questionId"], "havo-2026-t1-q01")
            self.assertEqual([item["kind"] for item in bundle["imageSources"]], ["context", "question"])
            self.assertEqual(len(bundle["imageSources"][0]["sha256"]), 64)

    def test_missing_context_or_question_image_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_root = root / "synced-data"
            source_root.mkdir()
            dataset = {
                "schemaVersion": "1.0",
                "dataVersion": "test",
                "source": {"commit": "c" * 40},
                "exams": [],
                "questions": [{
                    "id": "havo-2026-t1-q01", "contextGroupId": "group",
                    "number": 1, "interactionType": "open", "maxPoints": 1,
                    "answerText": "Correct antwoord", "classification": {"status": "classified"},
                }],
                "contextGroups": [{"id": "group", "fragments": []}],
            }
            data_path = root / "dataset.json"
            data_path.write_text(json.dumps(dataset), encoding="utf-8")
            summary = builder.build(data_path, source_root, root / "output")
            manifest = json.loads((root / "output" / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["availableQuestionCount"], 0)
            self.assertFalse(manifest["questions"]["havo-2026-t1-q01"]["available"])


if __name__ == "__main__":
    unittest.main()
