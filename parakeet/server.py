"""Speech to text with Parakeet, behind OpenAI's /v1/audio/transcriptions. It hears the language by itself."""
import io
import os
import threading

import av
import numpy as np
import transcribe_cpp
from fastapi import FastAPI, HTTPException, UploadFile

SAMPLE_RATE = 16000
# Long recordings are split, because memory use grows with the length.
PART = 60 * SAMPLE_RATE
PAUSE = SAMPLE_RATE // 5

model = transcribe_cpp.Model(os.environ["MODEL_PATH"], backend="cpu")
session = model.session(n_threads=int(os.environ.get("THREADS", "4")))
session.run(np.zeros(SAMPLE_RATE, dtype=np.float32))
one_at_a_time = threading.Lock()
app = FastAPI()


def decode(data):
    """Any audio format, as 16 kHz mono."""
    resampler = av.AudioResampler(format="flt", layout="mono", rate=SAMPLE_RATE)
    with av.open(io.BytesIO(data)) as container:
        frames = [out for frame in container.decode(audio=0) for out in resampler.resample(frame)]
    frames += resampler.resample(None)
    return np.concatenate([frame.to_ndarray()[0] for frame in frames])


def split(audio):
    """Parts of at most a minute, cut at the quietest moment of their last 10 seconds."""
    while len(audio) > PART:
        start = PART - 10 * SAMPLE_RATE
        pauses = audio[start:PART].reshape(-1, PAUSE)
        cut = start + int(np.square(pauses).mean(axis=1).argmin()) * PAUSE + PAUSE // 2
        yield audio[:cut]
        audio = audio[cut:]
    yield audio


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/v1/audio/transcriptions")
def transcribe(file: UploadFile):
    try:
        audio = decode(file.file.read())
    except (av.FFmpegError, IndexError, ValueError):
        raise HTTPException(400, "This is not audio that can be read.")
    # The model refuses clips that are too short to hold a word.
    parts = [part for part in split(audio) if len(part) >= SAMPLE_RATE // 10]
    with one_at_a_time:
        texts = [session.run(part).text.strip() for part in parts]
    return {"text": " ".join(text for text in texts if text)}
