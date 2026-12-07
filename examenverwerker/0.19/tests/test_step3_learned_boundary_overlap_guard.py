"""Regressietests voor vraag/context-overlap door onafhankelijke grenscorrecties."""

import unittest

from examenverwerker.learning import restore_question_context_overlaps


class LearnedBoundaryOverlapGuardTests(unittest.TestCase):
    def test_realistic_235_pixel_overlap_restores_only_the_conflicting_question(self):
        baseline = [
            {"id": "context-q18", "type": "context", "top": 6134, "bottom": 6700},
            {"id": "question-18", "type": "vraag", "top": 6700, "bottom": 6857},
            {"id": "question-19", "type": "vraag", "top": 6887, "bottom": 6941},
        ]
        learned = [
            {"id": "context-q18", "type": "context", "top": 6134, "bottom": 6700},
            {"id": "question-18", "type": "vraag", "top": 6465, "bottom": 6735,
             "learning_adjusted": True, "learning_offsets_pixels": {"start": -235, "end": -122}},
            {"id": "question-19", "type": "vraag", "top": 6868, "bottom": 6941},
        ]
        result = restore_question_context_overlaps(learned, baseline)
        by_id = {item["id"]: item for item in result}
        self.assertEqual((by_id["question-18"]["top"], by_id["question-18"]["bottom"]), (6700, 6857))
        self.assertTrue(by_id["question-18"]["overlap_guard_reverted"])
        self.assertEqual((by_id["question-19"]["top"], by_id["question-19"]["bottom"]), (6868, 6941))
        self.assertEqual(by_id["question-18"]["learning_offsets_pixels"], {"start": -235, "end": -122})

    def test_iterates_when_restoring_one_fragment_exposes_a_second_overlap(self):
        baseline = [
            {"id": "context-a", "type": "context", "top": 100, "bottom": 150},
            {"id": "question-a", "type": "vraag", "top": 150, "bottom": 200},
            {"id": "context-b", "type": "context", "top": 200, "bottom": 250},
            {"id": "question-b", "type": "vraag", "top": 250, "bottom": 300},
        ]
        learned = [
            {"id": "context-a", "type": "context", "top": 100, "bottom": 150},
            {"id": "question-a", "type": "vraag", "top": 140, "bottom": 180},
            {"id": "context-b", "type": "context", "top": 190, "bottom": 260},
            {"id": "question-b", "type": "vraag", "top": 260, "bottom": 300},
        ]
        result = restore_question_context_overlaps(learned, baseline)
        by_id = {item["id"]: item for item in result}
        self.assertEqual(
            {key: (by_id[key]["top"], by_id[key]["bottom"]) for key in by_id},
            {"context-a": (100, 150), "question-a": (150, 200),
             "context-b": (200, 250), "question-b": (260, 300)},
        )
        self.assertTrue(by_id["question-a"]["overlap_guard_reverted"])
        self.assertTrue(by_id["context-b"]["overlap_guard_reverted"])

    def test_non_overlapping_learned_boundaries_are_preserved(self):
        baseline = [
            {"id": "context", "type": "context", "top": 100, "bottom": 200},
            {"id": "question", "type": "vraag", "top": 200, "bottom": 300},
        ]
        learned = [
            {"id": "context", "type": "context", "top": 105, "bottom": 195},
            {"id": "question", "type": "vraag", "top": 205, "bottom": 295},
        ]
        result = restore_question_context_overlaps(learned, baseline)
        by_id = {item["id"]: item for item in result}
        self.assertEqual((by_id["context"]["top"], by_id["context"]["bottom"]), (105, 195))
        self.assertEqual((by_id["question"]["top"], by_id["question"]["bottom"]), (205, 295))
        self.assertNotIn("overlap_guard_reverted", by_id["context"])
        self.assertNotIn("overlap_guard_reverted", by_id["question"])

    def test_all_conflicting_pairs_are_restored_but_unrelated_fragments_are_not(self):
        baseline = [
            {"id": "c1", "type": "context", "top": 0, "bottom": 50},
            {"id": "q1", "type": "vraag", "top": 50, "bottom": 100},
            {"id": "c2", "type": "context", "top": 200, "bottom": 250},
            {"id": "q2", "type": "vraag", "top": 250, "bottom": 300},
            {"id": "q3", "type": "vraag", "top": 400, "bottom": 450},
        ]
        learned = [
            {"id": "c1", "type": "context", "top": 0, "bottom": 60},
            {"id": "q1", "type": "vraag", "top": 40, "bottom": 100},
            {"id": "c2", "type": "context", "top": 200, "bottom": 260},
            {"id": "q2", "type": "vraag", "top": 240, "bottom": 300},
            {"id": "q3", "type": "vraag", "top": 410, "bottom": 450},
        ]
        result = restore_question_context_overlaps(learned, baseline)
        by_id = {item["id"]: item for item in result}
        for identifier in ("c1", "q1", "c2", "q2"):
            original = next(item for item in baseline if item["id"] == identifier)
            self.assertEqual((by_id[identifier]["top"], by_id[identifier]["bottom"]),
                             (original["top"], original["bottom"]))
            self.assertTrue(by_id[identifier]["overlap_guard_reverted"])
        self.assertEqual((by_id["q3"]["top"], by_id["q3"]["bottom"]), (410, 450))

    def test_overlapping_detector_baseline_is_rejected(self):
        baseline = [
            {"id": "context", "type": "context", "top": 100, "bottom": 220},
            {"id": "question", "type": "vraag", "top": 200, "bottom": 300},
        ]
        with self.assertRaisesRegex(ValueError, "oorspronkelijke automatische"):
            restore_question_context_overlaps(baseline, baseline)

    def test_conflict_without_matching_baseline_id_is_rejected(self):
        baseline = [
            {"id": "context", "type": "context", "top": 100, "bottom": 200},
            {"id": "question", "type": "vraag", "top": 200, "bottom": 300},
        ]
        learned = [
            {"id": "context", "type": "context", "top": 100, "bottom": 220},
            {"id": "different-question-id", "type": "vraag", "top": 190, "bottom": 300},
        ]
        with self.assertRaisesRegex(ValueError, "niet naar de nulmeting"):
            restore_question_context_overlaps(learned, baseline)


if __name__ == "__main__":
    unittest.main()
