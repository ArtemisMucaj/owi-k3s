"""Starts speech-to-speech, and lets the live calls of Hermes in.

speech-to-speech asks for no key, so a browser goes through here: it needs a pass, which Hermes gives
to who is signed in (plugins/realtime/__init__.py).
"""
import asyncio
import hashlib
import hmac
import http
import os
import signal
import sys
import time
import urllib.request

import websockets
from websockets.asyncio.client import connect
from websockets.asyncio.server import serve

SPEECH_TO_SPEECH_URL = "ws://127.0.0.1:8765/v1/realtime"
LOAD_URL = "http://parakeet:8080/load"
PORT = 9121
PASS_PREFIX = "openai-insecure-api-key."  # How Realtime clients send a key from a browser.
KEY = os.environ.pop("REALTIME_KEY").encode()  # not for speech-to-speech

used = {}  # the passes that opened a call, until they expire


def take_pass(token):
    """Whether this pass is valid. It is only once."""
    content, _, signature = token.rpartition(".")
    expected = hmac.new(KEY, f"realtime {content}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature.encode(), expected.encode()):
        return False
    now = time.time()
    for old in [old for old, expires in used.items() if expires < now]:
        del used[old]
    expires = int(content.split(".")[0])
    if expires < now or content in used:
        return False
    used[content] = expires
    return True


def check(connection, request):
    if request.path == "/health":
        return connection.respond(http.HTTPStatus.OK, "ok\n")
    offered = [p.strip() for value in request.headers.get_all("Sec-WebSocket-Protocol") for p in value.split(",")]
    if not any(take_pass(p.removeprefix(PASS_PREFIX)) for p in offered if p.startswith(PASS_PREFIX)):
        return connection.respond(http.HTTPStatus.FORBIDDEN, "This call needs a valid pass.\n")


async def pass_on(source, target):
    async for message in source:
        await target.send(message)


def load_voice():
    """The voice models leave the memory when nobody uses them: they load while you say your first words."""
    try:
        urllib.request.urlopen(urllib.request.Request(LOAD_URL, method="POST"), timeout=5).close()
    except OSError as error:  # they load at their first use too
        print(f"Could not load the voice early: {error}", flush=True)


async def call(browser):
    loading = asyncio.create_task(asyncio.to_thread(load_voice))
    try:
        async with connect(SPEECH_TO_SPEECH_URL, max_size=None) as service:
            ways = [asyncio.create_task(pass_on(browser, service)), asyncio.create_task(pass_on(service, browser))]
            await asyncio.wait(ways, return_when=asyncio.FIRST_COMPLETED)
            for way in ways:
                way.cancel()
            await asyncio.gather(*ways, return_exceptions=True)
    except (OSError, websockets.WebSocketException) as error:
        print(f"No call: {error}", flush=True)
        await browser.close(1013, "The voice service is busy or not running.")
    await loading


async def main():
    async with serve(call, "0.0.0.0", PORT, process_request=check, subprotocols=["realtime"], max_size=2**20) as server:
        # Its command is the arguments of this script (see speech-to-speech.yaml). They stop together.
        service = await asyncio.create_subprocess_exec(*sys.argv[1:])
        asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, service.terminate)
        status = await service.wait()
        server.close()
    sys.exit(abs(status))


if __name__ == "__main__":
    asyncio.run(main())
