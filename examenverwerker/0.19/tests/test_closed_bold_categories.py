"""Regressies voor brede detectie van vetgedrukte gesloten antwoordcategorieën."""
from examenverwerker.question_analysis import (
    _detect_bold_classification_options,
    detect_question_type,
)


def test_bold_categories_separated_by_slashes_are_detected():
    options = _detect_bold_classification_options(
        "Noteer achter ieder genummerd proces de verandering.",
        "stijgen / dalen",
    )

    assert [option["text"] for option in options] == ["stijgen", "dalen"]


def test_bold_categories_separated_by_of_are_detected():
    options = _detect_bold_classification_options(
        "De opdracht vraagt om een keuze per nummer.",
        "aangeboren of verworven",
    )

    assert [option["text"] for option in options] == ["aangeboren", "verworven"]


def test_multiple_bold_category_spans_keep_mult-word_labels():
    options = _detect_bold_classification_options(
        "Classificeer elk genummerd onderdeel.",
        "toegenomen\ngelijk gebleven\nafgenomen",
    )

    assert [option["text"] for option in options] == [
        "toegenomen", "gelijk gebleven", "afgenomen"
    ]


def test_bold_categories_do_not_make_an_open_question_closed_by_themselves():
    options = _detect_question_type = detect_question_type(
        "Leg uit waarom de temperatuur stijgt of daalt.",
        [],
    )

    assert options[0] == "open"


def test_more_than_six_bold_items_are_not_automatically_used_as_categories():
    options = _detect_bold_classification_options(
        "Noteer bij ieder nummer de juiste categorie.",
        "a b c d e f g",
    )

    assert options == []
