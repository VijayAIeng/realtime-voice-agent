import time
from collections import OrderedDict


class LRUCache:

    def __init__(self, capacity=256, ttl_seconds=3600, clock=time.monotonic):

        self.capacity = capacity

        self.ttl_seconds = ttl_seconds

        self.clock = clock

        self.items = OrderedDict()

        self.hits = 0

        self.misses = 0

    def get(self, key):

        item = self.items.get(key)

        if item is None or self.clock() - item[1] > self.ttl_seconds:

            self.items.pop(key, None)

            self.misses += 1

            return None

        self.items.move_to_end(key)

        self.hits += 1

        return item[0]

    def put(self, key, value):

        self.items[key] = (value, self.clock())

        self.items.move_to_end(key)

        while len(self.items) > self.capacity:

            self.items.popitem(last=False)

    def clear(self):

        self.items.clear()

    def stats(self):

        return {"size": len(self.items), "hits": self.hits, "misses": self.misses}
