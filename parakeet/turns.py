"""Lets one sentence at a time use the voice, the shortest first.

An app may ask for all the sentences of an answer at once. It can only start once it has a whole one, so
a long one must not hold up the others.
"""
import heapq
import itertools
import threading
import time
from contextlib import contextmanager

TOGETHER = 0.02  # seconds, for requests sent at the same moment


class Turns:
    def __init__(self):
        self.changed = threading.Condition()
        self.waiting = []
        self.busy = False
        self.number = itertools.count()  # between equals, the first one to come

    @contextmanager
    def take(self, length):
        mine = (length, next(self.number))
        with self.changed:
            heapq.heappush(self.waiting, mine)
        time.sleep(TOGETHER)
        with self.changed:
            self.changed.wait_for(lambda: not self.busy and self.waiting[0] == mine)
            heapq.heappop(self.waiting)
            self.busy = True
        try:
            yield
        finally:
            with self.changed:
                self.busy = False
                self.changed.notify_all()
