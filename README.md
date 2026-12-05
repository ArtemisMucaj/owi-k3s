# owi-k3s

Open WebUI on k3s, with your llama.cpp models on the GPU and a personal terminal for each user.

## Setup

```sh
sudo ./owi install          # NVIDIA Container Toolkit + k3s
./owi build                 # Open WebUI image, imported into k3s
./owi up
./owi tailscale             # optional: https://<machine>.<tailnet>.ts.net:8443
```

Open WebUI is then on `http://<this machine's IP>`. Run `./owi` to see the other commands.

The per-user terminals use [open-webui/terminals](https://github.com/open-webui/terminals), which is free for personal, non-commercial use only.
