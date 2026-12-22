# owi-k3s

Open WebUI on k3s, with your llama.cpp models on the GPU and a personal terminal for each user.

## Setup

```sh
sudo ./owi install          # NVIDIA Container Toolkit + k3s
./owi build                 # Open WebUI and Vibe router images, imported into k3s
./owi up
./owi tailscale             # optional: https://<machine>.<tailnet>.ts.net:8443
```

Open WebUI is then on `http://<this machine's IP>`. Run `./owi` to see the other commands.

[Rakazo](https://github.com/elie222/rakazo) can run alongside it: fill in `k8s/rakazo/*.env` (see the `.example` files) and `./owi up` deploys it as Rakazo's own k3s guide describes, computers included.

## Mistral Vibe

`./owi login` signs in to Mistral, by opening a link in any browser. Your account's models then appear in Open WebUI.

In Rakazo, add them in **Settings → Models → OpenAI-compatible**, with the URL `http://vibe-router.open-webui:8787/v1` and the `ROUTER_API_KEY` from `k8s/.env`.

## Terminals

The per-user terminals use [open-webui/terminals](https://github.com/open-webui/terminals), which is free for personal, non-commercial use only.
