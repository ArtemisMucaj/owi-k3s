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

The models are in `~/.lmstudio/models` and listed in `k8s/llama-models.ini`. Qwen4-35B-A3B is ISTA-DASLab's
[GSQ-RCO](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) IQ3_XXS (`qwen4-35b-a3b`, ~25 tokens/s on a
GTX 1080) and IQ2_S (`qwen4-35b-a3b-fast`, ~31 tokens/s), both with a 128K context. Their second file is the n-gram table, here Unsloth's
(any Qwen4 `-00002-of-00002.gguf` works):

```sh
d=~/.lmstudio/models/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF; mkdir -p $d
for q in IQ3_XXS IQ2_S; do
  curl -L -o $d/Qwen4-35B-A3B-GSQ-RCO-$q-00001-of-00002.gguf \
    https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/resolve/main/Qwen4-35B-A3B-GSQ-RCO-$q-00001-of-00002.gguf
done
curl -L -o $d/Qwen4-35B-A3B-GSQ-RCO-IQ2_S-00002-of-00002.gguf \
  https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/UD-Q4_K_S/Qwen4-35B-A3B-UD-Q4_K_S-00002-of-00002.gguf
ln -s Qwen4-35B-A3B-GSQ-RCO-IQ2_S-00002-of-00002.gguf $d/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf
```

[Rakazo](https://github.com/elie222/rakazo) can run alongside it: fill in `k8s/rakazo/*.env` (see the `.example` files) and `./owi up` deploys it as Rakazo's own k3s guide describes, computers included.

The per-user terminals use [open-webui/terminals](https://github.com/open-webui/terminals), which is free for personal, non-commercial use only.
