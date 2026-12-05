"""Set up Open WebUI after `owi up` (runs as the `setup` Kubernetes Job).

Waits for Open WebUI, signs in as the admin (Open WebUI creates that account on first start
from WEBUI_ADMIN_*), installs the bundled function, then registers Strata and the per-user
terminals. Connections are merged, so ones added by hand in the UI are kept.
"""
import os
import sys
import time
import urllib.request

sys.path.insert(0, "/opt/openwebui-claude-sdk/scripts")
import install_function  # noqa: E402  (bundled with the image; provides call() and main())

URL = "http://open-webui"
STRATA_URL = "http://strata.open-webui:8080/v1"
# The llama.cpp router Strata replaced: its connection is removed.
OLD_URLS = ["http://llama-cpp.open-webui:8080/v1"]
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


def register_strata(token):
    config = call(token, "GET", "/openai/config")
    old = config.get("OPENAI_API_CONFIGS") or {}
    # Connection settings are keyed by position: rebuild them without the old connections.
    kept = [(url, key, old.get(str(i), {}))
            for i, (url, key) in enumerate(zip(config["OPENAI_API_BASE_URLS"], config["OPENAI_API_KEYS"]))
            if url not in OLD_URLS]
    if STRATA_URL not in [url for url, _, _ in kept]:
        kept.append((STRATA_URL, "", {}))
    urls, keys, configs = [], [], {}
    for i, (url, key, conf) in enumerate(kept):
        urls.append(url)
        if url == STRATA_URL:
            key, conf = os.environ["STRATA_API_KEY"], {**conf, "enable": True, "connection_type": "local"}
        keys.append(key)
        configs[str(i)] = conf
    call(token, "POST", "/openai/config/update", {
        "ENABLE_OPENAI_API": True,
        "OPENAI_API_BASE_URLS": urls,
        "OPENAI_API_KEYS": keys,
        "OPENAI_API_CONFIGS": configs,
    })
    print("Registered Strata.")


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
    register_strata(token)
    register_terminals(token)


if __name__ == "__main__":
    main()
