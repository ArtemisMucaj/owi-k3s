"""Speech for owi, behind OpenAI's audio API: Parakeet listens, NeuTTS or Pocket TTS speaks, all on the CPU."""
import os
import threading

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.concurrency import iterate_in_threadpool
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel

import audio
from language import detect
from on_demand import OnDemand
from voices import Voices

IDLE_SECONDS = 60 * float(os.environ.get("IDLE_MINUTES", "10"))

transcriber = OnDemand(IDLE_SECONDS, "transcribe", "Transcriber", os.environ["TRANSCRIBE_MODEL_PATH"],
                       threads=int(os.environ.get("THREADS", "4")))
voices = Voices(os.environ["VOICES_PATH"], {
    "neutts": lambda people: OnDemand(IDLE_SECONDS, "speak", "Speaker", os.environ["SPEAK_MODEL_PATH"], people),
    "pocket": lambda people: OnDemand(IDLE_SECONDS, "pocket", "PocketSpeaker", os.environ["POCKET_MODEL_PATH"], people,
                                      threads=2),  # more threads are not faster
})
app = FastAPI()
app.state.language = "en"


class SpeechRequest(BaseModel):
    input: str
    voice: str = ""
    response_format: str = "mp3"


async def stream_and_close(chunks):
    """Stops speaking when the caller hangs up, so that the next request need not wait."""
    try:
        async for chunk in iterate_in_threadpool(chunks):
            yield chunk
    finally:
        chunks.close()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/load", status_code=202)
def load():
    """Loads all the models, without waiting for them: a call is about to need them."""
    for model in [transcriber, *voices.engines.values()]:
        threading.Thread(target=model.load, daemon=True).start()


@app.post("/v1/audio/transcriptions")
def transcribe(file: UploadFile):
    try:
        return {"text": transcriber.run("transcribe", file.file.read())}
    except audio.UnreadableAudio:
        raise HTTPException(400, "This is not audio that can be read.")


@app.get("/v1/audio/voices")
def list_voices():
    return {"voices": [{"id": name, "name": name} for name in voices.names]}


@app.post("/v1/audio/speech")
def speak(request: SpeechRequest):
    if request.response_format not in audio.MEDIA_TYPES:
        raise HTTPException(400, f"response_format must be one of: {', '.join(audio.MEDIA_TYPES)}.")
    media_type = audio.MEDIA_TYPES[request.response_format]
    app.state.language = detect(request.input, app.state.language)
    pcm = voices.speak(request.input, request.voice, app.state.language)
    if request.response_format == "pcm":
        return StreamingResponse(stream_and_close(pcm), media_type=media_type)
    return Response(audio.encode(b"".join(pcm), audio.SPEECH_RATE, request.response_format), media_type=media_type)
