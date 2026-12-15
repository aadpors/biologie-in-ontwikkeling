"""Regressietests voor gesloten antwoordvormen en meerregelige opties."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fitz

from examenverwerker.main import _extract_stitched_selection_details

from examenverwerker.question_analysis import (
    analyse_questions,
    detect_closed_answer_form,
    detect_closed_answer_options,
    detect_options,
    detect_question_type,
    detect_visual_answer_options,
    build_question_analysis_feedback,
    validate_question_analysis,
)


class QuestionAnalysisRegressionTests(unittest.TestCase):
    def test_question_analysis_feedback_keeps_automatic_and_accepted_values_separate(self):
        payload = {
            "questions": [{
                "question_number": 1,
                "automatic_analysis": {
                    "question_type": "open",
                    "max_points": 2,
                    "options": [{"letter": "A", "text": "automatisch"}],
                },
            }],
        }
        review = {
            "questions": [{
                "question_number": 1,
                "question_type": "meerkeuze",
                "max_points": 1,
                "options": [{
                    "letter": "A", "text": "docentcorrectie",
                    "option_type": "combinatie",
                    "image_data": "data:image/png;base64,AAAA",
                }],
                "reviewed": True,
            }],
            "reviewed_all_questions": True,
        }
        feedback = build_question_analysis_feedback(payload, review)
        self.assertEqual(
            feedback["automatic"]["questions"]["1"]["question_type"], "open"
        )
        self.assertEqual(
            feedback["accepted"]["questions"]["1"]["question_type"], "meerkeuze"
        )
        self.assertTrue(feedback["accepted"]["questions"]["1"]["options"][0]["has_image"])
        self.assertEqual(feedback["summary"]["question_type_corrections"], 1)
        self.assertEqual(feedback["summary"]["point_corrections"], 1)
        self.assertEqual(feedback["summary"]["option_corrections"], 1)
        self.assertEqual(feedback["summary"]["option_text_corrections"], 1)
        self.assertTrue(
            feedback["accepted"]["questions"]["1"]["option_text_changed"]
        )
        self.assertTrue(
            feedback["automatic"]["questions"]["1"]["options"][0]["has_text"]
        )
        self.assertNotIn("automatisch", str(feedback))
        self.assertNotIn("docentcorrectie", str(feedback))
        self.assertNotIn("image_data", str(feedback))

    def test_closed_answer_form_survives_validation_and_is_tracked_without_exporting_text(self):
        phrase = "periode a / periode b"
        payload = {
            "questions": [{
                "question_number": 1,
                "automatic_analysis": {
                    "question_type": "open",
                    "closed_answer_form": None,
                    "max_points": 2,
                    "options": [],
                },
            }],
        }
        review = validate_question_analysis({
            "questions": [{
                "question_number": 1,
                "question_type": "gesloten",
                "closed_answer_form": phrase,
                "max_points": 2,
                "options": [],
                "reviewed": True,
            }],
        }, {1})
        self.assertEqual(review["questions"][0]["closed_answer_form"], phrase)

        feedback = build_question_analysis_feedback(payload, review)
        self.assertFalse(feedback["automatic"]["questions"]["1"]["closed_answer_form_present"])
        self.assertTrue(feedback["accepted"]["questions"]["1"]["closed_answer_form_present"])
        self.assertTrue(feedback["accepted"]["questions"]["1"]["closed_answer_form_changed"])
        self.assertEqual(feedback["summary"]["closed_answer_form_corrections"], 1)
        self.assertNotIn(phrase, str(feedback))

        # Een oude of onbedoelde vorm wordt niet aan een open vraag gekoppeld.
        open_review = validate_question_analysis({
            "questions": [{
                "question_number": 1,
                "question_type": "open",
                "closed_answer_form": phrase,
                "max_points": 2,
                "options": [],
                "reviewed": True,
            }],
        }, {1})
        self.assertIsNone(open_review["questions"][0]["closed_answer_form"])

    def test_closed_answer_form_reaches_the_review_ui_and_reopen_endpoint(self):
        root = Path(__file__).parents[1]
        app_js = root.joinpath("static", "app.js").read_text(encoding="utf-8")
        main_py = root.joinpath("examenverwerker", "main.py").read_text(encoding="utf-8")
        self.assertIn('data-closed-answer-form="${number}"', app_js)
        self.assertIn("detected.closed_answer_form", app_js)
        self.assertIn("closed_answer_form:questionType", app_js)
        self.assertIn("detect_closed_answer_form", main_py)
        self.assertIn('"closed_answer_form": closed_form', main_py)
        self.assertIn('"closed_answer_form": question.get("closed_answer_form")', main_py)

    def test_empty_option_type_metadata_is_not_counted_as_a_teacher_correction(self):
        payload = {
            "questions": [{
                "question_number": 1,
                "automatic_analysis": {
                    "question_type": "meerkeuze",
                    "max_points": 1,
                    "options": [{"letter": "A", "text": ""}],
                },
            }],
        }
        review = {
            "questions": [{
                "question_number": 1,
                "question_type": "meerkeuze",
                "max_points": 1,
                "options": [{"letter": "A", "text": "", "option_type": "tekst"}],
                "reviewed": True,
            }],
            "reviewed_all_questions": True,
        }
        feedback = build_question_analysis_feedback(payload, review)
        self.assertEqual(feedback["summary"]["option_corrections"], 0)
        self.assertEqual(feedback["summary"]["option_text_corrections"], 0)

    def test_question_analysis_feedback_is_not_created_without_automatic_baseline(self):
        payload = {"questions": [{"question_number": 1}]}
        review = {
            "questions": [{
                "question_number": 1, "question_type": "open",
                "max_points": 1, "options": [], "reviewed": True,
            }],
            "reviewed_all_questions": True,
        }
        self.assertIsNone(build_question_analysis_feedback(payload, review))

    def test_numbered_juist_onjuist_statements_are_not_fake_multiple_choice(self):
        text = (
            "Schrijf de nummers 1, 2 en 3 onder elkaar en noteer erachter "
            "of de betreffende uitspraak juist of onjuist is."
        )
        self.assertEqual(detect_closed_answer_options(text), [])
        self.assertEqual(detect_options(text), [])
        question_type, _reason = detect_question_type(text, [])
        self.assertEqual(question_type, "gesloten")

    def test_numbered_juist_onjuist_instruction_keeps_closed_answer_form(self):
        text = (
            "Schrijf de nummers 1, 2 en 3 onder elkaar en noteer erachter "
            "of de betreffende uitspraak juist of onjuist is."
        )
        result = analyse_questions({"questions": [{
            "question_number": 4,
            "extracted_text": text,
            "segments": [],
            "image_paths": [],
        }]})
        question = result["questions"][0]
        self.assertEqual(question["question_type"], "gesloten")
        self.assertEqual(question["closed_answer_form"], "juist / onjuist")
        self.assertEqual(question["options"], [])

    def test_numbered_reproduction_classification_is_closed_with_shared_category_noun(self):
        text = (
            "Eendenkroos kan zich zowel geslachtelijk als ongeslachtelijk voortplanten. "
            "In het voorjaar worden soms bloemetjes gevormd, maar meestal plant "
            "eendenkroos zich voort door nieuwe blaadjes af te splitsen. "
            "Hieronder staan kenmerken van voortplanting. "
            "1 Er treedt meiose op. "
            "2 De nakomelingen zijn genetisch identiek aan de ouders. "
            "3 Recombinatie van de chromosomen is mogelijk. "
            "Schrijf de nummers 1, 2 en 3 onder elkaar. Noteer erachter of het "
            "bijbehorende kenmerk bij geslachtelijke of bij ongeslachtelijke "
            "voortplanting hoort."
        )
        expected = [
            {"letter": "A", "text": "geslachtelijke voortplanting"},
            {"letter": "B", "text": "ongeslachtelijke voortplanting"},
        ]

        self.assertEqual(detect_options(text), [])
        self.assertEqual(detect_closed_answer_options(text), expected)
        self.assertEqual(
            detect_closed_answer_form(text),
            "geslachtelijke voortplanting / ongeslachtelijke voortplanting",
        )
        self.assertEqual(detect_question_type(text, [])[0], "gesloten")

        analysed = analyse_questions({"questions": [{
            "question_number": 19,
            "extracted_text": text,
            "segments": [],
            "image_paths": [],
        }]})["questions"][0]
        self.assertEqual(analysed["question_type"], "gesloten")
        self.assertEqual(
            analysed["closed_answer_form"],
            "geslachtelijke voortplanting / ongeslachtelijke voortplanting",
        )
        self.assertEqual(analysed["options"], expected)

    def test_numbered_category_pair_without_shared_noun_is_closed(self):
        text = (
            "Schrijf de nummers 1 en 2 onder elkaar en noteer erachter "
            "of het betreffende proces bij de meiose of bij de mitose hoort."
        )
        self.assertEqual(
            [item["text"] for item in detect_closed_answer_options(text)],
            ["meiose", "mitose"],
        )
        self.assertEqual(detect_question_type(text, [])[0], "gesloten")

    def test_descriptive_comparison_of_reproduction_types_remains_open(self):
        cases = [
            "Leg uit wat het verschil is tussen geslachtelijke en ongeslachtelijke voortplanting.",
            "Eendenkroos kan zich zowel geslachtelijk als ongeslachtelijk voortplanten.",
            "Beschrijf waarom sommige soorten bij geslachtelijke of bij ongeslachtelijke voortplanting horen.",
        ]
        for text in cases:
            with self.subTest(text=text):
                self.assertEqual(detect_closed_answer_options(text), [])
                self.assertIsNone(detect_closed_answer_form(text))
                self.assertEqual(detect_question_type(text, [])[0], "open")

    def test_wel_niet_is_a_closed_form_not_two_lettered_options(self):
        cases = [
            "Geef aan of de bewering wel / niet juist is.",
            "Geef aan of de bewering wel of niet juist is.",
            "Geef aan of de bewering wel/niet juist is.",
        ]
        for text in cases:
            with self.subTest(text=text):
                self.assertEqual(detect_closed_answer_options(text), [])
                self.assertEqual(detect_options(text), [])
                self.assertEqual(detect_closed_answer_form(text), "wel / niet")
                question_type, _reason = detect_question_type(text, [])
                self.assertEqual(question_type, "gesloten")

                question = analyse_questions({"questions": [{
                    "question_number": 32,
                    "extracted_text": text,
                    "segments": [],
                    "image_paths": [],
                }]})["questions"][0]
                self.assertEqual(question["question_type"], "gesloten")
                self.assertEqual(question["closed_answer_form"], "wel / niet")
                self.assertEqual(question["options"], [])

    def test_analysis_action_reports_automatic_github_sync_queue_state(self):
        root = Path(__file__).parents[1]
        main_py = root.joinpath("examenverwerker", "main.py").read_text(encoding="utf-8")
        app_js = root.joinpath("static", "app.js").read_text(encoding="utf-8")
        html = root.joinpath("templates", "index.html").read_text(encoding="utf-8")

        # Een draaiende upload krijgt automatisch een vervolgronde; de UI
        # moet die wachtrij niet verwarren met een mislukte synchronisatie.
        self.assertIn("sync_queued = not sync_started", main_py)
        self.assertIn('"sync_scheduled": sync_started or sync_queued', main_py)
        self.assertIn("result.sync_queued", app_js)
        self.assertIn("result.sync_error", app_js)
        self.assertIn('id="runLearningAnalysis"', html)
        self.assertIn("Analyseer en synchroniseer automatisch", html)

    def test_real_multiple_choice_still_has_lettered_options(self):
        text = (
            "Welke uitspraak is juist?\n"
            "A. De eerste mogelijkheid.\n"
            "B. De tweede mogelijkheid."
        )
        options = detect_options(text)
        self.assertEqual([item["letter"] for item in options], ["A", "B"])

    def test_wrapped_option_text_keeps_all_lines(self):
        text = (
            "A. De eerste regel van een lang antwoord\n"
            "   loopt door op de tweede regel en bevat extra uitleg.\n"
            "B. Een ander antwoord."
        )
        options = detect_options(text)
        self.assertEqual([item["letter"] for item in options], ["A", "B"])
        self.assertIn("loopt door op de tweede regel", options[0]["text"])
        self.assertIn("extra uitleg", options[0]["text"])

    def test_step_four_sends_original_automatic_analysis_with_the_review(self):
        app_js = Path(__file__).parents[1].joinpath("static", "app.js").read_text(encoding="utf-8")
        self.assertIn("automatic_analysis:automatic || null", app_js)
        self.assertIn("result.questions.find(question => question.question_number === number)?.automatic_analysis", app_js)

    def test_learning_dashboard_and_manual_export_controls_are_replaced_by_sync_settings(self):
        root = Path(__file__).parents[1]
        app_js = root.joinpath("static", "app.js").read_text(encoding="utf-8")
        html = root.joinpath("templates", "index.html").read_text(encoding="utf-8")
        # De leerdata wordt automatisch gesynchroniseerd; er hoort geen
        # handmatige dashboard- of exportknop meer in de bibliotheek te staan.
        self.assertNotIn("openLearningDashboard", app_js + html)
        self.assertNotIn("downloadLearningExport", app_js + html)
        self.assertNotIn("learning-panel", html)
        self.assertIn("function setupGithubSync()", app_js)
        self.assertIn("/api/sync/config", app_js)
        self.assertIn("/api/sync/status", app_js)
        self.assertIn('id="githubSyncForm"', html)

    def test_step_four_editor_uses_multiline_textareas_for_both_render_paths(self):
        app_js = Path(__file__).parents[1].joinpath("static", "app.js").read_text(encoding="utf-8")
        self.assertEqual(app_js.count('<textarea rows="3" data-option-text='), 2)
        self.assertNotIn('<input type="text" data-option-text=', app_js)


    def test_api_retries_only_idempotent_get_requests_after_transient_server_errors(self):
        app_js = Path(__file__).parents[1].joinpath("static", "app.js").read_text(encoding="utf-8")
        self.assertIn("method === 'GET' ? 2 : 1", app_js)
        self.assertIn("[500, 502, 503, 504]", app_js)
        self.assertIn("await new Promise(resolve => setTimeout(resolve, 300))", app_js)



    def test_fragment_drag_uses_pointer_capture_and_does_not_jump_to_distant_white_rows(self):
        app_js = Path(__file__).parents[1].joinpath("static", "app.js").read_text(encoding="utf-8")
        self.assertIn("overlay.setPointerCapture?.(event.pointerId)", app_js)
        self.assertIn("Math.abs(snapped - raw) <= 24", app_js)
        self.assertIn("suppressScrollSync || boundaryDrag", app_js)

    def test_final_review_reuses_context_images_for_unchanged_source(self):
        main_py = Path(__file__).parents[1].joinpath("examenverwerker", "main.py").read_text(encoding="utf-8")
        self.assertIn("context-candidates-cache.json", main_py)
        self.assertIn('"document_sha256": opgaven_doc["sha256"]', main_py)
        self.assertIn("cached.get(\"fingerprint\") == cache_fingerprint", main_py)
        self.assertIn("if selected_contexts:", main_py)

    def test_backend_logs_slow_api_calls_and_unhandled_exceptions(self):
        main_py = Path(__file__).parents[1].joinpath("examenverwerker", "main.py").read_text(encoding="utf-8")
        self.assertIn("log_api_request_duration", main_py)
        self.assertIn("time.perf_counter()", main_py)
        self.assertIn("_performance_logger.exception", main_py)

    def test_option_editor_styles_allow_multiline_content(self):
        app_css = Path(__file__).parents[1].joinpath("static", "app.css").read_text(encoding="utf-8")
        self.assertIn(".analysis-option-content textarea", app_css)
        self.assertIn("resize: vertical;", app_css)

    def test_step_four_supports_image_detection_crosshairs_and_nonwhite_crop(self):
        root = Path(__file__).parents[1]
        app_js = root.joinpath("static", "app.js").read_text(encoding="utf-8")
        app_css = root.joinpath("static", "app.css").read_text(encoding="utf-8")
        main_py = root.joinpath("examenverwerker", "main.py").read_text(encoding="utf-8")
        self.assertIn("/question-analysis/image-options", app_js)
        self.assertIn("detectAndAssignVisualOptions(number, card)", app_js)
        self.assertIn("analysis-crop-crosshair horizontal", app_js)
        self.assertIn("analysis-crop-crosshair vertical", app_js)
        self.assertIn("pixelData[offset] < 247", app_js)
        self.assertIn("detect_visual_answer_options", main_py)
        self.assertIn(".analysis-crop-crosshair.horizontal", app_css)
        self.assertIn(".analysis-crop-crosshair.vertical", app_css)


    def test_closed_table_preserves_explicit_combination_options(self):
        # HAVO 2024 tijdvak 2, vraag 26: the stem contains the closed pair
        # "aangeboren / verworven", but the table has six explicit A-F
        # combinations. The answer form is closed; the six choices must remain.
        text = (
            "Welke cellen produceren antistoffen? En behoren deze cellen tot de "
            "aangeboren (aspecifieke) afweer of tot de verworven (specifieke) afweer?\n"
            "productie antistoffen        afweer\n"
            "A   cytotoxische T-cellen     aangeboren\n"
            "B   cytotoxische T-cellen     verworven\n"
            "C   plasmacellen              aangeboren\n"
            "D   plasmacellen              verworven\n"
            "E   T-helpercellen            aangeboren\n"
            "F   T-helpercellen            verworven"
        )
        expected = [
            ("A", "cytotoxische T-cellen     aangeboren"),
            ("B", "cytotoxische T-cellen     verworven"),
            ("C", "plasmacellen              aangeboren"),
            ("D", "plasmacellen              verworven"),
            ("E", "T-helpercellen            aangeboren"),
            ("F", "T-helpercellen            verworven"),
        ]

        detected_options = detect_options(text)
        self.assertEqual(
            [(item["letter"], item["text"]) for item in detected_options],
            expected,
        )
        question_type, _reason = detect_question_type(text, detected_options)
        self.assertEqual(question_type, "gesloten")

        analysed = analyse_questions({"questions": [{
            "question_number": 26,
            "extracted_text": text,
            "segments": [],
            "image_paths": [],
        }]})["questions"][0]

        self.assertEqual(analysed["question_type"], "gesloten")
        self.assertEqual(
            [(item["letter"], item["text"]) for item in analysed["options"]],
            expected,
        )
        self.assertEqual(
            analysed["closed_answer_form"], "aangeboren / verworven"
        )

    def test_vwo_2023_period_1_closed_answer_categories_are_detected(self):
        cases = [
            (
                "Schrijf de nummers 1, 2 en 3 onder elkaar en noteer erachter of het "
                "betreffende proces bijdraagt aan de verandering van de kerntemperatuur "
                "tijdens periode a of tijdens periode b.",
                ["periode a", "periode b"],
                "periode a / periode b",
            ),
            (
                "Schrijf de nummers 1 tot en met 4 onder elkaar en noteer erachter of "
                "het betreffende effect onderdeel is van het aangeboren (aspecifieke) "
                "afweersysteem of het verworven (specifieke) afweersysteem.",
                ["aangeboren", "verworven"],
                "aangeboren / verworven",
            ),
            (
                "Schrijf de nummers 1 tot en met 4 onder elkaar en noteer erachter of "
                "op de betreffende plaats in de regelkring stimulering (+) of remming (−) optreedt.",
                ["stimulering (+)", "remming (−)"],
                "stimulering (+) / remming (−)",
            ),
        ]
        for text, expected_options, expected_form in cases:
            with self.subTest(expected_form=expected_form):
                options = detect_closed_answer_options(text)
                self.assertEqual([item["text"] for item in options], expected_options)
                self.assertEqual(detect_closed_answer_form(text), expected_form)
                question_type, _reason = detect_question_type(text, [])
                self.assertEqual(question_type, "gesloten")
                analysed = analyse_questions({"questions": [{
                    "question_number": 17,
                    "extracted_text": text,
                    "segments": [],
                    "image_paths": [],
                }]})["questions"][0]
                self.assertEqual(analysed["question_type"], "gesloten")
                self.assertEqual(analysed["options"], options)
                self.assertEqual(analysed["closed_answer_form"], expected_form)

    def test_vwo_2023_question_26_detects_four_image_options_from_source_page(self):
        root = Path(__file__).parents[1]
        image_path = (
            root / "synced-data" / "exams" / "17d02f9047462a871354" /
            "derived" / "opgaven_fragments" / "question-26-26-page-015.png"
        )
        self.assertTrue(image_path.is_file(), "De bronpagina van vraag 26 ontbreekt in de gesynchroniseerde dataset.")
        options = detect_visual_answer_options([image_path])
        self.assertEqual(len(options), 4)
        self.assertTrue(all(item["image_data"].startswith("data:image/png;base64,") for item in options))
        self.assertEqual([item["source_index"] for item in options], [0, 0, 0, 0])

    def test_visual_answer_option_detector_prefers_page_with_most_candidates(self):
        root = Path(__file__).parents[1]
        base = root / "synced-data" / "exams" / "17d02f9047462a871354" / "derived" / "opgaven_fragments"
        first = base / "question-26-26-page-015.png"
        second = base / "question-26-26-page-016.png"
        self.assertTrue(first.is_file() and second.is_file())
        options = detect_visual_answer_options([first, second])
        self.assertEqual(len(options), 4)
        self.assertTrue(all(item["source_index"] == 0 for item in options))


class NumberedClassificationAnswerTests(unittest.TestCase):
    VOLUME_TEXT = (
        "Tuberculose kan een chronische ziekte worden als er littekenweefsel "
        "in de longblaasjes in het bovenste deel van de longen ontstaat. "
        "Door het littekenweefsel is dat deel van de longen minder rekbaar. "
        "Een aantal volumes van het ademhalingsstelsel zijn: "
        "1 vitale capaciteit (VVC of VC) 2 totale longcapaciteit "
        "(VTC of TLC) 3 dode ruimte. Schrijf de nummers 1, 2 en 3 onder "
        "elkaar en noteer achter het betreffende volume groter of kleiner "
        "is geworden door de vorming van littekenweefsel of gelijk is gebleven."
    )
    LEVEL_TEXT = (
        "Simon is waarschijnlijk bedwelmd geraakt door waterstofsulfide. "
        "Dit gas leidt na inademing snel tot verward gedrag doordat de "
        "hersenen heel gevoelig zijn voor dit gas. Waterstofsulfide bindt "
        "aan bepaalde enzymen in de mitochondriën. Hierdoor wordt de "
        "ATP-productie geremd, wat de impulsgeleiding verstoort. "
        "Vier gevolgen van inademing van waterstofsulfide zijn: "
        "1 aantasting van de hersenen 2 binding aan een enzym "
        "3 verward gedrag 4 verstoring van de impulsgeleiding. "
        "Schrijf de nummers 1 tot en met 4 onder elkaar en noteer achter "
        "of dit een gevolg is op molecuul-, cel-, orgaan- of organisme-niveau. "
        "Gebruik elk niveau één keer."
    )

    def test_volume_change_question_is_closed_with_three_categories(self):
        expected = [
            {"letter": "A", "text": "groter"},
            {"letter": "B", "text": "kleiner"},
            {"letter": "C", "text": "gelijk gebleven"},
        ]
        self.assertEqual(detect_closed_answer_options(self.VOLUME_TEXT), expected)
        self.assertEqual(detect_question_type(self.VOLUME_TEXT, [])[0], "gesloten")
        self.assertEqual(
            detect_closed_answer_form(self.VOLUME_TEXT),
            "groter / kleiner / gelijk gebleven",
        )
        analysed = analyse_questions({"questions": [{
            "question_number": 7,
            "extracted_text": self.VOLUME_TEXT,
            "segments": [],
            "image_paths": [],
        }]})["questions"][0]
        self.assertEqual(analysed["question_type"], "gesloten")
        self.assertEqual(analysed["options"], expected)

    def test_bold_shared_suffix_levels_are_closed_with_four_full_labels(self):
        expected = [
            {"letter": "A", "text": "molecuul-niveau"},
            {"letter": "B", "text": "cel-niveau"},
            {"letter": "C", "text": "orgaan-niveau"},
            {"letter": "D", "text": "organisme-niveau"},
        ]
        self.assertEqual(detect_closed_answer_options(self.LEVEL_TEXT), expected)
        self.assertEqual(detect_question_type(self.LEVEL_TEXT, [])[0], "gesloten")
        self.assertEqual(
            detect_closed_answer_form(self.LEVEL_TEXT),
            "molecuul-niveau / cel-niveau / orgaan-niveau / organisme-niveau",
        )
        analysed = analyse_questions({"questions": [{
            "question_number": 35,
            "extracted_text": self.LEVEL_TEXT,
            "segments": [],
            "image_paths": [],
        }]})["questions"][0]
        self.assertEqual(analysed["question_type"], "gesloten")
        self.assertEqual(analysed["options"], expected)

    def test_numbered_classification_starts_local_ocr_when_pdf_text_omits_categories(self):
        instruction_only = (
            "Vier gevolgen zijn: 1 ... 2 ... 3 ... 4 ... "
            "Schrijf de nummers 1 tot en met 4 onder elkaar en "
            "noteer achter of dit een gevolg is op."
        )
        ocr_text = "molecuul-, cel-, orgaan- of organisme-niveau"
        with patch(
            "examenverwerker.question_analysis._ocr_image_text",
            return_value=ocr_text,
        ) as ocr:
            analysed = analyse_questions({"questions": [{
                "question_number": 35,
                "extracted_text": instruction_only,
                "segments": [],
                "image_paths": ["question-35.png"],
            }]})["questions"][0]

        ocr.assert_called_once_with(["question-35.png"])
        self.assertEqual(analysed["question_type"], "gesloten")
        self.assertEqual(
            [option["text"] for option in analysed["options"]],
            ["molecuul-niveau", "cel-niveau", "orgaan-niveau", "organisme-niveau"],
        )

    def test_manual_switch_to_closed_re_detects_both_classification_sets(self):
        from examenverwerker import main

        cases = [
            (7, self.VOLUME_TEXT, ["groter", "kleiner", "gelijk gebleven"]),
            (35, self.LEVEL_TEXT, [
                "molecuul-niveau", "cel-niveau", "orgaan-niveau", "organisme-niveau"
            ]),
        ]
        for number, text, expected in cases:
            with self.subTest(question=number):
                fragments = {"questions": [{
                    "question_number": number,
                    "extracted_text": text,
                    "segments": [],
                }]}
                with (
                    patch.object(main.STORE, "get_exam", return_value={"id": "exam"}),
                    patch.object(main, "get_question_fragments", return_value=fragments),
                ):
                    result = main.redetect_closed_question_options(
                        "exam", {"question_number": number}
                    )
                self.assertTrue(result["detected"])
                self.assertEqual([item["text"] for item in result["options"]], expected)
                self.assertEqual(result["source"], "PDF-tekst")

    def test_classification_terms_without_numbered_per_item_instruction_remain_unclassified(self):
        descriptive = (
            "Het volume kan groter of kleiner worden door littekenweefsel "
            "of gelijk blijven."
        )
        hierarchy = "De gevolgen kunnen op molecuul-, cel-, orgaan- of organisme-niveau liggen."
        for text in (descriptive, hierarchy):
            with self.subTest(text=text):
                self.assertEqual(detect_closed_answer_options(text), [])
                self.assertEqual(detect_question_type(text, [])[0], "open")


    def test_bold_pdf_spans_are_extracted_from_the_final_selected_fragment(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf_path = Path(directory) / "bold-options.pdf"
            document = fitz.open()
            page = document.new_page(width=595, height=842)
            page.insert_text((50, 80), "Niet in de definitieve uitsnede", fontname="hebo", fontsize=12)
            page.insert_text((50, 130), "wel", fontname="hebo", fontsize=12)
            page.insert_text((92, 130), " of ", fontname="helv", fontsize=12)
            page.insert_text((118, 130), "niet", fontname="hebo", fontsize=12)
            document.save(pdf_path)
            document.close()

            details = _extract_stitched_selection_details(
                pdf_path,
                [{
                    "page_number": 1,
                    "top": 0,
                    "bottom": 842,
                    "crop_pixels": [0, 0, 0, 0],
                    "render_width": 595,
                    "stitched_width": 595,
                    "source_width": 595,
                    "source_height": 842,
                }],
                100,
                160,
            )

        self.assertEqual(details["bold_answer_options"], ["wel", "niet"])
        self.assertNotIn("Niet in de definitieve uitsnede", details["bold_answer_options"])


    def test_bold_text_becomes_closed_answer_options_without_becoming_mcq(self):
        result = analyse_questions({
            "questions": [{
                "question_number": 17,
                "extracted_text": (
                    "Schrijf de nummers 1, 2 en 3 onder elkaar en noteer achter elk nummer "
                    "of dit in periode a of periode b gebeurt."
                ),
                "bold_answer_options": ["periode a", "periode b"],
                "segments": [],
            }]
        })

        question = result["questions"][0]
        self.assertEqual(question["question_type"], "gesloten")
        self.assertEqual(question["closed_answer_form"], "periode a / periode b")
        self.assertEqual(question["closed_answer_options"], ["periode a", "periode b"])
        self.assertEqual(
            question["options"],
            [{"letter": "A", "text": "periode a"}, {"letter": "B", "text": "periode b"}],
        )

    def test_bold_categories_and_closed_instruction_determine_closed_type(self):
        question_text = "Vul de tabel in en noteer achter elk nummer de passende categorie."
        self.assertEqual(
            detect_question_type(question_text, [], ["stijgen", "dalen"])[0],
            "gesloten",
        )

    def test_explicit_a_to_d_choices_override_closed_words_in_question_stem(self):
        text = """Welke combinatie is juist als er wel of geen zwelling optreedt?
A. Wel en wel
B. Wel en niet
C. Niet en wel
D. Niet en niet"""
        options = detect_options(text)

        self.assertEqual([option["letter"] for option in options], list("ABCD"))
        self.assertEqual(detect_question_type(text, options)[0], "meerkeuze")

    def test_stijgen_dalen_are_closed_classification_categories(self):
        text = (
            "Schrijf de nummers 1, 2 en 3 onder elkaar en noteer achter elk nummer "
            "of de waarde stijgt of daalt."
        )

        self.assertEqual(
            detect_closed_answer_options(text),
            [{"letter": "A", "text": "stijgen"}, {"letter": "B", "text": "dalen"}],
        )
        self.assertEqual(detect_question_type(text, detect_options(text))[0], "gesloten")

    def test_review_validation_preserves_multiple_images_and_closed_options(self):
        image = "data:image/png;base64,AAAA"
        result = validate_question_analysis({
            "questions": [
                {
                    "question_number": 1,
                    "question_type": "meerkeuze",
                    "max_points": 1,
                    "options": [{
                        "letter": "A", "text": "combinatie",
                        "images": [image, image.replace("AAAA", "BBBB")],
                    }],
                    "reviewed": False,
                },
                {
                    "question_number": 2,
                    "question_type": "gesloten",
                    "closed_answer_form": "wel / niet",
                    "closed_answer_options": ["wel", "niet"],
                    "max_points": 2,
                    "options": [],
                    "reviewed": False,
                },
            ]
        }, {1, 2})

        self.assertEqual(len(result["questions"][0]["options"][0]["images"]), 2)
        self.assertEqual(result["questions"][1]["closed_answer_options"], ["wel", "niet"])


if __name__ == "__main__":
    unittest.main()
