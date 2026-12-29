from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
import unittest
from unittest.mock import patch
import lexicon
from review import compare, Busy, OPTIONS
from memory import Memory


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.box = Memory()

    def read(self, name="a.txt", data=b"Knit. Purl."):
        return compare([(name, data)], ["lengths"], self.box)["items"][0]

    def test_identical_bytes(self):
        a = self.read()
        b = self.read("renamed.txt")
        self.assertEqual((a["origin"], b["origin"]), ("New", "Cached"))
        self.assertEqual(a["digest"], b["digest"])
        self.assertEqual(a["readings"], b["readings"])
        self.assertEqual(self.box.find(a["digest"])["filename"], "a.txt")
        self.assertEqual(self.read(data=b"Knit. Purl. ")["origin"], "New")

    def test_race(self):
        with patch("review.scan", wraps=lexicon.scan) as scanner:
            with ThreadPoolExecutor(8) as pool:
                rows = list(pool.map(lambda n:self.read(str(n)+".txt"), range(8)))
            self.assertEqual(scanner.call_count, 1)
            self.assertEqual(sum(r["origin"] == "Cached" for r in rows), 7)

    def test_mixed(self):
        self.read()
        r = compare([("a.txt",b"Slip."), ("b.txt", b"Knit. Purl."),
                     ("c.txt",b"Slip.")], ["starts"], self.box)
        self.assertEqual([i["origin"] for i in r["items"]], ["New","Cached","Duplicate"])
        self.assertEqual(r["distinct"], 2)

    def test_selections(self):
        for n in range(1,4):
            for choice in combinations(OPTIONS,n):
                r = compare([("f.txt",b"Knit")],choice,self.box)
                self.assertEqual(set(r["items"][0]["readings"]),set(choice))

    def test_expires(self):
        self.assertTrue(self.box.acquire("k","old",-1))
        self.assertTrue(self.box.acquire("k","new",20))
        with self.assertRaises(Busy):
            self.box.store("k","old",{})
        self.box.release("k","old")
        self.assertFalse(self.box.acquire("k","late",10))

    def test_invalid(self):
        for data in (b"\xff",b"\x00a",b"",b"!",b"a"*65537):
            with self.assertRaises(ValueError):
                self.read(data=data)
        self.assertFalse(self.box.holds)
        with self.assertRaises(ValueError):
            self.read("a.html")
