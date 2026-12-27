# owi-k3s

[Hermes](https://github.com/NousResearch/hermes-agent) and [Rakazo](https://github.com/elie222/rakazo) on k3s, with your llama.cpp models on the GPU, and local voices and pictures.

## Setup

```sh
sudo ./owi install          # NVIDIA Container Toolkit + k3s
./owi build                 # openai-endpoint, speech-to-speech, parakeet and picture images, and the models for voice and pictures
./owi up
./owi tailscale             # Hermes on https://<machine>.<tailnet>.ts.net:8444
```

Run `./owi` to see the other commands.

## Hermes

`./owi up` deploys [Hermes Agent](https://github.com/NousResearch/hermes-agent), and `./owi tailscale` serves it.

- **Web app**: `https://<machine>.<tailnet>.ts.net:8444`, on this machine too. Sign in as `admin`, with the password from `grep AUTH_PASSWORD k8s/hermes.env | cut -d= -f2-`.
- **Phone app**: connect it to the same address.

Good to know:

- It uses `claude-opus`, on your Claude plan. Each request starts with about 16,000 tokens of its own instructions and tools.
- Its commands run in its own container. It reaches the internet, your models, the voice and pictures, but not the rest of the cluster or your network.
- It has a desktop with a browser, that starts when needed and stops after 30 minutes.
- Pictures, voice and dictation run on this machine.
- **Talk to Hermes** in the web app starts a live call, which you can interrupt. The phone app takes turns instead. See [Live calls](#live-calls). Hermes calls it "ElevenLabs", but nothing goes there.
- Keep the plugin `dashboard_auth/basic` on: without it, nobody can sign in to the web app.
- It has `gh`. To let it use GitHub, ask it to sign in.
- Only the plugins and skills in use are on. `hermes plugins enable <name>` brings a plugin back. Skills are listed in `skills.external_dirs`, and an update adds no others.
- `k8s/hermes-config.yaml` holds the whole setup: a new Hermes starts with the same models, plugins and skills. It is only used for the first start. After that, change the settings in Hermes, and here too if the next one should have them.

### A Mac for Hermes

Hermes can use a Mac too, in a virtual machine: for Reminders, Notes and Calendar, and for websites where you are signed in.

```sh
./owi mac build            # once, about 1 hour
./owi mac create anna
./owi mac connect anna && ./owi up
```

[mac/README.md](mac/README.md) says what it needs, and how to use it.

## Rakazo

Fill in `k8s/rakazo/*.env` (see the `.example` files), and `./owi up` deploys it as Rakazo's own k3s guide describes, computers included.

## Mistral Vibe and Claude

`openai-endpoint` serves the models of both accounts, to Hermes and Rakazo:

- **Vibe**: `./owi login` signs in to Mistral, by opening a link in any browser.
- **Claude**: uses the token from `claude setup-token` that `./owi up` asks for. The models are `claude-opus`, `claude-sonnet` and `claude-haiku`.

To add them to Rakazo:

1. Get the key: `grep OPENAI_ENDPOINT_API_KEY k8s/.env | cut -d= -f2-`
2. Open **Settings → Models → Add provider → OpenAI-compatible**.
3. Paste the URL `http://openai-endpoint.owi:8787/v1`, then the key under **API key**.
4. Under **Model**, tap the name of the model to use by default. The switches only enable models, and **Save** stays grey until one is chosen.
5. Tap **Save**.

It can sit next to other OpenAI-compatible connections.

## Voice

Local models handle speech, in calls, for dictation and for reading answers aloud. They run on the CPU, so the GPU stays free. The model you chat with still writes the answers.

- **Parakeet Ultra** listens. It knows 25 European languages and hears which one you speak. It uses about 1.5 GB of memory.
- **NeuTTS Mini 1** speaks. It is free for personal use, and for companies with less than $1 million in yearly revenue.
- **[Pocket TTS](https://github.com/kyutai-labs/pocket-tts)** speaks too, with more voices. It uses about 1 GB of memory.

Each of them leaves the memory after 10 minutes without use, and loads again when you need it. So the first words after a break take a few seconds longer. A live call loads them as soon as it starts. To change the time: `IDLE_MINUTES` in `k8s/parakeet.yaml`.

`./owi build` downloads them, with the `hf` command. NeuTTS needs a Hugging Face account, so before the first build:

1. Accept the terms on [its page](https://huggingface.co/neuphonic/neutts-mini-1).
2. Run `hf auth login` with a read token.

Good to know:

- The microphone only works over HTTPS, so use the Tailscale address.
- It speaks French and English, and picks the language of each sentence from its words.
- There are two voices, `female` and `male`. Hermes uses `female`. To change it: `hermes config set tts.openai.voice male`, and `voice.elevenlabs_live.voice` for live calls.
- `k8s/voices.yaml` says who speaks for each of them, in French and in English, and with which engine. Change it, or add voices, then run `./owi up`.
- Each sentence is always spoken by someone of its language. If a voice has nobody for it, the first one in the file that does takes over.

### Live calls

In a live call you talk freely and can interrupt. [speech-to-speech](https://github.com/huggingface/speech-to-speech) runs it on this machine: a small Mistral model makes small talk and passes your questions on to Hermes. Your voice stays here, only text goes to Mistral and to the model of Hermes.

- It needs the Vibe sign-in: `./owi login`.
- Expect 2 to 3 seconds before a reply, and more for a real question.
- One call at a time.
- To change the small model, edit `--model_name` in `k8s/speech-to-speech.yaml`.

## Pictures

Ask Hermes for a picture. [FLUX.3 Klein](https://huggingface.co/black-forest-labs/flux-3-image-klein) draws it on your GPU, with [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp).

`./owi build` downloads the models (6.3 GB). Before the first build, accept the terms on [its page](https://huggingface.co/black-forest-labs/flux-3-image-klein) and run `hf auth login`. The model is for non-commercial use; its terms say when you may sell the pictures.

Good to know, measured on a GTX 1080:

- A picture takes 1.5 to 2 minutes.
- The GPU can't hold a chat model and the picture model together, so they take turns. A picture waits for the current answer, then the chat model is unloaded. It loads again at your next message, which can take a minute for a large one.
- A local model that has to start while a picture is being drawn can fail with "failed to load". Send the message again once the picture is there. Models of `openai-endpoint` are not affected.
- The more detail you give, the better the picture.
