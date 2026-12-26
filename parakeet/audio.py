"""Reads and writes audio files, and the samples of the voices."""
import io

import av
import numpy as np

SPEECH_RATE = 24000  # of both engines
MEDIA_TYPES = {"mp3": "audio/mpeg", "wav": "audio/wav", "pcm": "audio/pcm"}
CODECS = {"mp3": "mp3", "wav": "pcm_s16le"}


class UnreadableAudio(Exception):
    pass


def decode(data, sample_rate):
    """Any audio format, as mono samples from -1 to 1."""
    resampler = av.AudioResampler(format="flt", layout="mono", rate=sample_rate)
    try:
        with av.open(io.BytesIO(data)) as container:
            frames = [out for frame in container.decode(audio=0) for out in resampler.resample(frame)]
        frames += resampler.resample(None)
        return np.concatenate([frame.to_ndarray()[0] for frame in frames])
    except (av.FFmpegError, IndexError, ValueError) as error:
        raise UnreadableAudio from error


def encode(pcm, sample_rate, audio_format):
    """16-bit mono samples, as a file in one of the CODECS."""
    file = io.BytesIO()
    with av.open(file, "w", format=audio_format) as container:
        stream = container.add_stream(CODECS[audio_format], rate=sample_rate, layout="mono")
        frame = av.AudioFrame.from_ndarray(np.frombuffer(pcm, "<i2")[None], format="s16", layout="mono")
        frame.sample_rate = sample_rate
        container.mux(stream.encode(frame))
        container.mux(stream.encode(None))
    return file.getvalue()


def to_pcm(samples):
    return (np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes()


def silence(seconds):
    return to_pcm(np.zeros(int(seconds * SPEECH_RATE)))
