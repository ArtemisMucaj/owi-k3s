"""Turns text into speech, with NeuTTS."""
import logging

import numpy as np
from neutts import NeuTTSMini

from sentences import split_text

SAMPLE_RATE = 24000
# Others to choose from: https://github.com/neuphonic/neutts/blob/main/neutts/voices/VOICES.md
VOICES = {"amelia": "en", "oscar": "en", "camille": "fr", "louis": "fr"}

log = logging.getLogger("uvicorn.error")


class Speaker:
    def __init__(self, model_path):
        self.model = NeuTTSMini(model_path, telemetry=False)  # no usage reports to its maker
        self.voices = list(VOICES)
        for name, language in VOICES.items():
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
