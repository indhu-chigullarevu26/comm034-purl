import math
from pathlib import Path
import unittest
from lexicon import frequent_words, sentence_lengths, sentence_starts, scan


class TextTests(unittest.TestCase):
    def test_file_interface(self):
        f = Path("patterns/moss.txt")
        self.assertEqual(sentence_starts(f)[0], ["row", 4])
        self.assertTrue(["repeat", 3] in frequent_words(f))
        self.assertEqual(sum(n for _, n in sentence_lengths(f)["histogram"]), 5)

    def test_cut(self):
        s = scan("The 3.5 mm pin!\n\nTurn... Turn it".encode())
        self.assertEqual(s["tokens"], 7)
        self.assertEqual(s["lengths"]["median"], 2)
        self.assertAlmostEqual(s["lengths"]["sd"], math.sqrt(14/9), places=3)
        self.assertEqual(s["starts"], [["turn", 2], ["the", 1]])
        self.assertNotIn(["the", 1], s["words"])

    def test_apostrophe(self):
        self.assertEqual(scan("DON’T don't twist-up.".encode("utf-8-sig"))["words"],
                         [["don't", 2], ["twist-up", 1]])

    def test_order_and_limits(self):
        idea = ". ".join("yarn%02d" % n for n in reversed(range(80)))
        r = scan(idea.encode())
        self.assertEqual([len(r[v]) for v in ("words", "starts")], [50, 30])
        self.assertEqual(r["words"][-1], ["yarn49", 1])

    def test_blanks(self):
        self.assertIsNone(scan(b"...")["lengths"]["sd"])
        self.assertEqual(scan(b"Turn.")["lengths"]["sd"], 0)

    def test_row_review(self):
        for stem, gaps in (("moss", []), ("ridge", [[3, 3]]), ("harbour", [[2, 4]])):
            r = scan(Path(f"patterns/{stem}.txt").read_bytes())
            self.assertEqual(r["rows"]["examples"], gaps)
