"""Azure persistence. The table has sixteen pattern partitions and one lock partition."""
import json
from itertools import islice
import os
from time import time
import zlib

from azure.core import MatchConditions
from azure.core.exceptions import (ResourceExistsError, ResourceNotFoundError,
                                   ResourceModifiedError)
from azure.data.tables import TableClient, UpdateMode
from azure.identity import ManagedIdentityCredential
from azure.storage.blob import ContainerClient
from review import Busy


def unpack(row):
    data = b"".join(row[f"Page{n}"] for n in range(row["Pages"]))
    return {"filename": row["FirstName"], "received": row["Recorded"],
            "profile": json.loads(zlib.decompress(data))}


def coordinates(key):
    return ("system" if key == "rollup" else "v1-" + key[0], key)


def guard(entity):
    return {"etag": entity.metadata["etag"], "match_condition": MatchConditions.IfNotModified}


class Ledger:
    def __init__(self):
        account = os.environ["PURL_ACCOUNT"]
        cred = ManagedIdentityCredential(client_id=os.environ["PURL_CLIENT"])
        self.table = TableClient(f"https://{account}.table.core.windows.net",
                                 "Patterns", credential=cred)
        self.vault = ContainerClient(f"https://{account}.blob.core.windows.net",
                                     "warehouse", credential=cred, api_version="2023-11-03")

    def row(self, key):
        try:
            return self.table.get_entity(*coordinates(key))
        except ResourceNotFoundError:
            return None

    def find(self, key):
        entity = self.row(key)
        if entity and "Pages" in entity:
            return unpack(entity)

    def acquire(self, key, owner, ttl):
        partition, digest = coordinates(key)
        entry = dict(PartitionKey=partition, RowKey=digest,
                     Holder=owner, Expires=time() + ttl)
        try:
            self.table.create_entity(entry)
            return True
        except ResourceExistsError:
            old = self.row(key)
            if not old or "Expires" not in old or old["Expires"] > time():
                return False
            try:
                self.table.update_entity(entry, mode=UpdateMode.REPLACE, **guard(old))
                return True
            except (ResourceModifiedError, ResourceNotFoundError):
                return False

    def release(self, key, owner):
        row = self.row(key)
        if row and row.get("Holder") == owner:
            try:
                self.table.delete_entity(*coordinates(key), **guard(row))
            except (ResourceModifiedError, ResourceNotFoundError):
                pass

    def store(self, key, owner, packet):
        row = self.row(key)
        if not row or row.get("Holder") != owner:
            raise Busy("Pattern reservation has expired.")
        packed = zlib.compress(json.dumps(packet["profile"],ensure_ascii=False).encode())
        pages = {f"Page{i}": packed[j:j+48000] for i,j in enumerate(range(0,len(packed),48000))}
        partition, digest = coordinates(key)
        ready = dict(PartitionKey=partition, RowKey=digest,
                     FirstName=packet["filename"], Recorded=packet["received"],
                     Waiting=True, Pages=len(pages), **pages)
        try:
            self.table.update_entity(ready, mode=UpdateMode.REPLACE, **guard(row))
        except (ResourceModifiedError, ResourceNotFoundError) as exc:
            raise Busy("The reservation changed. Check this pattern again.") from exc

    def waiting(self, size):
        candidates = self.table.query_entities("Waiting eq true", results_per_page=size)
        return [(x["RowKey"], unpack(x)) for x in islice(candidates, size)]

    def commit(self, name, data):
        try:
            self.vault.upload_blob(name, data, overwrite=False)
        except ResourceExistsError:
            pass  # The same set of content keys is already durable.

    def complete(self, keys):
        groups = {}
        for key in keys:
            p, k = coordinates(key)
            patch = dict(PartitionKey=p, RowKey=k, Waiting=False)
            groups.setdefault(p, []).append(("update", patch, {"mode": UpdateMode.MERGE}))
        for group in groups.values():
            self.table.submit_transaction(group)

    def read_parts(self):
        for item in self.vault.list_blobs(name_starts_with="runs/"):
            yield self.vault.download_blob(item.name).readall()
