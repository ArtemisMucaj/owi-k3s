"""Lets one sentence at a time use the voice: in order, but a much shorter one goes first.

An app may ask for all the sentences of an answer at once, and they can arrive in any order. It can only
start once it has the whole first one, so a long one must not hold up a short one.
"""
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
        self.number = itertools.count()

    @contextmanager
    def take(self, length):
        mine = (next(self.number), length)
        with self.changed:
            self.waiting.append(mine)
        time.sleep(TOGETHER)
        with self.changed:
            self.changed.wait_for(lambda: not self.busy and self.next() == mine)
            self.waiting.remove(mine)
            self.busy = True
        try:
            yield
        finally:
            with self.changed:
                self.busy = False
                self.changed.notify_all()

    def next(self):
        first = min(self.waiting)
        return min((one for one in self.waiting if one[1] < first[1] / 2), key=lambda one: one[1], default=first)
