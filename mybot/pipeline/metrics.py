import time
from collections import deque


def now_ms():

    return time.perf_counter() * 1000


def percentile(values, fraction):

    ordered = sorted(values)

    if not ordered:

        return 0

    index = min(len(ordered) - 1, int(round(fraction * (len(ordered) - 1))))

    return ordered[index]


class LatencyBoard:

    def __init__(self, size=200):

        self.samples = {"voice": deque(maxlen=size), "text": deque(maxlen=size)}

    def record(self, kind, milliseconds):

        self.samples[kind].append(round(milliseconds))

    def summary(self):

        return {
            kind: {
                "count": len(values),
                "p50": percentile(values, 0.5),
                "p95": percentile(values, 0.95),
            }
            for kind, values in self.samples.items()
        }
