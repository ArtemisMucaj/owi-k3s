"""Live calls in Hermes, with the speech-to-speech service of this cluster.

Hermes only knows live engines of cloud services. The one for ElevenLabs speaks OpenAI's Realtime
protocol, like speech-to-speech, and its client connects to the address that the server gives it.
So this takes the place of that engine, and gives the address of relay.py.
Written for Hermes 1.1.1: check it when you update Hermes.
"""
import hashlib
import hmac
import os
import secrets
import time
from dataclasses import replace

ENGINE = "elevenlabs-live"  # Its name in Hermes, also in its settings.
PASS_SECONDS = 300  # The web app may ask for a pass up to 4 minutes before the call.


def new_pass():
    """Opens one call, and nothing else. Hermes only asks for it for someone who is signed in."""
    content = f"{int(time.time()) + PASS_SECONDS}.{secrets.token_hex(16)}"
    key = os.environ["HERMES_DASHBOARD_BASIC_AUTH_SECRET"].encode()
    return f"{content}.{hmac.new(key, f'local-calls {content}'.encode(), hashlib.sha256).hexdigest()}"


def public_url():
    from hermes_cli.config import load_config

    return str((load_config().get("webapp") or {}).get("public_url") or "").rstrip("/")


def settings(voice):
    section = voice.get("elevenlabs_live")
    return {"voice": "male", **(section if isinstance(section, dict) else {})}


def status(voice):
    available = bool(public_url())
    return {
        "available": available,
        "reason": None if available else "Hermes has no public address yet: run `owi tailscale`",
        "source": "speech-to-speech" if available else None,
        "auth": "api_key",
        "credentials": {"subscription": False, "api_key": available},
        "model": "speech-to-speech",
        "voice": settings(voice)["voice"],
    }


def create_session(request, voice):
    from speech.voice.elevenlabs_live import build_session
    from speech.voice.live_policy import MissingLiveCredential

    problem = status(voice)["reason"]
    if problem:
        raise MissingLiveCredential(problem)
    session = build_session(settings(voice), request.history)
    session.pop("model")  # speech-to-speech.yaml sets the models
    return {
        "token": new_pass(),
        "expires_at": int(time.time()) + PASS_SECONDS,
        "url": public_url().replace("http", "ws", 1) + "/local-calls",
        "model": "speech-to-speech",
        "voice": settings(voice)["voice"],
        "session_update": {"type": "session.update", "session": session},
    }


def register(ctx):
    from speech.voice.live_engines import LIVE_ENGINES

    LIVE_ENGINES[ENGINE] = replace(LIVE_ENGINES[ENGINE], status=status, create_session=create_session)
