"""Keeps a model in memory only while it is in use.

It runs in a process of its own, because only the end of a process gives all of its memory back.
"""
import importlib
import logging
import multiprocessing
import pickle
import tempfile
import threading
import time
from contextlib import contextmanager
from multiprocessing.connection import Client, Listener

log = logging.getLogger("uvicorn.error")
processes = multiprocessing.get_context("spawn")  # a fork of a process with threads can hang


class OnDemand:
    def __init__(self, idle_seconds, module, name, *args, **options):
        """`module` and `name` say which class to start: only its own process imports it, with all it needs."""
        self.idle_seconds = idle_seconds
        self.name = name
        self.model = (module, name, args, options)
        self.folder = tempfile.mkdtemp()
        self.lock = threading.Lock()
        self.process = None
        self.starts = 0
        self.in_use = 0
        self.last_use = time.monotonic()
        self.voices = []
        self.load()  # so that a mistake in the settings shows at once
        threading.Thread(target=self.watch, daemon=True).start()

    def load(self):
        with self.use():
            pass

    def run(self, method, *args):
        """What the method returns."""
        with self.use() as address, Client(address) as connection:
            connection.send((method, args))
            return list(results(connection))[-1]

    def stream(self, method, *args):
        """What the method yields, as it is made. Closing this stops the method too."""
        with self.use() as address, Client(address) as connection:
            connection.send((method, args))
            yield from results(connection)

    @contextmanager
    def use(self):
        with self.lock:
            if not self.process or not self.process.is_alive():
                self.start()
            self.in_use += 1
            address = self.address
        try:
            yield address
        finally:
            with self.lock:
                self.in_use -= 1
                self.last_use = time.monotonic()

    def start(self):
        began = time.monotonic()
        self.starts += 1
        self.address = f"{self.folder}/{self.starts}"
        ours, theirs = processes.Pipe(duplex=False)
        self.process = processes.Process(target=serve, args=(theirs, self.address, *self.model), daemon=True)
        self.process.start()
        theirs.close()
        try:
            self.voices = ours.recv()
        except EOFError:
            raise RuntimeError(f"{self.name} did not start: its error is above.") from None
        finally:
            ours.close()
        log.info("Loaded %s in %.1f s", self.name, time.monotonic() - began)

    def watch(self):
        while True:
            time.sleep(min(self.idle_seconds / 4, 30))
            with self.lock:
                idle = not self.in_use and time.monotonic() - self.last_use >= self.idle_seconds
                if self.process and idle:
                    self.process.kill()  # it does nothing, and has nothing to save
                    self.process.join()
                    self.process = None
                    log.info("Unloaded %s", self.name)


def results(connection):
    while True:
        try:
            kind, value = connection.recv()
        except EOFError:
            raise RuntimeError("The process of the model stopped.") from None
        if kind == "error":
            raise value
        if kind == "end":
            return
        yield value


def serve(ready, address, module, name, args, options):
    """The process of the model. Each call has its own connection and thread."""
    model = getattr(importlib.import_module(module), name)(*args, **options)
    with Listener(address, backlog=64) as listener:
        ready.send(getattr(model, "voices", []))
        ready.close()
        while True:
            threading.Thread(target=answer, args=(listener.accept(), model), daemon=True).start()


def answer(connection, model):
    with connection:
        try:
            method, args = connection.recv()
            result = getattr(model, method)(*args)
            if hasattr(result, "close"):  # a generator
                try:
                    for value in result:
                        connection.send(("value", value))
                finally:
                    result.close()
            else:
                connection.send(("value", result))
            connection.send(("end", None))
        except (BrokenPipeError, ConnectionResetError, EOFError):
            pass  # the caller hung up
        except Exception as error:
            connection.send(("error", portable(error)))


def portable(error):
    """Some errors cannot go to another process."""
    try:
        return pickle.loads(pickle.dumps(error))
    except Exception:
        return RuntimeError(repr(error))
