import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path
from review import compare, OPTIONS, Busy
from memory import Memory
from transfer import publish, summary
from cloud import Ledger, coordinates, unpack


class WarehouseTests(unittest.TestCase):
    def setUp(self):
        self.box = Memory()
        files = [(f.name, f.read_bytes()) for f in Path("patterns").glob("*.txt")]
        compare(files, OPTIONS, self.box)

    def test_separate(self):
        self.assertEqual(summary(self.box)["files"], 0)
        self.assertEqual(publish(self.box, "manual")["processed"], 3)
        m = summary(self.box)
        self.assertEqual((m["average"],m["review"],m["extended"]), (6.73, 2, 1))
        self.assertEqual(m["starters"][0]["frequency"], 13)
        self.assertEqual(m["row_count"], 13)
        self.assertEqual(publish(self.box, "timer")["processed"], 0)
        self.assertEqual(len(self.box.parts),1)

    def test_increment(self):
        publish(self.box, "manual")
        compare([("hem.txt", b"Turn. Cast off.")], ["starts"], self.box)
        publish(self.box, "timer")
        self.assertEqual(len(self.box.parts), 2)
        self.assertEqual(summary(self.box)["tokens"],104)

    def test_rollback(self):
        with patch.object(self.box,"commit",side_effect=OSError):
            with self.assertRaises(OSError):
                publish(self.box, "manual")
        self.assertEqual(len(self.box.waiting(10)),3)
        self.assertFalse(self.box.holds)

    def test_replay(self):
        with patch.object(self.box,"complete",side_effect=OSError):
            with self.assertRaises(OSError):
                publish(self.box, "manual")
        publish(self.box, "timer")
        self.assertEqual(summary(self.box)["files"],3)
        self.assertEqual(len(self.box.parts),1)

    def test_overlapping_batches(self):
        with patch.object(self.box,"complete",side_effect=OSError):
            with self.assertRaises(OSError):
                publish(self.box, "manual")
        compare([("edge.txt", b"Weave it in.")], ["words"], self.box)
        publish(self.box, "timer")
        m = summary(self.box)
        self.assertEqual(m["files"],4)
        self.assertEqual(sum(x["added"] for x in m["runs"]), 4)
        self.assertEqual(m["starters"][0]["frequency"],13)

    def test_lock(self):
        self.box.acquire("rollup","other",10)
        with self.assertRaises(Busy):
            publish(self.box, "manual")

    def test_real_adapter_pack(self):
        db = object.__new__(Ledger)
        db.table = MagicMock()
        db.table.get_entity.return_value.get.return_value = "a"
        key, packet = next(iter(self.box.entries.items()))
        db.store(key,"a",packet)
        entity = db.table.update_entity.call_args.args[0]
        self.assertEqual(unpack(entity)["profile"]["words"],packet["profile"]["words"])
        self.assertTrue(entity["Waiting"])
        self.assertEqual(coordinates(key),("v1-"+key[0],key))
        db.complete(["a1","b2","a3"])
        self.assertEqual(db.table.submit_transaction.call_count,2)
