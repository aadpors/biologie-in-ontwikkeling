"""Regressietest voor genummerde stijgen/dalen-classificatievragen."""
from examenverwerker.question_analysis import (
    _detect_classification_answer_options,
    analyse_questions,
    detect_closed_answer_options,
    detect_question_type,
)


QUESTION_TEXT = """Schrijf de nummers 1, 2 en 3 onder elkaar en noteer achter het
betreffende proces of de lichaamstemperatuur zal laten stijgen of zal laten
dalen."""


def test_numbered_rise_fall_instruction_is_a_closed_classification():
    options = _detect_classification_answer_options(QUESTION_TEXT)

    assert options == [
        {"letter": "A", "text": "stijgen"},
        {"letter": "B", "text": "dalen"},
    ]
    assert detect_closed_answer_options(QUESTION_TEXT) == options
    assert detect_question_type(QUESTION_TEXT, [])[0] == "gesloten"


def test_analyse_questions_proposes_rise_fall_options_for_exam_fragment():
    result = analyse_questions({
        "questions": [{
            "question_number": 4,
            "extracted_text": QUESTION_TEXT,
            "image_paths": [],
            "segments": [],
        }]
    })

    question = result["questions"][0]
    assert question["question_type"] == "gesloten"
    assert question["closed_answer_form"] == "stijgen / dalen"
    assert question["options"] == [
        {"letter": "A", "text": "stijgen"},
        {"letter": "B", "text": "dalen"},
    ]


def test_ordinary_open_question_is_not_classified_as_rise_fall():
    text = "Leg uit waardoor de lichaamstemperatuur kan stijgen."

    assert _detect_classification_answer_options(text) == []
    assert detect_question_type(text, [])[0] == "open"
