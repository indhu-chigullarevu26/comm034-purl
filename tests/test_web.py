from io import BytesIO
from itertools import combinations
import threading
import unittest
from unittest.mock import patch
from lexicon import scan
from memory import Memory
from review import OPTIONS
from workroom import create_app


class WebTests(unittest.TestCase):
    def setUp(self):
        self.c = create_app(Memory()).test_client()

    def check(self, names, selected=OPTIONS):
        return self.c.post("/check",data={"reading":list(selected),
            "pattern":[(BytesIO(k.encode()),str(i)+".txt") for i,k in enumerate(names)]})

    def test_selections(self):
        for n in (1,2,3):
            for subset in combinations(OPTIONS,n):
                reply = self.check(["Purl"], subset)
                self.assertEqual(set(reply.json["items"][0]["readings"]),set(subset))

    def test_compare_parallel(self):
        barrier = threading.Barrier(3, timeout=4)

        def read(data):
            barrier.wait()
            return scan(data)
        with patch("review.scan",side_effect=read):
            rows = self.check(["Cast","Slip","Cast","Purl"]).json["items"]
        self.assertEqual([r["origin"] for r in rows],["New","New","Duplicate","New"])

    def test_example_totals(self):
        f = self.c.get("/samples").json
        self.assertEqual(len(f),3)
        results = self.check(f.values()).json
        self.assertEqual(sum(r["tokens"] for r in results["items"]),101)
        self.assertEqual(self.c.get("/statistics").json["files"],0)

    def test_transfer(self):
        self.check(["Knit."])
        self.assertEqual(self.c.post("/rollup").status_code,400)
        headers = {"X-Purl":"transfer"}
        self.assertEqual(self.c.post("/rollup",headers=headers).json["processed"],1)
        self.assertEqual(self.c.post("/rollup",headers=headers).status_code,429)
        self.assertEqual(self.c.get("/statistics").json["files"],1)

    def test_bad_form(self):
        self.assertEqual(self.check([]).status_code,400)
        self.assertEqual(self.check(["x"]*9).status_code,400)
        self.assertEqual(self.check(["Knit."],["bogus"]).status_code,400)
        self.assertEqual(self.check(["Knit."],[]).status_code,400)

    def test_public_boundary(self):
        self.assertEqual(self.c.post("/timer").status_code,404)
        self.assertEqual(self.c.get("/rollup").status_code,405)
        self.assertEqual(self.c.get("/health").headers["Cache-Control"],"no-store")
