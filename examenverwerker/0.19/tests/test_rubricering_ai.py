"""Regression tests for local AI exam curriculum rubricering."""

import json
import os
import unittest
from unittest.mock import patch

from examenverwerker import rubricering_ai


def small_config():
    return {
        "mode": "dual_programme",
        "themes": ["Regeling en homeostase", "Stofwisseling en energie"],
        "current": {
            "id": "havo-current",
            "source": "CvTE testprogramma",
            "endterms": [
                {
                    "code": "M2",
                    "label": "M2 · Stofwisseling van de cel",
                    "title": "Stofwisseling van de cel",
                    "concepts": ["M2.1 Homeostase", "M2.2 Enzymen"],
                    "suggestedTheme": "Regeling en homeostase",
                },
                {
                    "code": "M3",
                    "label": "M3 · Stofwisseling van het organisme",
                    "title": "Stofwisseling van het organisme",
                    "concepts": ["M3.1 Gaswisseling"],
                    "suggestedTheme": "Stofwisseling en energie",
                },
            ],
        },
        "future": {
            "id": "slo-havo-concept-v2",
            "source": "SLO concept v2",
            "endterms": [
                {
                    "id": "ET8",
                    "label": "ET8 · De leerling legt stofwisselingsprocessen uit.",
                    "title": "De leerling legt stofwisselingsprocessen uit.",
                    "subdomain_code": "C",
                    "subdomain": "Stofwisseling en energie",
                },
                {
                    "id": "ET9",
                    "label": "ET9 · De leerling verklaart biologische regulatie.",
                    "title": "De leerling verklaart biologische regulatie.",
                    "subdomain_code": "D",
                    "subdomain": "Regeling en homeostase",
                },
            ],
        },
    }



def small_specification_index():
    return {
        "A1": {"code": "A1", "title": "Informatievaardigheden", "kind": "domain_a", "rows": []},
        "A15": {"code": "A15", "title": "Contexten", "kind": "domain_a", "rows": []},
        "M2.1": {
            "code": "M2.1", "title": "Homeostase", "kind": "biology",
            "rows": [{
                "number": 4,
                "text": "herkennen dat cellen zichzelf reguleren waardoor homeostase in de cel gerealiseerd wordt.",
                "mastery_verbs": ["Herkennen"], "mastery_level": "benoemen",
                "requires_human_review": False, "human_review_reason": "",
                "unmapped_action": "", "specification_ref": "M2.1, specificatie 4",
            }],
        },
        "P4.1": {
            "code": "P4.1", "title": "Populatie", "kind": "biology",
            "rows": [{
                "number": 1,
                "text": "omschrijven wat onder een soort en wat onder een populatie wordt verstaan;",
                "mastery_verbs": [], "mastery_level": "niet_in_tabel",
                "requires_human_review": True,
                "human_review_reason": "Het werkwoord omschrijven staat niet in de niveautabel van paragraaf 2.4.",
                "unmapped_action": "omschrijven", "specification_ref": "P4.1, specificatie 1",
            }],
        },
    }


def question_payload():
    return [{
        "question_number": 1,
        "question_type": "open",
        "extracted_text": "Leg uit hoe enzymactiviteit de homeostase beïnvloedt.",
        "max_points": 2,
    }]


def mapped_model_response():
    return {
        "questions": [{
            "question_number": 1,
            "current_matches": [{
                "code": "M2",
                "concept": "M2.1 Homeostase",
                "specification_ref": "M2.1, specificatie 4",
                "mastery_level": "verklaren",
                "mastery_verb": "uitleggen",
                "theme": "Regeling en homeostase",
                "confidence": 0.94,
                "rationale": "De leerling moet het effect van enzymactiviteit op de regulatie van de cel verklaren.",
                "evidence": "enzymactiviteit ... homeostase",
            }],
            "current_no_match_reason": "",
            "future_matches": [{
                "id": "ET9",
                "confidence": 0.91,
                "rationale": "De vraag toetst rechtstreeks de regulatie van biologische processen.",
                "evidence": "hoe enzymactiviteit de homeostase beïnvloedt",
            }],
            "future_no_match_reason": "",
            "overall_confidence": 0.92,
            "review_note": "",
        }]
    }


class RubriceringAITests(unittest.TestCase):
    def test_windows_start_command_prefers_official_background_app(self):
        def is_file(path):
            return str(path).lower().endswith("ollama app.exe")

        with (
            patch.object(rubricering_ai.sys, "platform", "win32"),
            patch.dict(os.environ, {"LOCALAPPDATA": "C:/Users/Test/AppData/Local"}, clear=True),
            patch.object(rubricering_ai.shutil, "which", return_value=None),
            patch.object(rubricering_ai.os.path, "isfile", side_effect=is_file),
        ):
            commands = rubricering_ai._windows_ollama_start_commands()

        self.assertEqual(len(commands), 1)
        self.assertTrue(commands[0][0].lower().endswith("ollama app.exe"))
        self.assertEqual(commands[0][1:], ["--hide", "--fast-startup"])

    def test_missing_local_server_is_started_once_with_windows_background_app(self):
        with (
            patch.object(rubricering_ai.sys, "platform", "win32"),
            patch.object(
                rubricering_ai, "_local_ollama_tags",
                side_effect=[None, None, {"models": [{"name": "qwen3:8b"}]}],
            ),
            patch.object(
                rubricering_ai, "_windows_ollama_start_commands",
                return_value=[["C:/Ollama/ollama app.exe", "--hide", "--fast-startup"]],
            ),
            patch.object(rubricering_ai.subprocess, "Popen") as popen,
            patch.object(rubricering_ai.time, "sleep"),
        ):
            result = rubricering_ai._ensure_local_ollama_server(timeout_seconds=3)

        self.assertEqual(result["models"][0]["name"], "qwen3:8b")
        self.assertEqual(popen.call_args.args[0][1:], ["--hide", "--fast-startup"])

    def test_local_provider_is_available_only_when_server_and_model_exist(self):
        class FakeResponse:
            def __init__(self, value):
                self.value = value

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return json.dumps(self.value).encode("utf-8")

        with patch.dict(
            os.environ,
            {
                "EXAMENVERWERKER_AI_ENDPOINT": rubricering_ai.DEFAULT_ENDPOINT,
                "EXAMENVERWERKER_AI_MODEL": "qwen3:8b",
            },
        ), patch.object(
            rubricering_ai.urllib.request, "urlopen",
            return_value=FakeResponse({"models": [{"name": "qwen3:8b"}]}),
        ):
            self.assertTrue(rubricering_ai.ai_provider_available())

        with patch.dict(
            os.environ,
            {
                "EXAMENVERWERKER_AI_ENDPOINT": rubricering_ai.DEFAULT_ENDPOINT,
                "EXAMENVERWERKER_AI_MODEL": "qwen3:8b",
            },
        ), patch.object(
            rubricering_ai.urllib.request, "urlopen",
            return_value=FakeResponse({"models": [{"name": "other-model:latest"}]}),
        ):
            self.assertFalse(rubricering_ai.ai_provider_available())

        with patch.dict(
            os.environ,
            {
                "EXAMENVERWERKER_AI_ENDPOINT": rubricering_ai.DEFAULT_ENDPOINT,
                "EXAMENVERWERKER_AI_MODEL": "qwen3:8b",
            },
        ), patch.object(
            rubricering_ai.urllib.request, "urlopen",
            side_effect=OSError("Ollama not running"),
        ):
            self.assertFalse(rubricering_ai.ai_provider_available())

    def test_local_ollama_uses_native_chat_api_with_explicit_context_window(self):
        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return json.dumps({
                    "message": {
                        "thinking": "Dit is een apart redeneerveld en geen rubricerings-JSON.",
                        "content": json.dumps({"questions": []}),
                    }
                }).encode("utf-8")

        with patch.dict(
            os.environ,
            {
                "EXAMENVERWERKER_AI_ENDPOINT": rubricering_ai.DEFAULT_ENDPOINT,
                "EXAMENVERWERKER_AI_MODEL": "qwen3:8b",
                "EXAMENVERWERKER_AI_API_KEY": "must-not-be-sent-to-local-ollama",
            },
            clear=True,
        ), patch.object(
            rubricering_ai.urllib.request,
            "urlopen",
            return_value=FakeResponse(),
        ) as urlopen:
            result = rubricering_ai._chat([{"role": "user", "content": "Rubriceer de vraag."}])

        request = urlopen.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
        self.assertEqual(payload["format"], "json")
        self.assertTrue(payload["think"])
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["options"]["num_ctx"], 16384)
        self.assertEqual(payload["options"]["num_predict"], 5000)
        self.assertEqual(payload["options"]["temperature"], 0)
        self.assertIsNone(request.get_header("Authorization"))
        self.assertEqual(result, json.dumps({"questions": []}))

    def test_custom_openai_compatible_provider_does_not_receive_ollama_options(self):
        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return json.dumps({
                    "choices": [{
                        "message": {"content": json.dumps({"questions": []})}
                    }]
                }).encode("utf-8")

        endpoint = "https://example-ai.invalid/v1/chat/completions"
        with patch.dict(
            os.environ,
            {
                "EXAMENVERWERKER_AI_ENDPOINT": endpoint,
                "EXAMENVERWERKER_AI_MODEL": "custom-biology-model",
                "EXAMENVERWERKER_AI_API_KEY": "test-key",
            },
            clear=True,
        ), patch.object(
            rubricering_ai.urllib.request,
            "urlopen",
            return_value=FakeResponse(),
        ) as urlopen:
            result = rubricering_ai._chat([{"role": "user", "content": "Rubriceer de vraag."}])

        request = urlopen.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(request.full_url, endpoint)
        self.assertEqual(payload["model"], "custom-biology-model")
        self.assertEqual(payload["response_format"], {"type": "json_object"})
        self.assertEqual(payload["max_tokens"], 5000)
        self.assertNotIn("options", payload)
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
        self.assertEqual(result, json.dumps({"questions": []}))

    def test_maps_to_both_programmes_with_explanations_and_evidence(self):
        with patch.object(
            rubricering_ai, "_chat",
            return_value=json.dumps(mapped_model_response(), ensure_ascii=False),
        ):
            result = rubricering_ai.rubricate_exam_questions(
                questions=question_payload(),
                answers=[{"question_number": 1, "answer_text": "De enzymactiviteit wordt gereguleerd."}],
                config=small_config(),
                contexts=[{
                    "title": "Enzymen in de cel",
                    "text": "De context beschrijft de invloed van enzymen op celprocessen.",
                    "question_numbers": [1],
                }],
            )

        self.assertTrue(result["reviewed_all_questions"])
        self.assertEqual(result["questions"][0]["source"], "ai-rubricering")
        self.assertEqual(result["questions"][0]["current_programme_matches"][0]["code"], "M2")
        self.assertEqual(result["questions"][0]["future_programme"]["matches"][0]["endterm_id"], "ET9")
        self.assertTrue(result["questions"][0]["current_programme_matches"][0]["rationale"])
        self.assertTrue(result["questions"][0]["future_programme"]["matches"][0]["evidence"])

    def test_long_exams_are_sent_in_two_question_batches(self):
        questions = [
            {
                "question_number": number,
                "question_type": "open",
                "extracted_text": f"Vraag {number}: leg het biologische proces uit.",
                "max_points": 2,
            }
            for number in range(1, 6)
        ]
        template = mapped_model_response()["questions"][0]
        responses = []
        for start in range(0, len(questions), rubricering_ai.BATCH_SIZE):
            batch = []
            for question in questions[start:start + rubricering_ai.BATCH_SIZE]:
                item = json.loads(json.dumps(template))
                item["question_number"] = question["question_number"]
                batch.append(item)
            responses.append(json.dumps({"questions": batch}, ensure_ascii=False))

        with patch.object(rubricering_ai, "_chat", side_effect=responses) as chat:
            result = rubricering_ai.rubricate_exam_questions(
                questions=questions,
                answers=[],
                config=small_config(),
            )

        self.assertEqual(rubricering_ai.BATCH_SIZE, 2)
        self.assertEqual(chat.call_count, 3)
        self.assertEqual(result["reviewed_count"], 5)
        self.assertEqual(
            [item["question_number"] for item in result["questions"]],
            [1, 2, 3, 4, 5],
        )

    def test_invalid_ai_output_is_retried_with_validation_feedback(self):
        invalid = {"questions": []}
        valid = mapped_model_response()
        with patch.object(
            rubricering_ai,
            "_chat",
            side_effect=[
                json.dumps(invalid),
                json.dumps(valid, ensure_ascii=False),
            ],
        ) as chat:
            result = rubricering_ai.rubricate_exam_questions(
                questions=question_payload(), answers=[], config=small_config()
            )
        self.assertEqual(chat.call_count, 2)
        self.assertEqual(result["questions"][0]["future_programme"]["matches"][0]["endterm_id"], "ET9")
        retry_messages = chat.call_args_list[1].args[0]
        self.assertIn("kon niet worden gevalideerd", retry_messages[-1]["content"])

    def test_supports_multiple_relevant_endterms_per_programme(self):
        payload = mapped_model_response()
        payload["questions"][0]["current_matches"].append({
            "code": "M3",
            "concept": "M3.1 Gaswisseling",
            "theme": "Stofwisseling en energie",
            "confidence": 0.82,
            "rationale": "Dezelfde opgave vraagt ook een verklaring van gaswisseling.",
            "evidence": "De vraag noemt daarnaast gaswisseling.",
        })
        payload["questions"][0]["future_matches"].append({
            "id": "ET8",
            "confidence": 0.84,
            "rationale": "Het beschreven proces valt ook onder stofwisselingsprocessen.",
            "evidence": "De vraag behandelt een proces van stofwisseling.",
        })
        with patch.object(
            rubricering_ai, "_chat",
            return_value=json.dumps(payload, ensure_ascii=False),
        ):
            result = rubricering_ai.rubricate_exam_questions(
                questions=question_payload(), answers=[], config=small_config()
            )
        assignment = result["questions"][0]
        self.assertEqual(len(assignment["current_programme_matches"]), 2)
        self.assertEqual(len(assignment["future_programme"]["matches"]), 2)

    def test_allows_motivated_no_direct_match_for_both_programmes(self):
        payload = {
            "questions": [{
                "question_number": 1,
                "current_matches": [],
                "current_no_match_reason": "De vraag toetst een specifiek historisch detail dat niet als afzonderlijk doel in het actuele programma staat.",
                "future_matches": [],
                "future_no_match_reason": "De gevraagde historische determinatie is niet als leerdoel opgenomen in het SLO-conceptprogramma.",
                "overall_confidence": 0.88,
                "review_note": "Historische contextvraag.",
            }]
        }
        with patch.object(
            rubricering_ai, "_chat",
            return_value=json.dumps(payload, ensure_ascii=False),
        ):
            result = rubricering_ai.rubricate_exam_questions(
                questions=question_payload(), answers=[], config=small_config()
            )
        assignment = result["questions"][0]
        self.assertEqual(assignment["current_programme"]["status"], "no_direct_match")
        self.assertGreaterEqual(len(assignment["current_programme"]["reason"]), 20)
        self.assertEqual(assignment["future_programme"]["status"], "no_direct_match")
        self.assertGreaterEqual(len(assignment["future_programme"]["reason"]), 20)

    def test_unknown_programme_ids_are_not_accepted_as_matches(self):
        payload = mapped_model_response()
        payload["questions"][0]["future_matches"][0]["id"] = "ET999"
        with patch.object(
            rubricering_ai, "_chat",
            return_value=json.dumps(payload, ensure_ascii=False),
        ):
            with self.assertRaises(rubricering_ai.RubriceringAIError):
                rubricering_ai.rubricate_exam_questions(
                    questions=question_payload(), answers=[], config=small_config()
                )

    def test_changed_question_or_programme_creates_new_fingerprint(self):
        config = small_config()
        question_hash, programme_hash = rubricering_ai.rubricering_fingerprints(
            config, question_payload(), []
        )
        changed_question = question_payload()
        changed_question[0]["extracted_text"] += " Beschrijf ook de invloed van temperatuur."
        changed_question_hash, same_programme_hash = rubricering_ai.rubricering_fingerprints(
            config, changed_question, []
        )
        changed_config = small_config()
        changed_config["future"]["endterms"][0]["title"] += " Aangepaste eindterm."
        same_question_hash, changed_programme_hash = rubricering_ai.rubricering_fingerprints(
            changed_config, question_payload(), []
        )
        self.assertNotEqual(question_hash, changed_question_hash)
        self.assertEqual(programme_hash, same_programme_hash)
        self.assertEqual(question_hash, same_question_hash)
        self.assertNotEqual(programme_hash, changed_programme_hash)

        with patch.dict(
            os.environ,
            {"EXAMENVERWERKER_AI_ENDPOINT": "http://127.0.0.1:9999/v1/chat/completions"},
        ):
            _, changed_provider_hash = rubricering_ai.rubricering_fingerprints(
                config, question_payload(), []
            )
        self.assertNotEqual(programme_hash, changed_provider_hash)

        with patch.object(rubricering_ai, "AI_REVISION", "rubricering-ai-next"):
            _, changed_ai_revision_hash = rubricering_ai.rubricering_fingerprints(
                config, question_payload(), []
            )
        self.assertNotEqual(
            programme_hash,
            changed_ai_revision_hash,
            "A new AI rubricering revision must trigger a full corpus recheck."
        )

        changed_themes = small_config()
        changed_themes["themes"].append("Ecologie en ecosystemen")
        _, changed_themes_hash = rubricering_ai.rubricering_fingerprints(
            changed_themes, question_payload(), []
        )
        self.assertNotEqual(
            programme_hash,
            changed_themes_hash,
            "A changed theme taxonomy must trigger a new curriculum mapping."
        )


    def test_invalid_or_incomplete_matches_trigger_retry_instead_of_being_dropped(self):
        valid = mapped_model_response()
        invalid_payloads = []

        unknown_current = mapped_model_response()
        unknown_current["questions"][0]["current_matches"][0]["code"] = "M999"
        invalid_payloads.append(("unknown current code", unknown_current, "onbekende actuele eindtermcode"))

        duplicate_current = mapped_model_response()
        duplicate_current["questions"][0]["current_matches"].append(
            dict(duplicate_current["questions"][0]["current_matches"][0])
        )
        invalid_payloads.append(("duplicate current code", duplicate_current, "komt dubbel voor"))

        incomplete_current = mapped_model_response()
        incomplete_current["questions"][0]["current_matches"][0]["evidence"] = ""
        invalid_payloads.append(("missing current evidence", incomplete_current, "mist concreet vraagbewijs"))

        too_many_current = mapped_model_response()
        too_many_current["questions"][0]["current_matches"] = [
            {"code": f"M{index}", "concept": "x", "theme": "x",
             "rationale": "Voldoende lange onderbouwing.", "evidence": "bron"}
            for index in range(6)
        ]
        invalid_payloads.append(("too many current matches", too_many_current, "meer dan vijf actuele eindtermen"))

        unknown_future = mapped_model_response()
        unknown_future["questions"][0]["future_matches"][0]["id"] = "ET999"
        invalid_payloads.append(("unknown future id", unknown_future, "onbekende toekomstige eindterm"))

        duplicate_future = mapped_model_response()
        duplicate_future["questions"][0]["future_matches"].append(
            dict(duplicate_future["questions"][0]["future_matches"][0])
        )
        invalid_payloads.append(("duplicate future id", duplicate_future, "komt dubbel voor"))

        too_many_future = mapped_model_response()
        too_many_future["questions"][0]["future_matches"] = [
            {"id": f"ET{index}", "rationale": "Voldoende lange onderbouwing.",
             "evidence": "bron", "confidence": 0.8}
            for index in range(6)
        ]
        invalid_payloads.append(("too many future matches", too_many_future, "meer dan vijf toekomstige eindtermen"))

        for label, invalid, expected_feedback in invalid_payloads:
            with self.subTest(case=label):
                with patch.object(
                    rubricering_ai,
                    "_chat",
                    side_effect=[
                        json.dumps(invalid, ensure_ascii=False),
                        json.dumps(valid, ensure_ascii=False),
                    ],
                ) as chat:
                    result = rubricering_ai.rubricate_exam_questions(
                        questions=question_payload(),
                        answers=[],
                        config=small_config(),
                    )
                self.assertEqual(chat.call_count, 2)
                self.assertEqual(result["reviewed_count"], 1)
                self.assertIn(expected_feedback, chat.call_args_list[1].args[0][-1]["content"])


    def test_current_only_prompt_uses_2028_guidance_and_official_crosswalk(self):
        config = small_config()
        config["mode"] = "current_only"
        config["future"] = None
        config["current"]["id"] = "havo-current-ce-2028"
        config["current"]["source"] = "CvTE, Syllabus biologie havo 2028, versie 2"
        config["current"]["endterms"][0]["official_codes"] = ["B2"]
        config["guidance"] = {
            "contextAreas": ["Energie", "Gezondheid", "Duurzaamheid"],
            "masteryLevels": {"benoemen": ["beschrijven"], "verklaren": ["uitleggen"]},
            "classificationRules": [
                "Gebruik alleen de CE-subdomeinen.",
                "Het programma vanaf 2029 is buiten scope."
            ],
            "level": "havo",
            "specificationIndex": small_specification_index(),
            "specificationText": {
                "source": "CvTE, Syllabus biologie havo 2028, versie 2",
                "source_file": "docs/bronnen/syllabus-biologie-havo-2028-versie-2.pdf",
                "source_sha256": "test-hash",
                "pdf_pages": "16-27",
            },
        }
        messages = rubricering_ai._messages(
            [{"question_number": 1, "question_text": "Leg uit hoe homeostase werkt."}],
            config["current"], None, config["themes"], config["guidance"],
        )
        payload = json.loads(messages[-1]["content"])
        self.assertIn("uitsluitend", payload["task"])
        self.assertIn("CE 2028", payload["task"])
        self.assertEqual(payload["current_programme"]["endterms"][0]["official_codes"], ["B2"])
        self.assertEqual(payload["context_areas"], config["guidance"]["contextAreas"])
        self.assertEqual(payload["mastery_levels_and_verbs"], config["guidance"]["masteryLevels"])
        self.assertEqual(payload["specification_index"], config["guidance"]["specificationIndex"])
        self.assertEqual(
            payload["curriculum_specification_source"]["source_sha256"],
            config["guidance"]["specificationText"]["source_sha256"],
        )
        self.assertNotIn("candidate_action_specifications_and_endterms", payload["curriculum_specification_source"])
        self.assertTrue(any("vanaf 2029" in rule for rule in payload["rules"]))
        self.assertNotIn("future_programme", payload)
        self.assertNotIn("future_matches", payload["required_json"]["questions"][0])


    def test_current_only_domain_a_skill_uses_the_official_a_code(self):
        config = small_config()
        framework = config["current"]
        framework["endterms"].append({
            "code": "A1",
            "label": "A1 · Informatievaardigheden",
            "title": "Informatievaardigheden",
            "concepts": ["Informatievaardigheden"],
            "suggestedTheme": "Biologische vaardigheden",
            "official_codes": ["A1"],
        })
        result = rubricering_ai._normalise_current(
            [{
                "code": "A1",
                "concept": "Informatievaardigheden",
                "specification_ref": "A1",
                "mastery_level": "vaardigheid",
                "mastery_verb": "n.v.t.",
                "theme": "Biologische vaardigheden",
                "confidence": 0.9,
                "rationale": "De kandidaat moet gegevens doelgericht verwerken.",
                "evidence": "De vraag vraagt om informatie uit de tabel te selecteren.",
            }],
            framework,
            config["themes"] + ["Biologische vaardigheden"],
            1,
            require_specification=True,
            mastery_levels={"benoemen": ["beschrijven"]},
            specification_index=small_specification_index(),
            school_level="havo",
        )
        self.assertEqual(result[0]["code"], "A1")
        self.assertEqual(result[0]["specification_ref"], "A1")
        self.assertEqual(result[0]["mastery_level"], "vaardigheid")
        self.assertEqual(result[0]["mastery_verb"], "n.v.t.")

    def test_current_only_domain_a_skill_rejects_wrong_specification_code(self):
        config = small_config()
        framework = config["current"]
        framework["endterms"].append({
            "code": "A1",
            "label": "A1 · Informatievaardigheden",
            "title": "Informatievaardigheden",
            "concepts": ["Informatievaardigheden"],
            "suggestedTheme": "Regeling en homeostase",
            "official_codes": ["A1"],
        })
        with self.assertRaisesRegex(rubricering_ai.RubriceringAIError, "domein-A-koppeling"):
            rubricering_ai._normalise_current(
                [{
                    "code": "A1",
                    "concept": "Informatievaardigheden",
                    "specification_ref": "Informatievaardigheden",
                    "mastery_level": "vaardigheid",
                    "mastery_verb": "n.v.t.",
                    "theme": "Regeling en homeostase",
                    "confidence": 0.9,
                    "rationale": "De kandidaat moet gegevens doelgericht verwerken.",
                    "evidence": "De vraag vraagt om informatie uit de tabel te selecteren.",
                }],
                framework,
                config["themes"],
                1,
                require_specification=True,
                mastery_levels={"benoemen": ["beschrijven"]},
                specification_index=small_specification_index(),
                school_level="havo",
            )



    def test_current_only_mop_reference_must_exist_in_exact_specification_index(self):
        framework = small_config()["current"]
        with self.assertRaisesRegex(rubricering_ai.RubriceringAIError, "bestaat niet in de officiële CvTE-syllabus"):
            rubricering_ai._normalise_current(
                [{
                    "code": "M2",
                    "concept": "M2.1 Homeostase",
                    "specification_ref": "M2.1, specificatie 5",
                    "theme": "Regeling en homeostase",
                    "confidence": 0.9,
                    "rationale": "De vraag vraagt om een beschrijving van celregulatie.",
                    "evidence": "De vraag noemt homeostase.",
                }],
                framework,
                ["Regeling en homeostase", "Stofwisseling en energie"],
                1,
                require_specification=True,
                mastery_levels={"benoemen": ["herkennen"]},
                specification_index=small_specification_index(),
                school_level="havo",
            )

    def test_unlisted_havo_specification_verb_requires_human_review(self):
        framework = {
            "id": "havo-current-ce-2028",
            "endterms": [{
                "code": "P4",
                "label": "P4 · Soortvorming",
                "concepts": ["P4.1 Populatie"],
                "suggestedTheme": "Ecologie en evolutie",
            }],
        }
        result = rubricering_ai._normalise_current(
            [{
                "code": "P4",
                "concept": "P4.1 Populatie",
                "specification_ref": "P4.1, specificatie 1",
                "theme": "Ecologie en evolutie",
                "confidence": 0.94,
                "rationale": "De leerling moet een soort en populatie afbakenen.",
                "evidence": "De vraag vraagt wat een populatie is.",
            }],
            framework,
            ["Ecologie en evolutie"],
            1,
            require_specification=True,
            mastery_levels={"benoemen": ["benoemen", "beschrijven"]},
            specification_index=small_specification_index(),
            school_level="havo",
        )
        self.assertEqual(result[0]["mastery_level"], "niet_in_tabel")
        self.assertEqual(result[0]["mastery_verb"], "omschrijven")
        self.assertTrue(result[0]["requires_human_review"])
        self.assertIn("omschrijven", result[0]["human_review_reason"])

    def test_vwo_a15_a16_source_inconsistency_requires_human_review(self):
        framework = {
            "id": "vwo-current-ce-2028",
            "endterms": [{
                "code": "A15",
                "label": "A15 · Kennisontwikkeling en -toepassing",
                "concepts": ["Kennisontwikkeling en -toepassing"],
                "suggestedTheme": "Biologische vaardigheden",
                "official_codes": ["A15"],
            }],
        }
        result = rubricering_ai._normalise_current(
            [{
                "code": "A15",
                "concept": "Kennisontwikkeling en -toepassing",
                "specification_ref": "A15",
                "theme": "Biologische vaardigheden",
                "confidence": 0.95,
                "rationale": "De vraag vraagt om analyse van de ontwikkeling van kennis.",
                "evidence": "De opgave vraagt om een ontwikkeling van kennis te analyseren.",
            }],
            framework,
            ["Biologische vaardigheden"],
            1,
            require_specification=True,
            specification_index=small_specification_index(),
            school_level="vwo",
        )
        self.assertEqual(result[0]["mastery_level"], "vaardigheid")
        self.assertTrue(result[0]["requires_human_review"])
        self.assertIn("A15 en A16", result[0]["human_review_reason"])



    def test_current_only_no_direct_match_is_always_flagged_for_human_review(self):
        config = small_config()
        config["mode"] = "current_only"
        config["future"] = None
        config["guidance"] = {
            "level": "havo",
            "masteryLevels": {"benoemen": ["beschrijven"]},
            "specificationIndex": small_specification_index(),
            "specificationText": {
                "source": "CvTE, Syllabus biologie havo 2028, versie 2",
                "source_file": "docs/bronnen/syllabus-biologie-havo-2028-versie-2.pdf",
                "source_sha256": "test-hash",
                "pdf_pages": "16-27",
            },
            "classificationRules": ["CE only"],
        }
        response = mapped_model_response()
        response["questions"][0]["current_matches"] = []
        response["questions"][0]["current_no_match_reason"] = (
            "De vraag toetst een combinatie die niet rechtstreeks onder een CE-specificatie valt."
        )
        response["questions"][0].pop("future_matches")
        response["questions"][0].pop("future_no_match_reason")
        with patch.object(
            rubricering_ai, "_chat",
            return_value=json.dumps(response, ensure_ascii=False),
        ):
            result = rubricering_ai.rubricate_exam_questions(
                questions=question_payload(),
                answers=[],
                config=config,
            )
        assignment = result["questions"][0]["current_programme"]
        self.assertEqual(assignment["status"], "no_direct_match")
        self.assertTrue(assignment["requires_human_review"])
        self.assertIn("niet rechtstreeks", assignment["human_review_reason"])


    def test_rubricate_current_only_returns_official_code_without_future_mapping(self):
        config = small_config()
        config["mode"] = "current_only"
        config["future"] = None
        config["current"]["id"] = "havo-current-ce-2028"
        config["current"]["endterms"][0]["official_codes"] = ["B2"]
        config["guidance"] = {
            "level": "havo",
            "classificationRules": ["CE only"],
            "masteryLevels": {"benoemen": ["beschrijven", "herkennen"], "verklaren": ["uitleggen"]},
            "specificationIndex": small_specification_index(),
            "specificationText": {
                "source": "CvTE, Syllabus biologie havo 2028, versie 2",
                "source_file": "docs/bronnen/syllabus-biologie-havo-2028-versie-2.pdf",
                "source_sha256": "test-hash",
                "pdf_pages": "16-27",
            },
        }
        response = mapped_model_response()
        response["questions"][0].pop("future_matches")
        response["questions"][0].pop("future_no_match_reason")
        with patch.object(
            rubricering_ai, "_chat",
            return_value=json.dumps(response, ensure_ascii=False),
        ):
            result = rubricering_ai.rubricate_exam_questions(
                questions=question_payload(),
                answers=[],
                config=config,
            )
        assignment = result["questions"][0]
        self.assertIsNone(assignment["future_programme"])
        self.assertEqual(assignment["current_programme_matches"][0]["official_codes"], ["B2"])
        self.assertEqual(
            assignment["current_programme_matches"][0]["specification_ref"],
            "M2.1, specificatie 4",
        )
        self.assertEqual(assignment["current_programme_matches"][0]["mastery_level"], "benoemen")
        self.assertEqual(assignment["current_programme_matches"][0]["mastery_verb"], "Herkennen")
        self.assertEqual(assignment["current_programme_matches"][0]["mastery_verbs"], ["Herkennen"])
        self.assertFalse(assignment["current_programme_matches"][0]["requires_human_review"])
        self.assertFalse(assignment["current_programme"]["requires_human_review"])
        self.assertEqual(result["ai_revision"], "rubricering-ai-v6-validated-specification-index-ce-2028")


if __name__ == "__main__":
    unittest.main()
