"""Turns speech into text, with Parakeet."""
import threading

import numpy as np
import transcribe_cpp

import audio

SAMPLE_RATE = 16000
# Long recordings are split, because memory use grows with the length.
PART = 60 * SAMPLE_RATE
PAUSE = SAMPLE_RATE // 5
# The model refuses clips that are too short to hold a word.
SHORTEST = SAMPLE_RATE // 10


class Transcriber:
    def __init__(self, model_path, threads):
        self.model = transcribe_cpp.Model(model_path, backend="cpu")
        self.session = self.model.session(n_threads=threads)
        self.session.run(np.zeros(SAMPLE_RATE, dtype=np.float32))  # the first run is slow
        self.one_at_a_time = threading.Lock()

    def transcribe(self, recording):
        """The text of a recording, in any audio format."""
        samples = audio.decode(recording, SAMPLE_RATE)
        parts = [part for part in split(samples) if len(part) >= SHORTEST]
        with self.one_at_a_time:
            texts = [self.session.run(part).text.strip() for part in parts]
        return " ".join(text for text in texts if text)


def split(samples):
    """Parts of at most a minute, cut at the quietest moment of their last 10 seconds."""
    while len(samples) > PART:
        start = PART - 10 * SAMPLE_RATE
        pauses = samples[start:PART].reshape(-1, PAUSE)
        cut = start + int(np.square(pauses).mean(axis=1).argmin()) * PAUSE + PAUSE // 2
        yield samples[:cut]
        samples = samples[cut:]
    yield samples
