# owi-k3s

Open WebUI on k3s, with your llama.cpp models on the GPU and a personal terminal for each user.

## Setup

```sh
sudo ./owi install          # NVIDIA Container Toolkit + k3s
./owi build                 # openai-endpoint, speech-to-speech and parakeet images, imported into k3s
./owi up
./owi tailscale             # optional: https://<machine>.<tailnet>.ts.net:8443
```

Open WebUI is then on `http://<this machine's IP>`. Run `./owi` to see the other commands.

[Rakazo](https://github.com/elie222/rakazo) can run alongside it: fill in `k8s/rakazo/*.env` (see the `.example` files) and `./owi up` deploys it as Rakazo's own k3s guide describes, computers included.

## Mistral Vibe and Claude

`openai-endpoint` serves the models of both accounts, to Open WebUI and Rakazo:

- **Vibe**: `./owi login` signs in to Mistral, by opening a link in any browser.
- **Claude**: uses the token from `claude setup-token` that `./owi up` asks for. The models are `claude-opus`, `claude-sonnet` and `claude-haiku`.

To add them to Rakazo:

1. Get the key: `grep OPENAI_ENDPOINT_API_KEY k8s/.env | cut -d= -f2-`
2. Open **Settings → Models → Add provider → OpenAI-compatible**.
3. Paste the URL `http://openai-endpoint.open-webui:8787/v1`, then the key under **API key**.
4. Under **Model**, tap the name of the model to use by default. The switches only enable models, and **Save** stays grey until one is chosen.
5. Tap **Save**.

It can sit next to other OpenAI-compatible connections.

## Voice

Two local models handle speech, in calls, for dictation and for reading answers aloud. The model you chat with still writes the answers.

- **Parakeet Ultra** listens, on the CPU. It comes with `./owi build`, knows 25 European languages and hears which one you speak. It uses about 1.5 GB of memory.
- **LFM3-Omni-2B** speaks, on the GPU. Download it once, into the models folder set in `k8s/llama.yaml`:

```sh
hf download LiquidAI/LFM3-Omni-2B-GGUF LFM3-Omni-2B-Q8_0.gguf mmproj-LFM3-Omni-2B-Q8_0.gguf \
  --local-dir <models folder>/LiquidAI/LFM3-Omni-2B-GGUF
```

- The microphone only works over HTTPS, so use the Tailscale address.
- For a male voice, set the voice to `male` in **Admin Panel → Settings → Audio**.
- Chat with a Claude or Vibe model during calls. Only one local model fits on the GPU at a time.
- It speaks French and English, and picks the language of each sentence from its words.
- The voice can get numbers and some words wrong in French.

### Realtime calls

In a realtime call you talk freely and can interrupt. [speech-to-speech](https://github.com/huggingface/speech-to-speech) runs it on this machine: a small Mistral model makes small talk and passes your questions on to the model you chat with. Your voice stays here, only text goes to Mistral and to that model.

- It needs the Vibe sign-in: `./owi login`.
- In the Conduit app, set **Calls** to **Realtime** in the voice settings.
- Expect about 2 seconds before a reply, and 5 to 6 for a real question.
- Models that think first are much slower. For `mistral-medium-latest`, set **Reasoning Effort** to `none` in the chat's controls.
- One call at a time.
- To change the small model, edit `--model_name` in `k8s/speech-to-speech.yaml`.

## Terminals

Setup creates one terminal, "Terminal", that every user can pick in a chat. Each user gets their own machine and files. Admins can add more in Open WebUI.

The per-user terminals use [open-webui/terminals](https://github.com/open-webui/terminals), which is free for personal, non-commercial use only.
