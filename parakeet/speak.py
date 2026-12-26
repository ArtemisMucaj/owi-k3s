"""Turns text into speech, with NeuTTS."""
import logging

import numpy as np
from neutts import NeuTTSMini

from sentences import split_text

SAMPLE_RATE = 24000

log = logging.getLogger("uvicorn.error")


class Speaker:
    def __init__(self, model_path, people):
        self.model = NeuTTSMini(model_path, telemetry=False)  # no usage reports to its maker
        self.voices = list(self.model.SPEAKERS)
        for name, language in people:
            if name in self.voices:
                self.model.infer("Ok.", name, language)  # the first use of a voice is slower

    def speak(self, text, voice, language):
        """16-bit mono samples, as they are made."""
        spoken = False
        for part in split_text(text):
            if spoken:
                yield silence(0.2)
            try:
                for chunk in self.model.infer_stream(part, voice, language):
                    yield to_pcm(chunk)
                    spoken = True
            except ValueError as error:  # nothing to say, like a lone emoji
                log.info("Skipped a part: %s", error)
        if not spoken:
            yield silence(0.1)  # callers take no audio at all for a failure


def to_pcm(samples):
    return (np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes()


def silence(seconds):
    return to_pcm(np.zeros(int(seconds * SAMPLE_RATE)))
