"""The proxy in front of the image server: it frees the GPU before each picture, and after it.

A chat model and the image model don't fit together: neither on the GPU nor in RAM. So this waits
for the chat model to finish its answer, has llama.cpp unload it, starts the image server, passes
the request on, then stops the image server: idle, it would still hold 680 MB of the GPU.
llama.cpp loads the model again by itself at the next message.
Standard library only.
"""
import json
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

LLAMA_URL = "http://llama.open-webui:8080"
IMAGES_URL = "http://127.0.0.1:8368"
PORT = 8080
MODELS = {"data": [{"id": "sd-cpp-local", "object": "model", "owned_by": "local"}]}
# Open WebUI gives up after 300 seconds, and a picture takes about 100.
WAIT_FOR_CHAT = 150
DRAWING_TIMEOUT = 300
START_TIMEOUT = 60
STOP_TIMEOUT = 30
# The image server runs for as long as this file exists (see images.yaml).
DRAW = Path("/control/draw")

one_picture = threading.Lock()


class GpuBusy(Exception):
    """The chat model did not finish in time."""


def ask_llama(method, path, body=None):
    request = urllib.request.Request(
        LLAMA_URL + path,
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    # Unloading can take a while: llama.cpp first writes the conversation to disk.
    with urllib.request.urlopen(request, timeout=130) as response:
        return json.load(response)


def running_models():
    """The name and status of each model that llama.cpp has started."""
    models = ask_llama("GET", "/models")["data"]
    states = ((model["id"], model["status"]["value"]) for model in models)
    return [(name, status) for name, status in states if status in ("loading", "loaded", "sleeping")]


def is_answering(name, status):
    if status == "loading":  # for a message that waits for it
        return True
    if status == "sleeping":
        return False
    slots = ask_llama("GET", f"/slots?model={quote(name, safe='')}")
    return any(slot["is_processing"] for slot in slots)


def unload(name):
    try:
        ask_llama("POST", "/models/unload?wait=1", {"model": name})
    except urllib.error.HTTPError as error:
        if error.code != 400:  # 400: it stopped by itself in the meantime
            raise
    print(f"Unloaded {name}.", flush=True)


def free_gpu():
    deadline = time.monotonic() + WAIT_FOR_CHAT
    while models := running_models():
        if not any(is_answering(*model) for model in models):
            for name, _ in models:
                unload(name)
        elif time.monotonic() > deadline:
            raise GpuBusy
        else:
            time.sleep(1)


def image_server_runs():
    try:
        with urllib.request.urlopen(IMAGES_URL + "/v1/models", timeout=5):
            return True
    except OSError:
        return False


def wait_for_image_server(running, timeout):
    deadline = time.monotonic() + timeout
    while image_server_runs() != running:
        if time.monotonic() > deadline:
            raise TimeoutError(f"the image server did not {'start' if running else 'stop'}")
        time.sleep(0.3)


def start_image_server():
    DRAW.touch()
    wait_for_image_server(True, START_TIMEOUT)


def stop_image_server():
    DRAW.unlink(missing_ok=True)
    try:
        wait_for_image_server(False, STOP_TIMEOUT)
    except TimeoutError as error:
        print(error, flush=True)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Answered here: the image server is off between pictures.
        if self.path == "/v1/models":
            self.answer(200, json.dumps(MODELS).encode(), "application/json")
        else:
            self.fail(404, "Not found.")

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        with one_picture:
            try:
                free_gpu()
                start_image_server()
            except GpuBusy:
                self.fail(503, "The GPU is busy with a chat. Try again in a moment.")
            except OSError as error:
                self.fail(502, f"Could not get the GPU ready: {error}")
            else:
                self.pass_on(body)
            finally:
                stop_image_server()

    def pass_on(self, body):
        request = urllib.request.Request(
            IMAGES_URL + self.path,
            method=self.command,
            data=body,
            headers={"Content-Type": self.headers.get("Content-Type", "application/json")},
        )
        try:
            with urllib.request.urlopen(request, timeout=DRAWING_TIMEOUT) as response:
                self.answer(response.status, response.read(), response.headers.get("Content-Type"))
        except urllib.error.HTTPError as error:
            self.answer(error.code, error.read(), error.headers.get("Content-Type"))
        except OSError as error:
            self.fail(502, f"The image server did not answer: {error}")

    def fail(self, status, message):
        self.answer(status, json.dumps({"error": {"message": message}}).encode(), "application/json")

    def answer(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_request(self, code="-", size="-"):
        if self.command == "POST":  # not the health checks
            super().log_request(code, size)


if __name__ == "__main__":
    DRAW.unlink(missing_ok=True)  # left behind if this stopped while drawing
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()
