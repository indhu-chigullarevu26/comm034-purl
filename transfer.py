"""One gzip member per non-empty batch. A failed acknowledgement can be replayed."""
from contextlib import closing
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import uuid
from review import Busy, now

SQL = Path(__file__).parent / "sql"


def extract(rows, cause):
    batch = dict(time=now(), cause=cause, pattern=[], vocabulary=[], distribution=[])
    for key, packet in rows:
        p = packet["profile"]
        s, marks = p["lengths"], p["rows"]
        batch["pattern"].append([key, packet["filename"], packet["received"],
            p["tokens"], p["sentences"], s["mean"], s["median"], s["sd"],
            s["maximum"], marks["count"], marks["issues"]])
        for kind in ("words", "starts"):
            batch["vocabulary"].extend([key, kind, word, n] for word,n in p[kind])
        batch["distribution"].extend([key, k, n] for k,n in s["histogram"])
    return batch


def publish(box, cause):
    ticket = uuid.uuid4().hex
    if not box.acquire("rollup", ticket, 210):
        raise Busy("A transfer is in progress.")
    try:
        rows = box.waiting(48)
        if not rows:
            return dict(cause=cause, processed=0)
        keys = sorted(k for k, _ in rows)
        version = hashlib.sha256("".join(keys).encode()).hexdigest()
        data = extract(rows, cause)
        box.commit(f"runs/{version}.json.gz", gzip.compress(json.dumps(data).encode()))
        box.complete(keys)
        return dict(cause=cause, processed=len(rows), time=data["time"])
    finally:
        box.release("rollup", ticket)


def summary(box):
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.executescript((SQL/"schema.sql").read_text("utf8"))
        runs = []
        records = [json.loads(gzip.decompress(buf)) for buf in box.read_parts()]
        for batch in sorted(records, key=lambda b:b["time"]):
            before = db.total_changes
            db.executemany("INSERT OR IGNORE INTO pattern VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                           batch["pattern"])
            added = db.total_changes - before
            db.executemany("INSERT OR IGNORE INTO vocabulary VALUES (?,?,?,?)", batch["vocabulary"])
            db.executemany("INSERT OR IGNORE INTO distribution VALUES (?,?,?)", batch["distribution"])
            runs.append(dict(time=batch["time"], cause=batch["cause"], added=added))
        report = dict(db.execute((SQL/"summary.sql").read_text("utf8")).fetchone())
        report["starters"] = json.loads(report["starters"])
        report["runs"] = runs[::-1][:10]
        return report
