"""Process-local, disposable backing for development and behavioural tests."""
from threading import RLock
from time import time
from review import Busy


class Memory:
    def __init__(self):
        self.lock = RLock()
        self.holds, self.entries, self.parts = {}, {}, {}
        self.sent = set()

    def find(self, key):
        with self.lock:
            return self.entries.get(key)

    def acquire(self, key, owner, ttl):
        with self.lock:
            if key in self.entries or self.holds.get(key, (None, 0))[1] > time():
                return False
            self.holds[key] = (owner, time() + ttl)
            return True

    def release(self, key, owner):
        with self.lock:
            if self.holds.get(key, (None,))[0] == owner:
                self.holds.pop(key)

    def store(self, key, owner, packet):
        with self.lock:
            if self.holds.get(key, (None,))[0] != owner:
                raise Busy("Reservation expired.")
            self.entries[key] = packet
            self.release(key, owner)

    def waiting(self, size):
        with self.lock:
            return [(k,v) for k,v in self.entries.items() if k not in self.sent][:size]

    def commit(self, name, data):
        with self.lock:
            self.parts.setdefault(name, data)

    def complete(self, keys):
        with self.lock:
            self.sent.update(keys)

    def read_parts(self):
        with self.lock:
            return list(self.parts.values())
