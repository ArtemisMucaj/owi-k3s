"""Set up Open WebUI after `owi up` (runs as the `setup` Kubernetes Job).

Waits for Open WebUI, signs in as the admin (Open WebUI creates that account on first start
from WEBUI_ADMIN_*), installs the bundled function, then registers llama.cpp, the Vibe
router and the per-user terminals. Connections are merged, so ones added by hand in the UI are kept.
"""
import os
import sys
import time
import urllib.request

sys.path.insert(0, "/opt/openwebui-claude-sdk/scripts")
import install_function  # noqa: E402  (bundled with the image; provides call() and main())

URL = "http://open-webui"
LLAMA_URL = "http://llama-cpp.open-webui:8080/v1"
ROUTER_URL = "http://vibe-router.open-webui:8787/v1"
TERMINALS = {
    "id": "k3s-terminals",
    "name": "Terminals",
    "enabled": True,
    "url": "http://terminals.open-webui:3000",
    "path": "/openapi.json",
    "key": os.environ["MACHINES_API_KEY"],
    "auth_type": "bearer",
    "server_type": "orchestrator",
    # Every user may use it; the orchestrator gives each one their own machine.
    "config": {"access_grants": [{"principal_type": "user", "principal_id": "*", "permission": "read"}]},
}


def call(token, method, path, body=None):
    status, res = install_function.call(URL, token, method, path, body)
    if status != 200:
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
    status, res = install_function.call(
        URL, "", "POST", "/api/v1/auths/signin", {"email": email, "password": os.environ["OWI_ADMIN_PASSWORD"]}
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


def register_terminals(token):
    current = call(token, "GET", "/api/v1/configs/machines")["MACHINE_CONNECTIONS"] or []
    others = [c for c in current if c.get("id") != TERMINALS["id"]]
    call(token, "POST", "/api/v1/configs/machines", {"MACHINE_CONNECTIONS": others + [TERMINALS]})
    print("Registered the terminals.")


def main():
    wait_ready()
    token = sign_in()
    os.environ.update(OPENWEBUI_URL=URL, OPENWEBUI_API_KEY=token)
    install_function.main()
    register_models(token, "llama.cpp", LLAMA_URL, "none", "local")
    register_models(token, "the Vibe router", ROUTER_URL, os.environ["ROUTER_API_KEY"], "external")
    register_terminals(token)


if __name__ == "__main__":
    main()
