"""Regression tests for label-only MC and bold closed answer categories."""
from examenverwerker.question_analysis import (
    _detect_bold_classification_options,
    _should_run_option_ocr,
    detect_options,
    validate_question_analysis,
)


def test_multiple_choice_labels_a_to_d_have_no_option_text():
    assert detect_options("A. tekst 1\nB. tekst 2\nC. schema\nD. afbeelding") == [
        {"letter": "A"}, {"letter": "B"}, {"letter": "C"}, {"letter": "D"}
    ]


def test_multiple_choice_labels_a_to_g_and_longer_are_supported():
    result = detect_options("A\nB\nC\nD\nE\nF\nG")
    assert [item["letter"] for item in result] == list("ABCDEFG")
    assert all("text" not in item for item in result)


def test_partial_or_nonconsecutive_labels_are_not_a_full_option_set():
    assert detect_options("A. optie\nC. optie") == []


def test_bold_categories_separated_by_slash_are_detected():
    assert _detect_bold_classification_options("", "stijgen / dalen") == [
        {"letter": "A", "text": "stijgen"}, {"letter": "B", "text": "dalen"}
    ]


def test_bold_categories_separated_by_of_are_detected():
    assert _detect_bold_classification_options("", "aangeboren of verworven") == [
        {"letter": "A", "text": "aangeboren"}, {"letter": "B", "text": "verworven"}
    ]


def test_bold_instruction_sentence_does_not_become_categories():
    assert _detect_bold_classification_options("", "Noteer de processen onder elkaar") == []


def test_mc_validation_accepts_labels_without_option_content():
    result = validate_question_analysis(
        {"questions": [{
            "question_number": 1, "question_type": "meerkeuze", "max_points": 1,
            "options": [{"letter": "A"}, {"letter": "B"}, {"letter": "C"}, {"letter": "D"}],
            "reviewed": True,
        }]},
        {1},
    )
    assert result["questions"][0]["options"] == [
        {"letter": "A"}, {"letter": "B"}, {"letter": "C"}, {"letter": "D"}
    ]


def test_mc_validation_rejects_nonconsecutive_labels():
    import pytest
    with pytest.raises(ValueError, match="opeenvolgende labels"):
        validate_question_analysis(
            {"questions": [{
                "question_number": 1, "question_type": "meerkeuze", "max_points": 1,
                "options": [{"letter": "A"}, {"letter": "C"}], "reviewed": True,
            }]},
            {1},
        )


def test_ocr_label_hint_supports_late_option_letters():
    assert _should_run_option_ocr("G. antwoordmogelijkheid", []) is True
