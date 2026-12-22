"""Set up Open WebUI after `owi up` (runs as the `setup` Kubernetes Job).

Waits for Open WebUI, signs in as the admin (Open WebUI creates that account on first start
from WEBUI_ADMIN_*), then registers llama.cpp, openai-endpoint, the voice and the per-user terminals.
Standard library only. Connections are merged, so ones added by hand in the UI are kept.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

URL = "http://open-webui"
LLAMA_URL = "http://llama.open-webui:8080/v1"
OPENAI_ENDPOINT_URL = "http://openai-endpoint.open-webui:8787/v1"
VOICE_MODEL = "lfm3-omni-2b"
VOICE = "female"
TERMINALS = {
    "id": "k3s-terminals",
    "name": "Terminals",
    "enabled": True,
    "url": "http://terminals.open-webui:3000",
    "path": "/openapi.json",
    "key": os.environ["MACHINES_API_KEY"],
    "auth_type": "bearer",
    "server_type": "orchestrator",
    # Every user may use it. Write access would let them manage the templates; admins always can.
    "config": {"access_grants": [{"principal_type": "user", "principal_id": "*", "permission": "read"}]},
}

# What users pick in a chat: the orchestrator itself is never listed, only its templates.
TERMINAL_TEMPLATE = {
    "id": "5b0f3c52-6d0e-4c0b-9a57-2f6f1f0f7a11",
    "connection_id": TERMINALS["id"],
    # One machine per user. Without a scope, all users would share a single one.
    "data": {"name": "Terminal", "scope": "user"},
}


def request(token, method, path, body=None):
    """The status and the answer: parsed JSON, or text for an error."""
    req = urllib.request.Request(
        URL + path,
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            return res.status, json.load(res)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def call(token, method, path, body=None):
    status, res = request(token, method, path, body)
    if status not in (200, 201):
        sys.exit(f"{method} {path} failed ({status}): {res}")
    return res


def wait_ready(timeout=900):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(URL + "/health", timeout=5):
                return
        except OSError:
            time.sleep(5)
    sys.exit(f"Open WebUI at {URL} did not become ready.")


def sign_in():
    email = os.environ["OWI_ADMIN_EMAIL"]
    status, res = request(
        "", "POST", "/api/v1/auths/signin", {"email": email, "password": os.environ["OWI_ADMIN_PASSWORD"]}
    )
    if status != 200:
        sys.exit(f"Could not sign in as {email} ({status}). If you changed the admin password in the UI, "
                 "put it in k8s/.env and run `owi up` again.")
    return res["token"]


def register_models(token, name, url, key, connection_type):
    config = call(token, "GET", "/openai/config")
    urls, keys = config["OPENAI_API_BASE_URLS"], config["OPENAI_API_KEYS"]
    configs = config.get("OPENAI_API_CONFIGS") or {}
    if url not in urls:
        urls.append(url)
    position = urls.index(url)
    keys += [""] * (len(urls) - len(keys))
    keys[position] = key
    index = str(position)
    configs[index] = {**configs.get(index, {}), "enable": True, "connection_type": connection_type}
    call(token, "POST", "/openai/config/update", {
        "ENABLE_OPENAI_API": True,
        "OPENAI_API_BASE_URLS": urls,
        "OPENAI_API_KEYS": keys,
        "OPENAI_API_CONFIGS": configs,
    })
    print(f"Registered {name}.")


def register_voice(token):
    """Listen and speak with the local model, unless another engine was chosen in the UI."""
    config = call(token, "GET", "/api/v1/audio/config")
    local = {"ENGINE": "openai", "OPENAI_API_BASE_URL": LLAMA_URL, "OPENAI_API_KEY": "none", "MODEL": VOICE_MODEL}
    # An empty engine is Open WebUI's default: Whisper on the CPU to listen, the browser's voice to speak.
    changed = False
    for part, settings in (("stt", local), ("tts", {**local, "VOICE": VOICE})):
        if not config[part]["ENGINE"]:
            config[part].update(settings)
            changed = True
    if changed:
        call(token, "POST", "/api/v1/audio/config/update", {"stt": config["stt"], "tts": config["tts"]})
        print("Registered the voice.")


def register_terminals(token):
    current = call(token, "GET", "/api/v1/configs/machines")["MACHINE_CONNECTIONS"] or []
    others = [c for c in current if c.get("id") != TERMINALS["id"]]
    # Keep the options set in the UI, except who has access.
    old = next((c for c in current if c.get("id") == TERMINALS["id"]), {})
    config = {**(old.get("config") or {}), **TERMINALS["config"]}
    connection = {**old, **TERMINALS, "config": config}
    call(token, "POST", "/api/v1/configs/machines", {"MACHINE_CONNECTIONS": others + [connection]})
    print("Registered the terminals.")


def create_terminal_template(token):
    """A terminal for every user to pick, unless the orchestrator already has a template."""
    prefix = f"template:{TERMINALS['id']}:"
    if any(m["id"].startswith(prefix) for m in call(token, "GET", "/api/v1/machines/")):
        return
    machine = call(token, "POST", "/api/v1/machines/templates", TERMINAL_TEMPLATE)["machine_id"]
    # Only its creator can use a new template until it is shared.
    path = f"/api/v1/machines/templates/{machine}"
    status, res = request(token, "POST", path + "/access", TERMINALS["config"])
    if status != 200:
        call(token, "DELETE", path)  # so that the next run tries again
        sys.exit(f"Sharing the terminal failed ({status}): {res}")
    print("Created the shared terminal.")


def remove_claude_function(token):
    """Earlier versions of owi installed a function for Claude. openai-endpoint replaces it."""
    path = "/api/v1/functions/id/subscription"
    if request(token, "GET", path)[0] == 200:
        call(token, "DELETE", path + "/delete")
        print("Removed the old Claude function.")


def main():
    wait_ready()
    token = sign_in()
    register_models(token, "llama.cpp", LLAMA_URL, "none", "local")
    register_models(token, "openai-endpoint", OPENAI_ENDPOINT_URL, os.environ["OPENAI_ENDPOINT_API_KEY"], "external")
    remove_claude_function(token)
    register_voice(token)
    register_terminals(token)
    create_terminal_template(token)


if __name__ == "__main__":
    main()
