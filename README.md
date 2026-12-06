# owi-k3s

Open WebUI on k3s, with Qwen4-35B-A3B on the GPU through [Strata](https://github.com/Niko1221/Strata) and a personal terminal for each user.

## Setup

```sh
sudo ./owi install          # NVIDIA Container Toolkit + k3s
./owi build                 # Open WebUI image, imported into k3s
./owi up
./owi tailscale             # optional: https://<machine>.<tailnet>.ts.net:8443
```

Open WebUI is then on `http://<this machine's IP>`. Run `./owi` to see the other commands.

The first `./owi up` downloads the model (~34 GB) into `~/.local/share/strata`; `./owi logs strata` shows it.
Strata's "Balanced" build of Qwen4-35B-A3B is bigger than an 8 GB card: the most used experts go on the GPU,
`STRATA_RAM_BUDGET_MIB` (6 GiB) more in RAM, and the rest is read from the SSD. On this machine (GTX 1080,
15 GB RAM, SATA SSD) that gives about 2.4 tokens/s and reads prompts at about 25 tokens/s.
Other apps reach it at `http://172.17.0.1:1234/v1` with `STRATA_API_KEY` from `k8s/.env`.

[Rakazo](https://github.com/elie222/rakazo) can run alongside it: fill in `k8s/rakazo/*.env` (see the `.example` files) and `./owi up` deploys it as Rakazo's own k3s guide describes, computers included.

The per-user terminals use [open-webui/terminals](https://github.com/open-webui/terminals), which is free for personal, non-commercial use only.
