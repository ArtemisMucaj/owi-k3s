"""Speech for owi, behind OpenAI's audio API: Parakeet listens, NeuTTS or Pocket TTS speaks, all on the CPU."""
import os

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.concurrency import iterate_in_threadpool
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel

import audio
from language import detect
from pocket import PocketSpeaker
from speak import DEFAULT_VOICE, SAMPLE_RATE, VOICES, Speaker
from transcribe import Transcriber

transcriber = Transcriber(os.environ["TRANSCRIBE_MODEL_PATH"], threads=int(os.environ.get("THREADS", "4")))
speaker = Speaker(os.environ["SPEAK_MODEL_PATH"])
pocket = PocketSpeaker(os.environ["POCKET_MODEL_PATH"], threads=2)  # more threads are not faster
app = FastAPI()
app.state.language = "en"


class SpeechRequest(BaseModel):
    input: str
    voice: str = DEFAULT_VOICE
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


@app.post("/v1/audio/transcriptions")
def transcribe(file: UploadFile):
    try:
        return {"text": transcriber.transcribe(file.file.read())}
    except audio.UnreadableAudio:
        raise HTTPException(400, "This is not audio that can be read.")


@app.get("/v1/audio/voices")
def voices():
    return {"voices": [{"id": name, "name": name} for name in [*VOICES, *pocket.voices]]}


@app.post("/v1/audio/speech")
def speak(request: SpeechRequest):
    if request.response_format not in audio.MEDIA_TYPES:
        raise HTTPException(400, f"response_format must be one of: {', '.join(audio.MEDIA_TYPES)}.")
    media_type = audio.MEDIA_TYPES[request.response_format]
    app.state.language = detect(request.input, app.state.language)
    engine = pocket if request.voice in pocket.voices else speaker
    pcm = engine.speak(request.input, request.voice, app.state.language)
    if request.response_format == "pcm":
        return StreamingResponse(stream_and_close(pcm), media_type=media_type)
    return Response(audio.encode(b"".join(pcm), SAMPLE_RATE, request.response_format), media_type=media_type)
