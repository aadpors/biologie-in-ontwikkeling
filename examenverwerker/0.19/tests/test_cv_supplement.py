"""Regressietests voor gerichte vervangingen uit CV-aanvullingen."""
import unittest

from examenverwerker.cv_supplement import (
    extract_replacement_comments,
    replace_cv_comment_block,
)


class CvSupplementReplacementTests(unittest.TestCase):
    def test_vwo_2021_question_22_replaces_only_comment(self):
        original = (
            "maximumscore 2\n"
            "de CRISPR-Cas-locus op de juiste plaats aanwijzen 1\n"
            "de rol van het DNA benoemen 1\n"
            "Opmerking\n"
            "Als de kandidaat bij (deel) 3 CRISPR(-Cas)-locus noteert, dit niet goed rekenen."
        )
        supplement = (
            "Op pagina 8, bij vraag 22 moet\n"
            "Opmerking\n"
            "Als de kandidaat bij (deel) 3 CRISPR(-Cas)-locus noteert, dit niet goed rekenen.\n"
            "vervangen worden door:\n"
            "Opmerkingen\n"
            "Als de kandidaat bij (deel) 3 CRISPR(-Cas)-locus noteert, dit niet goed rekenen.\n"
            "Als de kandidaat bij 1 en/of 3 CRISPR-DNA noteert, dit goed rekenen.\n"
            "en\n"
            "Op pagina 9, bij vraag 25 moet ..."
        )
        result = replace_cv_comment_block(original, supplement)
        self.assertIn("de CRISPR-Cas-locus op de juiste plaats aanwijzen 1", result)
        self.assertIn("de rol van het DNA benoemen 1", result)
        self.assertEqual(result.count("dit niet goed rekenen."), 1)
        self.assertIn("Als de kandidaat bij 1 en/of 3 CRISPR-DNA noteert, dit goed rekenen.", result)
        self.assertEqual(result.count("Opmerkingen"), 1)
        self.assertNotIn("Op pagina 8", result)
        self.assertNotIn("Op pagina 9", result)

    def test_vwo_2021_question_25_replaces_only_comment(self):
        original = (
            "maximumscore 2\n"
            "een juiste berekening van het solaninegehalte 1\n"
            "een passende conclusie 1\n"
            "Opmerking\n"
            "Als de kandidaat uitgaat van het niet goed wegsnijden van groene delen of van het door "
            "koken/bakken/frituren van de aardappels verminderen van het solaninegehalte, het "
            "tweede scorepunt niet toekennen."
        )
        supplement = (
            "Op pagina 9, bij vraag 25 moet\n"
            "Opmerking\n"
            "Als de kandidaat uitgaat van het niet goed wegsnijden van groene delen of van het door "
            "koken/bakken/frituren van de aardappels verminderen van het solaninegehalte, het "
            "tweede scorepunt niet toekennen.\n"
            "vervangen worden door:\n"
            "Opmerkingen\n"
            "Als de kandidaat uitgaat van het niet goed wegsnijden van groene delen of van het door "
            "koken/bakken/frituren van de aardappels verminderen van het solaninegehalte, het "
            "tweede scorepunt niet toekennen.\n"
            "Als de kandidaat een juiste berekening maakt van de hoeveelheid solanine in een "
            "bepaalde hoeveelheid aardappels, en een daarbij passende conclusie geeft, het "
            "tweede scorepunt toekennen.\n"
            "en\n"
            "Op pagina 10, bij vraag 29 moet ..."
        )
        result = replace_cv_comment_block(original, supplement)
        self.assertIn("een juiste berekening van het solaninegehalte 1", result)
        self.assertIn("een passende conclusie 1", result)
        self.assertIn("het tweede scorepunt toekennen.", result)
        self.assertEqual(result.count("het tweede scorepunt niet toekennen."), 1)
        self.assertNotIn("Op pagina 10", result)

    def test_vwo_2021_question_29_adds_third_comment_without_losing_rubric(self):
        original = (
            "maximumscore 2\n"
            "twee juiste kruisingstabellen 1\n"
            "een juiste aanduiding van de fenotypen 1\n"
            "Opmerkingen\n"
            "Aan twee juiste kruisingstabellen zonder aanduiding 1 punt toekennen.\n"
            "Een inhoudelijk juist antwoord zonder twee tabellen 1 punt toekennen."
        )
        supplement = (
            "Op pagina 10, bij vraag 29 moet\n"
            "Opmerkingen\n"
            "Aan twee juiste kruisingstabellen zonder aanduiding 1 punt toekennen.\n"
            "Een inhoudelijk juist antwoord zonder twee tabellen 1 punt toekennen.\n"
            "vervangen worden door:\n"
            "Opmerkingen\n"
            "Aan twee juiste kruisingstabellen zonder aanduiding 1 punt toekennen.\n"
            "Een inhoudelijk juist antwoord zonder twee tabellen 1 punt toekennen.\n"
            "Als de kandidaat op een andere manier duidelijk aangeeft welke genotypen kunnen zelfbestuiven, dit niet fout rekenen.\n"
            "NB\n"
            "a. Administratieve instructie."
        )
        result = replace_cv_comment_block(original, supplement)
        self.assertIn("twee juiste kruisingstabellen 1", result)
        self.assertIn("een juiste aanduiding van de fenotypen 1", result)
        self.assertIn("welke genotypen kunnen zelfbestuiven", result)
        self.assertNotIn("Administratieve instructie", result)
        self.assertEqual(result.count("Opmerkingen"), 1)

    def test_missing_original_comment_appends_replacement_without_overwriting_answer(self):
        original = "maximumscore 1\nHet juiste biologische antwoord noemen."
        supplement = (
            "Bij vraag 5 moet Opmerking vervangen worden door:\n"
            "Opmerkingen\n"
            "Een alternatieve formulering ook goed rekenen.\n"
            "NB\n"
            "Administratieve tekst."
        )
        result = replace_cv_comment_block(original, supplement)
        self.assertTrue(result.startswith(original))
        self.assertEqual(result.count("Opmerkingen"), 1)
        self.assertIn("Een alternatieve formulering ook goed rekenen.", result)
        self.assertNotIn("Administratieve tekst", result)

    def test_non_comment_replacement_does_not_get_misclassified(self):
        self.assertIsNone(extract_replacement_comments(
            "Bij vraag 5 moet antwoord A vervangen worden door antwoord B."
        ))
        self.assertIsNone(replace_cv_comment_block(
            "maximumscore 1\nA",
            "Bij vraag 5 moet antwoord A vervangen worden door antwoord B."
        ))


if __name__ == "__main__":
    unittest.main()
