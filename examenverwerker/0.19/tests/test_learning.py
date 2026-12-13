"""Regressietests voor de uitlegbare zelflerende detectielaag."""
import tempfile
import unittest

from examenverwerker.learning_diagnostics import (
    changed_paths, summarize_records, independent_exam_summary,
    build_regression_case_inventory, layout_family_summary,
    visual_boundary_family_summary,
)
from examenverwerker.layout_learning import group_layout_examples, validate_exam_partitions
from pathlib import Path
from PIL import Image

from examenverwerker.learning import (
    MIN_EXAMPLES_PER_FEATURE,
    MIN_INDEPENDENT_EXAMS_PER_FEATURE,
    latest_feedback_snapshots,
    build_learning_profile,
    learned_adjustment,
    question_start_features,
    build_boundary_learning_profile,
    build_context_learning_profile,
    apply_context_range_learning,
    learned_boundary_overrides,
    apply_stitched_boundary_learning,
    apply_stitched_context_learning,
    stitched_boundary_layout_features,
    build_stitched_boundary_feedback,
    build_manual_boundary_reference_feedback,
    apply_stitched_manual_reference_learning,
    build_context_range_feedback,
)
from examenverwerker.storage import Store
from examenverwerker.visual_boundary_audit import build_visual_boundary_audit


class LearningTests(unittest.TestCase):
    def test_x_band_feature_value_uses_stable_decimal_format(self):
        candidate = {
            "text": "1",
            "pdf_bbox": [90, 120, 100, 134],
            "font_size": 11,
            "source": "automatic",
        }
        features = question_start_features(candidate, {"width": 600, "height": 800})
        self.assertEqual(features["x_band"], "0.15")

    def test_question_start_features_are_independent_of_render_resolution(self):
        candidate = {
            "text": "2p 17 Via welk bloedvat wordt zuurstof vervoerd?",
            "pdf_bbox": [60, 120, 72, 134],
            "font_size": 11,
            "source": "automatic",
        }
        features = question_start_features(candidate, {"width": 600, "height": 800})
        self.assertEqual(features["x_band"], "0.1")
        self.assertEqual(features["y_zone"], "body")
        self.assertEqual(features["font_band"], "normal")

    def test_profile_does_not_activate_from_too_few_examples(self):
        examples = [
            {
                "exam_id": f"exam-{index}",
                "accepted": True,
                "features": {"form": "standalone_number"},
            }
            for index in range(MIN_EXAMPLES_PER_FEATURE - 1)
        ]
        profile = build_learning_profile(examples)
        self.assertEqual(profile["active_feature_count"], 0)
        adjustment = learned_adjustment({"form": "standalone_number"}, profile)
        self.assertFalse(adjustment["learning_active"])
        self.assertEqual(adjustment["score_adjustment"], 0.0)

    def test_profile_activates_only_after_example_and_exam_thresholds(self):
        examples = [
            {
                "exam_id": f"exam-{index % MIN_INDEPENDENT_EXAMS_PER_FEATURE}",
                "accepted": index < 4,
                "features": {"form": "standalone_number"},
            }
            for index in range(MIN_EXAMPLES_PER_FEATURE)
        ]
        profile = build_learning_profile(examples)
        self.assertEqual(profile["active_feature_count"], 1)
        self.assertEqual(profile["independent_exam_count"], MIN_INDEPENDENT_EXAMS_PER_FEATURE)
        adjustment = learned_adjustment({"form": "standalone_number"}, profile)
        self.assertTrue(adjustment["learning_active"])
        self.assertGreater(adjustment["score_adjustment"], 0)
        self.assertEqual(adjustment["evidence"][0]["examples"], MIN_EXAMPLES_PER_FEATURE)
        self.assertEqual(
            adjustment["evidence"][0]["independent_exams"],
            MIN_INDEPENDENT_EXAMS_PER_FEATURE,
        )

    def test_latest_feedback_snapshot_wins_for_same_exam_stage_and_source(self):
        records = [
            {
                "feedback_id": 12, "created_at": "2026-11-30 10:00:00",
                "exam_id": "exam-a", "stage": "question_starts:opgaven",
                "source_hash": "same-pdf",
                "accepted": {"examples": [{"accepted": True}]},
            },
            {
                "feedback_id": 13, "created_at": "2026-11-30 09:59:00",
                "exam_id": "exam-a", "stage": "question_starts:opgaven",
                "source_hash": "same-pdf",
                "accepted": {"examples": [{"accepted": False}]},
            },
            {
                "feedback_id": 14, "created_at": "2026-11-30 10:06:00",
                "exam_id": "exam-b", "stage": "question_starts:opgaven",
                "source_hash": "other-pdf",
                "accepted": {"examples": [{"accepted": True}]},
            },
        ]
        latest = latest_feedback_snapshots(records)
        self.assertEqual(len(latest), 2)
        exam_a = next(item for item in latest if item["exam_id"] == "exam-a")
        self.assertFalse(exam_a["accepted"]["examples"][0]["accepted"])

    def test_many_examples_from_one_exam_do_not_activate_learning(self):
        examples = [
            {
                "exam_id": "one-exam-only",
                "accepted": index % 2 == 0,
                "features": {"form": "standalone_number"},
            }
            for index in range(50)
        ]
        profile = build_learning_profile(examples)
        self.assertEqual(profile["learned_features"][0]["examples"], 50)
        self.assertEqual(profile["learned_features"][0]["independent_exams"], 1)
        self.assertFalse(profile["learned_features"][0]["eligible"])
        self.assertEqual(profile["active_feature_count"], 0)

    def test_score_adjustment_is_bounded_and_never_sets_acceptance(self):
        examples = [
            {"accepted": False, "features": {"form": "sequence_warning"}}
            for _ in range(20)
        ]
        profile = build_learning_profile(examples)
        adjustment = learned_adjustment({"form": "sequence_warning"}, profile)
        self.assertGreaterEqual(adjustment["score_adjustment"], -0.15)
        self.assertLessEqual(adjustment["score_adjustment"], 0.15)
        self.assertNotIn("accepted", adjustment)

    def test_boundary_profile_learns_median_manual_offsets_per_document_type(self):
        records = [
            {
                "exam_id": "exam-a",
                "stage": "fragment_boundaries:opgaven",
                "source_hash": "pdf-a",
                "accepted": {"examples": [
                    {"start_offset": -2, "end_offset": 4},
                    {"start_offset": -4, "end_offset": 6},
                ]},
            },
            {
                "exam_id": "exam-b",
                "stage": "fragment_boundaries:opgaven",
                "source_hash": "pdf-b",
                "accepted": {"examples": [
                    {"start_offset": -3, "end_offset": 5},
                    {"start_offset": -3, "end_offset": 5},
                ]},
            },
            {
                "exam_id": "exam-c",
                "stage": "fragment_boundaries:opgaven",
                "source_hash": "pdf-c",
                "accepted": {"examples": [
                    {"start_offset": -5, "end_offset": 7},
                ]},
            },
        ]
        profile = build_boundary_learning_profile(records)
        self.assertTrue(profile["opgaven"]["active"])
        self.assertEqual(profile["opgaven"]["independent_exams"], 3)
        self.assertEqual(profile["opgaven"]["median_start_offset"], -3)
        self.assertEqual(profile["opgaven"]["median_end_offset"], 5)

    def test_boundary_offset_profiles_weight_independent_exams_equally(self):
        """Veel vragen uit één examen mogen de offsetmediaan niet domineren."""
        visual_features = {
            "page_shape": "portrait", "page_zone": "upper",
            "page_furniture_region": "none", "white_band": "thin",
            "horizontal_rule": "none", "frame_edge": "no",
            "heading_style": "plain", "heading_side": "none",
            "repeated_furniture": "none", "inner_ink_density": "medium",
            "outer_ink_density": "low",
        }
        layout_features = {
            "vertical_zone": "upper", "fragment_height_band": "medium",
            "page_shape": "portrait", "top_whitespace_band": "normal",
            "bottom_whitespace_band": "normal",
        }
        records = []
        for exam, count, offset in (
            ("many-questions", 10, -10),
            ("independent-b", 1, -100),
            ("independent-c", 1, -100),
        ):
            records.append({
                "exam_id": exam,
                "stage": "fragment_boundaries:opgaven_stitched_pixels",
                "source_hash": f"pdf-{exam}",
                "accepted": {"examples": [{
                    "start_offset": offset,
                    "end_offset": offset * 2,
                    "layout_features": layout_features,
                    "start_layout_features": visual_features,
                    "end_layout_features": visual_features,
                } for _ in range(count)]},
            })

        profile = build_boundary_learning_profile(records)[
            "opgaven_stitched_pixels"
        ]

        # Een gewone mediaan over twaalf vragen zou door het eerste examen
        # worden gedomineerd. Met gelijke examengewichten tellen de drie
        # examengemiddelden/medianen als drie onafhankelijke waarnemingen.
        self.assertEqual(profile["examples"], 12)
        self.assertEqual(profile["independent_exams"], 3)
        self.assertEqual(profile["median_start_offset"], -100)
        self.assertEqual(profile["median_end_offset"], -200)
        self.assertEqual(
            profile["offset_weighting"], "median_of_exam_medians"
        )

        layout_profile = next(iter(profile["layout_profiles"].values()))
        self.assertEqual(layout_profile["median_start_offset"], -100)
        self.assertEqual(layout_profile["median_end_offset"], -200)

        for edge in ("top", "bottom"):
            active_profiles = [
                item for item in profile["visual_profiles"][edge].values()
                if item["active"]
            ]
            self.assertTrue(active_profiles)
            self.assertTrue(all(
                item["median_offset"] == (-100 if edge == "top" else -200)
                for item in active_profiles
            ))
            self.assertTrue(all(
                item["offset_weighting"] == "median_of_exam_medians"
                for item in active_profiles
            ))

    def test_boundary_profiles_learn_top_and_bottom_from_visual_features_separately(self):
        top_features = {
            "page_shape": "portrait", "page_zone": "upper",
            "page_furniture_region": "none", "white_band": "thin",
            "horizontal_rule": "none", "frame_edge": "no",
            "heading_style": "large_bold", "heading_side": "below",
            "repeated_furniture": "none", "inner_ink_density": "medium",
            "outer_ink_density": "low",
        }
        bottom_features = {
            "page_shape": "portrait", "page_zone": "middle",
            "page_furniture_region": "none", "white_band": "broad",
            "horizontal_rule": "wide", "frame_edge": "yes",
            "heading_style": "none", "heading_side": "none",
            "repeated_furniture": "none", "inner_ink_density": "low",
            "outer_ink_density": "low",
        }
        records = []
        for exam, start, end in (
            ("exam-a", -6, -30), ("exam-b", -8, -34),
            ("exam-c", -7, -32), ("exam-d", -5, -28),
            ("exam-e", -9, -35),
        ):
            records.append({
                "exam_id": exam,
                "stage": "fragment_boundaries:opgaven_stitched_pixels",
                "source_hash": f"pdf-{exam}",
                "accepted": {"examples": [{
                    "start_offset": start, "end_offset": end,
                    "start_layout_features": top_features,
                    "end_layout_features": bottom_features,
                }]},
            })

        profile = build_boundary_learning_profile(records)["opgaven_stitched_pixels"]
        self.assertTrue(profile["visual_profiles"]["top"])
        self.assertTrue(profile["visual_profiles"]["bottom"])
        top_key = next(iter(profile["visual_profiles"]["top"]))
        bottom_key = next(iter(profile["visual_profiles"]["bottom"]))
        self.assertTrue(profile["visual_profiles"]["top"][top_key]["active"])
        self.assertTrue(profile["visual_profiles"]["bottom"][bottom_key]["active"])
        self.assertEqual(profile["visual_profiles"]["top"][top_key]["median_offset"], -7)
        self.assertEqual(profile["visual_profiles"]["bottom"][bottom_key]["median_offset"], -32)

    def test_visual_boundary_learning_changes_only_a_confirmed_edge_family(self):
        top_features = {
            "page_shape": "portrait", "page_zone": "upper",
            "page_furniture_region": "none", "white_band": "thin",
            "horizontal_rule": "none", "frame_edge": "no",
            "heading_style": "large_bold", "heading_side": "below",
            "repeated_furniture": "none", "inner_ink_density": "medium",
            "outer_ink_density": "low",
        }
        bottom_features = {
            "page_shape": "portrait", "page_zone": "middle",
            "page_furniture_region": "none", "white_band": "broad",
            "horizontal_rule": "wide", "frame_edge": "yes",
            "heading_style": "none", "heading_side": "none",
            "repeated_furniture": "none", "inner_ink_density": "low",
            "outer_ink_density": "low",
        }
        records = []
        for exam, start, end in (
            ("exam-a", -8, -30), ("exam-b", -8, -30),
            ("exam-c", -8, -30), ("exam-d", -8, -30),
            ("exam-e", -8, -30),
        ):
            records.append({
                "exam_id": exam, "stage": "fragment_boundaries:opgaven_stitched_pixels",
                "source_hash": exam,
                "accepted": {"examples": [{
                    "start_offset": start, "end_offset": end,
                    "start_layout_features": top_features,
                    "end_layout_features": bottom_features,
                }]},
            })
        profile = build_boundary_learning_profile(records)["opgaven_stitched_pixels"]
        selections = [{
            "id": "q1", "type": "vraag", "top": 100, "bottom": 300,
            "question_numbers": [1],
            "start_layout_features": top_features,
            "end_layout_features": bottom_features,
        }]
        result = apply_stitched_boundary_learning(
            selections, profile,
            [[80, 90], [100, 100], [260, 270], [290, 300], [400, 410]],
            500,
        )
        self.assertTrue(result[0]["learning_adjusted"])
        self.assertEqual(result[0]["top"], 90)
        self.assertEqual(result[0]["bottom"], 260)
        self.assertEqual(result[0]["learning_boundary_sources"], {
            "top": "visual", "bottom": "visual"
        })

    def test_context_profile_learns_corrected_question_ranges(self):
        records = [
            {
                "exam_id": "exam-a", "stage": "fragment_review", "source_hash": "pdf-a",
                "summary": {"context_range_changes": [
                    {"suggested_from": 2, "suggested_to": 4, "accepted_from": 1, "accepted_to": 5}
                    for _ in range(2)
                ]},
            },
            {
                "exam_id": "exam-b", "stage": "fragment_review", "source_hash": "pdf-b",
                "summary": {"context_range_changes": [
                    {"suggested_from": 2, "suggested_to": 4, "accepted_from": 1, "accepted_to": 5}
                    for _ in range(2)
                ]},
            },
            {
                "exam_id": "exam-c", "stage": "fragment_review", "source_hash": "pdf-c",
                "summary": {"context_range_changes": [
                    {"suggested_from": 2, "suggested_to": 4, "accepted_from": 1, "accepted_to": 5}
                ]},
            },
        ]
        profile = build_context_learning_profile(records)
        self.assertTrue(profile["active"])
        self.assertEqual(profile["independent_exams"], 3)
        self.assertEqual(profile["median_start_shift"], -1)
        self.assertEqual(profile["median_end_shift"], 1)

    def test_learned_context_range_adjustment_is_clamped_and_visible(self):
        contexts = [{
            "id": "context-1", "from_question": 2, "to_question": 4,
            "reviewed": False,
        }]
        profile = {
            "active": True, "examples": 6,
            "median_start_shift": -1, "median_end_shift": 2,
        }
        adjusted = apply_context_range_learning(contexts, profile, {1, 2, 3, 4, 5})
        self.assertEqual(adjusted[0]["from_question"], 1)
        self.assertEqual(adjusted[0]["to_question"], 5)
        self.assertTrue(adjusted[0]["learning_adjusted"])
        self.assertEqual(adjusted[0]["learning_correction"]["examples"], 6)

    def test_learned_context_ranges_never_change_reviewed_contexts(self):
        contexts = [{
            "id": "context-1", "from_question": 2, "to_question": 4,
            "reviewed": True,
        }]
        profile = {
            "active": True, "examples": 8,
            "median_start_shift": -2, "median_end_shift": 3,
        }
        adjusted = apply_context_range_learning(contexts, profile, {1, 2, 3, 4, 5})
        self.assertEqual(adjusted[0]["from_question"], 2)
        self.assertEqual(adjusted[0]["to_question"], 4)

    def test_learned_boundary_offsets_create_proposals_for_each_question(self):
        starts = [
            {"question_number": 1, "page_index": 0, "pdf_bbox": [50, 100, 60, 112]},
            {"question_number": 2, "page_index": 0, "pdf_bbox": [50, 300, 60, 312]},
            {"question_number": 3, "page_index": 1, "pdf_bbox": [50, 80, 60, 92]},
        ]
        profile = {
            "active": True, "examples": 7,
            "median_start_offset": -4, "median_end_offset": 6,
        }
        overrides = learned_boundary_overrides(starts, [800, 800], profile)
        self.assertEqual(overrides[1]["start_y"], 96)
        self.assertEqual(overrides[1]["end_y"], 296)
        self.assertEqual(overrides[2]["start_y"], 296)
        self.assertEqual(overrides[2]["end_y"], 76)
        self.assertEqual(overrides[3]["start_y"], 76)
        self.assertEqual(overrides[3]["end_y"], 806)

    def test_boundary_learning_activates_from_five_examples_across_three_exams(self):
        records = [
            {"exam_id": "exam-a", "stage": "fragment_boundaries:opgaven", "source_hash": "a",
             "accepted": {"examples": [{"start_offset": -4, "end_offset": 6},
                                       {"start_offset": -2, "end_offset": 4}]}},
            {"exam_id": "exam-b", "stage": "fragment_boundaries:opgaven", "source_hash": "b",
             "accepted": {"examples": [{"start_offset": -3, "end_offset": 5},
                                       {"start_offset": -3, "end_offset": 5}]}},
            {"exam_id": "exam-c", "stage": "fragment_boundaries:opgaven", "source_hash": "c",
             "accepted": {"examples": [{"start_offset": -5, "end_offset": 7}]}},
        ]
        profile = build_boundary_learning_profile(records)["opgaven"]
        self.assertTrue(profile["active"])
        self.assertEqual(profile["independent_exams"], 3)
        self.assertEqual(profile["median_start_offset"], -3)
        self.assertEqual(profile["median_end_offset"], 5)

    def test_boundary_learning_is_inactive_below_three_examples(self):
        starts = [{"question_number": 1, "page_index": 0, "pdf_bbox": [50, 100, 60, 112]}]
        profile = {"active": False, "examples": 4, "median_start_offset": -4, "median_end_offset": 6}
        self.assertEqual(learned_boundary_overrides(starts, [800], profile), {})


    def test_fragment_layout_features_describe_relative_page_geometry(self):
        features = stitched_boundary_layout_features(
            {"top": 100, "bottom": 300},
            [{"top": 0, "bottom": 1000, "source_width": 600, "source_height": 1000}],
            [[90, 100], [280, 300]],
        )
        self.assertEqual(features["vertical_zone"], "upper")
        self.assertEqual(features["fragment_height_band"], "medium")
        self.assertEqual(features["page_shape"], "portrait")
        self.assertEqual(features["top_whitespace_band"], "broad")
        self.assertEqual(features["bottom_whitespace_band"], "broad")

    def test_boundary_profile_learns_separate_offsets_for_matching_layouts(self):
        features = {
            "vertical_zone": "upper",
            "fragment_height_band": "medium",
            "page_shape": "portrait",
            "top_whitespace_band": "normal",
            "bottom_whitespace_band": "normal",
        }
        records = [
            {"exam_id": "exam-a", "stage": "fragment_boundaries:opgaven_stitched_pixels",
             "source_hash": "a", "accepted": {"examples": [
                {"start_offset": -4, "end_offset": 8, "layout_features": features},
                {"start_offset": -2, "end_offset": 6, "layout_features": features}]}},
            {"exam_id": "exam-b", "stage": "fragment_boundaries:opgaven_stitched_pixels",
             "source_hash": "b", "accepted": {"examples": [
                {"start_offset": -3, "end_offset": 7, "layout_features": features},
                {"start_offset": -3, "end_offset": 7, "layout_features": features}]}},
            {"exam_id": "exam-c", "stage": "fragment_boundaries:opgaven_stitched_pixels",
             "source_hash": "c", "accepted": {"examples": [
                {"start_offset": -5, "end_offset": 9, "layout_features": features}]}},
        ]
        profile = build_boundary_learning_profile(records)["opgaven_stitched_pixels"]
        key = "vertical_zone=upper|fragment_height_band=medium|page_shape=portrait|top_whitespace_band=normal|bottom_whitespace_band=normal"
        self.assertTrue(profile["layout_profiles"][key]["active"])
        self.assertEqual(profile["layout_profiles"][key]["median_start_offset"], -3)
        self.assertEqual(profile["layout_profiles"][key]["median_end_offset"], 7)

    def test_stitched_boundary_learning_uses_matching_layout_profile(self):
        features = {
            "vertical_zone": "upper",
            "fragment_height_band": "medium",
            "page_shape": "portrait",
            "top_whitespace_band": "normal",
            "bottom_whitespace_band": "normal",
        }
        key = "vertical_zone=upper|fragment_height_band=medium|page_shape=portrait|top_whitespace_band=normal|bottom_whitespace_band=normal"
        selections = [{
            "id": "q1", "type": "vraag", "top": 200, "bottom": 400,
            "question_numbers": [1], "layout_features": features,
        }]
        profile = {
            "active": True, "examples": 3,
            "median_start_offset": 0, "median_end_offset": 0,
            "layout_profiles": {key: {
                "active": True, "examples": 3,
                "median_start_offset": -5, "median_end_offset": 10,
            }},
        }
        adjusted = apply_stitched_boundary_learning(
            selections, profile, [[180, 190], [390, 400], [410, 420], [700, 710]], 800
        )
        self.assertEqual(adjusted[0]["top"], 190)
        self.assertEqual(adjusted[0]["bottom"], 410)
        self.assertEqual(adjusted[0]["learning_offsets_pixels"]["start"], -5)
        self.assertEqual(adjusted[0]["learning_offsets_pixels"]["end"], 10)

    def test_unconfirmed_modern_layout_does_not_use_global_pixel_offsets(self):
        """Een globale mediaan mag geen moderne, onbekende bladspiegel verschuiven."""
        features = {
            "vertical_zone": "upper",
            "fragment_height_band": "short",
            "page_shape": "portrait",
            "top_whitespace_band": "broad",
            "bottom_whitespace_band": "broad",
        }
        selections = [{
            "id": "q1", "type": "vraag", "top": 200, "bottom": 400,
            "question_numbers": [1], "layout_features": features,
        }]
        # Het algemene profiel is actief, maar deze layoutfamilie is niet
        # bevestigd. De grote globale offsets mogen dus niet worden gebruikt.
        profile = {
            "active": True, "examples": 210,
            "median_start_offset": -38, "median_end_offset": -142.5,
            "layout_profiles": {},
        }
        original = [dict(item) for item in selections]
        adjusted = apply_stitched_boundary_learning(
            selections, profile, [[160, 170], [190, 210], [250, 260], [390, 410]], 800
        )
        self.assertEqual(adjusted[0]["top"], original[0]["top"])
        self.assertEqual(adjusted[0]["bottom"], original[0]["bottom"])
        self.assertNotIn("learning_adjusted", adjusted[0])

    def test_feedback_is_append_only_and_can_be_reloaded(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder))
            store.create_exam("exam-1", "Testexamen", [])
            examples = [{"accepted": True, "features": {"form": "manual"}}]
            store.record_detection_examples("exam-1", "question_starts:opgaven", "hash", examples)
            store.record_detection_examples("exam-1", "question_starts:opgaven", "hash", examples)
            records = store.list_fragment_feedback("question_starts:opgaven")
            self.assertEqual(len(records), 2)
            self.assertEqual(records[0]["accepted"]["examples"], examples)
            self.assertEqual(records[0]["exam_id"], "exam-1")
            self.assertIsNotNone(records[0]["feedback_id"])
            self.assertIsNotNone(records[0]["created_at"])
            # De append-only historie blijft bestaan, maar het leerprofiel
            # gebruikt slechts de meest recente momentopname per examen/stap/PDF.
            self.assertEqual(len(latest_feedback_snapshots(records)), 1)
            self.assertEqual(store.fragment_feedback_count("question_starts:opgaven"), 2)


    def test_modern_stitched_review_pixel_offsets_activate_profile(self):
        records = [
            {"exam_id": "exam-a", "stage": "fragment_boundaries:opgaven_stitched_pixels",
             "source_hash": "a", "accepted": {"examples": [
                {"question_number": 1, "start_offset": -4, "end_offset": 8},
                {"question_number": 2, "start_offset": -2, "end_offset": 6}]}},
            {"exam_id": "exam-b", "stage": "fragment_boundaries:opgaven_stitched_pixels",
             "source_hash": "b", "accepted": {"examples": [
                {"question_number": 3, "start_offset": -3, "end_offset": 7}]}},
            {"exam_id": "exam-c", "stage": "fragment_boundaries:opgaven_stitched_pixels",
             "source_hash": "c", "accepted": {"examples": [
                {"question_number": 4, "start_offset": -5, "end_offset": 9},
                {"question_number": 5, "start_offset": -1, "end_offset": 5}]}},
        ]
        profile = build_boundary_learning_profile(records)["opgaven_stitched_pixels"]
        self.assertTrue(profile["active"])
        self.assertEqual(profile["median_start_offset"], -3)
        self.assertEqual(profile["median_end_offset"], 7)

    def test_stitched_learning_snaps_to_white_rows_and_prevents_overlap(self):
        selections = [
            {"id": "q1", "type": "vraag", "top": 100, "bottom": 300,
             "question_numbers": [1]},
            {"id": "q2", "type": "vraag", "top": 300, "bottom": 520,
             "question_numbers": [2]},
            {"id": "ctx", "type": "context", "top": 80, "bottom": 98,
             "question_numbers": [1]},
        ]
        profile = {
            "active": True, "examples": 6,
            "median_start_offset": -5, "median_end_offset": 10,
        }
        white_rows = [[90, 100], [290, 300], [510, 520], [600, 610]]
        adjusted = apply_stitched_boundary_learning(
            selections, profile, white_rows, 700
        )
        questions = [item for item in adjusted if item["type"] == "vraag"]
        self.assertEqual(questions[0]["top"], 100)
        self.assertEqual(questions[0]["bottom"], 290)
        self.assertLessEqual(questions[0]["bottom"], questions[1]["top"])
        self.assertEqual(questions[1]["top"], 300)
        self.assertEqual(questions[1]["bottom"], 510)
        self.assertTrue(all(
            item["top"] in {90, 100, 290, 300, 510, 520, 600, 610}
            and item["bottom"] in {90, 100, 290, 300, 510, 520, 600, 610}
            for item in questions
        ))

    def test_stitched_learning_is_inactive_without_enough_examples(self):
        selections = [{"id": "q1", "type": "vraag", "top": 100, "bottom": 300,
                       "question_numbers": [1]}]
        profile = {"active": False, "examples": 2,
                   "median_start_offset": -20, "median_end_offset": 20}
        adjusted = apply_stitched_boundary_learning(
            selections, profile, [[90, 100], [290, 300]], 400
        )
        self.assertEqual(adjusted[0]["top"], 100)
        self.assertEqual(adjusted[0]["bottom"], 300)


    def test_stitched_learning_cannot_move_a_question_across_previous_fragment(self):
        """Een grote geleerde offset mag nooit twee vraagfragmenten laten overlappen."""
        selections = [
            {"id": "q1", "type": "vraag", "top": 100, "bottom": 300,
             "question_numbers": [1]},
            {"id": "q2", "type": "vraag", "top": 400, "bottom": 600,
             "question_numbers": [2]},
            {"id": "ctx", "type": "context", "top": 310, "bottom": 390,
             "question_numbers": [2]},
        ]
        profile = {
            "active": True, "examples": 12,
            # Deze correctie zou de tweede vraag zonder een ondergrens
            # terugschuiven tot vóór de eerste vraag.
            "median_start_offset": -250,
            "median_end_offset": 0,
        }
        white_rows = [
            [90, 100], [290, 300], [390, 400],
            [590, 600], [690, 700],
        ]
        adjusted = apply_stitched_boundary_learning(
            selections, profile, white_rows, 800
        )
        questions = sorted(
            [item for item in adjusted if item["type"] == "vraag"],
            key=lambda item: item["top"],
        )
        self.assertEqual(len(questions), 2)
        self.assertLessEqual(questions[0]["bottom"], questions[1]["top"])
        self.assertGreaterEqual(questions[1]["top"], 300)
        self.assertEqual(
            next(item for item in adjusted if item["id"] == "ctx"),
            selections[2],
        )


    def test_context_range_feedback_is_content_free_and_uses_relative_shifts(self):
        feedback = build_context_range_feedback(
            [{"id": "candidate-1", "from_question": 4, "to_question": 7,
              "title": "Private context title", "text": "PRIVATE CONTEXT TEXT"}],
            [{"id": "candidate-1", "from_question": 3, "to_question": 8,
              "title": "Teacher title", "reviewed": True}],
        )
        self.assertEqual(
            feedback["summary"]["context_range_changes"],
            [{"start_shift": -1, "end_shift": 1}],
        )
        self.assertEqual(
            feedback["automatic"]["contexts"],
            [{"suggested_range_size": 4}],
        )
        self.assertEqual(
            feedback["accepted"]["contexts"],
            [{"accepted_range_size": 6}],
        )
        self.assertNotIn("Private context title", str(feedback))
        self.assertNotIn("PRIVATE CONTEXT TEXT", str(feedback))
        self.assertNotIn("Teacher title", str(feedback))
        self.assertNotIn("candidate-1", str(feedback))

    def test_context_profile_uses_relative_feedback_from_independent_sources(self):
        records = []
        shifts = [(-1, 1), (-1, 0), (0, 1), (-2, 1), (-1, 1)]
        for index, (start_shift, end_shift) in enumerate(shifts):
            records.append({
                "exam_id": f"exam-{index % 3}",
                "source_hash": f"source-{index}",
                "stage": "fragment_review",
                "automatic": {"contexts": [{"suggested_range_size": 4}]},
                "accepted": {"contexts": [{"accepted_range_size": 5}]},
                "summary": {
                    "context_range_changes": [{
                        "start_shift": start_shift,
                        "end_shift": end_shift,
                    }]
                },
            })
        profile = build_context_learning_profile(records)
        self.assertEqual(profile["examples"], 5)
        self.assertEqual(profile["independent_exams"], 3)
        self.assertTrue(profile["active"])
        self.assertEqual(profile["median_start_shift"], -1)
        self.assertEqual(profile["median_end_shift"], 1)

    def test_context_range_feedback_skips_missing_or_mismatched_candidates(self):
        self.assertIsNone(build_context_range_feedback([], []))
        self.assertIsNone(build_context_range_feedback(
            [{"id": "candidate-1", "from_question": 1, "to_question": 2}],
            [{"id": "candidate-2", "from_question": 1, "to_question": 2}],
        ))

    def test_modern_context_pixel_offsets_have_separate_learning_profile(self):
        records = [
            {"exam_id": "exam-a", "stage": "fragment_boundaries:opgaven_stitched_context_pixels",
             "source_hash": "a", "accepted": {"examples": [
                {"question_numbers": [1, 2], "start_offset": 4, "end_offset": -6}]}},
            {"exam_id": "exam-b", "stage": "fragment_boundaries:opgaven_stitched_context_pixels",
             "source_hash": "b", "accepted": {"examples": [
                {"question_numbers": [3], "start_offset": 2, "end_offset": -8}]}},
            {"exam_id": "exam-c", "stage": "fragment_boundaries:opgaven_stitched_context_pixels",
             "source_hash": "c", "accepted": {"examples": [
                {"question_numbers": [4, 5], "start_offset": 3, "end_offset": -7},
                {"question_numbers": [6], "start_offset": 5, "end_offset": -9},
                {"question_numbers": [7], "start_offset": 1, "end_offset": -5},
            ]}},
        ]
        profile = build_boundary_learning_profile(records)[
            "opgaven_stitched_context_pixels"
        ]
        self.assertTrue(profile["active"])
        self.assertEqual(profile["median_start_offset"], 3)
        self.assertEqual(profile["median_end_offset"], -7)

    def test_stitched_context_learning_stays_between_linked_question_fragments(self):
        contexts = [{
            "id": "ctx-2", "type": "context", "top": 310, "bottom": 390,
            "question_numbers": [2],
        }]
        questions = [
            {"id": "q1", "type": "vraag", "top": 100, "bottom": 300,
             "question_numbers": [1]},
            {"id": "q2", "type": "vraag", "top": 400, "bottom": 600,
             "question_numbers": [2]},
        ]
        profile = {
            "active": True, "examples": 8,
            "median_start_offset": 20, "median_end_offset": -20,
        }
        white_rows = [
            [90, 100], [290, 300], [300, 310], [380, 390],
            [390, 400], [590, 600], [690, 700],
        ]
        adjusted = apply_stitched_context_learning(
            contexts, profile, white_rows, 800, questions
        )
        self.assertEqual(len(adjusted), 1)
        self.assertGreaterEqual(adjusted[0]["top"], questions[0]["bottom"])
        self.assertLessEqual(adjusted[0]["bottom"], questions[1]["top"])
        self.assertGreaterEqual(adjusted[0]["bottom"] - adjusted[0]["top"], 12)
        self.assertTrue(adjusted[0]["learning_adjusted"])

    def test_unconfirmed_modern_context_layout_does_not_use_global_offsets(self):
        features = {
            "vertical_zone": "middle",
            "fragment_height_band": "medium",
            "page_shape": "portrait",
            "top_whitespace_band": "broad",
            "bottom_whitespace_band": "broad",
        }
        context = {
            "id": "ctx", "type": "context", "top": 310, "bottom": 390,
            "question_numbers": [2], "layout_features": features,
        }
        questions = [
            {"id": "q1", "type": "vraag", "top": 100, "bottom": 300,
             "question_numbers": [1]},
            {"id": "q2", "type": "vraag", "top": 400, "bottom": 600,
             "question_numbers": [2]},
        ]
        # Het algemene profiel is actief, maar de contextlayout is nog niet
        # onafhankelijk bevestigd. De context moet daarom exact gelijk blijven.
        profile = {
            "active": True, "examples": 35,
            "median_start_offset": 0, "median_end_offset": -49,
            "layout_profiles": {},
        }
        result = apply_stitched_context_learning(
            [context], profile, [[290, 300], [300, 310], [380, 390], [390, 400]],
            800, questions
        )
        self.assertEqual(result[0], context)

    def test_stitched_context_learning_leaves_context_unchanged_without_profile(self):
        context = {
            "id": "ctx", "type": "context", "top": 310, "bottom": 390,
            "question_numbers": [2],
        }
        questions = [
            {"id": "q1", "type": "vraag", "top": 100, "bottom": 300,
             "question_numbers": [1]},
            {"id": "q2", "type": "vraag", "top": 400, "bottom": 600,
             "question_numbers": [2]},
        ]
        result = apply_stitched_context_learning(
            [context], {"active": False}, [[290, 300], [390, 400]],
            800, questions
        )
        self.assertEqual(result[0], context)


    def test_stitched_boundary_feedback_uses_automatic_layout_and_content_free_fields(self):
        pages = [{
            "top": 0, "bottom": 1000,
            "source_width": 600, "source_height": 1000,
        }]
        white_rows = [[90, 100], [280, 300], [300, 310]]
        automatic = [{
            "id": "proposal-q1", "type": "vraag", "top": 100, "bottom": 300,
            "question_numbers": [1],
        }]
        accepted = [{
            "id": "accepted-q1", "type": "vraag", "top": 110, "bottom": 280,
            "question_numbers": [1], "label": "Niet als leerinhoud bewaren",
            "layout_features": {"vertical_zone": "wrong"},
        }]

        feedback = build_stitched_boundary_feedback(
            automatic, accepted, pages, white_rows
        )

        self.assertIsNotNone(feedback)
        example = feedback["accepted"]["examples"][0]
        self.assertEqual(example["question_number"], 1)
        self.assertEqual(example["start_offset"], 10)
        self.assertEqual(example["end_offset"], -20)
        self.assertEqual(
            example["layout_features"],
            feedback["automatic"]["examples"][0]["layout_features"],
        )
        self.assertEqual(example["layout_features"]["vertical_zone"], "upper")
        self.assertNotIn("label", str(feedback))
        self.assertNotIn("image_data", str(feedback))
        self.assertNotIn("image_base64", str(feedback))
        self.assertEqual(feedback["summary"]["reviewed_boundary_count"], 1)

    def test_stitched_boundary_feedback_skips_unmatched_or_unclassified_selections(self):
        feedback = build_stitched_boundary_feedback(
            [{
                "type": "vraag", "top": 100, "bottom": 300,
                "question_numbers": [1],
            }],
            [{
                "type": "vraag", "top": 110, "bottom": 280,
                "question_numbers": [2],
            }],
            [], [],
        )
        self.assertIsNone(feedback)


    def test_manual_only_boundary_feedback_contains_final_visual_features_without_offsets(self):
        selection = {
            "id": "q1",
            "type": "vraag",
            "top": 100,
            "bottom": 300,
            "question_numbers": [1],
            "label": "Deze tekst mag niet in leerdata",
        }
        pages = [{
            "page_number": 1,
            "top": 0,
            "bottom": 400,
            "source_width": 600,
            "source_height": 400,
        }]
        feedback = build_manual_boundary_reference_feedback(
            [selection], pages, [[90, 100], [290, 300]]
        )

        self.assertIsNotNone(feedback)
        self.assertFalse(feedback["automatic"]["baseline_available"])
        self.assertTrue(feedback["summary"]["manual_only"])
        example = feedback["accepted"]["examples"][0]
        self.assertTrue(example["layout_features"])
        self.assertNotIn("start_offset", example)
        self.assertNotIn("end_offset", example)
        self.assertNotIn("question_number", example)
        self.assertNotIn("top", example)
        self.assertNotIn("bottom", example)
        self.assertNotIn("Deze tekst mag niet", str(feedback))

    def test_manual_only_visual_reference_profile_requires_independent_exams(self):
        top_features = {
            "page_shape": "portrait", "page_zone": "upper",
            "page_furniture_region": "none", "white_band": "thin",
            "horizontal_rule": "none", "frame_edge": "no",
            "heading_style": "large_bold", "heading_side": "below",
            "repeated_furniture": "none", "inner_ink_density": "medium",
            "outer_ink_density": "low",
        }
        bottom_features = {
            "page_shape": "portrait", "page_zone": "middle",
            "page_furniture_region": "none", "white_band": "broad",
            "horizontal_rule": "wide", "frame_edge": "yes",
            "heading_style": "none", "heading_side": "none",
            "repeated_furniture": "footer", "inner_ink_density": "low",
            "outer_ink_density": "low",
        }
        records = []
        for index in range(5):
            records.append({
                "feedback_id": index + 1,
                "exam_id": f"exam-{index}",
                "stage": "fragment_boundaries:opgaven_stitched_pixels",
                "source_hash": f"stitched-image-{index}",
                "automatic": {"baseline_available": False},
                "accepted": {"examples": [{
                    "layout_features": {"vertical_zone": "upper"},
                    "accepted_start_layout_features": top_features,
                    "accepted_end_layout_features": bottom_features,
                }]},
                "summary": {"manual_only": True},
            })

        boundary_profile = build_boundary_learning_profile(records)[
            "opgaven_stitched_pixels"
        ]
        # Vijf handmatige referenties bewijzen een visuele bladspiegelfamilie,
        # maar leveren nul automatische offsetmetingen op.
        self.assertEqual(boundary_profile["examples"], 0)
        self.assertEqual(boundary_profile["independent_exams"], 0)
        self.assertFalse(boundary_profile["active"])
        profile = boundary_profile["manual_reference_profiles"]
        self.assertTrue(profile["top"])
        self.assertTrue(profile["bottom"])
        self.assertTrue(all(item["active"] for item in profile["top"].values()))
        self.assertTrue(all(item["active"] for item in profile["bottom"].values()))

        # Een offsetgenerator mag op uitsluitend deze handmatige referenties
        # geen nuloffset toepassen en geen actieve leerwijziging claimen.
        geometry = {
            "vertical_zone": "upper", "fragment_height_band": "medium",
            "page_shape": "portrait", "top_whitespace_band": "normal",
            "bottom_whitespace_band": "normal",
        }
        original = {
            "id": "q1", "type": "vraag", "top": 100, "bottom": 300,
            "question_numbers": [1], "layout_features": geometry,
        }
        unchanged = apply_stitched_boundary_learning(
            [original], boundary_profile, [[90, 100], [290, 300]], 400
        )
        self.assertEqual(unchanged[0]["top"], 100)
        self.assertEqual(unchanged[0]["bottom"], 300)
        self.assertFalse(unchanged[0].get("learning_adjusted", False))

    def test_manual_visual_reference_moves_only_to_matching_white_row_on_same_page(self):
        top_features = {
            "page_shape": "portrait", "page_zone": "upper",
            "page_furniture_region": "none", "white_band": "thin",
            "horizontal_rule": "none", "frame_edge": "no",
            "heading_style": "large_bold", "heading_side": "below",
            "repeated_furniture": "none", "inner_ink_density": "medium",
            "outer_ink_density": "low",
        }
        bottom_features = {
            "page_shape": "portrait", "page_zone": "middle",
            "page_furniture_region": "none", "white_band": "broad",
            "horizontal_rule": "wide", "frame_edge": "yes",
            "heading_style": "none", "heading_side": "none",
            "repeated_furniture": "footer", "inner_ink_density": "low",
            "outer_ink_density": "low",
        }
        records = []
        for index in range(5):
            records.append({
                "feedback_id": index + 1, "exam_id": f"exam-{index}",
                "stage": "fragment_boundaries:opgaven_stitched_pixels",
                "source_hash": f"stitch-{index}",
                "automatic": {"baseline_available": False},
                "accepted": {"examples": [{
                    "accepted_start_layout_features": top_features,
                    "accepted_end_layout_features": bottom_features,
                }]},
            })
        profile = build_boundary_learning_profile(records)["opgaven_stitched_pixels"]

        def lookup(y, edge):
            if edge == "top" and y == 120:
                return top_features
            if edge == "bottom" and y == 280:
                return bottom_features
            return {
                "page_shape": "landscape", "page_zone": "lower",
                "page_furniture_region": "none", "white_band": "normal",
                "horizontal_rule": "none", "frame_edge": "no",
                "heading_style": "plain", "heading_side": "none",
                "repeated_furniture": "none", "inner_ink_density": "high",
                "outer_ink_density": "high",
            }

        selections = [{
            "id": "q1", "type": "vraag", "top": 100, "bottom": 300,
            "question_numbers": [1],
        }]
        result = apply_stitched_manual_reference_learning(
            selections,
            {"vraag": profile},
            [[90, 100], [110, 120], [280, 290], [290, 300]],
            400,
            lookup,
            [{"page_number": 1, "top": 0, "bottom": 400}],
        )
        self.assertEqual(result[0]["top"], 120)
        self.assertEqual(result[0]["bottom"], 280)
        self.assertTrue(result[0]["manual_reference_adjusted"])

    def test_manual_visual_reference_prefers_materially_stronger_similar_row(self):
        base = {
            "page_shape": "portrait", "page_zone": "middle",
            "page_furniture_region": "none", "white_band": "broad",
            "horizontal_rule": "none", "rule_distance": "far",
            "frame_edge": "no", "frame_position": "none", "frame_span": "none",
            "heading_style": "bold", "heading_side": "below",
            "heading_distance": "near", "inner_text_distance": "near",
            "outer_text_distance": "far", "structural_text_side": "inner",
            "repeated_furniture": "none", "inner_ink_density": "medium",
            "outer_ink_density": "low", "inner_ink_density_wide": "medium",
            "outer_ink_density_wide": "low",
            "page_frame_pattern": "none", "page_rule_pattern": "none",
            "page_heading_pattern": "upper", "page_text_density": "medium",
            "page_whitespace_rhythm": "regular",
        }
        references = []
        heading_distances = ["far", "mid", "near", "touching", "none"]
        exam_ids = ["exam-a", "exam-b", "exam-c", "exam-a", "exam-b"]
        for index, (distance, exam_id) in enumerate(zip(heading_distances, exam_ids)):
            features = {**base, "heading_distance": distance}
            references.append({"features": features, "exam_id": exam_id})

        # Geen exacte of kernfamilie is actief: de voorbeelden ondersteunen
        # uitsluitend een vergelijkbare structurele familie.
        profile = {
            # Een bestaande, niet-actieve familie activeert de referentiecontrole
            # zonder een onjuiste exact/core-match te forceren.
            "manual_reference_profiles": {
                "top": {"not-active": {"active": False}},
                "bottom": {},
            },
            "manual_reference_cases": {"top": references, "bottom": []},
        }
        current_features = {
            **base, "white_band": "normal", "frame_edge": "yes",
            "heading_style": "none",
        }
        candidate_features = dict(base)

        def lookup(y, edge):
            if edge == "top" and y == 100:
                return current_features
            if edge == "top" and y == 120:
                return candidate_features
            return {}

        result = apply_stitched_manual_reference_learning(
            [{
                "id": "q1", "type": "vraag", "top": 100, "bottom": 300,
                "question_numbers": [1],
            }],
            {"vraag": profile},
            [[90, 100], [110, 120]],
            400,
            lookup,
            [{"page_number": 1, "top": 0, "bottom": 400}],
        )

        # Beide randen lijken voldoende op de referenties, maar de tweede
        # witte regel past aantoonbaar beter. Alleen die lokale verbetering
        # mag worden toegepast.
        self.assertEqual(result[0]["top"], 120)
        self.assertEqual(result[0]["bottom"], 300)
        self.assertTrue(result[0]["manual_reference_adjusted"])
        self.assertEqual(result[0]["manual_reference_support"]["top"], 1)


    def test_manual_visual_reference_does_not_cross_page_when_anchor_missing(self):
        top_features = {
            "page_shape": "portrait", "page_zone": "upper",
            "page_furniture_region": "none", "white_band": "thin",
            "horizontal_rule": "none", "frame_edge": "no",
            "heading_style": "large_bold", "heading_side": "below",
            "repeated_furniture": "none", "inner_ink_density": "medium",
            "outer_ink_density": "low",
        }
        records = [{
            "feedback_id": index + 1, "exam_id": f"exam-{index}",
            "stage": "fragment_boundaries:opgaven_stitched_pixels",
            "source_hash": f"stitch-{index}",
            "automatic": {"baseline_available": False},
            "accepted": {"examples": [{
                "accepted_start_layout_features": top_features,
                "accepted_end_layout_features": top_features,
            }]},
        } for index in range(5)]
        profile = build_boundary_learning_profile(records)["opgaven_stitched_pixels"]
        result = apply_stitched_manual_reference_learning(
            [{
                "id": "q1", "type": "vraag", "top": 100, "bottom": 300,
                "question_numbers": [1],
            }],
            {"vraag": profile},
            [[90, 100], [110, 120], [280, 290], [290, 300]],
            400,
            lambda _y, _edge: top_features,
            [],
        )
        self.assertEqual(result[0]["top"], 100)
        self.assertEqual(result[0]["bottom"], 300)
        self.assertFalse(result[0].get("manual_reference_adjusted"))


class LearningDiagnosticsTests(unittest.TestCase):
    def test_changed_paths_identifies_only_structural_fields(self):
        automatic = {"type": "context", "bounds": {"top": 10, "bottom": 50}, "items": [1, 2]}
        accepted = {"type": "vraag", "bounds": {"top": 10, "bottom": 60}, "items": [1, 3]}
        self.assertEqual(changed_paths(automatic, accepted), ["bounds.bottom", "items", "type"])

    def test_missing_keys_are_reported(self):
        self.assertEqual(changed_paths({"a": 1}, {"a": 1, "b": 2}), ["b"])

    def test_summary_groups_records_and_orders_paths_by_frequency(self):
        records = [
            {"stage": "fragment", "automatic": {"a": 1, "b": 2}, "accepted": {"a": 2, "b": 2}},
            {"stage": "fragment", "automatic": {"a": 1, "b": 1}, "accepted": {"a": 2, "b": 3}},
            {"stage": "question", "automatic": {}, "accepted": {}},
        ]
        result = summarize_records(records)
        fragment = result["stages"]["fragment"]
        self.assertEqual(fragment["records"], 2)
        self.assertEqual(fragment["records_with_changes"], 2)
        self.assertEqual(fragment["changed_paths"], {"a": 2, "b": 1})
        self.assertEqual(result["records_analyzed"], 3)
        self.assertTrue(result["policy"]["no_detector_changes"])

    def test_list_content_is_not_recursively_inspected(self):
        self.assertEqual(changed_paths([{"text": "sensitive"}], [{"text": "different"}]), ["value"])



class LayoutLearningTests(unittest.TestCase):
    def test_layout_groups_are_stable_and_content_free(self):
        features = {"vertical_zone": "upper", "fragment_height_band": "medium",
                    "page_shape": "portrait", "top_whitespace_band": "normal",
                    "bottom_whitespace_band": "thin"}
        result = group_layout_examples([
            {"exam_id": "exam-a", "layout_features": features},
            {"exam_id": "exam-a", "layout_features": features},
            {"exam_id": "exam-b", "layout_features": features},
            {"exam_id": "exam-c", "layout_features": {"page_shape": "landscape"}},
            {"layout_features": features},
        ])
        self.assertEqual(result["families"][0]["exam_count"], 2)
        self.assertEqual(result["families"][0]["example_count"], 3)
        self.assertEqual(result["skipped_examples"], 2)
        self.assertNotIn("text", result["families"][0])

    def test_exam_partition_validator_rejects_duplicate_identity(self):
        result = validate_exam_partitions([
            {"exam_id": "exam-a", "partition": "train"},
            {"exam_id": "exam-b", "partition": "test"},
            {"exam_id": "exam-a", "partition": "validation"},
        ])
        self.assertFalse(result["valid"])
        self.assertIn("duplicate_exam:exam-a", result["errors"])

    def test_exam_partition_validator_rejects_missing_or_invalid_partition(self):
        result = validate_exam_partitions([
            {"exam_id": "exam-a", "partition": "train"},
            {"exam_id": "exam-b", "partition": "holdout"},
            {"partition": "test"},
        ])
        self.assertFalse(result["valid"])
        self.assertIn("invalid_partition:exam-b", result["errors"])
        self.assertIn("missing_exam_id", result["errors"])

    def test_layout_family_signature_is_stable_when_feature_order_changes(self):
        first = {"vertical_zone": "upper", "fragment_height_band": "medium",
                 "page_shape": "portrait", "top_whitespace_band": "normal",
                 "bottom_whitespace_band": "thin"}
        second = dict(reversed(list(first.items())))
        grouped = group_layout_examples([
            {"exam_id": "exam-a", "layout_features": first},
            {"exam_id": "exam-b", "layout_features": second},
        ])
        self.assertEqual(len(grouped["families"]), 1)
        self.assertEqual(grouped["families"][0]["exam_count"], 2)

    def test_exam_partition_validator_accepts_unique_exam_ids(self):
        result = validate_exam_partitions([
            {"exam_id": "exam-a", "partition": "train"},
            {"exam_id": "exam-b", "partition": "validation"},
            {"exam_id": "exam-c", "partition": "test"},
        ])
        self.assertTrue(result["valid"])
        self.assertEqual(result["partition_counts"]["test"], 1)


class IndependentEvidenceTests(unittest.TestCase):
    def test_independent_exam_coverage_counts_exams_not_feedback_rows(self):
        report = independent_exam_summary([
            {"exam_id": "exam-a", "stage": "boundary", "accepted": {"examples": [{"x": 1}, {"x": 2}]}},
            {"exam_id": "exam-a", "stage": "boundary", "accepted": {"examples": [{"x": 3}]}},
            {"exam_id": "exam-b", "stage": "boundary", "accepted": {"examples": [{"x": 4}]}},
            {"stage": "boundary", "accepted": {"examples": [{"x": 5}]}}
        ])
        result = report["stages"]["boundary"]
        self.assertEqual(result["feedback_records"], 4)
        self.assertEqual(result["latest_review_records"], 3)
        self.assertEqual(result["historical_observations"], 5)
        self.assertEqual(result["observations"], 3)
        self.assertEqual(result["independent_exams"], 2)
        self.assertEqual(report["records_without_exam_id"], 1)
        self.assertTrue(report["policy"]["teacher_review_required"])

    def test_question_analysis_feedback_is_counted_and_compared_per_field(self):
        records = [{
            "exam_id": "exam-a",
            "stage": "question_analysis:opgaven",
            "automatic": {"questions": {
                "1": {"question_type": "open", "max_points": 2, "options": []},
            }},
            "accepted": {"questions": {
                "1": {"question_type": "meerkeuze", "max_points": 2, "options": []},
            }},
        }]
        summary = summarize_records(records)
        self.assertEqual(
            summary["stages"]["question_analysis:opgaven"]["changed_paths"],
            {"questions.*.question_type": 1},
        )
        coverage = independent_exam_summary(records)
        self.assertEqual(
            coverage["stages"]["question_analysis:opgaven"]["observations"], 1
        )
        self.assertEqual(
            coverage["stages"]["question_analysis:opgaven"]["independent_exams"], 1
        )

    def test_diagnostics_use_latest_review_not_repeated_autosaves(self):
        records = [
            {"feedback_id": 1, "exam_id": "exam-a", "stage": "question_analysis:opgaven",
             "source_hash": "pdf-a",
             "automatic": {"questions": {"1": {"question_type": "open", "max_points": 2, "options": []}}},
             "accepted": {"questions": {"1": {"question_type": "open", "max_points": 2, "options": []}}}},
            {"feedback_id": 2, "exam_id": "exam-a", "stage": "question_analysis:opgaven",
             "source_hash": "pdf-a",
             "automatic": {"questions": {"1": {"question_type": "open", "max_points": 2, "options": []}}},
             "accepted": {"questions": {"1": {"question_type": "meerkeuze", "max_points": 2, "options": []}}}},
            {"feedback_id": 3, "exam_id": "exam-a", "stage": "question_analysis:opgaven",
             "source_hash": "pdf-a",
             "automatic": {"questions": {"1": {"question_type": "open", "max_points": 2, "options": []}}},
             "accepted": {"questions": {"1": {"question_type": "meerkeuze", "max_points": 2, "options": []}}}},
            {"feedback_id": 4, "exam_id": "exam-b", "stage": "question_analysis:opgaven",
             "source_hash": "pdf-b",
             "automatic": {"questions": {"2": {"question_type": "open", "max_points": 1, "options": []}}},
             "accepted": {"questions": {"2": {"question_type": "open", "max_points": 1, "options": []}}}},
        ]
        summary = summarize_records(records)
        stage = summary["stages"]["question_analysis:opgaven"]
        self.assertEqual(summary["records_analyzed"], 4)
        self.assertEqual(summary["latest_reviews_analyzed"], 2)
        self.assertEqual(stage["historical_records"], 4)
        self.assertEqual(stage["records"], 2)
        self.assertEqual(stage["records_with_changes"], 1)
        self.assertEqual(stage["changed_paths"], {
            "questions.*.question_type": 1
        })

        coverage = independent_exam_summary(records)["stages"]["question_analysis:opgaven"]
        self.assertEqual(coverage["feedback_records"], 4)
        self.assertEqual(coverage["latest_review_records"], 2)
        self.assertEqual(coverage["observations"], 2)
        self.assertEqual(coverage["independent_exams"], 2)

    def test_independent_exam_summary_handles_empty_feedback(self):
        result = independent_exam_summary([])
        self.assertEqual(result["stages"], {})
        self.assertEqual(result["records_without_exam_id"], 0)



class RegressionCaseInventoryTests(unittest.TestCase):
    def test_cases_are_stable_grouped_and_exam_ids_are_not_exported(self):
        records = [
            {
                "exam_id": "private-exam-a",
                "stage": "question_starts:opgaven",
                "accepted": {"examples": [{
                    "accepted": True,
                    "features": {
                        "form": "standalone_number",
                        "x_band": "left",
                        "question_text": "VERBODEN BRONTEKST",
                        "page_index": 12,
                    },
                }]},
            },
            {
                "exam_id": "private-exam-b",
                "stage": "question_starts:opgaven",
                "accepted": {"examples": [{
                    "accepted": True,
                    "features": {
                        "x_band": "left",
                        "form": "standalone_number",
                    },
                }]},
            },
        ]
        first = build_regression_case_inventory(records)
        second = build_regression_case_inventory(list(reversed(records)))
        self.assertEqual(first["cases"], second["cases"])
        self.assertEqual(first["case_count"], 1)
        case = first["cases"][0]
        self.assertEqual(case["observation_count"], 2)
        self.assertEqual(case["independent_exam_count"], 2)
        self.assertNotIn("exam_ids", case)
        self.assertNotIn("question_text", case["features"])
        self.assertNotIn("page_index", case["features"])
        self.assertNotIn("VERBODEN BRONTEKST", str(first))

    def test_answer_analysis_and_metadata_feedback_become_content_free_cases(self):
        records = [
            {
                "exam_id": "private-exam-answer",
                "stage": "answer_analysis:correctievoorschrift",
                "automatic": {"questions": {
                    "7": {
                        "answer_kind": "open", "confidence": "laag",
                        "cv_max_points": 2, "opgaven_max_points": 2,
                        "points_match": True, "expected_question_type": "open",
                    },
                }},
                "accepted": {"questions": {
                    "7": {
                        "answer_kind": "handmatig", "cv_max_points": 2,
                        "opgaven_max_points": 2, "points_match": True,
                        "answer_text_changed": True, "reviewed": True,
                    },
                }},
            },
            {
                "exam_id": "private-exam-metadata",
                "stage": "metadata",
                "automatic": {
                    "subject": "biologie", "level": "vwo",
                    "year": 2026, "period": 2,
                    "document_type": "correctievoorschrift",
                },
                "accepted": {
                    "subject": "biologie", "level": "vwo",
                    "year": 2026, "period": 2,
                    "document_type": "aanvulling_correctievoorschrift",
                },
                "summary": {"changed_fields": ["document_type"]},
            },
            {
                "exam_id": "private-exam-context",
                "stage": "fragment_review",
                "automatic": {"contexts": [{"suggested_range_size": 4}]},
                "accepted": {"contexts": [{"accepted_range_size": 6}]},
                "summary": {
                    "context_range_changes": [{"start_shift": -1, "end_shift": 1}],
                },
            },
            {
                "exam_id": "private-exam-supplement",
                "stage": "cv_supplement",
                "automatic": {"fragments": [{"question_count": 2}]},
                "accepted": {"fragments": [{
                    "question_count": 2, "action": "negeren", "reviewed": True,
                }]},
            },
        ]

        report = build_regression_case_inventory(records)
        answer_case = next(
            item for item in report["cases"]
            if item["stage"] == "answer_analysis:correctievoorschrift"
        )
        metadata_case = next(
            item for item in report["cases"] if item["stage"] == "metadata"
        )

        self.assertIn("answer_kind", answer_case["changed_fields"])
        self.assertIn("answer_text", answer_case["changed_fields"])
        self.assertTrue(answer_case["outcome"]["answer_text_changed"])
        self.assertNotIn("PRIVATE ANSWER CONTENT", str(report))
        self.assertNotIn("private-exam-answer", str(report))
        self.assertEqual(metadata_case["features"]["suggested_document_type"], "correctievoorschrift")
        self.assertEqual(metadata_case["outcome"]["document_type"], "aanvulling_correctievoorschrift")
        self.assertEqual(metadata_case["changed_fields"], ["document_type"])
        context_case = next(
            item for item in report["cases"] if item["stage"] == "fragment_review"
        )
        self.assertEqual(
            context_case["outcome"], {"start_shift": -1, "end_shift": 1}
        )
        self.assertEqual(context_case["changed_fields"], ["range_start", "range_end"])
        self.assertNotIn("filename", str(report))
        self.assertNotIn("private-exam-context", str(report))
        supplement_case = next(
            item for item in report["cases"] if item["stage"] == "cv_supplement"
        )
        self.assertEqual(supplement_case["features"], {"question_count": 2})
        self.assertEqual(supplement_case["outcome"]["action"], "negeren")
        self.assertNotIn("private-exam-supplement", str(report))
        self.assertTrue(report["policy"]["content_free"])

    def test_manual_only_stitched_boundaries_export_as_positive_visual_references(self):
        top_features = {
            "page_shape": "portrait", "page_zone": "upper",
            "page_furniture_region": "header", "white_band": "thin",
            "horizontal_rule": "none", "frame_edge": "no",
            "heading_style": "large_bold", "heading_side": "below",
            "repeated_furniture": "header", "inner_ink_density": "medium",
            "outer_ink_density": "low",
        }
        bottom_features = {
            "page_shape": "portrait", "page_zone": "lower",
            "page_furniture_region": "footer", "white_band": "broad",
            "horizontal_rule": "wide", "frame_edge": "yes",
            "heading_style": "none", "heading_side": "none",
            "repeated_furniture": "footer", "inner_ink_density": "low",
            "outer_ink_density": "low",
        }
        records = [{
            "exam_id": f"manual-exam-{index}",
            "stage": "fragment_boundaries:opgaven_stitched_pixels",
            "source_hash": f"stitched-image-{index}",
            "automatic": {"baseline_available": False},
            "accepted": {"examples": [{
                "layout_features": {"vertical_zone": "upper"},
                "accepted_start_layout_features": top_features,
                "accepted_end_layout_features": bottom_features,
            }]},
            "summary": {"manual_only": True, "baseline_source": "manual_only"},
        } for index in range(5)]

        report = build_regression_case_inventory(records)
        cases = [
            item for item in report["cases"]
            if item["stage"] == "fragment_boundaries:opgaven_stitched_pixels"
        ]
        self.assertEqual(len(cases), 2)
        self.assertEqual({item["edge"] for item in cases}, {"top", "bottom"})
        self.assertTrue(all(item["manual_only_reference"] for item in cases))
        self.assertTrue(all(item["baseline_available"] is False for item in cases))
        self.assertTrue(all("offset_pixels" not in item for item in cases))
        self.assertNotIn("manual-exam-0", str(report))

        family_report = visual_boundary_family_summary(records)
        self.assertEqual(family_report["manual_reference_family_count"], 2)
        self.assertEqual(family_report["automatic_comparison_family_count"], 0)
        self.assertEqual(family_report["eligible_family_count"], 2)
        self.assertTrue(family_report["policy"]["manual_only_never_mixed_with_offsets"])
        self.assertTrue(all(
            item["evidence_type"] == "manual_reference"
            and item["active_for_learning"]
            and item["median_offset_pixels"] is None
            for item in family_report["families"]
        ))

    def test_boundary_offsets_and_layout_features_are_preserved(self):
        report = build_regression_case_inventory([{
            "exam_id": "exam-a",
            "stage": "fragment_boundaries:opgaven",
            "accepted": {"examples": [{
                "accepted": False,
                "start_offset": -4,
                "end_offset": 8,
                "layout_features": {
                    "vertical_zone": "upper",
                    "page_shape": "portrait",
                    "question_text": "must not appear",
                },
            }]},
        }])
        case = report["cases"][0]
        self.assertEqual(case["offsets"], {"start_offset": -4, "end_offset": 8})
        self.assertEqual(case["features"]["layout"], {
            "page_shape": "portrait",
            "vertical_zone": "upper",
        })
        self.assertNotIn("question_text", str(report))

    def test_question_analysis_cases_keep_only_structure_and_group_across_exams(self):
        def record(exam_id, question_number, automatic_text, accepted_text):
            return {
                "exam_id": exam_id,
                "stage": "question_analysis:opgaven",
                "automatic": {"questions": {
                    str(question_number): {
                        "question_type": "open",
                        "max_points": 2,
                        "options": [
                            {"letter": "A", "text": automatic_text, "has_image": False},
                            {"letter": "B", "text": "automatisch B", "has_image": False},
                        ],
                    },
                }},
                "accepted": {"questions": {
                    str(question_number): {
                        "question_type": "meerkeuze",
                        "max_points": 1,
                        "options": [
                            {"letter": "A", "text": accepted_text, "has_image": False},
                            {"letter": "B", "text": "docent B", "has_image": False},
                        ],
                        "reviewed": True,
                    },
                }},
            }

        report = build_regression_case_inventory([
            record("exam-a", 1, "GEHEIME AUTOMATISCHE TEKST", "GEHEIME DOCENTTEKST"),
            record("exam-b", 19, "ANDERE AUTOMATISCHE TEKST", "ANDERE DOCENTTEKST"),
        ])
        self.assertEqual(report["case_count"], 1)
        case = report["cases"][0]
        self.assertEqual(case["observation_count"], 2)
        self.assertEqual(case["independent_exam_count"], 2)
        self.assertEqual(case["changed_fields"], ["question_type", "max_points"])
        self.assertEqual(case["features"]["automatic_option_count"], 2)
        self.assertEqual(case["outcome"]["option_letters"], "AB")
        self.assertNotIn("accepted", case)
        self.assertNotIn("GEHEIME", str(report))
        self.assertNotIn("question_number", str(report))
        self.assertNotIn("exam-a", str(report))

    def test_stitched_boundary_regression_cases_split_top_and_bottom_visually(self):
        top_features = {
            "page_shape": "portrait", "page_zone": "upper",
            "page_furniture_region": "header", "white_band": "thin",
            "horizontal_rule": "none", "frame_edge": "no",
            "heading_style": "large_bold", "heading_side": "below",
            "repeated_furniture": "header", "inner_ink_density": "medium",
            "outer_ink_density": "low",
        }
        bottom_features = {
            "page_shape": "portrait", "page_zone": "lower",
            "page_furniture_region": "footer", "white_band": "broad",
            "horizontal_rule": "wide", "frame_edge": "yes",
            "heading_style": "none", "heading_side": "none",
            "repeated_furniture": "footer", "inner_ink_density": "low",
            "outer_ink_density": "low",
        }
        records = []
        for exam_id in ("exam-a", "exam-b", "exam-c", "exam-d", "exam-e"):
            records.append({
                "exam_id": exam_id,
                "stage": "fragment_boundaries:opgaven_stitched_pixels",
                "source_hash": f"pdf-{exam_id}",
                "automatic": {"examples": [{
                    "question_number": 1, "top": 100, "bottom": 300,
                    "start_layout_features": top_features,
                    "end_layout_features": bottom_features,
                }]},
                "accepted": {"examples": [{
                    "question_number": 1,
                    "start_offset": -8,
                    "end_offset": -30,
                    "start_layout_features": top_features,
                    "end_layout_features": bottom_features,
                    "accepted_start_layout_features": {
                        **top_features, "white_band": "normal",
                    },
                    "accepted_end_layout_features": {
                        **bottom_features, "white_band": "thin",
                    },
                }]},
            })

        report = build_regression_case_inventory(records)
        cases = [
            item for item in report["cases"]
            if item["stage"] == "fragment_boundaries:opgaven_stitched_pixels"
        ]
        self.assertEqual(len(cases), 2)
        top = next(item for item in cases if item["edge"] == "top")
        bottom = next(item for item in cases if item["edge"] == "bottom")
        self.assertEqual(top["offset_pixels"], -8)
        self.assertEqual(bottom["offset_pixels"], -30)
        self.assertEqual(top["features"]["automatic_visual"]["page_furniture_region"], "header")
        self.assertEqual(bottom["features"]["automatic_visual"]["page_furniture_region"], "footer")
        self.assertEqual(top["features"]["accepted_visual"]["white_band"], "normal")
        self.assertNotIn("exam-a", str(report))
        self.assertNotIn("question_number", str(report))

        family_report = visual_boundary_family_summary(records)
        self.assertEqual(family_report["family_count"], 2)
        self.assertEqual(family_report["eligible_family_count"], 2)
        self.assertTrue(all(item["active_for_learning"] for item in family_report["families"]))
        self.assertTrue(family_report["policy"]["top_and_bottom_separated"])

    def test_unreproducible_or_unlabelled_examples_are_skipped(self):
        report = build_regression_case_inventory([{
            "stage": "unknown",
            "accepted": {"examples": [
                {"features": {"form": "x"}},
                {"accepted": True, "features": {"question_text": "private"}},
                "not-an-object",
            ]},
        }])
        self.assertEqual(report["case_count"], 0)
        self.assertEqual(report["skipped_examples"], 3)
        self.assertEqual(report["records_without_exam_id"], 1)
        self.assertTrue(report["policy"]["human_review_required"])




class LayoutFamilySummaryTests(unittest.TestCase):
    def test_layout_family_summary_counts_independent_exams_without_ids(self):
        layout = {
            "vertical_zone": "upper",
            "fragment_height_band": "medium",
            "page_shape": "portrait",
            "top_whitespace_band": "normal",
            "bottom_whitespace_band": "thin",
        }
        report = layout_family_summary([
            {"exam_id": "private-exam-a", "accepted": {"examples": [
                {"layout_features": layout},
                {"layout_features": layout},
            ]}},
            {"exam_id": "private-exam-b", "accepted": {"examples": [
                {"layout_features": layout},
            ]}},
            {"exam_id": "private-exam-c", "accepted": {"examples": [
                {"layout_features": {"page_shape": "landscape"}},
            ]}},
        ])
        self.assertEqual(report["family_count"], 1)
        self.assertEqual(report["families"][0]["independent_exam_count"], 2)
        self.assertEqual(report["families"][0]["example_count"], 3)
        self.assertEqual(report["skipped_examples"], 1)
        self.assertNotIn("exam_ids", report)
        self.assertNotIn("private-exam-a", str(report))


class VisualBoundaryAuditTests(unittest.TestCase):
    def _fixture(self, root: Path, *, stale: bool = False):
        """Maak een klein synthetisch examen met twee bekende pixelgrenzen."""
        exam_id = "local-exam-id"
        stitched_dir = (
            root / "exams" / exam_id / "derived" / "opgaven_stitched"
        )
        stitched_dir.mkdir(parents=True)
        image_path = stitched_dir / "exam-long.png"
        image = Image.new("RGB", (200, 400), "white")
        image.save(image_path, format="PNG")
        image_hash = Store.sha256(image_path)
        metadata_path = stitched_dir / "exam-long.metadata.json"
        metadata_path.write_text(
            __import__("json").dumps({
                "metadata": {
                    "width": 200,
                    "height": 400,
                    "pages": [{
                        "page_number": 1,
                        "top": 0,
                        "bottom": 400,
                        "source_width": 595,
                        "source_height": 842,
                    }],
                },
                "white_row_ranges": [[49, 51], [199, 201]],
            }),
            encoding="utf-8",
        )
        exam = {
            "id": exam_id,
            "title": "Privé lokale examenaam",
            "created_at": "2026-12-02T10:00:00Z",
            "metadata": {
                "level": "vwo",
                "year": 2026,
                "period": 1,
                "document_types": {"bio-vwo-2026-1-o.pdf": "opgaven"},
            },
            "documents": [{
                "filename": "bio-vwo-2026-1-o.pdf",
                "sha256": "source-pdf-hash",
            }],
            "steps": {
                "opgaven_fragments": {
                    "status": "complete",
                    "evidence": {
                        "stitched_reviewed": True,
                        "stitched_image_sha256": "different-hash" if stale else image_hash,
                        "stitched_selections": [{
                            "id": "vraag-1",
                            "type": "vraag",
                            "top": 50,
                            "bottom": 200,
                            "question_numbers": [1],
                        }],
                    },
                },
            },
        }
        return exam, image_path, image_hash

    def test_visual_audit_draws_saved_boundaries_without_changing_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            analysis = root / "learning-analysis"
            exam, image_path, original_hash = self._fixture(root)

            report = build_visual_boundary_audit(
                [exam], root, analysis, "20261202T000000000001Z"
            )

            self.assertEqual(report["image_count"], 1)
            self.assertEqual(report["overlay_count"], 1)
            self.assertEqual(report["boundary_count"], 2)
            self.assertEqual(report["reviewed_image_count"], 1)
            item = report["items"][0]
            self.assertEqual(item["review_status"], "reviewed")
            self.assertTrue(item["coordinate_match"])
            self.assertEqual(item["boundaries"][0]["edge"], "top")
            self.assertEqual(item["boundaries"][0]["page_numbers"], [1])
            self.assertTrue(item["boundaries"][0]["is_white_row"])
            self.assertEqual(item["boundaries"][0]["decision"], "pending")
            overlay = analysis / item["overlay_filename"]
            self.assertTrue(overlay.is_file())
            self.assertNotEqual(Store.sha256(overlay), original_hash)
            self.assertEqual(Store.sha256(image_path), original_hash)
            report_text = __import__("json").dumps(report)
            self.assertNotIn("local-exam-id", report_text)
            self.assertNotIn("bio-vwo-2026-1-o.pdf", report_text)

    def test_missing_image_hash_is_unverified_not_assumed_current(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            exam, _image_path, _original_hash = self._fixture(root)
            exam["steps"]["opgaven_fragments"]["evidence"]["stitched_image_sha256"] = ""

            report = build_visual_boundary_audit(
                [exam], root, root / "learning-analysis",
                "20261202T000000000003Z",
            )

            self.assertEqual(report["unverified_coordinate_image_count"], 1)
            self.assertEqual(
                report["items"][0]["review_status"], "coordinates_unverified"
            )
            self.assertIsNone(report["items"][0]["coordinate_match"])

    def test_stale_saved_coordinates_are_flagged_and_drawn_dashed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            exam, _image_path, _original_hash = self._fixture(root, stale=True)

            report = build_visual_boundary_audit(
                [exam], root, root / "learning-analysis",
                "20261202T000000000002Z",
            )

            self.assertEqual(report["stale_coordinate_image_count"], 1)
            self.assertEqual(report["items"][0]["review_status"], "stale_coordinates")
            self.assertFalse(report["items"][0]["coordinate_match"])
            self.assertEqual(report["boundary_count"], 2)
            self.assertTrue(
                (root / "learning-analysis" / report["items"][0]["overlay_filename"]).is_file()
            )


    def test_similar_visual_layouts_learn_across_exams_when_exact_keys_differ(self):
        from examenverwerker.learning import _visual_edge_profile

        base = {
            "page_shape": "portrait", "page_zone": "middle",
            "page_furniture_region": "none", "white_band": "broad",
            "horizontal_rule": "none", "rule_distance": "far",
            "frame_edge": "yes", "frame_position": "inner", "frame_span": "wide",
            "heading_style": "large_bold", "heading_side": "below",
            "heading_distance": "near", "inner_text_distance": "near",
            "outer_text_distance": "far", "structural_text_side": "inner",
            "repeated_furniture": "none", "inner_ink_density": "medium",
            "outer_ink_density": "low", "inner_ink_density_wide": "medium",
            "outer_ink_density_wide": "low",
            "page_frame_pattern": "middle", "page_rule_pattern": "upper",
            "page_heading_pattern": "upper", "page_text_density": "medium",
            "page_whitespace_rhythm": "spacious",
        }
        records = []
        corrections_by_exam = {
            "exam-a": [(-6, "left", "below"), (-8, "inner", "above")],
            "exam-b": [(-7, "left", "above"), (-5, "inner", "below")],
            "exam-c": [(-9, "left", "above")],
        }
        for exam_id, corrections in corrections_by_exam.items():
            examples = []
            for offset, frame_position, heading_side in corrections:
                features = {
                    **base, "frame_position": frame_position,
                    "heading_side": heading_side,
                }
                examples.append({
                    "start_offset": offset,
                    "start_layout_features": features,
                })
            records.append({
                "exam_id": exam_id,
                "stage": "fragment_boundaries:opgaven_stitched_pixels",
                "source_hash": f"pdf-{exam_id}",
                "accepted": {"examples": examples},
            })

        profile = build_boundary_learning_profile(records)["opgaven_stitched_pixels"]
        candidate_features = {
            **base, "frame_position": "right", "heading_side": "below",
        }
        learned = _visual_edge_profile(profile, "top", candidate_features)
        self.assertIsNotNone(learned)
        self.assertEqual(learned["match_level"], "similar_structure")
        self.assertEqual(learned["independent_exams"], 3)
        self.assertGreaterEqual(learned["similarity"], 0.72)
        self.assertEqual(learned["median_offset"], -7)

        adjusted = apply_stitched_boundary_learning(
            [{
                "id": "q1", "type": "vraag", "top": 100, "bottom": 300,
                "question_numbers": [1],
                "start_layout_features": candidate_features,
                "end_layout_features": {},
            }],
            profile, [[90, 93], [300, 304]], 500,
        )
        self.assertEqual(adjusted[0]["top"], 93)
        self.assertTrue(adjusted[0]["learning_adjusted"])
        self.assertEqual(adjusted[0]["learning_boundary_sources"]["top"], "visual")

    def test_similar_visual_layout_learning_requires_three_independent_exams(self):
        base = {
            "page_shape": "portrait", "page_zone": "middle",
            "page_furniture_region": "none", "white_band": "broad",
            "horizontal_rule": "none", "rule_distance": "far",
            "frame_edge": "yes", "frame_position": "inner", "frame_span": "wide",
            "heading_style": "large_bold", "heading_side": "below",
            "heading_distance": "near", "inner_text_distance": "near",
            "outer_text_distance": "far", "structural_text_side": "inner",
            "repeated_furniture": "none", "inner_ink_density": "medium",
            "outer_ink_density": "low", "inner_ink_density_wide": "medium",
            "outer_ink_density_wide": "low",
            "page_frame_pattern": "middle", "page_rule_pattern": "upper",
            "page_heading_pattern": "upper", "page_text_density": "medium",
            "page_whitespace_rhythm": "spacious",
        }
        records = []
        for index in range(6):
            records.append({
                "exam_id": f"exam-{index % 2}",
                "stage": "fragment_boundaries:opgaven_stitched_pixels",
                "source_hash": f"pdf-{index}",
                "accepted": {"examples": [{
                    "start_offset": -7,
                    "start_layout_features": {**base, "frame_position": "left" if index % 2 else "right"},
                }]},
            })
        profile = build_boundary_learning_profile(records)["opgaven_stitched_pixels"]
        from examenverwerker.learning import _visual_edge_profile
        self.assertIsNone(_visual_edge_profile(profile, "top", base))

class VisualBoundaryPageMatchingTests(unittest.TestCase):
    def setUp(self):
        from examenverwerker.visual_boundary_audit import _compare_selections
        self.compare = _compare_selections
        self.pages = [
            {"page_number": 12, "top": 0, "bottom": 99},
            {"page_number": 13, "top": 100, "bottom": 199},
        ]

    def _selection(self, top, bottom):
        return {
            "type": "context",
            "question_numbers": [24, 25],
            "top": top,
            "bottom": bottom,
        }

    def test_context_pair_on_different_source_pages_is_not_pixel_compared(self):
        automatic = [self._selection(110, 160)]
        manual = [self._selection(10, 60)]

        result = self.compare(automatic, manual, pages=self.pages)

        self.assertEqual(result["page_match_mode"], "checked")
        self.assertEqual(result["matched_fragment_count"], 0)
        self.assertEqual(result["page_mismatch_fragment_count"], 1)
        self.assertEqual(result["page_unverified_fragment_count"], 0)
        self.assertEqual(result["median_top_delta_pixels"], None)
        self.assertEqual(
            result["page_mismatch_details"],
            [{
                "fragment_type": "context",
                "question_numbers": [24, 25],
                "automatic_pages": {"top": [13], "bottom": [13]},
                "manual_pages": {"top": [12], "bottom": [12]},
            }],
        )

    def test_context_pair_on_same_source_pages_remains_comparable(self):
        automatic = [self._selection(110, 160)]
        manual = [self._selection(120, 170)]

        result = self.compare(automatic, manual, pages=self.pages)

        self.assertEqual(result["matched_fragment_count"], 1)
        self.assertEqual(result["page_mismatch_fragment_count"], 0)
        self.assertEqual(result["page_unverified_fragment_count"], 0)
        self.assertEqual(result["median_top_delta_pixels"], 10)
        self.assertEqual(result["median_bottom_delta_pixels"], 10)

    def test_both_boundary_pages_must_match_for_a_multi_page_fragment(self):
        automatic = [self._selection(10, 160)]
        manual = [self._selection(20, 60)]

        result = self.compare(automatic, manual, pages=self.pages)

        self.assertEqual(result["matched_fragment_count"], 0)
        self.assertEqual(result["page_mismatch_fragment_count"], 1)
        self.assertEqual(
            result["page_mismatch_details"][0]["automatic_pages"],
            {"top": [12], "bottom": [13]},
        )
        self.assertEqual(
            result["page_mismatch_details"][0]["manual_pages"],
            {"top": [12], "bottom": [12]},
        )

    def test_pair_without_page_metadata_is_not_pixel_compared(self):
        automatic = [self._selection(110, 160)]
        manual = [self._selection(120, 170)]

        result = self.compare(automatic, manual, pages=[])

        self.assertEqual(result["matched_fragment_count"], 0)
        self.assertEqual(result["page_mismatch_fragment_count"], 0)
        self.assertEqual(result["page_unverified_fragment_count"], 1)
        self.assertEqual(result["median_top_delta_pixels"], None)

    def test_legacy_call_without_page_metadata_keeps_compatibility(self):
        automatic = [self._selection(110, 160)]
        manual = [self._selection(120, 170)]

        result = self.compare(automatic, manual)

        self.assertEqual(result["page_match_mode"], "not_checked")
        self.assertEqual(result["matched_fragment_count"], 1)
        self.assertEqual(result["median_top_delta_pixels"], 10)


if __name__ == "__main__":
    unittest.main()
