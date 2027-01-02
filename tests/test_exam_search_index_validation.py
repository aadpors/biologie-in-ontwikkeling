import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "validate-exam-search-index.py"
SPEC = importlib.util.spec_from_file_location("validate_exam_search_index", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def indexed_bundle():
    exam_key = "havo-2027-t1-test"
    return {
        "searchIndexVersion": "1",
        "dataVersion": "2026-12-29-test-search-v1",
        "source": {"publishedExamKeys": [exam_key]},
        "exams": [{"examKey": exam_key}],
        "contextGroups": [
            {
                "id": exam_key + "-context-01",
                "examKey": exam_key,
                "contextText": "Een goedgekeurde context over ecosystemen.",
                "searchText": "ecosystemen",
            },
            {
                "id": exam_key + "-standalone-02",
                "examKey": exam_key,
                "standalone": True,
                "contextText": "",
                "searchText": "losse vraag 2",
            },
        ],
        "questions": [
            {
                "id": exam_key + "-q01",
                "examKey": exam_key,
                "contextGroupId": exam_key + "-context-01",
                "questionText": "Welke organismen horen bij dit ecosysteem?",
                "answerText": "Producenten en consumenten.",
                "searchText": "organismen ecosysteem producenten consumenten",
            },
            {
                "id": exam_key + "-q02",
                "examKey": exam_key,
                "contextGroupId": exam_key + "-standalone-02",
                "questionText": "Wat is een populatie?",
                "answerText": "Een groep organismen van dezelfde soort.",
                "searchText": "populatie organismen soort",
            },
        ],
        "audit": {
            "fullTextSearch": {
                "version": "1",
                "questions": 2,
                "contextGroups": 2,
                "questionsWithoutExtractedQuestionText": 0,
                "contextGroupsWithoutExtractedContextText": 1,
            }
        },
        "totals": {
            "questionsWithSearchIndex": 2,
            "contextGroupsWithSearchIndex": 2,
        },
    }


class FullTextSearchPublicationValidationTests(unittest.TestCase):
    def test_accepts_a_new_exam_when_every_question_and_context_is_indexed(self):
        result = MODULE.validate_bundle(indexed_bundle())
        self.assertEqual(result["publishedExams"], 1)
        self.assertEqual(result["questionsIndexed"], 2)
        self.assertEqual(result["contextGroupsIndexed"], 2)

    def test_allows_only_explicitly_standalone_groups_to_lack_context_text(self):
        bundle = indexed_bundle()
        result = MODULE.validate_bundle(bundle)
        self.assertEqual(result["standaloneGroupsWithoutContextText"], 1)

        bundle["contextGroups"][0]["contextText"] = ""
        with self.assertRaisesRegex(ValueError, "selected context text is missing"):
            MODULE.validate_bundle(bundle)

    def test_rejects_a_published_exam_omitted_from_the_question_and_context_index(self):
        bundle = indexed_bundle()
        new_key = "vwo-2027-t1-new"
        bundle["source"]["publishedExamKeys"].append(new_key)
        bundle["exams"].append({"examKey": new_key})
        with self.assertRaisesRegex(ValueError, "question records do not cover the published exam inventory"):
            MODULE.validate_bundle(bundle)

    def test_rejects_a_question_without_a_search_index_entry(self):
        bundle = indexed_bundle()
        bundle["questions"][0]["searchText"] = ""
        with self.assertRaisesRegex(ValueError, "full-text search field is missing or empty"):
            MODULE.validate_bundle(bundle)

    def test_rejects_an_index_audit_that_does_not_cover_all_questions(self):
        bundle = indexed_bundle()
        bundle["audit"]["fullTextSearch"]["questions"] = 1
        with self.assertRaisesRegex(ValueError, "audit questions is 1; expected 2"):
            MODULE.validate_bundle(bundle)


if __name__ == "__main__":
    unittest.main()
