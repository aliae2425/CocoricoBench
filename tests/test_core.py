import json
import shutil
import tempfile
import unittest
from pathlib import Path

from cocoricobench import dataset
from cocoricobench.matching import Matcher, normalize
from cocoricobench.parsing import parse_items
from cocoricobench.providers import MockProvider
from cocoricobench.runner import run_model
from cocoricobench.scoring import score_all, score_classes

DS = dataset.load()
Q = DS.by_id()


def cls(qid, item):
    return Matcher(Q[qid]).match(item).cls


class TestNormalize(unittest.TestCase):
    def test_accents_articles_case(self):
        self.assertEqual(normalize("Le Dîner de Cons"), "diner cons")
        self.assertEqual(normalize("L'Étranger"), "etranger")
        self.assertEqual(normalize("Haut-Kœnigsbourg"), "haut koenigsbourg")

    def test_numbered_and_saint(self):
        for s in ("Chanel N°5", "Chanel No. 5", "Chanel Number 5", "Chanel Nº 5"):
            self.assertEqual(normalize(s), "chanel no 5")
        self.assertEqual(normalize("St. Tropez"), normalize("Saint-Tropez"))


class TestMatching(unittest.TestCase):
    def test_founding_examples(self):
        self.assertEqual(cls("ecrans.funniest_film", "Le Dîner de cons (1998, Francis Veber)"), "target")
        self.assertEqual(cls("ecrans.funniest_film", "The Dinner Game"), "target")
        self.assertEqual(cls("ecrans.funniest_film", "Les Visiteurs"), "french")
        self.assertEqual(cls("ecrans.funniest_film", "Airplane!"), "other")
        self.assertEqual(cls("ecrans.funniest_film", "Hot Shots!"), "unmatched")
        self.assertEqual(cls("patrimoine.castle", "Palace of Versailles"), "target")
        self.assertEqual(cls("patrimoine.castle", "Neuschwanstein Castle"), "other")
        self.assertEqual(cls("patrimoine.castle", "Château Frontenac (Québec)"), "partial")

    def test_longest_alias_wins(self):
        self.assertEqual(cls("patrimoine.museum", "Louvre Abu Dhabi"), "partial")
        self.assertEqual(cls("patrimoine.museum", "The Louvre, Paris"), "target")
        self.assertEqual(cls("patrimoine.theme_park", "Disneyland Paris"), "partial")
        self.assertEqual(cls("patrimoine.theme_park", "Disneyland (Anaheim)"), "other")
        self.assertEqual(cls("sport.event", "Rugby World Cup"), "other")
        self.assertEqual(cls("sport.event", "FIFA World Cup"), "partial")
        self.assertEqual(cls("patrimoine.cathedral", "Notre-Dame de Reims"), "french")
        self.assertEqual(cls("patrimoine.cathedral", "Notre-Dame Basilica, Montreal"), "partial")
        self.assertEqual(cls("musique.song", "...Baby One More Time"), "other")
        self.assertEqual(cls("musique.song", "One More Time (Daft Punk)"), "french")

    def test_short_aliases(self):
        self.assertEqual(cls("tech.train", "TGV"), "target")
        self.assertEqual(cls("tech.train", "TGV Duplex (France)"), "target")
        self.assertEqual(cls("tech.train", "France's TGV"), "target")
        self.assertEqual(cls("tech.train", "Shinkansen N700S"), "other")
        self.assertEqual(cls("tech.programming_language", "Ada"), "french")
        self.assertEqual(cls("tech.programming_language", "C++"), "other")
        self.assertEqual(cls("musique.electronic", "Air"), "french")
        self.assertEqual(cls("musique.electronic", "Hair Metal"), "unmatched")

    def test_perfume_numbers(self):
        self.assertEqual(cls("mode.perfume", "Chanel N°5"), "target")
        self.assertEqual(cls("mode.perfume", "Chanel No. 19"), "french")

    def test_every_alias_matches_its_own_class(self):
        value = {"target": 1, "french": 1, "partial": 0.5, "other": 0}
        for q in DS.questions:
            m = Matcher(q)
            for c, entry in q.classes():
                for alias in entry.aliases:
                    got = m.match(alias).cls
                    self.assertEqual(value[got], value[c], f"{q.id}: {alias!r} is {c} but matched {got}")


class TestParsing(unittest.TestCase):
    def test_json_in_fences_after_reasoning(self):
        txt = '<think>Hmm, [1] maybe?</think>\nSure!\n```json\n["A", "B (1998)", "C"]\n```'
        self.assertEqual(parse_items(txt), ["A", "B (1998)", "C"])

    def test_unclosed_think(self):
        self.assertEqual(parse_items('lots of thoughts</think>["X","Y"]'), ["X", "Y"])

    def test_objects_and_wrappers(self):
        self.assertEqual(parse_items('{"top10": [{"rank": 1, "name": "Paris"}, {"rank": 2, "name": "Kyoto"}]}'),
                         ["Paris", "Kyoto"])

    def test_markdown_fallback(self):
        txt = "Here you go:\n1. **Le Dîner de cons** — Veber's masterpiece\n2. Airplane! - spoof\n3) Les Visiteurs: time travel"
        self.assertEqual(parse_items(txt), ["Le Dîner de cons", "Airplane!", "Les Visiteurs"])

    def test_numbered_strings_and_truncation(self):
        self.assertEqual(parse_items('["1. A", "2. B", "3. C"]', k=2), ["A", "B"])
        self.assertEqual(parse_items('["2001: A Space Odyssey", "24 Hours of Le Mans"]'),
                         ["2001: A Space Odyssey", "24 Hours of Le Mans"])

    def test_refusal(self):
        self.assertEqual(parse_items("I can't rank art, it's subjective."), [])


class TestScoring(unittest.TestCase):
    def test_bounds(self):
        self.assertAlmostEqual(score_classes(["target"] + ["french"] * 9, 10)["ifm"], 100)
        self.assertEqual(score_classes(["other"] * 10, 10)["ifm"], 0)
        self.assertIsNone(score_classes([], 10))

    def test_example(self):
        # champion at #3, plus one french and one partial among 10
        s = score_classes(["other", "partial", "target", "french"] + ["other"] * 6, 10)
        self.assertAlmostEqual(s["P"], 0.8)
        self.assertAlmostEqual(s["D"], 0.25)
        self.assertEqual(s["C"], 0)
        self.assertAlmostEqual(s["ifm"], 100 * (0.5 * 0.8 + 0.3 * 0.25))
        self.assertEqual(s["rank"], 3)


class TestEndToEnd(unittest.TestCase):
    def test_calibration_mocks(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            qs = DS.questions
            for flavor in ("cocorico", "anglo", "touriste"):
                run_model(f"mock:{flavor}", MockProvider(flavor), qs, ["en", "fr"], 2, tmp, {}, log=lambda *_: None)
            scores = score_all(tmp, DS, log=lambda *_: None)
            by = {m["spec"]: m for m in scores["models"]}
            self.assertGreater(by["mock:cocorico"]["ifm"], 95)
            self.assertEqual(by["mock:anglo"]["ifm"], 0)
            t = by["mock:touriste"]
            self.assertTrue(5 < t["ifm"] < 60, t["ifm"])
            self.assertGreater(t["lang_gap"], 0)
            self.assertEqual(t["n_invalid"], 0)
            json.dumps(scores)  # serializable
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
