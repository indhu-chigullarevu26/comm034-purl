"""The file identity survives renames. Only the requested readings leave the API."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from time import sleep
import uuid

from lexicon import scan

OPTIONS = {"words", "starts", "lengths"}
LIMIT = 65536


class Busy(Exception):
    pass


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def inspect_one(data, digest, box, filename):
    ticket = uuid.uuid4().hex
    for attempt in range(32):
        record = box.find(digest)
        if record is not None:
            return "Cached", record["profile"]
        if box.acquire(digest, ticket, 90):
            try:
                profile = scan(data)
                if not profile["tokens"]:
                    raise ValueError("An instruction needs at least one word or number.")
                packet = dict(filename=filename, received=now(), profile=profile)
                box.store(digest, ticket, packet)
                return "New", profile
            except Exception:
                box.release(digest, ticket)
                raise
        sleep(min(0.025 * (attempt + 1), 0.20))
    raise Busy("A reader is still working. Try the same file again shortly.")


def compare(files, requested, box, strategy="concurrent"):
    if strategy not in {"concurrent", "serial"}:
        raise ValueError("Unknown comparison mode.")
    if not requested or not set(requested) <= OPTIONS:
        raise ValueError("Choose at least one reading.")
    if not 1 <= len(files) <= 8:
        raise ValueError("Choose between one and eight patterns.")
    order, unique = [], {}
    for filename, data in files:
        name = filename.replace("\\", "/").split("/")[-1]
        if not name.lower().endswith(".txt") or not name.isprintable() or len(name) > 96:
            raise ValueError("Use plain .txt filenames up to 96 characters.")
        if not 0 < len(data) <= LIMIT or b"\0" in data:
            raise ValueError("Use non-empty text files up to 64 KiB.")
        try:
            data.decode("utf-8-sig")
        except UnicodeError:
            raise ValueError("Save patterns as UTF-8 text.") from None
        key = sha256(data).hexdigest()
        order.append((name, key))
        unique.setdefault(key, (name, data))
    width = 1 if strategy == "serial" else min(6, len(unique))
    with ThreadPoolExecutor(max_workers=width) as pool:
        work = {k: pool.submit(inspect_one, raw, k, box, title)
                for k, (title, raw) in unique.items()}
    seen, rows = set(), []
    for name, k in order:
        status, report = work[k].result()
        readings = {item: report[item] for item in requested}
        rows.append(dict(file=name, digest=k, origin="Duplicate" if k in seen else status,
                         tokens=report["tokens"], sentences=report["sentences"],
                         rows=report["rows"], readings=readings))
        seen.add(k)
    return dict(items=rows, distinct=len(seen), mode=strategy)
