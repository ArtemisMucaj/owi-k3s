# owi-k3s

Open WebUI on k3s, with your llama.cpp models on the GPU and a personal terminal for each user.

## Setup

```sh
sudo ./owi install          # NVIDIA Container Toolkit + k3s
./owi build                 # openai-endpoint, speech-to-speech, parakeet and picture images, and the picture models
./owi up
./owi tailscale             # optional: https://<machine>.<tailnet>.ts.net:8443
```

Open WebUI is then on `http://<this machine's IP>`. Run `./owi` to see the other commands.

[Rakazo](https://github.com/elie222/rakazo) can run alongside it: fill in `k8s/rakazo/*.env` (see the `.example` files) and `./owi up` deploys it as Rakazo's own k3s guide describes, computers included.

## Hermes

[Hermes Agent](https://github.com/NousResearch/hermes-agent) runs next to Open WebUI, to compare it with Rakazo. `./owi up` deploys it.

- **In Open WebUI**: pick the model `hermes-agent`.
- **Its own web app**: `./owi tailscale` serves it at `https://<machine>.<tailnet>.ts.net:8444`. Use this address on this machine too. Sign in as `admin`, with the password from `grep AUTH_PASSWORD k8s/hermes.env | cut -d= -f2-`.

Good to know:

- It uses `claude-opus`, on your Claude plan. Each request starts with about 16,000 tokens of its own instructions and tools.
- Its commands run in its own container. It reaches the internet, your models, the voice and pictures, but not the rest of the cluster or your network.
- It has a desktop with a browser, that starts when needed and stops after 30 minutes.
- Pictures, voice and dictation use the same local services as Open WebUI.
- **Talk to Hermes** in the web app starts a live call, which you can interrupt. The phone app takes turns instead. It uses the same service as the [realtime calls](#realtime-calls) of Open WebUI, one call at a time. Hermes calls it "ElevenLabs", but nothing goes there.
- The desktop and voice are for its web app and phone app. As a model in Open WebUI, it has fewer tools.
- Keep the plugin `dashboard_auth/basic` on: without it, nobody can sign in to the web app.
- It has `gh`. To let it use GitHub, ask it to sign in.
- Only the plugins and skills in use are on. `hermes plugins enable <name>` brings a plugin back. Skills are listed in `skills.external_dirs`, and an update adds no others.
- `k8s/hermes-config.yaml` holds the whole setup: a new Hermes starts with the same models, plugins and skills. It is only used for the first start. After that, change the settings in Hermes, and here too if the next one should have them.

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

Local models handle speech, in calls, for dictation and for reading answers aloud. They run on the CPU, so the GPU stays free. The model you chat with still writes the answers.

- **Parakeet Ultra** listens. It knows 25 European languages and hears which one you speak. It uses about 1.5 GB of memory.
- **NeuTTS Mini 1** speaks. It is free for personal use, and for companies with less than $1 million in yearly revenue.
- **[Pocket TTS](https://github.com/kyutai-labs/pocket-tts)** speaks too, with more voices. It uses about 1 GB of memory.

`./owi build` downloads them, with the `hf` command. NeuTTS needs a Hugging Face account, so before the first build:

1. Accept the terms on [its page](https://huggingface.co/neuphonic/neutts-mini-1).
2. Run `hf auth login` with a read token.

Good to know:

- The microphone only works over HTTPS, so use the Tailscale address.
- It speaks French and English, and picks the language of each sentence from its words.
- There are two voices, `female` and `male`. Choose one in **Admin Panel → Settings → Audio**.
- `k8s/voices.yaml` says who speaks for each of them, in French and in English, and with which engine. Change it, or add voices, then run `./owi up`.
- You can also set a single speaker for both languages, by name. `/v1/audio/voices` lists them. Most have an accent in one of the two, and `cosette` and `jean` are for [non-commercial use](https://huggingface.co/kyutai/tts-voices).

### Realtime calls

In a realtime call you talk freely and can interrupt. [speech-to-speech](https://github.com/huggingface/speech-to-speech) runs it on this machine: a small Mistral model makes small talk and passes your questions on to the model you chat with. Your voice stays here, only text goes to Mistral and to that model.

- It needs the Vibe sign-in: `./owi login`.
- In the Conduit app, set **Calls** to **Realtime** in the voice settings.
- Expect about 2 seconds before a reply, and 5 to 6 for a real question.
- Models that think first are much slower. For `mistral-medium-latest`, set **Reasoning Effort** to `none` in the chat's controls.
- One call at a time.
- To change the small model, edit `--model_name` in `k8s/speech-to-speech.yaml`.

## Pictures

Ask for a picture in a chat with **Image** switched on, or add a picture and say what to change. [FLUX.3 Klein](https://huggingface.co/black-forest-labs/flux-3-image-klein) draws it on your GPU, with [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp).

`./owi build` downloads the models (6.3 GB). Before the first build, accept the terms on [its page](https://huggingface.co/black-forest-labs/flux-3-image-klein) and run `hf auth login`. The model is for non-commercial use; its terms say when you may sell the pictures.

Good to know, measured on a GTX 1080:

- A picture takes 1 to 1.5 minutes, an edit about 2.
- The GPU can't hold a chat model and the picture model together, so they take turns. A picture waits for the current answer, then the chat model is unloaded. It loads again at your next message, which can take a minute for a large one.
- A local model that has to start while a picture is being drawn can fail with "failed to load". Send the message again once the picture is there. Models of `openai-endpoint` are not affected.
- The more detail you give, the better the picture. Open WebUI has the chat model write out a short request for you.

## Terminals

Setup creates one terminal, "Terminal", that every user can pick in a chat. Each user gets their own machine and files. Admins can add more in Open WebUI.

The per-user terminals use [open-webui/terminals](https://github.com/open-webui/terminals), which is free for personal, non-commercial use only.
